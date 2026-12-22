#!/usr/bin/env python3
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter
from string import Template

LINE, BLOCK, HASH, HTML, DASH, NUNJUCKS = "//", "/*", "#", "<!--", "--", "{#"
C_LIKE = {LINE, BLOCK}

KINDS_BY_EXT = {
    **dict.fromkeys(
        ".js .jsx .ts .tsx .mjs .cjs .mts .cts .java .kt .kts .swift .go .rs .c .h .cc .cpp .hpp .cs .scala .dart"
        " .scss .less .sass .styl .json5 .jsonc".split(),
        C_LIKE,
    ),
    ".css": {BLOCK},
    **dict.fromkeys(".py .sh .bash .zsh .rb .pl .yaml .yml .toml .mk .r".split(), {HASH}),
    **dict.fromkeys(".xml .svg".split(), {HTML}),
    **dict.fromkeys(".html .htm .vue .svelte .astro".split(), C_LIKE | {HTML}),
    ".njk": C_LIKE | {HTML, NUNJUCKS},
    ".php": C_LIKE | {HASH, HTML},
    ".sql": {DASH, BLOCK},
}
KINDS_BY_NAME = {"Makefile": {HASH}, "Dockerfile": {HASH}}
SHEBANG = re.compile(r"#!.*?\b(sh|bash|zsh|python|ruby|perl|node|php)[\d.]*(?:\s|$)")
EXT_BY_INTERPRETER = {"python": ".py", "ruby": ".rb", "perl": ".pl", "node": ".js", "php": ".php"}

SHELL_WORD = r"""(?:"[^"]*"|'[^']*'|[^\s;&|()"'])+"""
SHELL_STEP = re.compile(
    rf"(?<![^\s;&|(])(?:(\w+)=({SHELL_WORD})|cd\s+({SHELL_WORD})|git((?:\s+(?:-[cC]\s+{SHELL_WORD}|-{SHELL_WORD}))*)\s+commit\b)"
)
FOLDER_OPTION = re.compile(rf"\s-C\s+({SHELL_WORD})")
JUST_COMMITTED_SECONDS = 600
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
TEST_FILE = re.compile(r"/(?:tests?|__tests__|e2e)/|\.(?:test|spec)\.[a-z]+$")
MAKE_TARGET_WITH_HELP = re.compile(r"^[\w-]+:(?!=)")
TEST_MARKERS_WITH_REASON = re.compile(r"\bmask|staticSkeleton|\btest\.(?:skip|fail|fixme)\b|expect\.soft|\bcatch\b")

READ_BY_TOOL = re.compile(
    r"^!|eslint|stylelint|@vitest-|@jest-|prettier-ignore|biome-ignore|oxlint|tslint:|@ts-|@vue-|istanbul ignore|\bc8 ignore|v8 ignore"
    r"|webpack|@vite-ignore|@jsx|@flow\b|__PURE__|<reference|sourceMappingURL|sourceURL|@refresh"
    r"|@license|@preserve|noqa|type:\s*ignore|\bpragma\b|fmt:\s*(?:off|on|skip)|pylint:|mypy:|pyright:|ruff:|-\*-"
    r"|shellcheck|phpcs|@phpstan|@psalm|@api|@var\b|@type|@template|@param\s*\{|@returns?\s*\{|@property|@method"
    r"|@mixin|@deprecated|swiftlint:|nolint|^go:|^\+build|^#?(?:end)?region\b|^syntax="
    r"|^/?@[\w-]+:|^/?@tx-|^/?(?:build|inject):|^end(?:build|inject)\b|^#(?:include|if|endif|echo|set)\b",
    re.I,
)


def kinds_for(path, text=""):
    name = os.path.basename(path)
    if ".figma." in name:
        return None
    if name.startswith(".env"):
        return {HASH}
    ext = os.path.splitext(name)[1].lower()
    shebang = not ext and SHEBANG.match(text)
    if shebang:
        ext = EXT_BY_INTERPRETER.get(shebang[1], ".sh")
    return KINDS_BY_NAME.get(name) or KINDS_BY_EXT.get(ext)


def code_around(text, start, end):
    line_before = text[text.rfind("\n", 0, start) + 1:start]
    lines_after = (line.strip() for line in text[end:].splitlines())
    next_code = next((line for line in lines_after if line and not line.startswith(("//", "/*", "*"))), "")
    return line_before + "\n" + next_code


def comments(text, kinds, allowed_next_to=None):
    found, i, n = [], 0, len(text)

    def word_start(j):
        return j == 0 or text[j - 1] in " \t\r\n"

    def take(start, closer, skip):
        end = text.find(closer, start + skip)
        stop = n if end < 0 else end
        after = stop if closer == "\n" else min(n, stop + len(closer))
        if not (allowed_next_to and allowed_next_to.search(code_around(text, start, after))):
            found.append(text[start + skip:stop])
        return after

    while i < n:
        if HASH in kinds and text.startswith(('"""', "'''"), i):
            end = text.find(text[i:i + 3], i + 3)
            i = n if end < 0 else end + 3
        elif text[i] in "'\"`" and kinds != {HTML}:
            quote, j = text[i], i + 1
            while j < n and text[j] != quote and (quote == "`" or text[j] != "\n"):
                j += 2 if text[j] == "\\" else 1
            i = j + 1
        elif kinds & C_LIKE and text.startswith("url(", i):
            end = text.find(")", i)
            i = n if end < 0 else end + 1
        elif HTML in kinds and text.startswith("<!--", i):
            i = take(i, "-->", 4)
        elif NUNJUCKS in kinds and text.startswith("{#", i):
            i = take(i, "#}", 2)
        elif BLOCK in kinds and text.startswith("/*", i) and (i == 0 or text[i - 1] != "\\"):
            i = take(i, "*/", 2)
        elif LINE in kinds and text.startswith("//", i) and (i == 0 or text[i - 1] not in ":\\"):
            i = take(i, "\n", 2)
        elif (HASH in kinds and text[i] == "#" and word_start(i) and not text.startswith("#[", i)
              and (HTML not in kinds or text[i + 1:i + 2] in ("", " ", "\t", "\n", "#"))):
            i = take(i, "\n", 1)
        elif DASH in kinds and text.startswith("--", i) and word_start(i):
            i = take(i, "\n", 2)
        else:
            i += 1
    bodies = (" ".join(re.sub(r"(?m)^\s*\*+", " ", body).split()) for body in found)
    return [body for body in bodies if body and not READ_BY_TOOL.search(body)]


def code_allowing_comments(path):
    if os.path.basename(path) == "Makefile":
        return MAKE_TARGET_WITH_HELP
    return TEST_MARKERS_WITH_REASON if TEST_FILE.search(path) else None


def added_comments(path, before, after):
    kinds = kinds_for(path, after)
    if not kinds:
        return []
    allowed_next_to = code_allowing_comments(path)
    found_after = Counter(comments(after, kinds, allowed_next_to))
    return list((found_after - Counter(comments(before, kinds, allowed_next_to))).elements())


def git(root, *args):
    command = ["git", "-C", root, "-c", "core.quotePath=false", *args]
    return subprocess.run(command, capture_output=True, text=True, errors="replace", check=True).stdout


def read_file(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as file:
            return file.read()
    except OSError:
        return None


def read_committed(root, path):
    try:
        return git(root, "show", f"HEAD:{path}")
    except subprocess.CalledProcessError:
        return None


def changed_files(root, *revisions):
    return [line.split("\t") for line in git(root, "diff", "--name-status", "-M", "--diff-filter=AMR", *revisions).splitlines()]


def comments_since(root, base, changes, read_after):
    found = []
    for status, *paths in changes:
        old, new = paths[0], paths[-1]
        if os.path.splitext(new)[1] and not kinds_for(new):
            continue
        after = read_after(new)
        if after is None:
            continue
        before = "" if status == "A" else git(root, "show", f"{base}:{old}")
        found += [(new, body) for body in added_comments("/" + new, before, after)]
    return found


def edited_comments(event):
    response = event.get("tool_response")
    path = (event.get("tool_input") or {}).get("file_path") or ""
    if not isinstance(response, dict) or "originalFile" not in response:
        return []
    after = read_file(path)
    if after is None:
        return []
    return [(os.path.basename(path), body) for body in added_comments(path, response["originalFile"] or "", after)]


def commit_folders(command, folder):
    variables, folders = dict(os.environ), []

    def enter(start, word):
        plain = Template(re.sub("[\"']", "", word)).safe_substitute(variables)
        return os.path.join(start, os.path.expanduser(plain))

    for name, value, target, options in (step.groups() for step in SHELL_STEP.finditer(command)):
        if name:
            variables[name] = enter("", value)
        elif target:
            folder = enter(folder, target)
        else:
            repository = folder
            for word in FOLDER_OPTION.findall(options):
                repository = enter(repository, word)
            folders.append(repository)
    return Counter(path for path in folders if os.path.isdir(path))


def before_new_commits(root, limit):
    base = None
    for commit in git(root, "log", f"-{limit}", "--first-parent", "--format=%ct %P").splitlines():
        committed_at, *parents = commit.split()
        if len(parents) > 1 or time.time() - int(committed_at) > JUST_COMMITTED_SECONDS:
            break
        base = parents[0] if parents else EMPTY_TREE
    return base


def committed_comments(event):
    command = (event.get("tool_input") or {}).get("command") or ""
    found = []
    for folder, commits in commit_folders(command, event.get("cwd") or ".").items():
        try:
            root = git(folder, "rev-parse", "--show-toplevel").strip()
            base = before_new_commits(root, commits)
            if base:
                found += comments_since(root, base, changed_files(root, base, "HEAD"), lambda path: read_committed(root, path))
        except subprocess.CalledProcessError:
            continue
    return found


def check_tool_call():
    event = json.load(sys.stdin) or {}
    is_shell = event.get("tool_name") == "Bash"
    added = committed_comments(event) if is_shell else edited_comments(event)
    if not added:
        return
    files = ", ".join(dict.fromkeys(path for path, _ in added))
    shown = ", ".join(f'"{body[:60]}"' for _, body in added[:3])
    where, action = (
        ("what was just committed, ", "Remove them now and commit again: amend a commit that is not pushed, else add a new one.")
        if is_shell else ("", "Remove them in your next edit.")
    )
    print(json.dumps({
        "decision": "block",
        "reason": (
            f"New code comments in {where}{files}: {shown}. {action} "
            "If a comment explained the code, rewrite the code instead: rename, extract a well-named function, "
            "replace the number with a constant; put the reason in the commit message. "
            "If it is not a comment, or a tool reads it and this hook does not know that, tell the user."
        ),
    }, ensure_ascii=False))


def check_branch(base):
    root = git(".", "rev-parse", "--show-toplevel").strip()
    fork = git(root, "merge-base", base, "HEAD").strip()
    untracked = [["A", path] for path in git(root, "ls-files", "--others", "--exclude-standard").splitlines()]
    found = comments_since(root, fork, changed_files(root, fork) + untracked, lambda path: read_file(os.path.join(root, path)))
    print("\n".join(f"{path}: {body[:100]}" for path, body in found) or f"No new comments against {fork[:10]}.")
    return 1 if found else 0


if sys.argv[1:2] == ["--branch"] and len(sys.argv) == 3:
    try:
        sys.exit(check_branch(sys.argv[2]))
    except subprocess.CalledProcessError as error:
        sys.exit(f"git {' '.join(error.cmd[5:])}: {error.stderr.strip()}")
check_tool_call()

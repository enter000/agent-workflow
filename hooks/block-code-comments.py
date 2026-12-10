#!/usr/bin/env python3
import json
import os
import re
import subprocess
import sys
from collections import Counter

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
TEST_FILE = re.compile(r"/(?:tests?|__tests__|e2e)/|\.(?:test|spec)\.[a-z]+$")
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


def kinds_for(path):
    name = os.path.basename(path)
    if ".figma." in name:
        return None
    if name.startswith(".env"):
        return {HASH}
    return KINDS_BY_NAME.get(name) or KINDS_BY_EXT.get(os.path.splitext(name)[1].lower())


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


def added_comments(path, before, after):
    kinds = kinds_for(path)
    if not kinds:
        return []
    allowed_next_to = TEST_MARKERS_WITH_REASON if TEST_FILE.search(path) else None
    found_after = Counter(comments(after, kinds, allowed_next_to))
    return list((found_after - Counter(comments(before, kinds, allowed_next_to))).elements())


def check_edit():
    event = json.load(sys.stdin) or {}
    response = event.get("tool_response")
    path = (event.get("tool_input") or {}).get("file_path") or ""
    if not kinds_for(path) or not isinstance(response, dict) or "originalFile" not in response:
        return
    try:
        with open(path, encoding="utf-8", errors="replace") as file:
            after = file.read()
    except OSError:
        return
    added = added_comments(path, response["originalFile"] or "", after)
    if not added:
        return
    shown = ", ".join(f'"{body[:60]}"' for body in added[:3])
    print(json.dumps({
        "decision": "block",
        "reason": (
            f"New code comments in {os.path.basename(path)}: {shown}. Remove them in your next edit. "
            "If a comment explained the code, rewrite the code instead: rename, extract a well-named function, "
            "replace the number with a constant; put the reason in the commit message. "
            "If it is not a comment, or a tool reads it and this hook does not know that, tell the user."
        ),
    }, ensure_ascii=False))


def git(root, *args):
    return subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, errors="replace", check=True).stdout


def check_branch(base):
    root = git(".", "rev-parse", "--show-toplevel").strip()
    fork = git(root, "merge-base", base, "HEAD").strip()
    changes = [line.split("\t") for line in git(root, "diff", "--name-status", "-M", "--diff-filter=AMR", fork).splitlines()]
    changes += [["A", path] for path in git(root, "ls-files", "--others", "--exclude-standard").splitlines()]
    found = []
    for status, *paths in changes:
        old, new = paths[0], paths[-1]
        if not kinds_for(new):
            continue
        try:
            with open(os.path.join(root, new), encoding="utf-8", errors="replace") as file:
                after = file.read()
        except OSError:
            continue
        before = "" if status == "A" else git(root, "show", f"{fork}:{old}")
        found += [f"{new}: {body[:100]}" for body in added_comments("/" + new, before, after)]
    print("\n".join(found) or f"No new comments against {fork[:10]}.")
    return 1 if found else 0


if sys.argv[1:2] == ["--branch"] and len(sys.argv) == 3:
    try:
        sys.exit(check_branch(sys.argv[2]))
    except subprocess.CalledProcessError as error:
        sys.exit(f"git {' '.join(error.cmd[3:])}: {error.stderr.strip()}")
check_edit()

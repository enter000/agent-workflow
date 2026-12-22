#!/usr/bin/env python3
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

HOOK = Path(__file__).with_name("block-code-comments.py")
MISSING = object()


def check(name, after, before=None, original=MISSING):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(after)
        response = {"filePath": str(path)}
        if original is MISSING:
            response["originalFile"] = before
        done = subprocess.run([str(HOOK)], text=True, capture_output=True, check=True, input=json.dumps(
            {"tool_name": "Write", "tool_input": {"file_path": str(path)}, "tool_response": response}))
    return json.loads(done.stdout)["decision"] if done.stdout.strip() else None


class BlockCodeComments(unittest.TestCase):
    def test_line_comment_in_ts_is_reported(self):
        self.assertEqual(check("a.ts", "const a = 1 // why\n"), "block")

    def test_jsx_block_comment_is_reported(self):
        self.assertEqual(check("a.tsx", "<div>{/* header */}</div>", "<div></div>"), "block")

    def test_css_block_comment_is_reported(self):
        self.assertEqual(check("a.css", ".a { color: red; } /* brand */"), "block")

    def test_html_comment_is_reported(self):
        self.assertEqual(check("a.html", "<p>Hi</p>\n<!-- footer -->"), "block")

    def test_python_hash_comment_is_reported(self):
        self.assertEqual(check("a.py", "x = 1  # counter\n"), "block")

    def test_php_hash_comment_is_reported(self):
        self.assertEqual(check("a.php", "<?php\n$a = 1; # counter\n"), "block")

    def test_tool_directives_pass(self):
        code = ("#!/usr/bin/env node\n// eslint-disable-next-line no-console\n// @ts-expect-error legacy\n"
                "/* webpackChunkName: \"x\" */\n/** @api {get} /users */\n")
        self.assertIsNone(check("a.ts", code))

    def test_test_environment_pragma_passes(self):
        self.assertIsNone(check("a.test.ts", "/** @vitest-environment jsdom */\n// @jest-environment node\n"))

    def test_template_directives_in_html_pass(self):
        html = ("<!-- @tx-process:include _header.html -->\n<!-- /@tx-process -->\n"
                "<!-- build:js app.js -->\n<!-- endbuild -->\n<!--#include virtual=\"/f.html\" -->")
        self.assertIsNone(check("a.html", html))

    def test_comment_markers_inside_strings_pass(self):
        code = "const url = 'https://x.ru//a'\nconst c = \"#fff /* no */\"\nconst t = `// ${a}`\n"
        self.assertIsNone(check("a.ts", code))

    def test_escaped_slashes_in_regex_pass(self):
        code = "const t = s.replace(/\\/\\*[\\s\\S]*?\\*\\//g, '')\nconst p = s.replace(/^\\/*/, '')\n"
        self.assertIsNone(check("a.mjs", code))

    def test_urls_in_css_pass(self):
        css = (".a { background: url(https://x.ru/i.png); }\n.b { background: url(//cdn.x.ru/i.png); }\n"
               ".c { background: url(data:image/png;base64,AA//BB==); }")
        self.assertIsNone(check("a.scss", css))

    def test_css_color_in_php_template_passes(self):
        self.assertIsNone(check("a.php", "<style>\n.a { color: #fff; }\n</style>\n<?php echo 1;\n"))

    def test_php_attribute_passes(self):
        self.assertIsNone(check("a.php", "<?php\n#[Route('/x')]\nfunction f() {}\n"))

    def test_shell_parameter_hash_passes(self):
        self.assertIsNone(check("a.sh", "echo $# ${#name} ${path#*/}\n"))

    def test_comments_already_in_file_pass(self):
        before = "// legacy note\nconst a = 1\n"
        self.assertIsNone(check("a.ts", "// legacy note\nconst a = 2\n", before))
        self.assertEqual(check("a.ts", "// legacy note\nconst a = 1 // new\n", before), "block")

    def test_non_code_files_pass(self):
        self.assertIsNone(check("README.md", "# Title\n// text"))
        self.assertIsNone(check("a.json", "{\"a\": \"// x\"}"))

    def test_code_connect_metadata_passes(self):
        self.assertIsNone(check("Button.figma.ts", "// url=https://figma.com/x\n"))

    def test_test_files_allow_a_reason_next_to_a_skipped_or_masked_check(self):
        test = "app/tests/visual/pages.ts"
        mask = "{\n  // the ribbon moves by itself\n  // a different distance each run\n  mask: ['.ribbon'],\n}\n"
        skeleton = "{ /* map script is blocked */ staticSkeleton: true }\n"
        skip = "test.skip(isMobile, 'desktop only'); // tabs exist on desktop only\n"
        swallowed = "await banner.click().catch(() => {}); // banner is optional\n"
        for code in (mask, skeleton, skip, swallowed):
            self.assertIsNone(check(test, code))
        self.assertIsNone(check("app/src/a.spec.ts", mask))

    def test_test_files_report_other_comments(self):
        self.assertEqual(check("app/tests/pages/calc.spec.ts", "// Open days dropdown\nawait page.click('.days')\n"), "block")
        self.assertEqual(check("app/src/a.ts", "// why\nmask: ['.x'],\n"), "block")

    def test_nunjucks_comment_is_reported(self):
        self.assertEqual(check("a.njk", "<div>{# counter #}</div>"), "block")
        self.assertEqual(check("a.njk", "{#- trimmed -#}\n"), "block")

    def test_nunjucks_template_without_comments_passes(self):
        njk = "{% set color = '#fff' %}\n<a href=\"#top\" class=\"{{ cls }}\">{{ 'Наверх' }}</a>\n"
        self.assertIsNone(check("a.njk", njk))
        self.assertIsNone(check("a.njk", "{# old #}\n<p>new</p>", "{# old #}\n<p>old</p>"))

    def test_script_without_extension_is_read_by_its_shebang(self):
        for shebang in ("#!/bin/bash", "#!/usr/bin/env bash", "#!/bin/sh -e", "#!/usr/bin/python3.11"):
            self.assertEqual(check("deploy", f"{shebang}\nrun  # why\n"), "block", shebang)
        self.assertEqual(check("cli", "#!/usr/bin/env -S node --no-warnings\nrun(); // why\n"), "block")

    def test_help_text_of_a_make_target_passes_and_other_make_comments_do_not(self):
        self.assertIsNone(check("Makefile", "ready: db-up ## Wait for the server\n\t./wait\n"))
        self.assertEqual(check("Makefile", "# why\nready:\n\t./wait\n"), "block")
        self.assertEqual(check("Makefile", "PORT:=80 # why\n"), "block")

    def test_file_without_extension_and_shebang_passes(self):
        self.assertIsNone(check("LICENSE", "# MIT\n"))

    def test_unknown_response_shape_passes(self):
        self.assertIsNone(check("a.ts", "// old comment\n", original=None))

    def test_hook_source_has_no_comments(self):
        self.assertIsNone(check("check.py", HOOK.read_text()))


def run_git(folder, *args):
    subprocess.run(["git", "-C", folder, "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True, capture_output=True)


def branch_check(files_on_main, change):
    with tempfile.TemporaryDirectory() as folder:
        run_git(folder, "init", "-q", "-b", "main")
        for name, text in files_on_main.items():
            path = Path(folder) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        run_git(folder, "add", ".")
        run_git(folder, "commit", "-q", "-m", "base")
        run_git(folder, "checkout", "-q", "-b", "feature")
        change(Path(folder))
        done = subprocess.run([str(HOOK), "--branch", "main"], cwd=folder, text=True, capture_output=True)
        return done.returncode, done.stdout.strip().splitlines()


def commit_check(command, base=None, change=None, cwd=None):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder) / "app"
        root.mkdir()
        run_git(str(root), "init", "-q", "-b", "main")
        run_git(str(root), "config", "user.name", "t")
        run_git(str(root), "config", "user.email", "t@t")
        for name, text in (base or {"a.ts": "const a = 1;\n"}).items():
            (root / name).write_text(text)
        run_git(str(root), "add", ".")
        run_git(str(root), "commit", "-q", "-m", "base")
        for name, text in (change or {"a.ts": "const a = 1; // why\n"}).items():
            (root / name).write_text(text)
        subprocess.run(["bash", "-c", command], cwd=cwd or folder, check=True, capture_output=True, env={**os.environ, "TOP": folder})
        done = subprocess.run([str(HOOK)], text=True, capture_output=True, check=True, env={**os.environ, "TOP": folder}, input=json.dumps(
            {"tool_name": "Bash", "cwd": cwd or folder, "tool_input": {"command": command}, "tool_response": {"stdout": ""}}))
    return json.loads(done.stdout)["reason"] if done.stdout.strip() else None


class CommitTest(unittest.TestCase):
    def test_commit_with_a_new_comment_is_reported_wherever_the_command_runs_it(self):
        for command in (
            "cd app && git add . && git commit -q -m change",
            "git -C app add . && git -C app commit -q -m change",
            "R=app; cd $R; git commit -qam change",
            'cd "$TOP/app" && git -c core.abbrev=8 commit -qam change && git status',
            "(cd app; git commit -qam change)",
        ):
            self.assertIn('a.ts: "why"', commit_check(command) or "", command)

    def test_file_written_by_the_same_command_is_reported(self):
        command = "cd app && printf '#!/bin/bash\\nrun # why\\n' > deploy && git add deploy && git commit -q -m change"
        self.assertIn('deploy: "why"', commit_check(command) or "")

    def test_every_commit_of_the_command_is_checked(self):
        command = "cd app && git commit -qam one && echo 'const b = 1;' > b.ts && git add b.ts && git commit -q -m two"
        self.assertIn('a.ts: "why"', commit_check(command) or "")

    def test_comments_that_were_there_before_pass(self):
        self.assertIsNone(commit_check(
            "cd app && git commit -qam change",
            {"a.ts": "// old\nconst a = 1;\n"}, {"a.ts": "// old\nconst a = 2;\n"}))

    def test_what_is_left_out_of_the_commit_passes(self):
        self.assertIsNone(commit_check(
            "cd app && git add b.ts && git commit -q -m change",
            change={"a.ts": "const a = 1; // why\n", "b.ts": "const b = 1;\n"}))

    def test_amended_commit_without_the_comment_passes(self):
        command = "cd app && git commit -qam change && echo 'const a = 2;' > a.ts && git commit -qa --amend --no-edit"
        self.assertIsNone(commit_check(command))

    def test_merge_and_old_commits_pass(self):
        merge = "cd app && git checkout -qb side && git commit -qam change && git checkout -q main && git merge -q --no-ff side -m merge"
        self.assertIsNone(commit_check(merge))
        self.assertIsNone(commit_check("cd app && GIT_COMMITTER_DATE='2026-01-01T00:00:00Z' git commit -qam change"))

    def test_committed_file_with_a_russian_name_is_reported(self):
        command = "cd app && git add . && git commit -q -m change"
        self.assertIn('новый.ts: "why"', commit_check(command, change={"новый.ts": "const a = 1; // why\n"}) or "")

    def test_commands_without_a_commit_pass(self):
        self.assertIsNone(commit_check("cd app && git status && git log -1 --format=%s"))

    def test_folder_that_is_not_a_repository_passes(self):
        self.assertIsNone(commit_check("git commit -m change || true"))


class BranchTest(unittest.TestCase):
    def test_new_comments_of_the_branch_are_listed(self):
        def change(root):
            (root / "a.ts").write_text("// eslint-disable-next-line\nconst a = 1; // why\n")
            (root / "c.py").write_text("# note\nx = 1\n")
            run_git(str(root), "add", "a.ts")
            run_git(str(root), "commit", "-q", "-m", "change")

        code, lines = branch_check({"a.ts": "const a = 1;\n"}, change)
        self.assertEqual((code, sorted(lines)), (1, ["a.ts: why", "c.py: note"]))

    def test_files_with_russian_names_are_listed(self):
        def change(root):
            (root / "старый.ts").write_text("const a = 1; // changed\n")
            (root / "новый.ts").write_text("const b = 1; // new\n")

        code, lines = branch_check({"старый.ts": "const a = 1;\n"}, change)
        self.assertEqual((code, sorted(lines)), (1, ["новый.ts: new", "старый.ts: changed"]))

    def test_renamed_file_keeps_its_old_comments(self):
        def change(root):
            run_git(str(root), "mv", "old.js", "new.js")

        code, lines = branch_check({"old.js": "// old\nconst o = 1;\n"}, change)
        self.assertEqual(code, 0)

    def test_reason_next_to_a_skipped_check_in_a_repository_test_folder_passes(self):
        def change(root):
            (root / "tests" / "b.spec.ts").write_text("test.skip(isMobile); // desktop only\n")

        code, lines = branch_check({"tests/b.spec.ts": "test('x', run)\n"}, change)
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()

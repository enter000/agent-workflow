import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import plugin from "./english-commits.js";

const COMMIT = /commit message must be in English/;
const TITLE = /title must be in English/;

const stopped = [
  [COMMIT, 'git commit -m "тест"'],
  [COMMIT, 'git commit -am "тест"'],
  [COMMIT, "git commit -m'тест'"],
  [COMMIT, 'git commit --message="тест"'],
  [COMMIT, 'git commit -m "Fix it" -m "потому что"'],
  [COMMIT, 'git -C /a/b commit -m "тест"'],
  [COMMIT, 'git -c user.name="A B" commit -m "тест"'],
  [COMMIT, 'git --no-pager commit -m "тест"'],
  [COMMIT, 'git --git-dir /a/.git commit -m "тест"'],
  [COMMIT, '/usr/bin/git commit -m "тест"'],
  [COMMIT, 'GIT_AUTHOR_DATE=2026-01-01 git commit -m "тест"'],
  [COMMIT, 'cd /a\ngit commit -m "тест"'],
  [COMMIT, 'git add a; git commit --amend -m "тест"'],
  [COMMIT, 'git commit -m "ok" && git commit -m "тест"'],
  [COMMIT, 'if true; then git commit -m "тест"; fi'],
  [COMMIT, "# don't stop here\ngit commit -m 'тест'"],
  [COMMIT, "git commit -F - <<'M'\nтест\nM"],
  [COMMIT, "git commit -F - <<'M' && git push\nтест\nM"],
  [COMMIT, "git commit -m \"$(cat <<'EOF'\nFix \"a; b\" case\n\nпотому что\nEOF\n)\""],
  [COMMIT, 'glab mr merge 1 --squash --squash-message "тест" --yes'],
  [COMMIT, 'gh pr merge 1 --squash --subject "тест"'],
  [TITLE, 'glab mr create --title "Task-1: Чипсы" --description "x"'],
  [TITLE, 'glab mr create -t "Чипсы" --yes'],
  [TITLE, 'glab -R group/app mr create --title="Чипсы"'],
  [TITLE, 'glab mr update 5 --title "Чипсы"'],
  [TITLE, 'git push && glab mr create \\\n  --fill \\\n  --title "Чипсы"'],
  [TITLE, 'gh pr create --title "Чипсы" --body "x"'],
  [TITLE, 'gh pr edit 5 --title "Чипсы"'],
  [TITLE, 'glab api -X PUT "projects/:id/merge_requests/5" -f title="Чипсы"'],
  [TITLE, 'glab api -X PUT "projects/:id/merge_requests/5" --field=title="Чипсы"'],
  [TITLE, 'glab mr create -t"Чипсы"'],
  [TITLE, 'git push -o merge_request.create -o merge_request.title="Чипсы"'],
  [TITLE, 'git push --push-option=merge_request.title="Чипсы"'],
  [TITLE, 'TITLE="Чипсы"; glab mr create --title "$TITLE"'],
  [TITLE, 'export TITLE="Чипсы" && glab mr create --title "${TITLE}"'],
  [COMMIT, 'git merge --no-ff feature -m "Слияние"'],
  [COMMIT, 'echo "Тест" | git commit -F -'],
  [COMMIT, "cat <<'EOF' | git commit -F -\nТест\nEOF"],
  [COMMIT, "cat <<'EOF' |\nТест\nEOF\ngit commit -F -"],
  [COMMIT, 'git commit -F - <<< "Тест"'],
  [COMMIT, "git commit -F <(echo 'Тест')"],
  [COMMIT, "MSG=$(cat <<'EOF'\nТест\nEOF\n)\ngit commit -m \"$MSG\""],
  [COMMIT, "bash -c \"git commit -m 'Тест'\""],
  [COMMIT, "bash <<'EOF'\ngit commit -m 'Тест'\nEOF"],
  [COMMIT, 'OUT="$(git commit -m "Тест" 2>&1)"'],
  [COMMIT, 'timeout 30 git commit -m "Тест"'],
  [COMMIT, '(cd app && git commit -m "Тест")'],
  [COMMIT, 'save() { git commit -m "Тест"; }; save'],
  [COMMIT, 'git commit -m "Draw the timeline in its own «Лента» tab"'],
  [COMMIT, 'cat <<< "test"\ngit commit -m "Тест"'],
  [COMMIT, 'echo $((1<<3))\ngit commit -m "Тест"'],
  [COMMIT, "git commit -m $'Don\\'t crash, тест'"],
];

const passed = [
  'git commit -m "test"',
  'git commit -m "x" && echo привет',
  'git commit -m "x"\necho привет',
  'git commit -m "x" -- "файл.txt"',
  'git commit --author="Иван <i@example.com>" -m "x"',
  "cat > note.txt <<'M'\nтест\nM\ngit commit -m 'x'",
  'git log --grep="тест"',
  "git show commit:файл",
  'echo "git commit: тест"',
  'glab mr create --title "Add chips" --description "Что делали: чипсы"',
  "glab mr create --title \"Add chips\" --description \"$(cat <<'EOF'\n## Что делали\n\n- \"чипсы\"; --title Чипсы\nEOF\n)\"",
  "glab mr merge 1 --squash --yes",
  'glab mr note 5 -m "поправил"',
  'glab issue create --title "Баг"',
  'glab api "projects/:id/issues" -f title="Баг"',
  'glab api "projects/1/issues" -f title="Баг" -f description="https://gitlab.example.com/a/b/-/merge_requests/5"',
  'gh api repos/o/r/issues -f title="Баг" -f body="https://api.github.com/repos/o/r/pulls/5"',
  'git commit -m "Update docs" docs/Описание.md',
  'git commit docs/Описание.md -m "Update docs"',
  'git commit --only "docs/Описание.md" -m "Update docs"',
  'git commit -F "/Users/ivan/Проекты/app/msg.txt"',
  'git commit -m "Fix" >> лог.txt',
  'git commit -m "Fix" 2>&1 | tee лог.txt',
  'git commit -m "Fix" &> лог.txt',
  "git commit -m $'Don\\'t crash' && echo 'готово'",
  'git commit -F - <<< "fix"\necho "готово"',
  'git commit -m "$(printf "it\'s done")" && echo "готово"',
  "cat > run.sh <<\\EOF\ngit commit -m 'тест'\nEOF",
  "cat > doc.md <<'EOF'\n  EOF\ngit commit -m 'тест'\nEOF",
  "cat > a.js <<\\EOF\nconstructor() {} // тест\nEOF",
  "cat <<'EOF' | (cd app && glab mr update 5 --description -)\nописание\nEOF\ngit commit -m 'Fix'",
  "(cd app && cat > note.md) <<'EOF'\nтекст\nEOF\ngit commit -m 'Add note'",
  'toString "тест"',
  "__proto__ тест",
  'echo "тест',
  "git commit -F - <<'EOF'",
  "",
];

for (const [message, command] of stopped) {
  test(`stops: ${JSON.stringify(command)}`, () => assert.match(plugin.problem(command) ?? "", message));
}

for (const command of passed) {
  test(`lets through: ${JSON.stringify(command)}`, () => assert.equal(plugin.problem(command), null));
}

test("names the text it found", () => {
  assert.match(plugin.problem('git commit -m "Fix the \u0441ache of the list"'), /Cyrillic found in: "\u0441ache"$/);
});

test("reads a long command quickly", () => {
  const heredoc = `cat > a.txt <<'EOF'\n${"строка текста\n".repeat(50_000)}EOF\ngit commit -m "x"`;
  const doubling = `A=тест; ${"A=$A$A; ".repeat(60)}git status`;
  const started = performance.now();
  assert.equal(plugin.problem(heredoc), null);
  assert.equal(plugin.problem(doubling), null);
  assert.ok(performance.now() - started < 2000);
});

const claudeHook = (command) =>
  spawnSync(process.execPath, [fileURLToPath(new URL("./hooks/claude-code.js", import.meta.url))], {
    input: JSON.stringify({ tool_name: "Bash", tool_input: { command } }),
    encoding: "utf8",
  });

test("the Claude Code hook stops the command with exit code 2 and the reason", () => {
  const { status, stderr } = claudeHook('git commit -m "тест"');
  assert.equal(status, 2);
  assert.match(stderr, COMMIT);
});

test("the Claude Code hook lets an English commit through", () => {
  const { status, stderr } = claudeHook('git commit -m "test"');
  assert.equal(status, 0);
  assert.equal(stderr, "");
});

test("the OpenCode V2 plugin throws before the command runs", async () => {
  let before;
  const hook = async (name, callback) => {
    if (name === "execute.before") before = callback;
  };
  await plugin.setup({ tool: { hook } });
  assert.throws(() => before({ tool: "bash", input: { command: 'git commit -m "тест"' } }), COMMIT);
  before({ tool: "bash", input: { command: 'git commit -m "test"' } });
  before({ tool: "read", input: { filePath: "файл" } });
});

test("the OpenCode V1 plugin throws before the command runs", async () => {
  const before = (await plugin.server())["tool.execute.before"];
  await assert.rejects(before({ tool: "bash" }, { args: { command: 'git commit -m "тест"' } }), COMMIT);
  await before({ tool: "bash" }, { args: { command: 'git commit -m "test"' } });
});

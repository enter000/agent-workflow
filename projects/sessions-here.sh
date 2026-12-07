#!/bin/bash
# Prints other live Claude Code sessions started in the current working tree, one per line; nothing means none.
# shortcut: a session started in another folder is not seen; the branch check before each commit covers that.
top=$(git rev-parse --show-toplevel 2>/dev/null || pwd -P)
me=$$
while [ "$me" -gt 1 ] && [ ! -f ~/.claude/sessions/$me.json ]; do me=$(ps -o ppid= -p "$me" | tr -d ' '); done
for f in ~/.claude/sessions/*.json; do
  pid=$(basename "$f" .json)
  [ "$pid" != "$me" ] && kill -0 "$pid" 2>/dev/null || continue
  cwd=$(sed -n 's/.*"cwd":"\([^"]*\)".*/\1/p' "$f")
  [ "$(git -C "$cwd" rev-parse --show-toplevel 2>/dev/null || echo "$cwd")" = "$top" ] || continue
  echo "$pid $(sed -n 's/.*"name":"\([^"]*\)".*/\1/p' "$f") $(sed -n 's/.*"status":"\([^"]*\)".*/\1/p' "$f")"
done

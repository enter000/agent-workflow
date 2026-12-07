#!/bin/bash
# Prints the card path for the current folder's project, or "no card: <key>".
root=${WORKFLOW_HOME:-$HOME/.workflow}
key=$(git remote get-url origin 2>/dev/null | sed -E 's#^[a-z+]+://[^/]+/##; s#^[^/]*:##; s#\.git$##')
[ -n "$key" ] || key=$(dirname "$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null || echo "$PWD/.")")
card=$(grep -lF -- "**Remote:** \`$key\`" "$root"/projects/*/card.md 2>/dev/null)
echo "${card:-no card: $key}"

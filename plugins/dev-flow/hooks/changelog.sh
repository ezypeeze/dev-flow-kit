#!/usr/bin/env bash
# SessionStart (G66, B16, G100): one line when the kit has an [install] change this machine has not applied, one
# when a release marked repos changed the docs layout since repo-context wrote this repo's (its index names the version),
# and one when a repo inside an org has no kit docs yet, unless the org's docs.nudge is false or the repo opted out. A worktree is checked through its main checkout.
state=${XDG_CONFIG_HOME:-$HOME/.config}/dev-flow-kit/state.json
log=${CLAUDE_PLUGIN_ROOT:-$(dirname "$0")/..}/CHANGELOG.md
[ -f "$state" ] || [ ! -f "${state%/*/*}/agents-dev-flow-kit/state.json" ] || { echo "The dev flow kit was renamed: run the install command from the kit's README again."; exit 0; } # G134
{ [ -f "$state" ] && [ -f "$log" ]; } || exit 0
top=$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null) && top=${top%/.git} &&
  m=$(grep -hoE '(docs-layout|dev-flow docs): ([0-9][0-9A-Za-z.-]*|none)' "$top/AGENTS.md" "$top/CLAUDE.local.md" 2>/dev/null | head -1 | sed 's/.*: //')
# The neutral marker, the old one, or none: a repo whose docs the user declined, so it is never nudged (G144).
if [ -n "${top:-}" ] && [ -z "${m:-}" ]; then # the org folder is found above the repo; the org's own config repo is not a code repo
  d=$top; while [ "$d" != / ] && [ ! -f "$d/.claude/org.yaml" ]; do d=$(dirname "$d"); done
  [ "$d" != / ] && [ "$d" != "$top" ] && [ "$(yq '.docs.nudge' "$d/.claude/org.yaml" 2>/dev/null)" != false ] &&
    echo "This repo has no dev flow kit docs yet: run /dev-flow:onboard repo here, or say the docs stay out and it writes docs-layout: none to CLAUDE.local.md."
fi
[ -n "${m:-}" ] && [ "$m" != none ] && r=$(awk -v m="$m" 'index($0, "## [" m "]") == 1 || index($0, "## " m " ") == 1 { exit } /\*\*repos:\*\*/ { n++ } END { print n + 0 }' "$log") &&
  [ "$r" -gt 0 ] && echo "The dev flow kit changed how repo docs are laid out ($r change(s) since this repo's): run /dev-flow:onboard repo here."
seen=$(jq -r '.changelog // 0' "$state" 2>/dev/null) || exit 0
new=$(( $(grep -c '^[-*] ' "$log") - seen ))
[ "$new" -gt 0 ] || exit 0
n=$(grep '^[-*] ' "$log" | head -n "$new" | grep -cE '\[install\]|\*\*install:\*\*')
[ "$n" -eq 0 ] || echo "The dev flow kit has $n change(s) that need install.sh: run the install command from the kit's README again."
exit 0

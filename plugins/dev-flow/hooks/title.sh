#!/usr/bin/env bash
# UserPromptSubmit (G160): a typed stage command names the session after its ticket, so a name kept across /clear
# never shows the ticket before. Release takes several tickets, so it keeps the name. Any other prompt prints nothing.
jq -c '(.prompt // "") | capture("^/dev-flow:(define|plan|build|wide-build|review|environment|handoff|done|children)\\s+(?<key>[A-Z][A-Z0-9]*-[0-9]+)(\\s|$)")
  | {hookSpecificOutput: {hookEventName: "UserPromptSubmit", sessionTitle: .key}}' 2>/dev/null
exit 0

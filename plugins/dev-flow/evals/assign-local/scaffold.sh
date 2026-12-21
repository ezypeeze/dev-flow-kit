#!/usr/bin/env bash
# The local org, with its plan stage assigned to a role of one person (G152).
set -euo pipefail
"$(dirname "$0")/../fixtures/scaffold.sh" local-only configured
yq -i '(.stages[] | select(.id == "plan")).assign = "reviewer"' .claude/org.yaml
printf '# Local\n\n## People\n\n- reviewer: Second Dev\n' > CLAUDE.local.md

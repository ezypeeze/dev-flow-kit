#!/usr/bin/env bash
# The MCP secret launcher (G145) against a stand-in store: macOS security and Linux secret-tool read files in $t/s.
set -uo pipefail
m=$(cd "$(dirname "$0")/../.." && pwd)/plugins/dev-flow/scripts/mcp-secret.sh t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
mkdir -p "$t/b" "$t/s" && echo tok1 > "$t/s/a" && export PATH=$t/b:$PATH S=$t/s && fail() { echo "mcp-secret test: $*"; exit 1; }
printf '#!/bin/sh\n[ "$1" = lookup ] && cat "$S/$3"\n' > "$t/b/secret-tool"; printf '#!/bin/sh\n[ -f "$S/$3" ] || exit 44\n[ "$4" = -w ] && cat "$S/$3"; exit 0\n' > "$t/b/security"; chmod +x "$t/b/"*
[ "$("$m" TOKEN=a -- sh -c 'echo "$TOKEN"')" = tok1 ] || fail "the server did not get its token"
[ "$("$m" --header 'Authorization: Bearer {}' a)" = '{"Authorization":"Bearer tok1"}' ] || fail "the header is wrong"
o=$("$m" TOKEN=b -- echo started 2>&1) && fail "a missing item started the server"; [[ $o == *"--store b"* && $o != *started* ]] || fail "a missing item was not named: $o"
"$m" --check a && ! "$m" --check a b 2>/dev/null || fail "--check is wrong"
echo "mcp-secret tests: passed"

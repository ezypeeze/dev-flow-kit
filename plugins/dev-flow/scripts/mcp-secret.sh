#!/usr/bin/env bash
# Starts an MCP server with its tokens from the system's secret store (G145): the macOS Keychain, or the Secret Service
# through secret-tool elsewhere. A value goes only into the server's environment or a header, never to a file or a log.
#   mcp-secret VAR=<item> [VAR=<item> ...] -- <command> [args ...]   start a stdio server with VAR set
#   mcp-secret --header '<Name>: <text with {}>' <item>              print one header as JSON, for headersHelper
#   mcp-secret --check <item> ...                                     exit 1, naming each item the store lacks
#   mcp-secret --store <item>                                         ask for the value, hidden, and keep it
set -uo pipefail
mac() { [ "$(uname)" = Darwin ]; }
get() { if mac; then security find-generic-password -s "$1" -w 2>/dev/null; else secret-tool lookup service "$1" 2>/dev/null; fi; }
has() { if mac; then security find-generic-password -s "$1" >/dev/null 2>&1; else [ -n "$(get "$1")" ]; fi; }
need() { local v; v=$(get "$1") && [ -n "$v" ] && printf '%s' "$v" && return
  echo "mcp-secret: no item $1 in the system's secret store; add it with: mcp-secret --store $1" >&2; exit 1; }
case ${1:-} in
  --check) shift; m=0; for s; do has "$s" || { echo "mcp-secret: missing $s" >&2; m=1; }; done; exit "$m" ;;
  --store) [ -n "${2:-}" ] || exit 2
    if mac; then security add-generic-password -U -s "$2" -a "${USER:-dev-flow-kit}" -w; else secret-tool store --label="$2" service "$2"; fi; exit ;;
  --header) [ $# -eq 3 ] || exit 2; v=$(need "$3") || exit 1; t=${2#*:}; t=${t# }
    jq -cn --arg k "${2%%:*}" --arg v "${t//\{\}/$v}" '{($k): $v}'; exit ;;
esac
while [ $# -gt 0 ] && [ "$1" != -- ]; do
  [[ $1 =~ ^[A-Za-z_][A-Za-z0-9_]*=.+ ]] || { echo "mcp-secret: expected VAR=<item> before --, got $1" >&2; exit 2; }
  v=$(need "${1#*=}") || exit 1; export "${1%%=*}=$v"; shift
done
[ "${1:-}" = -- ] && shift; [ $# -gt 0 ] || { echo "mcp-secret: no command after --" >&2; exit 2; }
exec "$@"

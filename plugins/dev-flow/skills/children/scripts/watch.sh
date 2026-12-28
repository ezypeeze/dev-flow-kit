#!/usr/bin/env bash
# Waits until a background session stops working, then prints every session's state, one <id>=<state> per line (G167).
#   watch.sh <id>=<state last seen>...
# A session the user answered goes back to "working" in silence: only leaving it is news. "gone" is a removed session.
[ $# -gt 0 ] || { echo "usage: watch.sh <id>=<state>..." >&2; exit 2; }
seen=("$@") misses=0
while :; do
  if ! all=$(claude agents --json --all 2>/dev/null | jq -ec 'map(select(.id) | {key: .id, value: (.state // "gone")}) | from_entries' 2>/dev/null); then
    misses=$((misses + 1)); [ "$misses" -lt 10 ] || { echo "watch.sh: claude agents gave no answer 10 times" >&2; exit 1; }
    sleep "${WATCH_EVERY:-10}"; continue
  fi
  misses=0 news=0
  for i in "${!seen[@]}"; do
    id=${seen[$i]%%=*} was=${seen[$i]#*=}
    now=$(jq -r --arg id "$id" '.[$id] // "gone"' <<<"$all")
    [ "$now" = "$was" ] || [ "$now" = working ] || news=1
    seen[i]="$id=$now"
  done
  [ "$news" -eq 0 ] || { printf '%s\n' "${seen[@]}"; exit 0; }
  sleep "${WATCH_EVERY:-10}"
done

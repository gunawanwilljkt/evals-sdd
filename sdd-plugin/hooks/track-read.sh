#!/usr/bin/env bash
# SDD evidence-read tracker (PostToolUse on Read).
# Reads JSON from stdin (Claude Code hook contract):
#   { "hook_event_name": "PostToolUse", "tool_name": "Read",
#     "tool_input": { "file_path": "..." } }
#
# Increments .sdd/state/.evidence-reads when a Read targets a tracked path.

set -euo pipefail

INPUT="$(cat)"

parse() {
  python3 -c "
import json, sys
try:
  d = json.loads('''${INPUT//\'/\\\'}''')
  v = d
  for key in '$1'.split('.'):
    if v is None: break
    v = v.get(key) if isinstance(v, dict) else None
  print(v if v is not None else '')
except Exception:
  print('')
"
}

TOOL="$(parse tool_name)"
PATH_ARG="$(parse tool_input.file_path)"

if [[ "$TOOL" != "Read" ]]; then
  exit 0
fi

if [[ -z "$PATH_ARG" ]]; then
  exit 0
fi

# Tracked: anything under .sdd/runs/*/evidence/ OR a verdict file.
if [[ "$PATH_ARG" =~ \.sdd/runs/[^/]+/[^/]+/(evidence/|latest\.json) ]]; then
  mkdir -p ".sdd/state"
  COUNTER_FILE=".sdd/state/.evidence-reads"
  COUNT="$(cat "$COUNTER_FILE" 2>/dev/null || echo 0)"
  echo "$((COUNT + 1))" > "$COUNTER_FILE"
fi

exit 0

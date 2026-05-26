#!/usr/bin/env bash
# SDD verify-gate hook (PreToolUse on Write/Edit).
#
# Reads JSON from stdin (Claude Code hook contract):
#   {
#     "hook_event_name": "PreToolUse",
#     "tool_name": "Write" | "Edit",
#     "tool_input": { "file_path": "...", ... },
#     "agent_type": "<subagent name if in subagent context>"
#   }
#
# Enforces:
#  1. Writes to verdict files (.sdd/runs/*/latest.json) require prior evidence Reads
#     AND only sdd-eval-runner may write.
#  2. Writes under .sdd/runs/<f>/<r>/evidence/ only from sdd-eval-runner.
#
# Exit 2 = block (stderr forwarded to Claude).
# Exit 0 = allow.

set -euo pipefail

# Read stdin JSON via Python (no jq dependency)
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
AGENT="$(parse agent_type)"
[[ -z "$AGENT" ]] && AGENT="orchestrator"

# Only intercept Write/Edit
if [[ "$TOOL" != "Write" && "$TOOL" != "Edit" ]]; then
  exit 0
fi

if [[ -z "$PATH_ARG" ]]; then
  exit 0
fi

# Invariant 1: writes to evidence directory
if [[ "$PATH_ARG" =~ \.sdd/runs/[^/]+/[^/]+/evidence/ ]]; then
  if [[ "$AGENT" != "sdd-eval-runner" ]]; then
    cat <<EOF >&2
[SDD verify-gate] Writes to evidence directory are restricted to sdd-eval-runner.
  Caller agent: $AGENT
  Path:         $PATH_ARG
  Reason: anti-collusion — evidence must come from runner output, not builders.
EOF
    exit 2
  fi
fi

# Invariant 2: writes to latest.json verdict file
if [[ "$PATH_ARG" =~ \.sdd/runs/[^/]+/[^/]+/latest\.json$ ]]; then
  if [[ "$AGENT" != "sdd-eval-runner" ]]; then
    cat <<EOF >&2
[SDD verify-gate] Verdict file writes restricted to sdd-eval-runner.
  Caller agent: $AGENT
  Path:         $PATH_ARG
EOF
    exit 2
  fi

  COUNTER_FILE=".sdd/state/.evidence-reads"
  COUNT="$(cat "$COUNTER_FILE" 2>/dev/null || echo 0)"
  if (( COUNT < 1 )); then
    cat <<EOF >&2
[SDD verify-gate] Verdict write blocked: no evidence Read seen since last gated write.
  Open at least one evidence file (screenshot, log) via Read before writing the verdict.
  Counter: $COUNTER_FILE = $COUNT
EOF
    exit 2
  fi
  # Reset on a successful gated write
  echo 0 > "$COUNTER_FILE"
fi

exit 0

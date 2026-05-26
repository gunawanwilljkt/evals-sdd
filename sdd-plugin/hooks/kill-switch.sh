#!/usr/bin/env bash
# SDD kill-switch hook (PreToolUse).
# Halts all tool calls while .sdd/state/AGENT_STOP exists.
# Operator emergency brake: `touch .sdd/state/AGENT_STOP`.

set -euo pipefail

if [[ -f ".sdd/state/AGENT_STOP" ]]; then
  cat <<EOF >&2
[SDD kill-switch] .sdd/state/AGENT_STOP is present. All tool calls halted.
Remove the file to resume: rm .sdd/state/AGENT_STOP
EOF
  exit 2  # PreToolUse exit-2 blocks the tool call
fi

exit 0

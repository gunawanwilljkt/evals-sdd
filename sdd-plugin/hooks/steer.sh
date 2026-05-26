#!/usr/bin/env bash
# SDD steer hook (UserPromptSubmit).
# If .sdd/state/STEER.md exists, prepend its contents to the user prompt,
# then delete the file (read-once semantics).
#
# Output to stdout is captured by Claude Code and appended to the user message.

set -euo pipefail

STEER_FILE=".sdd/state/STEER.md"

if [[ ! -f "$STEER_FILE" ]]; then
  exit 0
fi

# Emit the steer content (will be merged into the user prompt)
echo "<sdd-steer>"
cat "$STEER_FILE"
echo "</sdd-steer>"

# Read-once: delete after emit
rm -f "$STEER_FILE"

exit 0

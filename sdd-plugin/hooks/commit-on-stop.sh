#!/usr/bin/env bash
# SDD commit-on-stop hook (Stop event).
# Fires when the session ends. Materializes a handoff dossier so a fresh
# session can resume cleanly even if the model didn't voluntarily stop at a
# task boundary.
#
# Reads:
#   - cwd (must contain .sdd/ for this hook to do anything)
#   - PATH (must include sdd CLI; the plugin install puts bin/sdd on PATH)

set -euo pipefail

# Only run if SDD state exists
if [[ ! -d ".sdd" ]]; then
  exit 0
fi

# Materialize a safe handoff dossier
if command -v sdd >/dev/null 2>&1; then
  sdd handoff --safe 2>&1 | sed 's/^/[SDD commit-on-stop] /' >&2 || true
else
  echo "[SDD commit-on-stop] sdd CLI not on PATH; skipping handoff materialization" >&2
fi

# Commit any pending .sdd/ changes
if git rev-parse --git-dir >/dev/null 2>&1; then
  if ! git diff --quiet -- .sdd/ 2>/dev/null || ! git diff --cached --quiet -- .sdd/ 2>/dev/null; then
    git add .sdd/ 2>/dev/null || true
    git commit -m "[SDD-stop] session-end handoff" --no-verify 2>&1 | sed 's/^/[SDD commit-on-stop] /' >&2 || true
  fi
fi

exit 0

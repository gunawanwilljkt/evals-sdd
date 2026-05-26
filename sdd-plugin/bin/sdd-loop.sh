#!/usr/bin/env bash
# sdd-loop.sh — headless external orchestrator.
# Runs one /sdd-resume turn per fresh `claude -p` session, until the
# framework returns done/halted/escalate.
#
# This is the safest factory-mode topology: each turn has a clean context.
# State carries through the .sdd/handoff/current.md dossier.

set -euo pipefail

MAX_TURNS_PER_SESSION="${SDD_MAX_TURNS_PER_SESSION:-50}"
SLEEP_BETWEEN="${SDD_LOOP_SLEEP:-5}"
MAX_LOOP_ITERATIONS="${SDD_MAX_LOOP_ITER:-200}"

cd "$(dirname "$0")/../.."  # repo root

if [[ ! -d ".sdd" ]]; then
  echo "sdd-loop: no .sdd/ in $(pwd). Run /sdd-objective first." >&2
  exit 1
fi

iter=0
while (( iter < MAX_LOOP_ITERATIONS )); do
  iter=$((iter + 1))

  if [[ -f ".sdd/state/AGENT_STOP" ]]; then
    echo "sdd-loop: AGENT_STOP present; halting after $iter iterations."
    exit 0
  fi

  RESULT="$(sdd next 2>/dev/null || true)"
  ACTION="$(echo "$RESULT" | python3 -c "import json,sys; print(json.load(sys.stdin).get('action','?'))" 2>/dev/null || echo '?')"

  case "$ACTION" in
    done)
      echo "sdd-loop: all features done."
      exit 0
      ;;
    halted)
      echo "sdd-loop: halted."
      exit 0
      ;;
    escalate)
      echo "sdd-loop: escalation reached."
      echo "$RESULT"
      exit 0
      ;;
    gate-blocked)
      echo "sdd-loop: gate-blocked; human needed."
      echo "$RESULT"
      exit 0
      ;;
    spawn)
      # Run one turn in a fresh claude session.
      claude -p "/sdd-resume" --max-turns "$MAX_TURNS_PER_SESSION" \
        2>&1 | sed 's/^/[sdd-loop turn '"$iter"'] /' || true
      sleep "$SLEEP_BETWEEN"
      ;;
    *)
      echo "sdd-loop: unknown action '$ACTION'; raw output:"
      echo "$RESULT"
      exit 1
      ;;
  esac
done

echo "sdd-loop: hit MAX_LOOP_ITERATIONS=$MAX_LOOP_ITERATIONS without terminal state."
exit 1

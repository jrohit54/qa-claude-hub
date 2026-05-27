#!/usr/bin/env bash
# Pact Health Report — single-command runner
#
# Usage: ./run.sh [--recover-from <uuid>]
#
# Options:
#   --recover-from <uuid>   Rebuild history chain from a previously uploaded IQ report UUID.
#                           Delegates to: python3 scripts/fetch_history.py recover --seed-uuid <uuid>
#
# Env vars:
#   PACT_WORKDIR        Working directory for intermediate files (default: /tmp/pact-health-report)
#   PACT_SCAN_REPOS     Comma-separated list of GHE repos to scan for gaps (optional)
#   PACT_HISTORY_MAX    How many historical runs to load for the trend chart (default: 10)
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "$0")" && pwd)"
SCRIPTS="$SKILL_DIR/scripts"
MAPPINGS_FILE="$SKILL_DIR/data/repo_mappings.json"
WORKDIR="${PACT_WORKDIR:-/tmp/pact-health-report}"

# Parse arguments
RECOVER_UUID=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --recover-from)
      if [[ $# -lt 2 || -z "${2:-}" || "${2:-}" == --* ]]; then
        echo "Missing value for --recover-from" >&2
        echo "Usage: $0 [--recover-from <uuid>]" >&2
        exit 1
      fi
      RECOVER_UUID="$2"
      shift 2
      ;;
    *)
      echo "Unknown argument: $1" >&2
      echo "Usage: $0 [--recover-from <uuid>]" >&2
      exit 1
      ;;
  esac
done

mkdir -p "$WORKDIR"
cd "$WORKDIR"

echo "=== Pact Health Report ==="
echo "  WORKDIR: $WORKDIR"
echo "  SCRIPTS: $SCRIPTS"
echo ""

# Recovery mode: rebuild history chain from a seed IQ report UUID before running stages
if [ -n "$RECOVER_UUID" ]; then
  echo "--- History recovery from UUID: $RECOVER_UUID ---"
  python3 "$SCRIPTS/fetch_history.py" recover --seed-uuid "$RECOVER_UUID"
  echo ""
fi

# Stage 0: Load history (produces history_data.json for Stage 5)
python3 "$SCRIPTS/fetch_history.py" --output "$WORKDIR/history_data.json"

# Stage 1: Fetch broker data
python3 "$SCRIPTS/fetch_broker.py"

# Stage 2: Scan GitHub for gaps (skip if no repos provided via env)
if [ -n "${PACT_SCAN_REPOS:-}" ]; then
  python3 "$SCRIPTS/scan_github.py" --repos "$PACT_SCAN_REPOS"
fi

# Stage 3: Enrich with org data
python3 "$SCRIPTS/enrich_services.py" --mappings "$MAPPINGS_FILE"

# Stage 4: Aggregate metrics
python3 "$SCRIPTS/aggregate.py"

# Stage 5: Generate report
python3 "$SCRIPTS/generate_report.py" --history "$WORKDIR/history_data.json"

echo ""
echo "=== Done ==="
echo "  Report: $WORKDIR/output/pact_health_report.html"

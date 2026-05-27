#!/usr/bin/env bash
# update-sources.sh
#
# Refreshes embedded knowledge sources:
#   - pact-broker-actions   (gh api fetch from QA/pact-broker-actions)
#   - groupon-context       (copy from GROUPON_CONTEXT_SRC if set; skipped otherwise)
#   - pact-broker-upstream  (sparse clone of pact-foundation/pact_broker at pinned tag)
#
# Does NOT update pact-broker-infra — that requires /repo2docs on the deployment repo.
# See SOURCES.md for the full update workflow including pact-broker-infra.
#
# Usage:
#   bash scripts/update-sources.sh
#
# Optional environment variables:
#   GROUPON_CONTEXT_SRC  Path to a directory containing the groupon-context markdown files
#                        (architecture.md, pitfalls.md, webhooks.md, ci.md, confluence-refs.md).
#                        If not set, the groupon-context step is skipped.
#
# Requirements:
#   - gh CLI authenticated to github.groupondev.com
#   - git

set -euo pipefail

PLUGIN_DIR="$(cd "$(dirname "$0")/.." && pwd)"
PACT_BROKER_TAG="v2.117.1"

echo "==> [1/3] Updating pact-broker-actions from QA/pact-broker-actions..."
mkdir -p "$PLUGIN_DIR/knowledge/pact-broker-actions/record-deployment"
GH_HOST=github.groupondev.com gh api \
  repos/QA/pact-broker-actions/contents/README.md \
  --jq '.content' | base64 -d \
  > "$PLUGIN_DIR/knowledge/pact-broker-actions/README.md"

GH_HOST=github.groupondev.com gh api \
  repos/QA/pact-broker-actions/contents/record-deployment/action.yml \
  --jq '.content' | base64 -d \
  > "$PLUGIN_DIR/knowledge/pact-broker-actions/record-deployment/action.yml"
echo "    updated README.md and record-deployment/action.yml"

echo "==> [2/3] Updating groupon-context..."
if [ -n "${GROUPON_CONTEXT_SRC:-}" ]; then
  mkdir -p "$PLUGIN_DIR/knowledge/groupon-context"
  for f in architecture.md pitfalls.md webhooks.md ci.md confluence-refs.md; do
    if [ -f "$GROUPON_CONTEXT_SRC/$f" ]; then
      cp "$GROUPON_CONTEXT_SRC/$f" "$PLUGIN_DIR/knowledge/groupon-context/$f"
      echo "    copied $f"
    else
      echo "    WARNING: $f not found in $GROUPON_CONTEXT_SRC — skipping"
    fi
  done
else
  echo "    GROUPON_CONTEXT_SRC not set — skipping groupon-context update"
  echo "    To update: GROUPON_CONTEXT_SRC=/path/to/contract-testing-docs bash scripts/update-sources.sh"
  echo "    Or edit knowledge/groupon-context/ files directly and submit a PR."
fi

echo "==> [3/3] Updating pact-broker-upstream (sparse clone $PACT_BROKER_TAG)..."
TMPDIR=$(mktemp -d)
trap 'rm -rf "$TMPDIR"' EXIT

git clone --depth 1 --filter=blob:none --sparse --quiet \
  https://github.com/pact-foundation/pact_broker.git \
  --branch "$PACT_BROKER_TAG" "$TMPDIR"
git -C "$TMPDIR" sparse-checkout set --no-cone 'docs/**' 'README.md'

rm -rf "$PLUGIN_DIR/knowledge/pact-broker-upstream"
mkdir -p "$PLUGIN_DIR/knowledge/pact-broker-upstream"
if [ -d "$TMPDIR/docs" ]; then
  cp -r "$TMPDIR/docs/." "$PLUGIN_DIR/knowledge/pact-broker-upstream/"
  echo "    copied $(ls "$TMPDIR/docs" | wc -l | tr -d ' ') files from docs/"
fi
if [ -f "$TMPDIR/README.md" ]; then
  cp "$TMPDIR/README.md" "$PLUGIN_DIR/knowledge/pact-broker-upstream/README.md"
  echo "    copied README.md"
fi

echo ""
echo "Done. Next steps:"
echo "  1. Run /repo2docs on QA/pact-broker for pact-broker-infra (see SOURCES.md)"
echo "  2. git diff plugins/pact/knowledge/ — review what changed"
echo "  3. Bump patch version in .claude-plugin/plugin.json"
echo "  4. git add -p && git commit && git push"

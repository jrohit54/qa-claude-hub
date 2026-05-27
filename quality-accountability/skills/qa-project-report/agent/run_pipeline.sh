#!/usr/bin/env bash
# Pipeline entrypoint for the QA Project Report agent.
# Called by the GitHub Actions workflow — all inline workflow scripts live here.
set -euo pipefail

AGENT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPTS_DIR="$AGENT_DIR/../scripts"

REPOS="${1:?Usage: run_pipeline.sh <repos> <start> <end> [generate_scores]}"
START="${2:?}"
END="${3:?}"
GENERATE_SCORES="${4:-true}"

cd "$SCRIPTS_DIR"
mkdir -p output .pr_cache

echo "Date range: $START → $END"
echo "Repos:      $REPOS"

# ── Step 0: Scan each repo for test levels ──────────────────────────────────
for repo in $(echo "$REPOS" | tr ',' '\n' | xargs); do
  safe_name="$(echo "$repo" | tr '/' '_')"

  # Accept 200/401/403 — any of these confirm the repo is on github.com.
  # 401 happens when GH_COM_TOKEN is unset; that's fine, we still know the host.
  _http_code=$(curl -s -o /dev/null -w "%{http_code}" \
      -H "Authorization: Bearer ${GH_COM_TOKEN:-}" \
      -H "Accept: application/vnd.github+json" \
      "https://api.github.com/repos/$repo" 2>/dev/null || echo "000")
  if [[ "$_http_code" =~ ^(200|401|403)$ ]]; then
    GH_BASE_URL_ARG=""
  else
    GH_BASE_URL_ARG="--github-base-url https://github.yourcompany.com"
  fi

  echo ""
  echo "▶ Scanning: $repo"
  python3 scan_repo.py \
    --repo "$repo" \
    $GH_BASE_URL_ARG \
    --output "output/repo_scan_${safe_name}.json"
done

# Merge scan results
python3 - <<'PYEOF'
import json, glob, sys
scan_files = sorted(glob.glob('output/repo_scan_*.json'))
if not scan_files:
    sys.exit(0)
merged = {'repos': [], 'discovered_levels': {}}
for f in scan_files:
    data = json.load(open(f))
    merged['repos'].append(data.get('repo', f))
    for level, info in data.get('discovered_levels', {}).items():
        if level not in merged['discovered_levels']:
            merged['discovered_levels'][level] = info
json.dump(merged, open('output/repo_scan_merged.json', 'w'), indent=2)
print(f'Merged {len(scan_files)} repo scan(s) -> {len(merged["discovered_levels"])} discovered levels')
PYEOF

# ── Step 1: Fetch PRs ────────────────────────────────────────────────────────
echo ""
echo "▶ Fetching PRs: $REPOS"
python3 "$AGENT_DIR/fetch_prs.py" \
  --repos "$REPOS" \
  --start "$START" \
  --end "$END" \
  --output ".pr_cache/pr_data_v3.json"

# ── Step 2: Classify PRs ─────────────────────────────────────────────────────
echo ""
echo "▶ Classifying PRs"
python3 classify_prs.py \
  --cache-dir .pr_cache \
  --output output/classified_prs.json

# ── Step 3: Enrich with org structure ────────────────────────────────────────
echo ""
echo "▶ Enriching with org structure"
python3 enrich_with_org.py \
  --input output/classified_prs.json \
  --output output/enriched_prs.json

# ── Step 4: Score PR descriptions ────────────────────────────────────────────
if [ "$GENERATE_SCORES" = "true" ]; then
  echo ""
  echo "▶ Scoring PR descriptions (LLM)"
  python3 "$AGENT_DIR/score_with_llm.py" \
    --input output/enriched_prs.json \
    --output output/llm_scores.json \
    --config "$AGENT_DIR/config.yaml"
  SCORES_FLAG="--llm-scores output/llm_scores.json"
  SCORING_METHOD="llm"
else
  echo ""
  echo "▶ Skipping LLM scoring (generate_scores=false)"
  SCORES_FLAG=""
  SCORING_METHOD="rules"
fi

# ── Step 5: Aggregate per-engineer metrics ────────────────────────────────────
echo ""
echo "▶ Aggregating metrics"
python3 aggregate.py \
  --classified output/enriched_prs.json \
  $SCORES_FLAG \
  --output output/aggregated.json

# ── Step 6: Generate HTML report ─────────────────────────────────────────────
echo ""
echo "▶ Generating report"
python3 generate_report.py \
  --classified output/enriched_prs.json \
  --aggregated output/aggregated.json \
  $SCORES_FLAG \
  --scoring-method "$SCORING_METHOD" \
  --repos "$REPOS" \
  --start "$START" \
  --end "$END" \
  --repo-scan output/repo_scan_merged.json \
  --output-dir output

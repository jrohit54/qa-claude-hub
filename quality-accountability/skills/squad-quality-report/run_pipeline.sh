#!/bin/bash
# Phase 2 (offline) pipeline driver for squad-quality-report.
# Assumes:
#   - data/roster.yaml, data/org_structure.json in place
#   - .cache/echelon_<slug>.json already written for every engineer in the
#     resolved roster (Phase 1 must run first — see SKILL.md)
#   - gh CLI authenticated for both github.com and github.yourcompany.com
#     (you must be on VPN for GHE)
#
# Produces: output/<SCOPE>/report.html + insights.json + 3 CSVs

set -e

# Resolve the project root from the script's own location so this works
# regardless of where the repo is cloned.
PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR"

export PATH="$PROJECT_DIR/.local:$PATH"

ROSTER_FILE="output/roster.json"
ROSTER_YAML="${ROSTER_YAML:-data/roster.yaml}"
SCRIPTS="scripts"

# Derive per-period cache subdirectory from the roster's quarter.label so
# multiple period runs (e.g. 2026-january + 2026-april) don't overwrite each
# other. Fail loudly if the roster is missing a label.
PERIOD_LABEL=$(python3 -c "
import yaml, sys
r = yaml.safe_load(open('$ROSTER_YAML')) or {}
label = (r.get('quarter') or {}).get('label')
if not label:
    sys.exit('ERROR: $ROSTER_YAML has no quarter.label')
print(label)
") || exit 1
CACHE=".cache/${PERIOD_LABEL}"

# Read scope label, date range, project keys from roster.yaml
# Read effective period from output/roster.json (resolve_roster handles auto_today).
# Resolve roster first so the period block is available.
mkdir -p output
python3 "$SCRIPTS/resolve_roster.py" \
  --roster "$ROSTER_YAML" --org data/org_structure.json \
  --output "$ROSTER_FILE" >/dev/null

read SCOPE START END <<<"$(python3 -c "
import json
d = json.load(open('$ROSTER_FILE'))
p = d['period']
print(p['label'], p['since'], p['until'])
")"

PROJECT_KEYS=$(python3 -c "
import yaml
r = yaml.safe_load(open('$ROSTER_YAML'))
print(' '.join(r['jira']['project_keys']))
")

echo "Scope: $SCOPE  ($START → $END)"
echo "Project keys: $PROJECT_KEYS"
echo

mkdir -p "$CACHE" "output/$SCOPE"

# 1. Validate Phase 1 output — every engineer must have an Echelon cache
python3 - <<PYEOF
import json, sys
from pathlib import Path
import importlib.util

spec = importlib.util.spec_from_file_location("fem", "$SCRIPTS/fetch_echelon_metrics.py")
fem = importlib.util.module_from_spec(spec); spec.loader.exec_module(fem)

roster_data = json.load(open("$ROSTER_FILE"))
# Roster shape: {period, engineers} as of 2026-04-28; flat-array form
# from older runs is also tolerated.
if isinstance(roster_data, dict) and "engineers" in roster_data:
    roster = roster_data["engineers"]
else:
    roster = roster_data
missing, invalid = [], []
for e in roster:
    p = Path("$CACHE") / f"echelon_{e['slug']}.json"
    if not p.exists():
        missing.append(e['slug']); continue
    ok, errors = fem.validate(str(p))
    if not ok:
        invalid.append((e['slug'], errors))

if missing:
    print("!! MISSING .cache/echelon_<slug>.json for:", ", ".join(missing))
if invalid:
    for slug, errs in invalid:
        print(f"!! INVALID {slug}: " + "; ".join(errs))

if missing or invalid:
    print()
    print("Run Phase 1 (interactive MCP fetch) for the listed engineers first.")
    print("See SKILL.md — 'Phase 1 — interactive MCP fetch'.")
    sys.exit(1)
print(f"Phase 1 validation OK — {len(roster)} engineers have Echelon caches.")
PYEOF

# 2. Fan out per-engineer: GitHub PR fetch, classification, LLM scoring, QAF signals
python3 - <<PYEOF
import json, subprocess, sys
from pathlib import Path

roster_data = json.load(open("$ROSTER_FILE"))
# Roster shape: {period, engineers}; tolerate flat-array form too.
if isinstance(roster_data, dict) and "engineers" in roster_data:
    roster = roster_data["engineers"]
else:
    roster = roster_data
cache = Path("$CACHE")
scripts = Path("$SCRIPTS")
start, end = "$START", "$END"
project_keys = "$PROJECT_KEYS".split()

for e in roster:
    slug = e['slug']
    prs_file = cache / f"prs_{slug}.json"
    content_file = cache / f"content_{slug}.json"
    scores_file = cache / f"llm_scores_{slug}.json"
    qaf_file = cache / f"qaf_{slug}.json"

    # GitHub direct — skip if no GH logins known (e.g. EMs without GH accounts)
    if not (e.get("ghe_login") or e.get("cloud_login")) and not prs_file.exists():
        print(f"[GH]   {slug}  no github login — writing empty prs file")
        prs_file.write_text(json.dumps({
            "engineer": {"slug": slug}, "period": {"since": start, "until": end},
            "prs": [], "reviews_given": 0,
        }))
    elif not prs_file.exists():
        print(f"[GH]   {slug}")
        artifacts = []
        candidates = []
        if e.get("ghe_login"):
            candidates.append((e["ghe_login"], "github.yourcompany.com"))
        if e.get("cloud_login"):
            candidates.append((e["cloud_login"], "github.com"))
        for i, (login, host) in enumerate(candidates):
            tag = "ghe" if host == "github.yourcompany.com" else "cloud"
            partial = cache / f"prs_{slug}_{tag}_{i}.json"
            if not partial.exists():
                cmd = ["python3", str(scripts / "fetch_github_prs.py"),
                       "--login", login, "--slug", slug, "--start", start, "--end", end,
                       "--output", str(partial)]
                if host != "github.com":
                    cmd += ["--hostname", host]
                r = subprocess.run(cmd, capture_output=True, text=True)
                if r.returncode != 0:
                    print(f"    ERROR: {r.stderr[-400:]}", flush=True)
            artifacts.append(partial)
        # Merge partials → single prs_<slug>.json
        merged = {"engineer": {"slug": slug}, "period": {"since": start, "until": end},
                  "prs": [], "reviews_given": 0}
        seen = set()
        for p in artifacts:
            if not p.exists(): continue
            d = json.loads(p.read_text())
            for pr in d.get("prs", []):
                key = (d.get("engineer", {}).get("host", ""), pr.get("repo"), pr.get("number"))
                if key in seen: continue
                seen.add(key)
                merged["prs"].append(pr)
            merged["reviews_given"] += d.get("reviews_given", 0)
        prs_file.write_text(json.dumps(merged, indent=2))

    # Classify content
    if not content_file.exists():
        print(f"[CLASS] {slug}")
        cmd = ["python3", str(scripts / "classify_content.py"),
               "--input", str(prs_file), "--output", str(content_file),
               "--project-keys", *project_keys]
        overrides = Path("data/pr-overrides.yaml")
        if overrides.exists():
            cmd += ["--overrides", str(overrides)]
        subprocess.run(cmd, check=False)

    # Score descriptions (LLM heuristic)
    if not scores_file.exists():
        print(f"[LLM]   {slug}")
        subprocess.run(["python3", str(scripts / "score_descriptions_llm.py"),
                        "--input", str(prs_file), "--output", str(scores_file)],
                       check=False)

    # QAF signals
    if not qaf_file.exists():
        print(f"[QAF]   {slug}")
        subprocess.run(["python3", str(scripts / "compute_qaf_signals.py"),
                        "--prs", str(prs_file), "--scores", str(scores_file),
                        "--output", str(qaf_file)], check=False)
PYEOF

# 3. Build insights.json
echo
echo "[INSIGHTS] building → output/$SCOPE/insights.json"
python3 "$SCRIPTS/build_insights.py" \
  --roster "$ROSTER_FILE" --cache-dir "$CACHE" \
  --scope-label "$SCOPE" --since "$START" --until "$END" \
  --allocation-notes data/allocation-notes.yaml \
  --output "output/$SCOPE/insights.json"

# 4. Render HTML (one per tribe) + single CSVs
echo "[RENDER]   → output/$SCOPE/report-<tribe>.html"
python3 "$SCRIPTS/generate_report_html.py" \
  --insights "output/$SCOPE/insights.json" \
  --output-dir "output/$SCOPE"

echo "[AUDIT]    → output/$SCOPE/audit-zeros.md"
python3 "$SCRIPTS/audit_zeros.py" \
  --insights "output/$SCOPE/insights.json" \
  --output "output/$SCOPE/audit-zeros.md"
# audit_zeros.py exits non-zero on suspicious zeros or hard-validation
# failures. The `set -e` at the top of the script terminates here on failure,
# so an EM running this knows the report has data issues.

echo
echo "✅ Done. Output in output/$SCOPE/"
ls -la "output/$SCOPE"
echo
echo "To compare with a previous period, see SKILL.md → \"Optional — period-over-period comparison\"."

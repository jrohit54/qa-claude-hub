#!/usr/bin/env python3
"""
Generate HTML Test Strategy Audit Report from repo audit JSON files.

Output: 3 sections per the redesigned audit:
  1. Repository Summary Card
  2. Test Level Inventory Table
  3. Distribution Bar Chart (Base / Middle / Top)

Industry references:
  - Google Test Pyramid (Wacker, 2015): 70% unit / 20% integration / 10% E2E
  - Google SWE Book (O'Reilly, 2020): 80% small / 15% medium / 5% large

Usage:
    python3 generate_audit_report.py audit_*.json --output report.html
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

TEST_LEVEL_DISPLAY = {
    "unit": "Unit",
    "stories": "Stories",
    "visual_regression": "Visual Regression",
    "component_test": "Component Test",
    "api": "API",
    "e2e_web": "E2E Web",
    "e2e_mobile_wdio": "E2E Mobile",
    "e2e_mobile_detox": "UI Mobile",
    "contract": "Contract",
    "performance": "Performance",
}

LEVEL_COLORS = {
    "unit": "#6366f1",
    "stories": "#a78bfa",
    "visual_regression": "#e879f9",
    "component_test": "#c084fc",
    "api": "#0891b2",
    "e2e_web": "#0d9488",
    "e2e_mobile_wdio": "#059669",
    "e2e_mobile_detox": "#65a30d",
    "contract": "#dc2626",
    "performance": "#9333ea",
}

TIER_LABELS = {
    "base": "Base (Unit)",
    "middle": "Middle (Component · Visual · API · Contract)",
    "top": "Top (E2E Web · E2E Mobile · UI Mobile)",  # kept short for chart
}

TIER_COLORS = {
    "base": "#6366f1",
    "middle": "#0891b2",
    "top": "#059669",
}


def repo_short(repo):
    return repo.split("/")[-1]


def pct(n, total):
    return round(n / total * 100, 1) if total else 0


def generate_html(audits, output_path):
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Test Strategy Audit</title>
  <style>
    :root {{
      --green: #16a34a; --green-bg: #dcfce7;
      --yellow: #d97706; --yellow-bg: #fef9c3;
      --red: #dc2626; --red-bg: #fee2e2;
      --gray: #64748b; --gray-bg: #f1f5f9;
      --shadow: 0 1px 4px rgba(0,0,0,.08);
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: #f8fafc; color: #1e293b; font-size: 14px; }}
    .page {{ max-width: 1400px; margin: 0 auto; padding: 24px 40px; overflow: visible; }}
    h1 {{ font-size: 22px; font-weight: 700; }}
    h2 {{ font-size: 17px; font-weight: 700; margin: 32px 0 14px; padding-bottom: 8px; border-bottom: 2px solid #e2e8f0; }}
    .header {{ display: flex; align-items: center; justify-content: space-between;
               margin-bottom: 8px; padding-bottom: 16px; border-bottom: 2px solid #e2e8f0; }}
    .header-meta {{ color: #64748b; font-size: 12px; text-align: right; }}
    .subtitle {{ color: #64748b; font-size: 13px; margin-top: 4px; }}

    /* ── Section 1: Summary Cards ── */
    .summary-cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 14px; }}
    .summary-card {{ background: white; border-radius: 10px; padding: 18px; box-shadow: var(--shadow); }}
    .card-repo {{ font-size: 16px; font-weight: 700; color: #0f172a; margin-bottom: 10px; }}
    .card-row {{ display: flex; justify-content: space-between; padding: 4px 0; font-size: 13px;
                 border-bottom: 1px solid #f8fafc; }}
    .card-label {{ color: #64748b; }}
    .card-value {{ font-weight: 600; color: #334155; }}
    .framework-tags {{ display: flex; flex-wrap: wrap; gap: 4px; margin-top: 8px; }}
    .fw-tag {{ background: #f1f5f9; color: #475569; font-size: 11px; padding: 2px 7px;
               border-radius: 10px; font-weight: 500; }}
    .missing-tag {{ background: #fee2e2; color: #991b1b; }}
    .recommended-tag {{ background: #fef9c3; color: #92400e; }}
    .present-tag {{ background: #dcfce7; color: #166534; }}

    /* ── Section 2: Inventory Table ── */
    .table-wrap {{ overflow-x: auto; margin: 0; }}
    table {{ width: 100%; border-collapse: collapse; background: white;
             border-radius: 10px; box-shadow: var(--shadow); }}
    th {{ background: #0f172a; color: white; padding: 10px 14px; text-align: left;
          font-size: 12px; font-weight: 600; white-space: nowrap; }}
    td {{ padding: 9px 14px; border-bottom: 1px solid #f1f5f9; font-size: 13px; }}
    tr:last-child td {{ border-bottom: none; }}
    tr:hover td {{ background: #f8fafc; }}
    .badge {{ display: inline-block; padding: 2px 8px; border-radius: 10px; font-size: 11px;
              font-weight: 600; color: white; }}
    .tier-badge {{ display: inline-block; padding: 1px 6px; border-radius: 4px; font-size: 10px;
                   font-weight: 600; color: white; margin-right: 4px; }}
    .tier-base {{ background: {TIER_COLORS['base']}; }}
    .tier-middle {{ background: {TIER_COLORS['middle']}; }}
    .tier-top {{ background: {TIER_COLORS['top']}; }}
    .tier-supp {{ background: #9333ea; }}
    .sub-row td {{ font-size: 12px; color: #475569; background: #fafbfc; text-align: left; }}
    .sub-row td:first-child {{ padding-left: 40px; }}
    .example-path {{ font-family: monospace; font-size: 11px; color: #64748b; word-break: break-all; }}
    .total-row td {{ font-weight: 700; background: #f8fafc; border-top: 2px solid #e2e8f0; }}

    /* ── Section 3: Distribution Chart ── */
    .chart-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 14px; }}
    .chart-card {{ background: white; border-radius: 10px; padding: 18px; box-shadow: var(--shadow); }}
    .chart-title {{ font-size: 13px; font-weight: 700; margin-bottom: 12px; color: #0f172a; }}
    .chart-subtitle {{ font-size: 11px; color: #64748b; margin-bottom: 10px; font-style: italic; }}
    .stacked-bar {{ display: flex; height: 32px; border-radius: 6px; overflow: hidden; margin-bottom: 8px; }}
    .bar-segment {{ display: flex; align-items: center; justify-content: center;
                    font-size: 11px; font-weight: 700; color: white; min-width: 2px;
                    transition: width 0.3s; }}
    .legend {{ display: flex; flex-wrap: wrap; gap: 10px; margin-top: 6px; }}
    .legend-item {{ display: flex; align-items: center; gap: 4px; font-size: 11px; color: #475569; }}
    .legend-dot {{ width: 10px; height: 10px; border-radius: 2px; flex-shrink: 0; }}
    .ref-row {{ display: flex; align-items: center; gap: 6px; font-size: 11px; color: #94a3b8;
                margin-top: 6px; padding-top: 6px; border-top: 1px dashed #e2e8f0; }}
    .ref-label {{ font-weight: 600; color: #475569; min-width: 120px; }}

    /* ── Footer ── */
    .footer {{ text-align: center; color: #94a3b8; font-size: 11px; padding: 24px 0 8px; }}
    .ref-section {{ margin-top: 12px; padding: 14px; background: #f8fafc; border-radius: 8px; font-size: 12px; }}
    .ref-section p {{ color: #64748b; line-height: 1.6; }}
    .ref-section strong {{ color: #334155; }}
    details {{ margin-bottom: 4px; }}
    details summary {{ cursor: pointer; font-size: 13px; font-weight: 600; padding: 6px 0; color: #334155; }}
  </style>
</head>
<body>
<div class="page">

  <div class="header">
    <div>
      <h1>Test Strategy Audit</h1>
      <div class="subtitle">Test Level Inventory & Distribution · Quality Accountability Framework</div>
    </div>
    <div class="header-meta">
      Generated: {now}<br>
      Repositories: {len(audits)}
    </div>
  </div>

"""

    # ═════════════════════════════════════════════════════════════════════════════
    # SECTION 1: Repository Summary Cards
    # ═════════════════════════════════════════════════════════════════════════════

    html += "  <h2>1. Repository Summary</h2>\n"
    html += "  <div class='summary-cards'>\n"

    for a in audits:
        name = repo_short(a["repo"])
        ptype = a.get("project_type", "unknown").upper()
        total_files = a.get("all_files_count", 0)
        test_files = a.get("test_files_count", 0)
        frameworks = a.get("frameworks_detected", [])
        stories = a.get("story_analysis", {})
        missing = a.get("missing_levels", {})
        ci = a.get("ci_summary", a.get("ci_analysis", {}))
        has_fe = a.get("has_frontend", ptype in ("FRONTEND", "MOBILE", "MONOREPO"))

        stories_total = stories.get("total", 0)
        vr_count = stories.get("with_happo", 0)
        play_count = stories.get("with_play", 0)

        ci_total = ci.get("total_workflows", 0)

        # Build test level counts for display
        level_counts = a.get("level_counts", {})
        level_lines = ""
        for lk in ["unit", "api", "contract", "e2e_web", "e2e_mobile_wdio", "e2e_mobile_detox", "performance"]:
            ct = level_counts.get(lk, 0)
            if ct > 0:
                level_lines += f'      <div class="card-row"><span class="card-label">{TEST_LEVEL_DISPLAY.get(lk, lk)}</span><span class="card-value">{ct}</span></div>\n'
        # Story subcategories (FE only)
        if has_fe and stories_total > 0:
            level_lines += f'      <div class="card-row"><span class="card-label">Stories</span><span class="card-value">{stories_total}</span></div>\n'
            if vr_count > 0:
                level_lines += f'      <div class="card-row"><span class="card-label">↳ Visual regression (happo)</span><span class="card-value">{vr_count}</span></div>\n'
            if play_count > 0:
                level_lines += f'      <div class="card-row"><span class="card-label">↳ Component tests (play fn)</span><span class="card-value">{play_count}</span></div>\n'
        # BDD only for FE projects
        if has_fe and a.get("has_bdd"):
            level_lines += f'      <div class="card-row"><span class="card-label">BDD (.feature)</span><span class="card-value">✓</span></div>\n'

        html += f"""
    <div class="summary-card">
      <div class="card-repo">{name}</div>
      <div class="card-row"><span class="card-label">Project type</span><span class="card-value">{ptype}</span></div>
      <div class="card-row"><span class="card-label">Total files</span><span class="card-value">{total_files:,}</span></div>
      <div class="card-row"><span class="card-label">Test files</span><span class="card-value">{test_files:,}</span></div>
      <div class="card-row"><span class="card-label">CI workflows</span><span class="card-value">{ci_total}{' + Jenkinsfile' if ci.get('has_jenkinsfile') else ''}</span></div>
{level_lines}      <div class="framework-tags">
"""
        for fw in frameworks:
            html += f'        <span class="fw-tag">{fw}</span>\n'

        req_missing = missing.get("required_missing", [])
        rec_missing = missing.get("recommended_missing", [])
        if req_missing:
            for lv in req_missing:
                html += f'        <span class="fw-tag missing-tag">Missing: {TEST_LEVEL_DISPLAY.get(lv, lv)}</span>\n'
        if rec_missing:
            for lv in rec_missing:
                html += f'        <span class="fw-tag recommended-tag">Recommended: {TEST_LEVEL_DISPLAY.get(lv, lv)}</span>\n'

        # Undertested FE packages (monorepo)
        # Close framework-tags div
        html += "      </div>\n"

        undertest = a.get("undertest_fe_packages", [])
        if undertest:
            html += f'      <div style="margin-top:8px;padding:8px;background:#fef2f2;border-radius:6px;font-size:12px">\n'
            html += f'        <strong style="color:#991b1b">⚠ Undertested FE packages:</strong> '
            html += ", ".join(f'<code>{p}</code>' for p in undertest)
            html += f'\n        <div style="color:#7f1d1d;margin-top:4px">These frontend packages have very low test coverage (&lt;10%). Need unit tests, Storybook stories, component tests (play functions), and visual regression (Happo).</div>\n'
            html += f'      </div>\n'

        # Close summary-card div
        html += "    </div>\n"

    html += "  </div>\n"

    # ═════════════════════════════════════════════════════════════════════════════
    # SECTION 2: Test Level Inventory Table
    # ═════════════════════════════════════════════════════════════════════════════

    html += "\n  <h2>2. Test Level Inventory</h2>\n"
    html += "  <div class='table-wrap'>\n    <table>\n"

    # Header — no CI column
    html += "      <thead><tr>\n"
    html += "        <th>Test Level</th>\n        <th>Tier</th>\n"
    for a in audits:
        html += f"        <th>{repo_short(a['repo'])}</th>\n"
    html += "      </tr></thead>\n      <tbody>\n"

    # Define display order — frontend-only levels marked
    display_levels = [
        ("unit", "base", False),
        ("component_test", "middle", True),   # FE only
        ("visual_regression", "middle", True), # FE only
        ("api", "middle", False),
        ("contract", "middle", False),
        ("e2e_web", "top", False),
        ("e2e_mobile_wdio", "top", False),
        ("e2e_mobile_detox", "top", False),
        ("performance", "supp", False),
    ]

    # Check if ANY repo has frontend — if none do, skip FE-only rows entirely
    any_has_fe = any(a.get("has_frontend", False) for a in audits)

    for level_key, tier, fe_only in display_levels:
        # Skip FE-only rows if no repos have frontend code
        if fe_only and not any_has_fe:
            continue

        tier_class = f"tier-{tier}"
        tier_label = {"base": "Base", "middle": "Middle", "top": "Top", "supp": "Supp."}[tier]
        level_name = TEST_LEVEL_DISPLAY.get(level_key, level_key)
        color = LEVEL_COLORS.get(level_key, "#94a3b8")

        html += f"      <tr>\n"
        html += f"        <td><span class='badge' style='background:{color}'>{level_name}</span></td>\n"
        html += f"        <td><span class='tier-badge {tier_class}'>{tier_label}</span></td>\n"

        for a in audits:
            counts = a.get("level_counts", {})
            stories_a = a.get("story_analysis", {})
            has_fe = a.get("has_frontend", False)

            # For FE-only levels, show N/A for BE projects
            if fe_only and not has_fe:
                html += f"        <td style='color:#cbd5e1'>N/A</td>\n"
                continue

            # Get count
            if level_key == "visual_regression":
                count = stories_a.get("with_happo", 0)
            elif level_key == "component_test":
                count = stories_a.get("with_play", 0)
            else:
                count = counts.get(level_key, 0)

            if count > 0:
                html += f"        <td>{count}</td>\n"
            else:
                html += f"        <td style='color:#cbd5e1'>—</td>\n"

        html += "      </tr>\n"

    # Stories row (total stories including those without play/happo)
    if any_has_fe:
        html += "      <tr class='sub-row'>\n"
        html += "        <td style='padding-left:14px;color:#94a3b8'>Stories (total, incl. above)</td>\n"
        html += "        <td style='color:#94a3b8'>—</td>\n"
        for a in audits:
            has_fe = a.get("has_frontend", False)
            stories_total = a.get("story_analysis", {}).get("total", 0) or a.get("level_counts", {}).get("stories", 0)
            if not has_fe:
                html += f"        <td style='color:#cbd5e1'>N/A</td>\n"
            elif stories_total > 0:
                html += f"        <td style='color:#94a3b8'>{stories_total}</td>\n"
            else:
                html += f"        <td style='color:#cbd5e1'>—</td>\n"
        html += "      </tr>\n"

    # Total row
    html += "      <tr class='total-row'>\n"
    html += "        <td>Total test files</td>\n        <td></td>\n"
    for a in audits:
        html += f"        <td>{a.get('test_files_count', 0):,}</td>\n"
    html += "      </tr>\n"

    html += "      </tbody>\n    </table>\n  </div>\n"

    # Example files (collapsible per repo)
    for a in audits:
        examples = a.get("level_examples", {})
        if not examples:
            continue
        base_url = a.get("github_base_url", "https://github.com")
        html += f"\n  <details style='margin-top:8px'>\n"
        html += f"    <summary>Example files — {repo_short(a['repo'])}</summary>\n"
        html += f"    <div style='padding:8px 0'>\n"
        for level, paths in examples.items():
            display_name = TEST_LEVEL_DISPLAY.get(level, level)
            html += f"      <div style='margin-bottom:6px'><strong style='font-size:12px'>{display_name}</strong></div>\n"
            for p in paths[:3]:
                link = f"{base_url}/{a['repo']}/blob/HEAD/{p}"
                html += f"      <div class='example-path'><a href='{link}' style='color:#6366f1;text-decoration:none'>{p}</a></div>\n"
        # Story subcategories
        story_a = a.get("story_analysis", {})
        if story_a.get("happo_files"):
            html += f"      <div style='margin-top:6px;margin-bottom:6px'><strong style='font-size:12px'>Visual Regression (happo: true)</strong></div>\n"
            for p in story_a["happo_files"][:3]:
                link = f"{base_url}/{a['repo']}/blob/HEAD/{p}"
                html += f"      <div class='example-path'><a href='{link}' style='color:#e879f9;text-decoration:none'>{p}</a></div>\n"
        if story_a.get("play_files"):
            html += f"      <div style='margin-top:6px;margin-bottom:6px'><strong style='font-size:12px'>Component Tests (play function)</strong></div>\n"
            for p in story_a["play_files"][:3]:
                link = f"{base_url}/{a['repo']}/blob/HEAD/{p}"
                html += f"      <div class='example-path'><a href='{link}' style='color:#c084fc;text-decoration:none'>{p}</a></div>\n"
        html += f"    </div>\n  </details>\n"

    # ═════════════════════════════════════════════════════════════════════════════
    # SECTION 3: Distribution Bar Chart
    # ═════════════════════════════════════════════════════════════════════════════

    html += "\n  <h2>3. Test Distribution</h2>\n"
    html += "  <div class='chart-grid'>\n"

    for a in audits:
        dist = a.get("distribution", {})
        pyramid_total = dist.get("pyramid_total", 0)
        base = dist.get("base", {})
        middle = dist.get("middle", {})
        top = dist.get("top", {})

        base_pct = base.get("pct", 0)
        middle_pct = middle.get("pct", 0)
        top_pct = top.get("pct", 0)

        html += f"""
    <div class="chart-card">
      <div class="chart-title">{repo_short(a['repo'])}</div>
      <div class="chart-subtitle">{a.get('project_type', '?').upper()} · {pyramid_total:,} pyramid test files (excl. plain stories)</div>
      <div class="stacked-bar">
        <div class="bar-segment" style="width:{base_pct}%;background:{TIER_COLORS['base']}">{base_pct}%</div>
        <div class="bar-segment" style="width:{middle_pct}%;background:{TIER_COLORS['middle']}">{middle_pct}%</div>
        <div class="bar-segment" style="width:{top_pct}%;background:{TIER_COLORS['top']}">{top_pct}%</div>
      </div>
      <div class="legend">
        <span class="legend-item"><span class="legend-dot" style="background:{TIER_COLORS['base']}"></span>Base {base.get('count',0)}</span>
        <span class="legend-item"><span class="legend-dot" style="background:{TIER_COLORS['middle']}"></span>Middle {middle.get('count',0)}</span>
        <span class="legend-item"><span class="legend-dot" style="background:{TIER_COLORS['top']}"></span>Top {top.get('count',0)}</span>
      </div>
"""
        # Middle layer breakdown
        pcounts = dist.get("pyramid_counts", {})
        middle_levels = {k: v for k, v in pcounts.items() if k in ("component_test", "visual_regression", "api", "contract")}
        if middle_levels:
            parts = [f"{TEST_LEVEL_DISPLAY.get(k,k)}: {v}" for k, v in sorted(middle_levels.items(), key=lambda x: -x[1])]
            html += f"      <div style='font-size:11px;color:#64748b;margin-top:4px'>Middle breakdown: {' · '.join(parts)}</div>\n"

        # Reference models
        html += f"""
      <div class="ref-row">
        <span class="ref-label">Google Pyramid</span>
        <span>70% / 20% / 10%</span>
        <span style="color:#94a3b8;font-size:10px">(Wacker, 2015)</span>
      </div>
      <div class="ref-row">
        <span class="ref-label">Google SWE Book</span>
        <span>80% / 15% / 5%</span>
        <span style="color:#94a3b8;font-size:10px">(O'Reilly, 2020)</span>
      </div>
    </div>
"""

    html += "  </div>\n"

    # ═════════════════════════════════════════════════════════════════════════════
    # References
    # ═════════════════════════════════════════════════════════════════════════════

    html += """
  <div class="ref-section" style="margin-top:24px">
    <p><strong>Industry References</strong></p>
    <p>
      <strong>Google Test Pyramid</strong> (Wacker, 2015) — 70% unit / 20% integration / 10% E2E.
      <em>"Just Say No to More End-to-End Tests"</em>, Google Testing Blog.<br>
      <strong>Google SWE Book</strong> (O'Reilly, 2020) — 80% small / 15% medium / 5% large.
      Tests classified by size (resource constraints), not by type. Chapter 11: Testing Overview.<br>
      <strong>Distribution tiers:</strong>
      Base = Unit tests.
      Middle = Component tests (Storybook play functions), Visual regression (Happo), API tests, Contract tests (Pact).
      Top = E2E Web (Playwright), E2E Mobile (Appium/WebdriverIO), UI Mobile (Detox).
      Stories without play functions or happo integration are not counted in the pyramid — they are component documentation.
    </p>
  </div>
"""

    # Footer
    html += f"""
  <div class="footer">
    Quality Accountability Framework · QA Tribe · Generated {now}
  </div>

</div>
</body>
</html>"""

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Report saved to: {output_path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("inputs", nargs="+", help="Audit JSON file(s)")
    parser.add_argument("--output", default="output/audit/test_strategy_audit_report.html")
    args = parser.parse_args()

    audits = []
    for path in args.inputs:
        with open(path) as f:
            audits.append(json.load(f))

    # Sort by total test files descending
    audits.sort(key=lambda a: a.get("test_files_count", 0), reverse=True)
    generate_html(audits, args.output)


if __name__ == "__main__":
    main()

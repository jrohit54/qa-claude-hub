#!/usr/bin/env python3
"""
Compute quality signals per engineer from PR data and LLM description scores:
  - test_inclusion_rate: % of code PRs with a test file change
  - ci_compliance_rate: % of merged PRs with green CI
  - description_quality: mean LLM score (1-5)

Input:
  - prs_<slug>.json (from fetch_prs_by_author.py)
  - llm_scores_<slug>.json (from score_descriptions_llm.py)

Output:
  - quality_<slug>.json
"""

import argparse
import json
import os
from pathlib import Path

import config


def is_code_pr(pr):
    """A PR that touches at least one source code file."""
    files = pr.get("files", []) or []
    for path in files:
        ext = os.path.splitext(path)[1].lower()
        if ext in config.CODE_EXTENSIONS:
            return True
    return False


def has_test_changes(pr):
    """PR includes at least one test file."""
    files = pr.get("files", []) or []
    return any(config.is_test_file(f) for f in files)


def compute_signals(prs, descriptions_scores):
    """Compute the three quality signals.

    Args:
      prs: list of normalized PR dicts
      descriptions_scores: dict of {url: {"score": int}}

    Returns:
      dict with test_inclusion_rate, ci_compliance_rate, description_quality
    """
    if not prs:
        return {
            "test_inclusion_rate": 0.0,
            "ci_compliance_rate": 0.0,
            "description_quality": 0.0,
            "code_pr_count": 0,
            "code_pr_with_tests": 0,
            "ci_failing_count": 0,
            "description_scored_count": 0,
        }

    code_prs = [p for p in prs if is_code_pr(p)]
    with_tests = [p for p in code_prs if has_test_changes(p)]
    ci_failing = [p for p in prs if p.get("ci_failing")]

    # Description quality: mean of scored PRs
    scored = []
    for pr in prs:
        url = pr.get("url", "")
        entry = descriptions_scores.get(url)
        if entry and entry.get("score"):
            scored.append(entry["score"])

    pct = lambda n, d: round(100 * n / d, 2) if d else 0.0

    return {
        "test_inclusion_rate": pct(len(with_tests), len(code_prs)),
        "ci_compliance_rate": pct(len(prs) - len(ci_failing), len(prs)),
        "description_quality": round(sum(scored) / len(scored), 2) if scored else 0.0,
        "code_pr_count": len(code_prs),
        "code_pr_with_tests": len(with_tests),
        "ci_failing_count": len(ci_failing),
        "description_scored_count": len(scored),
    }


def main():
    parser = argparse.ArgumentParser(description="Compute quality signals per engineer")
    parser.add_argument("--prs", required=True, help="Path to prs_<slug>.json")
    parser.add_argument("--scores", help="Path to llm_scores_<slug>.json (optional)")
    parser.add_argument("--output", required=True, help="Path to quality_<slug>.json")
    args = parser.parse_args()

    data = json.loads(Path(args.prs).read_text())
    prs = data.get("prs", [])

    scores = {}
    if args.scores and Path(args.scores).exists():
        raw = json.loads(Path(args.scores).read_text())
        # Normalize: some outputs key by url, others by pr_num — accept both
        if isinstance(raw, dict):
            scores = raw
        elif isinstance(raw, list):
            scores = {item.get("url", ""): item for item in raw}

    signals = compute_signals(prs, scores)
    out = {
        "engineer": data.get("engineer"),
        "period": data.get("period"),
        **signals,
    }
    Path(args.output).write_text(json.dumps(out, indent=2))
    print(f"  test_inclusion={signals['test_inclusion_rate']}%, "
          f"ci_compliance={signals['ci_compliance_rate']}%, "
          f"desc_quality={signals['description_quality']}")


if __name__ == "__main__":
    main()

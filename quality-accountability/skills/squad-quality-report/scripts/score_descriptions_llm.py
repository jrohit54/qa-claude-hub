#!/usr/bin/env python3
"""
Step 3b: LLM-informed description scoring.

This scorer applies nuanced judgment learned from analyzing representative PR samples.
It goes beyond simple keyword matching to evaluate description quality contextually:
- Recognizes Claude Code generated descriptions as high-quality
- Evaluates human content proportional to PR complexity
- Distinguishes between genuine testing evidence vs. keyword mentions
- Considers PR size and type when assessing description adequacy

Usage:
    python score_descriptions_llm.py [--input classified_prs.json]
                                     [--output llm_scores.json]
"""

import argparse
import json
import re
from pathlib import Path

from config import CODERABBIT_START, CODERABBIT_END


# ─── Content Analysis Helpers ──────────────────────────────

def extract_human_content(body):
    """Remove CodeRabbit blocks and HTML comments, return human-written text."""
    text = body
    while CODERABBIT_START in text and CODERABBIT_END in text:
        start = text.index(CODERABBIT_START)
        end = text.index(CODERABBIT_END) + len(CODERABBIT_END)
        text = text[:start] + text[end:]
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    return text.strip()


def has_coderabbit(body):
    return CODERABBIT_START in body


def is_claude_code_generated(body):
    """Detect Claude Code generated descriptions (tend to be thorough)."""
    return "Generated with [Claude Code]" in body or "Generated with Claude Code" in body


def count_human_lines(human_text):
    return len([l.strip() for l in human_text.split("\n") if l.strip()])


def has_summary_section(text):
    """Check for a structured ## Summary section."""
    return bool(re.search(r"^#{1,3}\s*(Summary|Overview|Changes|What)", text, re.MULTILINE | re.IGNORECASE))


def has_test_plan_section(text):
    """Check for a structured test plan with checkboxes or steps."""
    return bool(re.search(
        r"^#{1,3}\s*(Test\s*[Pp]lan|Testing|How\s*to\s*[Tt]est|Verification|QA)",
        text, re.MULTILINE | re.IGNORECASE
    )) or bool(re.search(r"\[[\sx]\]", text))  # Checkbox pattern


def has_technical_details_section(text):
    """Check for technical details or notes section."""
    return bool(re.search(
        r"^#{1,3}\s*(Technical|Details|Notes|Implementation|Architecture|Root\s*[Cc]ause)",
        text, re.MULTILINE | re.IGNORECASE
    ))


def has_screenshots_or_media(text):
    """Detect actual embedded images/videos (not just keyword mentions)."""
    return bool(re.search(
        r"!\[.*?\]\(.*?\)|"  # markdown images
        r"https?://\S*\.(png|jpg|jpeg|gif|mp4|webm|mov|svg)\b|"
        r"<img\s|<video\s|"
        r"https?://\S*(screenshot|recording|screen|preview|figma)\S*",
        text, re.IGNORECASE
    ))


def has_quantified_test_results(text):
    """Detect actual test results with numbers (not just 'tested')."""
    return bool(re.search(
        r"\d+\s*(test|spec)s?\s*(pass|fail|succeed)|"
        r"(pass|fail|succeed)\w*\s*\d+|"
        r"\d+%\s*(success|coverage|pass)|"
        r"\d+/\d+\s*(pass|success|URLs|tests)",
        text, re.IGNORECASE
    ))


def explains_why(text):
    """Check if description explains WHY, not just WHAT."""
    why_patterns = [
        r"\b(because|root\s*cause|reason|issue\s*was|problem\s*was|caused\s*by)\b",
        r"\b(previously|before\s*this|the\s*old|was\s*broken|wasn't\s*working)\b",
        r"\b(to\s*fix|to\s*solve|to\s*resolve|to\s*address|to\s*prevent|to\s*avoid)\b",
        r"\b(motivation|context|background|rationale)\b",
    ]
    return any(re.search(p, text, re.IGNORECASE) for p in why_patterns)


def has_structured_content(text):
    """Check for headers, bullets, or numbered lists."""
    has_headers = bool(re.search(r"^#{1,4}\s", text, re.MULTILINE))
    has_bullets = bool(re.search(r"^\s*[-*]\s", text, re.MULTILINE))
    has_numbered = bool(re.search(r"^\s*\d+\.\s", text, re.MULTILINE))
    return has_headers or has_bullets or has_numbered


# ─── Main Scoring Function ────────────────────────────────

def score_description_llm(pr):
    """Score PR description with LLM-level nuance.

    Returns (score: int, reason: str)
    """
    body = pr.get("description", "") or ""
    title = pr.get("title", "")
    file_count = pr.get("file_count", 0)
    pr_type = pr.get("pr_type", "code")

    # ─── Score 1: Empty / Meaningless ───────────────────
    if not body.strip():
        return 1, "Empty description"

    text = body.strip()
    lines = [l.strip() for l in text.split("\n") if l.strip()]

    if len(lines) <= 1 and len(text) < 30:
        return 1, "Trivially short (single line, <30 chars)"

    # Check if body is just the truncated title continuation
    if text.startswith("…") or text.startswith("..."):
        if len(text) < 50:
            return 1, "Only truncated title continuation"

    # ─── Extract content layers ─────────────────────────
    has_cr = has_coderabbit(body)
    is_claude = is_claude_code_generated(body)
    human_text = extract_human_content(body)
    human_lines = count_human_lines(human_text)
    human_len = len(human_text)

    # ─── Score 2: Only auto-generated ───────────────────
    if has_cr and human_len < 15:
        return 2, "Only auto-generated CodeRabbit summary, no human content"

    # ─── Evaluate quality signals ───────────────────────
    eval_text = human_text if human_text else text

    signals = {
        "has_summary": has_summary_section(eval_text),
        "has_test_plan": has_test_plan_section(eval_text),
        "has_technical_details": has_technical_details_section(eval_text),
        "has_screenshots": has_screenshots_or_media(eval_text),
        "has_quantified_tests": has_quantified_test_results(eval_text),
        "explains_why": explains_why(eval_text),
        "has_structure": has_structured_content(eval_text),
        "is_claude_code": is_claude,
        "substantial_explanation": human_len > 200,
        "moderate_explanation": 50 < human_len <= 200,
    }

    # ─── Score 5: Excellent ─────────────────────────────
    # Thorough explanation + test plan + testing evidence
    if (signals["has_summary"] and signals["has_test_plan"]):
        if signals["has_quantified_tests"] or signals["has_screenshots"]:
            return 5, "Thorough summary with test plan and quantified results/visual evidence"
        if signals["has_technical_details"]:
            return 5, "Thorough summary with test plan and technical details"
        if signals["substantial_explanation"] and signals["explains_why"]:
            return 5, "Detailed summary with test plan and clear rationale"
        return 5, "Well-structured summary with test plan"

    # Claude Code descriptions with summary + test plan are typically 5
    if is_claude and signals["has_summary"] and signals["substantial_explanation"]:
        if signals["has_test_plan"]:
            return 5, "Claude Code generated: thorough summary with test plan"
        return 4, "Claude Code generated: detailed summary"

    # Detailed root cause analysis + fix explanation
    if signals["explains_why"] and signals["substantial_explanation"] and signals["has_structure"]:
        if signals["has_test_plan"] or signals["has_quantified_tests"]:
            return 5, "Root cause analysis with fix explanation and test evidence"
        return 4, "Detailed root cause analysis with structured fix explanation"

    # ─── Score 4: Good ──────────────────────────────────
    # Clear what/why + structured + testing mention
    if signals["has_summary"] and signals["substantial_explanation"]:
        return 4, "Structured summary with substantial explanation"

    if signals["substantial_explanation"] and signals["has_structure"]:
        if signals["explains_why"]:
            return 4, "Structured explanation with clear rationale"
        return 4, "Well-structured substantial explanation"

    if signals["substantial_explanation"] and signals["has_test_plan"]:
        return 4, "Substantial explanation with test plan"

    # Detailed human description without formal sections but good content
    if human_len > 300 and signals["has_structure"]:
        return 4, "Detailed structured description"

    # ─── Score 3: Adequate ──────────────────────────────
    # Explains what changed with some structure
    if signals["moderate_explanation"] and signals["has_structure"]:
        return 3, "Brief structured explanation of changes"

    if signals["moderate_explanation"] and signals["explains_why"]:
        return 3, "Brief explanation with rationale"

    if signals["substantial_explanation"]:
        return 3, "Substantial explanation but lacks structure"

    # Brief but appropriate for small changes
    if human_len > 30 and file_count <= 3:
        # Small change with a brief human note is adequate
        if has_cr:
            return 3, "Brief human context supplementing CodeRabbit summary"
        if human_lines >= 2:
            return 3, "Brief but proportionate description for small change"

    # Single meaningful sentence beyond title restatement
    if human_len > 50 and human_lines >= 1:
        # Check it's not just restating the title
        title_words = set(title.lower().split())
        human_words = set(eval_text.lower().split())
        overlap = len(title_words & human_words) / max(len(title_words), 1)
        if overlap < 0.7:  # Adds info beyond the title
            return 3, "Adds context beyond the PR title"

    # ─── Score 2: Minimal ───────────────────────────────
    if has_cr and human_len < 80:
        return 2, "Minimal human text supplementing CodeRabbit"

    if human_len < 50:
        return 2, "Very brief description with minimal context"

    if human_lines <= 2 and not signals["has_structure"]:
        return 2, "Short unstructured description"

    # Default: has some human content but doesn't meet score 3 criteria
    return 2, "Human content present but lacks structure or depth"


# ─── Main ─────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="LLM-informed description scoring")
    parser.add_argument("--input", default="classified_prs.json")
    parser.add_argument("--output", default="llm_scores.json")
    args = parser.parse_args()

    print("=" * 60)
    print("Step 3b: Score Descriptions (LLM-Informed)")
    print("=" * 60)

    with open(args.input) as f:
        raw = json.load(f)

    # Accept both the engineer-quality-matrix format ({"prs": [...]}) and the
    # legacy QAF format (a flat list of classified PRs).
    if isinstance(raw, dict) and "prs" in raw:
        prs = raw["prs"]
    elif isinstance(raw, list):
        prs = raw
    else:
        prs = []

    scores = {}
    score_dist = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}

    for pr in prs:
        # Normalize field names (engineer-quality-matrix uses number/body/changedFiles,
        # QAF uses pr_num/description/file_count). score_description_llm reads
        # description/file_count/pr_type — map accordingly.
        normalized = {
            "description": pr.get("description", pr.get("body", "")) or "",
            "title": pr.get("title", ""),
            "file_count": pr.get("file_count", pr.get("changedFiles", 0)) or 0,
            "pr_type": pr.get("pr_type", "code"),
        }
        score, reason = score_description_llm(normalized)
        # Key by URL (what fetch_quality_signals.py expects) and fall back to
        # pr_num/number for backward compatibility.
        url = pr.get("url", "")
        key = url or str(pr.get("pr_num", pr.get("number", "")))
        scores[key] = {
            "score": score,            # name expected by fetch_quality_signals
            "llm_score": score,        # legacy key
            "llm_reason": reason,
        }
        score_dist[score] += 1

    print(f"\n  Scored {len(scores)} PRs")
    print(f"\n  Distribution:")
    for s in range(1, 6):
        pct = round(score_dist[s] / len(scores) * 100, 1) if scores else 0
        bar = "█" * int(pct / 2)
        print(f"    Score {s}: {score_dist[s]:4d} ({pct:5.1f}%) {bar}")

    # Show comparison with rules-based if available
    rules_file = Path("rules_scores.json")
    if rules_file.exists():
        with open(rules_file) as f:
            rules = json.load(f)
        diffs = []
        for pr_key, llm_entry in scores.items():
            if pr_key in rules:
                diff = llm_entry["llm_score"] - rules[pr_key]["rules_score"]
                diffs.append(diff)
        if diffs:
            avg_diff = sum(diffs) / len(diffs)
            up = sum(1 for d in diffs if d > 0)
            down = sum(1 for d in diffs if d < 0)
            same = sum(1 for d in diffs if d == 0)
            print(f"\n  vs Rules-based:")
            print(f"    Higher: {up} PRs")
            print(f"    Lower:  {down} PRs")
            print(f"    Same:   {same} PRs")
            print(f"    Avg delta: {avg_diff:+.2f}")

    with open(args.output, "w") as f:
        json.dump(scores, f, indent=2)
    print(f"\n  Scores written to: {args.output}")


if __name__ == "__main__":
    main()

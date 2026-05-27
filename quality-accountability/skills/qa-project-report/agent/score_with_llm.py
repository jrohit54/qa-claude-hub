#!/usr/bin/env python3
"""
LiteLLM-backed PR description scorer.

Wraps the heuristic scorer in scripts/score_descriptions_llm.py with LiteLLM API calls.
Falls back to heuristic scoring per-PR if the API call fails or the key is not set.

Usage:
    python score_with_llm.py [--input enriched_prs.json]
                             [--output llm_scores.json]
                             [--config config.yaml]

Environment variables:
    LITELLM_API_KEY        API key for the LiteLLM proxy (required)
    LITELLM_BASE_URL       Override base_url from config.yaml
    CF_ACCESS_CLIENT_SECRET  Cloudflare Access service token secret
"""

import argparse
import json
import logging
import os
import re
import sys
import time
import traceback
from pathlib import Path

import httpx
import yaml

# Reuse heuristic scorer from existing scripts without modification
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
from score_descriptions_llm import score_description_llm, extract_human_content


SYSTEM_PROMPT = """\
You are a QA engineering expert scoring PR descriptions on a 1–5 quality scale.
Return ONLY a JSON array — no prose, no markdown fences, no extra text.

Rubric:
1 – Empty, trivially short (<30 chars), or only restates the PR title
2 – Minimal: very brief or only auto-generated (CodeRabbit) with no human text
3 – Adequate: explains what changed with some structure or rationale
4 – Good: clear what + why, structured, mentions testing approach
5 – Excellent: thorough summary + test plan + evidence (screenshots, results, AC validation)

Rules:
- Evaluate only human-written content; CodeRabbit blocks have already been stripped
- Descriptions containing "Generated with Claude Code" with a summary and test plan → 5
- For small PRs (≤3 files): brief descriptions can score 3 if they add meaningful context
- Never fabricate — only use what is in the description

Output format — strict JSON array, one entry per PR in the input order:
[{"pr_num": 123, "score": 4, "reason": "one-line reason"}, ...]
"""


def _load_config(config_path):
    try:
        with open(config_path) as f:
            return yaml.safe_load(f) or {}
    except FileNotFoundError:
        return {}


def _build_batch_prompt(batch):
    items = []
    for pr in batch:
        body = pr.get("description", "") or ""
        human_text = extract_human_content(body)
        items.append({
            "pr_num": pr["pr_num"],
            "title": pr.get("title", ""),
            "file_count": pr.get("changed_files_count") or pr.get("file_count", 0),
            "description": human_text[:2000],
        })
    return (
        "Score these PR descriptions:\n\n```json\n"
        + json.dumps(items, indent=2)
        + "\n```"
    )


def _parse_batch_response(text, batch, log):
    batch_by_num = {str(pr["pr_num"]): pr for pr in batch}
    result = {}
    try:
        text = re.sub(r"^```(?:json)?\s*", "", text.strip(), flags=re.MULTILINE)
        text = re.sub(r"\s*```$", "", text.strip(), flags=re.MULTILINE)
        items = json.loads(text)
        for item in items:
            result[str(item["pr_num"])] = {"llm_score": int(item["score"]), "llm_reason": item["reason"]}
    except Exception as e:
        log.warning("failed to parse LLM response (%s), using heuristic fallback for batch", e)

    missing = set(batch_by_num.keys()) - set(result.keys())
    if missing:
        log.info("heuristic fallback for %d PR(s) not returned by model", len(missing))
        for pr_num in missing:
            score, reason = score_description_llm(batch_by_num[pr_num])
            result[pr_num] = {"llm_score": score, "llm_reason": reason}

    return result


def score_all(prs, config_path):
    """Score all PRs via LiteLLM. Returns (scores_dict, token_usage_dict)."""
    from openai import OpenAI

    log_path = Path(__file__).parent.parent / "scripts" / "output" / "scorer.log"
    log_path.parent.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[
            logging.FileHandler(log_path, mode="w"),
            logging.StreamHandler(sys.stderr),
        ],
    )
    log = logging.getLogger("scorer")
    log.info("score_all start — %d PRs", len(prs))

    cfg = _load_config(config_path)
    llm_cfg = cfg.get("litellm", {})

    base_url = os.environ.get("LITELLM_BASE_URL") or llm_cfg.get("base_url")
    api_key = os.environ.get("LITELLM_API_KEY", "placeholder")
    model = llm_cfg.get("model", "claude-sonnet-4-6")
    max_tokens = int(llm_cfg.get("max_tokens", 4000))
    batch_size = int(llm_cfg.get("batch_size", 50))
    cf_client_id = llm_cfg.get("cf_access_client_id", "")
    cf_client_secret = os.environ.get("CF_ACCESS_CLIENT_SECRET", "")

    if not base_url:
        log.error("LITELLM_BASE_URL not set and not in config.yaml")
        sys.exit(1)

    log.info("config: model=%s max_tokens=%d batch_size=%d base_url=%s", model, max_tokens, batch_size, base_url)

    try:
        http_client = httpx.Client(verify=True)
        client = OpenAI(
            base_url=base_url,
            api_key=api_key,
            http_client=http_client,
            default_headers={
                "CF-Access-Client-Id": cf_client_id,
                "CF-Access-Client-Secret": cf_client_secret,
            },
        )
    except Exception as e:
        log.error("client init failed: %s\n%s", e, traceback.format_exc())
        raise

    batches = [prs[i:i + batch_size] for i in range(0, len(prs), batch_size)]

    print(f"\n{'='*55}")
    print("  LLM Description Scoring")
    print(f"{'='*55}")
    print(f"  PRs:      {len(prs)}")
    print(f"  Model:    {model}")
    print(f"  Batches:  {len(batches)} (batch size: {batch_size})")
    print(f"  Endpoint: {base_url}")
    print(f"  Log:      {log_path}")

    scores = {}
    total_input = total_output = 0

    for i, batch in enumerate(batches, 1):
        if i > 1:
            time.sleep(3)
        print(f"\n  Batch {i}/{len(batches)} ({len(batch)} PRs)...", flush=True)
        prompt = _build_batch_prompt(batch)
        log.info("batch %d/%d — %d PRs, prompt_len=%d chars", i, len(batches), len(batch), len(prompt))

        response = None
        for attempt in range(1, 3):
            try:
                response = client.chat.completions.create(
                    model=model,
                    max_tokens=max_tokens,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                )
                break
            except Exception as e:
                if attempt < 2:
                    log.warning("batch %d attempt %d failed: %s — retrying in 5s", i, attempt, e)
                    print(f"    batch {i} attempt {attempt} failed, retrying in 5s...", file=sys.stderr)
                    time.sleep(5)
                else:
                    log.error("API call failed on batch %d after 2 attempts: %s\n%s", i, e, traceback.format_exc())
                    print(f"    ERROR on batch {i}: {e} — heuristic fallback for this batch", file=sys.stderr)
                    for pr in batch:
                        score, reason = score_description_llm(pr)
                        scores[str(pr["pr_num"])] = {"llm_score": score, "llm_reason": reason}

        if response is None:
            continue

        text = response.choices[0].message.content or ""
        finish_reason = response.choices[0].finish_reason
        log.info("batch %d response: finish_reason=%s response_len=%d", i, finish_reason, len(text))

        if finish_reason == "length":
            log.warning("batch %d truncated — consider reducing batch_size or max_tokens", i)
            print(f"    WARNING: batch {i} response truncated", file=sys.stderr)

        usage = response.usage
        in_tok = usage.prompt_tokens if usage else 0
        out_tok = usage.completion_tokens if usage else 0
        total_input += in_tok
        total_output += out_tok

        batch_scores = _parse_batch_response(text, batch, log)
        scores.update(batch_scores)
        print(f"    Scored {len(batch_scores)} (+{in_tok}in/{out_tok}out tokens)", flush=True)

    log.info("done — scored %d PRs, input=%d output=%d", len(scores), total_input, total_output)

    # Anthropic list price for claude-opus-4-6 (no extra API call needed)
    in_cost = total_input / 1_000_000 * 15.0
    out_cost = total_output / 1_000_000 * 75.0
    total_usd = in_cost + out_cost
    usd_to_eur = 0.92

    print(f"\n{'─'*55}")
    print(f"  Token usage: {total_input:,} in / {total_output:,} out / {total_input + total_output:,} total")
    print(f"  Est. cost:   ${total_usd:.4f} USD  /  €{total_usd * usd_to_eur:.4f} EUR")
    print(f"  (list price: $15/M in · $75/M out)")
    print(f"{'─'*55}")

    return scores, {
        "model": model,
        "input_tokens": total_input,
        "output_tokens": total_output,
        "total_tokens": total_input + total_output,
        "input_cost_usd": round(in_cost, 4),
        "output_cost_usd": round(out_cost, 4),
        "total_cost_usd": round(total_usd, 4),
        "input_cost_eur": round(in_cost * usd_to_eur, 4),
        "output_cost_eur": round(out_cost * usd_to_eur, 4),
        "total_cost_eur": round(total_usd * usd_to_eur, 4),
    }


def main():
    parser = argparse.ArgumentParser(description="LLM description scoring via LiteLLM")
    parser.add_argument("--input", default="../scripts/output/enriched_prs.json")
    parser.add_argument("--output", default="../scripts/output/llm_scores.json")
    parser.add_argument("--config", default=Path(__file__).parent / "config.yaml", type=Path)
    args = parser.parse_args()

    with open(args.input) as f:
        prs = json.load(f)

    scores, token_usage = score_all(prs, args.config)

    token_usage_path = Path(args.output).parent / "token_usage.json"
    with open(token_usage_path, "w") as f:
        json.dump(token_usage, f, indent=2)
    print(f"\n  Token usage written to: {token_usage_path}")

    score_dist = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
    for entry in scores.values():
        score_dist[entry["llm_score"]] += 1

    print(f"\n  Scored {len(scores)} PRs")
    for s in range(1, 6):
        pct = round(score_dist[s] / len(scores) * 100, 1) if scores else 0
        print(f"    Score {s}: {score_dist[s]:4d} ({pct:5.1f}%) {'█' * int(pct / 2)}")

    with open(args.output, "w") as f:
        json.dump(scores, f, indent=2)
    print(f"\n  Scores written to: {args.output}")


if __name__ == "__main__":
    main()

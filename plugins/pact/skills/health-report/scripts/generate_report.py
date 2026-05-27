#!/usr/bin/env python3
"""
Stage 5: Generate self-contained HTML report and CSV from aggregated data.

Usage:
    python3 generate_report.py [--aggregated aggregated.json] [--output-dir output]
                               [--history history_data.json]
"""
import argparse
import base64
import csv
import json
from datetime import datetime, timezone
from pathlib import Path

import requests
from jinja2 import Environment, FileSystemLoader

from config import (
    AGGREGATED_FILE, DEFAULT_BROKER_URL, GITHUB_BASE_URL,
    DEPLOYBOT_URL_TEMPLATE, COMMIT_URL_TEMPLATE, DEFAULT_GITHUB_HOST,
    HIDDEN_SERVICES, IQ_REPORT_DETAIL_URL,
)

TEMPLATES_DIR = Path(__file__).parent / "templates"


def _badge_to_data_uri(url: str, allowed_origins: tuple[str, ...] = ()) -> str:
    """Fetch a badge SVG and return it as a base64 data URI.

    IQ sanitizes uploaded HTML and strips external src attributes from <img> tags.
    Embedding badges as data URIs makes them self-contained and immune to sanitization.
    Falls back to the original URL if the fetch fails (for local viewing).

    Only fetches URLs that start with one of allowed_origins to prevent SSRF.
    """
    if allowed_origins and not any(url.startswith(origin) for origin in allowed_origins):
        return url
    try:
        r = requests.get(url, timeout=5, headers={"User-Agent": "Claude-Code/1.0"})
        if r.ok:
            content_type = r.headers.get("content-type", "image/svg+xml").split(";")[0].strip()
            b64 = base64.b64encode(r.content).decode()
            return f"data:{content_type};base64,{b64}"
    except Exception:
        pass
    return url


def _inline_badge_images(services: list, broker_url: str = DEFAULT_BROKER_URL) -> None:
    """Fetch and inline all badge images as data URIs (mutates in place).

    Covers both ci_badges (from repo_mappings.json) and pact_pair_badges
    (auto-generated from broker matrix). IQ sanitizes uploaded HTML and strips
    external src attributes — data URIs bypass this.
    """
    allowed_origins = (broker_url, GITHUB_BASE_URL)
    for svc in services:
        for badge in svc.get("ci_badges", []):
            badge["data_uri"] = _badge_to_data_uri(badge["image_url"], allowed_origins)
        for badge in svc.get("pact_pair_badges", []):
            badge["data_uri"] = _badge_to_data_uri(badge["image_url"], allowed_origins)


CI_BADGE_TYPES = ["on-deploy", "consumer-test", "provider-test"]


def _build_pact_pair_badges(services: list, cp_matrix: dict, broker_url: str) -> None:
    """Attach auto-generated pact pair badges to each broker service (mutates in place).

    For each consumer-provider pair in the matrix, the consumer service gets a
    '→ {provider}' entry and the provider service gets a '← {consumer}' entry.
    Gap services (source != 'broker') are skipped.
    """
    svc_map = {s["name"]: s for s in services if s.get("source") == "broker"}

    for consumer, providers in cp_matrix.items():
        for provider in providers:
            pair_url_base = f"{broker_url}/pacts/provider/{provider}/consumer/{consumer}"
            image_url = f"{pair_url_base}/latest/badge.svg"
            link_url = f"{pair_url_base}/latest"

            if consumer in svc_map:
                counterpart = provider.removesuffix("-service")
                svc_map[consumer].setdefault("pact_pair_badges", []).append({
                    "role": "consumer",
                    "counterpart": counterpart,
                    "label": f"→ {counterpart}",
                    "image_url": image_url,
                    "link_url": link_url,
                })

            if provider in svc_map:
                counterpart = consumer.removesuffix("-service")
                svc_map[provider].setdefault("pact_pair_badges", []).append({
                    "role": "provider",
                    "counterpart": counterpart,
                    "label": f"← {counterpart}",
                    "image_url": image_url,
                    "link_url": link_url,
                })

    # Ensure all broker services have the key, even if no pairs found
    for svc in services:
        if svc.get("source") == "broker":
            svc.setdefault("pact_pair_badges", [])


def _build_ci_cards_context(services: list) -> None:
    """Add ci_badges_by_type dict to each broker service (mutates in place).

    Keys are always the three canonical types; value is the badge dict or None
    (None renders as 'not configured' in the template).
    Gap services are skipped.
    """
    for svc in services:
        if svc.get("source") != "broker":
            continue
        by_type = {t: None for t in CI_BADGE_TYPES}
        for badge in svc.get("ci_badges", []):
            t = badge.get("type")
            if t in by_type:
                by_type[t] = badge
        svc["ci_badges_by_type"] = by_type


def deploybot_url(gh_org: str, repo: str) -> str:
    return DEPLOYBOT_URL_TEMPLATE.format(org=gh_org, repo=repo)


def commit_url(gh_org: str, repo: str, sha: str, host: str = DEFAULT_GITHUB_HOST) -> str:
    return COMMIT_URL_TEMPLATE.format(github_host=host, org=gh_org, repo=repo, sha=sha)


def build_snapshot(data: dict, previous_uuids: list) -> dict:
    """Build the pact-snapshot dict to embed in the HTML report.

    This block enables chain-based history recovery: if history.json is lost,
    fetching any previously shared IQ report and reading its previous_uuids
    is sufficient to reconstruct the chain.
    """
    broker_services = [s for s in data["services"] if s.get("source") == "broker"]
    nirvana_avg = (
        sum(s["nirvana_passing"] for s in broker_services) / len(broker_services)
        if broker_services else 0.0
    )
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "blocked_count": data["summary"]["blocked_count"],
        "pending_count": data["summary"]["pending_count"],
        "nirvana_avg": round(nirvana_avg, 2),
        "services": [
            {
                "name": s["name"],
                "nirvana_score": s["nirvana_passing"],
                "nirvana_color": s["nirvana_color"],
            }
            for s in broker_services
        ],
        "previous_uuids": previous_uuids,
    }


def compute_deltas(
    current_blocked: int,
    current_pending: int,
    current_nirvana_avg: float,
    history_data: dict | None,
) -> dict | None:
    """Return delta dict vs. last run, or None if no history available."""
    if not history_data:
        return None
    runs = history_data.get("runs", [])
    if not runs:
        return None
    prev = runs[-1]  # most recent previous run
    return {
        "blocked_delta": current_blocked - prev["blocked_count"],
        "pending_delta": current_pending - prev["pending_count"],
        "nirvana_delta": round(current_nirvana_avg - prev["nirvana_avg"], 2),
    }


def build_action_plan(data: dict) -> list:
    """Return priority-ordered list of action items for the report.

    Priority:
      1. critical — blocked pairs (by days_blocked desc)
      2. critical — pending pacts (by age desc)
      3. high     — services without webhooks (Nirvana D8)
      4. high     — services with non-SHA versioning (Nirvana D2)
      5. info     — services with tribe/team Unknown
    """
    items = []

    # 1. Blocked pairs
    for row in sorted(data.get("blocked", []),
                      key=lambda r: r.get("days_blocked") or 0, reverse=True):
        if row["consumer"] in HIDDEN_SERVICES or row["provider"] in HIDDEN_SERVICES:
            continue
        items.append({
            "priority": "critical",
            "type": "blocked",
            "emoji": "🔴",
            "title": f"Fix failed verification: {row['consumer']} → {row['provider']}",
            "detail": (
                f"Blocked {row.get('days_blocked', '?')} days — "
                "provider must re-run verification"
            ),
            "services": [row["consumer"], row["provider"]],
            "days": row.get("days_blocked"),
        })

    # 2. Pending pacts
    for row in data.get("pending", []):
        if row["consumer"] in HIDDEN_SERVICES or row["provider"] in HIDDEN_SERVICES:
            continue
        items.append({
            "priority": "critical",
            "type": "pending",
            "emoji": "🔴",
            "title": f"Pending verification: {row['consumer']} → {row['provider']}",
            "detail": f"Version {row.get('consumer_version', '?')} not yet verified",
            "services": [row["consumer"]],
            "days": None,
        })

    # 3. No webhooks
    no_webhook = [
        s["name"] for s in data.get("services", [])
        if s.get("source") == "broker" and not s.get("has_webhook")
        and s["name"] not in HIDDEN_SERVICES
    ]
    if no_webhook:
        items.append({
            "priority": "high",
            "type": "no_webhook",
            "emoji": "🟡",
            "title": f"Configure webhooks for {len(no_webhook)} service(s)",
            "detail": "Nirvana D8 failing — webhooks trigger provider verification automatically",
            "services": no_webhook,
            "days": None,
        })

    # 4. Non-SHA versioning
    non_sha = [
        s["name"] for s in data.get("services", [])
        if s.get("source") == "broker" and not s.get("version_looks_like_sha")
        and s["name"] not in HIDDEN_SERVICES
    ]
    if non_sha:
        items.append({
            "priority": "high",
            "type": "non_sha_version",
            "emoji": "🟡",
            "title": f"Switch to git SHA versioning for {len(non_sha)} service(s)",
            "detail": "Nirvana D2 failing — use commit SHA as pact version for traceability",
            "services": non_sha,
            "days": None,
        })

    # 5. Unknown tribe (exclude hidden/example services)
    unknown = [
        s["name"] for s in data.get("services", [])
        if s.get("source") == "broker" and s.get("tribe") == "Unknown"
        and s["name"] not in HIDDEN_SERVICES
    ]
    if unknown:
        items.append({
            "priority": "info",
            "type": "unknown_tribe",
            "emoji": "🟢",
            "title": f"Add {len(unknown)} service(s) to org_structure.json",
            "detail": "Tribe/team Unknown — add entries to quality-accountability/data/org_structure.json",
            "services": unknown,
            "days": None,
        })

    return items


def _label_history_runs(runs: list) -> list:
    """Add a human-readable `label` (e.g. 'Apr 6 14:32') and IQ URL to each run."""
    result = []
    for run in runs:
        iso = run.get("generated_at", "")
        try:
            dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
            label = dt.strftime("%b ") + str(dt.day) + dt.strftime(" %H:%M UTC")
        except ValueError:
            label = iso[:16].replace("T", " ")
        uuid = run.get("uuid", "")
        result.append({**run, "label": label, "iq_url": IQ_REPORT_DETAIL_URL + uuid if uuid else ""})
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--aggregated", default=AGGREGATED_FILE)
    parser.add_argument("--output-dir", default="output")
    parser.add_argument("--broker-url", default=DEFAULT_BROKER_URL)
    parser.add_argument("--history", default=None,
                        help="Path to history_data.json from Stage 0")
    args = parser.parse_args()

    with open(args.aggregated) as f:
        data = json.load(f)

    # Load history if available
    history_data = None
    if args.history and Path(args.history).exists():
        with open(args.history) as f:
            history_data = json.load(f)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(exist_ok=True)

    print("=" * 60)
    print("Stage 5: Generate Report")
    print("=" * 60)

    # Compute derived values — exclude hidden/example services from metrics
    broker_services = [s for s in data["services"] if s.get("source") == "broker"]
    visible_broker_services = [s for s in broker_services if s["name"] not in HIDDEN_SERVICES]
    nirvana_avg = (
        sum(s["nirvana_passing"] for s in visible_broker_services) / len(visible_broker_services)
        if visible_broker_services else 0.0
    )
    visible_blocked = [
        r for r in data["blocked"]
        if r["consumer"] not in HIDDEN_SERVICES and r["provider"] not in HIDDEN_SERVICES
    ]
    visible_pending = [
        r for r in data["pending"]
        if r["consumer"] not in HIDDEN_SERVICES and r["provider"] not in HIDDEN_SERVICES
    ]

    previous_uuids = [r["uuid"] for r in (history_data.get("runs", []) if history_data else [])]
    snapshot = build_snapshot(data, previous_uuids=previous_uuids)
    deltas = compute_deltas(
        current_blocked=len(visible_blocked),
        current_pending=len(visible_pending),
        current_nirvana_avg=nirvana_avg,
        history_data=history_data,
    )
    action_plan = build_action_plan(data)

    cp_matrix = data["consumer_provider_matrix"]

    # Build CI cards context (must run before _inline_badge_images)
    _build_pact_pair_badges(data["services"], cp_matrix, args.broker_url)
    _build_ci_cards_context(data["services"])

    # Inline badge images as data URIs so IQ sanitization cannot strip them
    _inline_badge_images(data["services"], broker_url=args.broker_url)

    # Build template context
    blocked_consumers = {r["consumer"] for r in visible_blocked}
    unknown_tribe_services = [s["name"] for s in data["services"] if s.get("tribe") == "Unknown" and s["name"] not in HIDDEN_SERVICES]

    env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)), autoescape=True)
    env.filters["keys"] = lambda d: list(d.keys()) if hasattr(d, "keys") else []
    env.filters["urlenc"] = lambda s: __import__("urllib.parse", fromlist=["quote"]).quote(str(s))
    template = env.get_template("report.html")

    ctx = {
        "services": data["services"],
        "environments": data["environments"],
        "blocked": data["blocked"],
        "pending": data["pending"],
        "cp_matrix": cp_matrix,
        "webhooks": data["webhooks"],
        "gaps": data["gaps"],
        "summary": {
            **data["summary"],
            "blocked_count": len(visible_blocked),
            "pending_count": len(visible_pending),
            "in_broker": len(visible_broker_services),
            "total_services": len(visible_broker_services) + len(data["gaps"]),
        },
        "visible_blocked": visible_blocked,
        "visible_pending": visible_pending,
        "visible_webhooks_count": sum(
            1 for w in data["webhooks"]
            if (w.get("consumer") or "") not in HIDDEN_SERVICES
            and (w.get("provider") or "") not in HIDDEN_SERVICES
        ),
        "matrix": data.get("matrix_rows", []),
        "blocked_consumers": blocked_consumers,
        "broker_url": args.broker_url,
        "github_base": GITHUB_BASE_URL,
        "generated_at": (lambda dt: f"{dt.strftime('%B')} {dt.day}, {dt.year} at {dt.strftime('%H:%M')} UTC")(datetime.now(timezone.utc)),
        "deploybot_url": deploybot_url,
        "commit_url": commit_url,
        "unknown_tribe_services": unknown_tribe_services,
        "hidden_services": list(HIDDEN_SERVICES),
        "ci_badge_types": CI_BADGE_TYPES,
        "ci_type_labels": {
            "on-deploy":     "on-deploy",
            "consumer-test": "consumer test",
            "provider-test": "provider test",
        },
        # New: history, deltas, action plan
        "nirvana_avg": round(nirvana_avg, 2),
        "deltas": deltas,
        "action_plan": action_plan,
        "history_runs": _label_history_runs(history_data.get("runs", []) if history_data else []),
    }

    # Render HTML and inject snapshot block
    html_path = output_dir / "pact_health_report.html"
    rendered = template.render(**ctx)
    snapshot_block = (
        f'\n<script type="application/json" id="pact-snapshot">\n'
        f'{json.dumps(snapshot, indent=2)}\n'
        f'</script>\n'
    )
    rendered = rendered.replace("<!-- PACT_SNAPSHOT_PLACEHOLDER -->", snapshot_block)
    with open(html_path, "w") as f:
        f.write(rendered)
    print(f"  HTML report: {html_path}")

    # Write CSV
    csv_path = output_dir / "pact_health.csv"
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "name", "tribe", "team", "gh_org", "source",
            "nirvana_passing", "nirvana_total", "nirvana_color",
            "has_published_pacts", "version_looks_like_sha",
            "has_verification_results", "pending_pacts_count",
            "has_deployed_versions", "has_webhook",
            "compatibility_tier",
        ])
        writer.writeheader()
        for svc in data["services"]:
            writer.writerow({k: svc.get(k, "") for k in writer.fieldnames})
    print(f"  CSV: {csv_path}")
    print(f"\n  Done! Open: {html_path}")


if __name__ == "__main__":
    main()

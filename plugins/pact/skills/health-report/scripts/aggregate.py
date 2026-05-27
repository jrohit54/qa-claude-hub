#!/usr/bin/env python3
"""
Stage 4: Aggregate per-service metrics, Nirvana score, and matrices.

Usage:
    python3 aggregate.py [--enriched enriched.json] [--output aggregated.json]
"""
import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from config import AGGREGATED_FILE, NIRVANA_GREEN, NIRVANA_YELLOW

SHA_RE = re.compile(r"^[0-9a-f]{7,40}$", re.IGNORECASE)


def _looks_like_sha(version: str) -> bool:
    return bool(SHA_RE.match(version))


def compute_nirvana_score(service: dict) -> tuple:
    """Return (passing_count, passing_count, total_dimensions) for a service.

    The first two values are identical by design: callers unpack as
    ``nirvana_score, nirvana_passing, nirvana_total = compute_nirvana_score(svc)``
    where both ``nirvana_score`` and ``nirvana_passing`` carry the same count.
    ``nirvana_score`` is kept for forward compatibility (e.g. a future weighted scheme).

    Dimensions (broker-checkable):
      D1: has_published_pacts
      D2: version_looks_like_sha
      D4: has_verification_results
      D6: pending_pacts_count == 0  (no stuck pending pacts)
      D7: has_deployed_versions
      D8: has_webhook
    """
    checks = [
        service.get("has_published_pacts", False),
        service.get("version_looks_like_sha", False),
        service.get("has_verification_results", False),
        service.get("pending_pacts_count", 1) == 0,
        service.get("has_deployed_versions", False),
        service.get("has_webhook", False),
    ]
    passing = sum(checks)
    return passing, passing, len(checks)


def build_consumer_provider_matrix(matrix_rows: list) -> dict:
    """Return {consumer: {provider: status}} where status is 'verified'|'unverified'."""
    matrix = {}
    for row in matrix_rows:
        consumer = row["consumer"]
        provider = row["provider"]
        if consumer not in matrix:
            matrix[consumer] = {}
        matrix[consumer][provider] = "verified" if row.get("verified") and row.get("success") else "unverified"
    return matrix


def _days_since(iso_timestamp: str | None) -> int | None:
    """Return number of days since an ISO 8601 timestamp, or None if not available."""
    if not iso_timestamp:
        return None
    try:
        dt = datetime.fromisoformat(iso_timestamp)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - dt).days
    except ValueError:
        return None


def find_blocked_services(matrix_rows: list) -> list:
    """Return rows where verification failed — these block can-i-deploy.
    Adds days_blocked based on when the pact was published."""
    blocked = [r for r in matrix_rows if not r.get("verified") or not r.get("success")]
    for row in blocked:
        row["days_blocked"] = _days_since(row.get("pact_created_at"))
    return blocked


def find_pending_pacts(matrix_rows: list) -> list:
    """Return rows where pact was not verified at all (no verification result)."""
    return [r for r in matrix_rows if not r.get("verified")]


def build_environment_matrix(deployed_versions: list) -> dict:
    """Return {service_name: {env_name: version}}."""
    matrix = {}
    for dv in deployed_versions:
        if not dv.get("currently_deployed"):
            continue
        svc = dv["service"]
        if svc not in matrix:
            matrix[svc] = {}
        matrix[svc][dv["env"]] = dv["version"]
    return matrix


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--enriched", default="enriched.json")
    parser.add_argument("--output", default=None)
    args = parser.parse_args()

    output_path = Path(args.output or AGGREGATED_FILE)

    with open(args.enriched) as f:
        data = json.load(f)

    print("=" * 60)
    print("Stage 4: Aggregate Metrics")
    print("=" * 60)

    matrix_rows = data["matrix"]
    deployed = data["deployed_versions"]
    webhooks = data["webhooks"]

    # Index webhooks by participant
    webhook_map = {}
    for w in webhooks:
        for name in [w.get("consumer"), w.get("provider")]:
            if name:
                webhook_map.setdefault(name, []).append(w)

    # Index deployed versions by service
    env_matrix = build_environment_matrix(deployed)

    # Index verifications by consumer
    has_verification = {r["provider"] for r in matrix_rows if r.get("verified")}
    has_pacts = {r["consumer"] for r in matrix_rows}

    # Per-service metrics
    per_service = []
    for svc in data["services"]:
        name = svc["name"]
        has_published = name in has_pacts
        latest_version = next(
            (r["consumer_version"] for r in matrix_rows if r["consumer"] == name), ""
        )
        pending_count = len(find_pending_pacts([r for r in matrix_rows if r["consumer"] == name]))

        svc_data = {
            **svc,
            "has_published_pacts": has_published,
            "version_looks_like_sha": _looks_like_sha(latest_version),
            "latest_version": latest_version,
            "has_verification_results": name in has_verification,
            "has_deployed_versions": name in env_matrix,
            "has_webhook": name in webhook_map,
            "pending_pacts_count": pending_count,
            "environments": env_matrix.get(name, {}),
        }

        nirvana, passing, total = compute_nirvana_score(svc_data)
        svc_data["nirvana_score"] = nirvana
        svc_data["nirvana_passing"] = passing
        svc_data["nirvana_total"] = total
        svc_data["nirvana_color"] = (
            "green" if passing >= NIRVANA_GREEN else
            "yellow" if passing >= NIRVANA_YELLOW else
            "red"
        )
        per_service.append(svc_data)

    blocked = find_blocked_services(matrix_rows)
    pending = find_pending_pacts(matrix_rows)
    cp_matrix = build_consumer_provider_matrix(matrix_rows)

    result = {
        "services": per_service,
        "environments": data["environments"],
        "blocked": blocked,
        "pending": pending,
        "consumer_provider_matrix": cp_matrix,
        "matrix_rows": matrix_rows,
        "webhooks": webhooks,
        "gaps": data["gaps"],
        "summary": {
            "total_services": len(per_service),
            "in_broker": sum(1 for s in per_service if s["source"] == "broker"),
            "gaps": len(data["gaps"]),
            "blocked_count": len(blocked),
            "pending_count": len(pending),
        },
    }

    print(f"  Services: {result['summary']['total_services']}")
    print(f"  Blocked: {result['summary']['blocked_count']}")
    print(f"  Pending: {result['summary']['pending_count']}")
    print(f"  Gaps: {result['summary']['gaps']}")

    with open(output_path, "w") as f:
        json.dump(result, f, indent=2)
    print(f"  Saved to: {output_path}")


if __name__ == "__main__":
    main()

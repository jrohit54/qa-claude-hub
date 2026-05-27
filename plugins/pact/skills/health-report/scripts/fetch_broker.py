#!/usr/bin/env python3
"""
Stage 1: Fetch data from Pact Broker REST API.

Usage:
    python3 fetch_broker.py [--broker-url URL] [--output FILE] [--no-cache]

PACT_BROKER_TOKEN is optional — the broker is open for reading on VPN.
Set it only if your broker requires authentication.

Output: broker_data.json
"""
import argparse
import json
import os
import sys
from pathlib import Path
from urllib.parse import quote, urlencode, urlparse

import requests

from config import DEFAULT_BROKER_URL, BROKER_CACHE_FILE


def broker_get(url: str, token: str) -> dict:
    """GET a Pact Broker endpoint. Raises on HTTP error."""
    headers = {"Accept": "application/hal+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    r = requests.get(url, headers=headers, timeout=30)
    r.raise_for_status()
    return r.json()


def parse_participants(response: dict) -> list:
    """Extract participant list from /pacticipants response."""
    return [
        {"name": p["name"]}
        for p in response.get("_embedded", {}).get("pacticipants", [])
    ]


def parse_environments(response: dict) -> list:
    """Extract environments from /environments response."""
    return [
        {"uuid": e["uuid"], "name": e["name"], "display_name": e.get("displayName", e["name"])}
        for e in response.get("_embedded", {}).get("environments", [])
    ]


def parse_deployed_versions(response: dict, env_name: str) -> list:
    """Extract deployed versions for an environment."""
    versions = []
    for dv in response.get("_embedded", {}).get("deployedVersions", []):
        embedded = dv.get("_embedded", {})
        versions.append({
            "service": embedded["pacticipant"]["name"],
            "version": embedded["version"]["number"],
            "env": env_name,
            "currently_deployed": dv.get("currentlyDeployed", False),
        })
    return versions


def parse_webhook_detail(response: dict) -> dict:
    """Parse a single webhook response into a flat dict."""
    return {
        "uuid": response.get("uuid", ""),
        "description": response.get("description", ""),
        "enabled": response.get("enabled", False),
        "consumer": (response.get("consumer") or {}).get("name"),
        "provider": (response.get("provider") or {}).get("name"),
        "events": [e.get("name") for e in response.get("events", [])],
    }


def parse_matrix_row(row: dict) -> dict:
    """Parse a single row from the matrix response."""
    verification = row.get("verificationResult")
    pact = row.get("pact", {})
    return {
        "consumer": row["consumer"]["name"],
        "consumer_version": row["consumer"]["version"]["number"],
        "provider": row["provider"]["name"],
        "verified": verification is not None,
        "success": verification.get("success", False) if verification else False,
        "pact_created_at": pact.get("createdAt"),
    }


def fetch_pact_created_at(broker_url: str, consumer: str, provider: str, token: str) -> str | None:
    """Fetch createdAt for a specific consumer-provider pact (latest version)."""
    url = f"{broker_url}/pacts/provider/{quote(provider)}/consumer/{quote(consumer)}/latest"
    try:
        data = broker_get(url, token)
        return data.get("createdAt")
    except Exception:
        return None


def fetch_all(broker_url: str, token: str) -> dict:
    """Fetch all relevant data from the Pact Broker."""
    print(f"  Fetching participants...")
    participants_resp = broker_get(f"{broker_url}/pacticipants", token)
    participants = parse_participants(participants_resp)
    print(f"  Found {len(participants)} participants")

    print(f"  Fetching environments...")
    envs_resp = broker_get(f"{broker_url}/environments", token)
    environments = parse_environments(envs_resp)
    print(f"  Found {len(environments)} environments: {[e['name'] for e in environments]}")

    deployed_versions = []
    for env in environments:
        print(f"  Fetching deployed versions for {env['name']}...")
        dv_resp = broker_get(f"{broker_url}/environments/{env['uuid']}/deployed-versions/currently-deployed", token)
        deployed_versions.extend(parse_deployed_versions(dv_resp, env["name"]))

    print(f"  Fetching webhooks...")
    webhooks_resp = broker_get(f"{broker_url}/webhooks", token)
    pb_webhooks = webhooks_resp.get("_links", {}).get("pb:webhooks", [])
    if isinstance(pb_webhooks, dict):
        pb_webhooks = [pb_webhooks]
    broker_host = urlparse(broker_url).netloc
    webhooks = []
    for wh_link in pb_webhooks:
        href = wh_link.get("href")
        if not href or urlparse(href).netloc != broker_host:
            continue
        try:
            detail = broker_get(href, token)
            webhooks.append(parse_webhook_detail(detail))
        except Exception as e:
            print(f"  Warning: could not fetch webhook {href}: {e}", file=sys.stderr)
    print(f"  Found {len(webhooks)} webhooks")

    print(f"  Fetching verification matrix...")
    names = [p["name"] for p in participants]
    params = []
    for name in names:
        params.append(("q[][pacticipant]", name))
        params.append(("q[][latest]", "true"))
    params.append(("latestby", "cvp"))

    matrix_resp = broker_get(f"{broker_url}/matrix?" + urlencode(params), token)
    matrix = [parse_matrix_row(row) for row in matrix_resp.get("matrix", [])]
    print(f"  Matrix has {len(matrix)} consumer-provider pairs")

    # For unverified rows missing pact_created_at, fetch it directly
    unverified = [r for r in matrix if not r["verified"] and not r.get("pact_created_at")]
    if unverified:
        print(f"  Fetching pact timestamps for {len(unverified)} unverified pair(s)...")
        for row in unverified:
            row["pact_created_at"] = fetch_pact_created_at(
                broker_url, row["consumer"], row["provider"], token
            )

    return {
        "broker_url": broker_url,
        "participants": participants,
        "environments": environments,
        "deployed_versions": deployed_versions,
        "webhooks": webhooks,
        "matrix": matrix,
    }


def main():
    parser = argparse.ArgumentParser(description="Fetch Pact Broker data")
    parser.add_argument("--broker-url", default=DEFAULT_BROKER_URL)
    parser.add_argument("--output", default=None)
    parser.add_argument("--no-cache", action="store_true")
    args = parser.parse_args()

    output_path = Path(args.output or BROKER_CACHE_FILE)

    if output_path.exists() and not args.no_cache:
        print(f"  Using cached broker data: {output_path}")
        return

    token = os.environ.get("PACT_BROKER_TOKEN", "")
    if not token:
        print("  NOTE: PACT_BROKER_TOKEN not set — using anonymous read access", file=sys.stderr)

    print("=" * 60)
    print("Stage 1: Fetch Pact Broker Data")
    print("=" * 60)
    print(f"  Broker: {args.broker_url}")

    data = fetch_all(args.broker_url, token)

    with open(output_path, "w") as f:
        json.dump(data, f, indent=2)
    print(f"\n  Saved to: {output_path}")


if __name__ == "__main__":
    main()

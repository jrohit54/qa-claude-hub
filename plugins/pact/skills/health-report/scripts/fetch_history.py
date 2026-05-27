#!/usr/bin/env python3
"""
Stage 0: Load run history and prepare history_data.json for Stage 5.

Manages persistent history at ~/.pact-health-report/history.json.
Each entry is a full run snapshot (same structure as the pact-snapshot
embedded in every generated HTML report + the IQ UUID).

Usage:
  # Before generating — export history_data.json for Stage 5
  python3 fetch_history.py [--output history_data.json]

  # After uploading to IQ — register the completed run
  python3 fetch_history.py register --report output/pact_health_report.html --uuid <iq-uuid>

  # If local history is lost — rebuild from IQ snapshot chain
  python3 fetch_history.py recover --seed-uuid <uuid>
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from config import HISTORY_FILE, HISTORY_DATA_FILE, PACT_HISTORY_MAX

IQ_MCP_URL = "https://api.yourcompany.com/qa-platform-mcp/mcp"


# ─── Shared helpers ────────────────────────────────────────────────────────────

def _get_api_key() -> str:
    """Read g-api-key from `claude mcp get qa-platform-reports`."""
    try:
        result = subprocess.run(
            ["claude", "mcp", "get", "qa-platform-reports"],
            capture_output=True, text=True, timeout=10,
        )
        for line in result.stdout.splitlines():
            if "g-api-key:" in line:
                return line.split("g-api-key:")[1].strip()
    except Exception:
        pass
    raise RuntimeError(
        "Could not read g-api-key. Run: claude mcp get qa-platform-reports"
    )


def _mcp_post(payload: dict, api_key: str) -> dict:
    """POST a JSON-RPC payload to the IQ MCP server."""
    try:
        import requests as _requests
    except ImportError:
        print("  ERROR: 'requests' not installed — run: pip install requests")
        sys.exit(1)

    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "User-Agent": "Claude-Code/1.0",
        "g-api-key": api_key,
    }
    resp = _requests.post(IQ_MCP_URL, json=payload, headers=headers, timeout=20)
    resp.raise_for_status()
    return resp.json()


def _extract_snapshot_from_html(html: str) -> dict | None:
    """Parse pact-snapshot JSON from HTML string."""
    m = re.search(
        r'<script[^>]+id="pact-snapshot"[^>]*>\s*(\{.*?\})\s*</script>',
        html, re.DOTALL,
    )
    if not m:
        return None
    return json.loads(m.group(1))


def _fetch_report_html_from_iq(uuid: str, api_key: str) -> str | None:
    """Fetch a report's HTML from IQ via MCP, returning the HTML string or None."""
    # MCP requires an initialize handshake first
    _mcp_post({
        "jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "Claude-Code", "version": "1.0"},
        },
    }, api_key)

    result = _mcp_post({
        "jsonrpc": "2.0", "id": 2, "method": "tools/call",
        "params": {"name": "get_report", "arguments": {"report_id": uuid}},
    }, api_key)

    content_blocks = result.get("result", {}).get("content", [])
    text = next((b["text"] for b in content_blocks if b.get("type") == "text"), None)
    if text is None:
        return None
    # IQ MCP returns HTML with JSON-escaped quotes (\") — unescape before parsing
    return text.replace('\\"', '"').replace("\\n", "\n").replace("\\\\", "\\")


def _load_history() -> dict:
    """Load persistent history. Detects and migrates the old UUID-list format."""
    if not HISTORY_FILE.exists():
        return {"runs": []}
    data = json.loads(HISTORY_FILE.read_text())
    if isinstance(data, list):
        # Old format: [{uuid, generated_at, title}, ...] — UUID pointers only, no snapshot data
        print(
            f"  NOTE: History file has old format ({len(data)} UUID entries).\n"
            "  Run `fetch_history.py recover --seed-uuid <last-uuid>` to restore full data."
        )
        return {"runs": []}
    return data


def _save_history(history: dict) -> None:
    """Trim to PACT_HISTORY_MAX and persist."""
    runs = sorted(history.get("runs", []), key=lambda r: r.get("generated_at", ""))
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    HISTORY_FILE.write_text(json.dumps({"runs": runs[-PACT_HISTORY_MAX:]}, indent=2))


# ─── Commands ──────────────────────────────────────────────────────────────────

def cmd_export(args) -> int:
    """Default mode: write history_data.json for Stage 5 to consume."""
    history = _load_history()
    runs = history.get("runs", [])
    output = Path(args.output or HISTORY_DATA_FILE)

    print("=" * 60)
    print("Stage 0: Load History")
    print("=" * 60)
    print(f"  Source : {HISTORY_FILE}")
    print(f"  Runs   : {len(runs)}")

    for r in runs[-3:]:
        ts = r.get("generated_at", "?")[:10]
        blocked = r.get("blocked_count", "?")
        avg = r.get("nirvana_avg", "?")
        uid = (r.get("uuid") or "")[:8] or "(no uuid)"
        print(f"    {ts}  blocked={blocked}  nirvana_avg={avg}  uuid={uid}...")

    output.write_text(json.dumps(history, indent=2))
    print(f"  → {output}")
    return 0


def cmd_register(args) -> int:
    """Register a completed run: extract its snapshot from HTML and persist."""
    print("=" * 60)
    print("Stage 0: Register Run")
    print("=" * 60)

    html = Path(args.report).read_text()
    snap = _extract_snapshot_from_html(html)
    if not snap:
        print(f"  ERROR: No pact-snapshot found in {args.report}")
        return 1

    if args.uuid:
        snap["uuid"] = args.uuid

    history = _load_history()
    known = {r.get("uuid") for r in history["runs"]}
    run_uuid = snap.get("uuid", "")

    if run_uuid and run_uuid in known:
        print(f"  Run {run_uuid[:8]}... already registered — skipping")
        return 0

    history["runs"].append(snap)
    _save_history(history)

    final_count = min(len(history["runs"]), PACT_HISTORY_MAX)
    print(f"  Registered : {snap.get('generated_at', '?')[:10]}")
    if run_uuid:
        print(f"  UUID       : {run_uuid}")
    print(f"  History    : {final_count} run(s) → {HISTORY_FILE}")
    return 0


def cmd_recover(args) -> int:
    """Rebuild history from IQ by following the snapshot chain from a seed UUID."""
    print("=" * 60)
    print("Stage 0: Recover History from IQ")
    print("=" * 60)

    try:
        api_key = _get_api_key()
    except RuntimeError as e:
        print(f"  ERROR: {e}")
        return 1

    seed = args.seed_uuid
    visited: set[str] = set()
    recovered: list[dict] = []

    print(f"  Fetching seed: {seed[:8]}...")
    try:
        html = _fetch_report_html_from_iq(seed, api_key)
    except Exception as e:
        print(f"  ERROR: Could not fetch seed report: {e}")
        return 1

    if not html:
        print("  ERROR: IQ returned no HTML content for the seed UUID")
        return 1

    snap = _extract_snapshot_from_html(html)
    if not snap:
        print("  ERROR: No pact-snapshot block found in the seed report")
        return 1

    snap["uuid"] = seed
    recovered.append(snap)
    visited.add(seed)
    previous_uuids = snap.get("previous_uuids", [])
    print(f"  Seed: {snap.get('generated_at', '?')[:10]} — {len(previous_uuids)} UUID(s) in chain")

    for uuid in previous_uuids:
        if uuid in visited:
            continue
        try:
            prev_html = _fetch_report_html_from_iq(uuid, api_key)
            if not prev_html:
                continue
            prev_snap = _extract_snapshot_from_html(prev_html)
            if not prev_snap:
                continue
            prev_snap["uuid"] = uuid
            recovered.append(prev_snap)
            visited.add(uuid)
            print(f"  Fetched: {prev_snap.get('generated_at', '?')[:10]}  uuid={uuid[:8]}...")
        except Exception as e:
            print(f"  WARNING: Could not fetch {uuid[:8]}...: {e}")

    recovered.sort(key=lambda r: r.get("generated_at", ""))
    history = {"runs": recovered}
    _save_history(history)

    output = Path(args.output or HISTORY_DATA_FILE)
    output.write_text(json.dumps(history, indent=2))

    print(f"\n  Recovered  : {len(history['runs'])} run(s)")
    print(f"  Saved      : {HISTORY_FILE}")
    print(f"  Exported   : {output}")
    return 0


# ─── Entry point ───────────────────────────────────────────────────────────────

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Manage pact health report run history",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--output", default=None,
        help=f"Output path for history_data.json (default: {HISTORY_DATA_FILE})",
    )

    sub = parser.add_subparsers(dest="cmd")

    reg = sub.add_parser("register", help="Append a completed run to history")
    reg.add_argument("--report", required=True, help="Path to the generated report HTML")
    reg.add_argument("--uuid", default=None, help="IQ report UUID returned after upload")

    rec = sub.add_parser("recover", help="Rebuild history from IQ snapshot chain")
    rec.add_argument("--seed-uuid", required=True, help="UUID of any previously uploaded IQ report")
    rec.add_argument("--output", default=None, help=f"Output path (default: {HISTORY_DATA_FILE})")

    args = parser.parse_args()

    if args.cmd == "register":
        return cmd_register(args)
    elif args.cmd == "recover":
        return cmd_recover(args)
    else:
        return cmd_export(args)


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""
Upload the generated Pact Health Report to YourCompany IQ via the MCP server API.

Why Python instead of the Claude MCP tool directly:
  The MCP upload_report tool requires passing the full HTML as a string parameter,
  which exceeds Claude's Read tool token limit (~10K) for reports over ~40KB.
  This script calls the MCP server directly using the g-api-key configured in
  Claude Code, bypassing the context-window constraint entirely.

Usage:
    python3 upload_to_iq.py [--html output/pact_health_report.html] [--date 2026-04-06]

Requires:
    pip install requests
    claude mcp get qa-platform-reports  # to verify the server is configured
"""
import argparse
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import requests

MCP_URL = "https://api.yourcompany.com/qa-platform-mcp/mcp"
DEFAULT_HTML = Path("/tmp/pact-health-report/output/pact_health_report.html")


def get_api_key() -> str:
    """Read g-api-key from `claude mcp get qa-platform-reports` output."""
    try:
        result = subprocess.run(
            ["claude", "mcp", "get", "qa-platform-reports"],
            capture_output=True, text=True, timeout=10
        )
        for line in result.stdout.splitlines():
            if "g-api-key:" in line:
                return line.split("g-api-key:")[1].strip()
    except Exception:
        pass
    raise RuntimeError(
        "Could not find g-api-key. Run: claude mcp get qa-platform-reports"
    )


def upload(html_path: Path, title: str, api_key: str) -> dict:
    html = html_path.read_text()
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "Claude-Code/1.0",
        "g-api-key": api_key,
        "Accept": "application/json, text/event-stream",
    }

    # Initialize MCP session
    requests.post(MCP_URL, json={
        "jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "Claude-Code", "version": "1.0"},
        },
    }, headers=headers, timeout=30)

    # Call upload_report tool
    r = requests.post(MCP_URL, json={
        "jsonrpc": "2.0", "id": 2, "method": "tools/call",
        "params": {
            "name": "upload_report",
            "arguments": {
                "title": title,
                "html_content": html,
                "visibility": "shared_with_link",
                "overwrite_option": "keep",
            },
        },
    }, headers=headers, timeout=60)
    r.raise_for_status()

    payload = r.json()
    text = payload["result"]["content"][0]["text"]
    return json.loads(text)


def register_run(html_path: Path, uuid: str) -> None:
    """Persist the completed run's snapshot to history via fetch_history.py."""
    scripts_dir = Path(__file__).parent
    fetch_history = scripts_dir / "fetch_history.py"
    result = subprocess.run(
        [sys.executable, str(fetch_history), "register", "--report", str(html_path), "--uuid", uuid],
        capture_output=False,
    )
    if result.returncode != 0:
        print(f"  WARNING: Could not register run in history (exit {result.returncode})")


def main():
    parser = argparse.ArgumentParser(description="Upload Pact Health Report to YourCompany IQ")
    parser.add_argument("--html", type=Path, default=DEFAULT_HTML)
    parser.add_argument("--date", default=date.today().isoformat())
    args = parser.parse_args()

    if not args.html.exists():
        print(f"ERROR: HTML file not found: {args.html}", file=sys.stderr)
        sys.exit(1)

    title = f"Pact Health Report — {args.date}"
    print(f"Uploading: {title}")

    api_key = get_api_key()
    result = upload(args.html, title, api_key)

    url = result["url"]
    uuid = result["id"]

    print(f"\n📊 YourCompany IQ: {url}")
    register_run(args.html, uuid)
    print(f"   Run registered in ~/.pact-health-report/history.json")


if __name__ == "__main__":
    main()

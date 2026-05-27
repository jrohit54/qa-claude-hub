#!/usr/bin/env python3
"""
Version bump check for claude-hub plugins.
Reads changed files from the GitHub PR API, checks if affected plugin
versions were bumped, and posts/updates an advisory PR comment.
Always exits 0 — this is an advisory check, never a merge blocker.
"""

import base64
import binascii
import json
import os
import sys
import urllib.request
import urllib.error
from pathlib import Path

# GitHub Actions provides these automatically on GHE:
#   GITHUB_API_URL    = https://github.yourcompany.com/api/v3
#   GITHUB_SERVER_URL = https://github.yourcompany.com
#   GITHUB_REPOSITORY = QA/claude-hub
# Read at module level for convenience; validated inside main() before use.
API_BASE       = os.getenv("GITHUB_API_URL", "")
SERVER_URL     = os.getenv("GITHUB_SERVER_URL", "")
GITHUB_TOKEN   = os.getenv("GITHUB_TOKEN", "")
PR_NUMBER      = os.getenv("PR_NUMBER", "")
BASE_SHA       = os.getenv("BASE_SHA", "")
HEAD_BRANCH    = os.getenv("HEAD_BRANCH", "")
REPO           = os.getenv("GITHUB_REPOSITORY", "")

COMMENT_MARKER = "<!-- version-bump-check -->"
BOT_LOGIN      = "github-actions[bot]"
API_TIMEOUT    = 15  # seconds per GitHub API call


def github_api(method: str, path: str, data: dict = None):
    """
    Make a GitHub API call. Returns parsed JSON or None on 404.
    Raises HTTPError for all other non-2xx responses.
    """
    url = f"{API_BASE}{path}"
    body = json.dumps(data).encode() if data else None
    req = urllib.request.Request(
        url,
        data=body,
        method=method,
        headers={
            "Authorization": f"Bearer {GITHUB_TOKEN}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=API_TIMEOUT) as resp:
            raw = resp.read()
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise


def discover_plugins(root: Path = Path(".")) -> list[str]:
    """
    Find all plugin root directories (those containing .claude-plugin/plugin.json).
    Excludes personal/. Returns paths relative to root, sorted longest-first
    for correct prefix matching.
    """
    plugins = []
    for plugin_json in root.rglob(".claude-plugin/plugin.json"):
        plugin_dir = plugin_json.parent.parent
        rel = plugin_dir.relative_to(root)
        rel_str = str(rel) + "/"
        if rel_str.startswith("personal/"):
            continue
        plugins.append(rel_str)
    return sorted(plugins, key=len, reverse=True)


def get_pr_changed_files() -> list[str]:
    """
    Fetch all files changed in the PR via GitHub API (paginated).
    Returns a list of file path strings.
    """
    files = []
    page = 1
    while True:
        batch = github_api(
            "GET",
            f"/repos/{REPO}/pulls/{PR_NUMBER}/files?per_page=100&page={page}",
        )
        if not batch:
            break
        files.extend(item["filename"] for item in batch)
        if len(batch) < 100:
            break
        page += 1
    return files


def map_files_to_plugins(changed_files: list[str], plugin_dirs: list[str]) -> set[str]:
    """
    Map each changed file to its owning plugin using longest-prefix match.
    plugin_dirs must be sorted longest-first.
    Returns the set of affected plugin directory strings.
    """
    affected = set()
    for filepath in changed_files:
        for plugin_dir in plugin_dirs:
            if filepath.startswith(plugin_dir):
                affected.add(plugin_dir)
                break
    return affected


def get_head_version(plugin_dir: str, root: Path = Path(".")) -> str | None:
    """
    Read the version from plugin.json on the current HEAD (filesystem).
    Returns None if the file doesn't exist (plugin deleted in this PR).
    Returns 'parse-error' if the JSON is malformed.
    """
    path = root / plugin_dir / ".claude-plugin" / "plugin.json"
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text())["version"]
    except (json.JSONDecodeError, KeyError):
        return "parse-error"


def get_base_version(plugin_dir: str) -> str | None:
    """
    Fetch the version from plugin.json on the base commit via GitHub API.
    Returns None if the plugin didn't exist on base (new plugin in this PR).
    Returns 'parse-error' if the JSON is malformed.
    """
    path = f"{plugin_dir}.claude-plugin/plugin.json"
    resp = github_api(
        "GET",
        f"/repos/{REPO}/contents/{path}?ref={BASE_SHA}",
    )
    if resp is None:
        return None
    try:
        raw = base64.b64decode(resp["content"]).decode()
        return json.loads(raw)["version"]
    except (KeyError, json.JSONDecodeError, binascii.Error, UnicodeDecodeError):
        return "parse-error"


def find_existing_comment() -> int | None:
    """
    Search PR comments for one containing COMMENT_MARKER.
    Returns the comment ID or None if not found.
    Paginates through all comments (per_page=100).
    """
    page = 1
    while True:
        batch = github_api(
            "GET",
            f"/repos/{REPO}/issues/{PR_NUMBER}/comments?per_page=100&page={page}",
        )
        if not batch:
            break
        for comment in batch:
            body = comment.get("body", "")
            author = (comment.get("user") or {}).get("login", "")
            if COMMENT_MARKER in body and author == BOT_LOGIN:
                return comment["id"]
        if len(batch) < 100:
            break
        page += 1
    return None


def post_or_update_comment(comment_id: int | None, body: str) -> None:
    """Create a new PR comment or update an existing one."""
    if comment_id is None:
        github_api(
            "POST",
            f"/repos/{REPO}/issues/{PR_NUMBER}/comments",
            {"body": body},
        )
    else:
        github_api(
            "PATCH",
            f"/repos/{REPO}/issues/comments/{comment_id}",
            {"body": body},
        )


def delete_comment(comment_id: int) -> None:
    """Delete an existing PR comment."""
    github_api("DELETE", f"/repos/{REPO}/issues/comments/{comment_id}")


def build_warning_comment(plugins_status: dict, pr_number: str) -> str:
    """
    Build the advisory warning comment body.
    plugins_status: {plugin_dir: {head, base, bumped}}
    """
    pr_url = f"{SERVER_URL}/{REPO}/pull/{pr_number}"
    repo_short = REPO.split("/")[-1]
    repo_org = REPO.split("/")[0]

    rows = []
    for plugin_dir, info in sorted(plugins_status.items()):
        name = plugin_dir.rstrip("/")
        version = info["head"] or "unknown"
        if info["bumped"]:
            status = f"✅ bumped → {version}"
        else:
            status = "❌ not bumped"
        rows.append(f"| `{name}` | {info['base'] or 'N/A'} | {status} |")
    table = "\n".join(rows)

    prompts = []
    for plugin_dir, info in sorted(plugins_status.items()):
        if info["bumped"]:
            continue
        name = plugin_dir.rstrip("/")
        version = info["head"] or "unknown"
        prompt = (
            f"PR {repo_org}/{repo_short}#{pr_number} ({pr_url}),\n"
            f"branch `{HEAD_BRANCH}`. The `{name}` plugin (currently v{version}) was modified.\n"
            f"\n"
            f"1. Analyze the changes and determine whether a major, minor, or patch version\n"
            f"   bump is appropriate. Apply it to `{plugin_dir}.claude-plugin/plugin.json` if needed.\n"
            f"\n"
            f"2. Check the `{name}` entry in the root README.md version table and sync it\n"
            f"   with the current plugin.json version — whether or not a bump was applied.\n"
            f"\n"
            f"3. If any file changed in steps 1 or 2, stage both files explicitly by name\n"
            f"   and commit with a `chore:` conventional commit explaining WHY the bump was\n"
            f"   needed, not what changed. Do not add Co-Authored-By.\n"
            f"\n"
            f"4. Push the commit.\n"
            f"\n"
            f"5. Save a memory: when working in any claude-hub plugin directory, always check\n"
            f"   whether the change requires a version bump in plugin.json and whether the\n"
            f"   root README.md version table is in sync."
        )
        prompts.append(f"```\n{prompt}\n```")

    how_to_bump = "\n\n".join(prompts)

    return (
        f"## ⚠️ Version bump check\n"
        f"\n"
        f"One or more plugins were modified in this PR without a version bump.\n"
        f"A bump is **not required to merge** — use your judgment.\n"
        f"If this change affects behavior teammates should receive via `claude plugin update`, bump the version.\n"
        f"\n"
        f"| Plugin | Current version | Status |\n"
        f"|---|---|---|\n"
        f"{table}\n"
        f"\n"
        f"### How to bump\n"
        f"\n"
        f"Open Claude Code from the `{repo_short}` root, then paste:\n"
        f"\n"
        f"{how_to_bump}\n"
        f"\n"
        f"{COMMENT_MARKER}"
    )


def build_resolved_comment(plugins_status: dict) -> str:
    """Build the resolved (✅) comment body."""
    rows = []
    for plugin_dir, info in sorted(plugins_status.items()):
        name = plugin_dir.rstrip("/")
        base_label = info["base"] if info["base"] else "(new)"
        rows.append(f"| `{name}` | {base_label} → {info['head']} ✅ |")
    table = "\n".join(rows)

    return (
        f"## ✅ Version bump check passed\n"
        f"\n"
        f"All modified plugins have a version bump.\n"
        f"\n"
        f"| Plugin | Version |\n"
        f"|---|---|\n"
        f"{table}\n"
        f"\n"
        f"{COMMENT_MARKER}"
    )


def main(root: Path = Path(".")) -> None:
    missing = [k for k, v in {
        "GITHUB_API_URL": API_BASE, "GITHUB_SERVER_URL": SERVER_URL,
        "GITHUB_TOKEN": GITHUB_TOKEN, "PR_NUMBER": PR_NUMBER,
        "BASE_SHA": BASE_SHA, "HEAD_BRANCH": HEAD_BRANCH,
        "GITHUB_REPOSITORY": REPO,
    }.items() if not v]
    if missing:
        raise RuntimeError(f"Missing required env var(s): {', '.join(missing)}")

    print("=" * 60)
    print("Plugin Version Bump Check")
    print("Checks whether plugins modified in this PR have a version")
    print("bump in plugin.json. Without a bump, teammates never receive")
    print("the change via `claude plugin update`.")
    print("Advisory only — never blocks merge.")
    print("=" * 60)
    print()
    base_ref = os.environ.get("GITHUB_BASE_REF", "unknown")
    print(f"  Repo:        {REPO}")
    print(f"  PR:          #{PR_NUMBER}")
    print(f"  Head branch: {HEAD_BRANCH}")
    print(f"  Base branch: {base_ref}")
    print(f"  Base commit: {BASE_SHA[:12]}")
    print()

    plugins = discover_plugins(root)
    print(f"Plugins discovered ({len(plugins)}):")
    if plugins:
        for p in plugins:
            print(f"  - {p.rstrip('/')}")
    else:
        print("  (none)")
    print()

    changed_files = get_pr_changed_files()
    print(f"Changed files in this PR ({len(changed_files)}):")
    if changed_files:
        for f in changed_files:
            print(f"  - {f}")
    else:
        print("  (none)")
    print()

    affected = map_files_to_plugins(changed_files, plugins)
    if not affected:
        print("No plugin files changed.")
    else:
        print(f"Affected plugin(s) ({len(affected)}):")
        for p in sorted(affected):
            print(f"  - {p.rstrip('/')}")
    print()

    existing_comment_id = find_existing_comment()
    if existing_comment_id:
        print(f"Existing PR comment: found (id: {existing_comment_id})")
    else:
        print("Existing PR comment: none")
    print()

    if not affected:
        if existing_comment_id:
            print("Action: removing existing comment (no plugins affected)")
            delete_comment(existing_comment_id)
        else:
            print("Action: nothing to do")
        print()
        print("✅  Result: no plugin files changed in this PR")
        print("::notice::Plugin Version Bump Check: no plugin files changed — nothing to do")
        return

    plugins_status = {}
    print("Version check:")
    for plugin_dir in sorted(affected):
        head = get_head_version(plugin_dir, root)
        name = plugin_dir.rstrip("/")
        if head is None:
            print(f"  {name}: deleted in this PR — skipping")
            continue
        base = get_base_version(plugin_dir)
        if base is None:
            print(f"  {name}: new plugin, no base version — treating as bumped")
            bumped = True
        elif head == "parse-error" or base == "parse-error":
            print(f"  {name}: parse error in plugin.json — flagging as not bumped")
            bumped = False
        else:
            bumped = head != base
            arrow = f"{base} -> {head}" if bumped else base
            verdict = "✅ bumped" if bumped else "❌ NOT BUMPED"
            print(f"  {verdict}  {name}: {arrow}")
        plugins_status[plugin_dir] = {"head": head, "base": base, "bumped": bumped}
    print()

    if not plugins_status:
        if existing_comment_id:
            print("Action: removing existing comment (all affected plugins were deleted)")
            delete_comment(existing_comment_id)
        else:
            print("Action: nothing to do")
        print()
        print("✅  Result: all affected plugins were deleted in this PR — nothing to check")
        print("::notice::Plugin Version Bump Check: all affected plugins were deleted — nothing to check")
        return

    all_bumped = all(info["bumped"] for info in plugins_status.values())
    unbumped = [p.rstrip("/") for p, i in plugins_status.items() if not i["bumped"]]

    if all_bumped:
        body = build_resolved_comment(plugins_status)
        action_label = "updating existing comment to resolved" if existing_comment_id else "posting resolved comment"
        print(f"Action: {action_label}")
        post_or_update_comment(existing_comment_id, body)
        print()
        print("✅  Result: all modified plugins are bumped — comment updated to resolved")
        print("::notice::Plugin Version Bump Check: all modified plugins are bumped ✅")
    else:
        body = build_warning_comment(plugins_status, pr_number=PR_NUMBER)
        action_label = "updating existing warning comment" if existing_comment_id else "posting warning comment"
        print(f"Action: {action_label}")
        post_or_update_comment(existing_comment_id, body)
        print()
        unbumped_list = ", ".join(f"{p} ({plugins_status[p + '/']['head']})" for p in unbumped)
        print(f"⚠️   Result: warning posted — {len(unbumped)} plugin(s) without a version bump: {', '.join(unbumped)}")
        print(f"::warning::Plugin Version Bump Check: {unbumped_list} not bumped — see PR comment")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"::warning::Version bump check failed unexpectedly: {exc}")
        import traceback
        traceback.print_exc()
        sys.exit(0)

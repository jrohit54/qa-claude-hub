"""Shared configuration for pact-health-report."""

# ─── Pact Broker ────────────────────────────────────────────
DEFAULT_BROKER_URL = "http://pact-broker.yourcompany.com"

# ─── GitHub ─────────────────────────────────────────────────
DEFAULT_GITHUB_HOST = "github.yourcompany.com"
GITHUB_BASE_URL = f"https://{DEFAULT_GITHUB_HOST}"

# ─── External Links ─────────────────────────────────────────
DEPLOYBOT_URL_TEMPLATE = "https://deploybot.yourcompany.com/{org}/{repo}"
COMMIT_URL_TEMPLATE = "https://{github_host}/{org}/{repo}/commit/{sha}"
IQ_REPORT_DETAIL_URL = "https://platform.yourcompany.com/reports/detail?id="

# ─── Pact File Patterns (for GitHub gap scan) ───────────────
import re
PACT_FILE_RE = re.compile(
    r"(\.pact\.|/?pact/|Pact[A-Z]|PactIT\.java|/?contractTest/|"
    r"/?contracts/.*(?:Pact|Contract)|contract[_-]tests)",
    re.IGNORECASE,
)

# ─── Nirvana Score Dimensions (broker-checkable) ────────────
# Dimensions 3 and 5 from pact-contract-review require code review — skipped here.
NIRVANA_DIMENSIONS = [
    "consumer_tests_exist",       # D1: has published pacts
    "publish_config_sha_version", # D2: version looks like a git SHA (not semver)
    "provider_verifies",          # D4: provider has published verification results
    "pending_wip_enabled",        # D6: pending pacts are enabled (inferred from broker flags)
    "record_deployment_used",     # D7: has deployed-versions records
    "webhook_configured",         # D8: webhook exists for this participant
]

# ─── Thresholds ─────────────────────────────────────────────
# Nirvana score: N/6 where N = number of passing dimensions
NIRVANA_GREEN = 5   # 5-6 passing
NIRVANA_YELLOW = 3  # 3-4 passing
# below 3 = red

# ─── Hidden Services (example/test services, hidden by default in report) ───
# These appear in the broker but are not real production services.
# They are hidden in the HTML report by default; a toggle reveals them.
HIDDEN_SERVICES = {
    "clients-service",
    "frontend",
    "Example API",
    "Example App",
    "test-purposes-only-please-ignore",
}

# ─── Cache ──────────────────────────────────────────────────
BROKER_CACHE_FILE = "broker_data.json"
GITHUB_CACHE_FILE = "github_gaps.json"
ENRICHED_FILE = "enriched.json"
AGGREGATED_FILE = "aggregated.json"

# ─── History ─────────────────────────────────────────────────
import os
from pathlib import Path as _Path
PACT_HISTORY_MAX = int(os.environ.get("PACT_HISTORY_MAX", "10"))
HISTORY_FILE = _Path.home() / ".pact-health-report" / "history.json"
HISTORY_DATA_FILE = "history_data.json"

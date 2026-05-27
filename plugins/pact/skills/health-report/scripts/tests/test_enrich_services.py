# scripts/tests/test_enrich_services.py
import json
import os
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from enrich_services import build_repo_lookup, enrich_service

ORG_FIXTURE = {
    "tribes": [
        {
            "name": "SOX Inscope",
            "teams": [
                {
                    "name": "TPIS Team",
                    "members": []
                }
            ]
        }
    ],
    "repos": {
        "sox-inscope/tpis": {"tribe": "SOX Inscope", "team": "TPIS Team", "gh_org": "sox-inscope"},
        "sox-inscope/billing-api": {"tribe": "SOX Inscope", "team": "Billing Team", "gh_org": "sox-inscope"},
    }
}

def test_build_repo_lookup():
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(ORG_FIXTURE, f)
        fname = f.name
    lookup, _, _ = build_repo_lookup(fname)
    assert "sox-inscope/tpis" in lookup
    assert lookup["sox-inscope/tpis"]["tribe"] == "SOX Inscope"

def test_enrich_service_known_repo():
    lookup = {
        "sox-inscope/tpis": {"tribe": "SOX Inscope", "team": "TPIS Team", "gh_org": "sox-inscope"}
    }
    service = {"name": "tpis", "github_repo": "sox-inscope/tpis"}
    result = enrich_service(service, lookup, {})
    assert result["tribe"] == "SOX Inscope"
    assert result["team"] == "TPIS Team"
    assert result["gh_org"] == "sox-inscope"

def test_enrich_service_unknown_repo():
    lookup = {}
    service = {"name": "mystery-service", "github_repo": None}
    result = enrich_service(service, lookup, {})
    assert result["tribe"] == "Unknown"
    assert result["team"] == "Unknown"
    assert result["gh_org"] == ""

def test_repo_mappings_default_path_exists():
    """The default repo_mappings.json path must resolve to data/repo_mappings.json inside the skill."""
    from enrich_services import REPO_MAPPINGS_DEFAULT
    assert REPO_MAPPINGS_DEFAULT.exists(), (
        f"repo_mappings.json not found at {REPO_MAPPINGS_DEFAULT}\n"
        "Expected: <skill-dir>/data/repo_mappings.json"
    )


def test_enrich_service_with_compatibility_tier():
    """Service with a pact-context.md in context_dir gets compatibility_tier."""
    with tempfile.TemporaryDirectory() as tmpdir:
        ctx_path = os.path.join(tmpdir, "tpis.md")
        with open(ctx_path, "w") as f:
            f.write("# Pact Context — tpis\n\n## Compatibility\n- Max achievable Nirvana step: 4\n")
        lookup = {"sox-inscope/tpis": {"tribe": "SOX", "team": "TPIS"}}
        service = {"name": "tpis", "github_repo": "sox-inscope/tpis"}
        enriched = enrich_service(service, lookup, {}, context_dir=tmpdir)
        assert enriched["compatibility_tier"] == 4


def test_enrich_service_without_context_file():
    """Service with no pact-context.md gets compatibility_tier = None."""
    with tempfile.TemporaryDirectory() as tmpdir:
        lookup = {}
        service = {"name": "unknown-svc", "github_repo": "org/unknown-svc"}
        enriched = enrich_service(service, lookup, {}, context_dir=tmpdir)
        assert enriched["compatibility_tier"] is None

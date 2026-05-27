# scripts/tests/test_aggregate.py
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from aggregate import (
    compute_nirvana_score,
    build_consumer_provider_matrix,
    find_blocked_services,
    find_pending_pacts,
    build_environment_matrix,
)

def test_compute_nirvana_score_full():
    service = {
        "name": "tpis",
        "has_published_pacts": True,
        "version_looks_like_sha": True,
        "has_verification_results": True,
        "has_deployed_versions": True,
        "has_webhook": True,
        "pending_pacts_count": 0,
    }
    score, passing, total = compute_nirvana_score(service)
    assert total == 6
    assert passing == 6
    assert score == 6

def test_compute_nirvana_score_partial():
    service = {
        "name": "tpis",
        "has_published_pacts": True,
        "version_looks_like_sha": False,
        "has_verification_results": True,
        "has_deployed_versions": False,
        "has_webhook": True,
        "pending_pacts_count": 2,
    }
    score, passing, total = compute_nirvana_score(service)
    assert passing == 3  # D1, D4, D8 pass; D2, D6, D7 fail

def test_build_consumer_provider_matrix():
    matrix_rows = [
        {"consumer": "tpis", "provider": "billing-api", "verified": True, "success": True},
        {"consumer": "tpis", "provider": "inventory-api", "verified": False, "success": False},
    ]
    result = build_consumer_provider_matrix(matrix_rows)
    assert result["tpis"]["billing-api"] == "verified"
    assert result["tpis"]["inventory-api"] == "unverified"

def test_find_blocked_services():
    matrix_rows = [
        {"consumer": "tpis", "provider": "billing-api", "verified": True, "success": True},
        {"consumer": "checkout", "provider": "pricing-api", "verified": False, "success": False},
    ]
    result = find_blocked_services(matrix_rows)
    assert len(result) == 1
    assert result[0]["consumer"] == "checkout"
    assert result[0]["provider"] == "pricing-api"

def test_find_pending_pacts():
    matrix_rows = [
        {"consumer": "tpis", "provider": "billing-api", "verified": True, "success": True},
        {"consumer": "checkout", "provider": "pricing-api", "verified": False, "success": False},
    ]
    result = find_pending_pacts(matrix_rows)
    assert len(result) == 1
    assert result[0]["consumer"] == "checkout"

def test_build_environment_matrix():
    deployed = [
        {"service": "tpis", "version": "abc123", "env": "staging", "currently_deployed": True},
        {"service": "tpis", "version": "def456", "env": "production", "currently_deployed": True},
    ]
    result = build_environment_matrix(deployed)
    assert result["tpis"]["staging"] == "abc123"
    assert result["tpis"]["production"] == "def456"

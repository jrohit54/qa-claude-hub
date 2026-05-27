# scripts/tests/test_fetch_broker.py
import json
import pytest
from unittest.mock import patch, MagicMock
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from fetch_broker import (
    parse_participants,
    parse_environments,
    parse_deployed_versions,
    parse_webhook_detail,
    parse_matrix_row,
)

def test_parse_participants():
    response = {
        "_embedded": {
            "pacticipants": [
                {"name": "tpis", "_links": {"self": {"href": "http://broker/pacticipants/tpis"}}},
                {"name": "billing-api", "_links": {"self": {"href": "http://broker/pacticipants/billing-api"}}},
            ]
        }
    }
    result = parse_participants(response)
    assert len(result) == 2
    assert result[0]["name"] == "tpis"
    assert result[1]["name"] == "billing-api"

def test_parse_environments():
    response = {
        "_embedded": {
            "environments": [
                {"uuid": "abc", "name": "staging", "displayName": "Staging"},
                {"uuid": "def", "name": "production", "displayName": "Production"},
            ]
        }
    }
    result = parse_environments(response)
    assert len(result) == 2
    assert result[0] == {"uuid": "abc", "name": "staging", "display_name": "Staging"}

def test_parse_deployed_versions():
    # Fixture matches actual broker response: pacticipant/version are nested under _embedded
    response = {
        "_embedded": {
            "deployedVersions": [
                {
                    "currentlyDeployed": True,
                    "_embedded": {
                        "pacticipant": {"name": "tpis"},
                        "version": {"number": "abc1234"},
                    },
                }
            ]
        }
    }
    result = parse_deployed_versions(response, env_name="staging")
    assert len(result) == 1
    assert result[0] == {"service": "tpis", "version": "abc1234", "env": "staging", "currently_deployed": True}

def test_parse_webhook_detail():
    response = {
        "description": "tpis publishes pact",
        "enabled": True,
        "consumer": {"name": "tpis"},
        "provider": {"name": "billing-api"},
        "events": [{"name": "contract_published"}],
    }
    result = parse_webhook_detail(response)
    assert result["consumer"] == "tpis"
    assert result["provider"] == "billing-api"
    assert result["enabled"] is True
    assert result["description"] == "tpis publishes pact"

def test_parse_matrix_row_blocked():
    row = {
        "consumer": {"name": "tpis", "version": {"number": "abc123"}},
        "provider": {"name": "billing-api"},
        "verificationResult": None,
        "pact": {"createdAt": "2025-11-01T10:00:00+00:00"},
    }
    result = parse_matrix_row(row)
    assert result["consumer"] == "tpis"
    assert result["provider"] == "billing-api"
    assert result["verified"] is False
    assert result["pact_created_at"] == "2025-11-01T10:00:00+00:00"

def test_parse_matrix_row_verified():
    row = {
        "consumer": {"name": "tpis", "version": {"number": "abc123"}},
        "provider": {"name": "billing-api"},
        "verificationResult": {"success": True},
        "pact": {},
    }
    result = parse_matrix_row(row)
    assert result["verified"] is True
    assert result["pact_created_at"] is None

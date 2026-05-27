# tests/test_generate_report.py
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from generate_report import build_snapshot, compute_deltas, build_action_plan, _build_pact_pair_badges, _build_ci_cards_context

# ── Fixtures ────────────────────────────────────────────────────────────────

def make_aggregated(blocked=0, pending=0, services=None):
    services = services or []
    return {
        "summary": {
            "total_services": len(services),
            "in_broker": len(services),
            "blocked_count": blocked,
            "pending_count": pending,
            "gaps": 0,
        },
        "services": services,
        "blocked": [{"consumer": "a", "provider": "b", "days_blocked": 1,
                     "pact_created_at": None}] * blocked,
        "pending": [{"consumer": "c", "provider": "d", "consumer_version": "abc1234",
                     "pact_created_at": None}] * pending,
        "gaps": [],
        "environments": [],
        "webhooks": [],
        "consumer_provider_matrix": {},
        "matrix_rows": [],
    }

# ── Snapshot tests ───────────────────────────────────────────────────────────

def test_build_snapshot_structure():
    data = make_aggregated(blocked=2, pending=1, services=[
        {"name": "svc-a", "nirvana_passing": 5, "nirvana_color": "green",
         "source": "broker"},
    ])
    snapshot = build_snapshot(data, previous_uuids=["uuid-1", "uuid-2"])
    assert "generated_at" in snapshot
    assert snapshot["blocked_count"] == 2
    assert snapshot["pending_count"] == 1
    assert snapshot["nirvana_avg"] == 5.0
    assert snapshot["previous_uuids"] == ["uuid-1", "uuid-2"]
    assert len(snapshot["services"]) == 1
    assert snapshot["services"][0]["name"] == "svc-a"
    assert snapshot["services"][0]["nirvana_score"] == 5

def test_build_snapshot_nirvana_avg_multiple_services():
    data = make_aggregated(services=[
        {"name": "a", "nirvana_passing": 4, "nirvana_color": "yellow", "source": "broker"},
        {"name": "b", "nirvana_passing": 2, "nirvana_color": "red", "source": "broker"},
    ])
    snapshot = build_snapshot(data, previous_uuids=[])
    assert snapshot["nirvana_avg"] == 3.0

def test_build_snapshot_empty_history():
    data = make_aggregated()
    snapshot = build_snapshot(data, previous_uuids=[])
    assert snapshot["previous_uuids"] == []

# ── Delta tests ───────────────────────────────────────────────────────────────

def test_compute_deltas_returns_none_when_no_history():
    result = compute_deltas(current_blocked=2, current_pending=1,
                            current_nirvana_avg=2.8, history_data=None)
    assert result is None

def test_compute_deltas_with_previous_run():
    history_data = {
        "runs": [{"blocked_count": 1, "pending_count": 2, "nirvana_avg": 2.5}]
    }
    result = compute_deltas(current_blocked=2, current_pending=1,
                            current_nirvana_avg=2.8, history_data=history_data)
    assert result["blocked_delta"] == +1
    assert result["pending_delta"] == -1
    assert round(result["nirvana_delta"], 1) == 0.3

def test_compute_deltas_no_runs_in_history():
    history_data = {"runs": []}
    result = compute_deltas(current_blocked=2, current_pending=1,
                            current_nirvana_avg=2.8, history_data=history_data)
    assert result is None

# ── Action Plan tests ─────────────────────────────────────────────────────────

def test_action_plan_blocked_first():
    data = make_aggregated(blocked=1, pending=1)
    data["blocked"] = [
        {"consumer": "svc-a", "provider": "svc-b", "days_blocked": 5,
         "pact_created_at": None}
    ]
    data["pending"] = [
        {"consumer": "svc-c", "provider": "svc-d", "consumer_version": "abc1234",
         "pact_created_at": None}
    ]
    data["services"] = [
        {"name": "svc-a", "has_webhook": True, "version_looks_like_sha": True,
         "tribe": "Tribe A", "source": "broker"},
        {"name": "svc-b", "has_webhook": False, "version_looks_like_sha": True,
         "tribe": "Unknown", "source": "broker"},
    ]
    plan = build_action_plan(data)
    assert plan[0]["priority"] == "critical"
    assert plan[0]["type"] == "blocked"

def test_action_plan_no_webhook_appears():
    data = make_aggregated()
    data["blocked"] = []
    data["pending"] = []
    data["services"] = [
        {"name": "svc-x", "has_webhook": False, "version_looks_like_sha": True,
         "tribe": "T", "source": "broker"},
    ]
    plan = build_action_plan(data)
    types = [i["type"] for i in plan]
    assert "no_webhook" in types

def test_action_plan_unknown_tribe_last():
    data = make_aggregated()
    data["blocked"] = []
    data["pending"] = []
    data["services"] = [
        {"name": "svc-y", "has_webhook": False, "version_looks_like_sha": False,
         "tribe": "Unknown", "source": "broker"},
    ]
    plan = build_action_plan(data)
    idxs = {item["type"]: i for i, item in enumerate(plan)}
    if "unknown_tribe" in idxs and "no_webhook" in idxs:
        assert idxs["unknown_tribe"] > idxs["no_webhook"]


# ── _build_pact_pair_badges ───────────────────────────────────────────────────

def test_build_pact_pair_badges_consumer_role():
    services = [{"name": "brs", "source": "broker", "ci_badges": []}]
    cp_matrix = {"brs": {"tpis": "verified"}}
    _build_pact_pair_badges(services, cp_matrix, "http://broker")
    pairs = services[0]["pact_pair_badges"]
    assert len(pairs) == 1
    assert pairs[0]["role"] == "consumer"
    assert pairs[0]["label"] == "→ tpis"
    assert pairs[0]["image_url"] == "http://broker/pacts/provider/tpis/consumer/brs/latest/badge.svg"
    assert pairs[0]["link_url"] == "http://broker/pacts/provider/tpis/consumer/brs/latest"

def test_build_pact_pair_badges_provider_role():
    services = [{"name": "tpis", "source": "broker", "ci_badges": []}]
    cp_matrix = {"brs": {"tpis": "verified"}}
    _build_pact_pair_badges(services, cp_matrix, "http://broker")
    pairs = services[0]["pact_pair_badges"]
    assert len(pairs) == 1
    assert pairs[0]["role"] == "provider"
    assert pairs[0]["label"] == "← brs"

def test_build_pact_pair_badges_strips_service_suffix():
    services = [{"name": "breakage-reduction-service", "source": "broker", "ci_badges": []}]
    cp_matrix = {"breakage-reduction-service": {"third-party-inventory-service": "failed"}}
    _build_pact_pair_badges(services, cp_matrix, "http://broker")
    pairs = services[0]["pact_pair_badges"]
    assert pairs[0]["label"] == "→ third-party-inventory"

def test_build_pact_pair_badges_no_pairs():
    services = [{"name": "gapi", "source": "broker", "ci_badges": []}]
    cp_matrix = {"brs": {"tpis": "verified"}}
    _build_pact_pair_badges(services, cp_matrix, "http://broker")
    assert services[0]["pact_pair_badges"] == []

def test_build_pact_pair_badges_skips_gap_services():
    services = [{"name": "gap-svc", "source": "github_gap", "ci_badges": []}]
    cp_matrix = {"gap-svc": {"tpis": "verified"}}
    _build_pact_pair_badges(services, cp_matrix, "http://broker")
    assert "pact_pair_badges" not in services[0]


# ── _build_ci_cards_context ───────────────────────────────────────────────────

def test_build_ci_cards_context_maps_types():
    services = [{
        "name": "tpis", "source": "broker",
        "ci_badges": [
            {"type": "on-deploy", "label": "On-Deploy", "image_url": "http://img",
             "link_url": "http://link", "data_uri": "data:x"}
        ],
        "pact_pair_badges": [],
    }]
    _build_ci_cards_context(services)
    by_type = services[0]["ci_badges_by_type"]
    assert by_type["on-deploy"] is not None
    assert by_type["consumer-test"] is None
    assert by_type["provider-test"] is None

def test_build_ci_cards_context_all_none_when_no_badges():
    services = [{"name": "gapi", "source": "broker", "ci_badges": [], "pact_pair_badges": []}]
    _build_ci_cards_context(services)
    by_type = services[0]["ci_badges_by_type"]
    assert by_type == {"on-deploy": None, "consumer-test": None, "provider-test": None}

def test_build_ci_cards_context_skips_gap_services():
    services = [{"name": "gap", "source": "github_gap", "ci_badges": [], "pact_pair_badges": []}]
    _build_ci_cards_context(services)
    assert "ci_badges_by_type" not in services[0]

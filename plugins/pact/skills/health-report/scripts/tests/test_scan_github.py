# scripts/tests/test_scan_github.py
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from scan_github import detect_pact_files, find_gaps

def test_detect_pact_files_positive():
    files = [
        "src/test/java/com/yourcompany/BrsProviderPactIT.java",
        "src/main/java/com/yourcompany/Service.java",
        "src/test/java/com/yourcompany/OtherTest.java",
    ]
    result = detect_pact_files(files)
    assert result is True

def test_detect_pact_files_negative():
    files = [
        "src/main/java/com/yourcompany/Service.java",
        "src/test/java/com/yourcompany/ServiceTest.java",
    ]
    result = detect_pact_files(files)
    assert result is False

def test_detect_pact_files_pact_directory():
    files = ["pact/consumer-provider.json", "src/main/Service.java"]
    result = detect_pact_files(files)
    assert result is True

def test_find_gaps():
    scanned = [
        {"repo": "sox-inscope/tpis", "has_pact_files": True},
        {"repo": "sox-inscope/billing-api", "has_pact_files": True},
        {"repo": "sox-inscope/frontend", "has_pact_files": False},
    ]
    broker_participants = ["tpis"]  # billing-api is in GitHub but not broker
    result = find_gaps(scanned, broker_participants, {})
    assert len(result) == 1
    assert result[0]["repo"] == "sox-inscope/billing-api"

def test_find_gaps_no_gaps():
    scanned = [{"repo": "sox-inscope/tpis", "has_pact_files": True}]
    broker_participants = ["tpis"]
    result = find_gaps(scanned, broker_participants, {})
    assert result == []

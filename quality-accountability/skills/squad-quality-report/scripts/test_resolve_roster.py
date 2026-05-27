"""Unit tests for resolve_roster.py."""
import json
import tempfile
import unittest
from pathlib import Path

import resolve_roster


class TestResolveRoster(unittest.TestCase):
    def _make_org_file(self, data):
        f = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False)
        json.dump(data, f)
        f.close()
        return f.name

    def test_resolve_by_tribe(self):
        """Resolves all engineers in the specified tribe."""
        org = {
            "tribes": [
                {
                    "name": "TribeA",
                    "teams": [
                        {
                            "name": "SquadA",
                            "members": [
                                {"name": "Alice", "github_usernames": {"ghe": "alice", "github": ""}, "role": "Engineer", "email": ""},
                                {"name": "Bob", "github_usernames": {"ghe": "bob", "github": ""}, "role": "Engineer", "email": ""},
                            ],
                        }
                    ],
                },
                {
                    "name": "TribeB",
                    "teams": [
                        {
                            "name": "SquadB",
                            "members": [
                                {"name": "Carol", "github_usernames": {"ghe": "carol", "github": ""}, "role": "Engineer", "email": ""},
                            ],
                        }
                    ],
                },
            ]
        }
        org_path = self._make_org_file(org)
        roster = {"scope": {"tribes": ["TribeA"]}}
        result = resolve_roster.resolve(roster, org_path)
        self.assertEqual(len(result), 2)
        names = {e["name"] for e in result}
        self.assertEqual(names, {"Alice", "Bob"})

    def test_resolve_by_squad(self):
        """Resolves engineers in specific squads."""
        org = {
            "tribes": [
                {
                    "name": "TribeA",
                    "teams": [
                        {"name": "SquadA", "members": [{"name": "Alice", "github_usernames": {"ghe": "alice"}, "role": "E", "email": ""}]},
                        {"name": "SquadB", "members": [{"name": "Bob", "github_usernames": {"ghe": "bob"}, "role": "E", "email": ""}]},
                    ],
                }
            ]
        }
        org_path = self._make_org_file(org)
        roster = {"scope": {"squads": ["SquadA"]}}
        result = resolve_roster.resolve(roster, org_path)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["name"], "Alice")

    def test_ignore_list(self):
        """Engineers in the ignore list are excluded."""
        org = {
            "tribes": [{"name": "T", "teams": [{"name": "S", "members": [
                {"name": "Alice", "github_usernames": {"ghe": "alice"}, "role": "E", "email": ""},
                {"name": "Bob", "github_usernames": {"ghe": "bob"}, "role": "E", "email": ""},
            ]}]}]
        }
        org_path = self._make_org_file(org)
        roster = {"scope": {"tribes": ["T"]}, "ignore": ["alice"]}
        result = resolve_roster.resolve(roster, org_path)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["name"], "Bob")

    def test_explicit_engineers_override_tribes(self):
        """When engineers list is set, tribes/squads are ignored."""
        org = {
            "tribes": [{"name": "T", "teams": [{"name": "S", "members": [
                {"name": "Alice", "github_usernames": {"ghe": "alice"}, "role": "E", "email": ""},
                {"name": "Bob", "github_usernames": {"ghe": "bob"}, "role": "E", "email": ""},
            ]}]}]
        }
        org_path = self._make_org_file(org)
        roster = {"scope": {"tribes": ["T"], "engineers": ["alice"]}}
        result = resolve_roster.resolve(roster, org_path)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["name"], "Alice")

    def test_engineer_slug_derived_from_ghe_login(self):
        """Slug defaults to GHE login when not explicitly set."""
        org = {
            "tribes": [{"name": "T", "teams": [{"name": "S", "members": [
                {"name": "Alice", "github_usernames": {"ghe": "c-alice", "github": ""}, "role": "E", "email": ""},
            ]}]}]
        }
        org_path = self._make_org_file(org)
        roster = {"scope": {"tribes": ["T"]}}
        result = resolve_roster.resolve(roster, org_path)
        self.assertEqual(result[0]["slug"], "c-alice")

    def test_seniority_and_normalized_role_pass_through(self):
        """Members' role and seniority flow from org_structure.json into resolved roster."""
        org = {
            "tribes": [{"name": "QA Tribe", "teams": [{"name": "QA Platform", "members": [
                {"name": "Thialison", "github_usernames": {"ghe": "c-ts"}, "role": "automation-qe",
                 "seniority": "senior", "email": "t@x.com"},
                {"name": "Ece", "github_usernames": {"ghe": "c-ece"}, "role": "engineering-manager",
                 "seniority": None, "email": "e@x.com"},
            ]}]}]
        }
        org_path = self._make_org_file(org)
        roster = {"scope": {"tribes": ["QA Tribe"]}}
        result = resolve_roster.resolve(roster, org_path)
        self.assertEqual(len(result), 2)
        by_name = {e["name"]: e for e in result}
        self.assertEqual(by_name["Thialison"]["role"], "automation-qe")
        self.assertEqual(by_name["Thialison"]["seniority"], "senior")
        self.assertEqual(by_name["Ece"]["role"], "engineering-manager")
        self.assertIsNone(by_name["Ece"]["seniority"])


class TestResolvePeriod(unittest.TestCase):
    """Tests for the auto_today logic."""

    def test_auto_today_false_uses_literal_end(self):
        roster = {"quarter": {"label": "L", "start": "2026-02-22", "end": "2026-04-22", "auto_today": False}}
        period = resolve_roster.resolve_period(roster, today="2026-05-01")
        self.assertEqual(period, {"label": "L", "since": "2026-02-22", "until": "2026-04-22"})

    def test_auto_today_missing_defaults_to_false(self):
        # No auto_today key at all → behaves like False
        roster = {"quarter": {"label": "L", "start": "2026-02-22", "end": "2026-04-22"}}
        period = resolve_roster.resolve_period(roster, today="2026-05-01")
        self.assertEqual(period["until"], "2026-04-22")

    def test_auto_today_true_and_today_after_end_overrides(self):
        roster = {"quarter": {"label": "L", "start": "2026-02-22", "end": "2026-04-22", "auto_today": True}}
        period = resolve_roster.resolve_period(roster, today="2026-04-28")
        self.assertEqual(period["until"], "2026-04-28")

    def test_auto_today_true_but_today_before_end_keeps_literal(self):
        # If the configured end is still in the future, don't shrink the window
        roster = {"quarter": {"label": "L", "start": "2026-02-22", "end": "2026-06-30", "auto_today": True}}
        period = resolve_roster.resolve_period(roster, today="2026-04-28")
        self.assertEqual(period["until"], "2026-06-30")

    def test_auto_today_true_today_equals_end_keeps_literal(self):
        # Equality: not strictly greater → keep literal
        roster = {"quarter": {"label": "L", "start": "2026-02-22", "end": "2026-04-22", "auto_today": True}}
        period = resolve_roster.resolve_period(roster, today="2026-04-22")
        self.assertEqual(period["until"], "2026-04-22")


if __name__ == "__main__":
    unittest.main()

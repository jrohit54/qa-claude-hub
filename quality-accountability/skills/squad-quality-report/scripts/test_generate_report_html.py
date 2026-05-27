"""Smoke test for generate_report_html.py — renders a minimal insights.json
and verifies the HTML contains the expected anchors."""
import json
import tempfile
import unittest
from pathlib import Path

import generate_report_html as g


class TestPartitionInsightsByTribe(unittest.TestCase):

    def _insights(self):
        return {
            "meta": {"scope_label": "2026-january", "since": "2026-01-01",
                     "until": "2026-02-01", "generated": "x",
                     "engineer_count": 4, "squad_count": 3},
            "squads": [
                {"name": "Squad A", "engineer_count": 1,
                 "engineer_slugs": ["a1"], "squad_prs_merged": 5},
                {"name": "Squad B", "engineer_count": 2,
                 "engineer_slugs": ["b1", "b2"], "squad_prs_merged": 8},
                {"name": "Squad C", "engineer_count": 1,
                 "engineer_slugs": ["c1"], "squad_prs_merged": 3},
            ],
            "engineers": [
                {"slug": "a1", "name": "Alpha One",  "squad": "Squad A",
                 "tribe": "B2C Experience Tribe"},
                {"slug": "b1", "name": "Bravo One",  "squad": "Squad B",
                 "tribe": "B2B Experience Tribe"},
                {"slug": "b2", "name": "Bravo Two",  "squad": "Squad B",
                 "tribe": "B2B Experience Tribe"},
                {"slug": "c1", "name": "Charlie One", "squad": "Squad C",
                 "tribe": "Core Operation Services Tribe"},
            ],
        }

    def test_keeps_only_engineers_in_tribe(self):
        insights = self._insights()
        partitioned = g.partition_insights_by_tribe(
            insights, "B2B Experience Tribe")
        self.assertEqual(
            [e["slug"] for e in partitioned["engineers"]],
            ["b1", "b2"],
        )

    def test_keeps_only_squads_with_engineers_in_tribe(self):
        insights = self._insights()
        partitioned = g.partition_insights_by_tribe(
            insights, "B2B Experience Tribe")
        self.assertEqual(
            [s["name"] for s in partitioned["squads"]],
            ["Squad B"],
        )

    def test_preserves_meta_verbatim(self):
        insights = self._insights()
        partitioned = g.partition_insights_by_tribe(
            insights, "B2B Experience Tribe")
        # Meta carries the original scope_label of the whole run; the tribe
        # scoping is reflected in the filename, not in meta.
        self.assertEqual(partitioned["meta"], insights["meta"])

    def test_empty_tribe_returns_empty_engineers_and_squads(self):
        insights = self._insights()
        partitioned = g.partition_insights_by_tribe(
            insights, "Nonexistent Tribe")
        self.assertEqual(partitioned["engineers"], [])
        self.assertEqual(partitioned["squads"], [])

    def test_does_not_mutate_input(self):
        insights = self._insights()
        before_eng_count = len(insights["engineers"])
        before_squad_count = len(insights["squads"])
        g.partition_insights_by_tribe(insights, "B2C Experience Tribe")
        self.assertEqual(len(insights["engineers"]), before_eng_count)
        self.assertEqual(len(insights["squads"]), before_squad_count)


class TestRenderSmoke(unittest.TestCase):

    def _fixture_insights(self):
        return {
            "meta": {
                "scope_label": "2026-q2-qa-tribe",
                "since": "2026-02-22", "until": "2026-04-22",
                "generated": "2026-04-23T00:00:00+00:00",
                "engineer_count": 2, "squad_count": 1,
            },
            "squads": [{
                "name": "B2B / BE QA Platform",
                "engineer_count": 2,
                "engineer_slugs": ["c-tsouza", "bspuze-yourcompany"],
                "squad_prs_merged": 9,
                "squad_tickets_completed": 30,
                "squad_avg_cycle_time_hrs": 30,
                "squad_test_inclusion_pct": 80.0,
                "squad_ci_compliance_pct": 85.0,
                "squad_description_quality_avg": 3.5,
                "squad_stale_ticket_count": 2,
            }],
            "engineers": [
                {
                    "slug": "c-tsouza", "name": "Thialison Souza",
                    "squad": "B2B / BE QA Platform", "tribe": "QA Tribe",
                    "role": "automation-qe", "seniority": "senior",
                    "chip": "Senior Automation QE", "metric_set": "automation_qe",
                    "current_metrics": {"prs_merged": 4, "tickets_completed": 35, "reviews_given": 8,
                                        "avg_cycle_time_hrs": 36, "stale_ticket_count": 1},
                    "trend": {"prs_merged": [1, 2, 3, 4]},
                    "trend_arrow": {"prs_merged": "↑"},
                    "qaf": {"test_inclusion_pct": 83.0, "ci_compliance_pct": 87.0,
                            "description_quality_avg": 3.8, "code_pr_count": 4},
                    "content_class_counts": {"substantive": 2, "moderate": 2,
                                             "rollout": 0, "tooling": 0, "trivial": 0},
                    "work_history": {
                        "prs": [{"url": "https://github.com/a/b/pull/1", "title": "Add tests",
                                 "repo": "a/b", "merged_at": "2026-03-10", "content_class": "substantive"}],
                        "tickets": [{"key": "QAT-1", "summary": "Improve CI", "type": "Task",
                                     "status": "Done", "done_date": "2026-03-11"}],
                    },
                    "allocation_notes": [],
                },
                {
                    "slug": "bspuze-yourcompany", "name": "Bogdan Spuze",
                    "squad": "B2B / BE QA Platform", "tribe": "QA Tribe",
                    "role": "engineering-manager", "seniority": None,
                    "chip": "Engineering Manager", "metric_set": "em",
                    "current_metrics": {"prs_merged": 0, "tickets_completed": 12, "reviews_given": 24,
                                        "avg_review_turnaround_hrs": 8, "jira_comments": 45,
                                        "stale_ticket_count": 0},
                    "trend": {"prs_merged": [0, 0, 1, 0]},
                    "trend_arrow": {"prs_merged": "→"},
                    "qaf": {"test_inclusion_pct": 0.0, "ci_compliance_pct": 0.0,
                            "description_quality_avg": 0.0, "code_pr_count": 0},
                    "content_class_counts": {},
                    "work_history": {"prs": [], "tickets": []},
                    "allocation_notes": ["EM: solid performer (context note from director)"],
                },
            ],
        }

    def test_renders_per_tribe_html_and_single_csvs(self):
        """End-to-end: render against the minimal fixture, confirm one
        HTML per tribe is produced under output-dir, and single-file CSVs
        are written there too."""
        insights = self._fixture_insights()
        with tempfile.TemporaryDirectory() as td:
            insights_path = Path(td) / "insights.json"
            insights_path.write_text(json.dumps(insights))

            out_dir = Path(td) / "out"
            # Drive main() programmatically via patched argv
            import sys
            argv_backup = sys.argv
            try:
                sys.argv = ["generate_report_html.py",
                            "--insights", str(insights_path),
                            "--output-dir", str(out_dir)]
                g.main()
            finally:
                sys.argv = argv_backup

            # Fixture has tribe "QA Tribe" → slug "qa" by fallback rule
            from tribe_slugs import slug_for_tribe
            expected_slug = slug_for_tribe("QA Tribe")
            html_path = out_dir / f"report-{expected_slug}.html"
            self.assertTrue(html_path.exists(), f"missing {html_path}")
            html = html_path.read_text()
            self.assertIn("QA Tribe", html)  # tribe name in the title/h1
            # Stable structural anchors (catch template regressions
            # beyond "did it render at all"):
            self.assertIn("<title>", html)
            self.assertIn("<h1>", html)
            # Engineer slug appears in the rendered card data (anchor or attribute)
            self.assertIn("c-tsouza", html)

            # Single-file CSVs
            self.assertTrue((out_dir / "engineers.csv").exists())
            self.assertTrue((out_dir / "squads.csv").exists())
            self.assertTrue((out_dir / "work_history.csv").exists())
            # CSVs have content (header + at least one row)
            engineers_csv = (out_dir / "engineers.csv").read_text()
            self.assertGreater(len(engineers_csv.splitlines()), 1,
                               "engineers.csv should have at least one data row")


if __name__ == "__main__":
    unittest.main()

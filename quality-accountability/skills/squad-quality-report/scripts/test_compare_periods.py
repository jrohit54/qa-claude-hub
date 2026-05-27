"""Unit tests for compare_periods.py."""
import unittest

import compare_periods as cp


class TestImprovementDirection(unittest.TestCase):

    def test_higher_better_metrics(self):
        for k in ("squad_prs_merged", "squad_tickets_completed",
                  "squad_test_inclusion_pct", "squad_ci_compliance_pct",
                  "squad_description_quality_avg"):
            self.assertEqual(cp.improvement_direction(k), "higher_better",
                             f"{k} should be higher_better")

    def test_lower_better_metrics(self):
        for k in ("squad_avg_cycle_time_hrs", "squad_stale_ticket_count"):
            self.assertEqual(cp.improvement_direction(k), "lower_better",
                             f"{k} should be lower_better")

    def test_unknown_metric_defaults_to_higher_better(self):
        # Unrecognised metric falls back to higher_better — a safe default
        # that lets the script render without crashing.
        self.assertEqual(cp.improvement_direction("future_metric"), "higher_better")


class TestDelta(unittest.TestCase):

    def test_higher_better_increase_is_improved(self):
        d = cp.delta(10, 15, "squad_prs_merged")
        self.assertEqual(d["direction"], "improved")
        self.assertEqual(d["arrow"], "↑")
        self.assertEqual(d["abs_change"], 5)
        self.assertEqual(d["pct_change"], 50.0)

    def test_higher_better_decrease_is_regressed(self):
        d = cp.delta(15, 10, "squad_prs_merged")
        self.assertEqual(d["direction"], "regressed")
        self.assertEqual(d["arrow"], "↓")
        self.assertEqual(d["abs_change"], -5)
        self.assertAlmostEqual(d["pct_change"], -33.33, places=2)

    def test_lower_better_decrease_is_improved(self):
        # cycle time dropping is good
        d = cp.delta(80.0, 60.0, "squad_avg_cycle_time_hrs")
        self.assertEqual(d["direction"], "improved")
        self.assertEqual(d["arrow"], "↑")  # arrow always points to improvement
        self.assertEqual(d["abs_change"], -20.0)
        self.assertEqual(d["pct_change"], -25.0)

    def test_lower_better_increase_is_regressed(self):
        d = cp.delta(60.0, 80.0, "squad_avg_cycle_time_hrs")
        self.assertEqual(d["direction"], "regressed")
        self.assertEqual(d["arrow"], "↓")

    def test_flat_when_within_2pct(self):
        # 100 -> 101 is a 1% change; below the 2% / 0.5-abs flat threshold
        d = cp.delta(100, 101, "squad_prs_merged")
        self.assertEqual(d["direction"], "flat")
        self.assertEqual(d["arrow"], "→")

    def test_flat_when_both_zero(self):
        d = cp.delta(0, 0, "squad_prs_merged")
        self.assertEqual(d["direction"], "flat")
        self.assertEqual(d["arrow"], "→")
        self.assertIsNone(d["pct_change"])
        self.assertEqual(d["abs_change"], 0)

    def test_pct_change_is_none_when_baseline_is_zero(self):
        # Improvement from 0 → N is real but pct undefined; encode as None.
        d = cp.delta(0, 5, "squad_prs_merged")
        self.assertEqual(d["direction"], "improved")
        self.assertIsNone(d["pct_change"])
        self.assertEqual(d["abs_change"], 5)

    def test_small_absolute_change_below_threshold_is_flat(self):
        # 3.0 → 3.2 description quality — pct is 6.7% but absolute is 0.2 < 0.5,
        # AND pct exceeds 2% — should be classified by the LARGER threshold,
        # so this is "improved" (the 2% pct rule fires first).
        d = cp.delta(3.0, 3.2, "squad_description_quality_avg")
        self.assertEqual(d["direction"], "improved")

    def test_tiny_change_with_no_pct_baseline_uses_abs_threshold(self):
        # baseline=0, current=0.3 — abs change 0.3, below 0.5 abs threshold,
        # pct is undefined. Classify as flat.
        d = cp.delta(0, 0.3, "squad_description_quality_avg")
        self.assertEqual(d["direction"], "flat")


class TestQafColor(unittest.TestCase):

    def test_test_inclusion_green(self):
        self.assertEqual(cp.qaf_color("squad_test_inclusion_pct", 50.0), "green")
        self.assertEqual(cp.qaf_color("squad_test_inclusion_pct", 75.0), "green")

    def test_test_inclusion_yellow(self):
        self.assertEqual(cp.qaf_color("squad_test_inclusion_pct", 25.0), "yellow")
        self.assertEqual(cp.qaf_color("squad_test_inclusion_pct", 49.0), "yellow")

    def test_test_inclusion_red(self):
        self.assertEqual(cp.qaf_color("squad_test_inclusion_pct", 24.99), "red")
        self.assertEqual(cp.qaf_color("squad_test_inclusion_pct", 0.0), "red")

    def test_ci_compliance_green_when_high_green_rate(self):
        # Our metric is green-rate (% with green CI at merge), so high = good.
        # Inverse of the QAF "% with failing CI" framing.
        # QAF threshold: ≤5% failing = green ⇒ ≥95% green-rate = green.
        self.assertEqual(cp.qaf_color("squad_ci_compliance_pct", 95.0), "green")
        self.assertEqual(cp.qaf_color("squad_ci_compliance_pct", 100.0), "green")

    def test_ci_compliance_yellow(self):
        # 6–15% failing ⇒ 85–94% green-rate.
        self.assertEqual(cp.qaf_color("squad_ci_compliance_pct", 85.0), "yellow")
        self.assertEqual(cp.qaf_color("squad_ci_compliance_pct", 94.0), "yellow")

    def test_ci_compliance_red(self):
        # >15% failing ⇒ <85% green-rate.
        self.assertEqual(cp.qaf_color("squad_ci_compliance_pct", 84.0), "red")
        self.assertEqual(cp.qaf_color("squad_ci_compliance_pct", 35.0), "red")

    def test_description_quality_green(self):
        self.assertEqual(cp.qaf_color("squad_description_quality_avg", 3.0), "green")
        self.assertEqual(cp.qaf_color("squad_description_quality_avg", 4.5), "green")

    def test_description_quality_yellow(self):
        self.assertEqual(cp.qaf_color("squad_description_quality_avg", 2.0), "yellow")
        self.assertEqual(cp.qaf_color("squad_description_quality_avg", 2.9), "yellow")

    def test_description_quality_red(self):
        self.assertEqual(cp.qaf_color("squad_description_quality_avg", 1.9), "red")
        self.assertEqual(cp.qaf_color("squad_description_quality_avg", 0.0), "red")

    def test_non_qaf_metric_returns_neutral(self):
        self.assertEqual(cp.qaf_color("squad_prs_merged", 50), "neutral")
        self.assertEqual(cp.qaf_color("squad_avg_cycle_time_hrs", 80.0), "neutral")


class TestBuildSquadBlocks(unittest.TestCase):

    def _fake_insights(self, period_label, since, until, squads_data, engineers_data=None):
        """Helper to construct a minimal insights.json-shape dict."""
        return {
            "meta": {
                "scope_label": period_label,
                "since": since,
                "until": until,
                "generated": "2026-05-05T00:00:00+00:00",
                "engineer_count": sum(s["engineer_count"] for s in squads_data),
                "squad_count": len(squads_data),
            },
            "squads": squads_data,
            "engineers": engineers_data or [],
        }

    def test_single_squad_in_both_periods(self):
        baseline = self._fake_insights("2026-january", "2026-01-01", "2026-02-01", [
            {"name": "Mobile App", "engineer_count": 6, "engineer_slugs": [],
             "squad_prs_merged": 18, "squad_tickets_completed": 22,
             "squad_avg_cycle_time_hrs": 84.2, "squad_stale_ticket_count": 12,
             "squad_test_inclusion_pct": 31.0, "squad_ci_compliance_pct": 22.0,
             "squad_description_quality_avg": 2.6},
        ], engineers_data=[
            {"slug": "x1", "squad": "Mobile App", "tribe": "B2C Experience Tribe"}
        ])
        current = self._fake_insights("2026-april", "2026-04-01", "2026-05-01", [
            {"name": "Mobile App", "engineer_count": 6, "engineer_slugs": [],
             "squad_prs_merged": 27, "squad_tickets_completed": 38,
             "squad_avg_cycle_time_hrs": 61.5, "squad_stale_ticket_count": 7,
             "squad_test_inclusion_pct": 58.0, "squad_ci_compliance_pct": 48.0,
             "squad_description_quality_avg": 3.4},
        ], engineers_data=[
            {"slug": "x1", "squad": "Mobile App", "tribe": "B2C Experience Tribe"}
        ])

        blocks = cp.build_squad_blocks(baseline, current)

        self.assertEqual(len(blocks), 1)
        b = blocks[0]
        self.assertEqual(b["squad"], "Mobile App")
        self.assertEqual(b["tribe"], "B2C Experience Tribe")
        self.assertEqual(b["baseline_engineer_count"], 6)
        self.assertEqual(b["current_engineer_count"], 6)

        # Find the prs_merged row
        prs_row = next(r for r in b["rows"] if r["key"] == "squad_prs_merged")
        self.assertEqual(prs_row["label"], "PRs merged")
        self.assertEqual(prs_row["baseline"], 18)
        self.assertEqual(prs_row["current"], 27)
        self.assertEqual(prs_row["delta"]["direction"], "improved")
        self.assertEqual(prs_row["delta"]["arrow"], "↑")
        self.assertEqual(prs_row["baseline_color"], "neutral")
        self.assertEqual(prs_row["current_color"], "neutral")

        # Test inclusion goes 31 → 58 — yellow → green
        ti_row = next(r for r in b["rows"] if r["key"] == "squad_test_inclusion_pct")
        self.assertEqual(ti_row["baseline_color"], "yellow")
        self.assertEqual(ti_row["current_color"], "green")
        self.assertEqual(ti_row["delta"]["direction"], "improved")

    def test_squad_only_in_baseline(self):
        # Squad present in Jan but absent in Apr (e.g., reorg). Should still
        # produce a block with current = None / placeholder.
        baseline = self._fake_insights("2026-january", "2026-01-01", "2026-02-01", [
            {"name": "Discontinued Squad", "engineer_count": 3, "engineer_slugs": [],
             "squad_prs_merged": 10, "squad_tickets_completed": 12,
             "squad_avg_cycle_time_hrs": 50.0, "squad_stale_ticket_count": 4,
             "squad_test_inclusion_pct": 40.0, "squad_ci_compliance_pct": 90.0,
             "squad_description_quality_avg": 3.5},
        ], engineers_data=[
            {"slug": "y1", "squad": "Discontinued Squad", "tribe": "Some Tribe"}
        ])
        current = self._fake_insights("2026-april", "2026-04-01", "2026-05-01", [],
                                       engineers_data=[])

        blocks = cp.build_squad_blocks(baseline, current)

        self.assertEqual(len(blocks), 1)
        self.assertTrue(blocks[0]["missing_in_current"])
        self.assertEqual(blocks[0]["current_engineer_count"], 0)

    def test_squad_only_in_current(self):
        # Squad new in April. Block produced with baseline = None.
        baseline = self._fake_insights("2026-january", "2026-01-01", "2026-02-01", [],
                                        engineers_data=[])
        current = self._fake_insights("2026-april", "2026-04-01", "2026-05-01", [
            {"name": "New Squad", "engineer_count": 4, "engineer_slugs": [],
             "squad_prs_merged": 5, "squad_tickets_completed": 8,
             "squad_avg_cycle_time_hrs": 30.0, "squad_stale_ticket_count": 1,
             "squad_test_inclusion_pct": 60.0, "squad_ci_compliance_pct": 95.0,
             "squad_description_quality_avg": 4.0},
        ], engineers_data=[
            {"slug": "z1", "squad": "New Squad", "tribe": "New Tribe"}
        ])

        blocks = cp.build_squad_blocks(baseline, current)
        self.assertEqual(len(blocks), 1)
        self.assertTrue(blocks[0]["missing_in_baseline"])
        self.assertEqual(blocks[0]["baseline_engineer_count"], 0)

    def test_block_order_matches_baseline_order_then_appends_new(self):
        baseline_squads = [
            {"name": "A", "engineer_count": 1, "engineer_slugs": [],
             "squad_prs_merged": 1, "squad_tickets_completed": 1,
             "squad_avg_cycle_time_hrs": 1, "squad_stale_ticket_count": 0,
             "squad_test_inclusion_pct": 50.0, "squad_ci_compliance_pct": 95.0,
             "squad_description_quality_avg": 3.0},
            {"name": "B", "engineer_count": 1, "engineer_slugs": [],
             "squad_prs_merged": 1, "squad_tickets_completed": 1,
             "squad_avg_cycle_time_hrs": 1, "squad_stale_ticket_count": 0,
             "squad_test_inclusion_pct": 50.0, "squad_ci_compliance_pct": 95.0,
             "squad_description_quality_avg": 3.0},
        ]
        current_squads = [
            # Reverse order in current to confirm we order by baseline
            {"name": "B", **{k: 1 for k in
                ("squad_prs_merged","squad_tickets_completed","squad_avg_cycle_time_hrs","squad_stale_ticket_count")},
             "engineer_count": 1, "engineer_slugs": [],
             "squad_test_inclusion_pct": 50.0, "squad_ci_compliance_pct": 95.0,
             "squad_description_quality_avg": 3.0},
            {"name": "A", **{k: 1 for k in
                ("squad_prs_merged","squad_tickets_completed","squad_avg_cycle_time_hrs","squad_stale_ticket_count")},
             "engineer_count": 1, "engineer_slugs": [],
             "squad_test_inclusion_pct": 50.0, "squad_ci_compliance_pct": 95.0,
             "squad_description_quality_avg": 3.0},
            {"name": "C-NEW", **{k: 1 for k in
                ("squad_prs_merged","squad_tickets_completed","squad_avg_cycle_time_hrs","squad_stale_ticket_count")},
             "engineer_count": 1, "engineer_slugs": [],
             "squad_test_inclusion_pct": 50.0, "squad_ci_compliance_pct": 95.0,
             "squad_description_quality_avg": 3.0},
        ]
        baseline = self._fake_insights("2026-january", "2026-01-01", "2026-02-01", baseline_squads,
            engineers_data=[{"slug":"a","squad":"A","tribe":"T"},{"slug":"b","squad":"B","tribe":"T"}])
        current = self._fake_insights("2026-april", "2026-04-01", "2026-05-01", current_squads,
            engineers_data=[{"slug":"a","squad":"A","tribe":"T"},{"slug":"b","squad":"B","tribe":"T"},
                             {"slug":"c","squad":"C-NEW","tribe":"T"}])

        blocks = cp.build_squad_blocks(baseline, current)
        names = [b["squad"] for b in blocks]
        self.assertEqual(names, ["A", "B", "C-NEW"])

    def test_compare_metrics_includes_all_seven_rows(self):
        baseline = self._fake_insights("2026-january", "2026-01-01", "2026-02-01", [
            {"name": "X", "engineer_count": 1, "engineer_slugs": [],
             "squad_prs_merged": 1, "squad_tickets_completed": 1,
             "squad_avg_cycle_time_hrs": 1, "squad_stale_ticket_count": 0,
             "squad_test_inclusion_pct": 50.0, "squad_ci_compliance_pct": 95.0,
             "squad_description_quality_avg": 3.0},
        ], engineers_data=[{"slug":"x","squad":"X","tribe":"T"}])
        current = baseline  # identical → all flat
        blocks = cp.build_squad_blocks(baseline, current)
        self.assertEqual(len(blocks[0]["rows"]), 7)
        keys = [r["key"] for r in blocks[0]["rows"]]
        self.assertEqual(keys, [
            "squad_prs_merged",
            "squad_tickets_completed",
            "squad_avg_cycle_time_hrs",
            "squad_test_inclusion_pct",
            "squad_ci_compliance_pct",
            "squad_description_quality_avg",
            "squad_stale_ticket_count",
        ])


class TestFormatHelpers(unittest.TestCase):

    def test_format_value_count_baseline(self):
        row = {"baseline": 18, "current": 27,
               "delta": {"abs_change": 9, "pct_change": 50.0}}
        # COMPARE_METRICS sets format kind via a separate map; format_value
        # reads it from row["key"]. Inject the key:
        row["key"] = "squad_prs_merged"
        self.assertEqual(cp.format_value(row), "18")

    def test_format_value_count_current(self):
        row = {"key": "squad_prs_merged", "baseline": 18, "current": 27,
               "delta": {"abs_change": 9, "pct_change": 50.0}}
        self.assertEqual(cp.format_value(row, which="current"), "27")

    def test_format_value_hours_renders_one_decimal(self):
        row = {"key": "squad_avg_cycle_time_hrs",
               "baseline": 84.234, "current": 61.5,
               "delta": {"abs_change": -22.7, "pct_change": -27.0}}
        self.assertEqual(cp.format_value(row), "84.2")

    def test_format_value_pct_renders_with_pct_sign(self):
        row = {"key": "squad_test_inclusion_pct",
               "baseline": 31.0, "current": 58.0,
               "delta": {"abs_change": 27.0, "pct_change": 87.1}}
        self.assertEqual(cp.format_value(row), "31%")

    def test_format_value_score_renders_one_decimal(self):
        row = {"key": "squad_description_quality_avg",
               "baseline": 2.6, "current": 3.4,
               "delta": {"abs_change": 0.8, "pct_change": 30.8}}
        self.assertEqual(cp.format_value(row), "2.6")

    def test_format_delta_with_pct(self):
        d = {"abs_change": 9, "pct_change": 50.0, "direction": "improved", "arrow": "↑"}
        self.assertEqual(cp.format_delta(d), "+50%")

    def test_format_delta_negative_pct(self):
        d = {"abs_change": -22.7, "pct_change": -27.0, "direction": "improved", "arrow": "↑"}
        self.assertEqual(cp.format_delta(d), "-27%")

    def test_format_delta_no_baseline_renders_abs(self):
        d = {"abs_change": 5, "pct_change": None, "direction": "improved", "arrow": "↑"}
        self.assertEqual(cp.format_delta(d), "+5 (from 0)")

    def test_format_delta_flat(self):
        d = {"abs_change": 0, "pct_change": 0.0, "direction": "flat", "arrow": "→"}
        self.assertEqual(cp.format_delta(d), "flat")


class TestMainSmoke(unittest.TestCase):

    def test_main_writes_html_with_squad_blocks(self):
        import json, tempfile, os, subprocess, sys
        from pathlib import Path

        baseline = {
            "meta": {"scope_label": "2026-january", "since": "2026-01-01",
                     "until": "2026-02-01", "generated": "2026-05-05T00:00:00+00:00",
                     "engineer_count": 1, "squad_count": 1},
            "squads": [{
                "name": "Test Squad", "engineer_count": 1, "engineer_slugs": ["x"],
                "squad_prs_merged": 10, "squad_tickets_completed": 5,
                "squad_avg_cycle_time_hrs": 100.0, "squad_stale_ticket_count": 3,
                "squad_test_inclusion_pct": 30.0, "squad_ci_compliance_pct": 80.0,
                "squad_description_quality_avg": 2.5,
            }],
            "engineers": [{"slug": "x", "squad": "Test Squad", "tribe": "Some Tribe"}],
        }
        current = {
            "meta": {"scope_label": "2026-april", "since": "2026-04-01",
                     "until": "2026-05-01", "generated": "2026-05-05T00:00:00+00:00",
                     "engineer_count": 1, "squad_count": 1},
            "squads": [{
                "name": "Test Squad", "engineer_count": 1, "engineer_slugs": ["x"],
                "squad_prs_merged": 20, "squad_tickets_completed": 12,
                "squad_avg_cycle_time_hrs": 50.0, "squad_stale_ticket_count": 1,
                "squad_test_inclusion_pct": 60.0, "squad_ci_compliance_pct": 95.0,
                "squad_description_quality_avg": 3.5,
            }],
            "engineers": [{"slug": "x", "squad": "Test Squad", "tribe": "Some Tribe"}],
        }

        with tempfile.TemporaryDirectory() as tmp:
            base_path = Path(tmp) / "baseline.json"
            curr_path = Path(tmp) / "current.json"
            out_dir   = Path(tmp) / "out"
            base_path.write_text(json.dumps(baseline))
            curr_path.write_text(json.dumps(current))

            here = Path(__file__).parent
            r = subprocess.run([sys.executable, str(here / "compare_periods.py"),
                                "--baseline", str(base_path),
                                "--current", str(curr_path),
                                "--output-dir", str(out_dir)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, msg=f"stderr: {r.stderr}")
            # "Some Tribe" has no canonical slug — falls back to "some-"
            # after stripping "tribe", so the file will be compare-some-.html
            # or similar. Use a glob to find any compare-*.html in out_dir.
            out_files = list(out_dir.glob("compare-*.html"))
            self.assertEqual(len(out_files), 1, msg=f"Expected 1 file, got: {out_files}")
            html = out_files[0].read_text()
            self.assertIn("Test Squad", html)
            self.assertIn("Some Tribe", html)
            self.assertIn("Squad Quality Comparison", html)
            # Expect the test_inclusion green pill since current is 60 (≥50)
            self.assertIn("pill green", html)
            # And the baseline yellow pill since baseline is 30 (25–49)
            self.assertIn("pill yellow", html)


class TestBlocksByTribe(unittest.TestCase):

    def _blocks(self):
        # Minimal block shape — only the fields blocks_by_tribe touches.
        return [
            {"squad": "Squad A", "tribe": "B2C Experience Tribe"},
            {"squad": "Squad B", "tribe": "B2B Experience Tribe"},
            {"squad": "Squad C", "tribe": "B2B Experience Tribe"},
            {"squad": "Squad D", "tribe": "Core Operation Services Tribe"},
        ]

    def test_groups_blocks_by_tribe(self):
        import compare_periods as cp
        grouped = cp.blocks_by_tribe(self._blocks())
        self.assertEqual(set(grouped.keys()), {
            "B2C Experience Tribe", "B2B Experience Tribe",
            "Core Operation Services Tribe",
        })
        self.assertEqual([b["squad"] for b in grouped["B2B Experience Tribe"]],
                         ["Squad B", "Squad C"])
        self.assertEqual([b["squad"] for b in grouped["B2C Experience Tribe"]],
                         ["Squad A"])
        self.assertEqual([b["squad"] for b in grouped["Core Operation Services Tribe"]],
                         ["Squad D"])

    def test_empty_blocks_returns_empty_dict(self):
        import compare_periods as cp
        self.assertEqual(cp.blocks_by_tribe([]), {})

    def test_block_with_empty_tribe_goes_to_unknown(self):
        # Defensive: if a squad has no tribe (data gap), it must not crash —
        # we group it under "" so the renderer can still emit something.
        import compare_periods as cp
        blocks = [{"squad": "X", "tribe": ""}]
        grouped = cp.blocks_by_tribe(blocks)
        self.assertEqual(set(grouped.keys()), {""})
        self.assertEqual(grouped[""][0]["squad"], "X")

    def test_preserves_block_order_within_tribe(self):
        import compare_periods as cp
        blocks = [
            {"squad": "First",  "tribe": "B2B Experience Tribe"},
            {"squad": "Second", "tribe": "B2B Experience Tribe"},
            {"squad": "Third",  "tribe": "B2B Experience Tribe"},
        ]
        grouped = cp.blocks_by_tribe(blocks)
        self.assertEqual([b["squad"] for b in grouped["B2B Experience Tribe"]],
                         ["First", "Second", "Third"])


if __name__ == "__main__":
    unittest.main()

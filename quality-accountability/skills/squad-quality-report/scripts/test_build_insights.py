"""Unit tests for build_insights.py."""
import unittest

import build_insights as bi


class TestTrendArrow(unittest.TestCase):

    def test_flat_returns_right_arrow(self):
        # 100 → 100, delta 0% → →
        self.assertEqual(bi.trend_arrow([90, 95, 100, 100]), "→")

    def test_within_tolerance_returns_right_arrow(self):
        # 100 → 104, +4% (<5%) → →
        self.assertEqual(bi.trend_arrow([80, 90, 100, 104]), "→")

    def test_up_above_tolerance(self):
        # 100 → 110, +10% → ↑
        self.assertEqual(bi.trend_arrow([80, 90, 100, 110]), "↑")

    def test_down_below_tolerance(self):
        # 100 → 90, -10% → ↓
        self.assertEqual(bi.trend_arrow([80, 90, 100, 90]), "↓")

    def test_all_prior_zeros_suppresses_arrow(self):
        # All historical quarters are zeros (stubbed); current is non-zero.
        # Returns None to signal "suppress sparkline+arrow" — avoids artificial ↑.
        self.assertIsNone(bi.trend_arrow([0, 0, 0, 5]))

    def test_one_real_prior_with_increase_still_arrows(self):
        # If there is at least one real historical data point, show the arrow.
        self.assertEqual(bi.trend_arrow([0, 0, 3, 5]), "↑")

    def test_zero_current_zero_previous(self):
        self.assertEqual(bi.trend_arrow([0, 0, 0, 0]), "→")

    def test_fewer_than_two_points_returns_none(self):
        # Single or empty series — cannot compute a trend; suppress.
        self.assertIsNone(bi.trend_arrow([5]))
        self.assertIsNone(bi.trend_arrow([]))


class TestSquadRollup(unittest.TestCase):

    def _eng(self, slug, role, **current):
        test_inclusion_pct = current.pop("test_inclusion_pct", 0.0)
        ci_compliance_pct = current.pop("ci_compliance_pct", 0.0)
        description_quality_avg = current.pop("description_quality_avg", 0.0)
        return {
            "slug": slug,
            "role": role,
            "seniority": current.pop("seniority", None),
            "current_metrics": {
                "prs_merged": 0, "tickets_completed": 0, "avg_cycle_time_hrs": 0,
                "stale_ticket_count": 0, **current,
            },
            "qaf": {
                "test_inclusion_pct": test_inclusion_pct,
                "ci_compliance_pct": ci_compliance_pct,
                "description_quality_avg": description_quality_avg,
            },
        }

    def test_squad_sum_and_median_aggregates(self):
        engs = [
            self._eng("a", "automation-qe", prs_merged=10, tickets_completed=5, avg_cycle_time_hrs=20),
            self._eng("b", "automation-qe", prs_merged=3, tickets_completed=2, avg_cycle_time_hrs=40),
            self._eng("c", "automation-qe", prs_merged=5, tickets_completed=10, avg_cycle_time_hrs=30),
        ]
        rollup = bi.squad_rollup(engs)
        self.assertEqual(rollup["squad_prs_merged"], 18)
        self.assertEqual(rollup["squad_tickets_completed"], 17)
        # median of 20, 30, 40 = 30
        self.assertEqual(rollup["squad_avg_cycle_time_hrs"], 30)

    def test_squad_qaf_is_average_of_rates(self):
        engs = [
            self._eng("a", "automation-qe", test_inclusion_pct=80.0, ci_compliance_pct=100.0,
                      description_quality_avg=4.0),
            self._eng("b", "automation-qe", test_inclusion_pct=60.0, ci_compliance_pct=80.0,
                      description_quality_avg=3.0),
        ]
        rollup = bi.squad_rollup(engs)
        self.assertEqual(rollup["squad_test_inclusion_pct"], 70.0)
        self.assertEqual(rollup["squad_ci_compliance_pct"], 90.0)
        self.assertEqual(rollup["squad_description_quality_avg"], 3.5)

    def test_empty_squad_returns_zeroed_rollup(self):
        rollup = bi.squad_rollup([])
        self.assertEqual(rollup["squad_prs_merged"], 0)
        self.assertEqual(rollup["squad_avg_cycle_time_hrs"], 0)


class TestLocalTicketsCompleted(unittest.TestCase):
    """tickets_completed must be computed from work_history when available,
    overriding Echelon's count which can return 0 even for active engineers."""

    def _eng_record(self, work_history_tickets, echelon_tickets_completed):
        """Build a minimal engineer-insight context for build_engineer_insights
        plumbing. We only need the parts the local-count logic touches."""
        return {
            "current_metrics_in_echelon": echelon_tickets_completed,
            "work_history_tickets": work_history_tickets,
        }

    def test_local_count_overrides_echelon_when_workhistory_has_terminal_in_period(self):
        # 5 Done tickets, all with done_date inside [since, until]
        wh = [
            {"key": f"QAT-{i}", "status": "Done", "done_date": "2026-03-15"}
            for i in range(5)
        ]
        result = bi.compute_tickets_completed_local(
            work_history_tickets=wh, since="2026-02-22", until="2026-04-22"
        )
        self.assertEqual(result, 5)

    def test_local_count_excludes_non_terminal(self):
        wh = [
            {"key": "A", "status": "In Progress", "done_date": "2026-03-15"},
            {"key": "B", "status": "Backlog", "done_date": ""},
            {"key": "C", "status": "Done", "done_date": "2026-03-15"},
        ]
        result = bi.compute_tickets_completed_local(
            work_history_tickets=wh, since="2026-02-22", until="2026-04-22"
        )
        self.assertEqual(result, 1)

    def test_local_count_excludes_terminal_outside_period(self):
        wh = [
            {"key": "A", "status": "Done", "done_date": "2025-12-01"},  # before
            {"key": "B", "status": "Done", "done_date": "2026-05-15"},  # after
            {"key": "C", "status": "Done", "done_date": "2026-03-15"},  # in
        ]
        result = bi.compute_tickets_completed_local(
            work_history_tickets=wh, since="2026-02-22", until="2026-04-22"
        )
        self.assertEqual(result, 1)

    def test_local_count_treats_until_as_exclusive(self):
        # done_date == until is NOT counted (matches Phase 1's stale-count semantics)
        wh = [
            {"key": "A", "status": "Done", "done_date": "2026-04-22"},  # == until
            {"key": "B", "status": "Done", "done_date": "2026-04-21"},  # < until
        ]
        result = bi.compute_tickets_completed_local(
            work_history_tickets=wh, since="2026-02-22", until="2026-04-22"
        )
        self.assertEqual(result, 1)

    def test_local_count_treats_since_as_inclusive(self):
        wh = [
            {"key": "A", "status": "Done", "done_date": "2026-02-22"},  # == since
        ]
        result = bi.compute_tickets_completed_local(
            work_history_tickets=wh, since="2026-02-22", until="2026-04-22"
        )
        self.assertEqual(result, 1)

    def test_local_count_includes_terminal_when_done_date_missing(self):
        # Many Jira projects (e.g., ENC) leave Resolution unset on Done
        # tickets, so Echelon's resolutionDate comes back null. Echelon's
        # work_history endpoint already filters by createdAt within the
        # period, so trust the period scope and count terminal-status
        # tickets when done_date is missing.
        wh = [
            {"key": "A", "status": "Done", "done_date": None},
            {"key": "B", "status": "Done", "done_date": ""},
            {"key": "C", "status": "Done"},  # absent key entirely
        ]
        result = bi.compute_tickets_completed_local(
            work_history_tickets=wh, since="2026-02-22", until="2026-04-22"
        )
        self.assertEqual(result, 3)

    def test_local_count_handles_all_terminal_statuses(self):
        wh = [
            {"key": "A", "status": "Done", "done_date": "2026-03-01"},
            {"key": "B", "status": "Closed", "done_date": "2026-03-02"},
            {"key": "C", "status": "Resolved", "done_date": "2026-03-03"},
            {"key": "D", "status": "Released", "done_date": "2026-03-04"},
            {"key": "E", "status": "Cancelled", "done_date": "2026-03-05"},
            {"key": "F", "status": "Canceled", "done_date": "2026-03-06"},
            {"key": "G", "status": "Won't do", "done_date": "2026-03-07"},
            {"key": "H", "status": "Won’t do", "done_date": "2026-03-08"},
        ]
        result = bi.compute_tickets_completed_local(
            work_history_tickets=wh, since="2026-02-22", until="2026-04-22"
        )
        self.assertEqual(result, 8)

    def test_local_count_curly_apostrophe_wont_do_with_no_date(self):
        # Verifies the Won't do (U+2019) status is recognised even when
        # done_date is absent — common combination in the wild.
        wh = [
            {"key": "A", "status": "Won’t do", "done_date": None},
            {"key": "B", "status": "Won't do"},
        ]
        result = bi.compute_tickets_completed_local(
            work_history_tickets=wh, since="2026-02-22", until="2026-04-22"
        )
        self.assertEqual(result, 2)

    def test_local_count_excludes_terminal_with_done_date_after_period(self):
        # When done_date IS populated, prefer the strict date filter so a
        # Jan-created ticket whose actual close happened in March is not
        # counted in January.
        wh = [
            {"key": "A", "status": "Done", "done_date": "2026-05-15"},  # after
            {"key": "B", "status": "Done", "done_date": None},          # missing → counted
            {"key": "C", "status": "Done", "done_date": "2026-03-15"},  # in period
        ]
        result = bi.compute_tickets_completed_local(
            work_history_tickets=wh, since="2026-02-22", until="2026-04-22"
        )
        self.assertEqual(result, 2)


class TestComputePrsOpen(unittest.TestCase):
    """prs_open is derived from work_history.prs by counting state=='open'."""

    def test_zero_when_no_open_prs(self):
        prs = [{"url": "u1", "state": "merged"}, {"url": "u2", "state": "merged"}]
        self.assertEqual(bi.compute_prs_open(prs), 0)

    def test_counts_only_open(self):
        prs = [
            {"url": "u1", "state": "merged"},
            {"url": "u2", "state": "open"},
            {"url": "u3", "state": "open"},
            {"url": "u4", "state": "merged"},
        ]
        self.assertEqual(bi.compute_prs_open(prs), 2)

    def test_handles_empty_list(self):
        self.assertEqual(bi.compute_prs_open([]), 0)

    def test_handles_missing_state_field(self):
        # Older PR records (pre-2026-04-28) may lack state — treat as merged
        prs = [{"url": "u1"}, {"url": "u2", "state": "open"}]
        self.assertEqual(bi.compute_prs_open(prs), 1)


if __name__ == "__main__":
    unittest.main()

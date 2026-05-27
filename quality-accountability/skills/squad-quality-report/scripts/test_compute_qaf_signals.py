"""Unit tests for compute_qaf_signals.py."""
import unittest
import compute_qaf_signals as q


class TestQualitySignals(unittest.TestCase):
    def _pr(self, files=None, ci_failing=False, code=True):
        """Build a minimal PR dict. 'code' True means it has at least one code file."""
        files = files or []
        # Ensure at least one source file when 'code' is True
        if code and not any(f.endswith((".ts", ".py", ".java", ".rb", ".go")) for f in files):
            files = list(files) + ["src/foo.ts"]
        return {
            "url": "https://x/1", "title": "t", "body": "",
            "files": files, "ci_failing": ci_failing, "ci_state": "FAILURE" if ci_failing else "SUCCESS",
        }

    def test_test_inclusion_rate(self):
        prs = [
            self._pr(files=["src/foo.ts", "src/foo.test.ts"]),
            self._pr(files=["src/bar.ts"]),
            self._pr(files=["src/baz.ts", "src/baz.spec.ts"]),
        ]
        result = q.compute_signals(prs, descriptions_scores={})
        # 2 of 3 code PRs have tests → ~66.7%
        self.assertAlmostEqual(result["test_inclusion_rate"], 66.67, places=1)

    def test_ci_compliance_rate(self):
        prs = [
            self._pr(ci_failing=False),
            self._pr(ci_failing=True),
            self._pr(ci_failing=False),
            self._pr(ci_failing=False),
        ]
        result = q.compute_signals(prs, descriptions_scores={})
        # 3 of 4 merged clean → 75%
        self.assertEqual(result["ci_compliance_rate"], 75.0)

    def test_description_quality_mean(self):
        prs = [
            {"url": "u1", "files": ["src/a.ts"], "ci_failing": False},
            {"url": "u2", "files": ["src/b.ts"], "ci_failing": False},
            {"url": "u3", "files": ["src/c.ts"], "ci_failing": False},
        ]
        scores = {"u1": {"score": 4}, "u2": {"score": 2}, "u3": {"score": 5}}
        result = q.compute_signals(prs, descriptions_scores=scores)
        # mean of 4, 2, 5 = 3.67
        self.assertAlmostEqual(result["description_quality"], 3.67, places=1)

    def test_non_code_prs_excluded_from_test_inclusion(self):
        # PR with only docs/configs — excluded from test inclusion denominator
        prs = [
            {"url": "u1", "files": ["README.md"], "ci_failing": False},
            {"url": "u2", "files": ["src/foo.ts"], "ci_failing": False},
        ]
        result = q.compute_signals(prs, descriptions_scores={})
        # Only 1 code PR, no test → 0%
        self.assertEqual(result["test_inclusion_rate"], 0.0)

    def test_empty_input(self):
        result = q.compute_signals([], descriptions_scores={})
        self.assertEqual(result["test_inclusion_rate"], 0.0)
        self.assertEqual(result["ci_compliance_rate"], 0.0)
        self.assertEqual(result["description_quality"], 0.0)


if __name__ == "__main__":
    unittest.main()

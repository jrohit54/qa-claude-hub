"""Unit tests for safe_db.is_read_only — the read-only SQL gate."""
import unittest

import safe_db as sd


class TestIsReadOnly(unittest.TestCase):

    def test_simple_select_allowed(self):
        ok, reason = sd.is_read_only("SELECT * FROM users")
        self.assertTrue(ok)
        self.assertIsNone(reason)

    def test_select_case_insensitive(self):
        ok, _ = sd.is_read_only("select id from users")
        self.assertTrue(ok)

    def test_with_cte_allowed(self):
        ok, _ = sd.is_read_only(
            "WITH recent AS (SELECT id FROM users WHERE created_at > '2026-01-01') "
            "SELECT * FROM recent"
        )
        self.assertTrue(ok)

    def test_leading_whitespace_and_newlines_ok(self):
        ok, _ = sd.is_read_only("\n   \n  SELECT 1")
        self.assertTrue(ok)

    def test_leading_block_comment_ok(self):
        ok, _ = sd.is_read_only("/* metric: prs_merged */ SELECT count(*) FROM prs")
        self.assertTrue(ok)

    def test_leading_line_comment_ok(self):
        ok, _ = sd.is_read_only("-- metric: prs_merged\nSELECT count(*) FROM prs")
        self.assertTrue(ok)

    def test_trailing_semicolon_ok(self):
        ok, _ = sd.is_read_only("SELECT 1;")
        self.assertTrue(ok)

    def test_insert_rejected(self):
        ok, reason = sd.is_read_only("INSERT INTO users (id) VALUES (1)")
        self.assertFalse(ok)
        self.assertIn("INSERT", reason)

    def test_update_rejected(self):
        ok, reason = sd.is_read_only("UPDATE users SET name = 'x' WHERE id = 1")
        self.assertFalse(ok)
        self.assertIn("UPDATE", reason)

    def test_delete_rejected(self):
        ok, reason = sd.is_read_only("DELETE FROM users WHERE id = 1")
        self.assertFalse(ok)

    def test_drop_rejected(self):
        ok, reason = sd.is_read_only("DROP TABLE users")
        self.assertFalse(ok)

    def test_alter_rejected(self):
        ok, _ = sd.is_read_only("ALTER TABLE users ADD COLUMN x INT")
        self.assertFalse(ok)

    def test_create_rejected(self):
        ok, _ = sd.is_read_only("CREATE TABLE foo (id INT)")
        self.assertFalse(ok)

    def test_grant_rejected(self):
        ok, _ = sd.is_read_only("GRANT SELECT ON users TO public")
        self.assertFalse(ok)

    def test_truncate_rejected(self):
        ok, _ = sd.is_read_only("TRUNCATE TABLE users")
        self.assertFalse(ok)

    def test_multi_statement_rejected(self):
        # Even if both halves are SELECT, two statements are not allowed
        ok, reason = sd.is_read_only("SELECT 1; SELECT 2")
        self.assertFalse(ok)
        self.assertIn("multi-statement", reason.lower())

    def test_select_with_semicolon_inside_string_literal_ok(self):
        # A semicolon inside a quoted string is NOT a statement separator
        ok, _ = sd.is_read_only("SELECT 'a;b' FROM dual")
        self.assertTrue(ok)

    def test_hidden_insert_in_cte_rejected(self):
        # An attacker might try to sneak a write into a CTE body
        ok, reason = sd.is_read_only(
            "WITH x AS (INSERT INTO log VALUES (1) RETURNING id) SELECT * FROM x"
        )
        self.assertFalse(ok)
        self.assertIn("INSERT", reason)

    def test_empty_string_rejected(self):
        ok, reason = sd.is_read_only("")
        self.assertFalse(ok)

    def test_only_comments_rejected(self):
        ok, reason = sd.is_read_only("-- just a comment\n/* nothing else */")
        self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main()

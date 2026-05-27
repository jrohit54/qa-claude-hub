"""Unit tests for tribe_slugs."""
import unittest

import tribe_slugs as ts


class TestSlugForTribe(unittest.TestCase):

    def test_b2c_lookup(self):
        self.assertEqual(ts.slug_for_tribe("B2C Experience Tribe"), "b2c")

    def test_b2b_lookup(self):
        self.assertEqual(ts.slug_for_tribe("B2B Experience Tribe"), "b2b")

    def test_cos_lookup(self):
        self.assertEqual(ts.slug_for_tribe("Core Operation Services Tribe"), "cos")

    def test_unknown_tribe_falls_back_to_derived_slug(self):
        # Lowercase, drop "Experience" and "Tribe", hyphenate the rest.
        self.assertEqual(
            ts.slug_for_tribe("Marketplace Experience Tribe"),
            "marketplace",
        )

    def test_unknown_tribe_with_multiple_words(self):
        self.assertEqual(
            ts.slug_for_tribe("Internal Tools Tribe"),
            "internal-tools",
        )

    def test_unknown_tribe_with_special_chars(self):
        # Non-alphanumerics collapse to hyphens
        self.assertEqual(
            ts.slug_for_tribe("Data / Analytics Tribe"),
            "data-analytics",
        )

    def test_slug_is_idempotent_on_already_slug_input(self):
        # A name that's already a slug-like string survives the fallback
        # unchanged (lowercased).
        self.assertEqual(ts.slug_for_tribe("b2c"), "b2c")

    def test_empty_or_whitespace_yields_unknown(self):
        self.assertEqual(ts.slug_for_tribe(""), "unknown")
        self.assertEqual(ts.slug_for_tribe("   "), "unknown")
        self.assertEqual(ts.slug_for_tribe("Tribe"), "unknown")


class TestTribesInInsights(unittest.TestCase):

    def test_returns_sorted_unique_tribes(self):
        insights = {
            "engineers": [
                {"tribe": "B2B Experience Tribe"},
                {"tribe": "B2C Experience Tribe"},
                {"tribe": "B2B Experience Tribe"},  # duplicate
            ],
        }
        self.assertEqual(
            ts.tribes_in_insights(insights),
            ["B2B Experience Tribe", "B2C Experience Tribe"],
        )

    def test_empty_engineers_returns_empty(self):
        self.assertEqual(ts.tribes_in_insights({"engineers": []}), [])

    def test_missing_engineers_key_returns_empty(self):
        self.assertEqual(ts.tribes_in_insights({}), [])

    def test_engineers_missing_tribe_field_are_skipped(self):
        insights = {
            "engineers": [
                {"slug": "a", "tribe": "B2C Experience Tribe"},
                {"slug": "b"},  # no tribe field
                {"slug": "c", "tribe": None},  # explicit None
                {"slug": "d", "tribe": ""},  # empty
            ],
        }
        self.assertEqual(ts.tribes_in_insights(insights), ["B2C Experience Tribe"])


if __name__ == "__main__":
    unittest.main()

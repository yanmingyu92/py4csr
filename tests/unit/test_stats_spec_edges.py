"""Exercise the existing stats-spec grammar at its boundary cases."""

import unittest

from py4csr.clinical.statistical_engine import ClinicalStatisticalEngine


class TestStatsSpecEdges(unittest.TestCase):
    """Require clear errors or the parser's established fallback behavior."""

    def setUp(self) -> None:
        self.engine = ClinicalStatisticalEngine()

    def test_empty_specs_default_after_separator_normalization(self) -> None:
        """Empty strings and separator-only strings select the same defaults."""
        for spec in ("", " ,\t, "):
            with self.subTest(spec=spec):
                self.assertEqual(
                    self.engine._parse_stats_spec(spec),
                    ["N", "Mean (SD)", "Median", "Min, Max"],
                )
                categorical = self.engine._parse_categorical_stats_spec(spec)
                self.assertEqual(categorical, ["n_pct"])

    def test_repeated_tokens_keep_their_order(self) -> None:
        """Repeated requested statistics are intentionally not deduplicated."""
        self.assertEqual(
            self.engine._parse_stats_spec("n mean+sd n, mean"),
            ["N", "Mean (SD)", "N", "Mean"],
        )
        self.assertEqual(
            self.engine._parse_categorical_stats_spec("n, npct n n+pct"),
            ["n", "n_pct", "n", "n_pct"],
        )

    def test_incomplete_composite_raises_without_partial_results(self) -> None:
        """A missing operand must fail instead of returning a partial statistic."""
        for spec in ("mean+", "+sd"):
            with self.subTest(spec=spec):
                message = "Unknown statistic ''"
                with self.assertRaisesRegex(ValueError, message) as raised:
                    self.engine._parse_stats_spec(spec)
                self.assertIn(f"stats spec '{spec}'", str(raised.exception))
                self.assertIn("Valid statistics:", str(raised.exception))

        with self.assertRaisesRegex(ValueError, r"Unknown categorical statistic 'n\+'"):
            self.engine._parse_categorical_stats_spec("n+")

    def test_mixed_case_uses_normalized_aliases(self) -> None:
        """Case does not change the standard aliases or composite mapping."""
        self.assertEqual(
            self.engine._parse_stats_spec("N, MeAn+sD, sTd"),
            ["N", "Mean (SD)", "SD"],
        )
        self.assertEqual(
            self.engine._parse_categorical_stats_spec("N, N+PcT, NnPcT"),
            ["n", "n_pct", "nn_pct"],
        )

"""Regression coverage for long-form shift-table cells from synthetic data."""

import unittest

import pandas as pd

from py4csr.clinical.statistical_engine import ClinicalStatisticalEngine


class TestShiftTableEdges(unittest.TestCase):
    """Check existing shift-table behavior without changing its calculations."""

    def _shift(
        self, data: pd.DataFrame, row_levels: dict[str, str], **options
    ) -> pd.DataFrame:
        return ClinicalStatisticalEngine().calculate_shift_table_stats(
            data=data,
            row_variable="post",
            col_variable="baseline",
            treatment_var="arm",
            stats_spec="npct",
            row_codelist=row_levels,
            col_codelist={"normal": "Normal"},
            **options,
        )

    def test_all_missing_post_in_one_arm_preserves_baseline_denominator(self) -> None:
        """Missing post values yield zero cells without dropping the arm."""
        data = pd.DataFrame(
            {
                "arm": ["A", "B", "B"],
                "baseline": ["normal", "normal", "normal"],
                "post": ["normal", None, None],
            }
        )

        result = self._shift(data, {"normal": "Normal", "high": "High"})
        cells = result[
            ["treatment", "row_value", "col_value", "n", "denom_n", "percentage"]
        ]
        self.assertEqual(
            list(cells.itertuples(index=False, name=None)),
            [
                ("A", "normal", "normal", 1, 1, 100.0),
                ("A", "high", "normal", 0, 1, 0.0),
                ("B", "normal", "normal", 0, 2, 0.0),
                ("B", "high", "normal", 0, 2, 0.0),
            ],
        )

    def test_single_level_factor_emits_one_cell(self) -> None:
        """One defined baseline and post level retain their labels and counts."""
        data = pd.DataFrame(
            {"arm": ["A", "A"], "baseline": ["normal"] * 2, "post": ["normal"] * 2}
        )

        result = self._shift(data, {"normal": "Normal"})
        self.assertEqual(
            result.to_dict(orient="records"),
            [
                {
                    "treatment": "A",
                    "row_variable": "post",
                    "row_value": "normal",
                    "row_label": "Normal",
                    "col_variable": "baseline",
                    "col_value": "normal",
                    "col_label": "Normal",
                    "statistic": "n_pct",
                    "n": 2,
                    "percentage": 100.0,
                    "denom_n": 2,
                    "formatted_value": "2 (100.0%)",
                }
            ],
        )

    def test_constant_and_empty_strata_preserve_documented_behavior(self) -> None:
        """Missing group levels produce no cells; an empty frame raises."""
        data = pd.DataFrame(
            {
                "arm": ["A", "B"],
                "stratum": ["only", None],
                "baseline": ["normal", "normal"],
                "post": ["normal", "normal"],
            }
        )
        grouping = [{"name": "stratum"}]
        levels = {"normal": "Normal"}

        result = self._shift(data, levels, row_grouping_vars=grouping)
        cells = result[
            [
                "treatment",
                "group_variable_1",
                "group_value_1",
                "group_label_1",
                "n",
                "denom_n",
                "percentage",
            ]
        ]
        self.assertEqual(
            list(cells.itertuples(index=False, name=None)),
            [("A", "stratum", "only", "only", 1, 1, 100.0)],
        )
        empty = self._shift(
            data.assign(stratum=None), levels, row_grouping_vars=grouping
        )
        self.assertTrue(empty.empty)
        with self.assertRaisesRegex(ValueError, "No rows remain after filtering"):
            self._shift(
                data,
                levels,
                row_grouping_vars=grouping,
                where_clause="stratum == 'absent'",
            )

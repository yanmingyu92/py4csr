"""Regression tests for the seeded ADSL and ADAE fixtures."""

import unittest

from pandas.testing import assert_frame_equal

from py4csr.data.synthetic import make_adae, make_adsl


class TestSyntheticData(unittest.TestCase):
    """Check schema, subject linkage and seeded output without external data."""

    def test_adsl_matches_schema_example(self) -> None:
        """Keep the default frame aligned with the documented sample."""
        adsl = make_adsl(120, seed=7)
        self.assertEqual(adsl.shape, (120, 6))
        self.assertEqual(
            list(adsl.columns), ["USUBJID", "TRT01P", "SAFFL", "AGE", "SEX", "RACE"]
        )
        self.assertTrue(adsl["USUBJID"].is_unique)
        self.assertEqual(adsl["USUBJID"].iloc[[0, -1]].tolist(), ["S000", "S119"])
        self.assertTrue(adsl["SAFFL"].eq("Y").all())
        self.assertEqual(
            adsl["TRT01P"].value_counts().to_dict(),
            {"Drug 10mg": 46, "Drug 20mg": 40, "Placebo": 34},
        )
        self.assertEqual(adsl.index[adsl["AGE"].isna()].tolist(), [33, 61, 91, 98])
        assert_frame_equal(adsl, make_adsl())
        self.assertFalse(adsl.equals(make_adsl(seed=8)))

    def test_adae_keeps_subject_assignments_and_is_deterministic(self) -> None:
        """Check that events retain assignments without changing the input."""
        adsl = make_adsl()
        before = adsl.copy()
        adae = make_adae(adsl, seed=8)
        self.assertEqual(
            list(adae.columns), ["USUBJID", "TRT01P", "SAFFL", "AETERM", "AEDECOD"]
        )
        self.assertGreater(len(adae), 0)
        self.assertTrue(adae["USUBJID"].isin(adsl["USUBJID"]).all())
        self.assertLessEqual(adae.groupby("USUBJID").size().max(), 3)
        subjects = adsl.set_index("USUBJID")
        for column in ("TRT01P", "SAFFL"):
            expected = adae["USUBJID"].map(subjects[column])
            self.assertTrue(adae[column].eq(expected).all())
        self.assertTrue(adae[["AETERM", "AEDECOD"]].notna().all().all())
        assert_frame_equal(adae, make_adae(adsl, seed=8))
        self.assertFalse(adae.equals(make_adae(adsl, seed=9)))
        assert_frame_equal(adsl, before)

    def test_zero_subjects_retains_schema(self) -> None:
        """Preserve both schemas when there are no subjects."""
        adsl = make_adsl(0)
        self.assertEqual(adsl.shape, (0, 6))
        self.assertEqual(make_adae(adsl).shape, (0, 5))

    def test_negative_subject_count_is_rejected(self) -> None:
        """Reject a negative requested subject count."""
        with self.assertRaisesRegex(ValueError, "non-negative"):
            make_adsl(-1)

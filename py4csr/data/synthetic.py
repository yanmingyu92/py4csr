"""Seeded, fictitious ADSL and ADAE fixtures for examples and tests."""

import numpy as np
import pandas as pd


def make_adsl(n: int = 120, seed: int = 7) -> pd.DataFrame:
    """Generate one fictitious subject per row, as in ARD schema v0.1 §3.2.

    Args:
        n: Number of subjects.
        seed: Seed for an independent NumPy random generator.

    Returns:
        A frame with unique USUBJID, planned treatment TRT01P, safety flag
        SAFFL (all Y), AGE in years, SEX and RACE. Up to four ages are missing.

    Raises:
        ValueError: If the number of subjects is negative.
    """
    if n < 0:
        raise ValueError("n must be non-negative")

    rng = np.random.default_rng(seed)
    adsl = pd.DataFrame(
        {
            "USUBJID": [f"S{i:03d}" for i in range(n)],
            "TRT01P": rng.choice(["Placebo", "Drug 10mg", "Drug 20mg"], size=n),
            "SAFFL": "Y",
            "AGE": np.round(rng.normal(58, 11, n), 1),
            "SEX": rng.choice(["F", "M"], size=n),
            "RACE": rng.choice(
                ["WHITE", "BLACK OR AFRICAN AMERICAN", "ASIAN"],
                size=n,
                p=[0.7, 0.15, 0.15],
            ),
        }
    )
    missing_age = rng.choice(adsl.index, size=min(n // 30, 4), replace=False)
    adsl.loc[missing_age, "AGE"] = np.nan
    return adsl


def make_adae(adsl: pd.DataFrame, seed: int = 7) -> pd.DataFrame:
    """Generate zero to three fictitious event records per input subject.

    Args:
        adsl: Subject-level frame with unique USUBJID and TRT01P and SAFFL
            columns, such as the result of make_adsl().
        seed: Seed for an independent NumPy random generator.

    Returns:
        A frame with USUBJID, TRT01P, SAFFL, reported term AETERM, and preferred
        term AEDECOD. Subjects may appear multiple times or have no events.
        The data illustrate the column conventions, not real event rates.
    """
    rng = np.random.default_rng(seed)
    events_per_subject = rng.integers(0, 4, size=len(adsl))
    event_subjects = np.repeat(np.arange(len(adsl)), events_per_subject)
    subjects = adsl[["USUBJID", "TRT01P", "SAFFL"]]
    adae = subjects.iloc[event_subjects].reset_index(drop=True)
    terms = np.array(
        [
            ("Head pain", "Headache"),
            ("Feeling sick", "Nausea"),
            ("Tiredness", "Fatigue"),
        ]
    )
    term_index = rng.integers(0, len(terms), size=len(adae))
    adae["AETERM"] = terms[term_index, 0]
    adae["AEDECOD"] = terms[term_index, 1]
    return adae

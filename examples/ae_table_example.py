"""Summarize fictitious adverse events by treatment arm.

Run from the repository root with PYTHONPATH=. python examples/ae_table_example.py
(or use an installed py4csr). No data files or report backends are needed.
"""

from math import isclose

import pandas as pd

from py4csr import tbl_summary


def main() -> None:
    """Print and check a descriptive table of subject incidence by term."""
    subjects = pd.DataFrame(
        {
            "USUBJID": [f"S{i:02d}" for i in range(1, 9)],
            "TRT01P": ["Placebo"] * 3 + ["Study Drug"] * 5,
            "SAFFL": ["Y"] * 7 + ["N"],
        }
    )
    adae = pd.DataFrame(
        [
            ("S01", "Headache"),
            ("S01", "Headache"),  # Repeat reports still count as one subject.
            ("S02", "Nausea"),
            ("S04", "Headache"),
            ("S04", "Nausea"),
            ("S05", "Headache"),
            ("S08", "Nausea"),  # Not in the safety population.
        ],
        columns=["USUBJID", "AEDECOD"],
    ).merge(subjects, on="USUBJID", validate="many_to_one")

    # Give tbl_summary one row per subject with a yes/no flag for each term.
    # Using only event rows would omit subjects with no events and could count
    # a subject multiple times. A subject can appear in more than one term.
    safety = subjects.query("SAFFL == 'Y'").copy()
    safety_events = adae.query("SAFFL == 'Y'")
    terms = sorted(safety_events["AEDECOD"].unique())
    for term in terms:
        affected = safety_events.loc[safety_events["AEDECOD"] == term, "USUBJID"]
        safety[term] = safety["USUBJID"].isin(affected).map({True: "Y", False: "N"})

    table = tbl_summary(data=safety, by="TRT01P", include=terms, total=False)

    # Check the affected-subject counts and denominators independently of the
    # display formatting. The remaining Y/N rows describe the same population.
    expected = {
        ("Placebo", "Headache"): (1, 3),
        ("Placebo", "Nausea"): (1, 3),
        ("Study Drug", "Headache"): (2, 4),
        ("Study Drug", "Nausea"): (1, 4),
    }
    affected_rows = table.ard.loc[table.ard["category"] == "Y"]
    assert len(affected_rows) == len(expected)
    for row in affected_rows.itertuples(index=False):
        count, group_n = expected[(row.treatment, row.variable)]
        assert 0 <= row.n == count <= row.total_n == group_n
        assert isclose(row.percentage, 100 * count / group_n)

    print("\nAnalysis results dataset (Y = subject had the preferred term):")
    print(table.ard.to_string(index=False))
    print("\nDisplay table:")
    print(table.to_table().to_string(index=False))


if __name__ == "__main__":
    main()

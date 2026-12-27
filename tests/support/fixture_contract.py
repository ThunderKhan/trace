"""Generated tiny concept-derived CSVs only; labels are hand assigned, not computed by TRACE."""
import csv
from dataclasses import dataclass
from pathlib import Path

from trace_clinical.contracts import HEADERS

TEST_KEY = bytes(range(32))  # Synthetic known-answer vector; never used by the application.


@dataclass(frozen=True)
class Labels:
    qualifying_ids: frozenset[str]
    response: dict
    # Each tuple is (total, accepted, rejected, duplicate); independent of TRACE.
    accounting: dict[str, tuple[int, int, int, int]]


def build_fixture(directory: Path, qualifying: int = 10, target_conflict: bool = False) -> Labels:
    """Independent cases; default is an accepted-source preset result of 10."""
    if not 0 <= qualifying <= 100:
        raise ValueError("qualifying fixture size must be 0–100")
    directory.mkdir(parents=True, exist_ok=False)
    rows = {source: [] for source in HEADERS}
    included = frozenset(f"fixture-{i:02d}" for i in range(1, qualifying+1))

    def person(pid, birth="2000-01-02"):
        rows["patients"].append({"Id":pid,"BIRTHDATE":birth,"FIRST":"TEST_ONLY_PRIVATE_CANARY",
                                  "LAST":"Synthetic","ADDRESS":"EXCLUDED_ADDRESS_CANARY"})

    def diagnosis(pid):
        rows["conditions"].append({"PATIENT":pid,"START":"2020-05-02","CODE":"44054006",
                                    "DESCRIPTION":"Diabetes"})

    def drug(pid, start="2018-01-02", code="860975",
             description="24 HR metformin hydrochloride 500 MG Extended Release Oral Tablet"):
        rows["medications"].append({"PATIENT":pid,"START":start,"CODE":code,"DESCRIPTION":description})

    def lab(pid, value="5.7001", day="2018-01-03T00:01:00+14:00", unit="%"):
        rows["observations"].append({"PATIENT":pid,"DATE":day,"CODE":"4548-4",
            "DESCRIPTION":"Hemoglobin A1c/Hemoglobin.total in Blood","VALUE":value,"TYPE":"numeric","UNITS":unit})

    for pid in sorted(included):
        person(pid)
        diagnosis(pid)
        drug(pid)
        lab(pid)
    for case in ("early", "equal", "same", "split"):
        pid = f"fixture-{case}"
        person(pid)
        diagnosis(pid)
        drug(pid)
        if case == "early":
            drug(pid,"2018-01-01")
            lab(pid)
        elif case == "equal":
            lab(pid,"5.7")
        elif case == "same":
            lab(pid,day="2018-01-02T23:59:00-10:00")
        else:
            lab(pid,day="2018-01-01")
            lab(pid,"5.0")

    # Distinct measurements and an exact repeat; neither changes the membership label.
    lab("fixture-equal","5.6")
    lab("fixture-equal","5.6")
    lab("fixture-orphan")
    # These structural and unit errors do not introduce a credible HbA1c ambiguity.
    rows["observations"].append({"PATIENT":"fixture-equal","DATE":"2018-02-30","CODE":"10834-0",
                                 "VALUE":"2","TYPE":"numeric","UNITS":"g/L"})
    rows["observations"].append({"PATIENT":"fixture-equal","DATE":"2018-01-05","CODE":"33914-3",
                                 "VALUE":"25","TYPE":"numeric","UNITS":"mL/min"})
    drug("fixture-equal",code="99999991",description="OpaqueBrand")
    if target_conflict:
        drug("fixture-equal",start="2018-99-01",description="24 HR metformin hydrochloride 500 MG Extended Release Oral Tablet")
    for source, header in HEADERS.items():
        with (directory/f"{source}.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream,fieldnames=header)
            writer.writeheader()
            writer.writerows(rows[source])
    response = {"status":"withheld"} if qualifying<10 or target_conflict else {"status":"released","count":qualifying}
    n = qualifying
    expected_accounting = {
        "patients": (n+4, n+4, 0, 0),
        "conditions": (n+4, n+4, 0, 0),
        "medications": (n+6+int(target_conflict), n+5, 1+int(target_conflict), 0),
        "observations": (n+10, n+6, 3, 1),
    }
    return Labels(included, response, expected_accounting)

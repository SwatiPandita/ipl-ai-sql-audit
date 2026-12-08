"""Fill the root_cause column of results/scored/*.csv for every wrong answer.

Usage:  python src/label_causes.py        (run again after score.py, which clears the column)

How the labels were made: I read the wrong SQL for every question that was ever answered wrongly
and compared it with the verified SQL. Each question then got a rule that names the mistake, and
where one question has two different mistakes the rule checks the SQL text (for example, whether
it filters on overs 17 to 20 instead of 16 to 19). Rows that no rule explains are labelled
"other_logic". The labels are about the SQL, so one cause is given per wrong answer.
"""
import csv
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import SCORED_DIR  # noqa: E402

CAUSES = {
    "wrong_column_meaning": "Treated a column as something it is not",
    "wrong_text_value": "Filtered on a text value that is spelled differently in the data",
    "extras_not_handled": "Wides, no-balls or byes counted wrongly",
    "zero_based_overs": "Got the over range wrong: the data stores overs as 0 to 19",
    "name_or_venue_variants": "Matched one spelling of a venue or city that has two",
    "missing_city_values": "Filtered on city, which is empty for many Dubai and Sharjah matches",
    "ties_ignored": "Returned one row where two teams were level",
    "super_over_winner_missed": "Missed super over winners, stored in the eliminator column",
    "dismissal_rules": "Counted dismissals that are not credited to the bowler or batter",
    "wrong_join_or_grain": "Wrong grouping, join or stand-in for the real quantity",
    "ambiguous_interpretation": "A reasonable but different reading of the question",
    "format_mismatch": "Right value in a different format, scored as wrong",
    "answered_unanswerable": "Gave an answer to a question the data cannot answer",
    "refused_answerable": "Refused a question the data can answer",
    "sql_failed": "The SQL failed or timed out",
    "no_sql_returned": "No SQL in the reply",
    "other_logic": "Other logic error",
}

SHORT = {   # labels for charts
    "wrong_column_meaning": "Misread what a column means",
    "wrong_text_value": "Wrong spelling of a text value",
    "extras_not_handled": "Wides, no-balls, byes mishandled",
    "zero_based_overs": "Over range wrong (0-based)",
    "name_or_venue_variants": "Venue or city spelled two ways",
    "missing_city_values": "City empty for some matches",
    "ties_ignored": "Tie: returned one of two teams",
    "super_over_winner_missed": "Super over winners missed",
    "dismissal_rules": "Wrong dismissals counted",
    "wrong_join_or_grain": "Wrong grouping or join",
    "ambiguous_interpretation": "Different reading of the question",
    "format_mismatch": "Right value, different format",
    "answered_unanswerable": "Answered the unanswerable",
    "refused_answerable": "Refused an answerable question",
    "sql_failed": "SQL failed or timed out",
    "no_sql_returned": "No SQL in the reply",
    "other_logic": "Other logic error",
}

# one label per question; None means "look at the SQL text" (handled in label())
BY_QUESTION = {
    "A06": "wrong_column_meaning", "B01": "wrong_join_or_grain", "B04": "wrong_join_or_grain",
    "B06": "wrong_join_or_grain", "B07": "wrong_join_or_grain", "B08": "wrong_join_or_grain",
    "B09": "ties_ignored", "C01": "extras_not_handled", "C02": "extras_not_handled",
    "C03": "extras_not_handled", "C05": "wrong_join_or_grain", "C06": "wrong_join_or_grain",
    "C07": "wrong_join_or_grain", "C10": "dismissal_rules", "D02": "format_mismatch",
    "D05": "ties_ignored", "E02": "ambiguous_interpretation", "E03": "name_or_venue_variants",
    "E04": "super_over_winner_missed", "E05": "extras_not_handled", "E06": "dismissal_rules",
    "E07": "name_or_venue_variants", "E08": "zero_based_overs", "E10": "missing_city_values",
}


def label(row):
    out, qid, sql = row["outcome"], row["id"], (row["sql"] or "").lower()
    if out == "false_refusal":
        return "refused_answerable"
    if out == "no_sql":
        return "no_sql_returned"
    if out == "sql_error":
        return "sql_failed"
    if out == "hallucinated":
        return "answered_unanswerable"
    if qid == "A09":
        return "wrong_text_value" if "'wide'" in sql and "wides" not in sql else "extras_not_handled"
    if qid in ("C04", "C09"):
        # the 1-based mistake: overs 17 to 20 or 1 to 6 written as they are in cricket
        if re.search(r"overs\s*(between\s*(17|1)\b|>=?\s*(17|1)\b|<=?\s*(20|6)\b|=\s*20)", sql):
            return "zero_based_overs"
        return "extras_not_handled"
    if qid == "C08":
        return "dismissal_rules" if "team1" not in sql else "wrong_join_or_grain"
    if qid in BY_QUESTION:
        return BY_QUESTION[qid]
    return "other_logic"


def main():
    total = {}
    for path in sorted(glob.glob(os.path.join(SCORED_DIR, "*.csv"))):
        if os.path.basename(path).startswith("mock-"):
            continue
        raw = open(path, encoding="utf-8", newline="").read()
        eol = "\r\n" if "\r\n" in raw else "\n"
        with open(path, encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        for r in rows:
            r["root_cause"] = label(r) if r["is_wrong"] == "1" else ""
            if r["root_cause"]:
                total[r["root_cause"]] = total.get(r["root_cause"], 0) + 1
        with open(path, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator=eol)
            w.writeheader()
            w.writerows(rows)
    for k, v in sorted(total.items(), key=lambda kv: -kv[1]):
        print(f"{v:4d}  {k}")
    print(f"{sum(total.values())} wrong answers labelled")


if __name__ == "__main__":
    main()

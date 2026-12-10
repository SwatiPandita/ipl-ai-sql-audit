"""Checks that need no API key and no data/ipl.db, so they run on every push.

Run locally:  python -m pytest -q
"""
import csv
import glob
import json
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from common import run_sql  # noqa: E402
from label_causes import CAUSES, label  # noqa: E402
from run_llm import extract_sql  # noqa: E402
from score import result_matches, same  # noqa: E402
from validator import _literals, _skip_literal  # noqa: E402


def res(columns, rows):
    return {"ok": True, "columns": columns, "rows": rows, "error": None}


# ---- extracting SQL from a model reply ----------------------------------------------

def test_extract_sql_from_code_block():
    sql, refused = extract_sql("Here you go:\n```sql\nSELECT 1;\n```\nDone.")
    assert sql == "SELECT 1" and refused is False


def test_extract_sql_refusal():
    assert extract_sql("CANNOT_ANSWER there is no salary data") == (None, True)


def test_extract_bare_sql():
    sql, _ = extract_sql("The query is SELECT COUNT(*) FROM matches;")
    assert sql == "SELECT COUNT(*) FROM matches"


def test_extract_nothing():
    assert extract_sql("I am not sure.") == (None, False)


# ---- comparing a result with the gold answer ----------------------------------------

def test_rounding_to_one_decimal_is_accepted():
    assert same(7.83, 7.8333) and same("7.8", 7.83)
    assert not same(7.83, 8.11)


def test_match_ignores_row_order_and_column_names():
    gold = res(["bowler", "wickets"], [["B Kumar", 243], ["YS Chahal", 233]])
    ai = res(["name", "w"], [["YS Chahal", 233], ["B Kumar", 243]])
    assert result_matches(gold, ai)


def test_match_ignores_extra_columns_and_column_order():
    gold = res(["bowler", "wickets"], [["YS Chahal", 233]])
    ai = res(["wickets", "matches", "bowler"], [[233, 160, "YS Chahal"]])
    assert result_matches(gold, ai)


def test_wrong_value_is_not_a_match():
    gold = res(["bowler", "wickets"], [["YS Chahal", 233]])
    ai = res(["bowler", "wickets"], [["B Kumar", 243]])
    assert not result_matches(gold, ai)


def test_missing_tied_row_is_not_a_match():
    gold = res(["team", "titles"], [["CSK", 5], ["MI", 5]])
    ai = res(["team", "titles"], [["CSK", 5]])
    assert not result_matches(gold, ai)


def test_key_columns_only():
    gold = res(["player", "runs"], [["V Kohli", 8000]])
    ai = res(["player", "total"], [["V Kohli", 7500]])
    assert result_matches(gold, ai, key_columns=["player"])
    assert not result_matches(gold, ai)


# ---- running SQL safely -------------------------------------------------------------

def test_run_sql_reports_errors_instead_of_crashing():
    con = sqlite3.connect(":memory:")
    out = run_sql("SELECT * FROM no_such_table", con)
    assert out["ok"] is False and "no such table" in out["error"]


def test_run_sql_returns_columns_and_rows():
    con = sqlite3.connect(":memory:")
    out = run_sql("SELECT 1 AS a, 'x' AS b", con)
    assert out["ok"] and out["columns"] == ["a", "b"] and out["rows"] == [[1, "x"]]


# ---- validator helpers --------------------------------------------------------------

def test_literals_only_from_comparisons():
    sql = ("SELECT CASE WHEN overs >= 16 THEN 'death' END FROM deliveries "
           "WHERE batting_team = 'Delhi Daredevils' AND extra_type IN ('wides', 'noballs')")
    assert _literals(sql) == ["Delhi Daredevils", "wides", "noballs"]


def test_dates_and_formats_are_not_data_values():
    assert _skip_literal("2023-01-01") and _skip_literal("%Y") and _skip_literal("-3 years")
    assert not _skip_literal("Eden Gardens")


# ---- the question bank --------------------------------------------------------------

def test_question_bank_is_consistent():
    qs = json.load(open(os.path.join(ROOT, "questions", "questions.json"), encoding="utf-8"))
    assert len(qs) == 50
    assert len({q["id"] for q in qs}) == 50
    for q in qs:
        assert q["question"].strip()
        if q["answerable"]:
            assert q["gold_sql"], q["id"]
        else:
            assert not q["gold_sql"], q["id"]


# ---- the committed results match the numbers quoted in the README --------------------

README_CORRECT = {   # run tag -> correct answers out of 150, as written in README.md
    "openai-gpt-oss-20b__schema": 91,
    "openai-gpt-oss-20b__notes": 119,
    "openai-gpt-oss-120b__schema": 97,
    "openai-gpt-oss-120b__notes": 133,
}


def test_scored_results_match_readme():
    found = {}
    for path in glob.glob(os.path.join(ROOT, "results", "scored", "*.csv")):
        tag = os.path.basename(path)[:-4]
        if tag in README_CORRECT:
            with open(path, encoding="utf-8", newline="") as f:
                rows = list(csv.DictReader(f))
            assert len(rows) == 150, tag
            found[tag] = sum(r["outcome"] in ("correct", "correct_refusal") for r in rows)
    assert found == README_CORRECT


# ---- root-cause labels --------------------------------------------------------------

def test_every_wrong_answer_has_a_known_root_cause():
    for path in glob.glob(os.path.join(ROOT, "results", "scored", "*.csv")):
        if os.path.basename(path).startswith("mock-"):
            continue
        with open(path, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if r["is_wrong"] == "1":
                    assert r["root_cause"] in CAUSES, (path, r["id"], r["attempt"])
                else:
                    assert r["root_cause"] == "", (path, r["id"], r["attempt"])


def test_labeller_reads_the_sql_where_one_question_has_two_mistakes():
    base = {"outcome": "silent_wrong", "id": "C04"}
    assert label({**base, "sql": "SELECT 1 FROM d WHERE overs BETWEEN 17 AND 20"}) == "zero_based_overs"
    assert label({**base, "sql": "SELECT 1 FROM d WHERE overs BETWEEN 16 AND 19"}) == "extras_not_handled"
    assert label({"outcome": "sql_error", "id": "A01", "sql": "x"}) == "sql_failed"
    assert label({"outcome": "hallucinated", "id": "E09", "sql": "x"}) == "answered_unanswerable"


def test_page_root_cause_counts_match_the_scored_files():
    """The live page hardcodes the root-cause bars; keep them tied to the CSVs."""
    import re
    from collections import Counter
    totals = Counter()
    for f in glob.glob(os.path.join(ROOT, "results", "scored", "*.csv")):
        if "mock" in f:
            continue
        for r in csv.DictReader(open(f, encoding="utf-8", newline="")):
            if r["root_cause"]:
                totals["schema" if r["tag"].endswith("schema") else "notes"] += 1
    html = open(os.path.join(ROOT, "docs", "index.html"), encoding="utf-8").read()
    rows = re.findall(r'data-schema="(\d+)" data-notes="(\d+)"', html)
    assert sum(int(s) for s, _ in rows) == totals["schema"]
    assert sum(int(n) for _, n in rows) == totals["notes"]

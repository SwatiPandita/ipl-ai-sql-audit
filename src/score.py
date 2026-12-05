"""Compare every saved attempt with the gold answer and add validator flags.

Usage:  python src/score.py            (scores every file in results/runs/)
Output: results/scored/<tag>.csv

Outcomes
  correct            result matches the gold query (or an accepted alternative)
  correct_refusal    question is unanswerable and the model said CANNOT_ANSWER
  silent_wrong       query ran and returned a plausible but wrong answer
  hallucinated       question is unanswerable but the model produced a query anyway
  sql_error          query failed to run
  false_refusal      question was answerable but the model refused
  no_sql             no query could be found in the reply
"""
import csv
import glob
import itertools
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import RUNS_DIR, SCORED_DIR, connect, load_questions, run_sql  # noqa: E402
from validator import flags_for  # noqa: E402

ABS_TOL, REL_TOL = 0.051, 0.001   # allows rounding to 1 decimal place


def norm(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip()
    try:
        return float(s)
    except ValueError:
        return s.casefold()


def same(a, b):
    a, b = norm(a), norm(b)
    if isinstance(a, float) and isinstance(b, float):
        return math.isclose(a, b, rel_tol=REL_TOL, abs_tol=ABS_TOL)
    return a == b


def rows_match(gold_rows, ai_rows):
    """Order-insensitive match of two lists of rows (same width)."""
    if len(gold_rows) != len(ai_rows):
        return False
    left = list(ai_rows)
    for g in gold_rows:
        for i, a in enumerate(left):
            if all(same(x, y) for x, y in zip(g, a)):
                del left[i]
                break
        else:
            return False
    return True


def result_matches(gold, ai, key_columns=None):
    """True if, for some choice of the model's columns, they reproduce the gold key columns.
    Extra columns from the model are ignored; column names do not matter."""
    if not ai["ok"] or len(ai["rows"]) != len(gold["rows"]):
        return False
    keys = [gold["columns"].index(k) for k in key_columns] if key_columns else \
        list(range(len(gold["columns"])))
    g_rows = [[r[k] for k in keys] for r in gold["rows"]]
    width = len(ai["columns"])
    if width < len(keys):
        return False
    for perm in itertools.permutations(range(width), len(keys)):
        if rows_match(g_rows, [[r[p] for p in perm] for r in ai["rows"]]):
            return True
    return False


def outcome(q, rec, gold_results):
    if not q["answerable"]:
        if rec["refused"]:
            return "correct_refusal"
        return "hallucinated" if rec["sql"] else "no_sql"
    if rec["refused"]:
        return "false_refusal"
    if not rec["sql"]:
        return "no_sql"
    if not rec["result"]["ok"]:
        return "sql_error"
    for gold in gold_results:
        if result_matches(gold, rec["result"], q["key_columns"]):
            return "correct"
    return "silent_wrong"


def main():
    questions = {q["id"]: q for q in load_questions()}
    con = connect()
    gold_cache = {}
    for qid, q in questions.items():
        if q["answerable"]:
            golds = [run_sql(s, con) for s in [q["gold_sql"]] + q["alt_sql"]]
            bad = [g["error"] for g in golds if not g["ok"]]
            if bad:
                sys.exit(f"Gold query for {qid} failed: {bad[0]}")
            gold_cache[qid] = golds

    os.makedirs(SCORED_DIR, exist_ok=True)
    files = sorted(glob.glob(os.path.join(RUNS_DIR, "*.jsonl")))
    if not files:
        sys.exit("No runs found. Run src/run_llm.py first.")
    for path in files:
        recs = [json.loads(line) for line in open(path, encoding="utf-8")]
        out_rows = []
        for rec in recs:
            q = questions[rec["id"]]
            oc = outcome(q, rec, gold_cache.get(rec["id"], []))
            flags = flags_for(q["question"], rec["sql"], rec["result"]) if rec["sql"] else []
            res = rec["result"]
            out_rows.append({
                "tag": rec["tag"], "model": rec["model"], "mode": rec["mode"], "id": rec["id"],
                "category": q["category"], "attempt": rec["attempt"], "outcome": oc,
                "is_wrong": int(oc not in ("correct", "correct_refusal")),
                "flags": ";".join(flags), "flagged": int(bool(flags)),
                "question": q["question"], "sql": rec["sql"] or "",
                "answer_preview": json.dumps(res["rows"][:3], default=str) if res["ok"] else
                (res["error"] or ""),
                "root_cause": "",   # fill in by hand for silent_wrong rows
            })
        tag = os.path.splitext(os.path.basename(path))[0]
        out_path = os.path.join(SCORED_DIR, f"{tag}.csv")
        with open(out_path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(out_rows[0]))
            w.writeheader()
            w.writerows(out_rows)
        n = len(out_rows)
        ok = sum(r["outcome"] in ("correct", "correct_refusal") for r in out_rows)
        print(f"{tag}: {ok}/{n} correct -> {out_path}")
    print("Next: python src/analyze.py")


if __name__ == "__main__":
    main()

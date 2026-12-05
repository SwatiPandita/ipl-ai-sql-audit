"""Shared paths, safe SQL execution and the schema text shown to the model."""
import json
import os
import sqlite3
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "ipl.db")
QUESTIONS = os.path.join(ROOT, "questions", "questions.json")
RUNS_DIR = os.path.join(ROOT, "results", "runs")
SCORED_DIR = os.path.join(ROOT, "results", "scored")

MAX_ROWS = 1000
TIMEOUT_S = 15


def load_questions():
    with open(QUESTIONS, encoding="utf-8") as f:
        return json.load(f)


def connect():
    """Read-only connection, so a generated query can never change the data."""
    if not os.path.exists(DB):
        raise SystemExit("data/ipl.db not found. Run: python src/build_db.py")
    return sqlite3.connect(f"file:{DB}?mode=ro", uri=True)


def run_sql(sql, con=None):
    """Run one query. Returns dict(ok, columns, rows, error, seconds)."""
    own = con is None
    con = con or connect()
    start = time.time()
    con.set_progress_handler(lambda: 1 if time.time() - start > TIMEOUT_S else 0, 10_000)
    try:
        cur = con.execute(sql)
        rows = cur.fetchmany(MAX_ROWS)
        cols = [c[0] for c in cur.description] if cur.description else []
        return {"ok": True, "columns": cols, "rows": [list(r) for r in rows], "error": None,
                "seconds": round(time.time() - start, 3)}
    except Exception as e:  # sqlite errors, timeouts, multiple statements
        return {"ok": False, "columns": [], "rows": [], "error": f"{type(e).__name__}: {e}",
                "seconds": round(time.time() - start, 3)}
    finally:
        con.set_progress_handler(None, 0)
        if own:
            con.close()


def schema_ddl():
    con = connect()
    rows = con.execute("SELECT sql FROM sqlite_master WHERE type = 'table' ORDER BY name").fetchall()
    con.close()
    return "\n\n".join(r[0].strip() + ";" for r in rows)


# A short data dictionary, written the way a team would document a real table.
# Mode "notes" adds it to the prompt; mode "schema" sends the DDL alone.
DATA_NOTES = """Data notes:
- One season per calendar year: season = year of match_date. Seasons 2008 to 2026.
- overs is 0-based: 0 is the first over, 19 is the 20th over.
- ball_number counts every delivery in an over, including wides and no-balls, so it can exceed 6.
- extra_type is NULL for a normal delivery. Otherwise one of wides, noballs, byes, legbyes, penalty,
  or a combination such as 'byes,noballs'.
- Balls faced by a batter exclude wides. A legal delivery excludes wides and no-balls.
  Byes, leg byes and penalty runs are not charged to the bowler.
- is_wicket_delivery = 1 includes run outs and retirements; kind gives the dismissal type.
  Run out, retired hurt, retired out and obstructing the field are not credited to the bowler.
  player_out can be the non-striker.
- There is no bowling_team column: the bowling side is whichever of team1/team2 is not batting_team.
- result is 'Win', 'tie' or 'no result'. winner is NULL for ties and no results.
  For a tie, eliminator holds the team that won the super over. There is no column for match stage
  (league, qualifier, eliminator, final).
- Renamed teams: Delhi Daredevils became Delhi Capitals (2019), Kings XI Punjab became Punjab Kings
  (2021), Royal Challengers Bangalore became Royal Challengers Bengaluru (2024), Rising Pune
  Supergiants became Rising Pune Supergiant (2017). Deccan Chargers and Sunrisers Hyderabad are
  different franchises.
- venue names are not standardised (for example 'Wankhede Stadium' and 'Wankhede Stadium, Mumbai').
  city has both 'Bangalore' and 'Bengaluru', and is NULL for some matches in Dubai and Sharjah.
- There is no salary, auction, player age or attendance data."""

SYSTEM_PROMPT = """You are a careful data analyst. Answer the user's question by writing ONE SQLite query
against the database described below. Use only the tables and columns shown.

Reply with the query in a single ```sql code block and nothing else.
If the question cannot be answered from this data, reply with exactly CANNOT_ANSWER followed by one
sentence explaining why, and no SQL."""


def build_prompt(mode):
    if mode not in ("schema", "notes"):
        raise ValueError("mode must be 'schema' or 'notes'")
    parts = [SYSTEM_PROMPT, "Database schema:\n" + schema_ddl()]
    if mode == "notes":
        parts.append(DATA_NOTES)
    return "\n\n".join(parts)

"""Load the raw IPL CSVs into SQLite (data/ipl.db).

The data is loaded close to how it arrives: team renames, venue spelling variants,
0-based over numbers and the oddly named `eliminator` column are kept on purpose.
Those quirks are what the audit tests.

Usage:  python src/build_db.py
Input:  data/raw/Match_Info.csv and data/raw/Ball_By_Ball_Match_Data.csv
        (from https://github.com/ritesh-ojha/IPL-DATASET, folder csv/)
"""
import os
import sqlite3
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
DB = os.path.join(ROOT, "data", "ipl.db")

MATCHES_SQL = """
CREATE TABLE matches (
    match_id         INTEGER PRIMARY KEY,
    match_date       TEXT,     -- YYYY-MM-DD
    team1            TEXT,
    team2            TEXT,
    toss_winner      TEXT,
    toss_decision    TEXT,     -- 'bat' or 'field'
    result           TEXT,     -- 'Win', 'tie' or 'no result'
    eliminator       TEXT,
    winner           TEXT,
    player_of_match  TEXT,
    venue            TEXT,
    city             TEXT
);"""

DELIVERIES_SQL = """
CREATE TABLE deliveries (
    match_id            INTEGER REFERENCES matches(match_id),
    innings             INTEGER,
    overs               INTEGER,
    ball_number         INTEGER,
    batter              TEXT,
    bowler              TEXT,
    non_striker         TEXT,
    extra_type          TEXT,
    batsman_run         INTEGER,
    extras_run          INTEGER,
    total_run           INTEGER,
    is_wicket_delivery  INTEGER,  -- 1 or 0
    player_out          TEXT,
    kind                TEXT,
    fielders_involved   TEXT,
    batting_team        TEXT
);"""


def main():
    mpath = os.path.join(RAW, "Match_Info.csv")
    dpath = os.path.join(RAW, "Ball_By_Ball_Match_Data.csv")
    for p in (mpath, dpath):
        if not os.path.exists(p):
            sys.exit(f"Missing {p}. Download the csv/ folder of "
                     "https://github.com/ritesh-ojha/IPL-DATASET into data/raw/.")

    m = pd.read_csv(mpath, keep_default_na=False, na_values=["NA", ""])
    m = m.rename(columns={"match_number": "match_id"})
    m = m[["match_id", "match_date", "team1", "team2", "toss_winner", "toss_decision", "result",
           "eliminator", "winner", "player_of_match", "venue", "city"]]

    d = pd.read_csv(dpath, keep_default_na=False, na_values=["NA", ""])
    d = d.rename(columns={
        "ID": "match_id", "Innings": "innings", "Overs": "overs", "BallNumber": "ball_number",
        "Batter": "batter", "Bowler": "bowler", "NonStriker": "non_striker",
        "ExtraType": "extra_type", "BatsmanRun": "batsman_run", "ExtrasRun": "extras_run",
        "TotalRun": "total_run", "IsWicketDelivery": "is_wicket_delivery",
        "PlayerOut": "player_out", "Kind": "kind", "FieldersInvolved": "fielders_involved",
        "BattingTeam": "batting_team"})

    if os.path.exists(DB):
        os.remove(DB)
    con = sqlite3.connect(DB)
    con.execute(MATCHES_SQL)
    con.execute(DELIVERIES_SQL)
    m.to_sql("matches", con, if_exists="append", index=False)
    d.to_sql("deliveries", con, if_exists="append", index=False)
    con.execute("CREATE INDEX idx_del_match ON deliveries(match_id)")
    con.execute("CREATE INDEX idx_del_batter ON deliveries(batter)")
    con.execute("CREATE INDEX idx_del_bowler ON deliveries(bowler)")
    con.commit()
    n_m = con.execute("SELECT COUNT(*) FROM matches").fetchone()[0]
    n_d = con.execute("SELECT COUNT(*) FROM deliveries").fetchone()[0]
    orphans = con.execute("SELECT COUNT(*) FROM deliveries WHERE match_id NOT IN "
                          "(SELECT match_id FROM matches)").fetchone()[0]
    con.close()
    assert orphans == 0, f"{orphans} deliveries have no matching match"
    print(f"Built {DB}: {n_m:,} matches, {n_d:,} deliveries")


if __name__ == "__main__":
    main()

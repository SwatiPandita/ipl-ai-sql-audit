"""Warning flags for a generated query, computed WITHOUT the correct answer.

This is the part a real team could put in front of a text-to-SQL tool: it only sees the
question, the SQL and the result, and tries to warn the user before they trust a wrong number.
score.py later measures how many wrong answers it catches and how many right ones it bothers.
"""
import re
from functools import lru_cache

from common import connect

TEXT_COLUMNS = {
    "matches": ["team1", "team2", "toss_winner", "toss_decision", "result", "eliminator", "winner",
                "player_of_match", "venue", "city"],
    "deliveries": ["batter", "bowler", "non_striker", "extra_type", "player_out", "kind",
                   "batting_team"],
}
RENAMES = [
    {"Delhi Daredevils", "Delhi Capitals"},
    {"Kings XI Punjab", "Punjab Kings"},
    {"Royal Challengers Bangalore", "Royal Challengers Bengaluru"},
    {"Rising Pune Supergiants", "Rising Pune Supergiant"},
]
CITY_VARIANTS = [{"Bangalore", "Bengaluru"}]

FLAG_TEXT = {
    "sql_error": "the query failed",
    "empty_result": "no rows, or only NULLs",
    "value_not_in_data": "filters on a text value that does not exist in the data",
    "renamed_team": "names a team that also played under another name",
    "name_variants": "exact match on a venue or city that is spelled more than one way",
    "city_often_null": "filters on city, which is NULL for some Dubai and Sharjah matches",
    "over_out_of_range": "uses an over number above 19 (overs are 0-based)",
    "extras_ignored": "counts balls or overs without looking at extra_type",
    "misleading_column": "uses the eliminator column, which holds super over winners",
    "uses_today": "depends on today's date, so the answer changes over time",
    "integer_division": "divides without a decimal, which can truncate to a whole number",
    "percent_out_of_range": "a percentage below 0 or above 100, or a fraction where a percentage was asked",
}


@lru_cache(maxsize=1)
def value_index():
    con = connect()
    values = set()
    for table, cols in TEXT_COLUMNS.items():
        for c in cols:
            for (v,) in con.execute(f"SELECT DISTINCT {c} FROM {table} WHERE {c} IS NOT NULL"):
                values.add(str(v).casefold())
    venues = [v for (v,) in con.execute("SELECT DISTINCT venue FROM matches")]
    null_city_venues = [v for (v,) in con.execute(
        "SELECT DISTINCT venue FROM matches WHERE city IS NULL")]
    con.close()
    return values, venues, null_city_venues


def _literals(sql):
    """String literals used as comparison values (= 'x', <> 'x', IN ('x', 'y')).
    Labels such as CASE ... THEN 'death' are not data values, so they are left out."""
    found = re.findall(r"(?:=|<>|!=)\s*'((?:[^']|'')*)'", sql)
    for group in re.findall(r"\bin\s*\(([^()]*)\)", sql, flags=re.I):
        found += re.findall(r"'((?:[^']|'')*)'", group)
    return found


def _skip_literal(s):
    """Literals that are formats, dates, numbers or date modifiers rather than data values."""
    return (not s or "%" in s
            or re.fullmatch(r"[\d\-: .]+", s) is not None
            or re.fullmatch(r"[+-]?\d+ (day|days|month|months|year|years)", s, re.I) is not None
            or s.lower() in {"now", "start of month", "start of year", "localtime", "utc"})


def flags_for(question, sql, result):
    flags = []
    if not sql:
        return flags
    if not result["ok"]:
        return ["sql_error"]
    s = sql.lower()
    values, venues, null_city_venues = value_index()
    lits = [l for l in _literals(sql) if not _skip_literal(l)]

    rows = result["rows"]
    if not rows or all(all(v is None for v in r) for r in rows):
        flags.append("empty_result")

    # literals compared with "=" or IN that match nothing in the data
    for lit in lits:
        if lit.casefold() not in values and not re.search(r"like\s*'" + re.escape(lit.lower()), s):
            flags.append("value_not_in_data")
            break

    for group in RENAMES:
        used = [n for n in group if f"'{n.lower()}'" in s]
        if used and len(used) < len(group):
            flags.append("renamed_team")
            break

    for lit in lits:
        pattern = r"\s*(=|in\s*\([^)]*?)\s*'" + re.escape(lit.lower()) + "'"
        venue_variant = (re.search(r"\bvenue" + pattern, s) and
                         any(v != lit and v.lower().startswith(lit.lower()) for v in venues))
        city_variant = (re.search(r"\bcity" + pattern, s) and
                        any(lit in g and not all(f"'{x.lower()}'" in s for x in g)
                            for g in CITY_VARIANTS))
        if venue_variant or city_variant:
            flags.append("name_variants")
            break
    if re.search(r"\bcity\s*(=|in\b)", s) and "venue" not in s:
        if any(any(lit.lower() in v.lower() for v in null_city_venues) for lit in lits):
            flags.append("city_often_null")

    for m in re.finditer(r"\bovers\s*(?:=|>=|<=|>|<|between)\s*(\d+)(?:\s*and\s*(\d+))?", s):
        if any(n and int(n) > 19 for n in m.groups()):
            flags.append("over_out_of_range")
            break

    q = question.lower()
    if ("deliveries" in s and "extra_type" not in s
            and re.search(r"\b(balls?|overs? bowled|economy|strike rate|dot)\b", q)):
        flags.append("extras_ignored")

    if "eliminator" in s and not re.search(r"super over|tie", q):
        flags.append("misleading_column")

    if "'now'" in s or "current_date" in s or "current_timestamp" in s:
        flags.append("uses_today")

    if re.search(r"/\s*(count|sum|max|min)\s*\(", s) and not re.search(r"\d\.\d|cast\s*\(|real", s):
        flags.append("integer_division")

    if re.search(r"percent|%|share", q):
        nums = [v for r in rows for v in r if isinstance(v, (int, float))]
        if nums and (any(v < 0 or v > 100 for v in nums) or all(0 < v <= 1 for v in nums)):
            flags.append("percent_out_of_range")

    return flags

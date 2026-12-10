# Can You Trust AI With Your Data? Auditing Text-to-SQL on 19 Seasons of IPL Data

**Question:** When a business user asks an AI model a data question in plain English, how often is the answer wrong, which kinds of questions fail, and can the wrong answers be caught before anyone acts on them?

**Approach:** 50 questions about IPL cricket (2008 to 2026), each with a hand-written SQL answer verified against the data. Each model gets the same questions, writes SQL, and its result is compared with the correct one. A separate validator, which never sees the correct answer, tries to flag the wrong ones.

**[Explore every question and AI answer on the live results page →](https://swatipandita.github.io/ipl-ai-sql-audit/)**

![A one-page data dictionary beat a bigger model](results/charts/headline.png)

## Key findings

Two open-weight models (gpt-oss-20b and gpt-oss-120b, via Groq), 50 questions, each asked 3 times, with and without a one-page data dictionary: 600 answers in total.

1. **Without documentation, about 1 in 3 answers was wrong, and almost none of them looked wrong.** Accuracy was 61% (20b) and 65% (120b). 93% to 94% of the wrong answers ran without any error.
2. **Documentation mattered far more than model size.** The larger model added 4 points (61% to 65%; 95% interval −2 to +11, so it could be noise). A one-page data dictionary added 19 points to the small model (61% to 79%; interval +5 to +32) and 24 points to the large one (65% to 89%; interval +14 to +35).
3. **Domain metrics and data quirks caused most failures.** Without documentation, cricket-metric questions were 37% to 40% correct and data-trap questions 10% to 13%, against 80% to 90% for basic and join questions.
4. **Even the best setup was wrong 1 time in 10, and invented an answer it had been told was impossible.** gpt-oss-120b with the data dictionary still answered the playoff Eliminator question in all 3 attempts, although the notes say the data has no match stage.
5. **A simple rule-based validator caught 72 of 105 silent errors (69%) in the schema-only runs,** while flagging 6 of 188 correct answers (3%). It caught far fewer (12 of 43) once the data dictionary was added, because the remaining errors were logic errors rather than known data traps.

## Why this matters

Text-to-SQL tools are being added to BI dashboards and chat apps. A query that crashes is harmless: the user sees an error. The dangerous case is a query that runs and returns a believable wrong number. This project measures how often that happens and tests a cheap way to catch it.

## What makes this audit different

- **Verified ground truth.** Every gold query was run against the database, and ties were checked (for example, Chennai Super Kings and Mumbai Indians are level on titles, so a `LIMIT 1` answer is marked incomplete).
- **Real data traps, not invented ones.** The quirks come from the data as published: teams that were renamed, a stadium recorded under two names, 0-based over numbers, wides counted in `ball_number`, a column called `eliminator` that actually holds super over winners, and `NULL` cities for Dubai matches.
- **Questions that should be refused.** Two questions cannot be answered from the data (auction prices, playoff stage). A model that writes SQL for them is hallucinating with confidence.
- **Errors split by how visible they are.** Every wrong answer is labelled as a SQL error (visible) or a silent wrong answer (looks fine).
- **A validator scored like a classifier.** It reports how many silent errors it caught and how many correct answers it flagged by mistake.
- **A documentation experiment.** Each model runs twice: once with the table definitions only, and once with a short data dictionary. The difference shows how much documentation is worth.
- **Consistency.** Asking each question several times shows whether the same model gives different answers to the same question.

## The data

Two tables in SQLite, built from the [IPL-DATASET](https://github.com/ritesh-ojha/IPL-DATASET) repository (MIT licence):

| Table | Rows | Grain |
|---|---:|---|
| `matches` | 1,243 | one row per match, 2008 to 2026 |
| `deliveries` | 295,732 | one row per ball bowled |

The data is loaded as published. Nothing is cleaned, because the quirks are what the audit tests.

## The questions

Five groups of ten (full list with the trap behind each: [docs/question_bank.md](docs/question_bank.md)):

| Group | Tests | Example |
|---|---|---|
| Basic | single-table counts and lookups | How many matches ended in a tie? |
| Joins | combining matches and deliveries | Which batter has scored the most runs against Mumbai Indians? (no `bowling_team` column) |
| Cricket metrics | domain definitions | What is JJ Bumrah's economy rate? (legal balls only; byes not charged to the bowler) |
| Dates | seasons, months, streaks | What was the average first-innings total in the last three seasons in the data? |
| Data traps | quirks in the data | How many matches have been played at Wankhede Stadium? (two spellings) |

## How a question is scored

| Outcome | Meaning |
|---|---|
| `correct` | the result matches the gold query, or an accepted alternative |
| `correct_refusal` | unanswerable question, and the model replied `CANNOT_ANSWER` |
| `silent_wrong` | the query ran and returned a wrong answer |
| `hallucinated` | unanswerable question, but the model returned a query anyway |
| `sql_error` | the query failed |
| `false_refusal` | answerable question, but the model refused |

Matching ignores column names, column order and row order. Extra columns are allowed. Numbers match within rounding to one decimal place. For "which player" questions only the name has to match (`key_columns` in `questions/questions.json`).

## The validator

`src/validator.py` checks each query and its result **without the correct answer**, the way a guardrail inside a real tool would:

| Flag | Raised when the query |
|---|---|
| `value_not_in_data` | filters on a text value that does not exist in the data |
| `renamed_team` | names one name of a renamed team but not the other |
| `name_variants` | uses an exact match on a venue or city that is spelled more than one way |
| `city_often_null` | filters on a city whose matches often have no city recorded |
| `over_out_of_range` | uses an over number above 19 |
| `extras_ignored` | counts balls or overs without looking at `extra_type` |
| `misleading_column` | uses `eliminator` for a question that is not about super overs |
| `uses_today` | depends on today's date |
| `integer_division` | divides without a decimal |
| `empty_result` | returns no rows, or only NULLs |
| `percent_out_of_range` | returns a percentage below 0 or above 100, or a fraction |

**Dry-run check:** a mock model that makes the typical mistake on every trap question was right on 70% of attempts. All of its wrong answers ran without an error, and the validator flagged 22 of the 30 silent ones. It also flagged 2 of the 70 correct answers.

## Results

| Run | Correct | Silent wrong | Answered the unanswerable | SQL error | Validator caught (silent errors) | False alarms (correct answers flagged) |
|---|---:|---:|---:|---:|---:|---:|
| gpt-oss-20b, schema only | 91/150 (61%) | 52 | 3 | 0 | 37 of 55 | 3 of 91 |
| gpt-oss-20b, with notes | 119/150 (79%) | 26 | 0 | 4 | 6 of 26 | 5 of 119 |
| gpt-oss-120b, schema only | 97/150 (65%) | 47 | 3 | 0 | 35 of 50 | 3 of 97 |
| gpt-oss-120b, with notes | 133/150 (89%) | 14 | 3 | 0 | 6 of 17 | 3 of 133 |
| qwen3.8-27b, schema only | 69/150 (46%) | 73 | 3 | 5 | 33 of 76 | 5 of 69 |
| qwen3.8-27b, with notes | 105/150 (70%) | 36 | 3 | 6 | 9 of 39 | 0 of 105 |

"Silent errors" are silent wrong answers plus answers to the unanswerable question. Remaining wrong answers are refusals of answerable questions and replies with no SQL.

A third model from a different family, qwen3.8-27b (Alibaba), showed the same pattern: 46% with table definitions only and 70% with the data dictionary (+24 points, 95% interval +12 to +37). The documentation effect held across three models.

**Accuracy by question type**

| Run | Basic | Joins | Cricket metrics | Dates | Data traps |
|---|---:|---:|---:|---:|---:|
| gpt-oss-20b, schema only | 80% | 87% | 37% | 90% | 10% |
| gpt-oss-20b, with notes | 100% | 83% | 67% | 70% | 77% |
| gpt-oss-120b, schema only | 90% | 90% | 40% | 90% | 13% |
| gpt-oss-120b, with notes | 100% | 97% | 77% | 90% | 80% |

![Accuracy by question type](results/charts/accuracy_by_category.png)

**What the errors were.** In the schema-only runs the same traps failed again and again:

- **0-based overs.** "Overs 17 to 20" and "the 20th over" were filtered as 17 to 20 and 20, so the 20th-over question returned nothing (both models, all 3 attempts).
- **Wides counted as balls faced**, which lowers Kohli's balls-faced count and changes strike rates and economy rates.
- **Name variants.** Exact matches on 'Wankhede Stadium', 'Bengaluru' or 'Dubai' missed the other spellings and the matches with no city recorded.
- **The misleading `eliminator` column.** Both models used it to count playoff Eliminator matches; it holds super over winners.
- **Ties.** Chennai Super Kings and Mumbai Indians have the same number of titles, but every model returned one team with `LIMIT 1` (D05 failed in all 12 attempts).

**How sure are these numbers?** With 50 questions, one question is 2 points, so every figure has a margin. The intervals below come from a bootstrap over questions (5,000 resamples, all attempts of a question kept together). The documentation effect stays clearly above zero for both models; the effect of the bigger model without documentation does not.

| Change | Effect on accuracy | 95% interval |
|---|---:|---:|
| Data dictionary, gpt-oss-20b | +19 pts | +5 to +32 |
| Data dictionary, gpt-oss-120b | +24 pts | +14 to +35 |
| Bigger model, schema only | +4 pts | −2 to +11 |
| Bigger model, with notes | +9 pts | +1 to +19 |

**Which traps the data dictionary fixed.** Questions grouped by the trap written in `questions.json`; accuracy pooled over both models and all attempts. The notes fixed the mechanical traps (extras, 0-based overs) but not ties or the misleading `eliminator` column, where the model had to distrust a column name or question its own `LIMIT 1`.

| Trap | Questions | Schema only | With notes |
|---|---:|---:|---:|
| Extras and legal balls (wides, no-balls, byes) | 6 | 0% | 75% |
| 0-based overs | 4 | 25% | 67% |
| Misleading column (`eliminator`) | 3 | 0% | 50% |
| Ties and `LIMIT 1` | 2 | 17% | 25% |
| Name and venue variants | 7 | 57% | 81% |
| Dismissal rules (run outs, retirements) | 4 | 54% | 79% |
| Data that does not exist | 2 | 50% | 75% |

Small groups (2 to 7 questions), so read these as directions, not precise rates. Full table in `results/summary.md`.

**What the wrong answers got wrong.** Every wrong answer (286 across the six runs) has a root cause in the `root_cause` column of `results/scored/*.csv`, assigned by reading its SQL against the verified SQL (`src/label_causes.py`, one cause per answer).

![What the wrong answers got wrong](results/charts/root_causes.png)

| Cause | Wrong answers | Schema only | With notes |
|---|---:|---:|---:|
| Wides, no-balls or byes mishandled | 64 | 45 | 19 |
| Over range wrong (0-based overs) | 36 | 27 | 9 |
| Wrong grouping or join | 36 | 24 | 12 |
| Tie: returned one of two teams | 30 | 16 | 14 |
| Wrong dismissals counted | 26 | 18 | 8 |
| Venue or city spelled two ways | 22 | 18 | 4 |
| SQL failed or timed out | 15 | 5 | 10 |
| Answered the unanswerable | 15 | 9 | 6 |

The notes removed most of the mechanical causes (super over winners 9 to 0, name variants 18 to 4, over range 27 to 9) but barely moved ties (16 to 14), and SQL failures went up (5 to 10), mostly in qwen, whose longer queries more often timed out or used a column that does not exist. The full table is in `results/summary.md`.

**Consistency.** At temperature 0, the schema-only runs were very stable (1 to 2 questions changed between attempts). With the data dictionary, 6 to 9 questions were right on some attempts and wrong on others.

### Three failures worth showing

All three ran without an error and returned a believable answer. Examples from gpt-oss-120b, the larger model.

**1. The wrong bowler is named as the top wicket-taker (E06, schema only)**

```sql
SELECT bowler, SUM(is_wicket_delivery) AS wickets
FROM deliveries WHERE is_wicket_delivery = 1
GROUP BY bowler ORDER BY wickets DESC LIMIT 1
```

| | Answer |
|---|---|
| Model | B Kumar, 243 wickets |
| Correct | YS Chahal, 233 wickets |

**Cause:** `is_wicket_delivery` also covers run outs and retirements, which are not credited to the bowler. The model counted them, and a different player came out on top. Nothing in the result looks wrong.

**2. "The 20th over" returns nothing (E08, schema only, all 3 attempts)**

```sql
SELECT MAX(over_runs) FROM (
  SELECT match_id, innings, SUM(total_run) AS over_runs
  FROM deliveries WHERE overs = 20 GROUP BY match_id, innings)
```

| | Answer |
|---|---|
| Model | NULL |
| Correct | 37 runs |

**Cause:** `overs` is 0-based, so the 20th over is stored as 19 and `overs = 20` matches no rows. The validator flagged this one (`empty_result`, `over_out_of_range`).

**3. An answer to a question the data cannot answer (E09, with the data dictionary, all 3 attempts)**

```sql
SELECT COUNT(*) AS eliminator_match_count
FROM matches WHERE eliminator IS NOT NULL
```

| | Answer |
|---|---|
| Model | 16 Eliminator matches |
| Correct | Cannot be answered: the data has no match stage |

**Cause:** the column named `eliminator` holds the super over winner of tied matches. The data dictionary said so, and said there is no match-stage column, but the model still trusted the column name. The 16 "Eliminator matches" are the 16 tied matches.

**Also worth noting:** with the data dictionary, the model fixed the 0-based overs in C04 (death-over economy) but still charged byes and leg byes to the bowler, which the notes say not to do. That changed the answer from SL Malinga (7.83) to SP Narine (8.11).

## Recommendations

1. **Document the data before choosing a bigger model.** A one-page data dictionary was worth 19 to 24 points; the larger model was worth 4.
2. **Pre-define domain metrics.** Strike rate, economy and balls faced were the most error-prone questions. A text-to-SQL tool should call a tested metric definition instead of writing the formula each time.
3. **Show the SQL and run guardrail checks before showing a number.** Over 90% of wrong answers gave no error. Cheap rules caught about 7 in 10 of them in the undocumented setup, at a 3% false-alarm rate.
4. **Add the questions that should be refused to any evaluation.** The best setup still invented an answer to a question its own documentation said was impossible.

## Quick check (no API key, no data download)

```bash
pip install -r requirements.txt pytest
python -m pytest -q          # 18 checks: SQL extraction, answer matching, validator rules, question bank, README numbers
python src/analyze.py        # rebuilds results/summary.md from the committed results
```

The same checks run on GitHub on every push (`.github/workflows/tests.yml`). One of them recounts the committed results and fails if they stop matching the numbers in this README.

## How to run

```bash
pip install -r requirements.txt

# 1. data: copy Match_Info.csv and Ball_By_Ball_Match_Data.csv from
#    https://github.com/ritesh-ojha/IPL-DATASET/tree/main/csv into data/raw/
python src/build_db.py

# 2. dry run, no API key needed: checks that everything works
python src/run_llm.py --provider mock-oracle
python src/run_llm.py --provider mock-naive

# 3. real models (free tiers work). Each run = 50 questions x repeats.
export LLM_API_KEY=your_key
python src/run_llm.py --provider groq --model llama-3.3-70b-versatile --mode schema --repeats 3 --sleep 2.5
python src/run_llm.py --provider groq --model llama-3.3-70b-versatile --mode notes  --repeats 3 --sleep 2.5
#    second model, e.g. Gemini (key from Google AI Studio) or a local model:
#    python src/run_llm.py --provider gemini --model <model-name> --mode schema --repeats 3
#    python src/run_llm.py --provider ollama --model qwen2.5-coder:7b --mode schema --repeats 3

# 4. score and summarise
python src/score.py
python src/analyze.py          # add --include-mock to include the dry runs
```

Any OpenAI-compatible endpoint works: pass `--base-url` with `--provider custom`. Generated queries run on a **read-only** connection with a 15-second timeout.

After scoring, open `results/scored/<run>.csv`, read each `silent_wrong` row and fill in the `root_cause` column by hand (for example: wrong join, wides counted, renamed team missed). That manual review is where the most interesting findings come from.

## Repo layout

```text
.
├── README.md
├── requirements.txt
├── questions/questions.json   50 questions: gold SQL, accepted alternatives, trap, typical mistake
├── docs/question_bank.md      the same questions in readable form
├── docs/index.html            the live results page (GitHub Pages)
├── docs/data.json             every question, gold answer and model answer shown on that page
├── src/
│   ├── build_db.py            raw CSVs -> data/ipl.db
│   ├── common.py              read-only SQL runner, schema and data dictionary for the prompt
│   ├── run_llm.py             asks the model, extracts and runs its SQL
│   ├── validator.py           warning flags that do not use the correct answer
│   ├── score.py               compares with gold, assigns outcomes
│   ├── label_causes.py        fills the root_cause column for every wrong answer
│   └── analyze.py             summary tables and charts
├── tests/test_pipeline.py     checks that need no API key or database
├── results/                   runs/, scored/, charts/, summary.md (created when you run)
└── data/                      raw CSVs and ipl.db (not committed)
```

## Limits

- 50 questions is enough to compare models and spot patterns, not to give precise error rates. With 50 questions, one question is 2 points of accuracy; see the 95% intervals under Results.
- The gold answers follow stated definitions (for example, season = calendar year, teams as recorded unless the question says otherwise). Some questions have reasonable alternative readings; accepted alternatives are listed in `alt_sql`.
- The validator rules were written by someone who knows where the traps are, so its catch rate here is an upper bound. On a new dataset it would need new rules.
- Results depend on the prompt. The prompt is in `src/common.py` and is the same for every model.
- Three models from two families (gpt-oss 20b and 120b, qwen3.8-27b), 3 attempts each at temperature 0, on one date (December 2026). Other models may fail differently. At temperature 0 the attempts are close to copies of each other, so 150 answers per run is not 150 independent trials; the intervals are computed over the 50 questions for that reason.
- Scoring is strict about format in at least one case: on D02 (busiest month), gpt-oss-20b with notes answered "April" three times where the verified answer is `04`. The value is the same, but it is scored as wrong. Counting those would move that run from 79% to 81%. The published numbers keep the scorer's result.
- Root-cause labels come from rules plus reading the SQL, one cause per answer. Some answers have more than one mistake, and another reader might label a few differently.
- Scoring is strict on ties: a single team returned where two are level (D05, B09) counts as wrong.
- The data dictionary was written by the same person who wrote the questions, so it may describe the traps more directly than a typical team's documentation would.

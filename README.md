# Can You Trust AI With Your Data? Auditing Text-to-SQL on 19 Seasons of IPL Data

**Question:** When a business user asks an AI model a data question in plain English, how often is the answer wrong, which kinds of questions fail, and can the wrong answers be caught before anyone acts on them?

**Approach:** 50 questions about IPL cricket (2008 to 2026), each with a hand-written SQL answer verified against the data. Each model gets the same questions, writes SQL, and its result is compared with the correct one. A separate validator, which never sees the correct answer, tries to flag the wrong ones.

> **Status: framework built and tested; model results pending.** Fill in the Results section from `results/summary.md` after running the models (see [How to run](#how-to-run)).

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

*To be filled in from `results/summary.md`. Suggested headline format:*

> I asked [model] 50 questions about IPL data. **X%** of its answers were wrong, and **Y%** of the wrong answers ran without any error. Adding a one-page data dictionary raised accuracy from **A%** to **B%**. A rule-based validator caught **C of D** silent errors.

| Run | Correct | Silent wrong | Answered the unanswerable | Validator caught |
|---|---:|---:|---:|---:|
| *model 1, schema only* | | | | |
| *model 1, with notes* | | | | |
| *model 2, schema only* | | | | |
| *model 2, with notes* | | | | |

![Accuracy by question type](results/charts/accuracy_by_category.png)

### Three failures worth showing

*Pick three silent errors from `results/scored/*.csv`. For each, show the question, the model's SQL, the wrong number next to the right one, and the cause in one line.*

## Recommendations

*Write these after the results. Typical candidates: ship a data dictionary with any text-to-SQL tool; show the generated SQL to the user; run validator checks before showing a number; route metric questions (strike rate, economy) to pre-defined metrics instead of free SQL.*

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
├── src/
│   ├── build_db.py            raw CSVs -> data/ipl.db
│   ├── common.py              read-only SQL runner, schema and data dictionary for the prompt
│   ├── run_llm.py             asks the model, extracts and runs its SQL
│   ├── validator.py           warning flags that do not use the correct answer
│   ├── score.py               compares with gold, assigns outcomes
│   └── analyze.py             summary tables and charts
├── results/                   runs/, scored/, charts/, summary.md (created when you run)
└── data/                      raw CSVs and ipl.db (not committed)
```

## Limits

- 50 questions is enough to compare models and spot patterns, not to give precise error rates. With 50 questions, one question is 2 points of accuracy.
- The gold answers follow stated definitions (for example, season = calendar year, teams as recorded unless the question says otherwise). Some questions have reasonable alternative readings; accepted alternatives are listed in `alt_sql`.
- The validator rules were written by someone who knows where the traps are, so its catch rate here is an upper bound. On a new dataset it would need new rules.
- Results depend on the prompt. The prompt is in `src/common.py` and is the same for every model.

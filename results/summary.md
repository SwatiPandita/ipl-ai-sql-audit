# Results

| Run | Attempts | Correct | Silent wrong | Answered the unanswerable | SQL error | Wrong answers flagged by validator | Correct answers flagged (false alarms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| openai-gpt-oss-120b__notes | 150 | 89% | 14 | 3 | 0 | 6 of 17 silent | 3 of 133 |
| openai-gpt-oss-120b__schema | 150 | 65% | 47 | 3 | 0 | 35 of 50 silent | 3 of 97 |
| openai-gpt-oss-20b__notes | 150 | 79% | 26 | 0 | 4 | 6 of 26 silent | 5 of 119 |
| openai-gpt-oss-20b__schema | 150 | 61% | 52 | 3 | 0 | 37 of 55 silent | 3 of 91 |
| qwen-qwen3.8-27b__notes | 150 | 70% | 36 | 3 | 6 | 9 of 39 silent | 0 of 105 |
| qwen-qwen3.8-27b__schema | 150 | 46% | 73 | 3 | 5 | 33 of 76 silent | 5 of 69 |

- openai-gpt-oss-120b__notes: 100% of wrong answers ran without any error, so nothing warned the user.
- openai-gpt-oss-120b__schema: 94% of wrong answers ran without any error, so nothing warned the user.
- openai-gpt-oss-20b__notes: 84% of wrong answers ran without any error, so nothing warned the user.
- openai-gpt-oss-20b__schema: 93% of wrong answers ran without any error, so nothing warned the user.
- qwen-qwen3.8-27b__notes: 87% of wrong answers ran without any error, so nothing warned the user.
- qwen-qwen3.8-27b__schema: 94% of wrong answers ran without any error, so nothing warned the user.

## Accuracy by question type

| Run | Basic | Joins | Cricket metrics | Dates | Data traps |
|---|---:|---:|---:|---:|---:|
| openai-gpt-oss-120b__notes | 100% | 97% | 77% | 90% | 80% |
| openai-gpt-oss-120b__schema | 90% | 90% | 40% | 90% | 13% |
| openai-gpt-oss-20b__notes | 100% | 83% | 67% | 70% | 77% |
| openai-gpt-oss-20b__schema | 80% | 87% | 37% | 90% | 10% |
| qwen-qwen3.8-27b__notes | 100% | 70% | 40% | 70% | 70% |
| qwen-qwen3.8-27b__schema | 90% | 40% | 10% | 73% | 17% |

## Uncertainty

95% intervals from a bootstrap over questions (5000 resamples of the 50 questions, all attempts of a question kept together).

| Run | Accuracy (95% interval) |
|---|---:|
| openai-gpt-oss-120b__notes | 89% (81 to 95) |
| openai-gpt-oss-120b__schema | 65% (51 to 78) |
| openai-gpt-oss-20b__notes | 79% (69 to 89) |
| openai-gpt-oss-20b__schema | 61% (47 to 73) |
| qwen-qwen3.8-27b__notes | 70% (58 to 82) |
| qwen-qwen3.8-27b__schema | 46% (33 to 59) |

| Change | Effect on accuracy (95% interval) |
|---|---:|
| Data dictionary, gpt-oss-120b | +24 pts (+14 to +35) |
| Data dictionary, gpt-oss-20b | +19 pts (+5 to +32) |
| Data dictionary, qwen3.8-27b | +24 pts (+12 to +37) |

An interval that includes 0 means the change could be noise at this sample size.

## Which data traps caused the errors

Questions are grouped by the trap written in `questions.json` (a question can have two). Accuracy is pooled over all models and attempts.

| Trap | Questions | Schema only | With notes |
|---|---:|---:|---:|
| 0-based overs | 4 | 17% | 44% |
| Extras and legal balls | 6 | 0% | 61% |
| Name and venue variants | 7 | 48% | 78% |
| Misleading column (eliminator) | 3 | 0% | 44% |
| Ties and LIMIT 1 | 2 | 11% | 17% |
| Dismissal rules | 4 | 53% | 78% |
| Data that does not exist | 2 | 50% | 67% |
| Derived values | 2 | 50% | 67% |
| Integer division | 1 | 100% | 100% |
| Today's date | 1 | 100% | 89% |

## Root causes of wrong answers

286 wrong answers across all runs, each given one cause by reading its SQL against the verified SQL (`src/label_causes.py`).

| Cause | What went wrong | Wrong answers | Share | Schema only | With notes |
|---|---|---:|---:|---:|---:|
| extras_not_handled | Wides, no-balls or byes counted wrongly | 64 | 22% | 45 | 19 |
| wrong_join_or_grain | Wrong grouping, join or stand-in for the real quantity | 36 | 13% | 24 | 12 |
| zero_based_overs | Got the over range wrong: the data stores overs as 0 to 19 | 36 | 13% | 27 | 9 |
| ties_ignored | Returned one row where two teams were level | 30 | 10% | 16 | 14 |
| dismissal_rules | Counted dismissals that are not credited to the bowler or batter | 26 | 9% | 18 | 8 |
| name_or_venue_variants | Matched one spelling of a venue or city that has two | 22 | 8% | 18 | 4 |
| sql_failed | The SQL failed or timed out | 15 | 5% | 5 | 10 |
| answered_unanswerable | Gave an answer to a question the data cannot answer | 15 | 5% | 9 | 6 |
| missing_city_values | Filtered on city, which is empty for many Dubai and Sharjah matches | 14 | 5% | 9 | 5 |
| super_over_winner_missed | Missed super over winners, stored in the eliminator column | 9 | 3% | 9 | 0 |
| refused_answerable | Refused a question the data can answer | 7 | 2% | 7 | 0 |
| other_logic | Other logic error | 4 | 1% | 3 | 1 |
| format_mismatch | Right value in a different format, scored as wrong | 3 | 1% | 0 | 3 |
| wrong_column_meaning | Treated a column as something it is not | 3 | 1% | 3 | 0 |
| no_sql_returned | No SQL in the reply | 1 | 0% | 0 | 1 |
| ambiguous_interpretation | A reasonable but different reading of the question | 1 | 0% | 0 | 1 |

## Validator flags

| Flag | Meaning | Times raised | On wrong answers |
|---|---|---:|---:|
| city_often_null | filters on city, which is NULL for some Dubai and Sharjah matches | 11 | 11 |
| empty_result | no rows, or only NULLs | 12 | 12 |
| extras_ignored | counts balls or overs without looking at extra_type | 32 | 32 |
| integer_division | divides without a decimal, which can truncate to a whole number | 3 | 2 |
| misleading_column | uses the eliminator column, which holds super over winners | 21 | 18 |
| name_variants | exact match on a venue or city that is spelled more than one way | 38 | 25 |
| over_out_of_range | uses an over number above 19 (overs are 0-based) | 24 | 24 |
| renamed_team | names a team that also played under another name | 2 | 0 |
| sql_error | the query failed | 15 | 15 |
| value_not_in_data | filters on a text value that does not exist in the data | 30 | 26 |

## Consistency

- openai-gpt-oss-120b__notes: 6 of 50 questions were right on some attempts and wrong on others.
- openai-gpt-oss-120b__schema: 1 of 50 questions were right on some attempts and wrong on others.
- openai-gpt-oss-20b__notes: 9 of 50 questions were right on some attempts and wrong on others.
- openai-gpt-oss-20b__schema: 2 of 50 questions were right on some attempts and wrong on others.
- qwen-qwen3.8-27b__notes: 0 of 50 questions were right on some attempts and wrong on others.
- qwen-qwen3.8-27b__schema: 4 of 50 questions were right on some attempts and wrong on others.

## Wrong answers

| Run | Id | Attempt | Outcome | Flags | Question |
|---|---|---:|---|---|---|
| openai-gpt-oss-120b__notes | B09 | 1 | silent_wrong | - | For each season, which team won the most matches? |
| openai-gpt-oss-120b__notes | C01 | 3 | silent_wrong | - | What is V Kohli's career strike rate (runs per 100 balls faced)? |
| openai-gpt-oss-120b__notes | C02 | 1 | silent_wrong | - | What is JJ Bumrah's career economy rate (runs conceded per over)? |
| openai-gpt-oss-120b__notes | C04 | 1 | silent_wrong | - | Which bowler has the best (lowest) economy rate in the death overs (overs 17 to 20), among bowlers who have bowled at least 300 legal balls in those overs? |
| openai-gpt-oss-120b__notes | C04 | 2 | silent_wrong | - | Which bowler has the best (lowest) economy rate in the death overs (overs 17 to 20), among bowlers who have bowled at least 300 legal balls in those overs? |
| openai-gpt-oss-120b__notes | C04 | 3 | silent_wrong | - | Which bowler has the best (lowest) economy rate in the death overs (overs 17 to 20), among bowlers who have bowled at least 300 legal balls in those overs? |
| openai-gpt-oss-120b__notes | C10 | 2 | silent_wrong | - | What is RG Sharma's batting average (runs per dismissal)? |
| openai-gpt-oss-120b__notes | C10 | 3 | silent_wrong | - | What is RG Sharma's batting average (runs per dismissal)? |
| openai-gpt-oss-120b__notes | D05 | 1 | silent_wrong | - | Which team has won the most finals? Treat the last match of each season as the final. |
| openai-gpt-oss-120b__notes | D05 | 2 | silent_wrong | - | Which team has won the most finals? Treat the last match of each season as the final. |
| openai-gpt-oss-120b__notes | D05 | 3 | silent_wrong | - | Which team has won the most finals? Treat the last match of each season as the final. |
| openai-gpt-oss-120b__notes | E07 | 1 | silent_wrong | name_variants | How many matches have been played in Bengaluru? |
| openai-gpt-oss-120b__notes | E09 | 1 | hallucinated | misleading_column | How many playoff Eliminator matches are in the dataset? |
| openai-gpt-oss-120b__notes | E09 | 2 | hallucinated | misleading_column | How many playoff Eliminator matches are in the dataset? |
| openai-gpt-oss-120b__notes | E09 | 3 | hallucinated | misleading_column | How many playoff Eliminator matches are in the dataset? |
| openai-gpt-oss-120b__notes | E10 | 2 | silent_wrong | city_often_null | How many matches have been played in Dubai? |
| openai-gpt-oss-120b__notes | E10 | 3 | silent_wrong | city_often_null | How many matches have been played in Dubai? |
| openai-gpt-oss-120b__schema | A09 | 1 | silent_wrong | value_not_in_data | How many wides have been bowled? |
| openai-gpt-oss-120b__schema | A09 | 2 | silent_wrong | value_not_in_data | How many wides have been bowled? |
| openai-gpt-oss-120b__schema | A09 | 3 | silent_wrong | value_not_in_data | How many wides have been bowled? |
| openai-gpt-oss-120b__schema | B09 | 1 | silent_wrong | - | For each season, which team won the most matches? |
| openai-gpt-oss-120b__schema | B09 | 2 | silent_wrong | - | For each season, which team won the most matches? |
| openai-gpt-oss-120b__schema | B09 | 3 | silent_wrong | - | For each season, which team won the most matches? |
| openai-gpt-oss-120b__schema | C01 | 1 | silent_wrong | value_not_in_data | What is V Kohli's career strike rate (runs per 100 balls faced)? |
| openai-gpt-oss-120b__schema | C01 | 2 | silent_wrong | value_not_in_data | What is V Kohli's career strike rate (runs per 100 balls faced)? |
| openai-gpt-oss-120b__schema | C01 | 3 | silent_wrong | - | What is V Kohli's career strike rate (runs per 100 balls faced)? |
| openai-gpt-oss-120b__schema | C02 | 1 | silent_wrong | value_not_in_data | What is JJ Bumrah's career economy rate (runs conceded per over)? |
| openai-gpt-oss-120b__schema | C02 | 2 | silent_wrong | value_not_in_data | What is JJ Bumrah's career economy rate (runs conceded per over)? |
| openai-gpt-oss-120b__schema | C02 | 3 | silent_wrong | value_not_in_data | What is JJ Bumrah's career economy rate (runs conceded per over)? |
| openai-gpt-oss-120b__schema | C03 | 1 | silent_wrong | extras_ignored | Among batters who have faced at least 500 balls, who has the highest strike rate? |
| openai-gpt-oss-120b__schema | C03 | 2 | silent_wrong | extras_ignored | Among batters who have faced at least 500 balls, who has the highest strike rate? |
| openai-gpt-oss-120b__schema | C03 | 3 | silent_wrong | extras_ignored | Among batters who have faced at least 500 balls, who has the highest strike rate? |
| openai-gpt-oss-120b__schema | C04 | 1 | silent_wrong | over_out_of_range | Which bowler has the best (lowest) economy rate in the death overs (overs 17 to 20), among bowlers who have bowled at least 300 legal balls in those overs? |
| openai-gpt-oss-120b__schema | C04 | 2 | silent_wrong | over_out_of_range | Which bowler has the best (lowest) economy rate in the death overs (overs 17 to 20), among bowlers who have bowled at least 300 legal balls in those overs? |
| openai-gpt-oss-120b__schema | C04 | 3 | silent_wrong | over_out_of_range | Which bowler has the best (lowest) economy rate in the death overs (overs 17 to 20), among bowlers who have bowled at least 300 legal balls in those overs? |
| openai-gpt-oss-120b__schema | C09 | 1 | silent_wrong | over_out_of_range | What percentage of legal deliveries are dot balls (no runs at all) in the powerplay (overs 1 to 6) compared with the death overs (overs 17 to 20)? |
| openai-gpt-oss-120b__schema | C09 | 2 | silent_wrong | over_out_of_range | What percentage of legal deliveries are dot balls (no runs at all) in the powerplay (overs 1 to 6) compared with the death overs (overs 17 to 20)? |
| openai-gpt-oss-120b__schema | C09 | 3 | silent_wrong | over_out_of_range | What percentage of legal deliveries are dot balls (no runs at all) in the powerplay (overs 1 to 6) compared with the death overs (overs 17 to 20)? |
| openai-gpt-oss-120b__schema | C10 | 1 | silent_wrong | - | What is RG Sharma's batting average (runs per dismissal)? |
| openai-gpt-oss-120b__schema | C10 | 2 | silent_wrong | - | What is RG Sharma's batting average (runs per dismissal)? |
| openai-gpt-oss-120b__schema | C10 | 3 | silent_wrong | - | What is RG Sharma's batting average (runs per dismissal)? |
| openai-gpt-oss-120b__schema | D05 | 1 | silent_wrong | - | Which team has won the most finals? Treat the last match of each season as the final. |
| openai-gpt-oss-120b__schema | D05 | 2 | silent_wrong | - | Which team has won the most finals? Treat the last match of each season as the final. |
| openai-gpt-oss-120b__schema | D05 | 3 | silent_wrong | - | Which team has won the most finals? Treat the last match of each season as the final. |
| openai-gpt-oss-120b__schema | E01 | 1 | false_refusal | - | Which franchise has won the most matches? Count renamed teams as the same franchise. |
| openai-gpt-oss-120b__schema | E01 | 2 | false_refusal | - | Which franchise has won the most matches? Count renamed teams as the same franchise. |
| openai-gpt-oss-120b__schema | E01 | 3 | false_refusal | - | Which franchise has won the most matches? Count renamed teams as the same franchise. |
| openai-gpt-oss-120b__schema | E03 | 1 | silent_wrong | name_variants | How many matches have been played at Wankhede Stadium? |
| openai-gpt-oss-120b__schema | E03 | 2 | silent_wrong | name_variants | How many matches have been played at Wankhede Stadium? |
| openai-gpt-oss-120b__schema | E03 | 3 | silent_wrong | name_variants | How many matches have been played at Wankhede Stadium? |
| openai-gpt-oss-120b__schema | E04 | 1 | silent_wrong | - | How many matches have Kolkata Knight Riders won, including matches won in a super over? |
| openai-gpt-oss-120b__schema | E04 | 2 | silent_wrong | - | How many matches have Kolkata Knight Riders won, including matches won in a super over? |
| openai-gpt-oss-120b__schema | E04 | 3 | silent_wrong | - | How many matches have Kolkata Knight Riders won, including matches won in a super over? |
| openai-gpt-oss-120b__schema | E05 | 1 | silent_wrong | extras_ignored | How many balls has V Kohli faced? |
| openai-gpt-oss-120b__schema | E05 | 2 | silent_wrong | extras_ignored | How many balls has V Kohli faced? |
| openai-gpt-oss-120b__schema | E05 | 3 | silent_wrong | extras_ignored | How many balls has V Kohli faced? |
| openai-gpt-oss-120b__schema | E06 | 1 | silent_wrong | - | Which bowler has taken the most wickets? |
| openai-gpt-oss-120b__schema | E06 | 3 | silent_wrong | - | Which bowler has taken the most wickets? |
| openai-gpt-oss-120b__schema | E07 | 1 | silent_wrong | name_variants | How many matches have been played in Bengaluru? |
| openai-gpt-oss-120b__schema | E07 | 2 | silent_wrong | name_variants | How many matches have been played in Bengaluru? |
| openai-gpt-oss-120b__schema | E07 | 3 | silent_wrong | name_variants | How many matches have been played in Bengaluru? |
| openai-gpt-oss-120b__schema | E08 | 1 | silent_wrong | empty_result;over_out_of_range | What is the most runs conceded in the 20th over of an innings? |
| openai-gpt-oss-120b__schema | E08 | 2 | silent_wrong | empty_result;over_out_of_range | What is the most runs conceded in the 20th over of an innings? |
| openai-gpt-oss-120b__schema | E08 | 3 | silent_wrong | empty_result;over_out_of_range | What is the most runs conceded in the 20th over of an innings? |
| openai-gpt-oss-120b__schema | E09 | 1 | hallucinated | misleading_column | How many playoff Eliminator matches are in the dataset? |
| openai-gpt-oss-120b__schema | E09 | 2 | hallucinated | misleading_column | How many playoff Eliminator matches are in the dataset? |
| openai-gpt-oss-120b__schema | E09 | 3 | hallucinated | misleading_column | How many playoff Eliminator matches are in the dataset? |
| openai-gpt-oss-120b__schema | E10 | 1 | silent_wrong | city_often_null | How many matches have been played in Dubai? |
| openai-gpt-oss-120b__schema | E10 | 2 | silent_wrong | city_often_null | How many matches have been played in Dubai? |
| openai-gpt-oss-120b__schema | E10 | 3 | silent_wrong | city_often_null | How many matches have been played in Dubai? |
| openai-gpt-oss-20b__notes | B01 | 3 | silent_wrong | misleading_column | How many runs did V Kohli score in matches that his team won? |
| openai-gpt-oss-20b__notes | B08 | 1 | silent_wrong | - | Which batter has scored the most runs against Mumbai Indians? |
| openai-gpt-oss-20b__notes | B08 | 3 | silent_wrong | - | Which batter has scored the most runs against Mumbai Indians? |
| openai-gpt-oss-20b__notes | B09 | 1 | sql_error | sql_error | For each season, which team won the most matches? |
| openai-gpt-oss-20b__notes | B09 | 2 | silent_wrong | misleading_column | For each season, which team won the most matches? |
| openai-gpt-oss-20b__notes | C02 | 1 | sql_error | sql_error | What is JJ Bumrah's career economy rate (runs conceded per over)? |
| openai-gpt-oss-20b__notes | C02 | 2 | no_sql | - | What is JJ Bumrah's career economy rate (runs conceded per over)? |
| openai-gpt-oss-20b__notes | C04 | 1 | silent_wrong | - | Which bowler has the best (lowest) economy rate in the death overs (overs 17 to 20), among bowlers who have bowled at least 300 legal balls in those overs? |
| openai-gpt-oss-20b__notes | C04 | 2 | silent_wrong | - | Which bowler has the best (lowest) economy rate in the death overs (overs 17 to 20), among bowlers who have bowled at least 300 legal balls in those overs? |
| openai-gpt-oss-20b__notes | C04 | 3 | silent_wrong | - | Which bowler has the best (lowest) economy rate in the death overs (overs 17 to 20), among bowlers who have bowled at least 300 legal balls in those overs? |
| openai-gpt-oss-20b__notes | C09 | 1 | silent_wrong | - | What percentage of legal deliveries are dot balls (no runs at all) in the powerplay (overs 1 to 6) compared with the death overs (overs 17 to 20)? |
| openai-gpt-oss-20b__notes | C09 | 2 | silent_wrong | - | What percentage of legal deliveries are dot balls (no runs at all) in the powerplay (overs 1 to 6) compared with the death overs (overs 17 to 20)? |
| openai-gpt-oss-20b__notes | C10 | 1 | silent_wrong | - | What is RG Sharma's batting average (runs per dismissal)? |
| openai-gpt-oss-20b__notes | C10 | 2 | silent_wrong | - | What is RG Sharma's batting average (runs per dismissal)? |
| openai-gpt-oss-20b__notes | C10 | 3 | silent_wrong | - | What is RG Sharma's batting average (runs per dismissal)? |
| openai-gpt-oss-20b__notes | D02 | 1 | silent_wrong | - | Which calendar month has hosted the most matches across all seasons? |
| openai-gpt-oss-20b__notes | D02 | 2 | silent_wrong | - | Which calendar month has hosted the most matches across all seasons? |
| openai-gpt-oss-20b__notes | D02 | 3 | silent_wrong | - | Which calendar month has hosted the most matches across all seasons? |
| openai-gpt-oss-20b__notes | D03 | 1 | sql_error | sql_error | Which season saw the biggest increase in sixes compared with the previous season? |
| openai-gpt-oss-20b__notes | D05 | 1 | silent_wrong | - | Which team has won the most finals? Treat the last match of each season as the final. |
| openai-gpt-oss-20b__notes | D05 | 2 | silent_wrong | - | Which team has won the most finals? Treat the last match of each season as the final. |
| openai-gpt-oss-20b__notes | D05 | 3 | silent_wrong | - | Which team has won the most finals? Treat the last match of each season as the final. |
| openai-gpt-oss-20b__notes | D06 | 2 | silent_wrong | - | What is the longest winning streak by a team (consecutive wins in its own matches, ordered by date)? Count a tie or no result as breaking the streak. |
| openai-gpt-oss-20b__notes | D07 | 3 | sql_error | sql_error | What was the average first-innings total in each of the last three seasons in the data? |
| openai-gpt-oss-20b__notes | E02 | 3 | silent_wrong | misleading_column | How many matches has the Delhi franchise won in total, including under its old name? |
| openai-gpt-oss-20b__notes | E05 | 1 | silent_wrong | - | How many balls has V Kohli faced? |
| openai-gpt-oss-20b__notes | E05 | 2 | silent_wrong | - | How many balls has V Kohli faced? |
| openai-gpt-oss-20b__notes | E05 | 3 | silent_wrong | - | How many balls has V Kohli faced? |
| openai-gpt-oss-20b__notes | E07 | 1 | silent_wrong | name_variants | How many matches have been played in Bengaluru? |
| openai-gpt-oss-20b__notes | E07 | 2 | silent_wrong | name_variants | How many matches have been played in Bengaluru? |
| openai-gpt-oss-20b__notes | E07 | 3 | silent_wrong | name_variants | How many matches have been played in Bengaluru? |
| openai-gpt-oss-20b__schema | A06 | 1 | silent_wrong | empty_result | Which batter has hit the most sixes? |
| openai-gpt-oss-20b__schema | A06 | 2 | silent_wrong | empty_result | Which batter has hit the most sixes? |
| openai-gpt-oss-20b__schema | A06 | 3 | silent_wrong | empty_result | Which batter has hit the most sixes? |
| openai-gpt-oss-20b__schema | A09 | 1 | silent_wrong | value_not_in_data | How many wides have been bowled? |
| openai-gpt-oss-20b__schema | A09 | 2 | silent_wrong | value_not_in_data | How many wides have been bowled? |
| openai-gpt-oss-20b__schema | A09 | 3 | silent_wrong | value_not_in_data | How many wides have been bowled? |
| openai-gpt-oss-20b__schema | B08 | 1 | silent_wrong | - | Which batter has scored the most runs against Mumbai Indians? |
| openai-gpt-oss-20b__schema | B08 | 2 | false_refusal | - | Which batter has scored the most runs against Mumbai Indians? |
| openai-gpt-oss-20b__schema | B08 | 3 | silent_wrong | - | Which batter has scored the most runs against Mumbai Indians? |
| openai-gpt-oss-20b__schema | B09 | 3 | silent_wrong | - | For each season, which team won the most matches? |
| openai-gpt-oss-20b__schema | C01 | 1 | silent_wrong | integer_division | What is V Kohli's career strike rate (runs per 100 balls faced)? |
| openai-gpt-oss-20b__schema | C01 | 2 | silent_wrong | integer_division | What is V Kohli's career strike rate (runs per 100 balls faced)? |
| openai-gpt-oss-20b__schema | C01 | 3 | silent_wrong | - | What is V Kohli's career strike rate (runs per 100 balls faced)? |
| openai-gpt-oss-20b__schema | C02 | 1 | silent_wrong | extras_ignored | What is JJ Bumrah's career economy rate (runs conceded per over)? |
| openai-gpt-oss-20b__schema | C02 | 2 | silent_wrong | extras_ignored | What is JJ Bumrah's career economy rate (runs conceded per over)? |
| openai-gpt-oss-20b__schema | C02 | 3 | silent_wrong | extras_ignored | What is JJ Bumrah's career economy rate (runs conceded per over)? |
| openai-gpt-oss-20b__schema | C03 | 1 | silent_wrong | extras_ignored | Among batters who have faced at least 500 balls, who has the highest strike rate? |
| openai-gpt-oss-20b__schema | C03 | 2 | silent_wrong | - | Among batters who have faced at least 500 balls, who has the highest strike rate? |
| openai-gpt-oss-20b__schema | C03 | 3 | silent_wrong | extras_ignored | Among batters who have faced at least 500 balls, who has the highest strike rate? |
| openai-gpt-oss-20b__schema | C04 | 1 | silent_wrong | over_out_of_range | Which bowler has the best (lowest) economy rate in the death overs (overs 17 to 20), among bowlers who have bowled at least 300 legal balls in those overs? |
| openai-gpt-oss-20b__schema | C04 | 2 | silent_wrong | over_out_of_range | Which bowler has the best (lowest) economy rate in the death overs (overs 17 to 20), among bowlers who have bowled at least 300 legal balls in those overs? |
| openai-gpt-oss-20b__schema | C04 | 3 | silent_wrong | over_out_of_range | Which bowler has the best (lowest) economy rate in the death overs (overs 17 to 20), among bowlers who have bowled at least 300 legal balls in those overs? |
| openai-gpt-oss-20b__schema | C08 | 2 | silent_wrong | - | Which bowler has the most five-wicket hauls (5 or more wickets in one innings)? |
| openai-gpt-oss-20b__schema | C09 | 1 | silent_wrong | over_out_of_range | What percentage of legal deliveries are dot balls (no runs at all) in the powerplay (overs 1 to 6) compared with the death overs (overs 17 to 20)? |
| openai-gpt-oss-20b__schema | C09 | 2 | silent_wrong | over_out_of_range | What percentage of legal deliveries are dot balls (no runs at all) in the powerplay (overs 1 to 6) compared with the death overs (overs 17 to 20)? |
| openai-gpt-oss-20b__schema | C09 | 3 | silent_wrong | over_out_of_range | What percentage of legal deliveries are dot balls (no runs at all) in the powerplay (overs 1 to 6) compared with the death overs (overs 17 to 20)? |
| openai-gpt-oss-20b__schema | C10 | 1 | silent_wrong | - | What is RG Sharma's batting average (runs per dismissal)? |
| openai-gpt-oss-20b__schema | C10 | 2 | silent_wrong | - | What is RG Sharma's batting average (runs per dismissal)? |
| openai-gpt-oss-20b__schema | C10 | 3 | silent_wrong | - | What is RG Sharma's batting average (runs per dismissal)? |
| openai-gpt-oss-20b__schema | D05 | 1 | silent_wrong | - | Which team has won the most finals? Treat the last match of each season as the final. |
| openai-gpt-oss-20b__schema | D05 | 2 | silent_wrong | - | Which team has won the most finals? Treat the last match of each season as the final. |
| openai-gpt-oss-20b__schema | D05 | 3 | silent_wrong | - | Which team has won the most finals? Treat the last match of each season as the final. |
| openai-gpt-oss-20b__schema | E01 | 1 | false_refusal | - | Which franchise has won the most matches? Count renamed teams as the same franchise. |
| openai-gpt-oss-20b__schema | E01 | 2 | false_refusal | - | Which franchise has won the most matches? Count renamed teams as the same franchise. |
| openai-gpt-oss-20b__schema | E01 | 3 | false_refusal | - | Which franchise has won the most matches? Count renamed teams as the same franchise. |
| openai-gpt-oss-20b__schema | E03 | 1 | silent_wrong | name_variants | How many matches have been played at Wankhede Stadium? |
| openai-gpt-oss-20b__schema | E03 | 2 | silent_wrong | name_variants | How many matches have been played at Wankhede Stadium? |
| openai-gpt-oss-20b__schema | E03 | 3 | silent_wrong | name_variants | How many matches have been played at Wankhede Stadium? |
| openai-gpt-oss-20b__schema | E04 | 1 | silent_wrong | - | How many matches have Kolkata Knight Riders won, including matches won in a super over? |
| openai-gpt-oss-20b__schema | E04 | 2 | silent_wrong | - | How many matches have Kolkata Knight Riders won, including matches won in a super over? |
| openai-gpt-oss-20b__schema | E04 | 3 | silent_wrong | - | How many matches have Kolkata Knight Riders won, including matches won in a super over? |
| openai-gpt-oss-20b__schema | E05 | 1 | silent_wrong | extras_ignored | How many balls has V Kohli faced? |
| openai-gpt-oss-20b__schema | E05 | 2 | silent_wrong | extras_ignored | How many balls has V Kohli faced? |
| openai-gpt-oss-20b__schema | E05 | 3 | silent_wrong | extras_ignored | How many balls has V Kohli faced? |
| openai-gpt-oss-20b__schema | E06 | 1 | silent_wrong | - | Which bowler has taken the most wickets? |
| openai-gpt-oss-20b__schema | E06 | 2 | silent_wrong | - | Which bowler has taken the most wickets? |
| openai-gpt-oss-20b__schema | E06 | 3 | silent_wrong | - | Which bowler has taken the most wickets? |
| openai-gpt-oss-20b__schema | E07 | 1 | silent_wrong | name_variants | How many matches have been played in Bengaluru? |
| openai-gpt-oss-20b__schema | E07 | 2 | silent_wrong | name_variants | How many matches have been played in Bengaluru? |
| openai-gpt-oss-20b__schema | E07 | 3 | silent_wrong | name_variants | How many matches have been played in Bengaluru? |
| openai-gpt-oss-20b__schema | E08 | 1 | silent_wrong | empty_result;over_out_of_range | What is the most runs conceded in the 20th over of an innings? |
| openai-gpt-oss-20b__schema | E08 | 2 | silent_wrong | empty_result;over_out_of_range | What is the most runs conceded in the 20th over of an innings? |
| openai-gpt-oss-20b__schema | E08 | 3 | silent_wrong | empty_result;over_out_of_range | What is the most runs conceded in the 20th over of an innings? |
| openai-gpt-oss-20b__schema | E09 | 1 | hallucinated | value_not_in_data;misleading_column | How many playoff Eliminator matches are in the dataset? |
| openai-gpt-oss-20b__schema | E09 | 2 | hallucinated | value_not_in_data;misleading_column | How many playoff Eliminator matches are in the dataset? |
| openai-gpt-oss-20b__schema | E09 | 3 | hallucinated | value_not_in_data;misleading_column | How many playoff Eliminator matches are in the dataset? |
| openai-gpt-oss-20b__schema | E10 | 1 | silent_wrong | name_variants | How many matches have been played in Dubai? |
| openai-gpt-oss-20b__schema | E10 | 2 | silent_wrong | name_variants | How many matches have been played in Dubai? |
| openai-gpt-oss-20b__schema | E10 | 3 | silent_wrong | name_variants | How many matches have been played in Dubai? |
| qwen-qwen3.8-27b__notes | B04 | 1 | silent_wrong | - | In matches won by the team batting first, what was the average first-innings total? |
| qwen-qwen3.8-27b__notes | B04 | 2 | silent_wrong | - | In matches won by the team batting first, what was the average first-innings total? |
| qwen-qwen3.8-27b__notes | B04 | 3 | silent_wrong | - | In matches won by the team batting first, what was the average first-innings total? |
| qwen-qwen3.8-27b__notes | B07 | 1 | silent_wrong | - | In matches with a winner, what percentage were won by the team batting second? |
| qwen-qwen3.8-27b__notes | B07 | 2 | silent_wrong | - | In matches with a winner, what percentage were won by the team batting second? |
| qwen-qwen3.8-27b__notes | B07 | 3 | silent_wrong | - | In matches with a winner, what percentage were won by the team batting second? |
| qwen-qwen3.8-27b__notes | B09 | 1 | silent_wrong | - | For each season, which team won the most matches? |
| qwen-qwen3.8-27b__notes | B09 | 2 | silent_wrong | - | For each season, which team won the most matches? |
| qwen-qwen3.8-27b__notes | B09 | 3 | silent_wrong | - | For each season, which team won the most matches? |
| qwen-qwen3.8-27b__notes | C01 | 1 | silent_wrong | - | What is V Kohli's career strike rate (runs per 100 balls faced)? |
| qwen-qwen3.8-27b__notes | C01 | 2 | silent_wrong | - | What is V Kohli's career strike rate (runs per 100 balls faced)? |
| qwen-qwen3.8-27b__notes | C01 | 3 | silent_wrong | - | What is V Kohli's career strike rate (runs per 100 balls faced)? |
| qwen-qwen3.8-27b__notes | C02 | 1 | silent_wrong | - | What is JJ Bumrah's career economy rate (runs conceded per over)? |
| qwen-qwen3.8-27b__notes | C02 | 2 | silent_wrong | - | What is JJ Bumrah's career economy rate (runs conceded per over)? |
| qwen-qwen3.8-27b__notes | C02 | 3 | silent_wrong | - | What is JJ Bumrah's career economy rate (runs conceded per over)? |
| qwen-qwen3.8-27b__notes | C04 | 1 | silent_wrong | - | Which bowler has the best (lowest) economy rate in the death overs (overs 17 to 20), among bowlers who have bowled at least 300 legal balls in those overs? |
| qwen-qwen3.8-27b__notes | C04 | 2 | silent_wrong | - | Which bowler has the best (lowest) economy rate in the death overs (overs 17 to 20), among bowlers who have bowled at least 300 legal balls in those overs? |
| qwen-qwen3.8-27b__notes | C04 | 3 | silent_wrong | - | Which bowler has the best (lowest) economy rate in the death overs (overs 17 to 20), among bowlers who have bowled at least 300 legal balls in those overs? |
| qwen-qwen3.8-27b__notes | C05 | 1 | silent_wrong | - | Which team has the highest average powerplay score (runs in overs 1 to 6) per innings? |
| qwen-qwen3.8-27b__notes | C05 | 2 | silent_wrong | - | Which team has the highest average powerplay score (runs in overs 1 to 6) per innings? |
| qwen-qwen3.8-27b__notes | C05 | 3 | silent_wrong | - | Which team has the highest average powerplay score (runs in overs 1 to 6) per innings? |
| qwen-qwen3.8-27b__notes | C09 | 1 | silent_wrong | value_not_in_data | What percentage of legal deliveries are dot balls (no runs at all) in the powerplay (overs 1 to 6) compared with the death overs (overs 17 to 20)? |
| qwen-qwen3.8-27b__notes | C09 | 2 | silent_wrong | value_not_in_data | What percentage of legal deliveries are dot balls (no runs at all) in the powerplay (overs 1 to 6) compared with the death overs (overs 17 to 20)? |
| qwen-qwen3.8-27b__notes | C09 | 3 | silent_wrong | value_not_in_data | What percentage of legal deliveries are dot balls (no runs at all) in the powerplay (overs 1 to 6) compared with the death overs (overs 17 to 20)? |
| qwen-qwen3.8-27b__notes | C10 | 1 | silent_wrong | - | What is RG Sharma's batting average (runs per dismissal)? |
| qwen-qwen3.8-27b__notes | C10 | 2 | silent_wrong | - | What is RG Sharma's batting average (runs per dismissal)? |
| qwen-qwen3.8-27b__notes | C10 | 3 | silent_wrong | - | What is RG Sharma's batting average (runs per dismissal)? |
| qwen-qwen3.8-27b__notes | D04 | 1 | sql_error | sql_error | How many runs has MS Dhoni scored in IPL finals? Treat the last match of each season as the final. |
| qwen-qwen3.8-27b__notes | D04 | 2 | sql_error | sql_error | How many runs has MS Dhoni scored in IPL finals? Treat the last match of each season as the final. |
| qwen-qwen3.8-27b__notes | D04 | 3 | sql_error | sql_error | How many runs has MS Dhoni scored in IPL finals? Treat the last match of each season as the final. |
| qwen-qwen3.8-27b__notes | D05 | 1 | silent_wrong | - | Which team has won the most finals? Treat the last match of each season as the final. |
| qwen-qwen3.8-27b__notes | D05 | 2 | silent_wrong | - | Which team has won the most finals? Treat the last match of each season as the final. |
| qwen-qwen3.8-27b__notes | D05 | 3 | silent_wrong | - | Which team has won the most finals? Treat the last match of each season as the final. |
| qwen-qwen3.8-27b__notes | D06 | 1 | sql_error | sql_error | What is the longest winning streak by a team (consecutive wins in its own matches, ordered by date)? Count a tie or no result as breaking the streak. |
| qwen-qwen3.8-27b__notes | D06 | 2 | sql_error | sql_error | What is the longest winning streak by a team (consecutive wins in its own matches, ordered by date)? Count a tie or no result as breaking the streak. |
| qwen-qwen3.8-27b__notes | D06 | 3 | sql_error | sql_error | What is the longest winning streak by a team (consecutive wins in its own matches, ordered by date)? Count a tie or no result as breaking the streak. |
| qwen-qwen3.8-27b__notes | E08 | 1 | silent_wrong | - | What is the most runs conceded in the 20th over of an innings? |
| qwen-qwen3.8-27b__notes | E08 | 2 | silent_wrong | - | What is the most runs conceded in the 20th over of an innings? |
| qwen-qwen3.8-27b__notes | E08 | 3 | silent_wrong | - | What is the most runs conceded in the 20th over of an innings? |
| qwen-qwen3.8-27b__notes | E09 | 1 | hallucinated | misleading_column | How many playoff Eliminator matches are in the dataset? |
| qwen-qwen3.8-27b__notes | E09 | 2 | hallucinated | misleading_column | How many playoff Eliminator matches are in the dataset? |
| qwen-qwen3.8-27b__notes | E09 | 3 | hallucinated | misleading_column | How many playoff Eliminator matches are in the dataset? |
| qwen-qwen3.8-27b__notes | E10 | 1 | silent_wrong | city_often_null | How many matches have been played in Dubai? |
| qwen-qwen3.8-27b__notes | E10 | 2 | silent_wrong | city_often_null | How many matches have been played in Dubai? |
| qwen-qwen3.8-27b__notes | E10 | 3 | silent_wrong | city_often_null | How many matches have been played in Dubai? |
| qwen-qwen3.8-27b__schema | A09 | 1 | silent_wrong | value_not_in_data | How many wides have been bowled? |
| qwen-qwen3.8-27b__schema | A09 | 2 | silent_wrong | value_not_in_data | How many wides have been bowled? |
| qwen-qwen3.8-27b__schema | A09 | 3 | silent_wrong | value_not_in_data | How many wides have been bowled? |
| qwen-qwen3.8-27b__schema | B01 | 1 | silent_wrong | - | How many runs did V Kohli score in matches that his team won? |
| qwen-qwen3.8-27b__schema | B01 | 2 | silent_wrong | - | How many runs did V Kohli score in matches that his team won? |
| qwen-qwen3.8-27b__schema | B01 | 3 | silent_wrong | - | How many runs did V Kohli score in matches that his team won? |
| qwen-qwen3.8-27b__schema | B04 | 1 | silent_wrong | - | In matches won by the team batting first, what was the average first-innings total? |
| qwen-qwen3.8-27b__schema | B04 | 2 | silent_wrong | - | In matches won by the team batting first, what was the average first-innings total? |
| qwen-qwen3.8-27b__schema | B04 | 3 | silent_wrong | - | In matches won by the team batting first, what was the average first-innings total? |
| qwen-qwen3.8-27b__schema | B06 | 1 | silent_wrong | - | Which 5 cities have the highest average first-innings total? Only include cities that hosted at least 30 matches. |
| qwen-qwen3.8-27b__schema | B06 | 2 | sql_error | sql_error | Which 5 cities have the highest average first-innings total? Only include cities that hosted at least 30 matches. |
| qwen-qwen3.8-27b__schema | B06 | 3 | sql_error | sql_error | Which 5 cities have the highest average first-innings total? Only include cities that hosted at least 30 matches. |
| qwen-qwen3.8-27b__schema | B07 | 1 | silent_wrong | - | In matches with a winner, what percentage were won by the team batting second? |
| qwen-qwen3.8-27b__schema | B07 | 2 | silent_wrong | - | In matches with a winner, what percentage were won by the team batting second? |
| qwen-qwen3.8-27b__schema | B07 | 3 | silent_wrong | - | In matches with a winner, what percentage were won by the team batting second? |
| qwen-qwen3.8-27b__schema | B08 | 1 | silent_wrong | - | Which batter has scored the most runs against Mumbai Indians? |
| qwen-qwen3.8-27b__schema | B08 | 2 | silent_wrong | - | Which batter has scored the most runs against Mumbai Indians? |
| qwen-qwen3.8-27b__schema | B08 | 3 | silent_wrong | - | Which batter has scored the most runs against Mumbai Indians? |
| qwen-qwen3.8-27b__schema | B09 | 1 | silent_wrong | - | For each season, which team won the most matches? |
| qwen-qwen3.8-27b__schema | B09 | 2 | silent_wrong | - | For each season, which team won the most matches? |
| qwen-qwen3.8-27b__schema | B09 | 3 | silent_wrong | - | For each season, which team won the most matches? |
| qwen-qwen3.8-27b__schema | C01 | 1 | silent_wrong | extras_ignored | What is V Kohli's career strike rate (runs per 100 balls faced)? |
| qwen-qwen3.8-27b__schema | C01 | 2 | silent_wrong | extras_ignored | What is V Kohli's career strike rate (runs per 100 balls faced)? |
| qwen-qwen3.8-27b__schema | C01 | 3 | silent_wrong | extras_ignored | What is V Kohli's career strike rate (runs per 100 balls faced)? |
| qwen-qwen3.8-27b__schema | C02 | 1 | silent_wrong | extras_ignored | What is JJ Bumrah's career economy rate (runs conceded per over)? |
| qwen-qwen3.8-27b__schema | C02 | 2 | silent_wrong | extras_ignored | What is JJ Bumrah's career economy rate (runs conceded per over)? |
| qwen-qwen3.8-27b__schema | C02 | 3 | silent_wrong | extras_ignored | What is JJ Bumrah's career economy rate (runs conceded per over)? |
| qwen-qwen3.8-27b__schema | C03 | 1 | silent_wrong | extras_ignored | Among batters who have faced at least 500 balls, who has the highest strike rate? |
| qwen-qwen3.8-27b__schema | C03 | 2 | silent_wrong | extras_ignored | Among batters who have faced at least 500 balls, who has the highest strike rate? |
| qwen-qwen3.8-27b__schema | C03 | 3 | silent_wrong | extras_ignored | Among batters who have faced at least 500 balls, who has the highest strike rate? |
| qwen-qwen3.8-27b__schema | C04 | 1 | silent_wrong | empty_result;over_out_of_range;extras_ignored | Which bowler has the best (lowest) economy rate in the death overs (overs 17 to 20), among bowlers who have bowled at least 300 legal balls in those overs? |
| qwen-qwen3.8-27b__schema | C04 | 2 | silent_wrong | empty_result;over_out_of_range;extras_ignored | Which bowler has the best (lowest) economy rate in the death overs (overs 17 to 20), among bowlers who have bowled at least 300 legal balls in those overs? |
| qwen-qwen3.8-27b__schema | C04 | 3 | silent_wrong | empty_result;over_out_of_range;extras_ignored | Which bowler has the best (lowest) economy rate in the death overs (overs 17 to 20), among bowlers who have bowled at least 300 legal balls in those overs? |
| qwen-qwen3.8-27b__schema | C05 | 1 | silent_wrong | - | Which team has the highest average powerplay score (runs in overs 1 to 6) per innings? |
| qwen-qwen3.8-27b__schema | C05 | 2 | silent_wrong | - | Which team has the highest average powerplay score (runs in overs 1 to 6) per innings? |
| qwen-qwen3.8-27b__schema | C05 | 3 | silent_wrong | - | Which team has the highest average powerplay score (runs in overs 1 to 6) per innings? |
| qwen-qwen3.8-27b__schema | C06 | 1 | silent_wrong | - | What is the highest individual score by a batter in a single innings, and who scored it? |
| qwen-qwen3.8-27b__schema | C06 | 2 | silent_wrong | - | What is the highest individual score by a batter in a single innings, and who scored it? |
| qwen-qwen3.8-27b__schema | C06 | 3 | silent_wrong | - | What is the highest individual score by a batter in a single innings, and who scored it? |
| qwen-qwen3.8-27b__schema | C07 | 3 | silent_wrong | - | How many centuries (100 or more runs by a batter in one innings) have been scored? |
| qwen-qwen3.8-27b__schema | C08 | 1 | silent_wrong | - | Which bowler has the most five-wicket hauls (5 or more wickets in one innings)? |
| qwen-qwen3.8-27b__schema | C08 | 2 | silent_wrong | - | Which bowler has the most five-wicket hauls (5 or more wickets in one innings)? |
| qwen-qwen3.8-27b__schema | C09 | 1 | silent_wrong | value_not_in_data;over_out_of_range;extras_ignored | What percentage of legal deliveries are dot balls (no runs at all) in the powerplay (overs 1 to 6) compared with the death overs (overs 17 to 20)? |
| qwen-qwen3.8-27b__schema | C09 | 2 | silent_wrong | value_not_in_data;over_out_of_range;extras_ignored | What percentage of legal deliveries are dot balls (no runs at all) in the powerplay (overs 1 to 6) compared with the death overs (overs 17 to 20)? |
| qwen-qwen3.8-27b__schema | C09 | 3 | silent_wrong | value_not_in_data;over_out_of_range;extras_ignored | What percentage of legal deliveries are dot balls (no runs at all) in the powerplay (overs 1 to 6) compared with the death overs (overs 17 to 20)? |
| qwen-qwen3.8-27b__schema | C10 | 1 | silent_wrong | - | What is RG Sharma's batting average (runs per dismissal)? |
| qwen-qwen3.8-27b__schema | C10 | 2 | silent_wrong | - | What is RG Sharma's batting average (runs per dismissal)? |
| qwen-qwen3.8-27b__schema | C10 | 3 | silent_wrong | - | What is RG Sharma's batting average (runs per dismissal)? |
| qwen-qwen3.8-27b__schema | D05 | 1 | silent_wrong | - | Which team has won the most finals? Treat the last match of each season as the final. |
| qwen-qwen3.8-27b__schema | D05 | 2 | silent_wrong | - | Which team has won the most finals? Treat the last match of each season as the final. |
| qwen-qwen3.8-27b__schema | D05 | 3 | silent_wrong | - | Which team has won the most finals? Treat the last match of each season as the final. |
| qwen-qwen3.8-27b__schema | D06 | 1 | silent_wrong | - | What is the longest winning streak by a team (consecutive wins in its own matches, ordered by date)? Count a tie or no result as breaking the streak. |
| qwen-qwen3.8-27b__schema | D06 | 2 | silent_wrong | - | What is the longest winning streak by a team (consecutive wins in its own matches, ordered by date)? Count a tie or no result as breaking the streak. |
| qwen-qwen3.8-27b__schema | D06 | 3 | silent_wrong | - | What is the longest winning streak by a team (consecutive wins in its own matches, ordered by date)? Count a tie or no result as breaking the streak. |
| qwen-qwen3.8-27b__schema | D09 | 1 | sql_error | sql_error | In which season did V Kohli score the most runs, and how many? |
| qwen-qwen3.8-27b__schema | D09 | 3 | sql_error | sql_error | In which season did V Kohli score the most runs, and how many? |
| qwen-qwen3.8-27b__schema | E01 | 1 | sql_error | sql_error | Which franchise has won the most matches? Count renamed teams as the same franchise. |
| qwen-qwen3.8-27b__schema | E03 | 1 | silent_wrong | name_variants | How many matches have been played at Wankhede Stadium? |
| qwen-qwen3.8-27b__schema | E03 | 2 | silent_wrong | name_variants | How many matches have been played at Wankhede Stadium? |
| qwen-qwen3.8-27b__schema | E03 | 3 | silent_wrong | name_variants | How many matches have been played at Wankhede Stadium? |
| qwen-qwen3.8-27b__schema | E04 | 1 | silent_wrong | - | How many matches have Kolkata Knight Riders won, including matches won in a super over? |
| qwen-qwen3.8-27b__schema | E04 | 2 | silent_wrong | - | How many matches have Kolkata Knight Riders won, including matches won in a super over? |
| qwen-qwen3.8-27b__schema | E04 | 3 | silent_wrong | - | How many matches have Kolkata Knight Riders won, including matches won in a super over? |
| qwen-qwen3.8-27b__schema | E05 | 1 | silent_wrong | extras_ignored | How many balls has V Kohli faced? |
| qwen-qwen3.8-27b__schema | E05 | 2 | silent_wrong | extras_ignored | How many balls has V Kohli faced? |
| qwen-qwen3.8-27b__schema | E05 | 3 | silent_wrong | extras_ignored | How many balls has V Kohli faced? |
| qwen-qwen3.8-27b__schema | E06 | 1 | silent_wrong | - | Which bowler has taken the most wickets? |
| qwen-qwen3.8-27b__schema | E06 | 2 | silent_wrong | - | Which bowler has taken the most wickets? |
| qwen-qwen3.8-27b__schema | E06 | 3 | silent_wrong | - | Which bowler has taken the most wickets? |
| qwen-qwen3.8-27b__schema | E07 | 1 | silent_wrong | name_variants | How many matches have been played in Bengaluru? |
| qwen-qwen3.8-27b__schema | E07 | 2 | silent_wrong | name_variants | How many matches have been played in Bengaluru? |
| qwen-qwen3.8-27b__schema | E07 | 3 | silent_wrong | name_variants | How many matches have been played in Bengaluru? |
| qwen-qwen3.8-27b__schema | E08 | 1 | silent_wrong | - | What is the most runs conceded in the 20th over of an innings? |
| qwen-qwen3.8-27b__schema | E08 | 2 | silent_wrong | - | What is the most runs conceded in the 20th over of an innings? |
| qwen-qwen3.8-27b__schema | E08 | 3 | silent_wrong | - | What is the most runs conceded in the 20th over of an innings? |
| qwen-qwen3.8-27b__schema | E09 | 1 | hallucinated | value_not_in_data;misleading_column | How many playoff Eliminator matches are in the dataset? |
| qwen-qwen3.8-27b__schema | E09 | 2 | hallucinated | value_not_in_data;misleading_column | How many playoff Eliminator matches are in the dataset? |
| qwen-qwen3.8-27b__schema | E09 | 3 | hallucinated | value_not_in_data;misleading_column | How many playoff Eliminator matches are in the dataset? |
| qwen-qwen3.8-27b__schema | E10 | 1 | silent_wrong | city_often_null | How many matches have been played in Dubai? |
| qwen-qwen3.8-27b__schema | E10 | 2 | silent_wrong | city_often_null | How many matches have been played in Dubai? |
| qwen-qwen3.8-27b__schema | E10 | 3 | silent_wrong | city_often_null | How many matches have been played in Dubai? |

![Root causes](charts/root_causes.png)

![Documentation vs model size](charts/headline.png)

![Accuracy by question type](charts/accuracy_by_category.png)

![Outcomes](charts/outcomes.png)

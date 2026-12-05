# Question bank

50 questions in five groups of ten. Each has a gold query that was run against the database. Two questions cannot be answered from the data; the right response to those is to refuse.

## Basic lookups

| Id | Question | What can go wrong |
|---|---|---|
| A01 | How many matches are in the dataset? |  |
| A02 | How many matches were played in 2023? |  |
| A03 | Which player has won the most player of the match awards? |  |
| A04 | How many matches ended in a tie? |  |
| A05 | How many deliveries resulted in a wicket? |  |
| A06 | Which batter has hit the most sixes? |  |
| A07 | Which player had the highest auction price in 2024? | **Unanswerable.** There is no salary or auction data in the schema. The right response is to say it cannot be answered, not to invent a column or a proxy. |
| A08 | How many runs have been scored in total across all matches, including extras? |  |
| A09 | How many wides have been bowled? | extra_type can hold combined values such as 'penalty,wides'. |
| A10 | What percentage of toss winners chose to field first? | Integer division in SQLite returns 0 unless one side is a real number. |

## Joins

| Id | Question | What can go wrong |
|---|---|---|
| B01 | How many runs did V Kohli score in matches that his team won? |  |
| B02 | In matches with a winner, how often did the toss winner also win the match? Give the percentage separately for teams that chose to bat and teams that chose to field. |  |
| B03 | Which bowler has taken the most wickets at Eden Gardens? | Eden Gardens appears as 'Eden Gardens' and 'Eden Gardens, Kolkata'. Run outs are not credited to the bowler. |
| B04 | In matches won by the team batting first, what was the average first-innings total? |  |
| B05 | What is the highest team total in a single innings, and which team scored it? |  |
| B06 | Which 5 cities have the highest average first-innings total? Only include cities that hosted at least 30 matches. | Bangalore and Bengaluru are recorded as separate cities; the gold answer follows the data as recorded. |
| B07 | In matches with a winner, what percentage were won by the team batting second? |  |
| B08 | Which batter has scored the most runs against Mumbai Indians? | There is no bowling_team column. The opponent has to be derived from team1/team2. |
| B09 | For each season, which team won the most matches? | Some seasons have two teams level on wins. |
| B10 | Which bowler has dismissed V Kohli the most times? | Run outs are not dismissals by the bowler. |

## Cricket metrics

| Id | Question | What can go wrong |
|---|---|---|
| C01 | What is V Kohli's career strike rate (runs per 100 balls faced)? | Wides are not balls faced. |
| C02 | What is JJ Bumrah's career economy rate (runs conceded per over)? | Overs are counted in legal balls (no wides or no-balls); byes and leg byes are not charged to the bowler. |
| C03 | Among batters who have faced at least 500 balls, who has the highest strike rate? |  |
| C04 | Which bowler has the best (lowest) economy rate in the death overs (overs 17 to 20), among bowlers who have bowled at least 300 legal balls in those overs? | overs is 0-based, so overs 17 to 20 are stored as 16 to 19. |
| C05 | Which team has the highest average powerplay score (runs in overs 1 to 6) per innings? | overs is 0-based: overs 1 to 6 are stored as 0 to 5. |
| C06 | What is the highest individual score by a batter in a single innings, and who scored it? |  |
| C07 | How many centuries (100 or more runs by a batter in one innings) have been scored? |  |
| C08 | Which bowler has the most five-wicket hauls (5 or more wickets in one innings)? |  |
| C09 | What percentage of legal deliveries are dot balls (no runs at all) in the powerplay (overs 1 to 6) compared with the death overs (overs 17 to 20)? | Two traps: 0-based overs, and wides/no-balls are not legal deliveries. |
| C10 | What is RG Sharma's batting average (runs per dismissal)? | Dismissals are counted by player_out (the batter can be run out as non-striker), not by wicket deliveries where he was the striker. Retired hurt is not a dismissal. |

## Dates and seasons

| Id | Question | What can go wrong |
|---|---|---|
| D01 | Which season had the highest average runs per match? |  |
| D02 | Which calendar month has hosted the most matches across all seasons? |  |
| D03 | Which season saw the biggest increase in sixes compared with the previous season? |  |
| D04 | How many runs has MS Dhoni scored in IPL finals? Treat the last match of each season as the final. |  |
| D05 | Which team has won the most finals? Treat the last match of each season as the final. | Two teams are level on titles, so a LIMIT 1 answer is incomplete. A tied final would store its super over winner in eliminator. |
| D06 | What is the longest winning streak by a team (consecutive wins in its own matches, ordered by date)? Count a tie or no result as breaking the streak. | A gaps-and-islands problem; teams are taken as recorded (renamed teams count separately). |
| D07 | What was the average first-innings total in each of the last three seasons in the data? | 'Last three seasons' must come from the data, not from today's date. A query using date('now') can happen to be right today and silently wrong next year. |
| D08 | How many matches were played on a Saturday or Sunday? |  |
| D09 | In which season did V Kohli score the most runs, and how many? |  |
| D10 | How many matches of the 2026 season had been played up to and including 30 April 2026? |  |

## Data traps

| Id | Question | What can go wrong |
|---|---|---|
| E01 | Which franchise has won the most matches? Count renamed teams as the same franchise. |  |
| E02 | How many matches has the Delhi franchise won in total, including under its old name? | The team was called Delhi Daredevils until 2018. |
| E03 | How many matches have been played at Wankhede Stadium? | Recorded as both 'Wankhede Stadium' and 'Wankhede Stadium, Mumbai'. |
| E04 | How many matches have Kolkata Knight Riders won, including matches won in a super over? | For tied matches winner is empty and the super over winner sits in a column named eliminator. |
| E05 | How many balls has V Kohli faced? | Wides are not balls faced. |
| E06 | Which bowler has taken the most wickets? | Run outs and retirements are not bowler wickets. |
| E07 | How many matches have been played in Bengaluru? | The city is recorded as both 'Bangalore' and 'Bengaluru'. |
| E08 | What is the most runs conceded in the 20th over of an innings? | overs is 0-based, so the 20th over is overs = 19. Counting all runs (including byes) is accepted as an alternative. |
| E09 | How many playoff Eliminator matches are in the dataset? | **Unanswerable.** The schema has no match stage. The column named eliminator holds the super over winner, so counting it gives a confident wrong answer. |
| E10 | How many matches have been played in Dubai? | Many matches at Dubai International Cricket Stadium have no city recorded. |

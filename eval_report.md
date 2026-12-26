# Athlete Training Assistant evaluation report

**Run:** 2026-12-26 13:18, 50 questions, 4 at a time

A question passes only if the returned rows match a hand-written reference query.

| Metric | Value |
|---|---|
| Correct answers | 48/50 (96%) |
| Not in the prompt's examples | 36/37 (97%) |
| In the prompt's examples | 12/13 (92%) |
| Questions that needed a retry | 1 |
| Retried questions that ran in the end | 1/1 (100%) |
| Expected KPI in top 3 | 18/20 (90%) |
| Median latency | 5.9s |
| Max latency | 9.2s |
| Verifier verdicts | correct: 47, partial: 1, none: 1, empty: 1 |

## By tag

| Tag | Correct |
|---|---|
| aggregation | 13/13 (100%) |
| comparison | 5/5 (100%) |
| counting | 5/5 (100%) |
| dates | 4/5 (80%) |
| derived | 4/5 (80%) |
| filter | 13/13 (100%) |
| missing-data | 2/2 (100%) |
| multi-step | 4/4 (100%) |
| ranking | 10/10 (100%) |
| wellness | 11/11 (100%) |

## Every question

| ID | Question | Result | Tries | Latency | Verifier |
|---|---|---|---|---|---|
| B01 | Show average sprint distance by position | pass | 1 | 7.4s | correct |
| B02 | Who had the highest total distance? | pass | 1 | 5.0s | correct |
| B03 | Show fatigue scores for all athletes | pass | 1 | 6.5s | correct |
| B04 | What is the average sleep score per athlete? | pass | 1 | 6.1s | partial |
| B05 | Compare match vs training total distance | pass | 1 | 6.0s | correct |
| B06 | Which athletes are on team A? | pass | 1 | 4.4s | correct |
| B07 | Show total high intensity efforts per athlete | pass | 1 | 5.9s | correct |
| B08 | What is the average distance per minute across all sessions? | pass | 1 | 7.1s | correct |
| B09 | Show all athletes and their positions | pass | 1 | 5.0s | correct |
| B10 | Which session type has more high intensity efforts on average? | pass | 1 | 5.5s | correct |
| B11 | Show sprint distance for forwards only | pass | 1 | 6.0s | correct |
| B12 | Who slept the worst on average? | pass | 1 | 6.9s | correct |
| B13 | List all training sessions with their duration | pass | 1 | 5.9s | correct |
| B14 | What is the total workload per team? | pass | 1 | 6.7s | correct |
| B15 | Show the high intensity rate per athlete | **fail** | 0 | 1.3s | none |
| B16 | How many athletes are there? | pass | 1 | 4.8s | correct |
| B17 | How many athletes play in each position? | pass | 1 | 5.4s | correct |
| B18 | How many athletes are on each team? | pass | 1 | 4.8s | correct |
| B19 | Which defenders play for team B? | pass | 1 | 5.8s | correct |
| B20 | How many matches were recorded as sessions? | pass | 1 | 7.6s | correct |
| B21 | How long was the longest session, in minutes? | pass | 1 | 3.6s | correct |
| B22 | What is the average session duration for matches and for training? | pass | 1 | 4.5s | correct |
| B23 | What is the total sprint distance for each team? | pass | 1 | 5.8s | correct |
| B24 | Which team has covered more total distance? | pass | 1 | 5.8s | correct |
| B25 | Which midfielder has the highest total sprint distance? | pass | 1 | 5.0s | correct |
| B26 | Which athletes covered more than 10000 metres in a single session? | pass | 1 | 6.3s | correct |
| B27 | Which athletes had a fatigue score above 45 on any day? | pass | 1 | 4.7s | correct |
| B28 | Which athletes had a sleep score below 76 on January 5, 2026? | pass | 1 | 5.4s | correct |
| B29 | What was the average fatigue score on January 5, 2026? | pass | 1 | 5.7s | correct |
| B30 | How much did each athlete's fatigue score rise from January 1, 2026 to January 5, 2026? | pass | 1 | 9.2s | correct |
| B31 | Who had the biggest increase in fatigue between January 1, 2026 and January 5, 2026? | pass | 1 | 6.2s | correct |
| B32 | What is the average sleep score by position? | pass | 1 | 5.1s | correct |
| B33 | What is the average fatigue score for each team? | pass | 1 | 5.3s | correct |
| B34 | List the session IDs of all sessions after January 2, 2026 | **fail** | 2 | 9.2s | empty |
| B35 | How many high intensity efforts did each athlete make in matches only? | pass | 1 | 7.1s | correct |
| B36 | What percentage of each athlete's total distance was sprint distance? | pass | 1 | 7.2s | correct |
| B37 | Compare distance per minute in matches and in training | pass | 1 | 4.2s | correct |
| B38 | What is the average total distance per session for each team? | pass | 1 | 7.6s | correct |
| B39 | How much further, on average, do athletes run in a match than in a training session? | pass | 1 | 8.0s | correct |
| B40 | Which athletes have no recorded sessions? | pass | 1 | 3.9s | correct |
| B41 | How many athletes have at least one recorded session? | pass | 1 | 5.0s | correct |
| B42 | Who covered the most distance in a single training session? | pass | 1 | 6.1s | correct |
| B43 | Who played the longest match? | pass | 1 | 6.5s | correct |
| B44 | How many minutes in total has each athlete played or trained? | pass | 1 | 5.7s | correct |
| B45 | How many match minutes does each team have in total? | pass | 1 | 5.9s | correct |
| B46 | Who are the top 3 athletes by total sprint distance? | pass | 1 | 6.5s | correct |
| B47 | Rank athletes with recorded sessions by average high intensity efforts per session, highest first | pass | 1 | 6.5s | correct |
| B48 | Which athletes average more distance per session than the average across all recorded sessions? | pass | 1 | 6.8s | correct |
| B49 | For each position, which athlete has the highest total distance? | pass | 1 | 6.6s | correct |
| B50 | Which team A athletes have an average fatigue score above 40? | pass | 1 | 6.2s | correct |

## Failures

**B15** Show the high intensity rate per athlete

- Expected: `[('James Smith', 0.6363636363636364), ('Liam Johnson', 0.5636363636363636), ('Noah Williams', 0.5063291139240507), ('Oliver Brown', 0.6411764705882353), ('Elijah Jones', 0.5739644970414202)]`
- Got: `asked for clarification`

```sql

```

**B34** List the session IDs of all sessions after January 2, 2026

- Expected: `[(104,), (105,), (106,), (110,), (111,)]`
- Got: `[]`

```sql
SELECT s.session_id, s.session_date, s.session_type, s.duration_minutes
FROM sessions s
WHERE (
    CAST(substr(s.session_date, instr(s.session_date, '/') + 1,
        instr(s.session_date, '/') ) AS INTEGER) * 10000
    +
    CAST(substr(s.session_date,
        length(s.session_date) - 3) AS INTEGER)
    +
    CAST(substr(s.session_date, 1, instr(s.session_date, '/') - 1) AS INTEGER) * 100
) > (2026 * 10000 + 2026 + 1 * 100)
ORDER BY s.session_id
LIMIT 100
```


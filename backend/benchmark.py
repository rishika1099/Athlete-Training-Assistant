"""The 50 benchmark questions, each with a reference query that gives the right answer.

Fields:
  gold       reference SQL. It selects only the columns the answer must contain.
  mode       "set": same rows in any order. "ordered": same rows, same order.
             "top": the first rows must match, extra rows after them are fine
             (the app often returns a top 10 for "who had the highest").
  in_prompt  the question, or a close paraphrase, is a worked example in SQL_SYSTEM,
             so passing it shows recall more than ability. Reported separately.
  kpi        KPI that should be retrieved, or None.
"""

SESSIONS = "sessions s JOIN athletes a USING (athlete_id) JOIN gps_metrics g USING (session_id)"
WELLNESS = "wellness w JOIN athletes a USING (athlete_id)"


def case(id, question, gold, tags, mode="set", kpi=None, in_prompt=False):
    return dict(id=id, question=question, gold=gold, tags=tags.split(), mode=mode, kpi=kpi, in_prompt=in_prompt)


BENCHMARK = [
    # B01 to B15: the original questions
    case("B01", "Show average sprint distance by position",
         f"SELECT position, AVG(sprint_distance) FROM {SESSIONS} GROUP BY position",
         "aggregation", kpi="avg_sprint_distance", in_prompt=True),
    case("B02", "Who had the highest total distance?",
         f"SELECT name FROM {SESSIONS} GROUP BY athlete_id ORDER BY SUM(total_distance) DESC LIMIT 1",
         "ranking", "top", "workload", True),
    case("B03", "Show fatigue scores for all athletes",
         f"SELECT name, fatigue_score FROM {WELLNESS}", "wellness", kpi="fatigue_trend", in_prompt=True),
    case("B04", "What is the average sleep score per athlete?",
         f"SELECT name, AVG(sleep_score) FROM {WELLNESS} GROUP BY athlete_id",
         "wellness aggregation", kpi="sleep_quality_avg", in_prompt=True),
    case("B05", "Compare match vs training total distance",
         f"SELECT session_type, AVG(total_distance) FROM {SESSIONS} GROUP BY session_type",
         "comparison", kpi="match_vs_training", in_prompt=True),
    case("B06", "Which athletes are on team A?",
         "SELECT name FROM athletes WHERE team = 'A'", "filter", in_prompt=True),
    case("B07", "Show total high intensity efforts per athlete",
         f"SELECT name, SUM(high_intensity_efforts) FROM {SESSIONS} GROUP BY athlete_id",
         "aggregation", kpi="total_high_intensity", in_prompt=True),
    case("B08", "What is the average distance per minute across all sessions?",
         f"SELECT SUM(total_distance) / SUM(duration_minutes) FROM {SESSIONS}",
         "derived", kpi="distance_per_minute"),
    case("B09", "Show all athletes and their positions",
         "SELECT name, position FROM athletes", "filter", in_prompt=True),
    case("B10", "Which session type has more high intensity efforts on average?",
         f"SELECT session_type FROM {SESSIONS} GROUP BY session_type ORDER BY AVG(high_intensity_efforts) DESC LIMIT 1",
         "comparison ranking", "top", "total_high_intensity", True),
    case("B11", "Show sprint distance for forwards only",
         f"SELECT name, SUM(sprint_distance) FROM {SESSIONS} WHERE position = 'Forward' GROUP BY athlete_id",
         "filter aggregation", kpi="avg_sprint_distance", in_prompt=True),
    case("B12", "Who slept the worst on average?",
         f"SELECT name FROM {WELLNESS} GROUP BY athlete_id ORDER BY AVG(sleep_score) LIMIT 1",
         "wellness ranking", "top", "sleep_quality_avg", True),
    case("B13", "List all training sessions with their duration",
         "SELECT duration_minutes FROM sessions WHERE session_type = 'Training'", "filter"),
    case("B14", "What is the total workload per team?",
         f"SELECT team, SUM(total_distance) FROM {SESSIONS} GROUP BY team",
         "aggregation", kpi="workload", in_prompt=True),
    case("B15", "Show the high intensity rate per athlete",
         f"SELECT name, 1.0 * SUM(high_intensity_efforts) / SUM(duration_minutes) FROM {SESSIONS} GROUP BY athlete_id",
         "derived", kpi="high_intensity_rate", in_prompt=True),

    # Counting and simple filters
    case("B16", "How many athletes are there?", "SELECT COUNT(*) FROM athletes", "counting"),
    case("B17", "How many athletes play in each position?",
         "SELECT position, COUNT(*) FROM athletes GROUP BY position", "counting"),
    case("B18", "How many athletes are on each team?",
         "SELECT team, COUNT(*) FROM athletes GROUP BY team", "counting"),
    case("B19", "Which defenders play for team B?",
         "SELECT name FROM athletes WHERE position = 'Defender' AND team = 'B'", "filter"),
    case("B20", "How many matches were recorded as sessions?",
         "SELECT COUNT(*) FROM sessions WHERE session_type = 'Match'", "counting"),
    case("B21", "How long was the longest session, in minutes?",
         "SELECT MAX(duration_minutes) FROM sessions", "aggregation", "top"),

    # Grouping
    case("B22", "What is the average session duration for matches and for training?",
         "SELECT session_type, AVG(duration_minutes) FROM sessions GROUP BY session_type", "comparison"),
    case("B23", "What is the total sprint distance for each team?",
         f"SELECT team, SUM(sprint_distance) FROM {SESSIONS} GROUP BY team", "aggregation"),
    case("B24", "Which team has covered more total distance?",
         f"SELECT team FROM {SESSIONS} GROUP BY team ORDER BY SUM(total_distance) DESC LIMIT 1",
         "ranking", "top", "workload"),
    case("B25", "Which midfielder has the highest total sprint distance?",
         f"SELECT name FROM {SESSIONS} WHERE position = 'Midfielder' GROUP BY athlete_id "
         "ORDER BY SUM(sprint_distance) DESC LIMIT 1", "ranking filter", "top"),
    case("B26", "Which athletes covered more than 10000 metres in a single session?",
         f"SELECT DISTINCT name FROM {SESSIONS} WHERE total_distance > 10000", "filter"),

    # Wellness and dates
    case("B27", "Which athletes had a fatigue score above 45 on any day?",
         f"SELECT DISTINCT name FROM {WELLNESS} WHERE fatigue_score > 45", "wellness filter", kpi="fatigue_trend"),
    case("B28", "Which athletes had a sleep score below 76 on January 5, 2026?",
         f"SELECT name FROM {WELLNESS} WHERE date = '1/5/2026' AND sleep_score < 76", "wellness dates"),
    case("B29", "What was the average fatigue score on January 5, 2026?",
         "SELECT AVG(fatigue_score) FROM wellness WHERE date = '1/5/2026'", "wellness dates"),
    case("B30", "How much did each athlete's fatigue score rise from January 1, 2026 to January 5, 2026?",
         "SELECT name, y.fatigue_score - x.fatigue_score FROM athletes a "
         "JOIN wellness x ON x.athlete_id = a.athlete_id AND x.date = '1/1/2026' "
         "JOIN wellness y ON y.athlete_id = a.athlete_id AND y.date = '1/5/2026'", "wellness dates multi-step"),
    case("B31", "Who had the biggest increase in fatigue between January 1, 2026 and January 5, 2026?",
         "SELECT name FROM athletes a "
         "JOIN wellness x ON x.athlete_id = a.athlete_id AND x.date = '1/1/2026' "
         "JOIN wellness y ON y.athlete_id = a.athlete_id AND y.date = '1/5/2026' "
         "ORDER BY y.fatigue_score - x.fatigue_score DESC LIMIT 1", "wellness dates multi-step", "top"),
    case("B32", "What is the average sleep score by position?",
         f"SELECT position, AVG(sleep_score) FROM {WELLNESS} GROUP BY position",
         "wellness aggregation", kpi="sleep_quality_avg"),
    case("B33", "What is the average fatigue score for each team?",
         f"SELECT team, AVG(fatigue_score) FROM {WELLNESS} GROUP BY team", "wellness aggregation", kpi="fatigue_trend"),
    case("B34", "List the session IDs of all sessions after January 2, 2026",
         "SELECT session_id FROM sessions WHERE session_date = '1/5/2026'", "dates"),

    # Derived metrics
    case("B35", "How many high intensity efforts did each athlete make in matches only?",
         f"SELECT name, SUM(high_intensity_efforts) FROM {SESSIONS} WHERE session_type = 'Match' GROUP BY athlete_id",
         "filter aggregation", kpi="total_high_intensity"),
    case("B36", "What percentage of each athlete's total distance was sprint distance?",
         f"SELECT name, 100.0 * SUM(sprint_distance) / SUM(total_distance) FROM {SESSIONS} GROUP BY athlete_id",
         "derived"),
    case("B37", "Compare distance per minute in matches and in training",
         f"SELECT session_type, SUM(total_distance) / SUM(duration_minutes) FROM {SESSIONS} GROUP BY session_type",
         "derived comparison", kpi="distance_per_minute"),
    case("B38", "What is the average total distance per session for each team?",
         f"SELECT team, AVG(total_distance) FROM {SESSIONS} GROUP BY team", "aggregation", kpi="avg_total_distance"),
    case("B39", "How much further, on average, do athletes run in a match than in a training session?",
         f"SELECT AVG(CASE WHEN session_type = 'Match' THEN total_distance END) - "
         f"AVG(CASE WHEN session_type = 'Training' THEN total_distance END) FROM {SESSIONS}",
         "derived comparison", kpi="match_vs_training"),

    # Missing data
    case("B40", "Which athletes have no recorded sessions?",
         "SELECT name FROM athletes WHERE athlete_id NOT IN (SELECT athlete_id FROM sessions)", "missing-data"),
    case("B41", "How many athletes have at least one recorded session?",
         "SELECT COUNT(DISTINCT athlete_id) FROM sessions", "missing-data counting"),

    # Rankings and multi-step
    case("B42", "Who covered the most distance in a single training session?",
         f"SELECT name FROM {SESSIONS} WHERE session_type = 'Training' ORDER BY total_distance DESC LIMIT 1",
         "ranking filter", "top"),
    case("B43", "Who played the longest match?",
         f"SELECT name FROM {SESSIONS} WHERE session_type = 'Match' ORDER BY duration_minutes DESC LIMIT 1",
         "ranking filter", "top"),
    case("B44", "How many minutes in total has each athlete played or trained?",
         f"SELECT name, SUM(duration_minutes) FROM {SESSIONS} GROUP BY athlete_id", "aggregation"),
    case("B45", "How many match minutes does each team have in total?",
         f"SELECT team, SUM(duration_minutes) FROM {SESSIONS} WHERE session_type = 'Match' GROUP BY team",
         "filter aggregation"),
    case("B46", "Who are the top 3 athletes by total sprint distance?",
         f"SELECT name FROM {SESSIONS} GROUP BY athlete_id ORDER BY SUM(sprint_distance) DESC LIMIT 3",
         "ranking", "ordered"),
    case("B47", "Rank athletes with recorded sessions by average high intensity efforts per session, highest first",
         f"SELECT name FROM {SESSIONS} GROUP BY athlete_id ORDER BY AVG(high_intensity_efforts) DESC",
         "ranking", "ordered"),
    case("B48", "Which athletes average more distance per session than the average across all recorded sessions?",
         f"SELECT name FROM {SESSIONS} GROUP BY athlete_id "
         f"HAVING AVG(total_distance) > (SELECT AVG(total_distance) FROM {SESSIONS})", "multi-step"),
    case("B49", "For each position, which athlete has the highest total distance?",
         f"SELECT position, name FROM (SELECT position, name, RANK() OVER "
         f"(PARTITION BY position ORDER BY SUM(total_distance) DESC) AS r FROM {SESSIONS} GROUP BY athlete_id) "
         "WHERE r = 1", "ranking multi-step"),
    case("B50", "Which team A athletes have an average fatigue score above 40?",
         f"SELECT name FROM {WELLNESS} WHERE team = 'A' GROUP BY athlete_id HAVING AVG(fatigue_score) > 40",
         "wellness filter"),
]

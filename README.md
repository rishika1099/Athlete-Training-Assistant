# Athlete Training Assistant

Helps sports coaches ask questions about their athletes' training data and pick exercises that fit each athlete's fatigue, sleep and injuries.

Athlete Training Assistant combines two earlier projects: Just-Ask-Coach (questions to SQL to charts) and Prescribed Motion (exercise recommendations).

**[Try the live app](https://athlete-training-assistant-351650350866.us-central1.run.app)** or **[see 29 screenshots](demo/README.md)**.

The first visit may be slow while the server starts. The live app runs on a Google Cloud credit that ends in February 2027, so use the screenshots if it is offline.

![Exercises for a tired athlete](demo/screenshots/17-tired-athlete.png)

## What it does

1. A coach asks a question, such as "Show the average fatigue score for each athlete".
2. Claude writes the SQL. The app checks it, runs it on a read-only database, and shows a chart and table.
3. The coach clicks an athlete's name to get exercises. Fatigue, sleep, injury and equipment rule exercises out before Claude chooses.

## How it works

```
Question
  -> is it clear enough to answer?      Claude Haiku
  -> find matching metric definitions   ChromaDB, all-MiniLM-L6-v2
  -> write SQL                          Claude Sonnet
  -> check SQL                          sqlparse, SELECT only
  -> run it, read-only                  SQLite (on error: retry, 3 tries in total)
  -> check answer, chart, follow-ups    Claude, in parallel

Athlete
  -> set an intensity limit             plain code: fatigue, sleep, injury
  -> remove what does not fit           plain code: intensity, equipment
  -> find the 20 closest exercises      same embedding model
  -> pick up to 5 and explain them      Claude Sonnet (falls back to search order)
```

Claude can only pick from exercises that passed the limits. The thresholds (fatigue of 45 or more, or sleep below 75, means low intensity) are demo values, not medical guidance.

The backend is FastAPI. The frontend is React with Vite and Recharts. The data is a small sample: 15 athletes, 12 sessions and 60 exercises.

## Results

| Check | Score |
|---|---|
| Correct answers, 50-question benchmark | 48/50 (96%) |
| Questions not used as prompt examples | 36/37 (97%) |
| Planted broken queries fixed by a retry | 10/10 |
| Expected metric in the top 3 | 18/20 (90%) |
| Median time per question, 4 at a time | 5.9s |
| Exercise picks, 5 labelled requests | precision 0.88, recall 0.67 |

An answer counts as correct only if its rows match a reference query. See the [full report](eval_report.md).

The first version scored 41/50, mostly because it asked for clarification on clear questions. That was fixed after looking at these same 50 questions, so expect a lower score on new ones. Five requests is too few to be sure about the exercise scores.

**Known problems**

- Dates are stored as `M/D/YYYY` text, so questions such as "after January 2" can return no rows.
- It can still ask for clarification on a clear question.
- The injury limit applies only when the injury box is filled in, not when pain is mentioned in the goal.

## Run it locally

```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

Create `backend/.env`:

```
ANTHROPIC_API_KEY=your-key
CSV_DIR=./data
CHROMA_PATH=./chroma_store
```

```bash
uvicorn main:app --reload --port 8000
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

### Tests and evaluation

```bash
cd backend
pip install pytest httpx
python -m pytest tests     # no API key needed
python eval.py             # 50 questions, needs the backend running (see Limits)
python eval_repair.py      # can a retry fix a broken query?
python eval_exercises.py   # exercise search and picks
```

### Limits

`/query` and `/recommend` allow 6 requests a minute and 30 a day per visitor, and 150 a day in total. The counts reset when the server restarts. To run the full evaluation, start the backend with higher limits:

```bash
LIMIT_VISITOR_MINUTE=100 LIMIT_VISITOR_DAY=100 uvicorn main:app --port 8000
```

### Deploy

The `Dockerfile` builds the frontend and serves it from the API, so one Google Cloud Run service runs everything. Use a single instance, because the request counts are kept in memory:

```bash
gcloud run deploy athlete-training-assistant --source . --region us-central1 \
  --max-instances 1 --memory 2Gi --cpu-boost --allow-unauthenticated \
  --set-secrets ANTHROPIC_API_KEY=your-secret-name:latest
```

## API

### POST /query

```json
{ "question": "Who had the highest sprint distance?" }
```

Response:
```json
{
  "question": "...",
  "sql": "SELECT ...",
  "columns": ["name", "total_sprint_distance"],
  "rows": [["James Smith", 1500]],
  "row_count": 6,
  "kpis_retrieved": [{"kpi_id": "avg_sprint_distance", "similarity": 0.91}],
  "attempts": [{"sql": "SELECT ...", "error": null}],
  "chart": {"chart_type": "bar", "x_key": "name", "y_key": "total_sprint_distance"},
  "verification": {"verdict": "correct", "confidence": 0.95},
  "followups": ["Which position had the most sprint distance?"]
}
```

### POST /recommend

```json
{ "athlete": "William Garcia", "need": "", "injuries": "sore knee", "equipment": ["band"] }
```

Every field is optional, but give at least an athlete, a need or an injury. Leave out `equipment` to allow anything; `[]` means bodyweight only. Returns `max_intensity`, `limit_reason` and `exercises`, each with a `reason`.

### GET /athletes

Returns athlete names and the equipment list.

### POST /feedback

```json
{ "question": "...", "sql": "...", "verdict": "correct", "rating": 1 }
```

### GET /feedback/stats

Returns thumbs up/down counts.

### GET /health

Returns `{"status": "ok", "db": "sqlite"}`.

## The two source repos

Each is merged unmodified under [`sources/`](sources) with its git history.

| Repo | What came from it |
|---|---|
| [Just-Ask-Coach-Query-SQL-Translation](sources/Just-Ask-Coach-Query-SQL-Translation) ([original](https://github.com/rishika1099/Just-Ask-Coach-Query-SQL-Translation)) | Questions to SQL, charts, metric search, retries and the benchmark |
| [Prescribed-Motion-Exercise-Recommendation-LLM](sources/Prescribed-Motion-Exercise-Recommendation-LLM) ([original](https://github.com/rishika1099/Prescribed-Motion-Exercise-Recommendation-LLM)) | The exercise list, labelled requests, and the search-then-rank approach |

import os
import asyncio
import threading
from contextlib import asynccontextmanager
from functools import partial
from typing import Any, Optional
from concurrent.futures import ThreadPoolExecutor

from fastapi import Depends, FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import text

from db import seed_database, engine, read_only_engine, create_feedback_table, log_feedback, get_schema_description
from llm import classify_intent, get_kpis, generate_sql, suggest_chart, suggest_followups
from embeddings import warmup as warmup_embeddings
from limits import limit_requests
from sql_runner import run_with_retries
import claude
import exercises
from verifier import verify_result
from dotenv import load_dotenv

load_dotenv()

# Thread pool for running blocking LLM calls concurrently
executor = ThreadPoolExecutor(max_workers=4)


def warm_search():
    """Load the Claude client, ChromaDB and the search model, and embed the exercise list once."""
    try:
        claude.load()
        warmup_embeddings()
        exercises.search("warm up", exercises.EXERCISES)
    except Exception as e:
        print(f"[warn] search warmup failed: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        if not os.getenv("DATA_READY"):  # the Docker image is built with the data loaded
            seed_database()
        create_feedback_table()
    except Exception as e:
        print(f"[warn] startup error: {e}")
    # In the background, so the page opens without waiting for the search model.
    # A question that arrives first waits for it.
    threading.Thread(target=warm_search, daemon=True).start()
    yield


app = FastAPI(title="Athlete Training Assistant", lifespan=lifespan)


# ── Models ──────────────────────────────────────────────────────────

class QueryRequest(BaseModel):
    question: str = Field(max_length=500)

class QueryResponse(BaseModel):
    question: str
    sql: str
    columns: list[str]
    rows: list[list[Any]]
    row_count: int
    kpis_retrieved: list[dict] = []
    attempts: list[dict] = []  # every SQL try, with the error if it failed
    chart: Optional[dict] = None
    verification: Optional[dict] = None
    followups: list[str] = []
    needs_clarification: bool = False
    clarifying_question: Optional[str] = None
    clarifying_options: list[str] = []
    error: Optional[str] = None

class RecommendRequest(BaseModel):
    need: str = Field("", max_length=300)
    athlete: Optional[str] = Field(None, max_length=100)
    injuries: str = Field("", max_length=300)
    equipment: Optional[list[str]] = Field(None, max_length=30)  # None: anything. []: bodyweight only.

class FeedbackRequest(BaseModel):
    question: str = Field(max_length=500)
    sql: str = Field(max_length=5000)
    verdict: str = Field(max_length=50)
    rating: int
    comment: str = Field("", max_length=1000)


# ── Helpers ──────────────────────────────────────────────────────────

async def run_in_thread(fn, *args):
    """Run a blocking function in thread pool without blocking the event loop."""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(executor, fn, *args)


# ── Routes ──────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok", "db": "sqlite"}


@app.post("/query", response_model=QueryResponse, dependencies=[Depends(limit_requests)])
async def query(req: QueryRequest):
    question = req.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    # 1. Intent classification (fast, skip if obvious query)
    try:
        intent = await run_in_thread(classify_intent, question)
        if intent.get("intent") == "clarify" and intent.get("confidence", 1.0) < 0.4:
            return QueryResponse(
                question=question, sql="", columns=[], rows=[], row_count=0,
                needs_clarification=True,
                clarifying_question=intent.get("clarifying_question"),
                clarifying_options=intent.get("clarifying_options", []),
            )
    except Exception:
        pass  # If intent classification fails, proceed with query

    # 2. Retrieve KPIs, then generate, validate and run the SQL. If a query fails, the
    #    error goes back to the model, up to MAX_ATTEMPTS tries in total.
    try:
        kpis = await run_in_thread(get_kpis, question)
        run = await run_in_thread(
            run_with_retries, partial(generate_sql, question, kpis), read_only_engine
        )
    except Exception as e:
        print(f"[error] query failed: {e}")
        raise HTTPException(status_code=502, detail="The AI service is not available right now. Try again in a moment.")

    if run.error:
        return QueryResponse(
            question=question, sql=run.sql, columns=[], rows=[], row_count=0,
            kpis_retrieved=kpis, attempts=run.attempts, error=run.error,
        )
    safe_sql, columns, rows = run.sql, run.columns, run.rows

    # 3. Run verify + chart + followups IN PARALLEL (big latency win)
    async def _verify():
        try:
            return await run_in_thread(verify_result, question, safe_sql, columns, rows)
        except Exception:
            return {"verdict": "unknown", "confidence": 0.0, "explanation": "", "issues": []}

    async def _chart():
        try:
            return await run_in_thread(suggest_chart, question, columns, rows)
        except Exception:
            return None

    async def _followups():
        try:
            return await run_in_thread(suggest_followups, question, columns, rows)
        except Exception:
            return []

    verification, chart, followups = await asyncio.gather(
        _verify(), _chart(), _followups()
    )

    return QueryResponse(
        question=question, sql=safe_sql, columns=columns, rows=rows,
        row_count=len(rows), kpis_retrieved=kpis, attempts=run.attempts, chart=chart,
        verification=verification, followups=followups,
    )


@app.get("/athletes")
def athletes():
    return {"athletes": exercises.list_athletes(), "equipment": exercises.EQUIPMENT}


@app.post("/recommend", dependencies=[Depends(limit_requests)])
def recommend(req: RecommendRequest):
    need, injuries = req.need.strip(), req.injuries.strip()
    if not (need or injuries or req.athlete):
        raise HTTPException(status_code=400, detail="Give an athlete, a need or an injury.")
    athlete = None
    if req.athlete:
        athlete = exercises.athlete_snapshot(req.athlete)
        if athlete is None:
            raise HTTPException(status_code=404, detail=f"No athlete called {req.athlete}.")
    return exercises.recommend(need, athlete, injuries, req.equipment)


@app.post("/feedback")
def feedback(req: FeedbackRequest):
    try:
        log_feedback(req.question, req.sql, req.verdict, req.rating, req.comment)
        return {"status": "logged"}
    except Exception as e:
        print(f"[error] feedback failed: {e}")
        raise HTTPException(status_code=500, detail="Feedback was not saved.")


@app.get("/schema")
def schema():
    return {"schema": get_schema_description()}


@app.get("/feedback/stats")
def feedback_stats():
    with engine.connect() as conn:
        result = conn.execute(text("""
            SELECT COUNT(*) as total,
                   SUM(CASE WHEN rating=1 THEN 1 ELSE 0 END) as thumbs_up,
                   SUM(CASE WHEN rating=-1 THEN 1 ELSE 0 END) as thumbs_down
            FROM query_feedback
        """))
        row = result.fetchone()
        return dict(zip(result.keys(), row)) if row else {}


# The built frontend, when there is one. Last, so it never hides an API route.
STATIC_DIR = os.getenv("STATIC_DIR", "./static")
if os.path.isdir(STATIC_DIR):
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
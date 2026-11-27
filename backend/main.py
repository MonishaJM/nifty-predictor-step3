"""FastAPI backend. Run:  uvicorn main:app --reload --port 8000
Also serves the ../frontend folder at "/" once it exists."""
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

import services as svc

app = FastAPI(title="Nifty Predictor API", version="1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"], allow_headers=["*"])


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/snapshot")
def snapshot():
    return svc.snapshot()


@app.get("/api/prediction/latest")
def latest():
    return svc.latest_prediction()


@app.get("/api/dashboard")
def dashboard():
    return svc.dashboard()


@app.get("/api/accuracy")
def accuracy():
    return svc.accuracy()


@app.get("/api/history")
def history(limit: int = Query(50, ge=1, le=500), offset: int = Query(0, ge=0),
            only_calls: bool = False, result: Optional[str] = None):
    return svc.history(limit, offset, only_calls, result)


@app.get("/api/history/{date}/explain")
def history_explain(date: str):
    out = svc.history_explain(date)
    if out is None:
        raise HTTPException(404, "No prediction made on that date")
    return out


@app.get("/api/calendar")
def calendar(year: Optional[int] = None, month: Optional[int] = None):
    return svc.calendar(year, month)


FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND.exists():
    app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")

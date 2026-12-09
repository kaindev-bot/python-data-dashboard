"""FastAPI backend for the sensor data dashboard."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .data import by_category, by_month, load_clean, summary

app = FastAPI(title="Sensor Data Dashboard API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


def _df():
    return load_clean()


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/summary")
def api_summary() -> dict:
    return summary(_df())


@app.get("/api/by-month")
def api_by_month() -> list[dict]:
    return by_month(_df())


@app.get("/api/by-category")
def api_by_category() -> list[dict]:
    return by_category(_df())

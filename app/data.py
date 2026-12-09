"""Data loading, cleaning and aggregation for the sensor dashboard.

Loads the fictional sample CSV in ``data/sensor_readings.csv``, drops
missing/invalid rows, and aggregates readings by month and by metric/location.
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "sensor_readings.csv"

# Plausible ranges used to reject out-of-range sensor values.
VALID_RANGES = {
    "temperature_c": (-10.0, 50.0),
    "humidity_pct": (0.0, 100.0),
    "energy_kwh": (0.0, 100.0),
}

KNOWN_METRICS = set(VALID_RANGES)


def load_raw(path: str | os.PathLike = DATA_PATH) -> pd.DataFrame:
    """Read the CSV file, skipping ``#`` comment lines."""
    return pd.read_csv(path, comment="#")


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Drop rows that are missing, invalid or out of range.

    Rules:
    - timestamp must parse as a datetime;
    - metric must be one of the known metrics;
    - value must be numeric and inside the metric's plausible range;
    - location and sensor_id must be present.
    """
    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df.dropna(subset=["timestamp", "value", "location", "sensor_id", "metric"])
    df = df[df["metric"].isin(KNOWN_METRICS)]
    df = df[
        df.apply(
            lambda row: VALID_RANGES[row["metric"]][0]
            <= row["value"]
            <= VALID_RANGES[row["metric"]][1],
            axis=1,
        )
    ]
    return df.reset_index(drop=True)


def load_clean(path: str | os.PathLike = DATA_PATH) -> pd.DataFrame:
    """Load the CSV and return the cleaned DataFrame."""
    return clean(load_raw(path))


def summary(df: pd.DataFrame) -> dict:
    """Overall summary statistics for a cleaned DataFrame."""
    if df.empty:
        return {
            "total_readings": 0,
            "date_range": {"start": None, "end": None},
            "locations": [],
            "metrics": [],
            "by_metric": {},
        }
    by_metric = {}
    for metric, group in df.groupby("metric"):
        by_metric[metric] = {
            "count": int(len(group)),
            "mean": round(float(group["value"].mean()), 2),
            "min": round(float(group["value"].min()), 2),
            "max": round(float(group["value"].max()), 2),
            "total": round(float(group["value"].sum()), 2),
            "unit": str(group["unit"].iloc[0]),
        }
    return {
        "total_readings": int(len(df)),
        "date_range": {
            "start": df["timestamp"].min().date().isoformat(),
            "end": df["timestamp"].max().date().isoformat(),
        },
        "locations": sorted(df["location"].unique().tolist()),
        "metrics": sorted(df["metric"].unique().tolist()),
        "by_metric": by_metric,
    }


def by_month(df: pd.DataFrame) -> list[dict]:
    """Monthly mean per metric (one entry per month x metric)."""
    if df.empty:
        return []
    df = df.copy()
    df["month"] = df["timestamp"].dt.strftime("%Y-%m")
    grouped = (
        df.groupby(["month", "metric"])["value"]
        .agg(["mean", "count"])
        .reset_index()
    )
    return [
        {
            "month": row["month"],
            "metric": row["metric"],
            "mean": round(float(row["mean"]), 2),
            "count": int(row["count"]),
        }
        for _, row in grouped.sort_values(["month", "metric"]).iterrows()
    ]


def by_category(df: pd.DataFrame) -> list[dict]:
    """Aggregate per location (category) and metric: count, mean and total."""
    if df.empty:
        return []
    grouped = (
        df.groupby(["location", "metric"])["value"]
        .agg(["mean", "count", "sum"])
        .reset_index()
    )
    return [
        {
            "location": row["location"],
            "metric": row["metric"],
            "mean": round(float(row["mean"]), 2),
            "count": int(row["count"]),
            "total": round(float(row["sum"]), 2),
        }
        for _, row in grouped.sort_values(["location", "metric"]).iterrows()
    ]

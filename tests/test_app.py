"""Tests for data cleaning/aggregation and the FastAPI endpoints."""

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.data import by_category, by_month, clean, load_clean, summary
from app.main import app

client = TestClient(app)


def _sample_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "timestamp": [
                "2026-01-05T08:00:00",
                "2026-01-06T08:00:00",
                "2026-02-05T08:00:00",
                "2026-02-06T08:00:00",
                "not-a-date",
                "2026-02-07T08:00:00",
                "2026-02-08T08:00:00",
            ],
            "sensor_id": ["TH-01", "TH-01", "TH-01", "TH-01", "TH-01", "TH-01", "TH-01"],
            "location": ["living_room", "living_room", "bedroom", "bedroom", "bedroom", "bedroom", "bedroom"],
            "metric": [
                "temperature_c",
                "temperature_c",
                "temperature_c",
                "temperature_c",
                "temperature_c",
                "temperature_c",
                "unknown_metric",
            ],
            "value": [20.0, 22.0, 24.0, 26.0, 25.0, -99.0, 10.0],
            "unit": ["C"] * 7,
        }
    )


def test_clean_drops_invalid_rows():
    cleaned = clean(_sample_df())
    # Keeps only the 4 valid temperature rows; drops bad date, -99 and unknown metric.
    assert len(cleaned) == 4
    assert cleaned["metric"].unique().tolist() == ["temperature_c"]
    assert cleaned["value"].min() >= -10


def test_clean_drops_missing_values():
    df = _sample_df()
    df.loc[0, "value"] = None
    assert len(clean(df)) == 3


def test_summary_stats():
    cleaned = clean(_sample_df())
    result = summary(cleaned)
    assert result["total_readings"] == 4
    assert result["by_metric"]["temperature_c"]["mean"] == 23.0
    assert result["by_metric"]["temperature_c"]["min"] == 20.0
    assert result["by_metric"]["temperature_c"]["max"] == 26.0
    assert result["locations"] == ["bedroom", "living_room"]


def test_summary_empty_dataframe():
    result = summary(pd.DataFrame(columns=["timestamp", "value", "location", "metric", "unit"]))
    assert result["total_readings"] == 0
    assert result["by_metric"] == {}


def test_by_month_groups_correctly():
    cleaned = clean(_sample_df())
    result = by_month(cleaned)
    assert len(result) == 2
    jan = next(r for r in result if r["month"] == "2026-01")
    feb = next(r for r in result if r["month"] == "2026-02")
    assert jan["mean"] == 21.0 and jan["count"] == 2
    assert feb["mean"] == 25.0 and feb["count"] == 2


def test_by_category_groups_correctly():
    cleaned = clean(_sample_df())
    result = by_category(cleaned)
    assert len(result) == 2
    living = next(r for r in result if r["location"] == "living_room")
    assert living["mean"] == 21.0
    assert living["total"] == 42.0


def test_load_clean_sample_csv():
    df = load_clean()
    assert len(df) > 0
    assert set(df["metric"].unique()) <= {"temperature_c", "humidity_pct", "energy_kwh"}
    # The 5 dirty rows at the end of the CSV must be gone.
    assert df["value"].isna().sum() == 0


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_summary_endpoint():
    response = client.get("/api/summary")
    assert response.status_code == 200
    data = response.json()
    assert data["total_readings"] > 0
    assert "by_metric" in data
    assert "temperature_c" in data["by_metric"]


def test_by_month_endpoint():
    response = client.get("/api/by-month")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list) and len(data) > 0
    months = {row["month"] for row in data}
    assert "2026-01" in months and "2026-06" in months


def test_by_category_endpoint():
    response = client.get("/api/by-category")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list) and len(data) > 0
    locations = {row["location"] for row in data}
    assert locations == {"living_room", "bedroom", "kitchen"}

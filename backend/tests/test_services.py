import json
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from backend.train import (
    FEATURE_COLS,
    HISTORY_PATH,
    HOLIDAYS_PATH,
    MODEL_PATH,
    SUMMARY_PATH,
    load_and_clean_data,
    next_trading_day,
)


def test_data_files_exist():
    """Verify all required dataset and model artifacts exist."""
    for path in (HISTORY_PATH, HOLIDAYS_PATH, MODEL_PATH, SUMMARY_PATH):
        assert path.exists(), f"Missing artifact: {path}"


def test_ut01_missing_value_imputation(tmp_path: Path):
    """UT-01: Missing feature values in CSV are cleanly imputed with zero NaNs."""
    sample = pd.read_csv(HISTORY_PATH).head(10).copy()
    sample.loc[2, "c_sp500_ret"] = np.nan
    sample.loc[5, "c_vix"] = np.nan

    temp_csv = tmp_path / "sample_history.csv"
    sample.to_csv(temp_csv, index=False)

    cleaned = load_and_clean_data(temp_csv)
    assert cleaned[FEATURE_COLS].isna().sum().sum() == 0


def test_ut02_holiday_and_weekend_skipping():
    """UT-02: Next trading day skips Saturday, Sunday, and listed NSE holidays."""
    with open(HOLIDAYS_PATH, "r", encoding="utf-8") as f:
        raw = json.load(f)

    if isinstance(raw, list):
        holidays = set(raw)
    elif isinstance(raw, dict):
        holidays = set(raw.get("holidays", raw.keys()))
    else:
        holidays = set()

    # Friday 2026-01-23 -> skips Sat Jan 24, Sun Jan 25, and Republic Day Mon Jan 26
    holidays.add("2026-01-26")
    result = next_trading_day(datetime(2026, 1, 23), holidays)
    assert result.strftime("%Y-%m-%d") == "2026-01-27"


def test_ut03_model_prediction_output():
    """UT-03: Loaded model produces a valid probability or direction forecast."""
    df = load_and_clean_data(HISTORY_PATH)
    artifact = joblib.load(MODEL_PATH)
    model = artifact["model"] if isinstance(artifact, dict) and "model" in artifact else artifact

    # Strip the 'c_' prefix in history.csv to match the raw feature names used during training
    latest_features = df[FEATURE_COLS].iloc[[-1]].rename(
        columns=lambda c: c[2:] if c.startswith("c_") else c
    )
    if hasattr(model, "feature_names_in_"):
        latest_features = latest_features[list(model.feature_names_in_)]

    if hasattr(model, "predict_proba"):
        prob_up = float(model.predict_proba(latest_features)[0][1])
        assert 0.0 <= prob_up <= 1.0
    else:
        pred = model.predict(latest_features)[0]
        assert pred is not None
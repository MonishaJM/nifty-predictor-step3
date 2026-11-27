"""
Offline Training & Evaluation Pipeline for NIFTY 50 Direction Predictor.
Uses cross-asset global market features from history.csv to train a binary
classifier predicting next-trading-day NIFTY 50 direction (UP / DOWN).
"""

import json
from datetime import datetime, timedelta
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
HISTORY_PATH = DATA_DIR / "history.csv"
HOLIDAYS_PATH = DATA_DIR / "holidays.json"
MODEL_PATH = DATA_DIR / "nifty_model.joblib"
SUMMARY_PATH = DATA_DIR / "summary.json"

FEATURE_COLS = [
    "c_sp500_ret",
    "c_nikkei_ret",
    "c_hangseng_ret",
    "c_usdinr_ret",
    "c_brent_ret",
    "c_gold_ret",
    "c_dxy_ret",
    "c_us10y_chg",
    "c_vix",
    "c_vix_chg",
    "c_usvix_chg",
    "c_sp500_ret5",
]


def load_and_clean_data(csv_path: Path) -> pd.DataFrame:
    """Load history.csv, validate global market feature columns, and impute missing values."""
    df = pd.read_csv(csv_path)
    df.columns = [c.strip() for c in df.columns]

    required = {"date", "actual"} | set(FEATURE_COLS)
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"history.csv is missing required columns: {missing}")

    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").drop_duplicates(subset=["date"]).reset_index(drop=True)

    # Convert numeric feature columns and forward/backward fill missing values
    for col in FEATURE_COLS:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df[FEATURE_COLS] = df[FEATURE_COLS].ffill().bfill()

    # Binary target: 1 for UP, 0 for DOWN
    df["target"] = (df["actual"].astype(str).str.upper().str.strip() == "UP").astype(int)
    return df


def next_trading_day(current_date: datetime, holidays: set[str]) -> datetime:
    """Advance to the next valid NSE trading day, skipping weekends and NSE holidays."""
    candidate = current_date + timedelta(days=1)
    while candidate.weekday() >= 5 or candidate.strftime("%Y-%m-%d") in holidays:
        candidate += timedelta(days=1)
    return candidate


def train_and_evaluate(save_artifacts: bool = False) -> dict:
    """Train classifier on cross-asset features and evaluate out-of-sample metrics."""
    df = load_and_clean_data(HISTORY_PATH)
    X = df[FEATURE_COLS]
    y = df["target"]

    # Chronological 80/20 train-test split (prevents look-ahead leakage)
    split_idx = int(len(df) * 0.8)
    X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
    y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]

    pipeline = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
    pipeline.fit(X_train, y_train)

    probs = pipeline.predict_proba(X_test)[:, 1]
    preds = (probs >= 0.5).astype(int)

    acc = float(accuracy_score(y_test, preds))
    auc = float(roc_auc_score(y_test, probs))

    if save_artifacts:
        joblib.dump(pipeline, MODEL_PATH)

    return {
        "rows": len(df),
        "accuracy": round(acc, 4),
        "roc_auc": round(auc, 4),
        "latest_prob_up": round(float(pipeline.predict_proba(X.iloc[[-1]])[:, 1][0]), 4),
    }


if __name__ == "__main__":
    # Set save_artifacts=False by default so pre-packaged nifty_model.joblib is preserved
    metrics = train_and_evaluate(save_artifacts=False)
    print("Training & Evaluation Complete:", metrics)
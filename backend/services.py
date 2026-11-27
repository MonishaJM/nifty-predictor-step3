"""Pure-Python data logic for the Nifty Predictor (no web framework needed).

All numbers come from the files exported by the Colab notebook:
  data/history.csv   - one row per walk-forward (out-of-sample) prediction
  data/summary.json  - latest prediction, market snapshot, summary metrics
"""
import csv
import json
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

DATA = Path(__file__).parent / "data"

FEATURE_LABELS = {
    "sp500_ret":    "S&P 500 daily return",
    "sp500_ret5":   "S&P 500 5-day return",
    "usvix_chg":    "US VIX (fear index) change",
    "dxy_ret":      "US dollar index return",
    "us10y_chg":    "US 10-year yield change",
    "gold_ret":     "Gold return",
    "brent_ret":    "Brent crude return",
    "nikkei_ret":   "Nikkei 225 return",
    "hangseng_ret": "Hang Seng return",
    "usdinr_ret":   "USD/INR (rupee) return",
    "vix":          "India VIX level",
    "vix_chg":      "India VIX change",
}

# Plain-English meaning of "pushes toward UP" / "pushes toward DOWN" per feature.
FEATURE_STORY = {
    "sp500_ret":    ("US stocks rose, which usually lifts Nifty at the open",
                     "US stocks fell, which usually drags Nifty at the open"),
    "sp500_ret5":   ("US stocks have been strong over the past week",
                     "US stocks have been weak over the past week"),
    "usvix_chg":    ("US fear gauge eased, a risk-on signal",
                     "US fear gauge rose, a risk-off signal"),
    "dxy_ret":      ("the dollar weakened, which tends to help emerging markets",
                     "the dollar strengthened, which tends to hurt emerging markets"),
    "us10y_chg":    ("US bond yields fell, easing pressure on equities",
                     "US bond yields rose, adding pressure on equities"),
    "gold_ret":     ("gold's move points to a calmer risk mood",
                     "gold's move points to a risk-averse mood"),
    "brent_ret":    ("crude oil's move is mildly supportive for India",
                     "crude oil's move is mildly negative for India"),
    "nikkei_ret":   ("Japan's market moved in a supportive direction",
                     "Japan's market moved in a negative direction"),
    "hangseng_ret": ("Hong Kong's market moved in a supportive direction",
                     "Hong Kong's market moved in a negative direction"),
    "usdinr_ret":   ("the rupee's move is supportive",
                     "the rupee's move is negative"),
    "vix":          ("India VIX is at a level that has favoured gains",
                     "India VIX is at a level that has favoured losses"),
    "vix_chg":      ("India VIX fell, signalling calmer local markets",
                     "India VIX rose, signalling nervous local markets"),
}

_cache = {}


def _load():
    if "H" not in _cache:
        H = []
        with open(DATA / "history.csv", newline="") as f:
            for r in csv.DictReader(f):
                for k in ("p_up", "threshold"):
                    r[k] = float(r[k])
                r["correct"] = int(r["correct"])
                r["confident"] = int(r["confident"])
                r["year"] = int(r["date"][:4])
                for k in list(r):
                    if k.startswith("c_"):
                        r[k] = float(r[k])
                H.append(r)
        S = json.loads((DATA / "summary.json").read_text())
        try:
            hol = json.loads((DATA / "holidays.json").read_text()).get("holidays", [])
        except FileNotFoundError:
            hol = []
        _cache.update(H=H, S=S, holidays=set(hol))
    return _cache["H"], _cache["S"], _cache["holidays"]


def _mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else None


def _r(x, n=4):
    return None if x is None else round(x, n)


def reload():
    _cache.clear()


# ---------- helpers ----------
def next_trading_day(as_of: str) -> str:
    """Next weekday after `as_of`, skipping dates listed in data/holidays.json."""
    _, _, hol = _load()
    d = date.fromisoformat(as_of) + timedelta(days=1)
    while d.weekday() >= 5 or d.isoformat() in hol:
        d += timedelta(days=1)
    return d.isoformat()


def call_from(p_up, threshold, cutoff):
    gap = p_up - threshold
    lean = "UP" if gap > 0 else "DOWN"
    confident = abs(gap) >= cutoff
    strength = ("strong" if abs(gap) >= 2 * cutoff else
                "moderate" if confident else "weak")
    return {"lean": lean, "call": lean if confident else "NO CALL",
            "confident": confident, "strength": strength,
            "margin": round(gap, 4)}


def explain(contrib: dict, lean: str, p_up: float, threshold: float, confident: bool, top_n=4):
    """Rank features by how strongly they pushed the prediction, in plain English."""
    items = [(k, float(v)) for k, v in contrib.items()]
    total = sum(abs(v) for _, v in items) or 1.0
    items.sort(key=lambda kv: abs(kv[1]), reverse=True)
    drivers = []
    for k, v in items:
        up = v > 0
        drivers.append({
            "feature": k,
            "label": FEATURE_LABELS.get(k, k),
            "contribution": round(v, 4),
            "direction": "UP" if up else "DOWN",
            "share_pct": round(100 * abs(v) / total, 1),
            "text": FEATURE_STORY.get(k, ("", ""))[0 if up else 1],
        })
    top = drivers[:top_n]
    agree = [d for d in top if d["direction"] == lean]
    against = [d for d in top if d["direction"] != lean]
    head = (f"P(up) is {p_up:.1%} against a base rate of {threshold:.1%}. "
            + (f"That is far enough away for the model to call {lean}. " if confident
               else f"That is too close for a real call; the slight lean is {lean}. "))
    summary = (head
               + (f"Main reasons: {'; '.join(d['text'] for d in agree[:3])}. " if agree else "")
               + (f"Working against it: {'; '.join(d['text'] for d in against[:2])}." if against else ""))
    return {"summary": summary.strip(), "drivers": drivers}


def _row_contrib(row):
    return {c[2:]: row[c] for c in row if c.startswith("c_")}


# ---------- API payloads ----------
def snapshot():
    _, S, _ = _load()
    items = [{"name": k, **v} for k, v in S["snapshot"].items()]
    return {"as_of": S["latest"]["as_of"], "items": items,
            "note": ("Values are the last available closes. US markets and some "
                     "commodities may show 0.00% if they were closed on the latest Indian trading day.")}


def latest_prediction():
    _, S, _ = _load()
    L = S["latest"]
    c = call_from(L["p_up"], L["threshold"], L["cutoff"])
    target = next_trading_day(L["as_of"])
    ex = explain(L["contributions"], c["lean"], L["p_up"], L["threshold"], c["confident"])
    return {
        "as_of": L["as_of"], "target_date": target,
        "p_up": L["p_up"], "threshold": L["threshold"], "cutoff": L["cutoff"],
        **c, "intercept": L["intercept"], "explanation": ex,
        "what_it_predicts": "Whether Nifty 50 closes higher on the target date than it closed on the as-of date.",
        "disclaimer": "Educational project. Not investment advice.",
    }


def dashboard():
    H, S, _ = _load()
    M = S["metrics"]
    last10 = H[-10:]
    ups = sum(1 for r in last10 if r["actual"] == "UP")
    trend = "Bullish" if ups >= 7 else "Bearish" if ups <= 3 else "Sideways / mixed"
    nifty = S["snapshot"]["NIFTY 50"]
    return {
        "algorithm": {
            "name": "Regularised Logistic Regression",
            "detail": M["model"],
            "features": S["features"],
            "training": "Walk-forward: retrained every 21 trading days on all data up to that point.",
            "validation": f'{M["n_predictions"]} out-of-sample predictions, {M["period"][0]} to {M["period"][1]}.',
        },
        "prediction": latest_prediction(),
        "market_trend": {"label": trend, "recent_up_days": ups, "window": len(last10),
                         "basis": "Share of the last 10 sessions that closed higher than the previous close."},
        "nifty_movement": {"last_close": nifty["value"], "change_pct": round(nifty["change_pct"], 2)},
        "chart": {  # illustrative, not historical prices
            "type": "probability_gauge_and_drivers",
            "p_up": S["latest"]["p_up"], "threshold": S["latest"]["threshold"],
            "cutoff": S["latest"]["cutoff"],
            "contributions": S["latest"]["contributions"],
            "intercept": S["latest"]["intercept"],
        },
    }


def accuracy():
    H, S, _ = _load()
    conf = [r for r in H if r["confident"]]

    def block(rows):
        return {"n": len(rows),
                "accuracy": _r(_mean(r["correct"] for r in rows)),
                "always_up_baseline": _r(_mean(r["actual"] == "UP" for r in rows))}
    years = defaultdict(list)
    for r in H:
        years[r["year"]].append(r)
    by_year = []
    for y in sorted(years):
        g = years[y]
        gc = [r for r in g if r["confident"]]
        by_year.append({"year": y, "n": len(g),
                        "accuracy_all": _r(_mean(r["correct"] for r in g)),
                        "n_confident": len(gc),
                        "accuracy_confident": _r(_mean(r["correct"] for r in gc))})
    rolling = []
    for i in range(89, len(conf), 10):
        rolling.append({"date": conf[i]["date"],
                        "accuracy": _r(_mean(r["correct"] for r in conf[i - 89:i + 1]))})
    return {"all_days": block(H),
            "confident_days": {**block(conf), "coverage": _r(len(conf) / len(H))},
            "auc_all": S["metrics"]["auc_all"], "by_year": by_year,
            "rolling_90_confident": rolling}


def history(limit=50, offset=0, only_calls=False, result=None):
    H, _, _ = _load()
    rows = sorted(H, key=lambda r: r["date"], reverse=True)
    if only_calls:
        rows = [r for r in rows if r["confident"]]
    if result in ("correct", "wrong"):
        want = 1 if result == "correct" else 0
        rows = [r for r in rows if r["correct"] == want]
    total = len(rows)
    out = [{
        "date": r["date"], "target_date": r["target_date"], "p_up": r["p_up"],
        "threshold": r["threshold"],
        "predicted": r["predicted"] if r["confident"] else "NO CALL",
        "lean": r["predicted"], "actual": r["actual"],
        "correct": bool(r["correct"]) if r["confident"] else None,
        "lean_correct": bool(r["correct"]), "confident": bool(r["confident"]),
    } for r in rows[offset: offset + limit]]
    return {"total": total, "limit": limit, "offset": offset, "rows": out}


def history_explain(date_str):
    H, S, _ = _load()
    r = next((x for x in H if x["date"] == date_str), None)
    if r is None:
        return None
    c = call_from(r["p_up"], r["threshold"], S["latest"]["cutoff"])
    return {"date": r["date"], "target_date": r["target_date"], "p_up": r["p_up"],
            "threshold": r["threshold"], **c, "actual": r["actual"],
            "correct": bool(r["correct"]),
            "explanation": explain(_row_contrib(r), c["lean"], r["p_up"], r["threshold"], c["confident"]),
            "note": "Contributions exclude the model's intercept, which is why they need not sum exactly to the probability."}


def calendar(year=None, month=None):
    H, _, _ = _load()
    rows = H
    if year:
        rows = [r for r in rows if r["target_date"][:4] == str(year)]
    if month:
        rows = [r for r in rows if r["target_date"][5:7] == f"{int(month):02d}"]
    days = [{"date": r["target_date"], "predicted": r["predicted"], "actual": r["actual"],
             "correct": bool(r["correct"]), "confident": bool(r["confident"]),
             "p_up": r["p_up"], "made_on": r["date"]} for r in rows]
    months = sorted({d["date"][:7] for d in days})
    return {"days": days, "months": months,
            "legend": {"green": "predicted UP", "red": "predicted DOWN"}}

from __future__ import annotations

import os
from flask import Flask, jsonify, render_template, request
import pandas as pd

app = Flask(__name__)

DATA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "new_le.csv")


def _safe_round(val: float, digits: int = 2, default: float = 0.0) -> float:
    if val is None or pd.isna(val):
        return default
    return round(float(val), digits)


def load_data() -> pd.DataFrame:
    df = pd.read_csv(DATA_PATH)

    # Parse dates/times and duration from se_diff
    df["date_dt"] = pd.to_datetime(df["date"], errors="coerce")
    df["start_dt"] = pd.to_datetime(df["start"], errors="coerce")
    df["end_dt"] = pd.to_datetime(df["end"], errors="coerce")
    df["se_td"] = pd.to_timedelta(df["se_diff"], errors="coerce")
    df["se_hrs"] = df["se_td"].dt.total_seconds() / 3600.0

    # Clean labels for display
    df["task_cat"] = df["task_cat"].fillna("Uncategorized").astype(str).str.strip()
    df["satisfaction_level"] = df["strasfactory_level"]
    for col in ("personal_enjoyment", "stress_level", "satisfaction_level"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["start_hour"] = df["start_dt"].dt.hour
    df["day_of_week"] = df["date_dt"].dt.day_name()
    df["date_str"] = df["date_dt"].dt.strftime("%Y-%m-%d").fillna("Missing")

    return df


def apply_filters(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()

    cat = request.args.get("category")
    if cat and cat != "All":
        out = out[out["task_cat"] == cat]

    week_min = request.args.get("week_min", type=int)
    week_max = request.args.get("week_max", type=int)
    if week_min is not None:
        out = out[out["week"] >= week_min]
    if week_max is not None:
        out = out[out["week"] <= week_max]

    exclude_marathon = request.args.get("exclude_marathon", "false").lower() == "true"
    if exclude_marathon:
        out = out[(out["se_hrs"].isna()) | (out["se_hrs"] < 10.0)]

    return out


# -----------------------
# API Endpoints
# -----------------------
@app.route("/api/meta")
def api_meta():
    df = load_data()
    cats = sorted(df["task_cat"].unique().tolist())
    return jsonify(
        {
            "categories": cats,
            "week_min": int(df["week"].min()),
            "week_max": int(df["week"].max()),
            "date_min": df["date_dt"].min().strftime("%Y-%m-%d"),
            "date_max": df["date_dt"].max().strftime("%Y-%m-%d"),
        }
    )


@app.route("/api/summary")
def api_summary():
    df = apply_filters(load_data())
    valid_hrs = df["se_hrs"].dropna()

    return jsonify(
        {
            "total_hours": _safe_round(valid_hrs.sum(), 1) if len(valid_hrs) else 0.0,
            "task_count": int(len(df)),
            "timed_count": int(len(valid_hrs)),
            "median_hours": _safe_round(valid_hrs.median(), 2) if len(valid_hrs) else 0.0,
            "avg_hours": _safe_round(valid_hrs.mean(), 2) if len(valid_hrs) else 0.0,
            "avg_enjoyment": _safe_round(df["personal_enjoyment"].mean(), 2) if len(df) else 0.0,
            "avg_stress": _safe_round(df["stress_level"].mean(), 2) if len(df) else 0.0,
            "avg_satisfaction": _safe_round(df["satisfaction_level"].mean(), 2) if len(df) else 0.0,
        }
    )


@app.route("/api/categories")
def api_categories():
    df = apply_filters(load_data())
    if df.empty:
        return jsonify([])

    grouped = (
        df.groupby("task_cat", as_index=False)
        .agg(
            count=("id", "count"),
            total_hrs=("se_hrs", "sum"),
            avg_hrs=("se_hrs", "mean"),
            avg_enjoy=("personal_enjoyment", "mean"),
            avg_stress=("stress_level", "mean"),
            avg_sat=("satisfaction_level", "mean"),
        )
        .sort_values("total_hrs", ascending=False)
    )
    grouped = grouped.fillna(0.0).round(2)
    return jsonify(grouped.to_dict(orient="records"))


@app.route("/api/weekly")
def api_weekly():
    df = apply_filters(load_data())
    if df.empty:
        return jsonify([])

    grouped = (
        df.groupby("week", as_index=False)
        .agg(
            tasks=("id", "count"),
            total_hrs=("se_hrs", "sum"),
            avg_enjoy=("personal_enjoyment", "mean"),
            avg_stress=("stress_level", "mean"),
            avg_sat=("satisfaction_level", "mean"),
        )
        .sort_values("week")
    )
    grouped = grouped.fillna(0.0).round(2)
    return jsonify(grouped.to_dict(orient="records"))


@app.route("/api/tasks")
def api_tasks():
    df = apply_filters(load_data())
    q = request.args.get("q", "").strip().lower()
    if q:
        df = df[
            df["tasks"].str.lower().str.contains(q, na=False)
            | df["task_cat"].str.lower().str.contains(q, na=False)
        ]

    cols = [
        "id",
        "date_str",
        "week",
        "task_cat",
        "tasks",
        "se_hrs",
        "personal_enjoyment",
        "stress_level",
        "satisfaction_level",
    ]
    out = df[cols].copy()
    out["se_hrs"] = out["se_hrs"].round(2)
    out = out.astype(object).where(pd.notna(out), None)
    return jsonify(out.sort_values("id", ascending=False).to_dict(orient="records"))


# -----------------------
# Dashboard Frontend
# -----------------------
@app.route("/")
def index():
    return render_template("index.html")


if __name__ == "__main__":
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=debug, host="0.0.0.0", port=port)

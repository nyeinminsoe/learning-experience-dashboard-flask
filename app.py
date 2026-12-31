from __future__ import annotations

import os
from flask import Flask, jsonify, render_template_string, request
import pandas as pd

app = Flask(__name__)

DATA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "new_le.csv")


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
            "total_hours": round(float(valid_hrs.sum()), 1) if len(valid_hrs) else 0.0,
            "task_count": int(len(df)),
            "timed_count": int(len(valid_hrs)),
            "median_hours": round(float(valid_hrs.median()), 2) if len(valid_hrs) else 0.0,
            "avg_hours": round(float(valid_hrs.mean()), 2) if len(valid_hrs) else 0.0,
            "avg_enjoyment": round(float(df["personal_enjoyment"].mean()), 2) if len(df) else 0.0,
            "avg_stress": round(float(df["stress_level"].mean()), 2) if len(df) else 0.0,
            "avg_satisfaction": round(float(df["satisfaction_level"].mean()), 2) if len(df) else 0.0,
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
    out = out.where(pd.notnull(out), None)
    return jsonify(out.sort_values("id", ascending=False).to_dict(orient="records"))


# -----------------------
# Dashboard Frontend
# -----------------------
HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Personal Learning Experience — Field Notebook</title>
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.3/dist/chart.umd.min.js"></script>
  <style>
    :root {
      --bg: #F6F3EC;
      --surface: #EDE8DD;
      --ink: #1D2226;
      --muted: #5A656E;
      --accent: #234E42;
      --rust: #A84A28;
      --border: #D5CEBF;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: Georgia, "Times New Roman", serif;
      background: var(--bg);
      color: var(--ink);
      line-height: 1.45;
    }
    .wrap { max-width: 1200px; margin: 0 auto; padding: 24px 20px 48px; }
    header {
      border-bottom: 1.5px solid var(--ink);
      padding-bottom: 14px;
      margin-bottom: 20px;
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: flex-end;
      gap: 12px;
    }
    h1 { margin: 0; font-size: 1.75rem; font-weight: 600; letter-spacing: -0.01em; }
    .subtitle { margin: 4px 0 0; color: var(--muted); font-size: 0.92rem; font-family: system-ui, sans-serif; }
    .controls {
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      align-items: center;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 12px 14px;
      margin-bottom: 20px;
      font-family: system-ui, sans-serif;
      font-size: 0.85rem;
    }
    .controls label { display: flex; align-items: center; gap: 6px; color: var(--muted); }
    select, input[type="number"], input[type="search"] {
      background: var(--bg);
      color: var(--ink);
      border: 1px solid var(--border);
      border-radius: 4px;
      padding: 5px 8px;
      font-size: 0.85rem;
      font-family: system-ui, sans-serif;
    }
    .kpis {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
      gap: 12px;
      margin-bottom: 20px;
    }
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 14px 16px;
    }
    .kpi-label { font-family: system-ui, sans-serif; font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); }
    .kpi-val { font-size: 1.6rem; font-weight: 600; margin-top: 4px; color: var(--ink); }
    .kpi-sub { font-family: system-ui, sans-serif; font-size: 0.76rem; color: var(--muted); margin-top: 2px; }
    .grid-2 {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(380px, 1fr));
      gap: 16px;
      margin-bottom: 16px;
    }
    .card h2 {
      margin: 0 0 10px;
      font-size: 1.05rem;
      font-weight: 600;
      border-bottom: 1px solid var(--border);
      padding-bottom: 6px;
    }
    .chart-box { position: relative; height: 290px; }
    .table-wrap { overflow-x: auto; margin-top: 10px; }
    table {
      width: 100%;
      border-collapse: collapse;
      font-family: system-ui, sans-serif;
      font-size: 0.82rem;
    }
    th, td {
      text-align: left;
      padding: 8px 10px;
      border-bottom: 1px solid var(--border);
      vertical-align: top;
    }
    th { color: var(--muted); font-weight: 600; font-size: 0.74rem; text-transform: uppercase; letter-spacing: 0.04em; }
    .badge {
      display: inline-block;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 3px;
      padding: 2px 6px;
      font-size: 0.74rem;
      white-space: nowrap;
    }
    .note { font-family: system-ui, sans-serif; font-size: 0.78rem; color: var(--muted); margin-top: 8px; }
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <div>
        <h1>Personal Learning Experience Log</h1>
        <p class="subtitle" id="dateRange">Loading dataset metadata…</p>
      </div>
      <div class="subtitle">Flask API · Live Filtered View</div>
    </header>

    <div class="controls">
      <label>Category
        <select id="catSelect"><option value="All">All categories</option></select>
      </label>
      <label>Week from
        <input id="weekMin" type="number" min="1" max="26" value="1" style="width:64px" />
      </label>
      <label>to
        <input id="weekMax" type="number" min="1" max="26" value="26" style="width:64px" />
      </label>
      <label>
        <input id="excludeMarathon" type="checkbox" />
        Exclude marathon sessions (&ge; 10 hrs)
      </label>
      <label style="margin-left:auto;">Search tasks
        <input id="searchInput" type="search" placeholder="e.g. air pollution, ESG…" />
      </label>
    </div>

    <div class="kpis">
      <div class="card">
        <div class="kpi-label">Total Hours Logged</div>
        <div class="kpi-val" id="kpiHours">—</div>
        <div class="kpi-sub" id="kpiTimed">—</div>
      </div>
      <div class="card">
        <div class="kpi-label">Tasks Completed</div>
        <div class="kpi-val" id="kpiTasks">—</div>
        <div class="kpi-sub" id="kpiMedian">—</div>
      </div>
      <div class="card">
        <div class="kpi-label">Avg Enjoyment</div>
        <div class="kpi-val" id="kpiEnjoy">—</div>
        <div class="kpi-sub">out of 10</div>
      </div>
      <div class="card">
        <div class="kpi-label">Avg Stress</div>
        <div class="kpi-val" id="kpiStress" style="color:var(--rust);">—</div>
        <div class="kpi-sub">out of 10</div>
      </div>
      <div class="card">
        <div class="kpi-label">Avg Satisfaction</div>
        <div class="kpi-val" id="kpiSat" style="color:var(--accent);">—</div>
        <div class="kpi-sub">out of 10</div>
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <h2>Total Hours by Task Category</h2>
        <div class="chart-box"><canvas id="catChart"></canvas></div>
      </div>
      <div class="card">
        <h2>Weekly Hours &amp; Well-being Trend</h2>
        <div class="chart-box"><canvas id="weekChart"></canvas></div>
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <h2>Energy Matrix: Stress vs. Enjoyment by Category</h2>
        <div class="chart-box"><canvas id="quadChart"></canvas></div>
        <div class="note">Bubble size represents total hours spent in each category.</div>
      </div>
      <div class="card">
        <h2>Average Ratings by Category</h2>
        <div class="chart-box"><canvas id="ratingChart"></canvas></div>
      </div>
    </div>

    <div class="card">
      <h2>Task Explorer</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Date</th>
              <th>Wk</th>
              <th>Category</th>
              <th>Task</th>
              <th>Hrs</th>
              <th>Enjoy</th>
              <th>Stress</th>
              <th>Sat</th>
            </tr>
          </thead>
          <tbody id="taskBody"></tbody>
        </table>
      </div>
      <div class="note">Data audit note: <code>id=60</code> is missing timestamps (<code>se_hrs</code> blank), <code>id=55</code> is labeled <em>Uncategorized</em>, and <code>id=14</code> overnight wrap is already reconciled via <code>se_diff</code>.</div>
    </div>
  </div>

  <script>
    const PALETTE = {
      ink: '#1D2226',
      spruce: '#234E42',
      rust: '#A84A28',
      slate: '#5A656E',
      border: '#D5CEBF',
      sand: '#C9B99B'
    };

    let catChart, weekChart, quadChart, ratingChart;

    function buildQuery() {
      const params = new URLSearchParams({
        category: document.getElementById('catSelect').value,
        week_min: document.getElementById('weekMin').value,
        week_max: document.getElementById('weekMax').value,
        exclude_marathon: document.getElementById('excludeMarathon').checked ? 'true' : 'false'
      });
      const q = document.getElementById('searchInput').value.trim();
      if (q) params.set('q', q);
      return params.toString();
    }

    async function initMeta() {
      const meta = await fetch('/api/meta').then(r => r.json());
      document.getElementById('dateRange').textContent =
        `${meta.date_min} to ${meta.date_max} · Weeks ${meta.week_min}–${meta.week_max}`;
      const sel = document.getElementById('catSelect');
      meta.categories.forEach(c => {
        const opt = document.createElement('option');
        opt.value = c; opt.textContent = c;
        sel.appendChild(opt);
      });
      document.getElementById('weekMin').value = meta.week_min;
      document.getElementById('weekMax').value = meta.week_max;
    }

    function destroyCharts() {
      [catChart, weekChart, quadChart, ratingChart].forEach(c => c && c.destroy());
    }

    async function refreshAll() {
      const qs = buildQuery();
      const [summary, cats, weekly, tasks] = await Promise.all([
        fetch(`/api/summary?${qs}`).then(r => r.json()),
        fetch(`/api/categories?${qs}`).then(r => r.json()),
        fetch(`/api/weekly?${qs}`).then(r => r.json()),
        fetch(`/api/tasks?${qs}`).then(r => r.json()),
      ]);

      document.getElementById('kpiHours').textContent = `${summary.total_hours} hr`;
      document.getElementById('kpiTimed').textContent = `${summary.timed_count} timed entries`;
      document.getElementById('kpiTasks').textContent = summary.task_count;
      document.getElementById('kpiMedian').textContent = `median ${summary.median_hours} hr · mean ${summary.avg_hours} hr`;
      document.getElementById('kpiEnjoy').textContent = summary.avg_enjoyment;
      document.getElementById('kpiStress').textContent = summary.avg_stress;
      document.getElementById('kpiSat').textContent = summary.avg_satisfaction;

      destroyCharts();

      catChart = new Chart(document.getElementById('catChart'), {
        type: 'bar',
        data: {
          labels: cats.map(d => d.task_cat),
          datasets: [{
            label: 'Total Hours',
            data: cats.map(d => d.total_hrs),
            backgroundColor: PALETTE.spruce,
            borderRadius: 3
          }]
        },
        options: {
          indexAxis: 'y',
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: { x: { grid: { color: PALETTE.border } }, y: { grid: { display: false } } }
        }
      });

      weekChart = new Chart(document.getElementById('weekChart'), {
        type: 'bar',
        data: {
          labels: weekly.map(d => `W${d.week}`),
          datasets: [
            {
              type: 'bar',
              label: 'Hours',
              data: weekly.map(d => d.total_hrs),
              backgroundColor: 'rgba(35, 78, 66, 0.28)',
              borderColor: PALETTE.spruce,
              borderWidth: 1,
              yAxisID: 'y'
            },
            {
              type: 'line',
              label: 'Satisfaction',
              data: weekly.map(d => d.avg_sat),
              borderColor: PALETTE.spruce,
              backgroundColor: PALETTE.spruce,
              tension: 0.25,
              yAxisID: 'y1'
            },
            {
              type: 'line',
              label: 'Stress',
              data: weekly.map(d => d.avg_stress),
              borderColor: PALETTE.rust,
              backgroundColor: PALETTE.rust,
              tension: 0.25,
              yAxisID: 'y1'
            }
          ]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          scales: {
            y: { position: 'left', title: { display: true, text: 'Hours' }, grid: { color: PALETTE.border } },
            y1: { position: 'right', min: 0, max: 10, title: { display: true, text: 'Score (0–10)' }, grid: { display: false } }
          }
        }
      });

      quadChart = new Chart(document.getElementById('quadChart'), {
        type: 'bubble',
        data: {
          datasets: cats.map((d, i) => ({
            label: d.task_cat,
            data: [{ x: d.avg_stress, y: d.avg_enjoy, r: Math.max(6, Math.sqrt(d.total_hrs) * 2.6) }],
            backgroundColor: i % 2 === 0 ? 'rgba(35, 78, 66, 0.65)' : 'rgba(168, 74, 40, 0.60)',
            borderColor: PALETTE.ink,
            borderWidth: 1
          }))
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: {
            x: { min: 2, max: 7, title: { display: true, text: 'Avg Stress Level' }, grid: { color: PALETTE.border } },
            y: { min: 4, max: 8.5, title: { display: true, text: 'Avg Enjoyment Level' }, grid: { color: PALETTE.border } }
          }
        }
      });

      ratingChart = new Chart(document.getElementById('ratingChart'), {
        type: 'bar',
        data: {
          labels: cats.map(d => d.task_cat),
          datasets: [
            { label: 'Enjoyment', data: cats.map(d => d.avg_enjoy), backgroundColor: PALETTE.slate },
            { label: 'Stress', data: cats.map(d => d.avg_stress), backgroundColor: PALETTE.rust },
            { label: 'Satisfaction', data: cats.map(d => d.avg_sat), backgroundColor: PALETTE.spruce }
          ]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          scales: {
            y: { min: 0, max: 10, grid: { color: PALETTE.border } },
            x: { ticks: { autoSkip: false, maxRotation: 30, minRotation: 15 }, grid: { display: false } }
          }
        }
      });

      const tbody = document.getElementById('taskBody');
      tbody.innerHTML = tasks.map(t => `
        <tr>
          <td>${t.id}</td>
          <td>${t.date_str}</td>
          <td>${t.week}</td>
          <td><span class="badge">${t.task_cat}</span></td>
          <td>${t.tasks}</td>
          <td>${t.se_hrs !== null ? t.se_hrs : '—'}</td>
          <td>${t.personal_enjoyment}</td>
          <td>${t.stress_level}</td>
          <td>${t.satisfaction_level}</td>
        </tr>
      `).join('');
    }

    ['catSelect', 'weekMin', 'weekMax', 'excludeMarathon'].forEach(id => {
      document.getElementById(id).addEventListener('change', refreshAll);
    });
    document.getElementById('searchInput').addEventListener('input', refreshAll);

    initMeta().then(refreshAll);
  </script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
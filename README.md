# Learning Experience Dashboard (Flask API)

An interactive, data-driven web dashboard analyzing 26 weeks of personal learning experience data (209 total hours across 65 logged entries, `2025-06-29` to `2026-01-11`) from a 6-month internship. Built with a Flask JSON API backend, a decoupled `templates/` + `static/` frontend, and Chart.js visualizations styled with a tactile **Field Notebook** aesthetic.

- **Live Demo:** [https://learning-experience-dashboard.onrender.com/](https://learning-experience-dashboard.onrender.com/)
- **Companion App:** Flask API + Chart.js evolution of the original Streamlit build ([`Learning Experience Dashboard`](https://github.com/nyeinminsoe/learning-experience-dashboard)).

## Features

- **Summary KPIs:** Total logged hours, timed entry counts, task counts, median/mean duration, and average Enjoyment, Stress, and Satisfaction ratings (0–10).
- **Category Breakdown:** Interactive horizontal bar chart of total hours across task categories (e.g., *Skill Acquisition & Courses*, *Academic Writing & Literature*, *Research & Academic Operations*, *Data Design & Analytics*, *Seminars & Knowledge Sharing*, *Communications & Advocacy*, *Admin & Onboarding*).
- **Weekly Trends:** Combo chart tracking weekly hours alongside Satisfaction and Stress across Weeks 1–26.
- **Well-being Correlations:** Bubble matrix comparing Stress vs. Enjoyment by category, sized by total hours, plus grouped category rating charts.
- **Task Explorer:** Filterable and searchable log view supporting category, week range, marathon exclusion (`>= 10` hours), and keyword queries.
- **Data Cleaning Pipeline:** Parses `se_diff` durations, reconciles overnight wrap entries (`id=14`), normalizes missing categories (`id=55` as *Uncategorized*), and surfaces missing-timestamp notes (`id=60`).

## Tech Stack

- **Backend:** Python, Flask, Pandas, Gunicorn
- **Frontend:** Jinja2 HTML templates, CSS custom properties (Field Notebook palette), Chart.js
- **Deployment:** Render (Free Tier Web Service, single-worker Gunicorn setup)

## Project Structure

```text
learning-experience-dashboard-flask-api/
├── app.py                  # Flask server, CSV parsing/filtering, and API routes
├── new_le.csv              # Cleaned 26-week learning experience dataset
├── requirements.txt        # Python dependencies (flask, pandas, gunicorn)
├── Procfile                # Production start command for Gunicorn
├── .gitignore              # Ignored local/cache files
├── README.md               # Project documentation
├── templates/
│   └── index.html          # Dashboard layout and Chart.js mount points
└── static/
    ├── css/
    │   └── notebook.css    # Field Notebook theme and layout styles
    └── js/
        └── dashboard.js    # Query builder, API client, and chart rendering

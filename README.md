# Learning Experience Dashboard (Flask API)

An interactive, data-driven web dashboard analyzing 26 weeks of personal learning experience data (209 total hours across 65 logged entries) from a 6-month internship. Built with a Flask backend API, a refined CSV parsing pipeline, and Chart.js visualizations styled with a tactile **Field Notebook** aesthetic.

> **Companion App:** This repository is the Flask API + Chart.js evolution of the original Streamlit build ([`dtec_final_personal_story`](https://github.com/nyeinminsoe/dtec_final_personal_story)).

## Features

- **Summary KPIs:** Total logged hours, entry counts, and duration metrics powered by `se_diff`.
- **Category Breakdown:** Interactive visualization of total hours across task categories.
- **Weekly Trends:** Time-series view tracking learning hours over 26 weeks.
- **Well-being Correlations:** Exploratory comparison of Stress vs. Enjoyment across tasks.
- **Task Explorer:** Filterable and searchable log view for inspecting individual entries.
- **Data Cleaning Pipeline:** Handles overnight duration calculations and missing timestamps/categories from `new_le.csv`.

## Tech Stack

- **Backend:** Python, Flask, Pandas, Gunicorn
- **Frontend:** HTML, CSS (Field Notebook palette), Chart.js
- **Deployment:** Render (Free Tier Web Service)

## Project Structure

```text
learning-experience-dashboard-flask-api/
├── app.py              # Flask server, data pipeline, and API routes
├── new_le.csv          # Cleaned 26-week learning experience dataset
├── requirements.txt    # Python dependencies (flask, pandas, gunicorn)
├── Procfile            # Production start command for Gunicorn
├── .gitignore          # Ignored local/cache files
└── README.md           # Project documentation

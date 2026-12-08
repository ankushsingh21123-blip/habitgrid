# HabitGrid

Full-stack habit tracker: Flask API, SQLite database and a single-page frontend (plain HTML/CSS/JavaScript served by the same app). Add habits, check in once per day, see a 14-day grid and the current streak.

Built as a practice project for a full stack internship application. AI-assisted, demo data only, no accounts, not a production system.

Endpoints: `GET /`, `GET /api/health`, `GET/POST /api/habits`, `POST /api/habits/<id>/checkin`, `DELETE /api/habits/<id>`.

Run: `pip install flask pytest && python -m pytest -q && python app.py`

On the free Vercel deploy the SQLite file is in `/tmp`, so data resets when the instance recycles.

# HabitGrid

Full-stack habit tracker: Flask API, SQLite database and a single-page frontend (plain HTML/CSS/JavaScript served by the same app). Add habits, check in once per day, see a 14-day grid and the current streak.

Built as a practice project for a full stack internship application. AI-assisted, demo data only, no accounts, not a production system.

Endpoints: `GET /`, `GET /api/health`, `GET/POST /api/habits`, `POST /api/habits/<id>/checkin`, `DELETE /api/habits/<id>`.

Run: `pip install flask pytest && python -m pytest -q && python app.py`

On the free Vercel deploy the SQLite file is in `/tmp`, so data resets when the instance recycles.

## Check the tracker locally

With Flask, Playwright and Google Chrome available, run `python check_browser.py`. It starts a loopback server with its own temporary SQLite database. At 320, 390 and 1280 pixels the test adds a fictional 40-character habit by keyboard, checks the 14-day grid, records a check-in, reloads and deletes the test habit.

The server uses its calendar date for check-ins. Existing databases keep their rows and initialise an ID counter from the highest active habit on first add or deletion. Within that database, deleting a habit and creating another keeps stale requests from targeting the replacement. The counter resets if the demo database is recreated. Use fictional habits only on a shared demo.

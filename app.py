"""HabitGrid: full-stack habit tracker (Flask API + SQLite + single-page frontend).

Add habits, check in once per day, see a 14-day grid and the current streak.
Synthetic demo only, no accounts. AI-assisted practice project.
"""
import os
import sqlite3
import tempfile
from datetime import date, timedelta
from flask import Flask, g, jsonify, request, Response
from page import PAGE


def streak(days, today):
    s, d = 0, today
    if d.isoformat() not in days:
        d -= timedelta(days=1)
    while d.isoformat() in days:
        s += 1
        d -= timedelta(days=1)
    return s


def create_app(db_path=None, today_fn=date.today):
    app = Flask(__name__)
    app.config["DB_PATH"] = db_path or os.environ.get("HABITGRID_DB", os.path.join(tempfile.gettempdir(), "habitgrid.db"))

    def db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DB_PATH"])
            g.db.row_factory = sqlite3.Row
            g.db.executescript(
                "CREATE TABLE IF NOT EXISTS habits(id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);"
                "CREATE TABLE IF NOT EXISTS checkins(habit_id INTEGER NOT NULL, day TEXT NOT NULL, PRIMARY KEY(habit_id, day));"
                "CREATE TABLE IF NOT EXISTS habit_sequence(slot INTEGER PRIMARY KEY CHECK(slot=1), last_id INTEGER NOT NULL);")
        return g.db

    @app.teardown_appcontext
    def close(_e):
        c = g.pop("db", None)
        if c is not None:
            c.close()

    def err(m, code=400):
        return jsonify({"error": m}), code

    def view(row, t):
        days = {r["day"] for r in db().execute("SELECT day FROM checkins WHERE habit_id=?", (row["id"],))}
        last14 = [(t - timedelta(days=13 - i)).isoformat() in days for i in range(14)]
        return {"id": row["id"], "name": row["name"], "streak": streak(days, t),
                "done_today": t.isoformat() in days, "last14": last14}

    @app.get("/")
    def index():
        return Response(PAGE, mimetype="text/html")

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "service": "habitgrid"})

    @app.get("/api/habits")
    def list_habits():
        today = today_fn()
        return jsonify([view(r, today) for r in db().execute("SELECT * FROM habits ORDER BY id")])

    @app.post("/api/habits")
    def add_habit():
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or not isinstance(data.get("name"), str):
            return err("name must be a string")
        name = data["name"].strip()
        if not name or len(name) > 40:
            return err("name required (max 40 chars)")
        try:
            # Never reuse a deleted ID. A stale tab may still submit an action
            # for it. Seed from existing rows without rebuilding old databases.
            conn = db()
            with conn:
                conn.execute("INSERT OR IGNORE INTO habit_sequence SELECT 1, COALESCE(MAX(id), 0) FROM habits")
                conn.execute("UPDATE habit_sequence SET last_id = last_id + 1 WHERE slot=1")
                cur = conn.execute("INSERT INTO habits(id, name) SELECT last_id, ? FROM habit_sequence WHERE slot=1",
                                   (name,))
        except sqlite3.IntegrityError:
            return err("habit already exists", 409)
        return jsonify({"id": cur.lastrowid, "name": name}), 201

    @app.post("/api/habits/<int:hid>/checkin")
    def checkin(hid):
        conn = db()
        try:
            with conn:
                conn.execute("BEGIN IMMEDIATE")
                row = conn.execute("SELECT * FROM habits WHERE id=?", (hid,)).fetchone()
                if row is None:
                    return err("not found", 404)
                today = today_fn()
                conn.execute("INSERT INTO checkins(habit_id,day) VALUES (?,?)", (hid, today.isoformat()))
                result = view(row, today)
        except sqlite3.IntegrityError:
            return err("already checked in today", 409)
        return jsonify(result), 201

    @app.delete("/api/habits/<int:hid>")
    def delete(hid):
        # A deletion can be the first operation after upgrading an old store.
        db().execute("INSERT OR IGNORE INTO habit_sequence SELECT 1, COALESCE(MAX(id), 0) FROM habits")
        db().execute("DELETE FROM checkins WHERE habit_id=?", (hid,))
        cur = db().execute("DELETE FROM habits WHERE id=?", (hid,))
        db().commit()
        return (jsonify({"deleted": hid}) if cur.rowcount else err("not found", 404))

    return app


app = create_app()

if __name__ == "__main__":
    app.run()

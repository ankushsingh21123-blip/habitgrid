"""HabitGrid: full-stack habit tracker (Flask API + SQLite + single-page frontend).

Add habits, check in once per day, see a 14-day grid and the current streak.
Synthetic demo only, no accounts. AI-assisted practice project.
"""
import os
import sqlite3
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
    app.config["DB_PATH"] = db_path or os.environ.get("HABITGRID_DB", "/tmp/habitgrid.db")

    def db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DB_PATH"])
            g.db.row_factory = sqlite3.Row
            g.db.executescript(
                "CREATE TABLE IF NOT EXISTS habits(id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);"
                "CREATE TABLE IF NOT EXISTS checkins(habit_id INTEGER NOT NULL, day TEXT NOT NULL, PRIMARY KEY(habit_id, day));")
        return g.db

    @app.teardown_appcontext
    def close(_e):
        c = g.pop("db", None)
        if c is not None:
            c.close()

    def err(m, code=400):
        return jsonify({"error": m}), code

    def view(row):
        t = today_fn()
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
        return jsonify([view(r) for r in db().execute("SELECT * FROM habits ORDER BY id")])

    @app.post("/api/habits")
    def add_habit():
        name = str((request.get_json(silent=True) or {}).get("name", "")).strip()
        if not name or len(name) > 40:
            return err("name required (max 40 chars)")
        try:
            cur = db().execute("INSERT INTO habits(name) VALUES (?)", (name,))
            db().commit()
        except sqlite3.IntegrityError:
            return err("habit already exists", 409)
        return jsonify({"id": cur.lastrowid, "name": name}), 201

    @app.post("/api/habits/<int:hid>/checkin")
    def checkin(hid):
        if not db().execute("SELECT 1 FROM habits WHERE id=?", (hid,)).fetchone():
            return err("not found", 404)
        try:
            db().execute("INSERT INTO checkins(habit_id,day) VALUES (?,?)", (hid, today_fn().isoformat()))
            db().commit()
        except sqlite3.IntegrityError:
            return err("already checked in today", 409)
        row = db().execute("SELECT * FROM habits WHERE id=?", (hid,)).fetchone()
        return jsonify(view(row)), 201

    @app.delete("/api/habits/<int:hid>")
    def delete(hid):
        db().execute("DELETE FROM checkins WHERE habit_id=?", (hid,))
        cur = db().execute("DELETE FROM habits WHERE id=?", (hid,))
        db().commit()
        return (jsonify({"deleted": hid}) if cur.rowcount else err("not found", 404))

    return app


app = create_app()

if __name__ == "__main__":
    app.run()

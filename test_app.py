from datetime import date, timedelta
import pytest
from app import create_app, streak


@pytest.fixture()
def c(tmp_path):
    return create_app(str(tmp_path / "t.db")).test_client()


def test_health_and_page(c):
    assert c.get("/api/health").get_json()["status"] == "ok"
    r = c.get("/")
    assert r.status_code == 200 and b"HabitGrid" in r.data


def test_add_and_duplicate(c):
    assert c.post("/api/habits", json={"name": "Read"}).status_code == 201
    assert c.post("/api/habits", json={"name": "Read"}).status_code == 409
    assert c.post("/api/habits", json={"name": " "}).status_code == 400
    assert c.post("/api/habits", json={"name": "x" * 41}).status_code == 400


def test_checkin_once_per_day(c):
    hid = c.post("/api/habits", json={"name": "Run"}).get_json()["id"]
    r = c.post(f"/api/habits/{hid}/checkin")
    assert r.status_code == 201 and r.get_json()["streak"] == 1 and r.get_json()["done_today"]
    assert c.post(f"/api/habits/{hid}/checkin").status_code == 409
    assert c.post("/api/habits/99/checkin").status_code == 404


def test_list_grid_shape(c):
    c.post("/api/habits", json={"name": "Run"})
    h = c.get("/api/habits").get_json()[0]
    assert len(h["last14"]) == 14 and h["streak"] == 0 and not h["done_today"]


def test_streak_logic():
    t = date(2026, 12, 8)
    d = lambda n: (t - timedelta(days=n)).isoformat()
    assert streak({d(0), d(1), d(2)}, t) == 3
    assert streak({d(1), d(2)}, t) == 2
    assert streak({d(2)}, t) == 0
    assert streak(set(), t) == 0


def test_streak_in_app_with_fixed_clock(tmp_path):
    base = date(2026, 12, 8)
    days = {"d": base}
    cl = create_app(str(tmp_path / "x.db"), today_fn=lambda: days["d"]).test_client()
    hid = cl.post("/api/habits", json={"name": "Read"}).get_json()["id"]
    for i in range(3):
        days["d"] = base + timedelta(days=i)
        cl.post(f"/api/habits/{hid}/checkin")
    assert cl.get("/api/habits").get_json()[0]["streak"] == 3
    days["d"] = base + timedelta(days=5)
    assert cl.get("/api/habits").get_json()[0]["streak"] == 0


def test_delete(c):
    hid = c.post("/api/habits", json={"name": "Run"}).get_json()["id"]
    assert c.delete(f"/api/habits/{hid}").status_code == 200
    assert c.delete(f"/api/habits/{hid}").status_code == 404
    assert c.get("/api/habits").get_json() == []


def test_stale_actions_cannot_target_a_new_habit(c):
    first = c.post("/api/habits", json={"name": "Read"}).get_json()["id"]
    assert c.delete(f"/api/habits/{first}").status_code == 200
    second = c.post("/api/habits", json={"name": "Write"}).get_json()["id"]
    assert c.post(f"/api/habits/{first}/checkin").status_code == 404
    assert c.delete(f"/api/habits/{first}").status_code == 404
    row, = c.get("/api/habits").get_json()
    assert row["id"] == second and not row["done_today"]


def test_existing_id_survives_upgrade_and_is_never_reused(tmp_path):
    import sqlite3
    from contextlib import closing
    path = tmp_path / "existing.db"
    with closing(sqlite3.connect(path)) as db:
        db.execute("CREATE TABLE habits(id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE)")
        db.execute("INSERT INTO habits VALUES (17, 'Read')")
        db.commit()
    c = create_app(str(path)).test_client()
    assert c.get("/api/habits").get_json()[0]["id"] == 17
    assert c.delete("/api/habits/17").status_code == 200
    reopened = create_app(str(path)).test_client()
    assert reopened.post("/api/habits", json={"name": "New"}).get_json()["id"] > 17


def test_checkin_uses_a_single_calendar_day(tmp_path):
    dates = iter([date(2026, 12, 31), date(2027, 1, 1)])
    c = create_app(str(tmp_path / "midnight.db"), today_fn=lambda: next(dates)).test_client()
    hid = c.post("/api/habits", json={"name": "Read"}).get_json()["id"]
    assert c.post(f"/api/habits/{hid}/checkin").get_json()["done_today"]
    assert not c.get("/api/habits").get_json()[0]["done_today"]


def test_bad_name_types(c):
    for payload in [None, ["Run"], {"name": None}, {"name": 5}]:
        assert c.post("/api/habits", json=payload).status_code == 400
    assert not c.get("/api/habits").get_json()

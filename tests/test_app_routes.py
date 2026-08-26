import sqlite3
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest


VISIBLE_SMOKE_ROUTES = (
    "home", "progress", "support", "care", "about", "checkin", "sos",
    "profile", "plan", "nutrition", "human_help", "patterns", "weekly",
    "medical_help", "post_use", "demo_settings",
)
APP_FILE = Path(__file__).resolve().parents[1] / "app.py"


@pytest.mark.parametrize("route", VISIBLE_SMOKE_ROUTES)
def test_visible_route_has_no_uncaught_exception(route, tmp_path, monkeypatch):
    database = tmp_path / "route-smoke.db"
    monkeypatch.setenv("OPORA_DB_FILE", str(database))

    # Skip onboarding through the same persisted setting the application reads.
    bootstrap = AppTest.from_file(APP_FILE, default_timeout=15).run()
    assert not bootstrap.exception
    with sqlite3.connect(database) as conn:
        conn.execute(
            "INSERT INTO app_settings(key,value) VALUES('onboarding_complete','1') "
            "ON CONFLICT(key) DO UPDATE SET value='1'"
        )

    app = AppTest.from_file(APP_FILE, default_timeout=15)
    app.session_state["page"] = route
    app.run()
    assert not app.exception, f"{route}: {app.exception}"


@pytest.mark.parametrize("route", ("progress", "weekly", "achievements", "patterns"))
def test_progress_family_demo_routes_need_no_real_history(route, tmp_path, monkeypatch):
    database = tmp_path / "empty-demo.db"
    monkeypatch.setenv("OPORA_DB_FILE", str(database))
    bootstrap = AppTest.from_file(APP_FILE, default_timeout=15).run()
    assert not bootstrap.exception
    with sqlite3.connect(database) as conn:
        conn.executemany(
            "INSERT INTO app_settings(key,value) VALUES(?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (("onboarding_complete", "1"), ("demo_mode", "1")),
        )

    app = AppTest.from_file(APP_FILE, default_timeout=15)
    app.session_state["page"] = route
    app.run()
    assert not app.exception, f"{route}: {app.exception}"
    with sqlite3.connect(database) as conn:
        assert conn.execute("SELECT COUNT(*) FROM checkins").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM use_episodes").fetchone()[0] == 0

"""Persistence and calculations for the neutral post-use flow.

The module is UI-independent so that history changes can be tested without
starting Streamlit. Dates are calendar dates; episode details remain optional.
"""

import json
from datetime import date, datetime, timedelta


def create_post_use_tables(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sobriety_periods (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            start_date TEXT NOT NULL,
            end_date TEXT,
            duration_days INTEGER,
            is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
            end_reason TEXT
        )
    """)
    conn.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS one_active_sobriety_period
        ON sobriety_periods(is_active) WHERE is_active = 1
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS use_episodes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            occurred_at TEXT NOT NULL,
            triggers_json TEXT NOT NULL DEFAULT '[]',
            circumstances TEXT,
            craving_before INTEGER,
            stress_before INTEGER,
            mood_before INTEGER,
            sleep_hours REAL,
            support_attempts_json TEXT NOT NULL DEFAULT '[]',
            comment TEXT,
            next_actions_json TEXT NOT NULL DEFAULT '[]',
            created_at TEXT NOT NULL,
            followup_completed_at TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS post_use_checkins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            episode_id INTEGER NOT NULL UNIQUE,
            created_at TEXT NOT NULL,
            wellbeing INTEGER,
            mood INTEGER,
            stress INTEGER,
            craving INTEGER,
            needs_help TEXT,
            FOREIGN KEY(episode_id) REFERENCES use_episodes(id)
        )
    """)


def migrate_legacy_start(conn):
    """Copy the legacy current start into period history once, without deleting it."""
    create_post_use_tables(conn)
    if conn.execute("SELECT COUNT(*) FROM sobriety_periods").fetchone()[0]:
        return
    row = conn.execute("SELECT start_date FROM sobriety_profile WHERE id=1").fetchone()
    if row:
        conn.execute(
            "INSERT INTO sobriety_periods(start_date, is_active) VALUES (?, 1)", row,
        )


def set_active_period(conn, start_date):
    """Update/create the active period while preserving every completed period."""
    if start_date > date.today():
        raise ValueError("sobriety start date cannot be in the future")
    value = start_date.isoformat()
    active = conn.execute(
        "SELECT id FROM sobriety_periods WHERE is_active=1"
    ).fetchone()
    if active:
        conn.execute(
            "UPDATE sobriety_periods SET start_date=? WHERE id=?", (value, active[0])
        )
    else:
        conn.execute(
            "INSERT INTO sobriety_periods(start_date, is_active) VALUES (?, 1)", (value,)
        )
    conn.execute("""INSERT INTO sobriety_profile(id, start_date) VALUES (1, ?)
                    ON CONFLICT(id) DO UPDATE SET start_date=excluded.start_date""", (value,))


def record_use_episode(conn, data, start_new_series=True, new_start_date=None):
    """Store an episode and close the active period in one transaction.

    No history row is deleted. A same-day new period intentionally displays as
    zero completed days while previous periods remain visible.
    """
    occurred_at = data["occurred_at"]
    if isinstance(occurred_at, date) and not isinstance(occurred_at, datetime):
        occurred_at = datetime.combine(occurred_at, datetime.min.time())
    episode_day = occurred_at.date()
    if episode_day > date.today():
        raise ValueError("use episode cannot be in the future")
    if new_start_date and new_start_date > date.today():
        raise ValueError("new sobriety period cannot start in the future")
    active = conn.execute(
        "SELECT id, start_date FROM sobriety_periods WHERE is_active=1"
    ).fetchone()
    if active:
        start = date.fromisoformat(active[1])
        end = max(episode_day - timedelta(days=1), start - timedelta(days=1))
        duration = max((episode_day - start).days, 0)
        conn.execute(
            """UPDATE sobriety_periods SET end_date=?, duration_days=?, is_active=0,
               end_reason=? WHERE id=?""",
            (end.isoformat(), duration, data.get("end_reason") or None, active[0]),
        )
    cursor = conn.execute("""
        INSERT INTO use_episodes(
            occurred_at, triggers_json, circumstances, craving_before,
            stress_before, mood_before, sleep_hours, support_attempts_json,
            comment, next_actions_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        occurred_at.isoformat(timespec="minutes"),
        json.dumps(data.get("triggers", []), ensure_ascii=False),
        (data.get("circumstances") or "").strip(), data.get("craving_before"),
        data.get("stress_before"), data.get("mood_before"), data.get("sleep_hours"),
        json.dumps(data.get("support_attempts", []), ensure_ascii=False),
        (data.get("comment") or "").strip(),
        json.dumps(data.get("next_actions", []), ensure_ascii=False),
        datetime.now().isoformat(timespec="seconds"),
    ))
    if start_new_series:
        new_start = new_start_date or episode_day
        set_active_period(conn, new_start)
    return cursor.lastrowid


def load_periods(conn):
    rows = conn.execute("""SELECT id, start_date, end_date, duration_days,
        is_active, end_reason FROM sobriety_periods
        ORDER BY start_date DESC, id DESC""").fetchall()
    keys = ("id", "start_date", "end_date", "duration_days", "is_active", "end_reason")
    return [dict(zip(keys, row)) for row in rows]


def sobriety_metrics(conn, today=None):
    today = today or date.today()
    periods = load_periods(conn)
    active = next((p for p in periods if p["is_active"]), None)
    completed = [p for p in periods if not p["is_active"]]
    current = max((today - date.fromisoformat(active["start_date"])).days, 0) if active else None
    previous = completed[0]["duration_days"] if completed else None
    window_start = today - timedelta(days=29)
    sober_dates = set()
    for period in periods:
        start = max(date.fromisoformat(period["start_date"]), window_start)
        raw_end = today if period["is_active"] else date.fromisoformat(period["end_date"])
        end = min(raw_end, today)
        while start <= end:
            sober_dates.add(start)
            start += timedelta(days=1)
    episode_rows = conn.execute(
        "SELECT occurred_at FROM use_episodes WHERE occurred_at>=? AND occurred_at<?",
        (window_start.isoformat(), (today + timedelta(days=1)).isoformat()),
    ).fetchall()
    for (occurred_at,) in episode_rows:
        sober_dates.discard(datetime.fromisoformat(occurred_at).date())
    return {"current_days": current, "last_30_days": len(sober_dates),
            "previous_days": previous, "active_start": active["start_date"] if active else None}


def pending_next_day_episode(conn, today=None):
    today = today or date.today()
    row = conn.execute("""SELECT e.id, e.occurred_at FROM use_episodes e
        LEFT JOIN post_use_checkins c ON c.episode_id=e.id
        WHERE c.id IS NULL ORDER BY e.occurred_at DESC LIMIT 1""").fetchone()
    if not row:
        return None
    occurred = datetime.fromisoformat(row[1]).date()
    return row[0] if occurred < today <= occurred + timedelta(days=7) else None


def save_post_use_checkin(conn, episode_id, values):
    conn.execute("""INSERT INTO post_use_checkins
        (episode_id, created_at, wellbeing, mood, stress, craving, needs_help)
        VALUES (?, ?, ?, ?, ?, ?, ?)""", (
        episode_id, datetime.now().isoformat(timespec="seconds"),
        values.get("wellbeing"), values.get("mood"), values.get("stress"),
        values.get("craving"), values.get("needs_help"),
    ))
    conn.execute("UPDATE use_episodes SET followup_completed_at=? WHERE id=?",
                 (datetime.now().isoformat(timespec="seconds"), episode_id))

import json
import os
import re
import sqlite3
from collections import Counter
from contextlib import closing
from datetime import date, datetime, time, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

from ui_components import (
    MAIN_ROUTES, NAV_ITEMS, VISIBLE_ROUTES, action_row, bottom_nav, card,
    empty_state, format_home_metric, hero_image, info_card, inject_design_system,
    home_primary_action, home_reason_card, home_section_header, home_support_action,
    hub_action_card, hub_card_group, hub_screen, hub_section,
    metric_card, metric_grid, nav_row, reminder_rows,
    progress_30_day_grid, progress_achievements, progress_navigation_card,
    progress_pattern, progress_summary, progress_weekly_metrics,
    progress_metric_cards, progress_compact_rows, progress_report_summary,
    progress_full_achievements, progress_pattern_item, progress_section_header, screen_header, section_header,
)

from patterns import (confirmed_patterns_payload, create_patterns_table,
                      load_patterns, recalculate_patterns, set_pattern_status)
from relapse import (create_post_use_tables, load_periods, migrate_legacy_start,
                     pending_next_day_episode, record_use_episode,
                     save_post_use_checkin, set_active_period, sobriety_metrics)
from nutrition import (MEALS, create_nutrition_tables, load_day, load_history,
                       load_settings, save_day_state, save_settings, set_meal)
from help_catalog import (DEMO_NOTICE, create_help_tables, get_organization,
                          list_organizations, list_saved, load_preferences,
                          record_action, remove_option, save_option,
                          save_preferences, update_note)
from medical_catalog import (MEDICAL_DEMO_NOTICE, SQLiteMedicalOrganizationSource,
                             create_medical_catalog, filter_medical_organizations)
from human_support import (CONSENT_OPTIONS, cancel_history_item,
                           create_human_support_tables, list_history,
                           list_support_contacts, load_country, load_permissions,
                           save_consultation_request, save_country, save_permissions)
from qa_logic import (craving_support_level, home_checkin_label,
                      home_reminder_preview, progress_day_states, weekly_data_message)
from demo_data import demo_snapshot as build_demo_snapshot, demo_weekly_summary

APP_NAME = "Опора"
DB_FILE = Path(os.environ.get("OPORA_DB_FILE", Path(__file__).resolve().with_name("opora.db")))

st.set_page_config(
    page_title=f"{APP_NAME} — поддержка трезвости",
    page_icon="🫶",
    layout="centered",
)

def get_conn():
    return sqlite3.connect(DB_FILE, check_same_thread=False)


def init_db():
    with closing(get_conn()) as conn, conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS checkins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                mood INTEGER NOT NULL,
                stress INTEGER NOT NULL,
                craving INTEGER NOT NULL,
                sleep INTEGER NOT NULL,
                trigger_text TEXT,
                note TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                reminder_date TEXT NOT NULL,
                reminder_time TEXT NOT NULL,
                category TEXT NOT NULL,
                done INTEGER NOT NULL DEFAULT 0
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sobriety_profile (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                start_date TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sos_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                situation_text TEXT,
                craving INTEGER
            )
        """)
        # Add follow-up fields in place. ALTER TABLE keeps every legacy SOS row.
        sos_columns = {row[1] for row in conn.execute("PRAGMA table_info(sos_entries)")}
        sos_migration = {
            "stress_before": "INTEGER",
            "actions_json": "TEXT NOT NULL DEFAULT '[]'",
            "primary_action": "TEXT",
            "craving_after": "INTEGER",
            "stress_after": "INTEGER",
            "improvement": "INTEGER",
            "comment": "TEXT",
            "completed_at": "TEXT",
            "duration_seconds": "INTEGER",
        }
        for column, definition in sos_migration.items():
            if column not in sos_columns:
                conn.execute(f"ALTER TABLE sos_entries ADD COLUMN {column} {definition}")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS support_contact (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                name TEXT NOT NULL,
                contact TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sobriety_plan (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                reasons TEXT NOT NULL DEFAULT '', triggers TEXT NOT NULL DEFAULT '[]',
                warning_signs TEXT NOT NULL DEFAULT '[]', helpful_actions TEXT NOT NULL DEFAULT '[]',
                avoid TEXT NOT NULL DEFAULT '', craving_steps TEXT NOT NULL DEFAULT '[]',
                updated_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sobriety_plan_contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
                contact TEXT NOT NULL, comment TEXT NOT NULL DEFAULT '',
                suggest_in_sos INTEGER NOT NULL DEFAULT 0
            )
        """)
        contact_columns = {row[1] for row in conn.execute("PRAGMA table_info(sobriety_plan_contacts)")}
        if "suggest_in_sos" not in contact_columns:
            conn.execute(
                "ALTER TABLE sobriety_plan_contacts "
                "ADD COLUMN suggest_in_sos INTEGER NOT NULL DEFAULT 0"
            )
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sobriety_reasons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reason TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS daily_motivation_settings (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                enabled INTEGER NOT NULL DEFAULT 1,
                reminder_time TEXT NOT NULL DEFAULT '09:00'
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS recovery_profile_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                value TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS recovery_profile (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                bedtime TEXT NOT NULL DEFAULT '', wake_time TEXT NOT NULL DEFAULT '',
                sleep_hours TEXT NOT NULL DEFAULT '', meals_count TEXT NOT NULL DEFAULT '',
                physical_activity TEXT NOT NULL DEFAULT '', stressful_days TEXT NOT NULL DEFAULT '',
                substances TEXT NOT NULL DEFAULT '', last_use TEXT NOT NULL DEFAULT '',
                prior_sobriety TEXT NOT NULL DEFAULT '', prior_treatment TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS recovery_support_preferences (
                preference TEXT PRIMARY KEY
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ai_preferences (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                personalization_allowed INTEGER NOT NULL DEFAULT 0
            )
        """)
        conn.execute("""
            INSERT OR IGNORE INTO ai_preferences (id, personalization_allowed)
            VALUES (1, 0)
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS weekly_reflections (
                week_start TEXT PRIMARY KEY,
                hardest TEXT NOT NULL DEFAULT '',
                helped_most TEXT NOT NULL DEFAULT '',
                next_week TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY, value TEXT NOT NULL
            )
        """)
        create_patterns_table(conn)
        create_post_use_tables(conn)
        create_nutrition_tables(conn)
        create_help_tables(conn)
        create_medical_catalog(conn)
        create_human_support_tables(conn)
        conn.execute("""
            INSERT OR IGNORE INTO daily_motivation_settings
            (id, enabled, reminder_time) VALUES (1, 1, '09:00')
        """)
        # Migrate the former single free-text field once, without deleting it.
        reason_count = conn.execute("SELECT COUNT(*) FROM sobriety_reasons").fetchone()[0]
        legacy = conn.execute("SELECT reasons FROM sobriety_plan WHERE id = 1").fetchone()
        if reason_count == 0 and legacy and legacy[0].strip():
            conn.execute(
                "INSERT INTO sobriety_reasons (reason, created_at) VALUES (?, ?)",
                (legacy[0].strip(), datetime.now().isoformat(timespec="seconds")),
            )
        migrate_legacy_start(conn)


def load_sobriety_start_date():
    with closing(get_conn()) as conn:
        has_periods = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='sobriety_periods'"
        ).fetchone()
        row = (conn.execute("SELECT start_date FROM sobriety_periods WHERE is_active=1").fetchone()
               if has_periods else
               conn.execute("SELECT start_date FROM sobriety_profile WHERE id = 1").fetchone())
    return date.fromisoformat(row[0]) if row else None


def save_sobriety_start_date(start_date):
    if start_date > date.today():
        raise ValueError("Дата начала не может быть в будущем")
    with closing(get_conn()) as conn, conn:
        set_active_period(conn, start_date)


def sobriety_days(start_date, today=None):
    """Return the number of completed calendar days since sobriety began."""
    today = today or date.today()
    return max((today - start_date).days, 0)


def sobriety_day_label(days):
    """Return a grammatically correct Russian label for a day count."""
    if days % 10 == 1 and days % 100 != 11:
        noun = "день"
    elif days % 10 in (2, 3, 4) and days % 100 not in (12, 13, 14):
        noun = "дня"
    else:
        noun = "дней"
    return f"{days} {noun} трезвости"


def save_checkin(mood, stress, craving, sleep, trigger_text, note):
    """Save at most one regular check-in per calendar day.

    Editing today's card updates it instead of silently inflating reports and
    pattern evidence with duplicate rows.
    """
    with closing(get_conn()) as conn, conn:
        today_prefix = date.today().isoformat()
        existing = conn.execute(
            "SELECT id FROM checkins WHERE substr(created_at, 1, 10)=? ORDER BY id DESC LIMIT 1",
            (today_prefix,),
        ).fetchone()
        values = (mood, stress, craving, sleep, trigger_text.strip(), note.strip())
        if existing:
            conn.execute(
                """UPDATE checkins SET mood=?, stress=?, craving=?, sleep=?,
                   trigger_text=?, note=? WHERE id=?""", (*values, existing[0]))
        else:
            conn.execute(
                """
                INSERT INTO checkins
                (created_at, mood, stress, craving, sleep, trigger_text, note)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (datetime.now().isoformat(timespec="seconds"), *values),
            )
        recalculate_patterns(conn)


def load_checkins():
    with closing(get_conn()) as conn, conn:
        df = pd.read_sql_query(
            "SELECT * FROM checkins ORDER BY created_at ASC",
            conn,
        )
    if not df.empty:
        df["created_at"] = pd.to_datetime(df["created_at"])
    return df


def load_home_view_model(today=None):
    """Load the real Home snapshot through one short-lived read connection."""
    today = today or date.today()
    with closing(get_conn()) as conn:
        latest_row = conn.execute(
            """SELECT created_at, mood, stress, craving, sleep
               FROM checkins ORDER BY created_at DESC LIMIT 1"""
        ).fetchone()
        active = conn.execute(
            "SELECT start_date FROM sobriety_periods WHERE is_active=1"
        ).fetchone()
        totals = (sobriety_metrics(conn) if active else
                  {"current_days": None, "last_30_days": None})
        reasons = conn.execute(
            "SELECT id, reason FROM sobriety_reasons ORDER BY id"
        ).fetchall()
        reminder_rows = conn.execute(
            """SELECT reminder_time, title FROM reminders
               WHERE reminder_date=? AND done=0
               ORDER BY reminder_date, reminder_time""",
            (today.isoformat(),),
        ).fetchall()
    latest = None
    if latest_row and datetime.fromisoformat(latest_row[0]).date() == today:
        latest = dict(zip(("created_at", "mood", "stress", "craving", "sleep"), latest_row))
    return {
        "latest": latest,
        "totals": totals,
        "reason": daily_reason(reasons),
        "reminders": [(str(item[0])[:5], item[1]) for item in reminder_rows[:3]],
        "reminder_count": len(reminder_rows),
    }


def load_progress_view_model(today=None):
    """Prepare Progress data once, without mutating derived pattern records."""
    today = today or date.today()
    week_start = pd.Timestamp(today) - pd.Timedelta(days=6)
    with closing(get_conn()) as conn:
        df = pd.read_sql_query(
            "SELECT created_at, mood, stress, craving, sleep FROM checkins ORDER BY created_at",
            conn,
        )
        active = conn.execute(
            "SELECT 1 FROM sobriety_periods WHERE is_active=1 LIMIT 1"
        ).fetchone()
        totals = (sobriety_metrics(conn) if active else
                  {"current_days": None, "last_30_days": None})
        periods = load_periods(conn)
        episode_times = [row[0] for row in conn.execute(
            "SELECT occurred_at FROM use_episodes"
        ).fetchall()]
        patterns = load_patterns(conn)
    if not df.empty:
        df["created_at"] = pd.to_datetime(df["created_at"])
    recent = df[df["created_at"] >= week_start] if not df.empty else df
    averages = {key: (float(recent[key].mean()) if not recent.empty else None)
                for key in ("mood", "stress", "craving", "sleep")}
    return {"checkins": df, "totals": totals, "periods": periods,
            "episode_times": episode_times, "patterns": patterns,
            "averages": averages}


def save_reminder(title, reminder_date, reminder_time, category):
    with closing(get_conn()) as conn, conn:
        conn.execute(
            """
            INSERT INTO reminders
            (title, reminder_date, reminder_time, category)
            VALUES (?, ?, ?, ?)
            """,
            (title.strip(), str(reminder_date), str(reminder_time), category),
        )


def load_reminders():
    with closing(get_conn()) as conn:
        return pd.read_sql_query(
            """
            SELECT * FROM reminders
            ORDER BY reminder_date ASC, reminder_time ASC
            """,
            conn,
        )


def mark_done(reminder_id):
    with closing(get_conn()) as conn, conn:
        conn.execute(
            "UPDATE reminders SET done = 1 WHERE id = ?",
            (reminder_id,),
        )


def save_sos_entry(situation_text, craving, stress=None):
    with closing(get_conn()) as conn, conn:
        conn.execute(
            """
            INSERT INTO sos_entries (created_at, situation_text, craving, stress_before)
            VALUES (?, ?, ?, ?)
            """,
            (
                datetime.now().isoformat(timespec="seconds"),
                situation_text.strip(),
                craving,
                stress,
            ),
        )
        return conn.execute("SELECT last_insert_rowid()").fetchone()[0]


def complete_sos_entry(entry_id, actions, primary_action, craving_after,
                       stress_after, improvement, comment, completed_at=None):
    """Complete an SOS episode and calculate its duration from stored timestamps."""
    completed_at = completed_at or datetime.now()
    with closing(get_conn()) as conn, conn:
        row = conn.execute(
            "SELECT created_at, completed_at FROM sos_entries WHERE id = ?", (entry_id,)
        ).fetchone()
        if not row:
            raise ValueError("SOS episode does not exist")
        if row[1] is not None:
            return False
        started_at = datetime.fromisoformat(row[0])
        duration = max(int((completed_at - started_at).total_seconds()), 0)
        conn.execute(
            """UPDATE sos_entries SET actions_json=?, primary_action=?, craving_after=?,
               stress_after=?, improvement=?, comment=?, completed_at=?, duration_seconds=?
               WHERE id=?""",
            (json.dumps(actions, ensure_ascii=False), primary_action, craving_after,
             stress_after, improvement, comment.strip(),
             completed_at.isoformat(timespec="seconds"), duration, entry_id),
        )
        recalculate_patterns(conn)
        return True


def load_completed_sos_entries():
    with closing(get_conn()) as conn:
        rows = conn.execute(
            """SELECT id, created_at, situation_text, craving, stress_before,
               actions_json, primary_action, craving_after, stress_after,
               improvement, comment, duration_seconds
               FROM sos_entries WHERE completed_at IS NOT NULL
               ORDER BY created_at DESC"""
        ).fetchall()
    columns = ["id", "created_at", "situation_text", "craving_before", "stress_before",
               "actions_json", "primary_action", "craving_after", "stress_after",
               "improvement", "comment", "duration_seconds"]
    return [dict(zip(columns, row)) for row in rows]


def delete_sos_entry(entry_id):
    with closing(get_conn()) as conn, conn:
        conn.execute("DELETE FROM sos_entries WHERE id = ?", (entry_id,))
        recalculate_patterns(conn)


def action_statistics(entries):
    """Aggregate only completed, recorded episodes, once per action per episode."""
    grouped = {}
    for entry in entries:
        try:
            actions = json.loads(entry["actions_json"] or "[]")
        except (json.JSONDecodeError, TypeError):
            actions = []
        for action in dict.fromkeys(actions):
            if entry.get("craving_before") is None or entry.get("craving_after") is None:
                continue
            item = grouped.setdefault(action, {"count": 0, "before": 0, "after": 0})
            item["count"] += 1
            item["before"] += entry["craving_before"]
            item["after"] += entry["craving_after"]
    return grouped


def week_period(offset=0, today=None):
    """Return an inclusive rolling seven-calendar-day reporting period."""
    today = today or date.today()
    end = today - timedelta(days=offset * 7)
    return end - timedelta(days=6), end


def _split_tags(value):
    """Split user-entered trigger text without inventing categories."""
    return [part.strip() for part in re.split(r"[,;\n]+", value or "") if part.strip()]


def save_weekly_reflection(week_start, hardest, helped_most, next_week):
    with closing(get_conn()) as conn, conn:
        conn.execute(
            """INSERT INTO weekly_reflections
               (week_start, hardest, helped_most, next_week, updated_at)
               VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(week_start) DO UPDATE SET hardest=excluded.hardest,
               helped_most=excluded.helped_most, next_week=excluded.next_week,
               updated_at=excluded.updated_at""",
            (week_start.isoformat(), hardest.strip(), helped_most.strip(),
             next_week.strip(), datetime.now().isoformat(timespec="seconds")),
        )


def load_weekly_reflection(week_start):
    with closing(get_conn()) as conn:
        row = conn.execute(
            "SELECT hardest, helped_most, next_week FROM weekly_reflections WHERE week_start=?",
            (week_start.isoformat(),),
        ).fetchone()
    return dict(zip(("hardest", "helped_most", "next_week"), row or ("", "", "")))


def build_weekly_summary(start, end):
    """Build a local, structured weekly payload suitable for a future AI layer."""
    start_dt = datetime.combine(start, time.min)
    end_dt = datetime.combine(end + timedelta(days=1), time.min)
    with closing(get_conn()) as conn:
        checkins = pd.read_sql_query(
            "SELECT * FROM checkins WHERE created_at>=? AND created_at<? ORDER BY created_at",
            conn, params=(start_dt.isoformat(), end_dt.isoformat()),
        )
        sos_rows = conn.execute(
            """SELECT created_at, situation_text, craving, stress_before, actions_json,
               primary_action, craving_after, completed_at, comment
               FROM sos_entries WHERE created_at>=? AND created_at<? ORDER BY created_at""",
            (start_dt.isoformat(), end_dt.isoformat()),
        ).fetchall()
        nutrition_rows = conn.execute("""SELECT dates.day,
            SUM(CASE WHEN m.status='eaten' THEN 1 ELSE 0 END) eaten,
            SUM(CASE WHEN m.status='skipped' THEN 1 ELSE 0 END) skipped,
            COALESCE(d.energy, AVG(m.energy)) energy
            FROM (SELECT meal_date day FROM nutrition_meals UNION SELECT day FROM nutrition_days) dates
            LEFT JOIN nutrition_meals m ON m.meal_date=dates.day
            LEFT JOIN nutrition_days d ON d.day=dates.day
            WHERE dates.day BETWEEN ? AND ? GROUP BY dates.day""",
            (start.isoformat(), end.isoformat()),
        ).fetchall()
        sobriety_row = conn.execute(
            "SELECT start_date FROM sobriety_periods WHERE is_active=1"
        ).fetchone()
        reflection_row = conn.execute(
            "SELECT hardest, helped_most, next_week FROM weekly_reflections WHERE week_start=?",
            (start.isoformat(),),
        ).fetchone()
        meals_row = conn.execute(
            "SELECT desired_meals FROM nutrition_settings WHERE id=1"
        ).fetchone()
    sos = [dict(zip(("created_at", "situation_text", "craving_before", "stress_before",
                    "actions_json", "primary_action", "craving_after", "completed_at", "comment"), row))
           for row in sos_rows]
    triggers = Counter()
    for value in checkins.get("trigger_text", pd.Series(dtype=str)).dropna():
        triggers.update(tag.casefold() for tag in _split_tags(value))
    for entry in sos:
        triggers.update(tag.casefold() for tag in _split_tags(entry["situation_text"]))
    completed = [entry for entry in sos if entry["completed_at"]]
    actions = action_statistics(completed)
    averages = {key: (float(checkins[key].mean()) if not checkins.empty else None)
                for key in ("mood", "stress", "craving", "sleep")}
    sobriety_start = date.fromisoformat(sobriety_row[0]) if sobriety_row else None
    reflection = dict(zip(("hardest", "helped_most", "next_week"),
                          reflection_row or ("", "", "")))
    desired_meals = (meals_row[0] if meals_row else None) or 3
    nutrition = {
        "regular_days": sum((row[1] or 0) >= desired_meals for row in nutrition_rows),
        "skipped_meals": sum(row[2] or 0 for row in nutrition_rows),
        "average_energy": (sum(row[3] for row in nutrition_rows if row[3] is not None) /
                           len([row for row in nutrition_rows if row[3] is not None])
                           if any(row[3] is not None for row in nutrition_rows) else None),
        "days": nutrition_rows,
    }
    return {
        "period": {"start": start.isoformat(), "end": end.isoformat()},
        "checkin_count": len(checkins), "averages": averages,
        "sos_count": len(sos), "completed_sos_count": len(completed),
        "sobriety_days_end": sobriety_days(sobriety_start, end) if sobriety_start else None,
        "frequent_triggers": triggers.most_common(), "actions": actions,
        "checkins": checkins, "sos_entries": sos,
        "notes": [str(value) for value in checkins.get("note", pd.Series(dtype=str)).dropna()
                  if str(value).strip()],
        "reflection": reflection,
        "nutrition": nutrition,
    }


def load_support_contact():
    with closing(get_conn()) as conn:
        return conn.execute(
            "SELECT name, contact FROM support_contact WHERE id = 1"
        ).fetchone()


def load_sos_plan_contact():
    """Return the first plan contact the user explicitly allowed for SOS prompts."""
    with closing(get_conn()) as conn:
        return conn.execute(
            "SELECT name, contact FROM sobriety_plan_contacts "
            "WHERE suggest_in_sos = 1 ORDER BY id LIMIT 1"
        ).fetchone()


def save_support_contact(name, contact):
    with closing(get_conn()) as conn, conn:
        conn.execute(
            """
            INSERT INTO support_contact (id, name, contact)
            VALUES (1, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name = excluded.name,
                contact = excluded.contact
            """,
            (name.strip(), contact.strip()),
        )


def phone_link(contact):
    """Return a safe tel link when the saved contact resembles a phone number."""
    normalized = re.sub(r"[^\d+]", "", contact)
    return f"tel:{normalized}" if normalized else None


def load_sobriety_plan():
    with closing(get_conn()) as conn:
        row = conn.execute("""SELECT reasons, triggers, warning_signs, helpful_actions,
            avoid, craving_steps, updated_at FROM sobriety_plan WHERE id = 1""").fetchone()
        contacts = conn.execute(
            "SELECT name, contact, comment, suggest_in_sos "
            "FROM sobriety_plan_contacts ORDER BY id"
        ).fetchall()
    if not row:
        return None
    return {"reasons": row[0], "triggers": json.loads(row[1]),
            "warning_signs": json.loads(row[2]), "helpful_actions": json.loads(row[3]),
            "avoid": row[4], "craving_steps": json.loads(row[5]),
            "updated_at": row[6], "contacts": contacts}


def save_sobriety_plan(plan, contacts):
    """Save the complete editable plan atomically in SQLite."""
    with closing(get_conn()) as conn, conn:
        conn.execute("""INSERT INTO sobriety_plan
            (id, reasons, triggers, warning_signs, helpful_actions, avoid, craving_steps, updated_at)
            VALUES (1, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET reasons=excluded.reasons, triggers=excluded.triggers,
            warning_signs=excluded.warning_signs, helpful_actions=excluded.helpful_actions,
            avoid=excluded.avoid, craving_steps=excluded.craving_steps, updated_at=excluded.updated_at""",
            (plan["reasons"], json.dumps(plan["triggers"], ensure_ascii=False),
             json.dumps(plan["warning_signs"], ensure_ascii=False),
             json.dumps(plan["helpful_actions"], ensure_ascii=False), plan["avoid"],
             json.dumps(plan["craving_steps"], ensure_ascii=False),
             datetime.now().isoformat(timespec="seconds")))
        conn.execute("DELETE FROM sobriety_plan_contacts")
        conn.executemany(
            "INSERT INTO sobriety_plan_contacts "
            "(name, contact, comment, suggest_in_sos) VALUES (?, ?, ?, ?)",
            [tuple(row) if len(row) == 4 else (*row, 0) for row in contacts],
        )


def load_sobriety_reasons():
    """Return personal reasons in stable order for editing and daily selection."""
    with closing(get_conn()) as conn:
        return conn.execute(
            "SELECT id, reason FROM sobriety_reasons ORDER BY id"
        ).fetchall()


def save_sobriety_reasons(editor_data):
    """Apply additions, edits and deletions from the reasons editor atomically."""
    rows = []
    for _, row in editor_data.iterrows():
        reason = "" if pd.isna(row.get("Причина")) else str(row["Причина"]).strip()
        if reason:
            reason_id = row.get("ID")
            rows.append((None if pd.isna(reason_id) else int(reason_id), reason))
    with closing(get_conn()) as conn, conn:
        retained_ids = [reason_id for reason_id, _ in rows if reason_id is not None]
        if retained_ids:
            placeholders = ",".join("?" for _ in retained_ids)
            conn.execute(f"DELETE FROM sobriety_reasons WHERE id NOT IN ({placeholders})", retained_ids)
        else:
            conn.execute("DELETE FROM sobriety_reasons")
        for reason_id, reason in rows:
            if reason_id is None:
                conn.execute(
                    "INSERT INTO sobriety_reasons (reason, created_at) VALUES (?, ?)",
                    (reason, datetime.now().isoformat(timespec="seconds")),
                )
            else:
                conn.execute("UPDATE sobriety_reasons SET reason = ? WHERE id = ?", (reason, reason_id))


def load_daily_motivation_settings():
    with closing(get_conn()) as conn:
        enabled, reminder_time = conn.execute(
            "SELECT enabled, reminder_time FROM daily_motivation_settings WHERE id = 1"
        ).fetchone()
    return bool(enabled), reminder_time


def save_daily_motivation_settings(enabled, reminder_time):
    with closing(get_conn()) as conn, conn:
        conn.execute(
            "UPDATE daily_motivation_settings SET enabled = ?, reminder_time = ? WHERE id = 1",
            (int(enabled), reminder_time.strftime("%H:%M")),
        )


def daily_reason(reasons, day=None):
    """Choose predictably: the same calendar day always maps to the same row."""
    if not reasons:
        return None
    day = day or date.today()
    return reasons[day.toordinal() % len(reasons)][1]


def clean_editor_values(editor_data, column):
    return [str(value).strip() for value in editor_data[column].tolist()
            if pd.notna(value) and str(value).strip()]


PROFILE_CATEGORIES = ("goals", "unhelpful")
SUPPORT_OPTIONS = [
    "Коротко и по делу", "Более подробно", "Сначала выслушать",
    "Предложить конкретное действие", "Напомнить о моих целях",
    "Напомнить, что мне помогало раньше", "Предложить связаться с близким",
    "Предложить обратиться к специалисту", "Не использовать мотивационные фразы",
]


def load_profile_items(category):
    with closing(get_conn()) as conn:
        return conn.execute(
            "SELECT id, value FROM recovery_profile_items WHERE category = ? ORDER BY id",
            (category,),
        ).fetchall()


def save_profile_items(category, editor_data, column):
    """Replace one independent profile list without touching other sections."""
    if category not in PROFILE_CATEGORIES:
        raise ValueError("Unknown recovery profile category")
    values = list(dict.fromkeys(clean_editor_values(editor_data, column)))
    now = datetime.now().isoformat(timespec="seconds")
    with closing(get_conn()) as conn, conn:
        conn.execute("DELETE FROM recovery_profile_items WHERE category = ?", (category,))
        conn.executemany(
            "INSERT INTO recovery_profile_items (category, value, created_at) VALUES (?, ?, ?)",
            [(category, value, now) for value in values],
        )


def load_recovery_profile():
    columns = ("bedtime", "wake_time", "sleep_hours", "meals_count", "physical_activity",
               "stressful_days", "substances", "last_use", "prior_sobriety", "prior_treatment")
    with closing(get_conn()) as conn:
        row = conn.execute(f"SELECT {', '.join(columns)} FROM recovery_profile WHERE id = 1").fetchone()
    return dict(zip(columns, row or [""] * len(columns)))


def save_recovery_profile(values):
    columns = list(values)
    placeholders = ", ".join("?" for _ in columns)
    updates = ", ".join(f"{column}=excluded.{column}" for column in columns)
    with closing(get_conn()) as conn, conn:
        conn.execute(
            f"INSERT INTO recovery_profile (id, {', '.join(columns)}, updated_at) "
            f"VALUES (1, {placeholders}, ?) ON CONFLICT(id) DO UPDATE SET "
            f"{updates}, updated_at=excluded.updated_at",
            (*[values[column].strip() for column in columns], datetime.now().isoformat(timespec="seconds")),
        )


def load_support_preferences():
    with closing(get_conn()) as conn:
        return [row[0] for row in conn.execute(
            "SELECT preference FROM recovery_support_preferences ORDER BY rowid"
        )]


def save_support_preferences(preferences):
    with closing(get_conn()) as conn, conn:
        conn.execute("DELETE FROM recovery_support_preferences")
        conn.executemany(
            "INSERT INTO recovery_support_preferences (preference) VALUES (?)",
            [(value,) for value in preferences],
        )


def load_ai_personalization_consent():
    """Load consent reserved for the future AI feature from local SQLite."""
    with closing(get_conn()) as conn:
        row = conn.execute(
            "SELECT personalization_allowed FROM ai_preferences WHERE id = 1"
        ).fetchone()
    return bool(row[0]) if row else False


def save_ai_personalization_consent(allowed):
    """Store future personalization consent locally; it does not send any data."""
    with closing(get_conn()) as conn, conn:
        conn.execute(
            """INSERT INTO ai_preferences (id, personalization_allowed) VALUES (1, ?)
               ON CONFLICT(id) DO UPDATE SET
               personalization_allowed=excluded.personalization_allowed""",
            (int(allowed),),
        )


def load_ai_profile_category_counts():
    """Count populated local profile categories without exposing their contents."""
    plan = load_sobriety_plan() or {
        "triggers": [], "helpful_actions": [], "contacts": []
    }
    with closing(get_conn()) as conn:
        latest_state = conn.execute("SELECT COUNT(*) FROM checkins").fetchone()[0]
    patterns = get_confirmed_patterns_context()
    pattern_count = sum(len(items) for items in patterns.values())
    return [
        ("МОИ ЦЕЛИ", len(load_profile_items("goals")), "записей"),
        ("ПРИЧИНЫ ТРЕЗВОСТИ", len(load_sobriety_reasons()), "записей"),
        ("МОИ ТРИГГЕРЫ", len(plan["triggers"]), "записей"),
        ("МНЕ ПОМОГАЕТ", len(plan["helpful_actions"]), "записей"),
        ("МНЕ НЕ ПОМОГАЕТ", len(load_profile_items("unhelpful")), "записей"),
        ("МОИ ЛЮДИ ПОДДЕРЖКИ", len(plan["contacts"]), "контактов"),
        ("ПОДТВЕРЖДЁННЫЕ ЗАКОНОМЕРНОСТИ", pattern_count, "записей"),
        ("ПОСЛЕДНЕЕ СОСТОЯНИЕ", min(latest_state, 1), "записей"),
        ("ПРЕДПОЧТЕНИЯ ОБЩЕНИЯ", len(load_support_preferences()), "настроек"),
    ]


def delete_recovery_profile_data():
    """Delete profile and shared plan fields, but preserve activity history and statistics."""
    with closing(get_conn()) as conn, conn:
        conn.execute("DELETE FROM recovery_profile_items")
        conn.execute("DELETE FROM recovery_profile")
        conn.execute("DELETE FROM recovery_support_preferences")
        conn.execute("DELETE FROM sobriety_reasons")
        conn.execute("DELETE FROM sobriety_plan_contacts")
        conn.execute("""UPDATE sobriety_plan SET reasons='', triggers='[]', warning_signs='[]',
                     helpful_actions='[]', avoid='' WHERE id = 1""")


def profile_list_editor(title, category, column, caption):
    with st.expander(f"{title} · редактировать"):
        st.caption(caption)
        with st.form(f"profile_{category}_form"):
            editor = st.data_editor(
                pd.DataFrame(load_profile_items(category), columns=["ID", column]),
                column_config={"ID": None}, num_rows="dynamic", hide_index=True,
                use_container_width=True,
            )
            if st.form_submit_button("Сохранить", use_container_width=True):
                save_profile_items(category, editor, column)
                st.success("Сохранено.")


def update_pattern_status(pattern_id, status):
    """Store a pattern decision without touching any source observation."""
    with closing(get_conn()) as conn, conn:
        set_pattern_status(conn, pattern_id, status)


def get_confirmed_patterns_context():
    """Return local structured confirmed patterns for a future integration."""
    with closing(get_conn()) as conn:
        return confirmed_patterns_payload(conn)


def render_personal_patterns(*,progress_family=False):
    if not progress_family:
        st.subheader("Мои закономерности")
        st.caption(
            "Опора ищет только простые повторения в локальных записях. Это не прогноз, "
            "не диагноз и не утверждение о причинах."
        )
        with closing(get_conn()) as conn:
            patterns = load_patterns(conn)
        confirmed = [item for item in patterns if item["status"] == "confirmed"]
        pending = [item for item in patterns if item["status"] == "pending"]

        st.markdown("#### Я подтвердил")
        if not confirmed:
            st.caption("Пока нет подтверждённых закономерностей.")
        for item in confirmed:
            with st.container(border=True):
                st.write(item["text"])
                with st.expander("Почему Опора это заметила?"):
                    st.write(item["evidence"]["explanation"])
                    st.caption(f"Основано на записях: {item['record_count']}")
                confirm_delete = st.checkbox(
                    "Подтверждаю удаление вывода",
                    key=f"pattern_delete_confirm_{item['id']}",
                )
                if st.button("Удалить закономерность", key=f"pattern_delete_{item['id']}",
                             disabled=not confirm_delete):
                    update_pattern_status(item["id"], "deleted")
                    st.success("Закономерность удалена. Исходные check-in и SOS-записи сохранены.")
                    st.rerun()

        st.markdown("#### Опора заметила")
        if not pending:
            st.info(
                "Опора пока собирает информацию. Со временем здесь могут появиться "
                "персональные закономерности."
            )
        for item in pending:
            with st.container(border=True):
                st.markdown("**Я заметил кое-что**")
                st.write(item["text"])
                st.write("Похоже ли это на твою ситуацию?")
                with st.expander("Почему Опора это заметила?"):
                    st.write(item["evidence"]["explanation"])
                    st.caption(f"Основано на записях: {item['record_count']}")
                yes, no, unsure = st.columns(3)
                if yes.button("Да, похоже", key=f"pattern_yes_{item['id']}",
                              use_container_width=True):
                    update_pattern_status(item["id"], "confirmed")
                    st.rerun()
                if no.button("Нет", key=f"pattern_no_{item['id']}", use_container_width=True):
                    update_pattern_status(item["id"], "rejected")
                    st.rerun()
                if unsure.button("Не уверен", key=f"pattern_unsure_{item['id']}",
                                 use_container_width=True):
                    st.info("Хорошо. Вывод останется неподтверждённым, к нему можно вернуться позже.")
        return

    with closing(get_conn()) as conn:
        patterns=load_patterns(conn)
    confirmed=[item for item in patterns if item["status"]=="confirmed"]
    pending=[item for item in patterns if item["status"]=="pending"]

    section_header("Подтверждённые")
    if not confirmed:
        progress_report_summary("Пока нет подтверждённых наблюдений","Здесь появятся только закономерности, которые ты узнаешь в себе.")
    for item in confirmed:
        progress_pattern_item(item,confirmed=True)
        confirm_delete=st.checkbox("Подтверждаю удаление вывода",key=f"pattern_delete_confirm_{item['id']}")
        if st.button("Удалить закономерность",key=f"pattern_delete_{item['id']}",disabled=not confirm_delete):
            update_pattern_status(item["id"],"deleted");st.success("Закономерность удалена. Исходные записи сохранены.");st.rerun()

    section_header("Ожидают подтверждения")
    if not pending:
        progress_report_summary("Опора пока собирает информацию","Новые наблюдения могут появиться только на основе твоих записей.")
    for item in pending:
        progress_pattern_item(item)
        with st.container(key=f"pattern_actions_{item['id']}"):
            yes,no=st.columns(2,gap="small")
            if yes.button("Подтвердить",key=f"pattern_yes_{item['id']}",use_container_width=True):
                update_pattern_status(item["id"],"confirmed");st.rerun()
            if no.button("Не похоже",key=f"pattern_no_{item['id']}",use_container_width=True):
                update_pattern_status(item["id"],"rejected");st.rerun()


def render_profile():
    if st.button("← Вернуться на главный экран"):
        st.session_state.page = "home"
        st.rerun()
    st.header("🌱 Что Опора знает обо мне")
    st.caption("Профиль восстановления")
    st.info(
        "Эта информация помогает Опоре лучше понимать, что важно именно для тебя. "
        "Заполняй только то, чем тебе комфортно делиться. Позже эти данные смогут "
        "использоваться для персонализированной поддержки."
    )
    st.write("Все вопросы необязательны. Данные хранятся локально и их можно изменить или удалить.")
    if st.button("📅 История моих недель", use_container_width=True):
        st.session_state.page = "weekly"
        st.rerun()
    if st.button("Я употребил", key="profile_post_use", use_container_width=True):
        st.session_state.page = "post_use"
        st.session_state.post_use_step = "safety"
        st.rerun()

    plan = load_sobriety_plan() or {"triggers": [], "warning_signs": [], "helpful_actions": [],
                                    "contacts": [], "avoid": "", "craving_steps": [], "reasons": ""}
    reasons = [row[1] for row in load_sobriety_reasons()]
    summary = [
        ("МОИ ЦЕЛИ", [row[1] for row in load_profile_items("goals")]),
        ("МОИ ПРИЧИНЫ", reasons), ("МОИ ТРИГГЕРЫ", plan["triggers"]),
        ("МНЕ ПОМОГАЕТ", plan["helpful_actions"]),
        ("МНЕ НЕ ПОМОГАЕТ", [row[1] for row in load_profile_items("unhelpful")]),
        ("МОИ ЛЮДИ ПОДДЕРЖКИ", [row[0] for row in plan["contacts"]]),
        ("МОИ ПРИЗНАКИ УХУДШЕНИЯ", plan["warning_signs"]),
    ]
    with st.expander("Краткое резюме профиля", expanded=True):
        for heading, values in summary:
            st.markdown(f"**{heading}**")
            st.write(" • ".join(values) if values else "Пока не заполнено")

    st.divider()
    render_personal_patterns()
    st.divider()

    profile_list_editor("Мои цели", "goals", "Цель",
        "Например: восстановить отношения с семьёй, вернуться в спорт, наладить здоровье, найти работу.")

    with st.expander("Почему для меня важна трезвость · редактировать"):
        st.caption("Это тот же список причин, который используется в «Моём плане трезвости».")
        with st.form("profile_reasons_form"):
            editor = st.data_editor(pd.DataFrame(load_sobriety_reasons(), columns=["ID", "Причина"]),
                column_config={"ID": None}, num_rows="dynamic", hide_index=True, use_container_width=True)
            if st.form_submit_button("Сохранить", use_container_width=True):
                save_sobriety_reasons(editor)
                st.success("Причины сохранены.")

    with st.expander("Мои триггеры · редактировать"):
        st.caption("Общий список с «Моим планом трезвости». Можно добавить собственный вариант.")
        presets = ["Конфликт", "Одиночество", "Стресс", "Недосып", "Определённые люди",
                   "Определённые места", "Алкоголь", "Деньги", "Скука", "Вечеринки"]
        with st.form("profile_triggers_form"):
            selected = st.multiselect("Частые варианты", presets,
                default=[x for x in plan["triggers"] if x in presets])
            custom = st.data_editor(pd.DataFrame({"Свой триггер": [x for x in plan["triggers"] if x not in presets]}),
                num_rows="dynamic", hide_index=True, use_container_width=True)
            if st.form_submit_button("Сохранить", use_container_width=True):
                plan["triggers"] = list(dict.fromkeys(selected + clean_editor_values(custom, "Свой триггер")))
                save_sobriety_plan(plan, plan["contacts"])
                st.success("Триггеры сохранены.")

    for title, field, column, examples in [
        ("Признаки, что мне становится тяжелее", "warning_signs", "Признак", "Например: изолируюсь, плохо сплю, пропускаю еду, растёт раздражительность."),
        ("Что мне помогает", "helpful_actions", "Действие", "Например: позвонить близкому, прогулка, тренировка, еда, сон, специалист."),
    ]:
        with st.expander(f"{title} · редактировать"):
            st.caption(f"Общий список с «Моим планом трезвости». {examples}")
            with st.form(f"profile_{field}_form"):
                editor = st.data_editor(pd.DataFrame({column: plan[field]}), num_rows="dynamic",
                                        hide_index=True, use_container_width=True)
                if st.form_submit_button("Сохранить", use_container_width=True):
                    plan[field] = clean_editor_values(editor, column)
                    save_sobriety_plan(plan, plan["contacts"])
                    st.success("Сохранено.")

    profile_list_editor("Что мне обычно не помогает", "unhelpful", "Действие",
        "Например: дыхательные упражнения, мотивационные цитаты, оставаться одному, долго анализировать ситуацию.")

    with st.expander("Мои люди поддержки · редактировать"):
        st.caption("Это контакты из плана трезвости. Укажите только удобный способ связи.")
        with st.form("profile_contacts_form"):
            contacts = st.data_editor(pd.DataFrame(plan["contacts"], columns=["Имя", "Способ связи / телефон",
                "Комментарий", "Предлагать в SOS"]), column_config={"Предлагать в SOS": st.column_config.CheckboxColumn(
                "Предлагать связаться с этим человеком, когда мне тяжело")}, num_rows="dynamic",
                hide_index=True, use_container_width=True)
            if st.form_submit_button("Сохранить", use_container_width=True):
                rows = []
                for _, row in contacts.iterrows():
                    name, contact, comment = [("" if pd.isna(v) else str(v).strip()) for v in row.iloc[:3]]
                    suggest = bool(row.iloc[3]) if not pd.isna(row.iloc[3]) else False
                    if name or contact or comment:
                        if not name or not contact:
                            st.error("Для контакта нужны имя и способ связи.")
                            break
                        rows.append((name, contact, comment, int(suggest)))
                else:
                    save_sobriety_plan(plan, rows)
                    st.success("Контакты сохранены.")

    with st.expander("Трудные ситуации · редактировать"):
        st.caption("Общее поле с местами и ситуациями из «Моего плана трезвости». "
                   "Можно указать события или время дня — по одному пункту в строке.")
        with st.form("profile_difficult_situations_form"):
            situations = st.data_editor(
                pd.DataFrame({"Ситуация": [x.strip() for x in plan["avoid"].splitlines() if x.strip()]}),
                num_rows="dynamic", hide_index=True, use_container_width=True,
            )
            if st.form_submit_button("Сохранить", use_container_width=True):
                plan["avoid"] = "\n".join(clean_editor_values(situations, "Ситуация"))
                save_sobriety_plan(plan, plan["contacts"])
                st.success("Трудные ситуации сохранены.")

    profile = load_recovery_profile()
    with st.expander("Мой обычный режим · редактировать"):
        st.caption("Необязательные ориентиры. Опора не делает медицинских выводов из этих данных.")
        with st.form("routine_form"):
            bedtime = st.text_input("Обычное время сна", profile["bedtime"], placeholder="Например, 23:30")
            wake_time = st.text_input("Обычное время пробуждения", profile["wake_time"], placeholder="Например, 07:30")
            sleep_hours = st.text_input("Приблизительное количество часов сна", profile["sleep_hours"])
            meals_count = st.text_input("Количество приёмов пищи", profile["meals_count"])
            activity = st.text_input("Физическая активность", profile["physical_activity"], placeholder="Например, прогулки по выходным")
            stressful = st.text_input("Наиболее напряжённые дни", profile["stressful_days"])
            if st.form_submit_button("Сохранить", use_container_width=True):
                save_recovery_profile({"bedtime": bedtime, "wake_time": wake_time, "sleep_hours": sleep_hours,
                    "meals_count": meals_count, "physical_activity": activity, "stressful_days": stressful})
                st.success("Режим сохранён.")

    with st.expander("О моей истории восстановления · редактировать"):
        st.caption("Все поля добровольны и не нужны для работы приложения.")
        with st.form("history_form"):
            substances = st.text_input("Вещество или вещества", profile["substances"],
                placeholder="Можно написать «Не хочу указывать»")
            last_use = st.text_input("Когда примерно последний раз употреблял(а)", profile["last_use"])
            prior_sobriety = st.text_area("Были ли раньше периоды трезвости", profile["prior_sobriety"])
            prior_treatment = st.text_area("Было ли раньше лечение или реабилитация", profile["prior_treatment"])
            if st.form_submit_button("Сохранить", use_container_width=True):
                save_recovery_profile({"substances": substances, "last_use": last_use,
                    "prior_sobriety": prior_sobriety, "prior_treatment": prior_treatment})
                st.success("История сохранена.")

    with st.expander("Как я хочу получать поддержку · редактировать"):
        st.caption("Эти настройки будут использоваться позже. AI сейчас не подключён.")
        with st.form("support_preferences_form"):
            preferences = st.multiselect("Можно выбрать несколько вариантов", SUPPORT_OPTIONS,
                                         default=load_support_preferences())
            if st.form_submit_button("Сохранить", use_container_width=True):
                save_support_preferences(preferences)
                st.success("Настройки поддержки сохранены.")

    with st.expander("Какой формат помощи я готов рассматривать? · редактировать"):
        with closing(get_conn()) as conn:
            help_prefs = load_preferences(conn)
        with st.form("profile_help_format_form"):
            current = help_prefs["preferred_help_format"]
            selected_format = st.selectbox(
                "Необязательная настройка", PROFILE_HELP_FORMATS,
                index=PROFILE_HELP_FORMATS.index(current) if current in PROFILE_HELP_FORMATS else 0,
            )
            if st.form_submit_button("Сохранить", use_container_width=True):
                with closing(get_conn()) as conn, conn:
                    save_preferences(conn, {**help_prefs, "preferred_help_format": selected_format})
                st.success("Предпочтительный формат сохранён локально.")

    st.divider()
    with st.expander("Удаление данных профиля"):
        st.warning("Будут удалены данные профиля и общие с планом причины, триггеры и контакты. "
                   "Check-in, SOS-записи, счётчик, напоминания и статистика останутся.")
        confirm = st.checkbox("Я понимаю и хочу удалить данные профиля восстановления")
        if st.button("Удалить данные профиля восстановления", disabled=not confirm,
                     use_container_width=True):
            delete_recovery_profile_data()
            st.success("Данные профиля восстановления удалены.")
            st.rerun()


def render_ai_assistant():
    if st.button("← Вернуться на главный экран"):
        st.session_state.page = "home"
        st.rerun()

    st.caption("Скоро")
    st.header("Персональный помощник")
    st.write(
        "В полной версии Опора сможет учитывать твоё состояние, цели, триггеры "
        "и то, что помогало раньше, чтобы предлагать более персональную поддержку."
    )

    st.markdown("### Что помощник сможет делать")
    abilities = [
        "Поговорить, когда тяжело",
        "Учитывать личные триггеры и текущее состояние",
        "Напоминать, что помогало раньше",
        "Учитывать цели и причины трезвости",
        "Помогать разобрать сложную ситуацию",
        "Предлагать один простой следующий шаг",
        "Рекомендовать связаться с близким или специалистом, когда это уместно",
    ]
    left, right = st.columns(2)
    for index, ability in enumerate(abilities):
        with (left if index % 2 == 0 else right):
            with st.container(border=True):
                st.write(f"✓ {ability}")

    st.markdown("### Как это будет выглядеть")
    with st.container(border=True):
        st.caption("ТЫ")
        st.write("Сегодня очень тяжёлый вечер.")
        st.caption("ОПОРА")
        st.write(
            "В похожих ситуациях тебе раньше помогала прогулка и разговор с человеком "
            "поддержки. Хочешь начать с одного простого действия?"
        )
    st.warning("Демонстрация. AI пока не подключён.")

    st.markdown("### Какие данные AI сможет использовать")
    st.caption("Только после запуска функции и с твоего разрешения.")
    st.write(
        "Мои цели · причины трезвости · мои триггеры · что мне помогает · "
        "что мне не помогает · люди поддержки · подтверждённые закономерности · "
        "последнее состояние · предпочтения общения"
    )
    with st.form("ai_consent_form"):
        consent = st.toggle(
            "Разрешить AI использовать мои данные для персонализации",
            value=load_ai_personalization_consent(),
        )
        st.caption("Настройка начнёт использоваться после запуска AI-функции.")
        if st.form_submit_button("Сохранить настройку", use_container_width=True):
            save_ai_personalization_consent(consent)
            st.success("Настройка сохранена локально.")

    with st.expander("Что AI будет знать обо мне", expanded=True):
        populated = [item for item in load_ai_profile_category_counts() if item[1]]
        if not populated:
            st.caption("В профиле пока нет заполненных категорий.")
        for label, count, noun in populated:
            st.markdown(f"**{label}**  \n{count} {noun}")
        if st.button("Открыть профиль восстановления", use_container_width=True):
            st.session_state.page = "profile"
            st.rerun()

    st.markdown("### Приватность")
    st.write(
        "В демо-версии персональные данные никуда не отправляются. Будущая AI-функция "
        "будет использовать только те данные, которые пользователь разрешит использовать."
    )
    if st.button("🤝 Поговорить с человеком", use_container_width=True):
        st.session_state.page = "human_help"
        st.rerun()
    if st.button("🆘 Мне сейчас очень тяжело", use_container_width=True, type="primary"):
        st.session_state.page = "sos"
        st.rerun()


def render_human_help():
    if st.button("← Вернуться на главный экран"):
        st.session_state.page = "home"
        st.rerun()
    st.header("🤝 Поговорить с человеком")
    st.caption("DEMO · данные остаются только в локальной SQLite-базе")
    if st.button("🆘 Мне нужна срочная помощь", key="human_urgent_top",
                 use_container_width=True, type="primary"):
        st.session_state.page = "medical_emergency"
        st.rerun()

    people_tab, consultant_tab, hotline_tab, history_tab = st.tabs(
        ["Мои люди", "Консультант", "Горячая линия", "Мои обращения"])
    with people_tab:
        st.subheader("Мой человек поддержки")
        with closing(get_conn()) as conn:
            contacts = list_support_contacts(conn)
        if not contacts:
            st.info("Добавь контакт в «Профиле восстановления» или «Моём плане трезвости».")
        for index, contact in enumerate(contacts):
            with st.container(border=True):
                st.markdown(f"**{contact['name']}**  \n{contact['contact']}")
                st.write(contact["comment"] or "Комментарий не добавлен.")
                st.caption(f"{contact['source']} · " + ("Можно предлагать в SOS" if contact["suggest_in_sos"] else "Не предлагать в SOS"))
                cols = st.columns(2)
                link = phone_link(contact["contact"])
                if link:
                    cols[0].link_button("Позвонить", link, use_container_width=True)
                else:
                    cols[0].button("Позвонить", key=f"human_call_{index}", disabled=True, use_container_width=True)
                cols[1].button("Написать", key=f"human_write_{index}", disabled=True, use_container_width=True)

    with consultant_tab:
        st.subheader("Поговорить с консультантом")
        st.info("В полной версии здесь можно будет начать разговор с живым консультантом.")
        st.write("Текстовый чат · голосовой звонок · видеозвонок")
        st.warning("Скоро")
        st.subheader("Оставить запрос")
        with st.form("demo_consultation_request"):
            method = st.selectbox("Как удобнее связаться", ["текстовый чат", "голосовой звонок", "видеозвонок"])
            convenient = st.text_input("Когда удобно")
            message = st.text_area("Кратко, о чём хочется поговорить")
            urgency = st.radio("Срочность", ["не срочно", "сегодня", "как можно скорее"])
            submitted = st.form_submit_button("Сохранить DEMO-запрос", use_container_width=True)
        if submitted:
            with closing(get_conn()) as conn, conn:
                save_consultation_request(conn, method, convenient, message, urgency)
            st.success("Запрос сохранён в демо-версии. В полноценной версии он будет передаваться консультанту.")
        st.subheader("Что я разрешаю показать консультанту")
        st.write("В полной версии ты сам будешь решать, какие данные можно показать консультанту.")
        with closing(get_conn()) as conn:
            current = load_permissions(conn)
        with st.form("consultant_permissions"):
            st.checkbox("только сообщение, которое я отправил", value=True, disabled=True)
            chosen = {key: st.checkbox(label, value=current[key], key=f"permission_{key}") for key, label in CONSENT_OPTIONS.items()}
            if st.form_submit_button("Сохранить выбор", use_container_width=True):
                with closing(get_conn()) as conn, conn: save_permissions(conn, chosen)
                st.success("Выбор сохранён. Его можно изменить позже.")

    with hotline_tab:
        st.subheader("Горячая линия")
        st.info("В полной версии здесь будут проверенные номера помощи для страны и региона пользователя.")
        countries = {"Не выбрана": "", "Россия": "RU", "Казахстан": "KZ", "Беларусь": "BY", "Другая страна": "OTHER"}
        with closing(get_conn()) as conn: saved_country = load_country(conn)
        names = list(countries); default = names.index(saved_country["name"]) if saved_country["name"] in names else 0
        country = st.selectbox("Выбрать страну", names, index=default)
        if st.button("Выбрать страну", use_container_width=True):
            with closing(get_conn()) as conn, conn: save_country(conn, countries[country], country)
            st.success("Страна сохранена локально.")
        st.warning("В DEMO номера не показаны: непроверенных реальных контактов здесь нет.")
        if st.button("🩺 Найти специалиста", use_container_width=True):
            st.session_state.page = "find_help"; st.rerun()

    with history_tab:
        st.subheader("Мои обращения")
        with closing(get_conn()) as conn: history = list_history(conn)
        if not history: st.info("Обращений пока нет.")
        for item in history:
            with st.container(border=True):
                st.markdown(f"**{item['type']}** · {item['status']}")
                st.caption(item["created_at"].replace("T", " "))
                st.write(item["comment"] or "Без комментария")
                if item["status"] != "отменено" and st.button("Отменить", key=f"cancel_history_{item['id']}"):
                    with closing(get_conn()) as conn, conn: cancel_history_item(conn, item["id"])
                    st.rerun()

    if st.button("🆘 Мне нужна срочная помощь", key="human_urgent_bottom",
                 use_container_width=True, type="primary"):
        st.session_state.page = "medical_emergency"; st.rerun()


def render_sobriety_plan():
    if st.button("← Вернуться на главный экран"):
        st.session_state.page = "home"
        st.rerun()
    st.header("🛡️ Мой план трезвости")
    st.write("Составьте его в спокойный момент, чтобы нужные шаги были под рукой.")
    saved = load_sobriety_plan()
    if not saved:
        st.info("Создайте свой план заранее, чтобы он был под рукой в сложный момент")
    defaults = saved or {"reasons": "", "triggers": [], "warning_signs": [],
                         "helpful_actions": [], "contacts": [], "avoid": "", "craving_steps": []}
    with st.form("sobriety_plan_form"):
        st.subheader("Почему я хочу оставаться трезвым")
        st.caption("Добавляйте, изменяйте и удаляйте отдельные причины — по одной в строке.")
        saved_reasons = load_sobriety_reasons()
        reasons = st.data_editor(
            pd.DataFrame(saved_reasons, columns=["ID", "Причина"]),
            column_config={"ID": None, "Причина": st.column_config.TextColumn(
                "Причина", help="Например: здоровье, семья, отношения, работа, учёба, спорт или деньги")},
            num_rows="dynamic", use_container_width=True, hide_index=True,
        )
        st.subheader("Мои основные триггеры")
        st.caption("Добавляйте готовые или собственные варианты — по одному в строке.")
        presets = ["Стресс", "Конфликт", "Одиночество", "Алкоголь", "Определённые люди",
                   "Определённые места", "Усталость", "Деньги", "Вечеринки"]
        selected = st.multiselect("Частые варианты", presets,
            default=[item for item in defaults["triggers"] if item in presets])
        custom = st.data_editor(pd.DataFrame({"Триггер": [x for x in defaults["triggers"] if x not in presets]}),
                                num_rows="dynamic", use_container_width=True, hide_index=True)
        st.subheader("Как я обычно понимаю, что ситуация становится опасной")
        signs = st.data_editor(pd.DataFrame({"Признак": defaults["warning_signs"]}),
                               num_rows="dynamic", use_container_width=True, hide_index=True)
        st.caption("Например: изолируюсь, появляется тревога, перестаю отвечать близким.")
        st.subheader("Что мне помогает")
        helps = st.data_editor(pd.DataFrame({"Действие": defaults["helpful_actions"]}),
                               num_rows="dynamic", use_container_width=True, hide_index=True)
        st.caption("Например: прогулка, звонок другу, еда, сон или группа поддержки.")
        st.subheader("Люди, которым я могу позвонить")
        contacts = st.data_editor(pd.DataFrame(defaults["contacts"],
            columns=["Имя", "Телефон или связь", "Комментарий", "Предлагать в SOS"]),
            column_config={"Предлагать в SOS": st.column_config.CheckboxColumn(
                "Предлагать связаться с этим человеком, когда мне тяжело")}, num_rows="dynamic",
            use_container_width=True, hide_index=True)
        st.caption("Строки можно добавлять и удалять. Например: «можно звонить ночью».")
        avoid = st.text_area("Места и ситуации, которых лучше избегать", value=defaults["avoid"],
                             placeholder="Перечислите места, людей или ситуации…")
        st.subheader("Что я сделаю при сильной тяге")
        st.caption("Расположите действия в нужной последовательности — первое действие сверху.")
        steps = st.data_editor(pd.DataFrame({"Шаг": defaults["craving_steps"]}),
                               num_rows="dynamic", use_container_width=True, hide_index=True)
        submitted = st.form_submit_button("Сохранить мой план", type="primary", use_container_width=True)
    if submitted:
        contact_rows = []
        for _, row in contacts.iterrows():
            values = tuple("" if pd.isna(v) else str(v).strip() for v in row.iloc[:3])
            suggest = bool(row.iloc[3]) if not pd.isna(row.iloc[3]) else False
            if any(values):
                if not values[0] or not values[1]:
                    st.error("Для каждого контакта заполните имя и способ связи.")
                    return
                contact_rows.append((*values, int(suggest)))
        save_sobriety_reasons(reasons)
        save_sobriety_plan({"reasons": "",
            "triggers": list(dict.fromkeys(selected + clean_editor_values(custom, "Триггер"))),
            "warning_signs": clean_editor_values(signs, "Признак"),
            "helpful_actions": clean_editor_values(helps, "Действие"), "avoid": avoid.strip(),
            "craving_steps": clean_editor_values(steps, "Шаг")}, contact_rows)
        st.success("План трезвости сохранён. Его можно изменить в любое время.")

    st.subheader("Ежедневная мотивация")
    enabled, saved_time = load_daily_motivation_settings()
    with st.form("daily_motivation_settings_form"):
        reminder_enabled = st.toggle("Ежедневное напоминание", value=enabled)
        reminder_time = st.time_input(
            "Время напоминания", value=time.fromisoformat(saved_time),
            help="В Streamlit сообщение показывается только внутри запущенного приложения.",
        )
        if st.form_submit_button("Сохранить настройку", use_container_width=True):
            save_daily_motivation_settings(reminder_enabled, reminder_time)
            st.success("Настройка ежедневного напоминания сохранена.")


def render_sos():
    if st.button("← Вернуться на главный экран"):
        st.session_state.page = "home"
        st.rerun()

    st.header("Мне сейчас тяжело")
    st.write("Сейчас важно не оставаться с этим в одиночку. Давай сосредоточимся на ближайших 10 минутах.")
    if st.button("🤝 Поговорить с человеком", key="sos_human_help",
                 type="primary", use_container_width=True):
        st.session_state.page = "human_help"
        st.rerun()
    st.caption("Варианты в этом разделе: мой человек поддержки → консультант → горячая линия → профессиональная помощь.")
    if st.button("🏥 Найти медицинскую помощь", key="sos_medical", use_container_width=True):
        st.session_state.medical_from_sos = True
        st.session_state.page = "medical_help"
        st.rerun()
    if st.button("Я употребил", key="sos_post_use", use_container_width=True):
        st.session_state.page = "post_use"
        st.session_state.post_use_step = "safety"
        st.rerun()
    if st.button("Найти профессиональную помощь", key="sos_find_help", use_container_width=True):
        go_to_help()

    st.subheader("Мой план трезвости")
    has_plan = load_sobriety_plan() is not None
    if st.button("Открыть мой план трезвости" if has_plan else "Создать мой план трезвости",
                 key="sos_plan_button", use_container_width=True):
        st.session_state.page = "plan"
        st.rerun()

    st.subheader("Что сделать прямо сейчас")
    for index, action in enumerate([
        "Перейти в безопасное место", "Убрать доступ к веществам", "Выпить воды",
        "Сделать 10 медленных вдохов и выдохов", "Написать или позвонить человеку поддержки",
        "Отложить любое импульсивное решение на 10 минут",
    ]):
        st.checkbox(action, key=f"sos_action_{index}")

    support_contact = load_sos_plan_contact() or load_support_contact()
    st.subheader("Позвонить человеку поддержки")
    if support_contact:
        st.write(f"**{support_contact[0]}:** {support_contact[1]}")
        call_url = phone_link(support_contact[1])
        if call_url:
            st.link_button("Позвонить человеку поддержки", call_url, use_container_width=True)
    else:
        st.info("Добавьте контакт в профиле восстановления или на вкладке «Помощь».")

    st.subheader("Дыхание")
    columns = st.columns(3)
    for column, label, value in zip(columns, ["Вдох", "Задержка", "Выдох"], ["4 секунды", "2 секунды", "6 секунд"]):
        column.metric(label, value)

    active_id = st.session_state.get("active_sos_id")
    if not active_id:
        with st.form("sos_start_form"):
            craving = st.slider("Насколько сильно сейчас хочется употребить?", 0, 10, 0)
            stress = st.slider("Насколько сейчас высокий стресс?", 0, 10, 5)
            situation = st.text_area("Что произошло?", placeholder="Можно коротко описать ситуацию...")
            if craving >= 8:
                st.error("Тяга сейчас очень сильная. Свяжись с человеком поддержки, "
                         "консультантом или специалистом. При непосредственной угрозе жизни или "
                         "передозировке обратись в экстренную службу.")
            if st.form_submit_button("Начать SOS-эпизод", type="primary", use_container_width=True):
                st.session_state.active_sos_id = save_sos_entry(situation, craving, stress)
                st.success("Начало эпизода сохранено. Вернитесь сюда, когда будете готовы проверить состояние.")
                st.rerun()
    elif not st.session_state.get("sos_followup"):
        st.info("Эпизод начат. Когда будете готовы, отметьте состояние ещё раз.")
        c1, c2 = st.columns(2)
        if c1.button("Мне стало спокойнее", type="primary", use_container_width=True):
            st.session_state.sos_followup = True
            st.rerun()
        if c2.button("Проверить состояние ещё раз", use_container_width=True):
            st.session_state.sos_followup = True
            st.rerun()
    else:
        render_sos_followup(active_id)

    st.caption("Раздел не заменяет медицинскую или экстренную помощь и не даёт медицинских назначений.")


SOS_ACTIONS = [
    "Позвонил близкому", "Написал близкому", "Поговорил с консультантом",
    "Вышел на прогулку", "Сменил место", "Поел", "Выпил воды", "Поспал",
    "Принял душ", "Сделал дыхательное упражнение", "Занялся спортом",
    "Посетил группу поддержки", "Обратился к специалисту", "Просто подождал",
    "Открыл мой план трезвости", "Другое",
]


def render_sos_followup(entry_id):
    st.subheader("Повторный check-in")
    after_craving = st.slider("Насколько сильно сейчас хочется употребить?", 0, 10, 0,
                              key="sos_after_craving")
    after_stress = st.slider("Насколько сейчас высокий стресс?", 0, 10, 5,
                             key="sos_after_stress")
    selected = st.multiselect("Что ты сделал за это время?", SOS_ACTIONS,
                              key="sos_actions")
    custom = st.text_input("Свой вариант", disabled="Другое" not in selected,
                           placeholder="Напиши, что ещё ты сделал")
    action_choices = [action for action in selected if action != "Другое"]
    if custom.strip():
        action_choices.append(custom.strip())
    primary = st.selectbox("Что из этого помогло больше всего?",
                           ["— Выбери одно действие —"] + action_choices)
    improvement = st.slider("Насколько тебе стало легче?", 0, 10, 0)
    comment = st.text_area("Что именно помогло или не помогло? (необязательно)")

    if after_craving >= 8:
        st.error("Тяга остаётся очень сильной. Свяжись с человеком поддержки, консультантом или специалистом. "
                 "При непосредственной угрозе жизни, передозировке или опасном состоянии обратись в экстренную службу.")
    else:
        st.success("Похоже, сейчас стало немного легче. Сохраним, что помогло, чтобы в будущем Опора могла учитывать это.")

    if st.button("Сохранить завершённый эпизод", type="primary", use_container_width=True):
        if not action_choices:
            st.error("Выбери хотя бы одно действие или напиши свой вариант.")
        elif primary.startswith("—"):
            st.error("Выбери одно основное действие.")
        else:
            complete_sos_entry(entry_id, action_choices, primary, after_craving,
                               after_stress, improvement, comment)
            st.session_state.pop("active_sos_id", None)
            st.session_state.pop("sos_followup", None)
            st.success("Эпизод сохранён в истории сложных моментов.")
            st.session_state.page = "helps"
            st.rerun()


def render_helps():
    if st.button("← Вернуться на главный экран"):
        st.session_state.page = "home"
        st.rerun()
    st.header("💚 Что мне помогает")
    entries = load_completed_sos_entries()
    stats = action_statistics(entries)
    if not stats:
        st.info("Пока нет завершённых эпизодов. Здесь появится статистика только по твоим записям.")
    for action, values in sorted(stats.items(), key=lambda item: (-item[1]["count"], item[0])):
        st.markdown(f"### {action}")
        st.write(f"Использовано: {values['count']} раз")
        if values["count"] < 2:
            st.caption("Пока недостаточно данных")
        else:
            before = values["before"] / values["count"]
            after = values["after"] / values["count"]
            st.write(f"Среднее изменение тяги: {before:.1f} → {after:.1f}")

    st.divider()
    st.header("Моя история сложных моментов")
    if not entries:
        st.caption("Пока нет завершённых эпизодов.")
    for entry in entries:
        actions = json.loads(entry["actions_json"] or "[]")
        when = datetime.fromisoformat(entry["created_at"]).strftime("%d.%m.%Y %H:%M")
        with st.expander(f"{when} · тяга {entry['craving_before']} → {entry['craving_after']}"):
            st.write(f"**Стресс:** {entry['stress_before']} → {entry['stress_after']}")
            st.write(f"**Что было сделано:** {', '.join(actions)}")
            st.write(f"**Помогло больше всего:** {entry['primary_action']}")
            if entry["duration_seconds"] is not None:
                st.caption(f"Длительность: {entry['duration_seconds'] // 60} мин")
            confirm = st.checkbox("Подтверждаю удаление этой записи",
                                  key=f"delete_confirm_{entry['id']}")
            if st.button("Удалить запись", key=f"delete_{entry['id']}", disabled=not confirm):
                delete_sos_entry(entry["id"])
                st.rerun()


def _metric_change(label, current, previous):
    st.markdown(f"**{label}**")
    if current is None:
        st.write("Нет данных")
    elif previous is None:
        st.write(f"{current:.1f}/10")
    else:
        st.write(f"{previous:.1f} → {current:.1f}")
        if current != previous:
            direction = "ниже" if current < previous else "выше"
            st.caption(f"Среднее значение было {direction}, чем на предыдущей неделе.")


def render_nutrition():
    if st.button("← Вернуться на главный экран"):
        st.session_state.page = "home"
        st.rerun()
    st.header("🍽️ Питание")
    st.caption("Добровольный локальный дневник. Можно не заполнять его совсем.")
    today = date.today()
    day = load_day(DB_FILE, today)
    settings = load_settings(DB_FILE)

    today_tab, ideas_tab, history_tab, settings_tab = st.tabs(
        ["Сегодня", "Быстро поесть", "История питания", "Настройки"]
    )
    with today_tab:
        st.subheader("Сегодня")
        for meal in MEALS:
            existing = day["meals"].get(meal, {})
            eaten = st.checkbox(meal, value=existing.get("status") == "eaten", key=f"meal_{meal}")
            skipped = st.checkbox("Отметить как пропущенный", value=existing.get("status") == "skipped",
                                  key=f"meal_skipped_{meal}", disabled=eaten)
            desired = "eaten" if eaten else "skipped" if skipped else None
            if desired != existing.get("status"):
                set_meal(DB_FILE, today, meal, desired)
                st.rerun()
            if eaten:
                with st.expander(f"Самочувствие после: {meal.lower()}"):
                    with st.form(f"meal_feeling_{meal}"):
                        choices = ["Не отмечать", "лучше", "без изменений", "хуже"]
                        current_feeling = existing.get("feeling") or "Не отмечать"
                        feeling = st.radio("Как ты себя чувствуешь?", choices,
                                           index=choices.index(current_feeling), horizontal=True)
                        add_scores = st.checkbox("Отметить энергию и настроение",
                                                 value=existing.get("energy") is not None)
                        energy = st.slider("Энергия", 0, 10, existing.get("energy") or 5,
                                           disabled=not add_scores)
                        mood = st.slider("Настроение", 0, 10, existing.get("mood") or 5,
                                         disabled=not add_scores)
                        if st.form_submit_button("Сохранить самочувствие"):
                            set_meal(DB_FILE, today, meal, "eaten",
                                     None if feeling == "Не отмечать" else feeling,
                                     energy if add_scores else None, mood if add_scores else None)
                            st.success("Сохранено.")

        st.subheader("💧 Вода сегодня")
        st.metric("Отметки", day["water"])
        minus, plus = st.columns(2)
        if minus.button("− Убрать", disabled=day["water"] == 0, use_container_width=True):
            save_day_state(DB_FILE, today, day["water"] - 1, day["energy"])
            st.rerun()
        if plus.button("+ Добавить", use_container_width=True):
            save_day_state(DB_FILE, today, day["water"] + 1, day["energy"])
            st.rerun()
        if settings["water_goal"]:
            st.caption(f"Твоя выбранная цель: {settings['water_goal']} отметок. Это не медицинская норма.")
        else:
            st.caption("Цель необязательна: отмечай воду так, как удобно тебе.")
        eaten_count = sum(item.get("status") == "eaten" for item in day["meals"].values())
        desired_meals = settings["desired_meals"] or 3
        if eaten_count < desired_meals and datetime.now().hour >= 20:
            st.info("Сегодня было мало регулярных приёмов пищи. Если хочешь, попробуй начать с одного простого варианта.")

    with ideas_tab:
        st.subheader("Что можно быстро поесть?")
        for idea in ["яйца + хлеб + овощи", "йогурт + фрукт", "каша",
                     "рис/гречка + белковый продукт + овощи", "суп", "творог + фрукт",
                     "бутерброд + овощи", "простой домашний ужин"]:
            st.write(f"• {idea}")
        st.caption("Это универсальные идеи, а не лечебная диета.")
        st.info("**AI-помощник по питанию — скоро**\n\nВ полной версии Опора сможет помогать составлять простое меню с учётом твоих предпочтений, режима и бюджета.")
        st.markdown("**Будущие возможности:**")
        for example in ["Что быстро приготовить?", "Что купить на неделю?",
                        "Составь простой завтрак.", "Что можно приготовить из продуктов дома?",
                        "Помоги составить меню на завтра."]:
            st.write(f"• «{example}»")
        st.caption("Сейчас этот блок неактивен: данные никуда не отправляются.")

    with history_tab:
        st.subheader("История питания")
        history = load_history(DB_FILE)
        if not history:
            st.info("Пока нет записей. История появится после первой отметки.")
        weekdays = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
        for day_value, meals, water, energy in history:
            parsed = date.fromisoformat(day_value)
            with st.container(border=True):
                st.markdown(f"**{weekdays[parsed.weekday()]} · {parsed.strftime('%d.%m')}**")
                st.write(f"{meals} приёмов пищи · вода: {water} отметок")
                st.write(f"Энергия: {int(energy)}/10" if energy is not None else "Энергия: не отмечена")

    with settings_tab:
        st.subheader("Необязательный профиль питания")
        st.caption("Все поля добровольные. Оставь любое поле пустым.")
        with st.form("nutrition_settings"):
            desired = st.selectbox("Сколько приёмов пищи обычно хочется иметь?",
                [None, 1, 2, 3, 4, 5, 6], index=([None, 1, 2, 3, 4, 5, 6].index(settings["desired_meals"])),
                format_func=lambda x: "Не указывать" if x is None else str(x))
            liked = st.text_area("Продукты, которые нравятся", value=settings["liked_foods"])
            excluded = st.text_area("Продукты, которые не ешь", value=settings["excluded_foods"])
            preferences = st.text_input("Пищевые предпочтения", value=settings["preferences"])
            allergies = st.text_input("Аллергии или ограничения", value=settings["allergies"])
            skill_options = ["", "не умею", "немного", "уверенно"]
            skill = st.selectbox("Умеешь готовить?", skill_options,
                                 index=skill_options.index(settings["cooking_skill"] or ""),
                                 format_func=lambda x: x or "Не указывать")
            minutes = st.selectbox("Сколько времени готов тратить?", [None, 10, 20, 30, 45, 60],
                index=[None, 10, 20, 30, 45, 60].index(settings["cooking_minutes"]),
                format_func=lambda x: "Не указывать" if x is None else f"до {x} минут")
            budget = st.text_input("Примерный бюджет", value=settings["budget"])
            kitchen_options = [None, "да", "нет", "частично"]
            kitchen = st.selectbox("Есть доступ к кухне?", kitchen_options,
                index=kitchen_options.index(settings["kitchen_access"]),
                format_func=lambda x: "Не указывать" if x is None else x)
            goals = ["", "просто наладить регулярное питание", "поддерживать текущий режим",
                     "улучшить качество питания", "набрать вес", "снизить вес", "не хочу выбирать цель"]
            goal = st.selectbox("Цель", goals, index=goals.index(settings["goal"] or ""),
                                format_func=lambda x: x or "Не указана")
            water_goal = st.selectbox("Личная цель по отметкам воды", [None] + list(range(1, 13)),
                index=([None] + list(range(1, 13))).index(settings["water_goal"]),
                format_func=lambda x: "Без цели" if x is None else str(x))
            if st.form_submit_button("Сохранить настройки", use_container_width=True):
                save_settings(DB_FILE, {"desired_meals": desired, "liked_foods": liked,
                    "excluded_foods": excluded, "preferences": preferences, "allergies": allergies,
                    "cooking_skill": skill, "cooking_minutes": minutes, "budget": budget,
                    "kitchen_access": kitchen, "goal": goal, "water_goal": water_goal})
                st.success("Настройки сохранены локально.")


def render_weekly(demo=False):
    """Present the existing weekly calculations as a calm mobile report."""
    screen_header("Недельный отчёт", "Состояние и поддержка за выбранную неделю", back_route="progress")
    demo_data = build_demo_snapshot() if demo else None
    if demo:
        first_checkin = min(item["created_at"] for item in demo_data.checkins)
        first_sos = min(item["created_at"] for item in demo_data.sos_entries)
    else:
        with closing(get_conn()) as conn:
            first_checkin = conn.execute("SELECT MIN(created_at) FROM checkins").fetchone()[0]
            first_sos = conn.execute("SELECT MIN(created_at) FROM sos_entries").fetchone()[0]
    candidates=[]
    if first_checkin:candidates.append(datetime.fromisoformat(first_checkin).date())
    if first_sos:candidates.append(datetime.fromisoformat(first_sos).date())
    max_offset=max(((date.today()-min(candidates)).days//7),0) if candidates else 0
    offset=st.selectbox("Период",range(max_offset+1),format_func=lambda value:(
        "Последние 7 дней" if value==0 else
        f"{week_period(value)[0].strftime('%d.%m.%Y')} — {week_period(value)[1].strftime('%d.%m.%Y')}"))
    start,end=week_period(offset)
    current=(demo_weekly_summary(demo_data, start, end) if demo
             else build_weekly_summary(start,end))
    st.caption(f"{start.strftime('%d.%m.%Y')} — {end.strftime('%d.%m.%Y')}")

    count=current["checkin_count"]
    summary_title=f"{count} отметок состояния" if count else "Пока нет отметок состояния"
    summary_body=weekly_data_message(count,current["sos_count"]) or "Отчёт собран только из сохранённых данных."
    progress_report_summary(summary_title,summary_body)

    section_header("Состояние")
    averages=current["averages"]
    def score(key,suffix="/10"):
        value=averages[key]
        return "Нет данных" if value is None else f"{value:.1f}{suffix}"
    progress_metric_cards((("Настроение",score("mood")),("Стресс",score("stress")),
                           ("Тяга",score("craving")),("Сон",score("sleep"," ч"))))

    section_header("Поддержка")
    progress_compact_rows((("SOS-эпизоды",current["sos_count"]),
                           ("Завершено SOS",current["completed_sos_count"]),
                           ("Дней трезвости к концу недели",current["sobriety_days_end"])))

    section_header("Привычки и забота")
    nutrition=current["nutrition"]
    energy=("Нет данных" if nutrition["average_energy"] is None
            else f'{nutrition["average_energy"]:.1f}/10')
    progress_compact_rows((("Дней с регулярным питанием",nutrition["regular_days"]),
                           ("Отмечено пропусков",nutrition["skipped_meals"]),
                           ("Субъективная энергия",energy)))

    section_header("Динамика")
    if len(current["checkins"]) == 0:
        progress_report_summary("Нет данных","Добавляй отметки состояния, чтобы увидеть изменения.")
    else:
        triggers=current["frequent_triggers"]
        text=(f"Чаще отмечалось: {triggers[0][0]}." if triggers else
              "На этой неделе сохранены отметки состояния без повторяющегося триггера.")
        progress_report_summary("Неделя в записях",text)

    section_header("Личная рефлексия")
    reflection=current["reflection"]
    with st.form(f"weekly_reflection_{start}"):
        hardest=st.text_area("Что было самым сложным на этой неделе?",value=reflection["hardest"])
        helped=st.text_area("Что помогло тебе больше всего?",value=reflection["helped_most"])
        next_week=st.text_area("Что ты хочешь попробовать на следующей неделе?",value=reflection["next_week"])
        if st.form_submit_button("Сохранить рефлексию",use_container_width=True, disabled=demo):
            save_weekly_reflection(start,hardest,helped,next_week)
            st.success("Рефлексия сохранена.")
    st.caption("Отчёт основан только на сохранённых данных. Он не ставит диагнозов и не прогнозирует срыв.")

def render_emergency_block():
    """Reuse the application's emergency guidance without treatment advice."""
    st.error("Нужна срочная помощь. Вызови местную экстренную службу прямо сейчас.")
    st.write(
        "Позови человека рядом и, если это безопасно, не оставайся один. "
        "Сообщи экстренной службе, что произошло. Опора не ставит диагнозов."
    )
    st.markdown("**Единый экстренный номер во многих странах Европы и в России: 112.**")
    st.link_button("Позвонить 112", "tel:112", use_container_width=True)
    if st.button("Поговорить с человеком", key="post_use_emergency_human_primary",
                 use_container_width=True):
        st.session_state.page = "human_help"
        st.rerun()


def render_live_help(key):
    st.divider()
    st.caption("Поддержка доступна на любом этапе.")
    columns = st.columns(3)
    if columns[0].button("Поговорить с человеком", key=f"{key}_human", use_container_width=True):
        st.session_state.page = "human_help"
        st.rerun()
    if columns[1].button("Контакты помощи", key=f"{key}_help", use_container_width=True):
        st.session_state.page = "home"
        st.session_state.open_help_hint = True
        st.rerun()
    if columns[2].button("SOS", key=f"{key}_sos", use_container_width=True):
        st.session_state.page = "sos"
        st.rerun()
    st.caption("При угрозе жизни вызови местную экстренную службу.")


def optional_scale(label, key):
    value = st.select_slider(label, options=["Не указывать", *range(11)], key=key)
    return None if value == "Не указывать" else int(value)


def render_post_use():
    if st.button("← Вернуться", key="post_use_back"):
        st.session_state.page = "home"
        st.session_state.post_use_step = "safety"
        st.rerun()
    st.header("Я употребил")
    step = st.session_state.get("post_use_step", "safety")

    if step == "safety":
        st.subheader("Сначала убедимся, что ты в безопасности.")
        with st.form("post_use_safety"):
            conscious = st.radio("Ты сейчас в сознании и можешь нормально отвечать?",
                                 ["Да", "Нет"], horizontal=True)
            severe = st.checkbox("Есть сильное ухудшение самочувствия")
            breathing = st.checkbox("Есть выраженные проблемы с дыханием")
            seizure = st.checkbox("Были судороги или потеря сознания")
            alone = st.radio("Ты сейчас один?", ["Нет", "Да"], horizontal=True)
            threat = st.checkbox("Есть непосредственная угроза жизни")
            submitted = st.form_submit_button("Продолжить", type="primary", use_container_width=True)
        if submitted:
            st.session_state.post_use_alone = alone == "Да"
            st.session_state.post_use_step = (
                "emergency" if conscious == "Нет" or severe or breathing or seizure or threat else "details"
            )
            st.rerun()
    elif step == "emergency":
        render_emergency_block()
        if st.button("Вернуться к проверке безопасности", use_container_width=True):
            st.session_state.post_use_step = "safety"
            st.rerun()
    elif step == "details":
        st.info(
            "Хорошо, что ты открыл Опору. Один эпизод не стирает всю работу, которую ты уже "
            "проделал. Давай разберёмся, что произошло и что можно сделать дальше."
        )
        triggers = ["конфликт", "одиночество", "стресс", "сильная тяга",
                    "встреча с определёнными людьми", "вечеринка", "алкоголь", "скука",
                    "усталость", "плохой сон", "деньги", "доступность вещества", "другое"]
        supports = ["позвонил близкому", "написал близкому", "использовал SOS",
                    "открыл план трезвости", "связался со специалистом",
                    "ничего не пробовал", "другое"]
        actions = ["перейти в безопасное место", "связаться с человеком поддержки",
                   "поговорить с консультантом", "обратиться за медицинской помощью",
                   "открыть мой план трезвости",
                   "просто зафиксировать произошедшее и вернуться позже"]
        with st.form("post_use_details"):
            st.subheader("Что произошло")
            when_date = st.date_input("Дата", value=date.today(), max_value=date.today())
            when_time = st.time_input("Примерное время", value=datetime.now().time())
            selected_triggers = st.multiselect("Что происходило перед этим?", triggers)
            own_trigger = st.text_input("Свой вариант")
            circumstances = st.text_area("Что происходило?", help="Можно оставить пустым.")
            st.subheader("Состояние до употребления")
            st.caption("Все поля необязательные.")
            craving = optional_scale("Тяга до эпизода: 0–10", "post_craving")
            stress = optional_scale("Стресс: 0–10", "post_stress")
            mood = optional_scale("Настроение: 0–10", "post_mood")
            sleep = st.number_input("Сколько примерно спал предыдущей ночью",
                                    min_value=0.0, max_value=24.0, value=None, step=0.5)
            st.subheader("Перед употреблением ты пробовал обратиться за помощью?")
            support = st.multiselect("Можно выбрать несколько вариантов", supports)
            own_support = st.text_input("Другой вариант поддержки")
            comment = st.text_area("Комментарий")
            st.subheader("Что может помочь прямо сейчас?")
            next_actions = st.multiselect("Выбери подходящее", actions)
            reason = st.text_input("Причина завершения периода, если хочешь указать")
            new_series = st.checkbox("Начать новую текущую серию", value=True)
            new_date = st.date_input("Дата начала новой серии", value=when_date,
                                     min_value=when_date, max_value=date.today(),
                                     disabled=not new_series)
            save = st.form_submit_button("Сохранить", type="primary", use_container_width=True)
        if save:
            all_triggers = selected_triggers + ([own_trigger.strip()] if own_trigger.strip() else [])
            all_support = support + ([own_support.strip()] if own_support.strip() else [])
            with closing(get_conn()) as conn, conn:
                episode_id = record_use_episode(conn, {
                    "occurred_at": datetime.combine(when_date, when_time), "triggers": all_triggers,
                    "circumstances": circumstances, "craving_before": craving,
                    "stress_before": stress, "mood_before": mood, "sleep_hours": sleep,
                    "support_attempts": all_support, "comment": comment,
                    "next_actions": next_actions, "end_reason": reason,
                }, new_series, new_date if new_series else None)
                recalculate_patterns(conn)
            st.session_state.post_use_episode_id = episode_id
            st.session_state.post_use_step = "complete"
            st.rerun()
    else:
        st.success("Запись сохранена. Предыдущая история и все завершённые периоды сохранены.")
        st.subheader("Что может помочь прямо сейчас?")
        if st.button("🤝 Хочу поговорить с кем-то", type="primary",
                     use_container_width=True):
            st.session_state.page = "human_help"
            st.rerun()
        if st.button("Открыть мой план трезвости", use_container_width=True):
            st.session_state.page = "plan"
            st.rerun()
        if st.button("Хочу обновить свой план трезвости", type="primary", use_container_width=True):
            st.session_state.page = "plan"
            st.rerun()
        if st.button("Посмотреть варианты профессиональной помощи", use_container_width=True):
            go_to_help()
        if st.button("Найти медицинскую помощь", use_container_width=True):
            st.session_state.medical_from_sos = False
            st.session_state.page = "medical_help"
            st.rerun()
        st.caption(
            "В плане можно добавить триггер или предупреждающее состояние, изменить действие "
            "на следующий раз и выбрать человека поддержки. Ничего не меняется без твоего подтверждения."
        )
    render_live_help(f"post_use_{step}")


HELP_TYPES = ["реабилитация", "амбулаторная программа", "медицинская помощь",
              "психологическая помощь", "группа поддержки", "консультант"]
HELP_PRIORITIES = ["анонимность", "близко к дому", "возможность стационара",
                   "возможность жить дома", "семейная программа",
                   "медицинское сопровождение", "психолог", "группы поддержки",
                   "невысокая стоимость", "онлайн", "не знаю"]
PROFILE_HELP_FORMATS = ["пока только приложение", "консультант", "психолог",
                        "группа поддержки", "амбулаторная программа", "реабилитация",
                        "медицинская помощь", "пока не знаю"]


def go_to_help(page="find_help"):
    st.session_state.page = page
    st.rerun()


def render_help_guide():
    if st.button("← Найти помощь"):
        go_to_help()
    st.header("Не знаю, какой вариант мне нужен")
    sections = {
        "Реабилитация": "Долгосрочная программа восстановления, часто с проживанием.",
        "Амбулаторная помощь": "Человек продолжает жить дома и регулярно посещает специалистов или программу.",
        "Медицинская помощь": "Нужна, когда требуется медицинская оценка состояния, интоксикации, синдрома отмены или других проблем со здоровьем.",
        "Психологическая помощь": "Работа с психологом или психотерапевтом.",
        "Группы поддержки": "Регулярные встречи с другими людьми, проходящими восстановление.",
    }
    st.info("Этот экран помогает сравнить форматы, но не определяет, какой из них нужен именно тебе.")
    for title, description in sections.items():
        st.subheader(title)
        st.write(description)


def render_saved_help():
    if st.button("← Найти помощь"):
        go_to_help()
    st.header("Мои варианты помощи")
    with closing(get_conn()) as conn:
        items = list_saved(conn)
    if not items:
        st.info("Здесь появятся сохранённые варианты.")
    for item in items:
        with st.container(border=True):
            st.subheader(item["name"])
            st.caption(f'{item["help_type"]} · {item["city"]}')
            st.warning(DEMO_NOTICE)
            note = st.text_input("Личная заметка", item["note"],
                                 key=f'saved_note_{item["id"]}',
                                 placeholder="Например: позвонить завтра")
            left, right = st.columns(2)
            if left.button("Сохранить заметку", key=f'note_{item["id"]}', use_container_width=True):
                with closing(get_conn()) as conn, conn:
                    update_note(conn, item["id"], note)
                st.success("Заметка сохранена локально.")
            if right.button("Удалить", key=f'remove_{item["id"]}', use_container_width=True):
                with closing(get_conn()) as conn, conn:
                    remove_option(conn, item["id"])
                st.rerun()


def render_help_detail():
    if st.button("← К каталогу"):
        go_to_help()
    with closing(get_conn()) as conn:
        item = get_organization(conn, st.session_state.get("help_organization_id"))
        saved_ids = {row["id"] for row in list_saved(conn)}
    if not item:
        st.error("Организация не найдена.")
        return
    st.header(item["name"])
    st.warning(DEMO_NOTICE)
    for label, value in [("Тип помощи", item["help_type"]),
                         ("Город / адрес", f'{item["city"]} / {item["address"]}'),
                         ("Формат", item["formats"]), ("Описание", item["description"]),
                         ("Кому может подойти", item["suitable_for"]),
                         ("Стоимость", item["cost"] or "не указано")]:
        st.markdown(f"**{label}**")
        st.write(value)
    st.markdown("**Дополнительно**")
    st.write("Круглосуточно: " + ("да" if item["round_the_clock"] else "нет"))
    st.write("Анонимное обращение: " + ("да" if item["anonymous"] else "не указано"))
    st.write("Семейная консультация: " + ("да" if item["family_consultation"] else "нет"))
    st.write("Медицинская помощь: " + ("да" if item["medical_help"] else "нет"))
    st.markdown("**Контакты**")
    st.write(f'{item["phone"]} · {item["website"]}')
    st.caption("Нажатие фиксируется как действие в демо, но не означает, что связь состоялась.")
    cols = st.columns(2)
    actions = [("Позвонить", "позвонить"), ("Написать", "написать"),
               ("Открыть сайт", "открыть сайт")]
    for index, (label, action) in enumerate(actions):
        if cols[index % 2].button(label, key=f'contact_{action}', use_container_width=True):
            with closing(get_conn()) as conn, conn:
                record_action(conn, item["id"], action)
            st.info("DEMO: действие записано локально; внешний сервис не открывался.")
    if item["id"] in saved_ids:
        st.success("Сохранено в «Мои варианты помощи».")
    elif st.button("Сохранить в мои варианты", type="primary", use_container_width=True):
        with closing(get_conn()) as conn, conn:
            save_option(conn, item["id"])
        st.rerun()


def _medical_emergency_button(key):
    if st.button("Мне нужна срочная помощь", key=key, type="primary", use_container_width=True):
        st.session_state.page = "medical_emergency"
        st.rerun()


def render_medical_emergency():
    if st.button("← Вернуться к медицинской помощи"):
        st.session_state.page = "medical_help"
        st.rerun()
    st.header("Экстренная помощь")
    render_emergency_block()


def render_medical_help():
    if st.button("← Вернуться в «Найти помощь»"):
        st.session_state.page = "find_help"
        st.rerun()
    st.header("Медицинская помощь")
    st.write("Если тебе нужна медицинская помощь, здесь можно будет найти подходящее учреждение рядом.")
    _medical_emergency_button("medical_urgent_top")

    if st.session_state.get("medical_from_sos"):
        st.info("Сейчас тебе нужна дополнительная помощь?")
        cols = st.columns(2)
        if cols[0].button("Позвонить человеку поддержки", use_container_width=True):
            st.session_state.page = "human_help"; st.rerun()
        if cols[1].button("Поговорить с консультантом", use_container_width=True):
            st.session_state.page = "human_help"; st.rerun()
        if cols[0].button("Найти медицинскую помощь", use_container_width=True):
            st.session_state.medical_from_sos = False; st.rerun()
        if cols[1].button("Экстренная помощь", use_container_width=True):
            st.session_state.page = "medical_emergency"; st.rerun()

    st.subheader("Виды помощи")
    st.write("Медицинский детокс · наркологическая клиника · стационар · амбулаторная наркологическая помощь · врач-нарколог · психиатрическая / психотерапевтическая помощь · экстренная помощь")
    st.info("Медицинская оценка / детокс: необходимость конкретных процедур определяет медицинский специалист.")

    st.subheader("Где искать помощь?")
    location_col, future_col = st.columns(2)
    city = location_col.text_input("Город", placeholder="Например, Москва")
    district = location_col.text_input("Район", placeholder="Можно оставить пустым")
    future_col.button("📍 Использовать моё местоположение", disabled=True, use_container_width=True)
    future_col.caption("Будет доступно в мобильной версии.")
    st.caption("В будущей мобильной версии местоположение будет использоваться только по разрешению пользователя для поиска помощи рядом.")

    with st.expander("Фильтры", expanded=True):
        need = st.selectbox("Что нужно?", ["не знаю", "медицинский детокс", "врач-нарколог", "стационар", "амбулаторная помощь", "психиатр / психотерапевт"])
        when = st.selectbox("Когда нужна помощь?", ["сейчас", "сегодня", "в ближайшие дни", "просто изучаю варианты"])
        formats = st.multiselect("Формат", ["круглосуточно", "по записи", "стационар", "амбулаторно"])
        cost = st.selectbox("Стоимость", ["не важно", "бесплатно", "платно", "неизвестно"])

    if st.button("Не знаю, куда обращаться", use_container_width=True):
        st.session_state.medical_guide_open = not st.session_state.get("medical_guide_open", False)
    if st.session_state.get("medical_guide_open"):
        explanations = {
            "Медицинский детокс": "Медицинская помощь при интоксикации или синдроме отмены под наблюдением специалистов.",
            "Стационар": "Помощь с нахождением в медицинском учреждении.",
            "Амбулаторная помощь": "Консультации и лечение без постоянного проживания в учреждении.",
            "Нарколог": "Врач, который может оценить состояние и предложить дальнейшую медицинскую тактику.",
        }
        st.caption("Эта справка не определяет автоматически, какая услуга тебе нужна.")
        for title, body in explanations.items():
            st.markdown(f"### {title}"); st.write(body)

    st.subheader("Карта — будет доступна в полной версии")
    st.caption("Сейчас показан DEMO-список. Карты и геолокационные API не подключены.")
    with closing(get_conn()) as conn:
        items = filter_medical_organizations(SQLiteMedicalOrganizationSource(conn).list(), city, district, need, when, formats, cost)
    if not items:
        st.info("По выбранным DEMO-фильтрам вариантов нет. Измени город или параметры поиска.")
    for item in items:
        with st.container(border=True):
            st.subheader(item["name"])
            st.warning(MEDICAL_DEMO_NOTICE)
            st.write(f'{item["help_type"]} · {item["city"]}, {item["address"]}')
            st.write(f'{item["schedule"]} · {item["formats"]} · {item["distance"]}')
            if st.button("Открыть карточку", key=f'medical_open_{item["id"]}', use_container_width=True):
                st.session_state.medical_organization_id = item["id"]
                st.session_state.page = "medical_detail"; st.rerun()


def render_medical_detail():
    if st.button("← К медицинской помощи"):
        st.session_state.page = "medical_help"; st.rerun()
    _medical_emergency_button("medical_detail_urgent")
    with closing(get_conn()) as conn:
        item = get_organization(conn, st.session_state.get("medical_organization_id"))
        saved_ids = {row["id"] for row in list_saved(conn)}
    if not item or not item.get("is_medical_catalog"):
        st.error("DEMO-учреждение не найдено."); return
    st.header(item["name"]); st.warning(MEDICAL_DEMO_NOTICE)
    fields = [("Тип помощи", item["help_type"]), ("Адрес", f'{item["city"]}, {item["address"]}'),
              ("Режим работы", item["schedule"]), ("Формат", item["formats"]),
              ("Описание", item["description"]), ("Стоимость", item["cost"]),
              ("Контакты", f'{item["phone"]} · {item["website"]}')]
    for label, value in fields:
        st.markdown(f"**{label}**"); st.write(value)
    st.caption("Все контакты тестовые; внешние действия в DEMO не выполняются.")
    cols = st.columns(2)
    for index, label in enumerate(["Позвонить", "Построить маршрут", "Открыть сайт"]):
        if cols[index % 2].button(label, key=f'med_action_{index}', use_container_width=True):
            with closing(get_conn()) as conn, conn: record_action(conn, item["id"], label.lower())
            st.info("DEMO: действие отмечено локально, внешний сервис не открывался.")
    if item["id"] in saved_ids:
        st.success("Сохранено в «Мои варианты помощи».")
    elif st.button("Сохранить", type="primary", use_container_width=True):
        with closing(get_conn()) as conn, conn: save_option(conn, item["id"])
        st.rerun()


def render_find_help():
    if st.button("← Вернуться на главный экран"):
        go_to_help("home")
    st.header("🤝 Найти помощь")
    st.write("Иногда поддержки приложения недостаточно. Здесь можно будет найти подходящий вариант профессиональной помощи.")
    st.info("Если чувствуешь, что нужна дополнительная поддержка, можно посмотреть доступные варианты.")
    st.warning("Каталог демонстрационный и не заменяет экстренную помощь. " + DEMO_NOTICE)
    if st.button("🤝 Поговорить с человеком", use_container_width=True):
        st.session_state.page = "human_help"
        st.rerun()
    if st.button("🏥 Медицинская помощь рядом", type="primary", use_container_width=True):
        st.session_state.medical_from_sos = False
        st.session_state.page = "medical_help"
        st.rerun()
    left, right = st.columns(2)
    if left.button("Мои варианты помощи", use_container_width=True):
        go_to_help("saved_help")
    if right.button("Не знаю, какой вариант мне нужен", use_container_width=True):
        go_to_help("help_guide")

    category_labels = ["Реабилитационные центры", "Амбулаторная помощь", "Медицинская помощь",
                       "Психолог / психотерапевт", "Группы поддержки", "Консультант", "Горячая линия"]
    category_map = dict(zip(category_labels, [*HELP_TYPES, "горячая линия"]))
    selected_label = st.selectbox("Выбери тип помощи", ["Не выбрано", *category_labels])
    if selected_label == "Не выбрано":
        st.caption("Сначала выбери категорию — каталог не будет показан целиком.")
    elif category_map[selected_label] == "горячая линия":
        st.info("Горячая линия будет добавлена после проверки реальных контактов. В DEMO вымышленные экстренные номера не показываются.")
    else:
        with st.expander("Фильтры", expanded=True):
            city_choice = st.selectbox("Город", ["Любой", "Москва", "Санкт-Петербург", "Казань", "Екатеринбург", "Новосибирск", "Ввести вручную"])
            city = st.text_input("Напиши город") if city_choice == "Ввести вручную" else ("" if city_choice == "Любой" else city_choice)
            formats = st.multiselect("Формат", ["стационар", "амбулаторно", "онлайн", "очно"])
            cost = st.selectbox("Стоимость", ["Любая", "бесплатно", "платно", "не указано"])
            anonymity = st.selectbox("Анонимность", ["Любая", "анонимно", "не указано"])
        with closing(get_conn()) as conn:
            items = list_organizations(conn, city, category_map[selected_label], formats,
                                       "" if cost == "Любая" else cost,
                                       "" if anonymity == "Любая" else anonymity)
        st.subheader("Демонстрационные варианты")
        if not items:
            st.info("По выбранным фильтрам демо-вариантов нет.")
        for item in items:
            with st.container(border=True):
                st.subheader(item["name"])
                st.write(f'{item["city"]} · {item["formats"]} · {item["cost"]}')
                st.warning(DEMO_NOTICE)
                if st.button("Открыть карточку", key=f'open_org_{item["id"]}', use_container_width=True):
                    st.session_state.help_organization_id = item["id"]
                    go_to_help("help_detail")

    st.divider()
    with closing(get_conn()) as conn:
        prefs = load_preferences(conn)
    with st.expander("Что для тебя важно при выборе помощи?"):
        with st.form("help_preferences_form"):
            priorities = st.multiselect("Можно выбрать несколько", HELP_PRIORITIES,
                                        default=prefs["priorities"])
            if st.form_submit_button("Сохранить локально", use_container_width=True):
                with closing(get_conn()) as conn, conn:
                    save_preferences(conn, {**prefs, "priorities": priorities})
                st.success("Ответы сохранены локально. AI-рекомендации не используются.")


def render_next_day_checkin(episode_id):
    st.info("Как ты сегодня после вчерашнего?")
    with st.form("next_day_post_use"):
        wellbeing = optional_scale("Самочувствие: 0–10", "follow_wellbeing")
        mood = optional_scale("Настроение: 0–10", "follow_mood")
        stress = optional_scale("Стресс: 0–10", "follow_stress")
        craving = optional_scale("Тяга: 0–10", "follow_craving")
        needs_help = st.radio("Нужна ли помощь?", ["Не указывать", "Да", "Нет"], horizontal=True)
        if st.form_submit_button("Сохранить check-in", use_container_width=True):
            with closing(get_conn()) as conn, conn:
                save_post_use_checkin(conn, episode_id, {
                    "wellbeing": wellbeing, "mood": mood, "stress": stress,
                    "craving": craving, "needs_help": needs_help,
                })
            st.success("Check-in сохранён. Опора не делает медицинских заключений по этим ответам.")
            st.rerun()



def get_setting(key, default=""):
    with closing(get_conn()) as conn:
        row = conn.execute("SELECT value FROM app_settings WHERE key = ?", (key,)).fetchone()
    return row[0] if row else default


def set_setting(key, value):
    with closing(get_conn()) as conn, conn:
        conn.execute("INSERT INTO app_settings(key,value) VALUES(?,?) "
                     "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value)))


def disable_demo_mode():
    """Reset the persisted demo switch safely before Streamlit creates widgets."""
    st.session_state.demo_toggle = False
    set_setting("demo_mode", 0)


def navigate(page):
    page = page if page in VISIBLE_ROUTES else "home"
    st.session_state.page = page
    st.rerun()


def render_checkin_form(key="checkin"):
    with st.form(key):
        mood = st.slider("Настроение", 0, 10, 5)
        stress = st.slider("Стресс", 0, 10, 5)
        craving = st.slider("Тяга", 0, 10, 0)
        sleep = st.slider("Сон", 0, 10, 5)
        trigger = st.text_input("Что могло повлиять?", placeholder="Например: усталость или разговор")
        note = st.text_area("Что хочется запомнить?", placeholder="Необязательно")
        if st.form_submit_button("Сохранить", use_container_width=True):
            save_checkin(mood, stress, craving, sleep, trigger, note)
            st.success("Состояние сохранено")
            st.rerun()


def render_onboarding():
    step = st.session_state.get("onboarding_step", 0)
    slides = [
        ("Опора рядом в обычные и сложные дни", "Спокойное пространство для ежедневного восстановления."),
        ("Отмечай состояние — чтобы лучше понимать себя", "Короткий check-in занимает меньше минуты."),
        ("Если станет тяжело — помощь всегда будет рядом", "План, люди поддержки и безопасные следующие шаги доступны без поиска."),
    ]
    st.caption(f"ЗНАКОМСТВО · {step + 1} ИЗ 3")
    st.title(slides[step][0]); card("", slides[step][1], hero=True)
    label = "Начать" if step == 2 else "Далее"
    if st.button(label, type="primary", use_container_width=True):
        if step < 2:
            st.session_state.onboarding_step = step + 1; st.rerun()
        set_setting("onboarding_complete", "1")
        st.session_state.onboarding_step = 0; st.rerun()
    if step == 2 and st.button("Пропустить пока", use_container_width=True):
        set_setting("onboarding_complete", "1"); st.rerun()


def demo_snapshot():
    """Adapt the central demo provider to the unchanged Home presentation."""
    snapshot = build_demo_snapshot()
    latest = snapshot.checkins[-1]
    return {"days": snapshot.current_days, "last30": snapshot.last_30_days,
            "checkins_week": len(snapshot.checkins_between(snapshot.today-timedelta(days=6), snapshot.today)),
            **{key: latest[key] for key in ("mood", "stress", "craving", "sleep")},
            "reason": snapshot.profile["reason"], "sos": len(snapshot.sos_entries),
            "reminders": snapshot.profile["reminders"]}


def _home_header(greeting):
    st.markdown(
        f'<header class="opora-home-header"><p class="opora-home-brand">Опора</p>'
        f'<p class="opora-home-greeting">{greeting}</p></header>',
        unsafe_allow_html=True,
    )


def render_home(demo=False):
    with hub_screen("home"):
        hour = datetime.now().hour
        greeting = "Доброе утро" if hour < 12 else ("Добрый день" if hour < 18 else "Добрый вечер")
        _home_header(greeting)
        # Demo is an isolated presentation snapshot; real mode only reads persisted rows.
        snap = demo_snapshot() if demo else None
        home_data = None if demo else load_home_view_model()
        values = snap or home_data["latest"]
        craving = int(values["craving"]) if values is not None else None
        support_level = craving_support_level(craving) if craving is not None else "regular"

        if snap:
            current_days, last_30 = snap["days"], snap["last30"]
        else:
            current_days = home_data["totals"]["current_days"]
            last_30 = home_data["totals"]["last_30_days"]

        if current_days is None:
            hero_image("Твой путь начинается с первого шага",
                       "Укажи дату начала, когда будешь готов.", image="home_progress.webp", home=True)
            with st.expander("Указать дату начала"):
                with st.form("home_start_date"):
                    started = st.date_input("Дата начала", max_value=date.today())
                    if st.form_submit_button("Сохранить дату", use_container_width=True):
                        save_sobriety_start_date(started); st.rerun()
        else:
            hero_image("дня в текущей серии", f"{last_30} из последних 30 дней без употребления",
                       image="home_progress.webp", position="center", value=current_days, home=True)

        home_section_header("Как ты сегодня?")
        mood = values["mood"] if values is not None else None
        stress = values["stress"] if values is not None else None
        sleep = values["sleep"] if values is not None else None
        metric_grid(
            metric_card("Настроение", format_home_metric(mood), "mood", render=False),
            metric_card("Стресс", format_home_metric(stress), "bolt", render=False),
            metric_card(
                "Тяга",
                format_home_metric(craving),
                "favorite",
                surface="alert" if support_level == "high" else "standard",
                render=False,
            ),
            metric_card("Сон", format_home_metric(sleep, sleep=True), "bedtime", render=False),
            home=True,
        )
        checkin_label = home_checkin_label(values is not None)
        home_primary_action(checkin_label, "checkin")

        reason = snap["reason"] if snap else home_data["reason"]
        if reason:
            home_reason_card(f"«{str(reason).strip().rstrip('.')}».")
        else:
            home_reason_card("Добавь то, ради чего хочешь продолжать.")
            nav_row("Добавить причину", "Сохранить личную опору", "plan", icon_name="plus")

        home_support_action("Мне сейчас тяжело", "Быстрые шаги, чтобы пережить этот момент", "sos",
                            icon_name="shield", tone="coral")
        home_support_action("Поговорить с человеком", "Связаться с человеком, которому доверяешь", "human_help",
                            icon_name="phone", tone="blue")

        if snap:
            today_reminders = snap["reminders"]
            reminder_count = len(today_reminders)
        else:
            reminder_count = home_data["reminder_count"]
            today_reminders = home_data["reminders"]
        home_section_header("Сегодня", action="Все", action_route="reminders")
        if today_reminders:
            reminder_rows(home_reminder_preview(today_reminders), home=True)
        else:
            card("Сегодня пока ничего не запланировано", "Можно добавить одно поддерживающее действие.", surface="soft")
        if reminder_count == 0:
            nav_row("Добавить напоминание", "Внутри приложения", "reminders", icon_name="plus")

def render_progress(demo=False):
    with hub_screen("progress"):
        screen_header("Прогресс", "Твой путь складывается из каждого дня.")
        if demo:
            snapshot=build_demo_snapshot()
            df=pd.DataFrame(snapshot.checkins); df["created_at"]=pd.to_datetime(df["created_at"])
            totals={"current_days":snapshot.current_days,"last_30_days":snapshot.last_30_days}
            periods=snapshot.recovery_periods
            episode_times=[item["occurred_at"] for item in snapshot.use_episodes]
            patterns=snapshot.patterns
            week_start=pd.Timestamp(snapshot.today)-pd.Timedelta(days=6)
            recent=df[df.created_at>=week_start] if not df.empty else df
            averages={key:(float(recent[key].mean()) if not recent.empty else None)
                      for key in ('mood','stress','craving','sleep')}
        else:
            data=load_progress_view_model()
            df=data["checkins"]; totals=data["totals"]; periods=data["periods"]
            episode_times=data["episode_times"]; patterns=data["patterns"]
            averages=data["averages"]
        progress_summary(totals['current_days'],totals['last_30_days'])

        with hub_section("Последние 30 дней",key="progress_last30"):
            progress_30_day_grid(progress_day_states(periods,episode_times))

        with hub_section("Эта неделя",key="progress_week"):
            progress_weekly_metrics(averages)
            progress_navigation_card("Недельный отчёт","Подробнее о состоянии за неделю","weekly",key="weekly_report")

        days=totals['current_days'] or 0; checks=len(df)
        milestones=[("7 дней","Неделя текущей серии",days>=7),
                    ("30 дней","Месяц текущей серии",days>=30),
                    ("Регулярные отметки","Семь сохранённых check-in",checks>=7)]
        with hub_section("Достижения",key="progress_achievements"):
            progress_achievements(milestones)
            progress_navigation_card("Все достижения","Посмотреть значимые этапы","achievements",key="achievements")

        confirmed=[item for item in patterns if item['status']=='confirmed']
        pending=[item for item in patterns if item['status']=='pending']
        with hub_section("Личные закономерности",key="progress_patterns"):
            progress_pattern((confirmed or pending or [None])[0])
            progress_navigation_card("Все закономерности","Подтвердить или отклонить наблюдения","patterns",key="patterns")


def render_statistics():
    screen_header("Статистика", "Только на основе твоих отметок", back_route="progress")
    df=load_checkins()
    if df.empty: empty_state("Данных пока недостаточно", "Сделай несколько check-in, чтобы увидеть динамику")
    else:
        card("Последние 30 дней", "Настроение, стресс, тяга и сон", surface="soft")
        st.line_chart(df.tail(30).set_index("created_at")[["mood","stress","craving","sleep"]])
        recent=df.tail(7)
        metric_grid(metric_card("Настроение", f'{recent.mood.mean():.1f}/10', "smile", render=False), metric_card("Стресс", f'{recent.stress.mean():.1f}/10', "bolt", render=False))


def render_achievements(demo=False):
    screen_header("Достижения", "Без соревнования — только значимые шаги", back_route="progress")
    if demo:
        milestones=build_demo_snapshot().achievements()
    else:
        start=load_sobriety_start_date(); days=sobriety_days(start) if start else 0; checks=len(load_checkins())
        milestones=[("7 дней", "Неделя текущей серии", days>=7),("30 дней", "Месяц текущей серии",days>=30),("Регулярные отметки","Семь сохранённых check-in",checks>=7)]
    progress_full_achievements(milestones)


def render_patterns_page(demo=False):
    screen_header("Личные закономерности", "Подтверждай только то, что узнаёшь в себе", back_route="progress")
    if demo:
        patterns=build_demo_snapshot().patterns
        progress_section_header("Я подтвердил")
        for item in patterns:
            if item["status"] == "confirmed":
                progress_pattern_item(item, confirmed=True)
        progress_section_header("Опора заметила")
        for item in patterns:
            if item["status"] == "pending":
                progress_pattern_item(item)
        st.caption("Это наблюдения по сохранённым данным, а не прогноз или диагноз.")
    else:
        render_personal_patterns(progress_family=True)


def render_support_hub():
    with hub_screen("support"):
        screen_header("Помощь", "Выбери поддержку, которая нужна сейчас")
        nav_row("Поговорить с человеком", "Мои люди поддержки и консультация", "human_help", icon_name="phone", tone="blue")
        nav_row("Найти лечение", "Демо-каталог программ и специалистов", "find_help", icon_name="heart")
        nav_row("Медицинская помощь рядом", "Демо-карта и каталог", "medical_help", icon_name="hospital")
        nav_row("Мои люди поддержки", "Сохранённые контакты", "human_help", icon_name="group")
        section_header("Если прямо сейчас тяжело")
        nav_row("SOS", "Короткие безопасные шаги", "sos", icon_name="shield", tone="coral")
        nav_row("Я употребил", "Поддержка без стыда и обнуления прогресса", "post_use", icon_name="heart", tone="coral")


def render_care():
    with hub_screen("care"):
        screen_header("Забота", "Небольшие действия для повседневной опоры")
        nav_row("Питание", "Вода и приёмы пищи сегодня", "nutrition", icon_name="restaurant")
        nav_row("Мой план", "Действия, триггеры и люди", "plan", icon_name="checklist")
        nav_row("Личные причины", "То, ради чего важно продолжать", "profile", icon_name="heart")
        nav_row("Напоминания", "Планы внутри приложения", "reminders", icon_name="bell")
        nav_row("Мотивация дня", "Одна короткая мысль", "motivation", icon_name="sparkles")


def render_reminders():
    screen_header("Напоминания", "Работают только внутри приложения", back_route="care")
    reminders=load_reminders()
    if reminders.empty: empty_state("Напоминаний пока нет", "Добавь первое поддерживающее действие")
    else:
        reminder_rows([(str(x.reminder_time)[:5], x.title) for x in reminders.itertuples()])
    section_header("Добавить")
    with st.form("reminders_form"):
        title=st.text_input("Что напомнить?"); rdate=st.date_input("Дата"); rtime=st.time_input("Время")
        category=st.selectbox("Категория",["Лекарство","Встреча","Питание","Личное действие","Другое"])
        if st.form_submit_button("+ Добавить напоминание",use_container_width=True) and title.strip():
            save_reminder(title,rdate,rtime,category); st.rerun()


def render_motivation():
    screen_header("Мотивация дня", "Небольшая мысль без обещаний и оценок", back_route="care")
    hero_image("Сегодня достаточно одного бережного шага", "Возвращайся к своей причине и выбирай ближайшее полезное действие.", image="motivation.webp")
    reason=daily_reason(load_sobriety_reasons())
    if reason: info_card("Твоя личная причина", reason, surface="accent", icon_name="heart")


def render_about():
    with hub_screen("about"):
        screen_header("Я", "Профиль восстановления и настройки")
        nav_row("Профиль восстановления", "Цели, причины и личная поддержка", "profile", icon_name="user")
        nav_row("Мои достижения", "Значимые этапы пути", "achievements", icon_name="trophy")
        nav_row("Настройки", "Приватность, данные и приложение", "settings", icon_name="settings")
        nav_row("Ещё", "Экспорт, импорт и поддержка", "more", icon_name="apps")
        nav_row("Демо / презентация", "Изолированные фиктивные данные", "demo_settings", icon_name="science")


def render_settings():
    screen_header("Настройки", back_route="about")
    nav_row("Профиль", "Редактировать данные восстановления", "profile", icon_name="user")
    nav_row("Напоминания", "Только внутри приложения", "reminders", icon_name="bell")
    info_card("Конфиденциальность", "Данные этой версии хранятся локально в SQLite.", icon_name="shield")
    info_card("Доступ к данным для AI", "AI не подключён; данные ему не отправляются.", icon_name="sparkles")
    info_card("Язык", "Русский", icon_name="message")
    info_card("О приложении", "Опора · демонстрационная версия", icon_name="heart")


def render_more():
    screen_header("Ещё", "Данные и поддержка", back_route="about")
    info_card("Экспорт данных", "Скоро", icon_name="download")
    info_card("Импорт данных", "Скоро", icon_name="upload")
    info_card("Синхронизация", "Скоро", icon_name="settings")
    nav_row("Поддержка", "Вернуться к вариантам помощи", "support", icon_name="heart")


def render_checkin():
    screen_header("Ежедневный check-in", "Отметь состояние таким, какое оно есть", back_route="home")
    info_card("Четыре короткие шкалы", "Настроение, стресс, тяга и сон. Здесь нет правильных ответов.", surface="accent", icon_name="check")
    render_checkin_form("daily_checkin")


def render_demo_settings():
    screen_header("Настройки демо", "Фиктивные данные не смешиваются с локальными", back_route="about")
    enabled=st.toggle("Demo mode",value=st.session_state.get("demo_mode",False),key="demo_settings_toggle")
    if enabled != (get_setting("demo_mode","0")=="1"):
        set_setting("demo_mode",int(enabled)); st.session_state.demo_mode=enabled
    if st.button("Сбросить демо-данные",key="danger_reset_demo",use_container_width=True): disable_demo_mode(); st.rerun()


def render_bottom_navigation(active):
    bottom_nav(active if active in MAIN_ROUTES else "about" if active in {"profile","settings","more","demo_settings","ai"} else "progress" if active in {"statistics","weekly","achievements","patterns","helps"} else "care" if active in {"nutrition","plan","reminders","motivation"} else "support")


init_db()
inject_design_system()
st.markdown('<div class="opora-screen" aria-label="Экран Опоры"></div>', unsafe_allow_html=True)
if st.session_state.get("page") not in VISIBLE_ROUTES:st.session_state.page="home"
if get_setting("onboarding_complete") != "1":
    render_onboarding(); st.stop()

demo_mode=get_setting("demo_mode","0")=="1"; st.session_state.demo_mode=demo_mode
routes={
 "home":lambda:render_home(demo_mode),"progress":lambda:render_progress(demo_mode),"support":render_support_hub,"care":render_care,"about":render_about,
 "checkin":render_checkin,"statistics":render_statistics,"weekly":lambda:render_weekly(demo_mode),"achievements":lambda:render_achievements(demo_mode),"patterns":lambda:render_patterns_page(demo_mode),
 "sos":render_sos,"plan":render_sobriety_plan,"profile":render_profile,"helps":render_helps,"nutrition":render_nutrition,"ai":render_ai_assistant,
 "human_help":render_human_help,"post_use":render_post_use,"find_help":render_find_help,"help_detail":render_help_detail,"saved_help":render_saved_help,
 "help_guide":render_help_guide,"medical_help":render_medical_help,"medical_detail":render_medical_detail,"medical_emergency":render_medical_emergency,
 "settings":render_settings,"reminders":render_reminders,"motivation":render_motivation,"more":render_more,"demo_settings":render_demo_settings,
}
routes[st.session_state.page]()
render_bottom_navigation(st.session_state.page)

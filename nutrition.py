import json
import sqlite3
from contextlib import closing
from datetime import date, datetime, timedelta


MEALS = ("Завтрак", "Обед", "Ужин", "Перекусы")


def create_nutrition_tables(conn):
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS nutrition_settings (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            desired_meals INTEGER, liked_foods TEXT NOT NULL DEFAULT '[]',
            excluded_foods TEXT NOT NULL DEFAULT '[]', preferences TEXT NOT NULL DEFAULT '',
            allergies TEXT NOT NULL DEFAULT '', cooking_skill TEXT NOT NULL DEFAULT '',
            cooking_minutes INTEGER, budget TEXT NOT NULL DEFAULT '', kitchen_access TEXT,
            goal TEXT NOT NULL DEFAULT '', water_goal INTEGER, updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS nutrition_meals (
            id INTEGER PRIMARY KEY AUTOINCREMENT, meal_date TEXT NOT NULL,
            meal_type TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'eaten',
            feeling TEXT, energy INTEGER, mood INTEGER, created_at TEXT NOT NULL,
            UNIQUE(meal_date, meal_type)
        );
        CREATE TABLE IF NOT EXISTS nutrition_days (
            day TEXT PRIMARY KEY, water_marks INTEGER NOT NULL DEFAULT 0,
            energy INTEGER, updated_at TEXT NOT NULL
        );
    """)


def _json_list(value):
    return [item.strip() for item in (value or "").replace("\n", ",").split(",") if item.strip()]


def load_settings(db_file):
    with closing(sqlite3.connect(db_file)) as conn:
        row = conn.execute("SELECT desired_meals, liked_foods, excluded_foods, preferences, "
            "allergies, cooking_skill, cooking_minutes, budget, kitchen_access, goal, water_goal "
            "FROM nutrition_settings WHERE id=1").fetchone()
    keys = ("desired_meals", "liked_foods", "excluded_foods", "preferences", "allergies",
            "cooking_skill", "cooking_minutes", "budget", "kitchen_access", "goal", "water_goal")
    result = dict(zip(keys, row or (None, "[]", "[]", "", "", "", None, "", None, "", None)))
    result["liked_foods"] = ", ".join(json.loads(result["liked_foods"] or "[]"))
    result["excluded_foods"] = ", ".join(json.loads(result["excluded_foods"] or "[]"))
    return result


def save_settings(db_file, values):
    with closing(sqlite3.connect(db_file)) as conn, conn:
        conn.execute("""INSERT INTO nutrition_settings VALUES
            (1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET desired_meals=excluded.desired_meals,
            liked_foods=excluded.liked_foods, excluded_foods=excluded.excluded_foods,
            preferences=excluded.preferences, allergies=excluded.allergies,
            cooking_skill=excluded.cooking_skill, cooking_minutes=excluded.cooking_minutes,
            budget=excluded.budget, kitchen_access=excluded.kitchen_access,
            goal=excluded.goal, water_goal=excluded.water_goal, updated_at=excluded.updated_at""",
            (values.get("desired_meals"), json.dumps(_json_list(values.get("liked_foods")), ensure_ascii=False),
             json.dumps(_json_list(values.get("excluded_foods")), ensure_ascii=False),
             values.get("preferences", ""), values.get("allergies", ""), values.get("cooking_skill", ""),
             values.get("cooking_minutes"), values.get("budget", ""), values.get("kitchen_access"),
             values.get("goal", ""), values.get("water_goal"), datetime.now().isoformat(timespec="seconds")))


def set_meal(db_file, day, meal_type, status=None, feeling=None, energy=None, mood=None):
    with closing(sqlite3.connect(db_file)) as conn, conn:
        if status is None:
            conn.execute("DELETE FROM nutrition_meals WHERE meal_date=? AND meal_type=?", (str(day), meal_type))
        else:
            conn.execute("""INSERT INTO nutrition_meals
                (meal_date, meal_type, status, feeling, energy, mood, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(meal_date, meal_type) DO UPDATE SET status=excluded.status,
                feeling=excluded.feeling, energy=excluded.energy, mood=excluded.mood""",
                (str(day), meal_type, status, feeling, energy, mood,
                 datetime.now().isoformat(timespec="seconds")))


def load_day(db_file, day):
    with closing(sqlite3.connect(db_file)) as conn:
        meals = conn.execute("SELECT meal_type,status,feeling,energy,mood FROM nutrition_meals WHERE meal_date=?",
                             (str(day),)).fetchall()
        daily = conn.execute("SELECT water_marks,energy FROM nutrition_days WHERE day=?", (str(day),)).fetchone()
    return {"meals": {r[0]: {"status": r[1], "feeling": r[2], "energy": r[3], "mood": r[4]} for r in meals},
            "water": daily[0] if daily else 0, "energy": daily[1] if daily else None}


def save_day_state(db_file, day, water, energy=None):
    with closing(sqlite3.connect(db_file)) as conn, conn:
        conn.execute("""INSERT INTO nutrition_days(day,water_marks,energy,updated_at) VALUES(?,?,?,?)
            ON CONFLICT(day) DO UPDATE SET water_marks=excluded.water_marks,
            energy=excluded.energy,updated_at=excluded.updated_at""",
            (str(day), max(int(water), 0), energy, datetime.now().isoformat(timespec="seconds")))


def load_history(db_file, days=14, today=None):
    today = today or date.today()
    start = today - timedelta(days=days - 1)
    with closing(sqlite3.connect(db_file)) as conn:
        rows = conn.execute("""SELECT d.day, COUNT(CASE WHEN m.status='eaten' THEN 1 END),
            d.water_marks, COALESCE(d.energy, ROUND(AVG(m.energy)))
            FROM nutrition_days d LEFT JOIN nutrition_meals m ON m.meal_date=d.day
            WHERE d.day BETWEEN ? AND ? GROUP BY d.day ORDER BY d.day DESC""",
            (str(start), str(today))).fetchall()
        extra = conn.execute("""SELECT m.meal_date, COUNT(*), 0, ROUND(AVG(m.energy))
            FROM nutrition_meals m LEFT JOIN nutrition_days d ON d.day=m.meal_date
            WHERE d.day IS NULL AND m.meal_date BETWEEN ? AND ? AND m.status='eaten'
            GROUP BY m.meal_date ORDER BY m.meal_date DESC""", (str(start), str(today))).fetchall()
    return sorted(rows + extra, reverse=True)

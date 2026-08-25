import sqlite3
from datetime import date

from nutrition import (create_nutrition_tables, load_day, load_history, load_settings,
                       save_day_state, save_settings, set_meal)


def make_db(tmp_path):
    path = tmp_path / "nutrition.db"
    with sqlite3.connect(path) as conn:
        create_nutrition_tables(conn)
    return path


def test_empty_data_and_persistence(tmp_path):
    db = make_db(tmp_path)
    assert load_day(db, date(2026, 8, 25)) == {"meals": {}, "water": 0, "energy": None}
    assert load_history(db) == []

    set_meal(db, date(2026, 8, 25), "Завтрак", "eaten", "лучше", 7, 6)
    save_day_state(db, date(2026, 8, 25), 4, 7)
    reloaded = load_day(db, date(2026, 8, 25))
    assert reloaded["meals"]["Завтрак"]["feeling"] == "лучше"
    assert reloaded["water"] == 4


def test_settings_and_history(tmp_path):
    db = make_db(tmp_path)
    save_settings(db, {"desired_meals": 3, "liked_foods": "каша, яблоки",
        "excluded_foods": "", "preferences": "", "allergies": "орехи",
        "cooking_skill": "немного", "cooking_minutes": 20, "budget": "умеренный",
        "kitchen_access": "да", "goal": "поддерживать текущий режим", "water_goal": None})
    assert load_settings(db)["liked_foods"] == "каша, яблоки"

    day = date.today()
    set_meal(db, day, "Обед", "eaten", energy=6)
    set_meal(db, day, "Ужин", "skipped")
    save_day_state(db, day, 3, 6)
    row = load_history(db)[0]
    assert row[1:] == (1, 3, 6)


def test_meal_can_be_unmarked(tmp_path):
    db = make_db(tmp_path)
    day = date.today()
    set_meal(db, day, "Завтрак", "eaten")
    set_meal(db, day, "Завтрак", None)
    assert load_day(db, day)["meals"] == {}

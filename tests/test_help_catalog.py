import sqlite3

from help_catalog import (DEMO_ORGANIZATIONS, create_help_tables, list_organizations,
                          list_saved, load_preferences, remove_option, save_option,
                          save_preferences, update_note)


def connection():
    conn = sqlite3.connect(":memory:")
    create_help_tables(conn)
    return conn


def test_seed_is_idempotent_and_all_rows_are_demo():
    conn = connection()
    create_help_tables(conn)
    assert conn.execute("SELECT COUNT(*) FROM help_organizations").fetchone()[0] == len(DEMO_ORGANIZATIONS)
    assert conn.execute("SELECT COUNT(*) FROM help_organizations WHERE is_demo=1").fetchone()[0] == len(DEMO_ORGANIZATIONS)


def test_filters_by_city_type_format_and_cost():
    conn = connection()
    assert [x["name"] for x in list_organizations(conn, city="Казань")] == ["Группа «Вместе»"]
    assert len(list_organizations(conn, help_type="медицинская помощь")) == 1
    assert len(list_organizations(conn, formats=["онлайн"], cost="бесплатно", anonymity="анонимно")) == 1


def test_saved_option_note_and_removal_persist():
    conn = connection()
    organization_id = list_organizations(conn)[0]["id"]
    save_option(conn, organization_id)
    save_option(conn, organization_id)
    update_note(conn, organization_id, "Показать родственнику")
    assert len(list_saved(conn)) == 1
    assert list_saved(conn)[0]["note"] == "Показать родственнику"
    assert conn.execute("SELECT COUNT(*) FROM help_action_history").fetchone()[0] == 2
    remove_option(conn, organization_id)
    assert list_saved(conn) == []


def test_preferences_round_trip():
    conn = connection()
    save_preferences(conn, {"city": "Омск", "preferred_help_format": "психолог",
                            "budget": "платно", "anonymity_important": 1,
                            "needs_inpatient": 0, "priorities": ["анонимность", "онлайн"]})
    values = load_preferences(conn)
    assert values["city"] == "Омск"
    assert values["priorities"] == ["анонимность", "онлайн"]

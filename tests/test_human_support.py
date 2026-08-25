import sqlite3

from human_support import (create_human_support_tables, list_history,
                           list_support_contacts, load_country, load_permissions,
                           cancel_history_item, save_consultation_request,
                           save_country, save_permissions)


def database():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE support_contact(id INTEGER PRIMARY KEY, name TEXT, contact TEXT)")
    conn.execute("""CREATE TABLE sobriety_plan_contacts(id INTEGER PRIMARY KEY, name TEXT,
                 contact TEXT, comment TEXT DEFAULT '', suggest_in_sos INTEGER DEFAULT 0)""")
    create_human_support_tables(conn)
    return conn


def test_reuses_existing_contacts_without_duplicate_table():
    conn = database()
    conn.execute("INSERT INTO support_contact VALUES (1, 'Анна', '+7000')")
    conn.execute("INSERT INTO sobriety_plan_contacts VALUES (1, 'Анна', '+7000', 'сестра', 1)")
    conn.execute("INSERT INTO sobriety_plan_contacts VALUES (2, 'Илья', '@ilya', 'друг', 0)")
    assert [item["name"] for item in list_support_contacts(conn)] == ["Анна", "Илья"]
    assert not conn.execute("SELECT 1 FROM sqlite_master WHERE name='human_support_contacts'").fetchone()


def test_request_country_permissions_and_history_persist():
    conn = database()
    request_id = save_consultation_request(conn, "текстовый чат", "вечером", "Нужна поддержка", "сегодня")
    save_country(conn, "KZ", "Казахстан")
    save_permissions(conn, {"goals": True, "recent_sos": True})
    assert request_id == 1
    assert list_history(conn)[0]["status"] == "отправлено в демо"
    assert load_country(conn) == {"code": "KZ", "name": "Казахстан"}
    assert load_permissions(conn)["goals"] is True
    assert load_permissions(conn)["weekly_report"] is False
    assert cancel_history_item(conn, 1) is True
    assert list_history(conn)[0]["status"] == "отменено"
    columns = {row[1] for row in conn.execute("PRAGMA table_info(hotline_directory)")}
    assert {"country_code", "region", "help_type", "language", "is_24_7"} <= columns

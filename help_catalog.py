"""Local persistence for the DEMO professional-help catalogue."""

import json
from datetime import datetime


DEMO_NOTICE = "DEMO — данные приведены только для демонстрации интерфейса."

DEMO_ORGANIZATIONS = [
    ("Центр «Новый ориентир»", "реабилитация", "Москва", "Учебная улица, 10",
     "+7 000 000-00-01", "https://example.invalid/orientir",
     "Демонстрационная долгосрочная программа восстановления с проживанием.",
     "стационар", 1, "от 45 000 ₽/месяц", "платно", 1, 1, 1,
     ["телефон", "сообщение", "сайт"], "Тем, кто рассматривает программу с проживанием."),
    ("Служба «Рядом»", "амбулаторная программа", "Москва", "Тестовый проспект, 5",
     "+7 000 000-00-02", "https://example.invalid/ryadom",
     "Демонстрационные очные встречи со специалистами без проживания.",
     "амбулаторно, очно", 0, "от 2 500 ₽/встреча", "платно", 0, 1, 1,
     ["телефон", "сообщение", "сайт"], "Тем, кому важно продолжать жить дома."),
    ("Кабинет «Спокойный шаг»", "психологическая помощь", "Санкт-Петербург", "Примерная улица, 12",
     "+7 000 000-00-03", "https://example.invalid/step",
     "Демонстрационные индивидуальные консультации психолога очно и онлайн.",
     "амбулаторно, онлайн, очно", 0, "3 000–4 000 ₽", "платно", 1, 1, 0,
     ["телефон", "сообщение", "сайт"], "Тем, кто хочет обсудить восстановление со специалистом."),
    ("Группа «Вместе»", "группа поддержки", "Казань", "Демо-переулок, 3",
     "+7 000 000-00-04", "https://example.invalid/together",
     "Демонстрационные регулярные встречи участников восстановления.",
     "онлайн, очно", 0, "бесплатно", "бесплатно", 1, 0, 0,
     ["сообщение", "сайт"], "Тем, кому важны регулярные встречи и поддержка группы."),
    ("Консультант «Точка опоры»", "консультант", "Екатеринбург", "Онлайн",
     "+7 000 000-00-05", "https://example.invalid/support",
     "Демонстрационные консультации по выбору следующего шага.",
     "онлайн", 0, "не указано", "не указано", 0, 1, 0,
     ["телефон", "сообщение", "сайт"], "Тем, кто хочет спокойно рассмотреть доступные форматы."),
    ("Медицинская служба «Баланс»", "медицинская помощь", "Новосибирск", "Улица Макета, 8",
     "+7 000 000-00-06", "https://example.invalid/balance",
     "Демонстрационная медицинская оценка состояния и амбулаторное наблюдение.",
     "амбулаторно, очно", 1, "не указано", "не указано", 0, 1, 1,
     ["телефон", "сайт"], "Тем, кому нужна профессиональная медицинская оценка состояния."),
]


def create_help_tables(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS help_organizations (
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE,
        help_type TEXT NOT NULL, city TEXT NOT NULL, address TEXT NOT NULL,
        phone TEXT, website TEXT, description TEXT NOT NULL, formats TEXT NOT NULL,
        round_the_clock INTEGER NOT NULL DEFAULT 0, cost TEXT, cost_category TEXT NOT NULL,
        anonymous INTEGER, family_consultation INTEGER NOT NULL DEFAULT 0,
        medical_help INTEGER NOT NULL DEFAULT 0, contact_methods_json TEXT NOT NULL,
        suitable_for TEXT NOT NULL, is_demo INTEGER NOT NULL DEFAULT 1)
    """)
    conn.execute("""CREATE TABLE IF NOT EXISTS saved_help_options (
        organization_id INTEGER PRIMARY KEY, note TEXT NOT NULL DEFAULT '',
        saved_at TEXT NOT NULL, FOREIGN KEY(organization_id) REFERENCES help_organizations(id))
    """)
    conn.execute("""CREATE TABLE IF NOT EXISTS help_preferences (
        id INTEGER PRIMARY KEY CHECK(id=1), city TEXT NOT NULL DEFAULT '',
        preferred_help_format TEXT NOT NULL DEFAULT '', budget TEXT NOT NULL DEFAULT '',
        anonymity_important INTEGER, needs_inpatient INTEGER,
        priorities_json TEXT NOT NULL DEFAULT '[]', updated_at TEXT NOT NULL)
    """)
    conn.execute("""CREATE TABLE IF NOT EXISTS help_action_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,
        organization_id INTEGER NOT NULL, action TEXT NOT NULL,
        FOREIGN KEY(organization_id) REFERENCES help_organizations(id))
    """)
    conn.executemany("""INSERT OR IGNORE INTO help_organizations
        (name, help_type, city, address, phone, website, description, formats,
         round_the_clock, cost, cost_category, anonymous, family_consultation,
         medical_help, contact_methods_json, suitable_for, is_demo)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)""",
        [(*row[:14], json.dumps(row[14], ensure_ascii=False), row[15]) for row in DEMO_ORGANIZATIONS])


def list_organizations(conn, city="", help_type="", formats=(), cost="", anonymity=""):
    sql, params = "SELECT * FROM help_organizations WHERE is_demo=1", []
    if city.strip():
        sql += " AND city LIKE ? COLLATE NOCASE"; params.append(f"%{city.strip()}%")
    if help_type:
        sql += " AND help_type=?"; params.append(help_type)
    if formats:
        sql += " AND (" + " OR ".join("formats LIKE ?" for _ in formats) + ")"
        params.extend(f"%{value}%" for value in formats)
    if cost:
        sql += " AND cost_category=?"; params.append(cost)
    if anonymity == "анонимно":
        sql += " AND anonymous=1"
    elif anonymity == "не указано":
        sql += " AND anonymous IS NULL"
    cursor = conn.execute(sql + " ORDER BY city, name", params)
    keys = [item[0] for item in cursor.description]
    return [dict(zip(keys, row)) for row in cursor.fetchall()]


def get_organization(conn, organization_id):
    cursor = conn.execute("SELECT * FROM help_organizations WHERE id=?", (organization_id,))
    row = cursor.fetchone()
    return dict(zip([x[0] for x in cursor.description], row)) if row else None


def save_option(conn, organization_id):
    conn.execute("INSERT OR IGNORE INTO saved_help_options VALUES (?, '', ?)",
                 (organization_id, datetime.now().isoformat(timespec="seconds")))
    record_action(conn, organization_id, "сохранить")


def remove_option(conn, organization_id):
    conn.execute("DELETE FROM saved_help_options WHERE organization_id=?", (organization_id,))


def update_note(conn, organization_id, note):
    conn.execute("UPDATE saved_help_options SET note=? WHERE organization_id=?",
                 (note.strip(), organization_id))


def list_saved(conn):
    cursor = conn.execute("""SELECT o.*, s.note, s.saved_at FROM saved_help_options s
        JOIN help_organizations o ON o.id=s.organization_id ORDER BY s.saved_at DESC""")
    keys = [x[0] for x in cursor.description]
    return [dict(zip(keys, row)) for row in cursor.fetchall()]


def record_action(conn, organization_id, action):
    conn.execute("INSERT INTO help_action_history(created_at, organization_id, action) VALUES(?,?,?)",
                 (datetime.now().isoformat(timespec="seconds"), organization_id, action))


def load_preferences(conn):
    row = conn.execute("""SELECT city, preferred_help_format, budget, anonymity_important,
        needs_inpatient, priorities_json FROM help_preferences WHERE id=1""").fetchone()
    if not row:
        return {"city": "", "preferred_help_format": "", "budget": "",
                "anonymity_important": None, "needs_inpatient": None, "priorities": []}
    return dict(zip(("city", "preferred_help_format", "budget", "anonymity_important",
                     "needs_inpatient", "priorities"), (*row[:5], json.loads(row[5]))))


def save_preferences(conn, values):
    conn.execute("""INSERT INTO help_preferences VALUES(1,?,?,?,?,?,?,?)
        ON CONFLICT(id) DO UPDATE SET city=excluded.city,
        preferred_help_format=excluded.preferred_help_format, budget=excluded.budget,
        anonymity_important=excluded.anonymity_important, needs_inpatient=excluded.needs_inpatient,
        priorities_json=excluded.priorities_json, updated_at=excluded.updated_at""",
        (values.get("city", ""), values.get("preferred_help_format", ""),
         values.get("budget", ""), values.get("anonymity_important"),
         values.get("needs_inpatient"), json.dumps(values.get("priorities", []), ensure_ascii=False),
         datetime.now().isoformat(timespec="seconds")))

"""Local-only persistence for the DEMO «Поговорить с человеком» section."""

from datetime import datetime


CONSENT_OPTIONS = {
    "current_checkin": "мой текущий check-in",
    "goals": "мои цели",
    "triggers": "мои триггеры",
    "sobriety_plan": "мой план трезвости",
    "recent_sos": "последние SOS-эпизоды",
    "weekly_report": "недельный отчёт",
}


def create_human_support_tables(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS demo_consultation_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            contact_method TEXT NOT NULL,
            convenient_time TEXT NOT NULL DEFAULT '',
            message TEXT NOT NULL DEFAULT '',
            urgency TEXT NOT NULL CHECK (urgency IN
                ('не срочно', 'сегодня', 'как можно скорее')),
            status TEXT NOT NULL DEFAULT 'отправлено в демо' CHECK (status IN
                ('черновик', 'отправлено в демо', 'отменено'))
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS human_support_settings (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            country_code TEXT NOT NULL DEFAULT '',
            country_name TEXT NOT NULL DEFAULT ''
        )
    """)
    conn.execute("""
        INSERT OR IGNORE INTO human_support_settings(id, country_code, country_name)
        VALUES (1, '', '')
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS consultant_data_permissions (
            permission TEXT PRIMARY KEY,
            allowed INTEGER NOT NULL DEFAULT 0 CHECK (allowed IN (0, 1))
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS human_support_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            request_type TEXT NOT NULL,
            status TEXT NOT NULL CHECK (status IN
                ('черновик', 'отправлено в демо', 'отменено')),
            comment TEXT NOT NULL DEFAULT '',
            consultation_request_id INTEGER,
            FOREIGN KEY(consultation_request_id) REFERENCES demo_consultation_requests(id)
        )
    """)
    # The schema is deliberately ready for verified regional records. No real
    # phone numbers are seeded in the demo.
    conn.execute("""
        CREATE TABLE IF NOT EXISTS hotline_directory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country_code TEXT NOT NULL,
            region TEXT NOT NULL DEFAULT '',
            help_type TEXT NOT NULL,
            language TEXT NOT NULL,
            is_24_7 INTEGER NOT NULL DEFAULT 0,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            is_demo INTEGER NOT NULL DEFAULT 1,
            verified_at TEXT
        )
    """)


def list_support_contacts(conn):
    """Reuse both existing contact stores; never copy them into a new table."""
    contacts = []
    legacy = conn.execute("SELECT name, contact FROM support_contact WHERE id=1").fetchone()
    if legacy:
        contacts.append({"name": legacy[0], "contact": legacy[1], "comment": "",
                         "suggest_in_sos": True, "source": "Профиль восстановления"})
    rows = conn.execute("""SELECT name, contact, comment, suggest_in_sos
                         FROM sobriety_plan_contacts ORDER BY id""").fetchall()
    for name, contact, comment, suggest in rows:
        item = {"name": name, "contact": contact, "comment": comment,
                "suggest_in_sos": bool(suggest), "source": "Мой план трезвости"}
        if not any(c["name"] == name and c["contact"] == contact for c in contacts):
            contacts.append(item)
    return contacts


def save_consultation_request(conn, contact_method, convenient_time, message,
                              urgency, status="отправлено в демо"):
    now = datetime.now().isoformat(timespec="seconds")
    cursor = conn.execute("""INSERT INTO demo_consultation_requests
        (created_at, contact_method, convenient_time, message, urgency, status)
        VALUES (?, ?, ?, ?, ?, ?)""",
        (now, contact_method.strip(), convenient_time.strip(), message.strip(), urgency, status))
    conn.execute("""INSERT INTO human_support_history
        (created_at, request_type, status, comment, consultation_request_id)
        VALUES (?, 'Запрос консультанту', ?, ?, ?)""",
        (now, status, message.strip(), cursor.lastrowid))
    return cursor.lastrowid


def list_history(conn):
    rows = conn.execute("""SELECT id, created_at, request_type, status, comment,
                         consultation_request_id FROM human_support_history
                         ORDER BY created_at DESC, id DESC""").fetchall()
    keys = ("id", "created_at", "type", "status", "comment", "request_id")
    return [dict(zip(keys, row)) for row in rows]


def cancel_history_item(conn, history_id):
    row = conn.execute("SELECT consultation_request_id FROM human_support_history WHERE id=?",
                       (history_id,)).fetchone()
    if not row:
        return False
    conn.execute("UPDATE human_support_history SET status='отменено' WHERE id=?", (history_id,))
    if row[0]:
        conn.execute("UPDATE demo_consultation_requests SET status='отменено' WHERE id=?", (row[0],))
    return True


def load_country(conn):
    row = conn.execute("SELECT country_code, country_name FROM human_support_settings WHERE id=1").fetchone()
    return {"code": row[0], "name": row[1]} if row else {"code": "", "name": ""}


def save_country(conn, code, name):
    conn.execute("""INSERT INTO human_support_settings(id, country_code, country_name)
                    VALUES (1, ?, ?) ON CONFLICT(id) DO UPDATE SET
                    country_code=excluded.country_code, country_name=excluded.country_name""",
                 (code, name))


def load_permissions(conn):
    rows = dict(conn.execute("SELECT permission, allowed FROM consultant_data_permissions"))
    return {key: bool(rows.get(key, 0)) for key in CONSENT_OPTIONS}


def save_permissions(conn, permissions):
    for key in CONSENT_OPTIONS:
        conn.execute("""INSERT INTO consultant_data_permissions(permission, allowed) VALUES (?, ?)
                        ON CONFLICT(permission) DO UPDATE SET allowed=excluded.allowed""",
                     (key, int(bool(permissions.get(key, False)))))

"""Data model, DEMO source and filtering for nearby medical help.

The UI depends on ``MedicalOrganizationSource`` rather than on the seed itself,
so a verified API/database source can replace SQLite later.
"""

from dataclasses import dataclass
from typing import Protocol


MEDICAL_DEMO_NOTICE = "DEMO — учреждение вымышленное."


@dataclass(frozen=True)
class MedicalOrganization:
    name: str
    city: str
    district: str
    address: str
    help_type: str
    schedule: str
    care_format: str
    phone: str
    website: str
    description: str
    cost: str
    cost_category: str
    distance: str = ""


DEMO_MEDICAL_ORGANIZATIONS = (
    MedicalOrganization("Медцентр «Безопасный курс»", "Москва", "Северный", "Макетная улица, 14",
                        "медицинский детокс", "круглосуточно", "стационар", "+7 000 100-00-01",
                        "https://medical-one.example.invalid", "Медицинская оценка состояния и DEMO-наблюдение специалистов.",
                        "платно, цена уточняется", "платно", "DEMO: 2,4 км"),
    MedicalOrganization("Клиника «Ясный день»", "Москва", "Центральный", "Учебный проспект, 21",
                        "врач-нарколог", "по записи", "амбулаторно", "+7 000 100-00-02",
                        "https://medical-two.example.invalid", "Консультация врача и медицинская оценка без проживания.",
                        "платно", "платно", "DEMO: 4,1 км"),
    MedicalOrganization("Стационар «Тихая гавань»", "Санкт-Петербург", "Примерный", "Демонстрационный переулок, 7",
                        "стационар", "круглосуточно", "стационар", "+7 000 100-00-03",
                        "https://medical-three.example.invalid", "DEMO-стационар с наблюдением медицинских специалистов.",
                        "неизвестно", "неизвестно", "DEMO: 5,8 км"),
    MedicalOrganization("Кабинет «Ровный путь»", "Казань", "Учебный", "Улица Прототипов, 3",
                        "амбулаторная помощь", "по записи", "амбулаторно", "+7 000 100-00-04",
                        "https://medical-four.example.invalid", "Амбулаторные консультации и плановые визиты без проживания.",
                        "бесплатно", "бесплатно", "DEMO: 3,0 км"),
    MedicalOrganization("Центр «Диалог и опора»", "Екатеринбург", "Западный", "Тестовая улица, 9",
                        "психиатр / психотерапевт", "по записи", "амбулаторно", "+7 000 100-00-05",
                        "https://medical-five.example.invalid", "Психиатрическая и психотерапевтическая DEMO-помощь по записи.",
                        "платно", "платно", "DEMO: 6,2 км"),
)


class MedicalOrganizationSource(Protocol):
    def list(self) -> list[dict]: ...


class SQLiteMedicalOrganizationSource:
    def __init__(self, conn):
        self.conn = conn

    def list(self):
        cursor = self.conn.execute(
            "SELECT * FROM help_organizations WHERE is_medical_catalog=1 AND is_demo=1 ORDER BY city, name"
        )
        keys = [column[0] for column in cursor.description]
        return [dict(zip(keys, row)) for row in cursor.fetchall()]


def create_medical_catalog(conn):
    columns = {row[1] for row in conn.execute("PRAGMA table_info(help_organizations)")}
    additions = {"district": "TEXT NOT NULL DEFAULT ''", "schedule": "TEXT NOT NULL DEFAULT ''",
                 "distance": "TEXT NOT NULL DEFAULT ''", "is_medical_catalog": "INTEGER NOT NULL DEFAULT 0"}
    for column, definition in additions.items():
        if column not in columns:
            conn.execute(f"ALTER TABLE help_organizations ADD COLUMN {column} {definition}")
    conn.executemany("""INSERT OR IGNORE INTO help_organizations
        (name, help_type, city, district, address, phone, website, description, formats,
         round_the_clock, schedule, cost, cost_category, anonymous, family_consultation,
         medical_help, contact_methods_json, suitable_for, is_demo, is_medical_catalog, distance)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, 0, 1, '["телефон", "сайт"]',
                'Для самостоятельного сравнения вариантов медицинской помощи.', 1, 1, ?)""",
        [(o.name, o.help_type, o.city, o.district, o.address, o.phone, o.website,
          o.description, o.care_format, int(o.schedule == "круглосуточно"), o.schedule,
          o.cost, o.cost_category, o.distance) for o in DEMO_MEDICAL_ORGANIZATIONS])


def filter_medical_organizations(items, city="", district="", need="не знаю", when="", formats=(), cost="не важно"):
    city, district = city.strip().casefold(), district.strip().casefold()
    result = []
    for item in items:
        if city and city not in item["city"].casefold():
            continue
        if district and district not in item["district"].casefold():
            continue
        if need != "не знаю" and item["help_type"] != need:
            continue
        if when == "сейчас" and not item["round_the_clock"]:
            continue
        if formats and not any(value in (item["schedule"], item["formats"]) for value in formats):
            continue
        if cost != "не важно" and item["cost_category"] != cost:
            continue
        result.append(item)
    return result

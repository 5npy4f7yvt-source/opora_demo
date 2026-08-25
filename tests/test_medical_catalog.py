import sqlite3

from help_catalog import create_help_tables, list_saved, save_option
from medical_catalog import (DEMO_MEDICAL_ORGANIZATIONS, SQLiteMedicalOrganizationSource,
                             create_medical_catalog, filter_medical_organizations)


def connection():
    conn = sqlite3.connect(":memory:")
    create_help_tables(conn)
    create_medical_catalog(conn)
    return conn


def test_medical_seed_is_idempotent_and_fictional():
    conn = connection()
    create_medical_catalog(conn)
    items = SQLiteMedicalOrganizationSource(conn).list()
    assert len(items) == len(DEMO_MEDICAL_ORGANIZATIONS)
    assert all(item["is_demo"] and ".invalid" in item["website"] for item in items)
    assert all("+7 000" in item["phone"] for item in items)


def test_medical_filters_city_district_need_time_format_and_cost():
    items = SQLiteMedicalOrganizationSource(connection()).list()
    assert len(filter_medical_organizations(items, city="москва")) == 2
    assert len(filter_medical_organizations(items, district="север")) == 1
    assert len(filter_medical_organizations(items, need="стационар")) == 1
    assert all(item["round_the_clock"] for item in filter_medical_organizations(items, when="сейчас"))
    assert len(filter_medical_organizations(items, formats=("по записи",), cost="бесплатно")) == 1


def test_medical_item_uses_shared_saved_help_options():
    conn = connection()
    item = SQLiteMedicalOrganizationSource(conn).list()[0]
    save_option(conn, item["id"])
    assert list_saved(conn)[0]["name"] == item["name"]

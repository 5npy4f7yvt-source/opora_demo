import inspect
import math
import ast
from pathlib import Path

import streamlit as st

from ui_components import (
    DESIGN_SYSTEM_CSS,
    NAV_ITEMS,
    card,
    display_text,
    empty_state,
    hero_image,
    image_data_uri,
    inject_design_system,
    metric_card,
    section_header,
)


def test_display_text_never_exposes_none():
    assert display_text(None) == ""
    assert display_text(None, "Пока ничего нет") == "Пока ничего нет"
    assert display_text("None") == "None"
    assert display_text(math.nan) == ""
    assert display_text(float("nan"), "—") == "—"


def test_bottom_navigation_contract():
    labels, routes, icons = zip(*NAV_ITEMS)
    assert labels == ("Главная", "Прогресс", "Помощь", "Забота", "Я")
    assert routes == ("home", "progress", "support", "care", "about")
    assert all(icon.startswith(":material/") for icon in icons)
    assert "icon" in inspect.signature(st.button).parameters

    app_source = (Path(__file__).parents[1] / "app.py").read_text()
    tree = ast.parse(app_source)
    nav_node = next(node for node in tree.body
                    if isinstance(node, ast.FunctionDef)
                    and node.name == "render_bottom_navigation")
    source = ast.get_source_segment(app_source, nav_node)
    assert "with st.bottom:" in source
    assert "horizontal=True" in source
    assert "wrap=False" in source
    assert "horizontal_alignment=\"distribute\"" in source
    assert "st.columns" not in source
    assert "position:fixed" not in DESIGN_SYSTEM_CSS
    assert "translateX" not in DESIGN_SYSTEM_CSS


def test_global_design_tokens_and_phone_shell_contract():
    for token in ("--opora-bg", "--opora-surface", "--opora-text",
                  "--opora-accent", "--opora-danger-soft", "--opora-space-4",
                  "--opora-radius-card", "--opora-shadow-card"):
        assert token in DESIGN_SYSTEM_CSS
    assert "width:410px" in DESIGN_SYSTEM_CSS
    assert "@media(max-width:600px)" in DESIGN_SYSTEM_CSS
    assert "border-radius:0" in DESIGN_SYSTEM_CSS
    assert "env(safe-area-inset-bottom" in DESIGN_SYSTEM_CSS
    assert '[data-testid="stMain"]' in DESIGN_SYSTEM_CSS
    assert '[data-testid="stMainBlockContainer"]' in DESIGN_SYSTEM_CSS
    assert '[data-testid="stAppViewContainer"]>.main' not in DESIGN_SYSTEM_CSS
    assert ".block-container" not in DESIGN_SYSTEM_CSS


def test_visual_helpers_return_escaped_safe_markup():
    markup = card("<Название>", None, value=math.nan, render=False)
    assert "&lt;Название&gt;" in markup
    assert "None" not in markup and "nan" not in markup.lower()
    metric = metric_card("Сон", None, icon="☾", render=False)
    assert "Сон" in metric and "—" in metric
    assert "opora-metric" in metric
    assert "opora-section-header" in section_header("Сегодня", render=False)
    assert "Пока ничего нет" in empty_state(None, None, render=False)


def test_asset_helper_missing_and_hero_fallback():
    assert image_data_uri("missing.webp") is None
    assert image_data_uri("../../app.py") is None
    markup = hero_image("Опора", image="missing.webp", render=False)
    assert "opora-hero-image--fallback" in markup
    assert "background-image" not in markup


def test_home_metric_values_and_sleep_fallback_are_human_friendly():
    from ui_components import format_home_metric

    assert format_home_metric(7) == "7 / 10"
    assert format_home_metric(None) == "Не отмечено"
    assert format_home_metric(None, sleep=True) == "Не отмечен"
    for raw in (None, math.nan, "NaT", "null"):
        assert not any(token in format_home_metric(raw, sleep=True).lower()
                       for token in ("none", "nan", "nat", "null"))


def test_compact_reminders_escape_content():
    from ui_components import reminder_rows

    markup = reminder_rows([("09:00", "<Лекарство>")], render=False)
    assert "09:00" in markup and "&lt;Лекарство&gt;" in markup
    assert "opora-reminder" in markup

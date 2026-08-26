import inspect

import streamlit as st

from ui_components import NAV_ITEMS, display_text, inject_design_system


def test_display_text_never_exposes_none():
    assert display_text(None) == ""
    assert display_text(None, "Пока ничего нет") == "Пока ничего нет"
    assert display_text("None") == "None"


def test_bottom_navigation_contract():
    labels, routes, icons = zip(*NAV_ITEMS)
    assert labels == ("Главная", "Прогресс", "Помощь", "Забота", "Я")
    assert routes == ("home", "progress", "support", "care", "about")
    assert all(icon.startswith(":material/") for icon in icons)
    assert "icon" in inspect.signature(st.button).parameters

    css_source = inspect.getsource(inject_design_system)
    for contract in ("display:flex!important", "flex-direction:row!important",
                     "flex-wrap:nowrap!important", "position:fixed!important",
                     "env(safe-area-inset-bottom", "width:100%!important",
                     "transform:none!important"):
        assert contract in css_source

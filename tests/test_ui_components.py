import inspect

from ui_components import display_text, inject_design_system


def test_display_text_never_exposes_none():
    assert display_text(None) == ""
    assert display_text(None, "Пока ничего нет") == "Пока ничего нет"
    assert display_text("None") == ""
    assert display_text("NaN", "Пока ничего нет") == "Пока ничего нет"


def test_bottom_navigation_keeps_mobile_flex_contract():
    css_source = inspect.getsource(inject_design_system)
    for rule in (
        "display:flex!important",
        "flex-direction:row!important",
        "flex-wrap:nowrap!important",
        "flex:1 1 0!important",
        "padding:7px 9px env(safe-area-inset-bottom)!important",
        "calc(90px + env(safe-area-inset-bottom))",
        "transform:none!important",
    ):
        assert rule in css_source

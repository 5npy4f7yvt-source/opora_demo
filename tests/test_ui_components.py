from ui_components import display_text


def test_display_text_never_exposes_none():
    assert display_text(None) == ""
    assert display_text(None, "Пока ничего нет") == "Пока ничего нет"
    assert display_text("None") == "None"

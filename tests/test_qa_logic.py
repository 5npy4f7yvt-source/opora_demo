import pytest

from qa_logic import (craving_support_level, home_checkin_label,
                      home_reminder_preview, weekly_data_message)


@pytest.mark.parametrize("value, expected", [
    (0, "regular"), (3, "regular"), (4, "medium"),
    (7, "medium"), (8, "high"), (10, "high"),
])
def test_craving_bands_are_exclusive(value, expected):
    assert craving_support_level(value) == expected


def test_invalid_craving_is_rejected():
    with pytest.raises(ValueError):
        craving_support_level(11)


def test_sparse_weekly_summary_has_clear_messages():
    assert "записей пока нет" in weekly_data_message(0, 0)
    assert "недостаточно данных" in weekly_data_message(1, 0)
    assert weekly_data_message(2, 0) == ""
    assert weekly_data_message(0, 1) == ""


def test_demo_home_snapshot_has_complete_daily_context():
    from qa_logic import demo_home_snapshot

    snapshot = demo_home_snapshot()
    assert all(snapshot[key] is not None for key in
               ("days", "last30", "mood", "stress", "craving", "sleep", "reason"))
    assert snapshot["reminders"]


def test_high_craving_preserves_established_sos_threshold():
    assert craving_support_level(8) == "high"


def test_home_cta_reflects_todays_checkin_state():
    assert home_checkin_label(False) == "Отметить состояние"
    assert home_checkin_label(True) == "Изменить состояние"


def test_home_reminders_are_limited_to_three_in_source_order():
    reminders = [(f"0{i}:00", f"План {i}") for i in range(5)]
    assert home_reminder_preview(reminders) == reminders[:3]

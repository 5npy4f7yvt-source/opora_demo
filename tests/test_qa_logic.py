import pytest

from qa_logic import craving_support_level, weekly_data_message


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

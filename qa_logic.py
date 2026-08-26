"""Small, UI-independent rules used by the DEMO application's critical flows."""


def craving_support_level(craving):
    """Return one non-overlapping support band for a 0–10 craving value."""
    if not 0 <= craving <= 10:
        raise ValueError("craving must be between 0 and 10")
    if craving >= 8:
        return "high"
    if craving >= 4:
        return "medium"
    return "regular"


def weekly_data_message(checkin_count, sos_count):
    """Explain sparse weekly data rather than treating it as an error."""
    if checkin_count == 0 and sos_count == 0:
        return "За этот период записей пока нет."
    if checkin_count < 2 and sos_count == 0:
        return "Пока недостаточно данных для полноценного отчёта."
    return ""


def demo_home_snapshot():
    """Return a fresh, isolated set of presentation-only Home demo values."""
    return {"days": 24, "last30": 27, "checkins_week": 6, "mood": 7, "stress": 4,
            "craving": 2, "sleep": 7,
            "reason": "Хочу вернуть здоровье и снова заниматься спортом.", "sos": 2,
            "reminders": [("09:00", "Завтрак"), ("18:30", "Встреча группы"),
                          ("21:00", "Вечерний check-in")]}


def home_checkin_label(has_today_checkin):
    """Return the single Home CTA label without coupling tests to Streamlit."""
    return "Изменить состояние" if has_today_checkin else "Отметить состояние"


def home_reminder_preview(reminders, limit=3):
    """Keep Home a compact preview while preserving the source ordering."""
    return list(reminders)[:limit]

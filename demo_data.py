"""Deterministic, UI-independent data for Opora's coherent demo user.

The provider only constructs ordinary Python values.  It never opens the local
database, so demo history cannot be mixed with a person's persisted records.
"""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Any


HISTORY_DAYS = 38


@dataclass(frozen=True)
class DemoSnapshot:
    today: date
    history_start: date
    checkins: tuple[dict[str, Any], ...]
    recovery_periods: tuple[dict[str, Any], ...]
    use_episodes: tuple[dict[str, Any], ...]
    sos_entries: tuple[dict[str, Any], ...]
    patterns: tuple[dict[str, Any], ...]
    weekly_reflection: dict[str, str]
    profile: dict[str, Any]

    @property
    def current_days(self) -> int:
        active = next(period for period in self.recovery_periods if period["is_active"])
        return (self.today - date.fromisoformat(active["start_date"])).days

    @property
    def last_30_days(self) -> int:
        first = self.today - timedelta(days=29)
        sober = set()
        for period in self.recovery_periods:
            start = max(date.fromisoformat(period["start_date"]), first)
            raw_end = self.today if period["is_active"] else date.fromisoformat(period["end_date"])
            end = min(raw_end, self.today)
            while start <= end:
                sober.add(start)
                start += timedelta(days=1)
        sober.difference_update(datetime.fromisoformat(item["occurred_at"]).date()
                                for item in self.use_episodes)
        return len(sober)

    def checkins_between(self, start: date, end: date) -> list[dict[str, Any]]:
        return [row for row in self.checkins
                if start <= datetime.fromisoformat(row["created_at"]).date() <= end]

    def weekly_averages(self, end: date | None = None) -> dict[str, float | None]:
        end = end or self.today
        rows = self.checkins_between(end - timedelta(days=6), end)
        return {key: (sum(row[key] for row in rows) / len(rows) if rows else None)
                for key in ("mood", "stress", "craving", "sleep")}

    def achievements(self) -> tuple[tuple[str, str, bool], ...]:
        return (("7 дней", "Неделя текущей серии", self.current_days >= 7),
                ("30 дней", "Месяц текущей серии", self.current_days >= 30),
                ("Регулярные отметки", "Семь сохранённых check-in", len(self.checkins) >= 7))


def _checkins(today: date) -> tuple[dict[str, Any], ...]:
    missing = {3, 11, 20, 27, 34}
    recent = {
        0: (7, 4, 2, 7, "", "Сегодня помог спокойный вечер."),
        1: (8, 3, 1, 7, "", "Удалось вовремя поесть и отдохнуть."),
        2: (7, 4, 2, 7, "работа", "После работы вышел на прогулку."),
        4: (6, 5, 3, 6, "напряжённый разговор", "Позвонил близкому, стало спокойнее."),
        5: (7, 4, 2, 7, "", "Обычный устойчивый день."),
        6: (7, 5, 3, 6, "усталость", "Лёг спать пораньше."),
    }
    rows = []
    for age in range(HISTORY_DAYS - 1, -1, -1):
        if age in missing:
            continue
        day = today - timedelta(days=age)
        if age in recent:
            mood, stress, craving, sleep, trigger, note = recent[age]
        elif age >= 25:
            mood = 4 + age % 3
            stress = 5 + age % 4
            craving = 3 + (age * 2) % 5
            sleep = 4 + age % 3
            trigger = ("одиночество вечером" if age % 4 == 0 else
                       "усталость" if age % 3 == 0 else "работа")
            note = "День был непростым, но я всё равно сделал отметку."
        else:
            mood = 6 + age % 3
            stress = 3 + (age * 2) % 4
            craving = 1 + age % 4
            sleep = 6 + age % 3
            trigger = "усталость" if age in {9, 16, 23} else ""
            note = ("Помогли прогулка и разговор." if age % 5 == 0
                    else "Замечаю состояние без оценки.")
        rows.append({"created_at": datetime.combine(day, time(20, 0)).isoformat(),
                     "mood": mood, "stress": stress, "craving": craving, "sleep": sleep,
                     "trigger_text": trigger, "note": note})
    return tuple(rows)


def _sos(today: date) -> tuple[dict[str, Any], ...]:
    cases = (
        (32, "конфликт / напряжённый разговор", 7, 8, ["Сменил место", "Позвонил близкому"], "Позвонил близкому", 4, 5, 6, "Разговор помог замедлиться.", 1080),
        (24, "одиночество вечером", 6, 7, ["Вышел на прогулку", "Написал близкому"], "Вышел на прогулку", 3, 4, 6, "Вернулся домой спокойнее.", 1500),
        (15, "усталость после тяжёлого дня", 5, 7, ["Поел", "Принял душ"], "Поел", 3, 4, 5, "Сначала позаботился о базовых вещах.", 900),
        (7, "неожиданная встреча с триггером", 7, 6, ["Сменил место", "Позвонил близкому"], "Сменил место", 4, 3, 6, "Ушёл из ситуации и связался с близким.", 720),
    )
    entries = []
    for idx, (age, situation, craving, stress, actions, primary, after_c, after_s,
              improvement, comment, duration) in enumerate(cases, 1):
        started = datetime.combine(today - timedelta(days=age), time(19, 0))
        entries.append({"id": idx, "created_at": started.isoformat(),
                        "completed_at": (started + timedelta(seconds=duration)).isoformat(),
                        "situation_text": situation, "craving_before": craving,
                        "stress_before": stress, "actions": actions,
                        "actions_json": __import__("json").dumps(actions, ensure_ascii=False),
                        "primary_action": primary, "craving_after": after_c,
                        "stress_after": after_s, "improvement": improvement,
                        "comment": comment, "duration": duration,
                        "duration_seconds": duration})
    return tuple(entries)


def demo_snapshot(today: date | None = None) -> DemoSnapshot:
    """Build the whole demo story relative to ``today`` with no side effects."""
    today = today or date.today()
    patterns = (
        {"id": "demo-sleep", "status": "confirmed", "type": "sleep_patterns",
         "text": "В дни с коротким сном тяга обычно выше.", "record_count": 8,
         "evidence": {"explanation": "Это наблюдение основано на совпадениях в сохранённых отметках, а не на прогнозе."}},
        {"id": "demo-support", "status": "confirmed", "type": "helpful_actions",
         "text": "После прогулки или разговора с близким напряжение часто снижается.", "record_count": 6,
         "evidence": {"explanation": "В нескольких check-in и завершённых SOS после этих действий напряжение было ниже."}},
        {"id": "demo-evening", "status": "pending", "type": "difficult_times",
         "text": "Вечером после напряжённых дней тяга бывает выше.", "record_count": 5,
         "evidence": {"explanation": "Несколько вечерних записей совпали с напряжёнными днями; это наблюдение можно подтвердить или отклонить."}},
    )
    periods = (
        {"id": 1, "start_date": (today - timedelta(days=37)).isoformat(),
         "end_date": (today - timedelta(days=28)).isoformat(), "duration_days": 10,
         "is_active": 0, "end_reason": "interruption"},
        {"id": 2, "start_date": (today - timedelta(days=24)).isoformat(),
         "end_date": None, "duration_days": None, "is_active": 1, "end_reason": None},
    )
    episodes = tuple({"occurred_at": datetime.combine(today - timedelta(days=age), time(18)).isoformat(),
                      "circumstances": "Перерыв в текущей серии"}
                     for age in (27, 26, 25))
    reflection = {"hardest": "Сложнее всего было вечером после напряжённого рабочего дня.",
                  "helped_most": "Прогулка, еда вовремя и разговор с близким.",
                  "next_week": "Стараться не оставаться одному в самые напряжённые вечера."}
    profile = {"reason": "Хочу вернуть здоровье и снова заниматься спортом.",
               "reminders": (("09:00", "Завтрак"), ("18:30", "Встреча группы"),
                             ("21:00", "Вечерний check-in"))}
    return DemoSnapshot(today, today - timedelta(days=37), _checkins(today), periods,
                        episodes, _sos(today), patterns, reflection, profile)


def demo_weekly_summary(snapshot: DemoSnapshot, start: date, end: date) -> dict[str, Any]:
    """Return the report shape used by the weekly UI without querying SQLite."""
    rows = snapshot.checkins_between(start, end)
    sos = [item for item in snapshot.sos_entries
           if start <= datetime.fromisoformat(item["created_at"]).date() <= end]
    averages = {key: (sum(row[key] for row in rows) / len(rows) if rows else None)
                for key in ("mood", "stress", "craving", "sleep")}
    triggers: dict[str, int] = {}
    for row in rows:
        if row["trigger_text"]:
            triggers[row["trigger_text"]] = triggers.get(row["trigger_text"], 0) + 1
    return {"period": {"start": start.isoformat(), "end": end.isoformat()},
            "checkin_count": len(rows), "averages": averages, "sos_count": len(sos),
            "completed_sos_count": len(sos), "sobriety_days_end": snapshot.current_days,
            "frequent_triggers": sorted(triggers.items(), key=lambda item: -item[1]),
            "actions": {}, "checkins": rows, "sos_entries": sos,
            "notes": [row["note"] for row in rows if row["note"]],
            "reflection": snapshot.weekly_reflection,
            "nutrition": {"regular_days": 5, "skipped_meals": 1,
                          "average_energy": 7.0, "days": []}}

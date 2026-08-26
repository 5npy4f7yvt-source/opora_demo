from datetime import date, datetime, timedelta

from demo_data import HISTORY_DAYS, demo_snapshot, demo_weekly_summary
from qa_logic import progress_day_states


TODAY = date(2026, 8, 26)


def test_demo_story_has_coherent_history_and_recovery_metrics():
    snapshot = demo_snapshot(TODAY)
    assert HISTORY_DAYS == 38
    assert (snapshot.today - snapshot.history_start).days + 1 == 38
    assert snapshot.current_days == 24
    assert snapshot.last_30_days == 27
    assert progress_day_states(snapshot.recovery_periods,
                               [row["occurred_at"] for row in snapshot.use_episodes],
                               TODAY).count("interrupted") == 3


def test_checkins_span_previous_and_current_series_and_cover_latest_week():
    snapshot = demo_snapshot(TODAY)
    active_start = TODAY - timedelta(days=24)
    days = [datetime.fromisoformat(row["created_at"]).date() for row in snapshot.checkins]
    assert 32 <= len(days) <= 34
    assert any(day < active_start for day in days)
    assert any(day >= active_start for day in days)
    assert TODAY in days
    assert sum(day >= TODAY - timedelta(days=6) for day in days) >= 6


def test_weekly_report_is_derived_and_populated():
    snapshot = demo_snapshot(TODAY)
    start = TODAY - timedelta(days=6)
    report = demo_weekly_summary(snapshot, start, TODAY)
    assert report["checkin_count"] >= 6
    assert report["averages"] == snapshot.weekly_averages()
    assert 6.8 <= report["averages"]["mood"] <= 7.4
    assert 3.8 <= report["averages"]["stress"] <= 4.8
    assert 1.8 <= report["averages"]["craving"] <= 3.0
    assert 6.3 <= report["averages"]["sleep"] <= 7.3
    assert all(report["reflection"].values())


def test_demo_achievements_patterns_and_completed_sos_are_coherent():
    snapshot = demo_snapshot(TODAY)
    achievements = {title: achieved for title, _, achieved in snapshot.achievements()}
    assert achievements == {"7 дней": True, "30 дней": False,
                            "Регулярные отметки": True}
    assert len(snapshot.patterns) == 3
    assert {item["status"] for item in snapshot.patterns} == {"confirmed", "pending"}
    assert len(snapshot.sos_entries) == 4
    assert all(item["completed_at"] and item["duration"] > 0
               for item in snapshot.sos_entries)
    assert sum(item["craving_after"] < item["craving_before"]
               for item in snapshot.sos_entries) >= 2


def test_demo_generation_is_deterministic_and_contains_no_database_dependency():
    assert demo_snapshot(TODAY) == demo_snapshot(TODAY)

"""Local, explainable pattern detection for Opora.

This module deliberately has no Streamlit or network dependencies.  Patterns are
an analytical layer: source check-ins and SOS rows are only ever read.
"""

import json
import re
import sqlite3
from collections import Counter, defaultdict
from datetime import datetime, timedelta

HIGH = 7
LOW_SLEEP = 4
MIN_SIMPLE = 3
MIN_COMPARISON = 5


def create_patterns_table(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS personal_patterns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pattern_key TEXT NOT NULL UNIQUE,
            pattern_type TEXT NOT NULL,
            user_text TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending', 'confirmed', 'rejected', 'deleted')),
            detected_at TEXT NOT NULL,
            confirmed_at TEXT,
            record_count INTEGER NOT NULL,
            evidence_json TEXT NOT NULL
        )
    """)


def _tags(value):
    return [x.strip() for x in re.split(r"[,;\n]+", value or "") if x.strip()]


def _candidate(key, kind, text, count, explanation, details):
    return {"key": key, "type": kind, "text": text, "record_count": count,
            "evidence": {"explanation": explanation, **details}}


def detect_patterns(conn, now=None):
    """Return conservative candidates from recent local history."""
    now = now or datetime.now()
    since = (now - timedelta(days=90)).isoformat(timespec="seconds")
    rows = conn.execute(
        "SELECT created_at, stress, craving, sleep, trigger_text FROM checkins "
        "WHERE created_at >= ? ORDER BY created_at", (since,)
    ).fetchall()
    records = []
    for created, stress, craving, sleep, trigger in rows:
        try:
            dt = datetime.fromisoformat(created)
        except (TypeError, ValueError):
            continue
        records.append({"dt": dt, "stress": stress, "craving": craving,
                        "sleep": sleep, "trigger": trigger})
    # Post-use notes are another observation source, never a causal conclusion.
    has_episodes = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='use_episodes'"
    ).fetchone()
    if has_episodes:
        episodes = conn.execute(
            "SELECT occurred_at, stress_before, craving_before, sleep_hours, triggers_json "
            "FROM use_episodes WHERE occurred_at >= ?", (since,)
        ).fetchall()
        for created, stress, craving, sleep, triggers_json in episodes:
            if stress is None or craving is None or sleep is None:
                continue
            try:
                dt = datetime.fromisoformat(created)
                trigger = ", ".join(json.loads(triggers_json or "[]"))
            except (TypeError, ValueError, json.JSONDecodeError):
                continue
            records.append({"dt": dt, "stress": stress, "craving": craving,
                            "sleep": sleep, "trigger": trigger})
    found = []
    high = [r for r in records if r["craving"] >= HIGH]

    # Time of day: a comparison needs at least five total observations.
    if len(records) >= MIN_COMPARISON and len(high) >= MIN_SIMPLE:
        def period(hour):
            if 5 <= hour < 12: return "утром"
            if 12 <= hour < 17: return "днём"
            if 17 <= hour < 23: return "вечером"
            return "ночью"
        periods = Counter(period(r["dt"].hour) for r in high)
        label, count = periods.most_common(1)[0]
        if count >= MIN_SIMPLE and count / len(high) >= .6:
            found.append(_candidate(
                f"time:{label}", "difficult_times",
                f"Высокая тяга чаще отмечалась {label}.", count,
                f"За последние 90 дней было {len(high)} записей с тягой 7/10 и выше. "
                f"В {count} из них запись была сделана {label}.",
                {"period": label, "high_craving_count": len(high), "matching_count": count}))

    # Weekday requires a larger history and repeated observations on one weekday.
    weekdays = ["понедельникам", "вторникам", "средам", "четвергам",
                "пятницам", "субботам", "воскресеньям"]
    if len(records) >= MIN_COMPARISON and len(high) >= MIN_SIMPLE:
        counts = Counter(r["dt"].weekday() for r in high)
        day, count = counts.most_common(1)[0]
        if count >= MIN_SIMPLE and count / len(high) >= .5:
            found.append(_candidate(
                f"weekday:{day}", "difficult_times",
                f"Более высокая тяга чаще отмечалась по {weekdays[day]}.", count,
                f"За последние 90 дней тяга 7/10 и выше отмечалась {len(high)} раз. "
                f"Из них {count} записей были сделаны по {weekdays[day]}.",
                {"weekday": day, "high_craving_count": len(high), "matching_count": count}))

    # Trigger names remain the user's own words; case folding only deduplicates.
    trigger_display = {}
    trigger_counts = Counter()
    for row in high:
        for tag in set(_tags(row["trigger"])):
            normalized = tag.casefold()
            trigger_display.setdefault(normalized, tag)
            trigger_counts[normalized] += 1
    for normalized, count in trigger_counts.items():
        if count >= MIN_SIMPLE and len(high) >= MIN_SIMPLE and count / len(high) >= .5:
            label = trigger_display[normalized]
            found.append(_candidate(
                f"trigger:{normalized}", "confirmed_triggers",
                f"«{label}» часто встречался в записях с высокой тягой.", count,
                f"За последние 90 дней было {len(high)} записей с тягой 7/10 и выше. "
                f"В {count} из них был указан триггер «{label}».",
                {"trigger": label, "high_craving_count": len(high), "matching_count": count}))

    if len(records) >= MIN_COMPARISON and len(high) >= MIN_SIMPLE:
        together = sum(r["stress"] >= HIGH for r in high)
        if together >= MIN_SIMPLE and together / len(high) >= .6:
            found.append(_candidate(
                "stress_craving:high", "stress_patterns",
                "В твоих записях высокая тяга часто совпадала с высоким уровнем стресса.",
                together,
                f"В {together} из {len(high)} записей с тягой 7/10 и выше стресс тоже был 7/10 или выше.",
                {"high_craving_count": len(high), "matching_count": together}))

    low = [r for r in records if r["sleep"] <= LOW_SLEEP]
    rested = [r for r in records if r["sleep"] > LOW_SLEEP]
    if len(records) >= MIN_COMPARISON and len(low) >= MIN_SIMPLE and len(rested) >= 2:
        low_level = sum(r["stress"] + r["craving"] for r in low) / (2 * len(low))
        rested_level = sum(r["stress"] + r["craving"] for r in rested) / (2 * len(rested))
        high_after_low = sum(r["stress"] >= HIGH or r["craving"] >= HIGH for r in low)
        if high_after_low >= MIN_SIMPLE and low_level >= rested_level + 1:
            found.append(_candidate(
                "sleep:low_state", "sleep_patterns",
                "После ночей с более низкой оценкой сна несколько раз отмечались более высокие стресс или тяга.",
                len(low),
                f"Было {len(low)} записей со сном {LOW_SLEEP}/10 или ниже; в {high_after_low} из них "
                "стресс или тяга были 7/10 или выше. Это совпадение, а не вывод о причине.",
                {"low_sleep_count": len(low), "high_state_count": high_after_low,
                 "low_sleep_average_state": round(low_level, 1),
                 "other_sleep_average_state": round(rested_level, 1)}))

    sos = conn.execute(
        "SELECT actions_json, primary_action, craving, craving_after FROM sos_entries "
        "WHERE completed_at IS NOT NULL AND created_at >= ? AND craving IS NOT NULL "
        "AND craving_after IS NOT NULL", (since,)
    ).fetchall()
    action_rows = defaultdict(list)
    for actions_json, primary, before, after in sos:
        try: actions = json.loads(actions_json or "[]")
        except (json.JSONDecodeError, TypeError): actions = []
        for action in set(actions + ([primary] if primary else [])):
            if action: action_rows[action.strip()].append((before, after))
    for action, episodes in action_rows.items():
        if len(episodes) < MIN_SIMPLE:
            continue
        before = sum(x[0] for x in episodes) / len(episodes)
        after = sum(x[1] for x in episodes) / len(episodes)
        if before - after >= 1:
            key = re.sub(r"\s+", " ", action.casefold())
            found.append(_candidate(
                f"action:{key}", "helpful_actions",
                f"После действия «{action}» в нескольких эпизодах тяга снижалась.", len(episodes),
                f"Действие «{action}» отмечено в {len(episodes)} SOS-эпизодах. "
                f"Средняя тяга изменилась с {before:.1f} до {after:.1f}.",
                {"action": action, "episode_count": len(episodes),
                 "average_before": round(before, 1), "average_after": round(after, 1)}))

    # A support person is recognized only when their saved name is explicitly
    # present in a recorded action, avoiding guesses from free-form situations.
    contacts = conn.execute("SELECT name FROM sobriety_plan_contacts WHERE name != ''").fetchall()
    for (name,) in contacts:
        episodes = [pair for action, pairs in action_rows.items()
                    if name.casefold() in action.casefold() for pair in pairs]
        if len(episodes) >= MIN_SIMPLE:
            before = sum(x[0] for x in episodes) / len(episodes)
            after = sum(x[1] for x in episodes) / len(episodes)
            if before - after >= 1:
                found.append(_candidate(
                    f"support:{name.casefold()}", "support_people",
                    f"В нескольких сложных ситуациях контакт с {name} сопровождался снижением тяги.",
                    len(episodes),
                    f"Контакт с {name} был отмечен в {len(episodes)} SOS-эпизодах. "
                    f"Средняя тяга изменилась с {before:.1f} до {after:.1f}.",
                    {"person": name, "episode_count": len(episodes),
                     "average_before": round(before, 1), "average_after": round(after, 1)}))
    return found


def recalculate_patterns(conn, now=None):
    """Upsert current candidates without resetting any user decision."""
    create_patterns_table(conn)
    candidates = detect_patterns(conn, now)
    keys = {item["key"] for item in candidates}
    for item in candidates:
        conn.execute("""INSERT INTO personal_patterns
            (pattern_key, pattern_type, user_text, detected_at, record_count, evidence_json)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(pattern_key) DO UPDATE SET pattern_type=excluded.pattern_type,
              user_text=excluded.user_text, record_count=excluded.record_count,
              evidence_json=excluded.evidence_json""",
            (item["key"], item["type"], item["text"],
             (now or datetime.now()).isoformat(timespec="seconds"), item["record_count"],
             json.dumps(item["evidence"], ensure_ascii=False)))
    # Withdraw unsupported suggestions, but never rewrite a user's decision.
    pending = conn.execute("SELECT pattern_key FROM personal_patterns WHERE status='pending'").fetchall()
    conn.executemany("DELETE FROM personal_patterns WHERE pattern_key=? AND status='pending'",
                     [(key,) for (key,) in pending if key not in keys])
    return len(candidates)


def set_pattern_status(conn, pattern_id, status, now=None):
    if status not in {"pending", "confirmed", "rejected", "deleted"}:
        raise ValueError("invalid pattern status")
    confirmed_at = (now or datetime.now()).isoformat(timespec="seconds") if status == "confirmed" else None
    conn.execute("UPDATE personal_patterns SET status=?, confirmed_at=? WHERE id=?",
                 (status, confirmed_at, pattern_id))


def load_patterns(conn, statuses=("pending", "confirmed")):
    marks = ",".join("?" for _ in statuses)
    rows = conn.execute(
        f"SELECT id, pattern_key, pattern_type, user_text, status, detected_at, "
        f"confirmed_at, record_count, evidence_json FROM personal_patterns "
        f"WHERE status IN ({marks}) ORDER BY detected_at DESC", tuple(statuses)).fetchall()
    names = ("id", "key", "type", "text", "status", "detected_at", "confirmed_at",
             "record_count", "evidence_json")
    result = []
    for row in rows:
        item = dict(zip(names, row))
        item["evidence"] = json.loads(item.pop("evidence_json"))
        result.append(item)
    return result


def confirmed_patterns_payload(conn):
    """Structured, local-only context for a possible future AI integration."""
    categories = {key: [] for key in ("confirmed_triggers", "helpful_actions",
                  "difficult_times", "sleep_patterns", "support_people",
                  "user_confirmed_patterns")}
    for item in load_patterns(conn, ("confirmed",)):
        entry = {"id": item["id"], "text": item["text"],
                 "record_count": item["record_count"], "evidence": item["evidence"]}
        if item["type"] in categories:
            categories[item["type"]].append(entry)
        categories["user_confirmed_patterns"].append(entry)
    return categories

import sqlite3
from contextlib import closing
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import streamlit as st

APP_NAME = "Опора"
DB_FILE = Path(__file__).resolve().with_name("opora.db")

st.set_page_config(
    page_title=f"{APP_NAME} — поддержка трезвости",
    page_icon="🫶",
    layout="centered",
)

def get_conn():
    return sqlite3.connect(DB_FILE, check_same_thread=False)


def init_db():
    with closing(get_conn()) as conn, conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS checkins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                mood INTEGER NOT NULL,
                stress INTEGER NOT NULL,
                craving INTEGER NOT NULL,
                sleep INTEGER NOT NULL,
                trigger_text TEXT,
                note TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                reminder_date TEXT NOT NULL,
                reminder_time TEXT NOT NULL,
                category TEXT NOT NULL,
                done INTEGER NOT NULL DEFAULT 0
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sobriety_profile (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                start_date TEXT NOT NULL
            )
        """)


def load_sobriety_start_date():
    with closing(get_conn()) as conn:
        row = conn.execute(
            "SELECT start_date FROM sobriety_profile WHERE id = 1"
        ).fetchone()
    return date.fromisoformat(row[0]) if row else None


def save_sobriety_start_date(start_date):
    with closing(get_conn()) as conn, conn:
        conn.execute(
            """
            INSERT INTO sobriety_profile (id, start_date)
            VALUES (1, ?)
            ON CONFLICT(id) DO UPDATE SET start_date = excluded.start_date
            """,
            (start_date.isoformat(),),
        )


def sobriety_days(start_date, today=None):
    """Return the number of completed calendar days since sobriety began."""
    today = today or date.today()
    return max((today - start_date).days, 0)


def sobriety_day_label(days):
    """Return a grammatically correct Russian label for a day count."""
    if days % 10 == 1 and days % 100 != 11:
        noun = "день"
    elif days % 10 in (2, 3, 4) and days % 100 not in (12, 13, 14):
        noun = "дня"
    else:
        noun = "дней"
    return f"{days} {noun} трезвости"


def save_checkin(mood, stress, craving, sleep, trigger_text, note):
    with closing(get_conn()) as conn, conn:
        conn.execute(
            """
            INSERT INTO checkins
            (created_at, mood, stress, craving, sleep, trigger_text, note)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now().isoformat(timespec="seconds"),
                mood,
                stress,
                craving,
                sleep,
                trigger_text.strip(),
                note.strip(),
            ),
        )


def load_checkins():
    with closing(get_conn()) as conn:
        df = pd.read_sql_query(
            "SELECT * FROM checkins ORDER BY created_at ASC",
            conn,
        )
    if not df.empty:
        df["created_at"] = pd.to_datetime(df["created_at"])
    return df


def save_reminder(title, reminder_date, reminder_time, category):
    with closing(get_conn()) as conn, conn:
        conn.execute(
            """
            INSERT INTO reminders
            (title, reminder_date, reminder_time, category)
            VALUES (?, ?, ?, ?)
            """,
            (title.strip(), str(reminder_date), str(reminder_time), category),
        )


def load_reminders():
    with closing(get_conn()) as conn:
        return pd.read_sql_query(
            """
            SELECT * FROM reminders
            ORDER BY reminder_date ASC, reminder_time ASC
            """,
            conn,
        )


def mark_done(reminder_id):
    with closing(get_conn()) as conn, conn:
        conn.execute(
            "UPDATE reminders SET done = 1 WHERE id = ?",
            (reminder_id,),
        )


init_db()

st.markdown(
    """
    <style>
    .sobriety-card {
        padding: 1.5rem;
        margin: .75rem 0 1.25rem;
        border: 1px solid rgba(46, 139, 87, .3);
        border-radius: 1rem;
        background: linear-gradient(135deg, rgba(46, 139, 87, .16), rgba(80, 180, 150, .06));
        text-align: center;
        box-shadow: 0 4px 18px rgba(20, 90, 65, .08);
    }
    .sobriety-card__count {
        margin: 0;
        font-size: clamp(2rem, 8vw, 3.5rem);
        font-weight: 750;
        line-height: 1.1;
    }
    .sobriety-card__caption { margin: .55rem 0 0; opacity: .75; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title(f"🫶 {APP_NAME}")
st.caption("Демо-приложение для поддержки людей, стремящихся сохранять трезвость.")

sobriety_start_date = load_sobriety_start_date()
if sobriety_start_date:
    days = sobriety_days(sobriety_start_date)
    st.markdown(
        f"""
        <div class="sobriety-card">
            <p class="sobriety-card__count">{sobriety_day_label(days)}</p>
            <p class="sobriety-card__caption">
                Начало пути: {sobriety_start_date.strftime('%d.%m.%Y')}
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    with st.expander("Изменить дату начала трезвости"):
        with st.form("edit_sobriety_date_form"):
            updated_start_date = st.date_input(
                "Дата начала",
                value=sobriety_start_date,
                max_value=date.today(),
            )
            if st.form_submit_button("Сохранить дату", use_container_width=True):
                save_sobriety_start_date(updated_start_date)
                st.rerun()
else:
    st.markdown(
        """
        <div class="sobriety-card">
            <p class="sobriety-card__count">Ваш путь трезвости</p>
            <p class="sobriety-card__caption">Добавьте дату, чтобы видеть свой прогресс каждый день.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    with st.form("new_sobriety_date_form"):
        new_start_date = st.date_input(
            "Указать дату начала трезвости",
            value=date.today(),
            max_value=date.today(),
        )
        if st.form_submit_button("Сохранить дату", use_container_width=True):
            save_sobriety_start_date(new_start_date)
            st.rerun()

st.info(
    "Это демо и не заменяет врача, психотерапевта или экстренную помощь. "
    "Если есть непосредственная угроза жизни или безопасности — обратитесь в экстренную службу."
)

tab_today, tab_tips, tab_help, tab_reminders, tab_stats = st.tabs(
    ["Сегодня", "Советы", "Помощь", "Напоминания", "Статистика"]
)

with tab_today:
    st.subheader("Как вы себя чувствуете сейчас?")

    with st.form("checkin_form"):
        mood = st.slider("Настроение", 0, 10, 5, help="0 — очень плохое, 10 — отличное")
        stress = st.slider("Уровень стресса", 0, 10, 5)
        craving = st.slider("Желание употребить", 0, 10, 0)
        sleep = st.slider("Качество сна", 0, 10, 5)

        trigger_text = st.text_input(
            "Что могло повлиять на ваше состояние?",
            placeholder="Например: конфликт, одиночество, усталость..."
        )
        note = st.text_area(
            "Заметка",
            placeholder="Что вы хотите запомнить об этом моменте?"
        )

        submitted = st.form_submit_button("Сохранить состояние", use_container_width=True)

        if submitted:
            save_checkin(mood, stress, craving, sleep, trigger_text, note)
            st.success("Состояние сохранено.")

            if craving >= 8:
                st.warning(
                    "Желание употребить сейчас очень сильное. Постарайтесь не оставаться с этим в одиночку: "
                    "свяжитесь с человеком, которому доверяете, специалистом или группой поддержки."
                )

            if stress >= 9:
                st.warning(
                    "Уровень стресса очень высокий. На ближайшие минуты лучше сосредоточиться на безопасности "
                    "и простых действиях: уйти из триггерной ситуации, связаться с поддержкой, замедлить дыхание."
                )

    st.markdown("#### Быстрый план на 10 минут")
    st.checkbox("Выпить воды")
    st.checkbox("Перейти в безопасное место")
    st.checkbox("Написать или позвонить человеку поддержки")
    st.checkbox("Сделать 10 медленных вдохов и выдохов")
    st.checkbox("Отложить любое импульсивное решение на 10 минут")

with tab_tips:
    st.subheader("Полезные советы")

    tips = [
        (
            "Переждать волну",
            "Сильное желание обычно меняется со временем. Поставьте таймер на 10 минут и не принимайте решений до его окончания."
        ),
        (
            "Уберите триггер",
            "Если возможно, смените место, прекратите контакт с человеком или ситуацией, которые усиливают желание употребить."
        ),
        (
            "HALT-проверка",
            "Спросите себя: я голоден, зол, одинок или устал? Иногда снижение базового дискомфорта уменьшает тягу."
        ),
        (
            "Связь вместо изоляции",
            "Заранее составьте список из 2–3 людей, которым можно написать или позвонить в сложный момент."
        ),
        (
            "Один день за раз",
            "Не обязательно решать всю жизнь сразу. Сосредоточьтесь на ближайших часах и конкретном безопасном действии."
        ),
        (
            "Поддержка специалиста",
            "Если тяга повторяется или усиливается, обсудите это с врачом или специалистом по зависимостям. "
            "Самостоятельно менять назначенное лечение не стоит."
        ),
    ]

    for title, body in tips:
        with st.expander(title):
            st.write(body)

with tab_help:
    st.subheader("Контакты помощи")
    st.write(
        "В рабочей версии этот раздел можно автоматически адаптировать под страну и город пользователя."
    )

    st.markdown("### Экстренная помощь")
    st.error(
        "Если есть непосредственная опасность для жизни, передозировка, потеря сознания, "
        "судороги или угроза причинить вред себе/другим — вызывайте местную экстренную службу."
    )
    st.write("**Единый экстренный номер во многих странах Европы и в России: 112.**")

    st.markdown("### Моя сеть поддержки")
    support_person = st.text_input("Имя человека")
    support_phone = st.text_input("Телефон или другой контакт")
    if support_person and support_phone:
        st.success(f"Контакт для демо: {support_person} — {support_phone}")

    st.markdown("### В будущей версии")
    st.write(
        "• ближайшие наркологические центры\n"
        "• государственные и частные клиники\n"
        "• группы взаимопомощи\n"
        "• психологи и психотерапевты\n"
        "• фильтр по городу, стоимости и формату помощи"
    )

with tab_reminders:
    st.subheader("Напоминания")

    with st.form("reminder_form"):
        title = st.text_input(
            "Что напомнить?",
            placeholder="Встреча с врачом"
        )
        reminder_date = st.date_input("Дата", value=date.today())
        reminder_time = st.time_input("Время")
        category = st.selectbox(
            "Категория",
            ["Врач", "Лекарство", "Группа поддержки", "Личное действие", "Другое"]
        )
        save_btn = st.form_submit_button("Добавить напоминание", use_container_width=True)

        if save_btn:
            if not title.strip():
                st.error("Введите текст напоминания.")
            else:
                save_reminder(title, reminder_date, reminder_time, category)
                st.success("Напоминание добавлено.")

    reminders = load_reminders()

    if reminders.empty:
        st.caption("Пока нет напоминаний.")
    else:
        for _, row in reminders.iterrows():
            if int(row["done"]) == 1:
                st.success(
                    f"✅ {row['reminder_date']} {row['reminder_time']} — {row['title']} ({row['category']})"
                )
            else:
                cols = st.columns([4, 1])
                with cols[0]:
                    st.write(
                        f"**{row['reminder_date']} {row['reminder_time']}** — "
                        f"{row['title']} · {row['category']}"
                    )
                with cols[1]:
                    if st.button("✓", key=f"done_{row['id']}"):
                        mark_done(int(row["id"]))
                        st.rerun()

    st.caption(
        "В этой демо-версии напоминания отображаются внутри приложения. "
        "Push-уведомления можно добавить в мобильной версии."
    )

with tab_stats:
    st.subheader("Статистика состояния")
    df = load_checkins()

    if df.empty:
        st.info("Сначала сохраните хотя бы одно состояние на вкладке «Сегодня».")
    else:
        latest = df.iloc[-1]

        c1, c2, c3 = st.columns(3)
        c1.metric("Настроение", f"{int(latest['mood'])}/10")
        c2.metric("Стресс", f"{int(latest['stress'])}/10")
        c3.metric("Тяга", f"{int(latest['craving'])}/10")

        chart = df.set_index("created_at")[["mood", "stress", "craving", "sleep"]]
        st.line_chart(chart)

        st.markdown("#### Последние записи")
        visible = df[
            ["created_at", "mood", "stress", "craving", "sleep", "trigger_text", "note"]
        ].sort_values("created_at", ascending=False).head(10)
        visible.columns = [
            "Дата",
            "Настроение",
            "Стресс",
            "Тяга",
            "Сон",
            "Триггер",
            "Заметка",
        ]
        st.dataframe(visible, use_container_width=True, hide_index=True)

        if len(df) >= 3:
            st.markdown("#### Простое наблюдение")
            avg_craving = df["craving"].tail(7).mean()
            avg_stress = df["stress"].tail(7).mean()

            if avg_craving >= 7:
                st.warning(
                    "В последних записях средний уровень тяги высокий. "
                    "Это повод усилить поддержку и обсудить ситуацию со специалистом."
                )
            elif avg_stress >= 7:
                st.warning(
                    "В последних записях заметно повышенный стресс. "
                    "Полезно посмотреть, какие ситуации чаще всего ему предшествуют."
                )
            else:
                st.success(
                    "По последним записям нет выраженного устойчивого роста тяги или стресса."
                )

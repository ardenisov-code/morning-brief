#!/usr/bin/env python3
"""A five-evening, non-repeating self-development plan."""

import json
import os
import sys
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from flash_editor import EDITOR_ERRORS, edit_json

sys.path.insert(0, os.path.dirname(__file__))
from evening_plan import SESSIONS_BY_WEEKDAY


TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")
DRY_RUN = os.getenv("DRY_RUN") == "true"
TEST_MODE = os.environ.get("SELFDEV_TEST_MODE", "false").lower() == "true"
HISTORY_PATH = Path("evening_history.json")
MSK = timezone(timedelta(hours=3))


# A five-evening plan is a focused sprint, not five unrelated consumption tasks.
# Each evening ends with a reusable artifact or a measurable decision.
WEEKLY_SPRINTS = (
    {
        "theme": "C-level fluency: platform economics",
        "days": (
            ("Платформенная карта", "Собери одну страницу: чем Avito, Ozon и hh.ru различаются по сторонам рынка, источнику ликвидности и главному риску роста.", "Готово, когда для каждого бизнеса есть: клиент, поставщик, network effect, north-star metric."),
            ("Юнит-экономика без словаря", "Возьми один заказ маркетплейса и разложи его contribution margin: GMV, take rate, логистика, платежи, promo, возвраты. Не используй чужие цифры без ссылки.", "Готово, когда можешь за 90 секунд объяснить, почему рост GMV не равен росту EBITDA."),
            ("Интервью-кейс", "Напиши ответ на вопрос: «Как за 90 дней поднять частоту успешных сделок в категории?» Сначала дерево гипотез, затем три метрики и один риск.", "Готово, когда ответ помещается на одну страницу и не содержит общих слов вроде “улучшить UX”."),
            ("AI-агент для управленца", "Составь 10 золотых вопросов для LLM-аналитика по P&L филиала: каждый вопрос должен иметь нужные поля, проверку и формат решения. Без реальных клиентских данных.", "Готово, когда любой аналитик поймёт, как проверить ответ агента на цифрах."),
            ("Триатлон: решение по нагрузке", "Сверь Garmin-отчёт, план недели и ощущения. Запиши одно решение: что сохранить, что снизить или что добавить на следующей неделе — и почему.", "Готово, когда решение опирается минимум на два сигнала: сон/HRV/readiness/TSB/RPE."),
        ),
    },
    {
        "theme": "C-level fluency: рост, доверие, execution",
        "days": (
            ("Рост без скидок", "Нарисуй дерево роста выручки классифайда: спрос, предложение, ликвидность, конверсия, повторные сделки, реклама. Выбери один рычаг и его побочный эффект.", "Готово, когда есть одна проверяемая гипотеза, а не список из десяти идей."),
            ("Trust & Safety как P&L", "Опиши один риск доверия в маркетплейсе или классифайде и его экономическую цепочку: событие → потеря ликвидности → деньги. Предложи одну продуктовую и одну операционную защиту.", "Готово, когда можешь назвать ведущую метрику, а не только NPS задним числом."),
            ("Партнёрская сделка", "Собери переговорную карту для партнёрства: интересы сторон, value exchange, экономика, стоп-факторы, первая пилотная метрика.", "Готово, когда есть письмо на одну страницу, которое можно отправить потенциальному партнёру."),
            ("AI: контур без утечки", "Выбери один закрытый управленческий процесс и опиши local-first workflow: входные данные, детерминированные проверки, роль локальной LLM, человеческое решение на выходе.", "Готово, когда схема не отправляет коммерческие или персональные данные во внешнюю модель."),
            ("Триатлон: техника как продукт", "Посмотри одну свежую видеозапись плавания или вспомни последнюю тренировку. Выбери ровно одну ошибку и одну проверку в воде на следующей сессии.", "Готово, когда проверку можно измерить: частота, количество гребков, положение головы или ощущение захвата."),
        ),
    },
    {
        "theme": "C-level fluency: деньги, narrative, личная система",
        "days": (
            ("P&L narrative", "Собери трёхминутный рассказ о своём P&L: исходная точка, один выбор, механизм результата, цифра, чему научился. Не перечисляй обязанности.", "Готово, когда рассказ звучит естественно без презентации."),
            ("Retail media", "Разложи рекламный бизнес платформы: кто платит, за какой инвентарь, где возникает конфликт с клиентским опытом, какие guardrails нужны.", "Готово, когда можешь назвать одну метрику рекламодателя и одну метрику клиента."),
            ("Разбор реальной роли", "Возьми одну сильную вакансию из радара и выпиши: P&L-мандат, три результата первых 90 дней, три твоих доказательства соответствия, один пробел и план его закрытия.", "Готово, когда это можно превратить в живое сообщение рекрутеру за пять минут."),
            ("AI: личный второй мозг", "Выбери один повторяющийся поток: заметки, встречи, вакансии или тренировки. Опиши вход, правило отбора, итоговый артефакт и еженедельный review.", "Готово, когда поток можно автоматизировать без потери контроля над решениями."),
            ("Восстановление как эксперимент", "На семь дней выбери один управляемый эксперимент со сном или восстановлением: например, стабильное время отбоя. Заранее зафиксируй метрику и порог успеха.", "Готово, когда в следующее воскресенье можно честно сказать: оставляю, меняю или отменяю."),
        ),
    },
)


def send_telegram(text: str) -> bool:
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = json.dumps({"chat_id": TELEGRAM_CHAT_ID, "text": text, "parse_mode": "Markdown"}).encode()
    for attempt in range(1, 4):
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=15) as response:
                return json.loads(response.read()).get("ok", False)
        except Exception as exc:
            print(f"Telegram error (attempt {attempt}/3): {exc}", flush=True)
            if attempt < 3:
                time.sleep(15)
    return False


def load_history() -> list[dict[str, str]]:
    if not HISTORY_PATH.exists():
        return []
    try:
        data = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
        return [item for item in data.get("items", []) if isinstance(item, dict)]
    except (OSError, json.JSONDecodeError):
        return []


def delivered_for_date(history: list[dict[str, str]], today: date) -> bool:
    """Manual retries must not create a second evening assignment."""
    return any(item.get("date") == today.isoformat() for item in history)


def save_history(history: list[dict[str, str]], sessions: list[tuple[date, dict[str, str]]]) -> None:
    items = [
        *history,
        *({"date": day.isoformat(), "title": session["title"], "topic": session["topic"], "example": session.get("example", "")} for day, session in sessions),
    ]
    HISTORY_PATH.write_text(
        json.dumps({"items": items[-30:]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def choose_session(today: date, history: list[dict[str, str]]) -> dict[str, str]:
    pool = SESSIONS_BY_WEEKDAY[today.weekday()]
    recent_titles = {item.get("title") for item in history[-21:]}
    start = today.timetuple().tm_yday % len(pool)
    for offset in range(len(pool)):
        session = pool[(start + offset) % len(pool)]
        if session["title"] not in recent_titles:
            return session
    return pool[start]


def choose_sessions(today: date, history: list[dict[str, str]], count: int = 5) -> tuple[str, list[tuple[date, dict[str, str]]]]:
    """Return a weekly sprint built around durable priorities, not random topics."""
    sprint = WEEKLY_SPRINTS[today.isocalendar().week % len(WEEKLY_SPRINTS)]
    sessions = []
    for offset, (title, task, done) in enumerate(sprint["days"][:count]):
        day = today + timedelta(days=offset)
        sessions.append((day, {"topic": "Результат недели", "title": title, "task": task, "done": done}))
    return sprint["theme"], sessions


def choose_daily_session(today: date) -> tuple[str, dict[str, str]]:
    """Advance through a weekly sprint by calendar day instead of replaying day one."""
    sprint = WEEKLY_SPRINTS[today.isocalendar().week % len(WEEKLY_SPRINTS)]
    weekday = today.weekday()
    if weekday < len(sprint["days"]):
        title, task, done = sprint["days"][weekday]
        return sprint["theme"], {"topic": "Результат недели", "title": title, "task": task, "done": done}
    if weekday == 5:
        return sprint["theme"], {
            "topic": "Перенос в жизнь",
            "title": "Субботний эксперимент",
            "task": "Выбери один приём недели и испытай его вне работы: на планировании поездки, семейном бюджете или освобождении времени.",
            "done": "Сравни решение до и после. Запиши, что изменилось и сколько времени это заняло.",
        }
    return sprint["theme"], {
        "topic": "Закрытие недели",
        "title": "Короткий weekly review",
        "task": "Открой результаты пяти вечерних задач. Оставь один работающий принцип, один незакрытый вопрос и один конкретный фокус на следующую неделю.",
        "done": "Готово, когда в Obsidian есть три строки: оставить, проверить, сделать в понедельник.",
    }


def daily_example(today, session, history):
    try:
        example = edit_json(
            'Верни JSON {"example":"..."} на русском языке без ссылок и разметки. '
            'Один конкретный учебный пример начала сегодняшней задачи и вопрос для '
            'самопроверки, до 320 символов. С учётом даты меняй ситуацию. Не повторяй '
            'недавние примеры. Не выдумывай факты о пользователе, не давай советов о здоровье '
            'или изменении плана тренировок.',
            {"date": today.isoformat(), "session": session,
             "recent": [x.get("example", "") for x in history[-7:]]}, 450,
        )["example"]
        if not isinstance(example, str):
            raise ValueError("Invalid example")
        example = " ".join(example.split())
        if (not 40 <= len(example) <= 480 or any(c in example for c in "*_[]`<>")
                or "http" in example or not any("а" <= c <= "я" for c in example.lower())
                or any(example == item.get("example") for item in history)):
            raise ValueError("Invalid or repeated example")
        return example
    except EDITOR_ERRORS as exc:
        print(f"::warning::Evening example unavailable: {type(exc).__name__}")
        if DRY_RUN:
            raise
        return ""


def fallback_briefing(today: date, session: dict[str, str]) -> str:
    lines = [
        f"🌙 *Вечерний час -- {today:%d.%m}*",
        f"*Тема: {session['topic']}*",
        f"*{session['title']}*",
        "*План на 30 минут*",
        f"1. {session['task']}",
        "2. Зафиксируй один вывод, который можно применить завтра.",
        "3. Закрой все рабочие вкладки и выбери одну следующую задачу на утро.",
        "*Вопрос себе:* Что из сегодняшнего действительно стоит повторить?",
    ]
    if session.get("material"):
        lines.append(f"*Материал:* {session['material']}")
    return "\n".join(lines)


def build_five_day_briefing(today: date, theme: str, sessions: list[tuple[date, dict[str, str]]]) -> str:
    labels = ("Сегодня", "Завтра", "Послезавтра", "День 4", "День 5")
    lines = [f"🌙 *Спринт на 5 вечеров — {today:%d.%m}–{sessions[-1][0]:%d.%m}*", f"*Фокус:* {theme}"]
    for label, (day, session) in zip(labels, sessions):
        lines.extend(
            [
                "",
                f"*{label}, {day:%d.%m} — {session['topic']}*",
                f"_{session['title']}_",
                session["task"],
                f"*Результат:* {session['done']}",
            ]
        )
    lines.extend(["", "*Правило:* 30–45 минут. Не переходи к следующему дню, пока не зафиксирован результат текущего."])
    return "\n".join(lines)


def build_daily_briefing(today: date, theme: str, session: dict[str, str]) -> str:
    heading = f"🌙 *Вечерний час — {today:%d.%m}*"
    if TEST_MODE:
        heading = f"🧪 *Тест доставки — Вечерний час {today:%d.%m}*"
    monday = today - timedelta(days=today.weekday())
    _, plan = choose_sessions(monday, [], count=5)
    overview = "\n".join(
        f"{'→ ' if day == today else ''}{day:%d.%m}  {item['title']}" for day, item in plan
    )
    return "\n".join(
        [
            heading,
            f"*Фокус недели:* {theme}",
            overview, "",
            f"*Сегодня: {session['title']}*",
            "*30–45 минут*",
            session["task"],
            f"*Результат:* {session['done']}",
            *([f"\n*Пример:* {session['example']}"] if session.get("example") else []),
        ]
    )


def main() -> None:
    now = datetime.now(MSK)
    # A delayed scheduled run after midnight must not consume tonight's slot.
    if os.getenv("GITHUB_EVENT_NAME") == "schedule" and now.hour < 16:
        print("::warning::Missed evening window, preserving today's delivery")
        return
    today = now.date()
    history = load_history()
    if delivered_for_date(history, today) and not (TEST_MODE or DRY_RUN):
        print(f"Self-development briefing for {today.isoformat()} already delivered; skipping duplicate.")
        return
    theme, session = choose_daily_session(today)
    print(f"[{datetime.now():%Y-%m-%d %H:%M}] Starting daily self-development briefing", flush=True)
    session["example"] = daily_example(today, session, history)
    briefing = build_daily_briefing(today, theme, session)
    if DRY_RUN:
        print(briefing)
        return

    if not briefing:
        raise SystemExit("AI returned an empty evening briefing")
    ok = send_telegram(briefing)
    print(f"  Sent: {ok}", flush=True)
    if not ok:
        raise SystemExit("Telegram delivery failed")
    if not TEST_MODE:
        save_history(history, [(today, session)])
    else:
        print("Test delivery completed without changing evening history.")


if __name__ == "__main__":
    main()

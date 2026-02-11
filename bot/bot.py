import json
import os
import logging
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
from pathlib import Path

import requests
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, filters, ContextTypes

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ["ADMIN_ID"])

# CRAB API
API_BASE_URL = "https://crab.local.playrix.com/api/v1"
JWT_FILE = Path("/data/jwt.json")
HTTP_TIMEOUT = 15  # секунд


def load_token() -> str:
    """Загружает JWT токен из файла."""
    with open(JWT_FILE) as f:
        data = json.load(f)
    return data["token"]


def refresh_token() -> None:
    """Перевыпускает JWT токен через S2S-авторизацию."""
    access_token = os.environ.get("ACCESS_TOKEN")
    if not access_token:
        raise RuntimeError("ACCESS_TOKEN не задан в окружении")

    response = requests.post(
        "https://atf01.playrix.com/auth/s2s",
        json={
            "service_id": "itbi-prod-crab-76df3e3b9e3a44f7baf89d96e2450a1d",
            "access_token": access_token,
            "scope": ["https://crab.playrix.com/api/auth/scope/"],
        },
        timeout=HTTP_TIMEOUT,
    )
    response.raise_for_status()

    with open(JWT_FILE, "w") as f:
        json.dump(response.json(), f, indent=2)

    logger.info("JWT токен обновлён")


def fetch_abtests(token: str) -> requests.Response:
    """Запрашивает список AB-тестов из CRAB API."""
    return requests.get(
        f"{API_BASE_URL}/abtests/",
        headers={"X-Auth-Token": token},
        timeout=HTTP_TIMEOUT,
    )


def parse_start_at(value: str) -> datetime:
    """Парсит дату start_at из формата CRAB API."""
    # Формат: "2026-02-16T00:00:00+0000"
    # strptime не понимает +0000 без двоеточия, нормализуем
    if value.endswith("+0000"):
        value = value[:-5] + "+00:00"
    return datetime.fromisoformat(value)


def format_timedelta(td: timedelta) -> str:
    """Форматирует timedelta в человекочитаемую строку."""
    total_seconds = int(td.total_seconds())
    hours, remainder = divmod(total_seconds, 3600)
    minutes, _ = divmod(remainder, 60)
    if hours > 0:
        return f"{hours}ч {minutes}мин"
    return f"{minutes}мин"


def escape_md(text: str) -> str:
    """Экранирует спецсимволы для MarkdownV2."""
    special = r"_*[]()~`>#+-=|{}.!"
    return "".join(f"\\{c}" if c in special else c for c in text)


MSK = ZoneInfo("Europe/Moscow")


def _next_hour_plus_one(tz: ZoneInfo) -> datetime:
    """Возвращает ближайшее время XX:01:00 в заданном часовом поясе."""
    now = datetime.now(tz)
    # Следующий ровный час + 1 минута
    candidate = now.replace(minute=1, second=0, microsecond=0)
    if candidate <= now:
        candidate += timedelta(hours=1)
    return candidate


def _fetch_dynamic_items() -> list[dict]:
    """Загружает список SERVER_DYNAMIC тестов из CRAB API с автообновлением токена."""
    token = load_token()
    response = fetch_abtests(token)

    if response.status_code == 401:
        refresh_token()
        token = load_token()
        response = fetch_abtests(token)

    response.raise_for_status()

    return [
        item
        for item in response.json().get("data", {}).get("items", [])
        if item.get("users_distribution_type") == "SERVER_DYNAMIC"
    ]


def _config_sent_info(item: dict) -> str:
    """Формирует строку о статусе отправки конфига (уже экранировано для MarkdownV2)."""
    dc = item.get("dynamic_config")
    if dc and isinstance(dc, dict) and dc.get("config_sent_date") is not None:
        return escape_md("конфиг ✅")
    return escape_md("конфиг ❌❌❌")


# Тип элемента результата: (abtest_key, timedelta, start_at_msk, config_info_md)
TestInfo = tuple[str, timedelta, datetime, str]


def get_upcoming_dynamic_tests(
    horizon: timedelta = timedelta(days=1),
) -> list[TestInfo]:
    """
    Возвращает SERVER_DYNAMIC тесты, у которых start_at в пределах
    заданного горизонта от текущего момента.
    """
    now = datetime.now(timezone.utc)
    cutoff = now + horizon

    results: list[TestInfo] = []
    for item in _fetch_dynamic_items():
        raw_start = item.get("start_at")
        if not raw_start:
            continue
        try:
            start_dt = parse_start_at(raw_start)
        except (ValueError, TypeError):
            continue
        if now <= start_dt <= cutoff:
            start_msk = start_dt.astimezone(MSK)
            config_info = _config_sent_info(item)
            results.append((item["abtest_key"], start_dt - now, start_msk, config_info))

    results.sort(key=lambda x: x[1])
    return results


def get_recently_started_tests(
    lookback: timedelta = timedelta(hours=1, minutes=10),
) -> list[TestInfo]:
    """
    Возвращает SERVER_DYNAMIC тесты, у которых start_at был в прошлом
    в пределах заданного lookback от текущего момента.
    """
    now = datetime.now(timezone.utc)
    earliest = now - lookback

    results: list[TestInfo] = []
    for item in _fetch_dynamic_items():
        raw_start = item.get("start_at")
        if not raw_start:
            continue
        try:
            start_dt = parse_start_at(raw_start)
        except (ValueError, TypeError):
            continue
        if earliest <= start_dt < now:
            start_msk = start_dt.astimezone(MSK)
            config_info = _config_sent_info(item)
            results.append((item["abtest_key"], now - start_dt, start_msk, config_info))

    results.sort(key=lambda x: x[1])
    return results


def build_tests_message(
    horizon: timedelta = timedelta(days=1),
    header: str = "SERVER_DYNAMIC тесты (старт в ближайшие 24ч):",
) -> str | None:
    """
    Формирует MarkdownV2-сообщение о ближайших SERVER_DYNAMIC тестах.
    Возвращает None, если подходящих тестов нет.
    """
    tests = get_upcoming_dynamic_tests(horizon=horizon)
    if not tests:
        return None

    lines = []
    for key, remaining, start_msk, config_info in tests:
        msk_str = start_msk.strftime("%d.%m.%Y %H:%M")
        link = f"https://crab.playrix.com/details/gs/{key}"
        time_str = escape_md(f"— через {format_timedelta(remaining)} ({msk_str} MSK)")
        lines.append(f"[{escape_md(key)}]({link}) {time_str}\n  {config_info}")

    return escape_md(header) + "\n\n" + "\n\n".join(lines)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user.id != ADMIN_ID:
        logger.info("Сообщение от неизвестного пользователя %s проигнорировано", update.effective_user.id)
        return

    text = (update.message.text or "").strip().lower()

    if text == "привет":
        await update.message.reply_text("тебе тоже привет")

    elif text == "тесты":
        try:
            reply = build_tests_message()
            if reply:
                await update.message.reply_text(reply, parse_mode="MarkdownV2")
            else:
                await update.message.reply_text(
                    escape_md("Нет SERVER_DYNAMIC тестов со стартом в ближайшие 24 часа."),
                    parse_mode="MarkdownV2",
                )
        except Exception as e:
            logger.exception("Ошибка при получении тестов")
            await update.message.reply_text(f"Ошибка: {e}")


async def daily_check(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Ежедневная проверка тестов в 9:00 MSK (горизонт 24ч)."""
    logger.info("Запуск ежедневной проверки тестов")
    try:
        reply = build_tests_message()
        if reply:
            await context.bot.send_message(
                chat_id=ADMIN_ID, text=reply, parse_mode="MarkdownV2",
            )
            logger.info("Ежедневное уведомление отправлено")
        else:
            logger.info("Нет тестов для уведомления, сообщение не отправлено")
    except Exception:
        logger.exception("Ошибка при ежедневной проверке тестов")


async def hourly_check(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Ежечасная проверка: предстоящие (1ч) и недавно стартовавшие (1ч10мин) тесты."""
    logger.info("Запуск ежечасной проверки тестов")
    try:
        # Предстоящие тесты (ближайший час)
        upcoming_msg = build_tests_message(
            horizon=timedelta(hours=1),
            header="SERVER_DYNAMIC тесты (старт в ближайший час):",
        )

        # Недавно стартовавшие тесты (1ч 10мин назад)
        recently = get_recently_started_tests(lookback=timedelta(hours=1, minutes=10))
        started_msg = None
        if recently:
            lines = []
            for key, elapsed, start_msk, config_info in recently:
                msk_str = start_msk.strftime("%d.%m.%Y %H:%M")
                link = f"https://crab.playrix.com/details/gs/{key}"
                info = escape_md(
                    f"— должен был запуститься {format_timedelta(elapsed)} назад "
                    f"({msk_str} MSK), нужно проверить"
                )
                lines.append(f"[{escape_md(key)}]({link}) {info}\n  {config_info}")
            started_msg = (
                escape_md("SERVER_DYNAMIC тесты (недавно стартовали):") + "\n\n"
                + "\n\n".join(lines)
            )

        # Отправляем сообщения
        if upcoming_msg:
            await context.bot.send_message(
                chat_id=ADMIN_ID, text=upcoming_msg, parse_mode="MarkdownV2",
            )
        if started_msg:
            await context.bot.send_message(
                chat_id=ADMIN_ID, text=started_msg, parse_mode="MarkdownV2",
            )

        if upcoming_msg or started_msg:
            logger.info("Ежечасное уведомление отправлено")
        else:
            logger.info("Нет тестов для ежечасного уведомления")
    except Exception:
        logger.exception("Ошибка при ежечасной проверке тестов")


async def post_init(application) -> None:
    await application.bot.send_message(chat_id=ADMIN_ID, text="bot is active")
    logger.info("Стартовое сообщение отправлено администратору")

    # Ежедневная проверка в 9:00 MSK (горизонт 24ч)
    application.job_queue.run_daily(
        daily_check,
        time=time(hour=9, minute=0, tzinfo=MSK),
        name="daily_tests_check",
    )
    logger.info("Ежедневная проверка тестов запланирована на 09:00 MSK")

    # Ежечасная проверка в XX:01 (горизонт 1ч)
    application.job_queue.run_repeating(
        hourly_check,
        interval=timedelta(hours=1),
        first=_next_hour_plus_one(MSK),
        name="hourly_tests_check",
    )
    logger.info("Ежечасная проверка тестов запланирована на каждый XX:01 MSK")


def main() -> None:
    app = ApplicationBuilder().token(BOT_TOKEN).post_init(post_init).build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Бот запущен (polling)")
    app.run_polling()


if __name__ == "__main__":
    main()

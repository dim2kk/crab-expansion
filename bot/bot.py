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
GROUP_CHAT_ID = -5119182722

# CRAB API
API_BASE_URL = "https://crab.local.playrix.com/api/v1"
JWT_FILE = Path("/data/jwt.json")
CACHE_FILE = Path("/data/alerts_cache.json")
HTTP_TIMEOUT = 15

MSK = ZoneInfo("Europe/Moscow")

# (alert_type, offset_before_reference, reference_field)
ALERT_RULES: list[tuple[str, timedelta, str]] = [
    ("1h_before",       timedelta(hours=1),  "start_at"),
    ("10min_before",    timedelta(minutes=10), "start_at"),
    ("just_started",    timedelta(0),        "start_at"),
    ("end_24h_before",  timedelta(hours=24), "end_at"),
    ("end_6h_before",   timedelta(hours=6),  "end_at"),
    ("end_1h_before",   timedelta(hours=1),  "end_at"),
    ("end_just_ended",  timedelta(0),        "end_at"),
]

# Максимально допустимое опоздание алерта — если бот был недоступен дольше,
# алерт считается протухшим и пропускается.
ALERT_STALENESS_LIMITS: dict[str, timedelta] = {
    "1h_before": timedelta(minutes=30),
    "10min_before": timedelta(minutes=15),
    "just_started": timedelta(hours=1),
    "end_24h_before": timedelta(hours=2),
    "end_6h_before": timedelta(hours=1),
    "end_1h_before": timedelta(minutes=30),
    "end_just_ended": timedelta(hours=1),
}

ALERT_CHECK_INTERVAL = timedelta(minutes=5)
API_REFRESH_INTERVAL = timedelta(hours=1)

# Совпадает с ALLOWED_STATUS_IDS в backend/main.py — тест ещё не в финальных статусах.
ACTIVE_STATUS_IDS: frozenset[int] = frozenset({85, 1, 8, 11, 15, 52})

# Алерты «скоро завершение» — имеет смысл только пока тест в активном статусе.
SOON_END_ALERT_TYPES: frozenset[str] = frozenset(
    {"end_24h_before", "end_6h_before", "end_1h_before"}
)

# Все уведомления, связанные с датой завершения (без строки про конфиг в тексте).
END_RELATED_ALERT_TYPES: frozenset[str] = frozenset(
    {"end_24h_before", "end_6h_before", "end_1h_before", "end_just_ended"}
)


# ─── JWT / Auth ────────────────────────────────────────────────────────────────


def load_token() -> str:
    with open(JWT_FILE) as f:
        return json.load(f)["token"]


def refresh_token() -> None:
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


def _api_get(url: str) -> requests.Response:
    """GET-запрос к API с автоматическим обновлением токена при 401."""
    token = load_token()
    resp = requests.get(url, headers={"X-Auth-Token": token}, timeout=HTTP_TIMEOUT)

    if resp.status_code == 401:
        refresh_token()
        token = load_token()
        resp = requests.get(url, headers={"X-Auth-Token": token}, timeout=HTTP_TIMEOUT)

    return resp


# ─── API Calls ─────────────────────────────────────────────────────────────────


def fetch_all_dynamic_items() -> list[dict]:
    """Список всех SERVER_DYNAMIC тестов (эндпоинт /abtests/)."""
    resp = _api_get(f"{API_BASE_URL}/abtests/")
    resp.raise_for_status()
    return [
        item
        for item in resp.json().get("data", {}).get("items", [])
        if item.get("users_distribution_type") == "SERVER_DYNAMIC"
    ]


def fetch_single_test(key: str) -> dict | None:
    """Один тест по ключу (эндпоинт /abtests/{key}/) для верификации перед уведомлением."""
    resp = _api_get(f"{API_BASE_URL}/abtests/{key}/")
    if resp.status_code != 200:
        return None
    return resp.json().get("data")


# ─── Parsing / Formatting ─────────────────────────────────────────────────────


def parse_start_at(value: str) -> datetime:
    if value.endswith("+0000"):
        value = value[:-5] + "+00:00"
    return datetime.fromisoformat(value)


def format_timedelta(td: timedelta) -> str:
    total_seconds = int(abs(td.total_seconds()))
    hours, remainder = divmod(total_seconds, 3600)
    minutes, _ = divmod(remainder, 60)
    if hours > 0:
        return f"{hours}ч {minutes}мин"
    return f"{minutes}мин"


def escape_md(text: str) -> str:
    special = r"_*[]()~`>#+-=|{}.!"
    return "".join(f"\\{c}" if c in special else c for c in text)


# ─── Cache Management ─────────────────────────────────────────────────────────


def _empty_cache() -> dict:
    return {"last_api_fetch": None, "tests": {}, "alerts": []}


def load_cache() -> dict:
    if CACHE_FILE.exists():
        try:
            with open(CACHE_FILE) as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            logger.warning("Не удалось загрузить кеш, создаём новый")
    return _empty_cache()


def save_cache(cache: dict) -> None:
    with open(CACHE_FILE, "w") as f:
        json.dump(cache, f, indent=2, ensure_ascii=False)


def refresh_cache(items: list[dict] | None = None) -> dict:
    """
    Обновляет кеш данными из API.
    Если items не передан — сам обращается к API.
    Возвращает обновлённый кеш.
    """
    if items is None:
        items = fetch_all_dynamic_items()

    cache = load_cache()
    now = datetime.now(timezone.utc)

    old_alerts_idx: dict[tuple[str, str, str], bool] = {}
    for a in cache.get("alerts", []):
        old_alerts_idx[(a["abtest_key"], a["alert_type"], a["alert_time"])] = a.get("notified", False)

    new_tests: dict[str, dict] = {}
    new_alerts: list[dict] = []

    for item in items:
        key = item["abtest_key"]
        raw_start = item.get("start_at")

        new_tests[key] = {
            "abtest_key": key,
            "start_at": raw_start,
            "end_at": item.get("end_at"),
            "dynamic_config": item.get("dynamic_config"),
            "users_distribution_type": item.get("users_distribution_type"),
            "recruit": item.get("recruit"),
            "status": item.get("status"),
        }

        for alert_type, offset, ref_field in ALERT_RULES:
            raw_ref = item.get(ref_field)
            if not raw_ref:
                continue
            try:
                ref_dt = parse_start_at(raw_ref)
            except (ValueError, TypeError):
                continue

            alert_time = ref_dt - offset
            alert_time_str = alert_time.isoformat()

            notified = old_alerts_idx.get((key, alert_type, alert_time_str), False)
            new_alerts.append({
                "abtest_key": key,
                "alert_type": alert_type,
                "alert_time": alert_time_str,
                "ref_field": ref_field,
                "ref_value": raw_ref,
                "notified": notified,
            })

    cache["last_api_fetch"] = now.isoformat()
    cache["tests"] = new_tests
    cache["alerts"] = new_alerts
    save_cache(cache)

    pending = sum(1 for a in new_alerts if not a["notified"])
    logger.info("Кеш обновлён: %d тестов, %d алертов (%d ожидают)", len(new_tests), len(new_alerts), pending)
    return cache


# ─── Alert Notifications ──────────────────────────────────────────────────────


def _config_info_md(item: dict) -> str:
    dc = item.get("dynamic_config")
    if dc and isinstance(dc, dict) and dc.get("config_sent_date") is not None:
        return escape_md("конфиг ✅")
    return escape_md("конфиг ❌❌❌")


def _status_is_active(item: dict) -> bool:
    st = item.get("status")
    if not isinstance(st, dict):
        return False
    sid = st.get("status_id")
    return isinstance(sid, int) and sid in ACTIVE_STATUS_IDS


def _build_alert_message(alert: dict, fresh_item: dict) -> str:
    key = fresh_item["abtest_key"]
    ref_field = alert.get("ref_field", "start_at")
    raw_ref = fresh_item.get(ref_field, alert["ref_value"])

    try:
        ref_msk = parse_start_at(raw_ref).astimezone(MSK)
        msk_str = ref_msk.strftime("%d.%m.%Y %H:%M")
    except (ValueError, TypeError):
        msk_str = "???"

    link = f"https://crab.playrix.com/details/gs/{key}"
    alert_type = alert["alert_type"]
    include_config = alert_type not in END_RELATED_ALERT_TYPES
    config_line = f"\n{_config_info_md(fresh_item)}" if include_config else ""

    headers = {
        "1h_before":      "⏰ Старт через ~1 час",
        "10min_before":   "⚠️ Старт через ~10 минут",
        "just_started":   "🚀 Тест должен был стартовать",
        "end_24h_before": "📅 Завершение через ~24 часа",
        "end_6h_before":  "⏳ Завершение через ~6 часов",
        "end_1h_before":  "⏰ Завершение через ~1 час",
        "end_just_ended": "🏁 Тест должен был завершиться",
    }
    header = headers.get(alert_type, "📋 Уведомление")

    return (
        f"{escape_md(header)}\n\n"
        f"[{escape_md(key)}]({link})\n"
        f"{escape_md(f'{msk_str} MSK')}"
        f"{config_line}"
    )


async def _process_due_alerts(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Проверяет кеш на наступившие точки уведомления и отправляет сообщения."""
    cache = load_cache()
    now = datetime.now(timezone.utc)
    changed = False

    for alert in cache.get("alerts", []):
        if alert["notified"]:
            continue

        try:
            alert_time = datetime.fromisoformat(alert["alert_time"])
        except (ValueError, TypeError):
            continue

        if alert_time > now:
            continue

        staleness_limit = ALERT_STALENESS_LIMITS.get(alert["alert_type"], timedelta(hours=1))
        if now - alert_time > staleness_limit:
            alert["notified"] = True
            changed = True
            logger.info("Алерт протух, пропускаем: %s / %s", alert["abtest_key"], alert["alert_type"])
            continue

        key = alert["abtest_key"]
        alert_type = alert["alert_type"]

        try:
            fresh_item = fetch_single_test(key)
        except Exception:
            logger.exception("Не удалось верифицировать тест %s перед уведомлением", key)
            continue

        if not fresh_item:
            logger.warning("Тест %s не найден в API, пропускаем алерт", key)
            alert["notified"] = True
            changed = True
            continue

        ref_field = alert.get("ref_field", "start_at")
        if fresh_item.get(ref_field) != alert["ref_value"]:
            logger.info(
                "%s теста %s изменился (%s → %s), пропускаем алерт %s",
                ref_field, key, alert["ref_value"], fresh_item.get(ref_field), alert_type,
            )
            alert["notified"] = True
            changed = True
            continue

        if fresh_item.get("users_distribution_type") != "SERVER_DYNAMIC":
            logger.info("Тест %s больше не SERVER_DYNAMIC, пропускаем", key)
            alert["notified"] = True
            changed = True
            continue

        if alert_type in SOON_END_ALERT_TYPES and not _status_is_active(fresh_item):
            st = fresh_item.get("status")
            sid = st.get("status_id") if isinstance(st, dict) else None
            logger.info(
                "Тест %s не в активном статусе (status_id=%s), пропускаем алерт %s",
                key, sid, alert_type,
            )
            alert["notified"] = True
            changed = True
            continue

        try:
            msg = _build_alert_message(alert, fresh_item)
            await context.bot.send_message(chat_id=GROUP_CHAT_ID, text=msg, parse_mode="MarkdownV2")
            logger.info("Алерт отправлен: %s / %s", key, alert_type)
        except Exception:
            logger.exception("Не удалось отправить алерт %s / %s", key, alert_type)
            continue

        alert["notified"] = True
        changed = True

    if changed:
        save_cache(cache)


# ─── Message Building (daily / manual) ────────────────────────────────────────

TestInfo = tuple[str, timedelta, datetime, str]


def _upcoming_tests(items: list[dict], horizon: timedelta) -> list[TestInfo]:
    now = datetime.now(timezone.utc)
    cutoff = now + horizon
    results: list[TestInfo] = []
    for item in items:
        raw_start = item.get("start_at")
        if not raw_start:
            continue
        try:
            start_dt = parse_start_at(raw_start)
        except (ValueError, TypeError):
            continue
        if now <= start_dt <= cutoff:
            start_msk = start_dt.astimezone(MSK)
            config_info = _config_info_md(item)
            results.append((item["abtest_key"], start_dt - now, start_msk, config_info))
    results.sort(key=lambda x: x[1])
    return results


def build_overview_message(
    items: list[dict],
    horizon: timedelta = timedelta(days=1),
    header: str = "SERVER_DYNAMIC тесты (старт в ближайшие 24ч):",
) -> str | None:
    tests = _upcoming_tests(items, horizon=horizon)
    if not tests:
        return None
    lines = []
    for key, remaining, start_msk, config_info in tests:
        msk_str = start_msk.strftime("%d.%m.%Y %H:%M")
        link = f"https://crab.playrix.com/details/gs/{key}"
        time_str = escape_md(f"— через {format_timedelta(remaining)} ({msk_str} MSK)")
        lines.append(f"[{escape_md(key)}]({link}) {time_str}\n  {config_info}")
    return escape_md(header) + "\n\n" + "\n\n".join(lines)


# ─── Bot Handlers ─────────────────────────────────────────────────────────────


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    is_group = chat_id == GROUP_CHAT_ID
    is_admin_private = (
        update.effective_user.id == ADMIN_ID
        and update.effective_chat.type == "private"
    )

    if not is_group and not is_admin_private:
        logger.info("Сообщение из чата %s от пользователя %s проигнорировано", chat_id, update.effective_user.id)
        return

    text = (update.message.text or "").strip().lower()

    if text == "привет":
        await update.message.reply_text("тебе тоже привет")

    elif text == "тесты":
        try:
            items = fetch_all_dynamic_items()
            refresh_cache(items)
            reply = build_overview_message(items)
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

    elif text == "!refresh":
        try:
            items = fetch_all_dynamic_items()
            cache = refresh_cache(items)
            pending = sum(1 for a in cache["alerts"] if not a["notified"])
            await update.message.reply_text(
                f"Кеш обновлён.\nТестов: {len(cache['tests'])}\nОжидающих алертов: {pending}"
            )
        except Exception as e:
            logger.exception("Ошибка при обновлении кеша")
            await update.message.reply_text(f"Ошибка: {e}")


# ─── Scheduled Tasks ──────────────────────────────────────────────────────────


async def daily_check(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Ежедневный обзор в 9:00 MSK — обновляет кеш и шлёт сводку на 24ч."""
    logger.info("Запуск ежедневной проверки")
    try:
        items = fetch_all_dynamic_items()
        refresh_cache(items)
        reply = build_overview_message(items)
        if reply:
            await context.bot.send_message(chat_id=GROUP_CHAT_ID, text=reply, parse_mode="MarkdownV2")
            logger.info("Ежедневное уведомление отправлено")
        else:
            logger.info("Нет тестов для ежедневного уведомления")
    except Exception:
        logger.exception("Ошибка при ежедневной проверке")


async def hourly_refresh(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Ежечасное обновление кеша из API (XX:01)."""
    logger.info("Ежечасное обновление кеша")
    try:
        refresh_cache()
    except Exception:
        logger.exception("Ошибка при ежечасном обновлении кеша")


async def alert_check(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Проверка алертов каждые 5 минут (на основе кеша)."""
    logger.info("Проверка алертов")
    try:
        await _process_due_alerts(context)
    except Exception:
        logger.exception("Ошибка при проверке алертов")


# ─── Setup ─────────────────────────────────────────────────────────────────────


def _next_hour_plus_one(tz: ZoneInfo) -> datetime:
    now = datetime.now(tz)
    candidate = now.replace(minute=1, second=0, microsecond=0)
    if candidate <= now:
        candidate += timedelta(hours=1)
    return candidate


async def post_init(application) -> None:
    await application.bot.send_message(chat_id=GROUP_CHAT_ID, text="bot is active")
    logger.info("Стартовое сообщение отправлено")

    try:
        refresh_cache()
        logger.info("Начальное обновление кеша выполнено")
    except Exception:
        logger.exception("Не удалось обновить кеш при старте")

    application.job_queue.run_daily(
        daily_check,
        time=time(hour=9, minute=0, tzinfo=MSK),
        name="daily_tests_check",
    )
    logger.info("Ежедневная проверка запланирована на 09:00 MSK")

    application.job_queue.run_repeating(
        hourly_refresh,
        interval=API_REFRESH_INTERVAL,
        first=_next_hour_plus_one(MSK),
        name="hourly_cache_refresh",
    )
    logger.info("Ежечасное обновление кеша запланировано")

    application.job_queue.run_repeating(
        alert_check,
        interval=ALERT_CHECK_INTERVAL,
        first=timedelta(minutes=1),
        name="alert_check",
    )
    logger.info("Проверка алертов запланирована каждые %s", ALERT_CHECK_INTERVAL)


def main() -> None:
    app = ApplicationBuilder().token(BOT_TOKEN).post_init(post_init).build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Бот запущен (polling)")
    app.run_polling()


if __name__ == "__main__":
    main()

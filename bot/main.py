import asyncio
import logging
import socket

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramNetworkError
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
from apscheduler.schedulers.asyncio import AsyncIOScheduler

import db
import notify
from config import BOT_TOKEN, PORT, WEBHOOK_PATH, WEBHOOK_URL
from handlers import router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Render иногда отдаёт контейнеру нерабочий исходящий IPv6, из-за чего TLS-рукопожатия
# к api.telegram.org рвутся со странной SSL-ошибкой. Принудительно резолвим только IPv4
# на уровне сокетов — это чинит проблему независимо от деталей реализации aiohttp.
_original_getaddrinfo = socket.getaddrinfo


def _ipv4_only_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):
    return _original_getaddrinfo(host, port, socket.AF_INET, type, proto, flags)


socket.getaddrinfo = _ipv4_only_getaddrinfo

NETWORK_RETRY_ATTEMPTS = 3


async def retry_network_errors(make_request, bot, method):
    """Сессия бота иногда получает SSL-ошибку на первом запросе после простоя
    бесплатного инстанса Render (переиспользование протухшего TLS-соединения).
    Повторяем запрос ещё пару раз, прежде чем сдаться."""
    last_exc: Exception | None = None
    for attempt in range(1, NETWORK_RETRY_ATTEMPTS + 1):
        try:
            return await make_request(bot, method)
        except TelegramNetworkError as exc:
            last_exc = exc
            logger.warning(
                "Сетевая ошибка Telegram API (попытка %s/%s, %s): %s",
                attempt,
                NETWORK_RETRY_ATTEMPTS,
                type(method).__name__,
                exc,
            )
            if attempt < NETWORK_RETRY_ATTEMPTS:
                await asyncio.sleep(1)
    raise last_exc


scheduler = AsyncIOScheduler()


async def on_startup(bot: Bot) -> None:
    if WEBHOOK_URL:
        target = f"{WEBHOOK_URL}{WEBHOOK_PATH}"
        await bot.set_webhook(target, drop_pending_updates=True)
        logger.info("Webhook установлен: %s", target)
    else:
        logger.warning(
            "WEBHOOK_URL не задан — бот не получит сообщения. "
            "На Render он подставляется автоматически (RENDER_EXTERNAL_URL)."
        )

    # Запускаем планировщик здесь, а не в main(), чтобы он точно привязался
    # к реально работающему event loop aiohttp (а не к какому-то другому,
    # из-за чего периодические задачи могли вообще не выполняться).
    if not scheduler.running:
        scheduler.add_job(
            db.expire_old_reports, "interval", minutes=5, misfire_grace_time=30
        )
        scheduler.add_job(
            notify.check_and_notify,
            "interval",
            seconds=60,
            args=[bot],
            misfire_grace_time=30,
        )
        scheduler.add_job(
            ensure_webhook,
            "interval",
            seconds=60,
            args=[bot],
            misfire_grace_time=30,
        )
        scheduler.start()
        logger.info("Планировщик запущен")


async def ensure_webhook(bot: Bot) -> None:
    """Подстраховка: по неизвестной пока причине вебхук иногда отваливается сам по
    себе без перезапуска контейнера — поэтому проверяем и переустанавливаем часто."""
    logger.info("ensure_webhook: проверка статуса webhook")
    if not WEBHOOK_URL:
        return
    try:
        info = await bot.get_webhook_info()
        target = f"{WEBHOOK_URL}{WEBHOOK_PATH}"
        if info.url != target:
            logger.warning(
                "Webhook не совпадает с ожидаемым (сейчас: %r, ожидалось: %r), переустанавливаю",
                info.url,
                target,
            )
            await bot.set_webhook(target, drop_pending_updates=True)
    except Exception:
        logger.exception("Не удалось проверить статус webhook")


async def health(request: web.Request) -> web.Response:
    return web.Response(text="AngrenSignal bot is running")


def main() -> None:
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    bot.session.middleware()(retry_network_errors)
    dp = Dispatcher()
    dp.include_router(router)
    dp.startup.register(on_startup)

    app = web.Application()
    app.router.add_get("/", health)
    SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path=WEBHOOK_PATH)
    setup_application(app, dp, bot=bot)

    logger.info("AngrenSignal bot запущен на порту %s", PORT)
    web.run_app(app, host="0.0.0.0", port=PORT)


if __name__ == "__main__":
    main()

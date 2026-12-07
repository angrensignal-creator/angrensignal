import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
from apscheduler.schedulers.asyncio import AsyncIOScheduler

import db
import notify
from config import BOT_TOKEN, PORT, WEBHOOK_PATH, WEBHOOK_URL
from handlers import router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def on_startup(bot: Bot) -> None:
    if WEBHOOK_URL:
        await bot.set_webhook(f"{WEBHOOK_URL}{WEBHOOK_PATH}")
        logger.info("Webhook установлен: %s%s", WEBHOOK_URL, WEBHOOK_PATH)
    else:
        logger.warning(
            "WEBHOOK_URL не задан — бот не получит сообщения. "
            "На Render он подставляется автоматически (RENDER_EXTERNAL_URL)."
        )


async def on_shutdown(bot: Bot) -> None:
    await bot.delete_webhook()


async def health(request: web.Request) -> web.Response:
    return web.Response(text="AngrenSignal bot is running")


def main() -> None:
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    dp.include_router(router)
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    scheduler = AsyncIOScheduler()
    scheduler.add_job(db.expire_old_reports, "interval", minutes=5)
    scheduler.add_job(notify.check_and_notify, "interval", seconds=60, args=[bot])
    scheduler.start()

    app = web.Application()
    app.router.add_get("/", health)
    SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path=WEBHOOK_PATH)
    setup_application(app, dp, bot=bot)

    logger.info("AngrenSignal bot запущен на порту %s", PORT)
    web.run_app(app, host="0.0.0.0", port=PORT)


if __name__ == "__main__":
    main()

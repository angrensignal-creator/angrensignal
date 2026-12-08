"""Постоянно работающий сервис (деплоится на Render). Слушает ТОЛЬКО чаты
из config.ALLOWED_SOURCES через ваш личный Telegram-аккаунт (Telethon) и
сохраняет новые сообщения как объявления для сайта — так же, как это
делает bot/handlers.py для зарегистрированных через /register_source
источников, но для групп, куда бота добавить нельзя.

Ограничение на уровне кода: events.NewMessage(chats=...) — Telethon
доставляет в обработчик события только из перечисленных chat_id, никакие
другие диалоги, контакты или сообщения аккаунта этим сервисом не
запрашиваются и не читаются.

Важно: сама session string (USERBOT_SESSION) даёт полный доступ к вашему
аккаунту на уровне Telegram — это свойство обычных пользовательских
сессий, его нельзя сузить на уровне протокола. Это ограничение сужает
только то, что делает НАШ код, а не то, что в принципе возможно с этой
строкой, если она утечёт. Храните её только в Render Environment.
"""

import asyncio
import logging

from aiohttp import web
from supabase import create_client
from telethon import TelegramClient, events
from telethon.sessions import StringSession

from config import (
    ALLOWED_SOURCES,
    API_HASH,
    API_ID,
    PORT,
    SESSION_STRING,
    SUPABASE_KEY,
    SUPABASE_URL,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)


def save_announcement(source_label: str, text: str) -> None:
    supabase.table("announcements").insert(
        {"source_label": source_label, "text": text}
    ).execute()


async def run_userbot() -> None:
    if not ALLOWED_SOURCES:
        logger.error(
            "ALLOWED_SOURCES пуст — слушать нечего. См. README.md в этой папке."
        )
        return

    client = TelegramClient(StringSession(SESSION_STRING), API_ID, API_HASH)

    @client.on(events.NewMessage(chats=list(ALLOWED_SOURCES.keys())))
    async def handler(event: events.NewMessage.Event) -> None:
        text = event.message.message
        if not text:
            return
        label = ALLOWED_SOURCES[event.chat_id]
        save_announcement(label, text)
        logger.info("Сохранено объявление из %s: %.60s", label, text)

    await client.start()
    logger.info("Userbot запущен. Разрешённые источники: %s", ALLOWED_SOURCES)
    await client.run_until_disconnected()


async def health(request: web.Request) -> web.Response:
    return web.Response(text="AngrenSignal userbot is running")


async def on_startup(app: web.Application) -> None:
    app["userbot_task"] = asyncio.create_task(run_userbot())


def main() -> None:
    app = web.Application()
    app.router.add_get("/", health)
    app.on_startup.append(on_startup)
    logger.info("AngrenSignal userbot запущен на порту %s", PORT)
    web.run_app(app, host="0.0.0.0", port=PORT)


if __name__ == "__main__":
    main()

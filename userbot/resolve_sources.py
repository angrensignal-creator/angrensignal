"""Одноразовый скрипт: запускается ВАМИ локально, после login.py, чтобы
найти числовые chat_id двух нужных групп (газ и электричество).

Для группы с публичным username (@angrenshahargazgtb) chat_id находится
напрямую. Для группы без username ("Ангрен ШЭТ Диспетчерлик Ахборот
хизмати") скрипт один раз проходит по списку ваших диалогов и ищет
совпадение по названию — это единственное место во всём userbot, где
происходит обращение к списку диалогов, и выполняется оно только здесь,
один раз, вручную, а не в постоянно работающем сервисе на Render.

Нужны переменные окружения (временно, только для этого запуска):
    TELEGRAM_API_ID, TELEGRAM_API_HASH, USERBOT_SESSION

Запуск:
    python resolve_sources.py
"""

import asyncio
import os

from telethon import TelegramClient
from telethon.sessions import StringSession

API_ID = int(os.environ["TELEGRAM_API_ID"])
API_HASH = os.environ["TELEGRAM_API_HASH"]
SESSION_STRING = os.environ["USERBOT_SESSION"]

USERNAME_TARGETS = ["angrenshahargazgtb"]
TITLE_CONTAINS = ["Ангрен ШЭТ", "Диспетчерлик"]


async def main() -> None:
    client = TelegramClient(StringSession(SESSION_STRING), API_ID, API_HASH)
    await client.connect()

    print("По username:")
    for username in USERNAME_TARGETS:
        entity = await client.get_entity(username)
        title = getattr(entity, "title", username)
        print(f"  @{username} -> chat_id={entity.id}  title={title!r}")

    print("\nПо совпадению в названии диалогов:")
    async for dialog in client.iter_dialogs():
        title = dialog.title or ""
        if any(needle.lower() in title.lower() for needle in TITLE_CONTAINS):
            print(f"  {title!r} -> chat_id={dialog.id}")

    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())

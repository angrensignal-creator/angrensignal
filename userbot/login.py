"""Одноразовый скрипт: запускается ВАМИ локально (не Claude), чтобы войти в
ваш личный Telegram-аккаунт через Telethon и получить session string.

Telethon сам спросит номер телефона, код подтверждения (и пароль 2FA, если
он у вас включён) прямо в этом терминале — эти данные никуда не передаются,
кроме официальных серверов Telegram.

Запуск:
    pip install telethon
    python login.py
"""

import asyncio

from telethon import TelegramClient
from telethon.sessions import StringSession


async def main() -> None:
    api_id = int(input("TELEGRAM_API_ID (с https://my.telegram.org/apps): ").strip())
    api_hash = input("TELEGRAM_API_HASH: ").strip()

    client = TelegramClient(StringSession(), api_id, api_hash)
    await client.start()  # запросит номер телефона и код прямо здесь

    session_string = client.session.save()
    print("\nГотово! Сохраните это значение как переменную окружения")
    print("USERBOT_SESSION на Render (держите его в секрете):\n")
    print(session_string)

    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())

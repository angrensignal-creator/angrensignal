import json
import os

from dotenv import load_dotenv

load_dotenv()

API_ID = int(os.environ["TELEGRAM_API_ID"])
API_HASH = os.environ["TELEGRAM_API_HASH"]
SESSION_STRING = os.environ["USERBOT_SESSION"]

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_KEY"]

PORT = int(os.environ.get("PORT", 8080))

# Те же правила подтверждения совпадений, что и в bot/config.py — держим
# в синхроне вручную, так как это отдельный деплой.
CONFIRM_RADIUS_METERS = 300
CONFIRM_WINDOW_MINUTES = 45

# Жёсткий белый список источников. listen.py подписывается ТОЛЬКО на эти
# чаты (через фильтр events.NewMessage(chats=...)) и никогда не обращается
# к другим диалогам, контактам или сообщениям аккаунта. Это единственное
# место в коде, где перечислены разрешённые источники — добавить новый
# источник можно только вручную, отредактировав этот список.
#
# Заполняется числовыми chat_id после запуска resolve_sources.py (см.
# README.md в этой папке). Пока список пуст, listen.py ничего не делает.
_DEFAULT_ALLOWED_SOURCES: dict[int, str] = {
    # -1001234567890: "Газ",
    # -1009876543210: "Свет",
}

ALLOWED_SOURCES: dict[int, str] = {
    int(chat_id): label
    for chat_id, label in json.loads(
        os.environ.get("ALLOWED_SOURCES_JSON", json.dumps(_DEFAULT_ALLOWED_SOURCES))
    ).items()
}

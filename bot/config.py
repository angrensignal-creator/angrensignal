import os

from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.environ["BOT_TOKEN"]
SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_KEY"]

# Render задаёт этот адрес автоматически для Web Service (бесплатный тариф).
# Для локального запуска можно оставить пустым — бот тогда просто не примет вебхук.
WEBHOOK_URL = os.environ.get("RENDER_EXTERNAL_URL", "")
WEBHOOK_PATH = f"/webhook/{BOT_TOKEN}"
PORT = int(os.environ.get("PORT", 8080))

# Бизнес-правила проекта AngrenSignal (зафиксированы в README.md)
CONFIRM_RADIUS_METERS = 300
CONFIRM_WINDOW_MINUTES = 45  # окно поиска похожих репортов для подтверждения (30-60 минут)
EXPIRE_WINDOW_HOURS = 3
MIN_REPORT_INTERVAL_MINUTES = 5
SUBSCRIPTION_RADIUS_METERS = 500
MAP_URL = "https://angrensignal.vercel.app"

# Telegram-канал для автопостинга подтверждённых случаев (например "@angrensignal"
# или числовой id "-100..."). Если не задан — автопостинг просто не выполняется.
CHANNEL_ID = os.environ.get("CHANNEL_ID", "")

# Telegram user_id администраторов, которым разрешена команда /register_source
# (регистрация официальных каналов/групп ЖКХ как источников объявлений).
# Можно переопределить через переменную окружения ADMIN_USER_IDS (через запятую).
ADMIN_USER_IDS = {
    int(uid)
    for uid in os.environ.get("ADMIN_USER_IDS", "1690459120").split(",")
    if uid.strip()
}

CATEGORIES = {
    "light": "💡 Свет",
    "water": "💧 Вода",
    "gas": "🔥 Газ",
    "heating": "🌡 Отопление",
    "other": "❓ Другое",
}

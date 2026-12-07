from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from config import CATEGORIES

REPORT_BUTTON_TEXT = "⚠️ Сообщить о проблеме"
RESOLVE_BUTTON_TEXT = "✅ Решено"
NOTIFY_BUTTON_TEXT = "🔔 Уведомления рядом"


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=REPORT_BUTTON_TEXT)],
            [KeyboardButton(text=RESOLVE_BUTTON_TEXT)],
            [KeyboardButton(text=NOTIFY_BUTTON_TEXT)],
        ],
        resize_keyboard=True,
    )


def notify_status_keyboard(has_subscription: bool) -> InlineKeyboardMarkup:
    if has_subscription:
        button = InlineKeyboardButton(text="🔕 Выключить", callback_data="notify:disable")
    else:
        button = InlineKeyboardButton(text="🔔 Включить", callback_data="notify:enable")
    return InlineKeyboardMarkup(inline_keyboard=[[button]])


def category_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=label, callback_data=f"category:{key}")]
        for key, label in CATEGORIES.items()
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def request_location_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📍 Отправить геолокацию", request_location=True)],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )

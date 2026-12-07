import logging

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

import db
from config import CATEGORIES, MAP_URL

logger = logging.getLogger(__name__)


async def check_and_notify(bot: Bot) -> None:
    """Находит новые подтверждённые репорты и уведомляет подписчиков рядом."""
    reports = db.get_unnotified_confirmed_reports()
    if not reports:
        return

    subscriptions = db.get_all_subscriptions()

    for report in reports:
        category_label = CATEGORIES.get(report["category"], report["category"])
        for sub in subscriptions:
            if sub["user_id"] == report["user_id"]:
                continue
            distance = db.haversine_meters(
                sub["latitude"], sub["longitude"], report["latitude"], report["longitude"]
            )
            if distance > sub["radius_meters"]:
                continue
            try:
                await bot.send_message(
                    sub["user_id"],
                    f"🔔 Рядом с вами подтверждена проблема: {category_label}.\n"
                    f"Посмотреть на карте: {MAP_URL}",
                )
            except TelegramAPIError:
                logger.exception(
                    "Не удалось отправить уведомление пользователю %s", sub["user_id"]
                )

        db.mark_report_notified(report["id"])

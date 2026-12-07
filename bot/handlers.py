import logging

from aiogram import F, Router
from aiogram.filters import CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

import db
from config import CATEGORIES
from keyboards import (
    REPORT_BUTTON_TEXT,
    RESOLVE_BUTTON_TEXT,
    category_keyboard,
    main_menu_keyboard,
    request_location_keyboard,
)

logger = logging.getLogger(__name__)
router = Router()


class ReportFlow(StatesGroup):
    choosing_category = State()
    waiting_location = State()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, command: CommandObject) -> None:
    await state.clear()
    await message.answer(
        "Привет! Это бот AngrenSignal — здесь можно сообщить о коммунальной проблеме "
        "(свет, вода, газ, отопление) в Ангрене по геолокации.\n\n"
        "Нажмите «⚠️ Сообщить о проблеме», чтобы отправить новую жалобу, "
        "или «✅ Решено», если ваша проблема уже устранена.",
        reply_markup=main_menu_keyboard(),
    )

    if command.args == "report":
        await start_report(message, state)


@router.message(F.text == REPORT_BUTTON_TEXT)
async def start_report(message: Message, state: FSMContext) -> None:
    can_create, reason = db.can_create_report(message.from_user.id)
    if not can_create:
        if reason == "active_exists":
            await message.answer(
                "У вас уже есть активная жалоба. Сначала нажмите «✅ Решено», "
                "если проблема устранена, либо подождите, пока она устареет "
                "(автоматически через 3 часа).",
                reply_markup=main_menu_keyboard(),
            )
        else:
            await message.answer(
                "Вы недавно уже отправляли жалобу. Подождите несколько минут "
                "перед отправкой новой.",
                reply_markup=main_menu_keyboard(),
            )
        return

    await state.set_state(ReportFlow.choosing_category)
    await message.answer("Выберите тип проблемы:", reply_markup=category_keyboard())


@router.callback_query(ReportFlow.choosing_category, F.data.startswith("category:"))
async def choose_category(callback: CallbackQuery, state: FSMContext) -> None:
    category = callback.data.split(":", 1)[1]
    if category not in CATEGORIES:
        await callback.answer("Неизвестная категория", show_alert=True)
        return

    await state.update_data(category=category)
    await state.set_state(ReportFlow.waiting_location)
    await callback.message.edit_text(f"Категория: {CATEGORIES[category]}")
    await callback.message.answer(
        "Теперь отправьте вашу геолокацию (нажмите на кнопку ниже или скрепку → "
        "«Геопозиция» в Telegram).",
        reply_markup=request_location_keyboard(),
    )
    await callback.answer()


@router.message(ReportFlow.waiting_location, F.location)
async def receive_location(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    category = data.get("category")
    if category not in CATEGORIES:
        await state.clear()
        await message.answer(
            "Что-то пошло не так, начните заново.", reply_markup=main_menu_keyboard()
        )
        return

    report = db.create_report(
        user_id=message.from_user.id,
        category=category,
        latitude=message.location.latitude,
        longitude=message.location.longitude,
    )
    await state.clear()

    if report["status"] == "confirmed":
        text = (
            f"Спасибо! Ваша жалоба ({CATEGORIES[category]}) принята и уже "
            "подтверждена соседями рядом — точка на карте отмечена красным."
        )
    else:
        text = (
            f"Спасибо! Ваша жалоба ({CATEGORIES[category]}) принята и появится "
            "на карте серым цветом. Если рядом появятся похожие жалобы, она "
            "станет подтверждённой (красной)."
        )

    await message.answer(text, reply_markup=main_menu_keyboard())


@router.message(ReportFlow.waiting_location)
async def waiting_location_wrong_input(message: Message) -> None:
    await message.answer(
        "Пожалуйста, отправьте геолокацию с помощью кнопки «📍 Отправить геолокацию»."
    )


@router.message(F.text == RESOLVE_BUTTON_TEXT)
async def resolve_report(message: Message, state: FSMContext) -> None:
    await state.clear()
    resolved = db.resolve_last_report(message.from_user.id)
    if resolved is None:
        await message.answer(
            "У вас нет активных жалоб.", reply_markup=main_menu_keyboard()
        )
        return

    category = resolved["category"]
    await message.answer(
        f"Отлично! Жалоба ({CATEGORIES.get(category, category)}) отмечена как решённая "
        "и исчезнет с карты.",
        reply_markup=main_menu_keyboard(),
    )

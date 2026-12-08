import logging

from aiogram import F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

import db
import geocode
import translate
from config import ADMIN_USER_IDS, CATEGORIES, SUBSCRIPTION_RADIUS_METERS
from keyboards import (
    NOTIFY_BUTTON_TEXT,
    REPORT_BUTTON_TEXT,
    RESOLVE_BUTTON_TEXT,
    category_keyboard,
    main_menu_keyboard,
    notify_status_keyboard,
    request_location_keyboard,
    resolve_keyboard,
    share_keyboard,
)

logger = logging.getLogger(__name__)
router = Router()


class ReportFlow(StatesGroup):
    choosing_category = State()
    waiting_location = State()


class NotifyFlow(StatesGroup):
    waiting_location = State()


class ResolveFlow(StatesGroup):
    choosing_report = State()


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
    await state.set_state(ReportFlow.choosing_category)
    await message.answer("Выберите тип проблемы:", reply_markup=category_keyboard())


@router.callback_query(ReportFlow.choosing_category, F.data.startswith("category:"))
async def choose_category(callback: CallbackQuery, state: FSMContext) -> None:
    category = callback.data.split(":", 1)[1]
    if category not in CATEGORIES:
        await callback.answer("Неизвестная категория", show_alert=True)
        return

    # Анти-спам проверяется по конкретной категории: активная жалоба на свет
    # не мешает сообщить о газе или отоплении — это независимые проблемы.
    can_create, reason = db.can_create_report(callback.from_user.id, category)
    if not can_create:
        if reason == "active_exists":
            await callback.answer(
                f"У вас уже есть активная жалоба «{CATEGORIES[category]}». "
                "Сначала нажмите «✅ Решено», если проблема устранена, либо "
                "подождите, пока она устареет (автоматически через 3 часа).",
                show_alert=True,
            )
        else:
            await callback.answer(
                f"Вы недавно уже отправляли жалобу «{CATEGORIES[category]}». "
                "Подождите несколько минут перед отправкой новой.",
                show_alert=True,
            )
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
    await message.answer(
        "Чем быстрее соседи увидят и подтвердят жалобу, тем быстрее она попадёт "
        "на карту как подтверждённая:",
        reply_markup=share_keyboard(CATEGORIES[category]),
    )


@router.message(Command("mystats"))
async def cmd_mystats(message: Message) -> None:
    stats = db.get_user_stats(message.from_user.id)
    await message.answer(
        "📊 Ваша статистика:\n"
        f"Отправлено жалоб: {stats['total']}\n"
        f"Подтверждено соседями: {stats['confirmed']}"
    )


@router.message(Command("register_source"))
async def register_source(message: Message, command: CommandObject) -> None:
    """Регистрирует текущую группу (или канал, если команда — ответ на пересланный
    из него пост) как официальный источник объявлений ЖКХ. Доступно только админам."""
    if message.from_user is None or message.from_user.id not in ADMIN_USER_IDS:
        return

    if not command.args:
        await message.answer(
            "Использование:\n"
            "— внутри группы-источника: /register_source <метка> (например «Свет»);\n"
            "— для канала: перешлите боту (в личку) пост из канала, затем ответьте "
            "на пересланное сообщение командой /register_source <метка>."
        )
        return

    label = command.args.strip()

    if message.chat.type in ("group", "supergroup"):
        db.register_source_channel(message.chat.id, label)
        await message.answer(
            f"Готово! Группа «{message.chat.title}» зарегистрирована как источник "
            f"«{label}». Новые сообщения отсюда будут попадать в «Официальные "
            "объявления» на сайте."
        )
        return

    if message.chat.type == "private":
        origin = (
            message.reply_to_message.forward_origin if message.reply_to_message else None
        )
        if origin is None or origin.type != "channel":
            await message.answer(
                "Ответьте этой командой на пересланный боту пост из нужного канала."
            )
            return
        db.register_source_channel(origin.chat.id, label)
        await message.answer(
            f"Готово! Канал «{origin.chat.title}» зарегистрирован как источник "
            f"«{label}». Новые посты оттуда будут попадать в «Официальные "
            "объявления» на сайте."
        )
        return

    await message.answer(
        "Эту команду нужно использовать внутри группы-источника или в личных "
        "сообщениях с ботом (ответом на пересланный пост из канала)."
    )


@router.message(ReportFlow.waiting_location)
async def waiting_location_wrong_input(message: Message) -> None:
    await message.answer(
        "Пожалуйста, отправьте геолокацию с помощью кнопки «📍 Отправить геолокацию»."
    )


@router.message(F.text == RESOLVE_BUTTON_TEXT)
async def resolve_report(message: Message, state: FSMContext) -> None:
    await state.clear()
    active = db.get_active_reports_for_user(message.from_user.id)

    if not active:
        await message.answer(
            "У вас нет активных жалоб.", reply_markup=main_menu_keyboard()
        )
        return

    if len(active) == 1:
        resolved = db.resolve_report_by_id(message.from_user.id, active[0]["id"])
        category = resolved["category"]
        await message.answer(
            f"Отлично! Жалоба ({CATEGORIES.get(category, category)}) отмечена как решённая "
            "и исчезнет с карты.",
            reply_markup=main_menu_keyboard(),
        )
        return

    await state.set_state(ResolveFlow.choosing_report)
    await message.answer(
        "У вас несколько активных жалоб. Какую отметить как решённую?",
        reply_markup=resolve_keyboard(active),
    )


@router.callback_query(ResolveFlow.choosing_report, F.data.startswith("resolve:"))
async def resolve_report_by_callback(callback: CallbackQuery, state: FSMContext) -> None:
    report_id = int(callback.data.split(":", 1)[1])
    resolved = db.resolve_report_by_id(callback.from_user.id, report_id)
    await state.clear()
    if resolved is None:
        await callback.answer("Эта жалоба уже неактивна.", show_alert=True)
        return

    category = resolved["category"]
    await callback.message.edit_text(
        f"Отлично! Жалоба ({CATEGORIES.get(category, category)}) отмечена как решённая "
        "и исчезнет с карты."
    )
    await callback.answer()


@router.message(F.text == NOTIFY_BUTTON_TEXT)
async def notify_status(message: Message, state: FSMContext) -> None:
    await state.clear()
    subscription = db.get_subscription(message.from_user.id)
    if subscription:
        await message.answer(
            f"🔔 Уведомления включены. Мы сообщим вам, если в радиусе "
            f"{subscription['radius_meters']} м от вашей точки появится "
            "подтверждённая проблема.",
            reply_markup=notify_status_keyboard(has_subscription=True),
        )
        return

    await message.answer(
        "Включите уведомления, чтобы узнавать о подтверждённых проблемах рядом "
        f"с вашим домом (в радиусе {SUBSCRIPTION_RADIUS_METERS} м), даже если вы "
        "не открываете бот.",
        reply_markup=notify_status_keyboard(has_subscription=False),
    )


@router.callback_query(F.data == "notify:enable")
async def notify_enable(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(NotifyFlow.waiting_location)
    await callback.message.edit_text("Включаем уведомления…")
    await callback.message.answer(
        "Отправьте геолокацию точки, рядом с которой нужно отслеживать проблемы "
        "(например, ваш дом).",
        reply_markup=request_location_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "notify:disable")
async def notify_disable(callback: CallbackQuery) -> None:
    db.delete_subscription(callback.from_user.id)
    await callback.message.edit_text("🔕 Уведомления выключены.")
    await callback.answer()


@router.message(NotifyFlow.waiting_location, F.location)
async def receive_notify_location(message: Message, state: FSMContext) -> None:
    db.upsert_subscription(
        user_id=message.from_user.id,
        latitude=message.location.latitude,
        longitude=message.location.longitude,
        radius_meters=SUBSCRIPTION_RADIUS_METERS,
    )
    await state.clear()
    await message.answer(
        f"🔔 Готово! Уведомления включены для радиуса {SUBSCRIPTION_RADIUS_METERS} м "
        "вокруг указанной точки.",
        reply_markup=main_menu_keyboard(),
    )


@router.message(NotifyFlow.waiting_location)
async def waiting_notify_location_wrong_input(message: Message) -> None:
    await message.answer(
        "Пожалуйста, отправьте геолокацию с помощью кнопки «📍 Отправить геолокацию»."
    )


def _save_official_post(label: str, text: str) -> None:
    """Общая обработка поста из официального источника: сохраняет в текстовую
    ленту объявлений (с переводом на узбекский) и, если в тексте нашёлся
    узнаваемый адрес, дополнительно кладёт точку на карту."""
    text_uz = translate.translate_to_uz(text)
    db.create_announcement(label, text, text_uz)

    coords = geocode.geocode(text)
    if coords is not None:
        category = geocode.infer_category(label)
        db.create_report_from_source(category, coords[0], coords[1])


@router.channel_post()
async def capture_channel_post(message: Message) -> None:
    """Сохраняет посты из зарегистрированных официальных каналов ЖКХ как
    объявления для сайта, с переводом и попыткой геокодинга в точку на карте."""
    source = db.get_source_channel(message.chat.id)
    if not source:
        return
    text = message.text or message.caption
    if not text:
        return
    _save_official_post(source["label"], text)


@router.message(F.chat.type.in_({"group", "supergroup"}))
async def capture_group_message(message: Message) -> None:
    """То же самое для зарегистрированных групп-источников."""
    source = db.get_source_channel(message.chat.id)
    if not source:
        return
    text = message.text or message.caption
    if not text:
        return
    _save_official_post(source["label"], text)

from datetime import datetime, timedelta, timezone
from math import asin, cos, radians, sin, sqrt

from supabase import Client, create_client

from config import (
    CONFIRM_RADIUS_METERS,
    CONFIRM_WINDOW_MINUTES,
    EXPIRE_WINDOW_HOURS,
    MIN_REPORT_INTERVAL_MINUTES,
    SUPABASE_KEY,
    SUPABASE_URL,
)

ACTIVE_STATUSES = ("unconfirmed", "confirmed")
EARTH_RADIUS_METERS = 6_371_000

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    lat1_r, lon1_r, lat2_r, lon2_r = map(radians, (lat1, lon1, lat2, lon2))
    dlat = lat2_r - lat1_r
    dlon = lon2_r - lon1_r
    a = sin(dlat / 2) ** 2 + cos(lat1_r) * cos(lat2_r) * sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_METERS * asin(sqrt(a))


def expire_old_reports() -> None:
    """Переводит в статус expired все активные репорты старше EXPIRE_WINDOW_HOURS."""
    cutoff = _utcnow() - timedelta(hours=EXPIRE_WINDOW_HOURS)
    supabase.table("reports").update({"status": "expired"}).in_(
        "status", ACTIVE_STATUSES
    ).lt("created_at", cutoff.isoformat()).execute()


def get_active_reports_for_user(user_id: int) -> list[dict]:
    """Все активные жалобы пользователя (по всем категориям), новые сначала."""
    expire_old_reports()
    res = (
        supabase.table("reports")
        .select("*")
        .eq("user_id", user_id)
        .in_("status", ACTIVE_STATUSES)
        .order("created_at", desc=True)
        .execute()
    )
    return res.data


def get_active_report_for_user(user_id: int, category: str | None = None) -> dict | None:
    """Активная жалоба пользователя. Если указана категория — только по ней
    (разные категории не блокируют друг друга)."""
    expire_old_reports()
    query = (
        supabase.table("reports")
        .select("*")
        .eq("user_id", user_id)
        .in_("status", ACTIVE_STATUSES)
    )
    if category is not None:
        query = query.eq("category", category)
    res = query.order("created_at", desc=True).limit(1).execute()
    return res.data[0] if res.data else None


def get_last_report_for_user(user_id: int, category: str | None = None) -> dict | None:
    query = supabase.table("reports").select("*").eq("user_id", user_id)
    if category is not None:
        query = query.eq("category", category)
    res = query.order("created_at", desc=True).limit(1).execute()
    return res.data[0] if res.data else None


def can_create_report(user_id: int, category: str) -> tuple[bool, str | None]:
    """Проверяет анти-спам правила для конкретной категории. Жалоба по одной
    категории (например «Газ») не блокирует создание жалобы по другой
    («Свет»), так как это независимые коммунальные проблемы.
    Возвращает (можно_ли, причина_отказа)."""
    if get_active_report_for_user(user_id, category) is not None:
        return False, "active_exists"

    last = get_last_report_for_user(user_id, category)
    if last is not None:
        created_at = datetime.fromisoformat(last["created_at"])
        if _utcnow() - created_at < timedelta(minutes=MIN_REPORT_INTERVAL_MINUTES):
            return False, "too_soon"

    return True, None


def find_nearby_matches(category: str, latitude: float, longitude: float) -> list[dict]:
    """Ищет активные репорты той же категории в радиусе CONFIRM_RADIUS_METERS
    за последние CONFIRM_WINDOW_MINUTES минут."""
    cutoff = _utcnow() - timedelta(minutes=CONFIRM_WINDOW_MINUTES)
    res = (
        supabase.table("reports")
        .select("*")
        .eq("category", category)
        .in_("status", ACTIVE_STATUSES)
        .gte("created_at", cutoff.isoformat())
        .execute()
    )
    matches = []
    for report in res.data:
        distance = haversine_meters(
            latitude, longitude, report["latitude"], report["longitude"]
        )
        if distance <= CONFIRM_RADIUS_METERS:
            matches.append(report)
    return matches


def create_report(user_id: int, category: str, latitude: float, longitude: float) -> dict:
    res = (
        supabase.table("reports")
        .insert(
            {
                "user_id": user_id,
                "category": category,
                "latitude": latitude,
                "longitude": longitude,
                "status": "unconfirmed",
            }
        )
        .execute()
    )
    new_report = res.data[0]

    matches = find_nearby_matches(category, latitude, longitude)
    # Исключаем сам только что созданный репорт (на случай совпадения)
    matches = [m for m in matches if m["id"] != new_report["id"]]

    if matches:
        now_iso = _utcnow().isoformat()
        ids_to_confirm = [new_report["id"]] + [m["id"] for m in matches]
        supabase.table("reports").update(
            {"status": "confirmed", "confirmed_at": now_iso}
        ).in_("id", ids_to_confirm).execute()
        new_report["status"] = "confirmed"

    return new_report


def get_subscription(user_id: int) -> dict | None:
    res = (
        supabase.table("subscriptions").select("*").eq("user_id", user_id).execute()
    )
    return res.data[0] if res.data else None


def upsert_subscription(
    user_id: int, latitude: float, longitude: float, radius_meters: int
) -> dict:
    res = (
        supabase.table("subscriptions")
        .upsert(
            {
                "user_id": user_id,
                "latitude": latitude,
                "longitude": longitude,
                "radius_meters": radius_meters,
            },
            on_conflict="user_id",
        )
        .execute()
    )
    return res.data[0]


def delete_subscription(user_id: int) -> None:
    supabase.table("subscriptions").delete().eq("user_id", user_id).execute()


def get_all_subscriptions() -> list[dict]:
    res = supabase.table("subscriptions").select("*").execute()
    return res.data


def get_unnotified_confirmed_reports() -> list[dict]:
    res = (
        supabase.table("reports")
        .select("*")
        .eq("status", "confirmed")
        .eq("notified", False)
        .execute()
    )
    return res.data


def mark_report_notified(report_id: int) -> None:
    supabase.table("reports").update({"notified": True}).eq("id", report_id).execute()


def get_user_stats(user_id: int) -> dict:
    """Сколько жалоб отправил пользователь и сколько из них были подтверждены."""
    res = (
        supabase.table("reports")
        .select("id,confirmed_at")
        .eq("user_id", user_id)
        .execute()
    )
    total = len(res.data)
    confirmed = sum(1 for r in res.data if r.get("confirmed_at"))
    return {"total": total, "confirmed": confirmed}


def register_source_channel(chat_id: int, label: str) -> dict:
    """Регистрирует канал/группу как официальный источник объявлений ЖКХ."""
    res = (
        supabase.table("source_channels")
        .upsert({"chat_id": chat_id, "label": label}, on_conflict="chat_id")
        .execute()
    )
    return res.data[0]


def get_source_channel(chat_id: int) -> dict | None:
    res = (
        supabase.table("source_channels").select("*").eq("chat_id", chat_id).execute()
    )
    return res.data[0] if res.data else None


def create_announcement(source_label: str, text: str, text_uz: str | None = None) -> dict:
    res = (
        supabase.table("announcements")
        .insert({"source_label": source_label, "text": text, "text_uz": text_uz})
        .execute()
    )
    return res.data[0]


def create_report_from_source(category: str, latitude: float, longitude: float) -> dict:
    """Публикует на карте точку от официального источника (не от пользователя
    бота) — сразу статус confirmed, поскольку это официальное сообщение
    коммунальной службы, а не краудсорсинг, требующий подтверждения соседями.
    Заодно подтверждает совпадающие по категории/радиусу/времени репорты
    обычных пользователей — аналогично модели svetanet.uz, где подтверждение
    приходит либо от соседей, либо от официального канала."""
    res = (
        supabase.table("reports")
        .insert(
            {
                "user_id": 0,
                "category": category,
                "latitude": latitude,
                "longitude": longitude,
                "status": "confirmed",
                "source": "channel",
                "confirmed_at": _utcnow().isoformat(),
            }
        )
        .execute()
    )
    new_report = res.data[0]

    matches = find_nearby_matches(category, latitude, longitude)
    matches = [m for m in matches if m["id"] != new_report["id"]]
    if matches:
        supabase.table("reports").update(
            {"status": "confirmed", "confirmed_at": _utcnow().isoformat()}
        ).in_("id", [m["id"] for m in matches]).execute()

    return new_report


def resolve_report_by_id(user_id: int, report_id: int) -> dict | None:
    """Отмечает конкретную жалобу пользователя как решённую (проверяет
    владельца, чтобы нельзя было закрыть чужую жалобу по id)."""
    res = (
        supabase.table("reports")
        .update({"status": "resolved", "resolved_at": _utcnow().isoformat()})
        .eq("id", report_id)
        .eq("user_id", user_id)
        .execute()
    )
    return res.data[0] if res.data else None

"""Доступ к Supabase для userbot-сервиса. Подмножество bot/db.py, нужное
только для сохранения объявлений и геокодированных точек на карте — держим
в синхроне с bot/db.py вручную, так как это отдельный деплой."""

from datetime import datetime, timedelta, timezone
from math import asin, cos, radians, sin, sqrt

from supabase import Client, create_client

from config import CONFIRM_RADIUS_METERS, CONFIRM_WINDOW_MINUTES, SUPABASE_KEY, SUPABASE_URL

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


def find_nearby_matches(category: str, latitude: float, longitude: float) -> list[dict]:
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


def create_report_from_source(category: str, latitude: float, longitude: float) -> dict:
    """См. bot/db.py:create_report_from_source — та же логика."""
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


def create_announcement(source_label: str, text: str, text_uz: str | None = None) -> dict:
    res = (
        supabase.table("announcements")
        .insert({"source_label": source_label, "text": text, "text_uz": text_uz})
        .execute()
    )
    return res.data[0]

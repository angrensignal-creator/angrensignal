"""Приближённое определение района Ангрена по координатам.

Пересчитано на основе реальных точек OpenStreetMap (place=neighbourhood/
suburb/quarter внутри границы города, relation 7774377), запрошено через
Overpass API 2026-12-08 — пять зон, собранных по географической близости
вокруг кластеров пронумерованных "кварталов" (mavze). Официальных границ
махаллей в OSM нет, так что это не точное административное деление.
Список должен оставаться синхронизированным с web/src/districts.js.
"""

from math import asin, cos, radians, sin, sqrt

EARTH_RADIUS_METERS = 6_371_000

DISTRICTS = [
    {"value": "center", "label": "Центр (1-11 кв.)", "latitude": 41.011, "longitude": 70.085},
    {"value": "southwest", "label": "Юго-запад (5-й массив)", "latitude": 41.002, "longitude": 70.063},
    {"value": "east", "label": "Восток (18/19 кв.)", "latitude": 41.013, "longitude": 70.102},
    {"value": "north", "label": "Север (13-14 кв.)", "latitude": 41.045, "longitude": 70.087},
    {"value": "yangiobod", "label": "Янгиабад", "latitude": 41.0545, "longitude": 70.0836},
]


def _haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    lat1_r, lon1_r, lat2_r, lon2_r = map(radians, (lat1, lon1, lat2, lon2))
    dlat = lat2_r - lat1_r
    dlon = lon2_r - lon1_r
    a = sin(dlat / 2) ** 2 + cos(lat1_r) * cos(lat2_r) * sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_METERS * asin(sqrt(a))


def nearest_district_label(latitude: float, longitude: float) -> str:
    nearest = min(
        DISTRICTS,
        key=lambda d: _haversine_meters(latitude, longitude, d["latitude"], d["longitude"]),
    )
    return nearest["label"]

"""Приближённое определение района Ангрена по координатам.

Границы районов нигде официально не оцифрованы, поэтому используется
ближайший геокодированный центр — то же приближение, что и на карте
(см. web/src/districts.js). Список должен оставаться синхронизированным
с веб-версией.
"""

from math import asin, cos, radians, sin, sqrt

EARTH_RADIUS_METERS = 6_371_000

DISTRICTS = [
    {"value": "center", "label": "Центр", "latitude": 41.0212, "longitude": 70.0795},
    {"value": "geolog", "label": "Геолог", "latitude": 40.9873, "longitude": 70.0175},
    {"value": "hakerman", "label": "Хакерман", "latitude": 40.9899, "longitude": 70.0863},
    {"value": "dukent", "label": "Дукент", "latitude": 41.0298, "longitude": 70.0928},
    {"value": "ikkital", "label": "Иккитал", "latitude": 41.005, "longitude": 70.033},
    {"value": "saglam", "label": "Саглам", "latitude": 41.0111, "longitude": 70.0356},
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

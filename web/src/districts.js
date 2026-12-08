// Районы Ангрена и их приблизительные центры. Пересчитано на основе реальных
// точек OpenStreetMap (place=neighbourhood/suburb/quarter внутри границы
// города, relation 7774377) — запрошено через Overpass API 2026-12-08.
// Официальных границ махаллей в OSM нет, поэтому это пять зон, собранных
// по географической близости вокруг кластеров пронумерованных "кварталов"
// (mavze), а не точное административное деление. Старые названия из более
// ранней версии (Геолог, Хакерман, Дукент, Иккитал, Саглам) не нашли
// подтверждения в OSM-данных — возможно, это реальные разговорные названия,
// которых просто нет в OpenStreetMap; стоит проверить по месту и поправить.
export const DISTRICTS = [
  { value: "center", label: "Центр (1-11 кв.)", latitude: 41.011, longitude: 70.085 },
  { value: "southwest", label: "Юго-запад (5-й массив)", latitude: 41.002, longitude: 70.063 },
  { value: "east", label: "Восток (18/19 кв.)", latitude: 41.013, longitude: 70.102 },
  { value: "north", label: "Север (13-14 кв.)", latitude: 41.045, longitude: 70.087 },
  { value: "yangiobod", label: "Янгиабад", latitude: 41.0545, longitude: 70.0836 },
];

export const DISTRICT_OPTIONS = [
  { value: "all", label: "Все районы" },
  ...DISTRICTS.map(({ value, label }) => ({ value, label })),
];

function haversineMeters(lat1, lon1, lat2, lon2) {
  const toRad = (deg) => (deg * Math.PI) / 180;
  const R = 6_371_000;
  const dLat = toRad(lat2 - lat1);
  const dLon = toRad(lon2 - lon1);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(a));
}

export function nearestDistrict(latitude, longitude) {
  let best = DISTRICTS[0];
  let bestDistance = Infinity;
  for (const district of DISTRICTS) {
    const distance = haversineMeters(
      latitude,
      longitude,
      district.latitude,
      district.longitude,
    );
    if (distance < bestDistance) {
      bestDistance = distance;
      best = district;
    }
  }
  return best.value;
}

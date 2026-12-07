// Приблизительные центры районов/кварталов Ангрена (координаты из OpenStreetMap).
// У нас нет официальных границ махаллей, поэтому репорт относится к ближайшему
// по прямой центру — это грубое приближение, не точное деление по границам.
export const DISTRICTS = [
  { value: "center", label: "Центр", latitude: 41.0212, longitude: 70.0795 },
  { value: "geolog", label: "Геолог", latitude: 40.9873, longitude: 70.0175 },
  { value: "hakerman", label: "Хакерман", latitude: 40.9899, longitude: 70.0863 },
  { value: "dukent", label: "Дукент", latitude: 41.0298, longitude: 70.0928 },
  { value: "ikkital", label: "Иккитал", latitude: 41.005, longitude: 70.033 },
  { value: "saglam", label: "Саглам", latitude: 41.0111, longitude: 70.0356 },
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

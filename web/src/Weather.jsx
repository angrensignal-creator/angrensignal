import { useEffect, useState } from "react";

const CACHE_KEY = "angrensignal_weather_cache_v1";
const CACHE_TTL_MS = 45 * 60 * 1000;
const ANGREN_LAT = 41.015;
const ANGREN_LON = 70.14;

const WEATHER_ICONS = {
  0: "☀️",
  1: "🌤",
  2: "⛅",
  3: "☁️",
  45: "🌫",
  48: "🌫",
  51: "🌦",
  53: "🌦",
  55: "🌦",
  61: "🌧",
  63: "🌧",
  65: "🌧",
  71: "🌨",
  73: "🌨",
  75: "🌨",
  80: "🌧",
  81: "🌧",
  82: "⛈",
  95: "⛈",
  96: "⛈",
  99: "⛈",
};

function iconForCode(code) {
  return WEATHER_ICONS[code] ?? "🌡";
}

function readCache() {
  try {
    const raw = localStorage.getItem(CACHE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (Date.now() - parsed.fetchedAt > CACHE_TTL_MS) return null;
    return parsed.data;
  } catch {
    return null;
  }
}

function writeCache(data) {
  try {
    localStorage.setItem(CACHE_KEY, JSON.stringify({ data, fetchedAt: Date.now() }));
  } catch {
    // localStorage недоступен (приватный режим и т.п.) — просто не кэшируем
  }
}

export default function Weather() {
  const [weather, setWeather] = useState(() => readCache());

  useEffect(() => {
    if (weather) return;
    let cancelled = false;

    async function load() {
      try {
        const url =
          `https://api.open-meteo.com/v1/forecast?latitude=${ANGREN_LAT}&longitude=${ANGREN_LON}` +
          "&current_weather=true";
        const res = await fetch(url);
        if (!res.ok) return;
        const json = await res.json();
        const data = json.current_weather;
        if (!cancelled && data) {
          setWeather(data);
          writeCache(data);
        }
      } catch {
        // сеть недоступна — молча ничего не показываем
      }
    }

    load();
    return () => {
      cancelled = true;
    };
  }, [weather]);

  if (!weather) return null;

  return (
    <div className="weather-widget">
      <span className="weather-icon">{iconForCode(weather.weathercode)}</span>
      <span className="weather-temp">{Math.round(weather.temperature)}°C</span>
    </div>
  );
}

import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { useEffect, useMemo, useState } from "react";
import { MapContainer, Marker, Popup, TileLayer } from "react-leaflet";

import { CATEGORIES, CATEGORY_OPTIONS } from "./categories";
import Dashboard from "./Dashboard";
import Faq from "./Faq";
import { supabase } from "./supabaseClient";

const ANGREN_CENTER = [41.015, 70.14];
const ACTIVE_STATUSES = ["unconfirmed", "confirmed"];
const REFRESH_INTERVAL_MS = 30_000;
const BOT_URL = "https://t.me/angrensignal_bot";

function buildIcon(category, status) {
  const info = CATEGORIES[category] ?? CATEGORIES.other;
  const backgroundColor = status === "confirmed" ? "#e74c3c" : "#95a5a6";

  return L.divIcon({
    className: "angrensignal-marker",
    html: `<div style="
      background:${backgroundColor};
      width:30px;height:30px;border-radius:50%;
      display:flex;align-items:center;justify-content:center;
      border:2px solid white;box-shadow:0 1px 4px rgba(0,0,0,0.4);
      font-size:16px;">${info.emoji}</div>`,
    iconSize: [30, 30],
    iconAnchor: [15, 15],
    popupAnchor: [0, -15],
  });
}

function formatTime(iso) {
  return new Date(iso).toLocaleString("ru-RU", {
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function formatClock(date) {
  return date.toLocaleTimeString("ru-RU", { hour: "2-digit", minute: "2-digit" });
}

export default function App() {
  const [reports, setReports] = useState([]);
  const [category, setCategory] = useState("all");
  const [lastUpdated, setLastUpdated] = useState(null);
  const [faqOpen, setFaqOpen] = useState(false);
  const [dashboardOpen, setDashboardOpen] = useState(false);

  async function loadReports() {
    const { data, error } = await supabase
      .from("reports")
      .select("*")
      .in("status", ACTIVE_STATUSES)
      .order("created_at", { ascending: false });

    if (error) {
      console.error("Ошибка загрузки репортов:", error.message);
      return;
    }
    setReports(data ?? []);
    setLastUpdated(new Date());
  }

  useEffect(() => {
    loadReports();
    const interval = setInterval(loadReports, REFRESH_INTERVAL_MS);
    return () => clearInterval(interval);
  }, []);

  const filteredReports = useMemo(() => {
    if (category === "all") return reports;
    return reports.filter((r) => r.category === category);
  }, [reports, category]);

  const confirmedCount = useMemo(
    () => reports.filter((r) => r.status === "confirmed").length,
    [reports],
  );

  return (
    <div style={{ position: "relative", height: "100vh", width: "100vw" }}>
      <div className="info-card">
        <div className="info-card-title">AngrenSignal</div>
        <div className="info-card-stats">
          {reports.length} сообщений · {confirmedCount} подтв.
        </div>
        {lastUpdated && (
          <div className="info-card-updated">Обновлено в {formatClock(lastUpdated)}</div>
        )}
        <div className="info-card-links">
          <button className="info-card-faq" onClick={() => setDashboardOpen(true)}>
            Статистика
          </button>
          <button className="info-card-faq" onClick={() => setFaqOpen(true)}>
            Вопросы и ответы
          </button>
        </div>
      </div>

      <div className="filter-bar">
        <select value={category} onChange={(e) => setCategory(e.target.value)}>
          {CATEGORY_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
      </div>

      <a
        className="report-button"
        href={`${BOT_URL}?start=report`}
        target="_blank"
        rel="noreferrer"
      >
        ⚠️ Сообщить о проблеме
      </a>

      {faqOpen && <Faq onClose={() => setFaqOpen(false)} />}
      {dashboardOpen && <Dashboard onClose={() => setDashboardOpen(false)} />}

      <MapContainer
        center={ANGREN_CENTER}
        zoom={13}
        style={{ height: "100%", width: "100%" }}
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        {filteredReports.map((report) => {
          const info = CATEGORIES[report.category] ?? CATEGORIES.other;
          return (
            <Marker
              key={report.id}
              position={[report.latitude, report.longitude]}
              icon={buildIcon(report.category, report.status)}
            >
              <Popup>
                <div className="popup-content">
                  <div>
                    <b>
                      {info.emoji} {info.label}
                    </b>
                  </div>
                  <div>Сообщено: {formatTime(report.created_at)}</div>
                  <div
                    className={
                      report.status === "confirmed"
                        ? "popup-status-confirmed"
                        : "popup-status-unconfirmed"
                    }
                  >
                    {report.status === "confirmed"
                      ? "Подтверждено соседями"
                      : "Пока не подтверждено"}
                  </div>
                </div>
              </Popup>
            </Marker>
          );
        })}
      </MapContainer>
    </div>
  );
}

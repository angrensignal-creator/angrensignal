import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { useEffect, useMemo, useState } from "react";
import { MapContainer, Marker, Popup, TileLayer, ZoomControl } from "react-leaflet";

import { CATEGORIES, CATEGORY_OPTIONS } from "./categories";
import { DISTRICT_OPTIONS, nearestDistrict } from "./districts";
import Faq from "./Faq";
import PartnerAd from "./PartnerAd";
import { supabase } from "./supabaseClient";
import Weather from "./Weather";

const ANGREN_CENTER = [41.015, 70.14];
const ACTIVE_STATUSES = ["unconfirmed", "confirmed"];
const REFRESH_INTERVAL_MS = 30_000;
const BOT_URL = "https://t.me/angrensignal_bot";
const EXPIRE_HOURS = 3;
const TIMELINE_WINDOW_HOURS = 24;

function buildIcon(category, status, source) {
  const info = CATEGORIES[category] ?? CATEGORIES.other;
  let backgroundColor = status === "confirmed" ? "#e74c3c" : "#95a5a6";
  if (source === "channel") backgroundColor = "#8e44ad";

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

function statusAt(report, atDate) {
  const created = new Date(report.created_at);
  if (created > atDate) return null;

  const resolvedAt = report.resolved_at ? new Date(report.resolved_at) : null;
  if (resolvedAt && resolvedAt <= atDate) return null;

  const ageHours = (atDate - created) / 36e5;
  if (ageHours >= EXPIRE_HOURS) return null;

  const confirmedAt = report.confirmed_at ? new Date(report.confirmed_at) : null;
  return confirmedAt && confirmedAt <= atDate ? "confirmed" : "unconfirmed";
}

export default function App() {
  const [reports, setReports] = useState([]);
  const [category, setCategory] = useState("all");
  const [district, setDistrict] = useState("all");
  const [lastUpdated, setLastUpdated] = useState(null);
  const [faqOpen, setFaqOpen] = useState(false);
  const [timelineOpen, setTimelineOpen] = useState(false);
  const [timelineReports, setTimelineReports] = useState([]);
  const [scrubHours, setScrubHours] = useState(0);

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

  useEffect(() => {
    if (!timelineOpen) return;
    async function loadTimeline() {
      const since = new Date();
      since.setHours(since.getHours() - TIMELINE_WINDOW_HOURS);
      const { data, error } = await supabase
        .from("reports")
        .select("*")
        .gte("created_at", since.toISOString())
        .order("created_at", { ascending: false });
      if (!error) setTimelineReports(data ?? []);
    }
    loadTimeline();
  }, [timelineOpen]);

  const scrubTime = useMemo(() => {
    const t = new Date();
    t.setMinutes(t.getMinutes() - scrubHours * 60);
    return t;
  }, [scrubHours]);

  const timelineVisible = useMemo(() => {
    if (!timelineOpen) return [];
    return timelineReports
      .map((r) => ({ ...r, status: statusAt(r, scrubTime) }))
      .filter((r) => r.status !== null);
  }, [timelineOpen, timelineReports, scrubTime]);

  const applyFilters = (list) =>
    list.filter((r) => {
      if (category !== "all" && r.category !== category) return false;
      if (district !== "all" && nearestDistrict(r.latitude, r.longitude) !== district) {
        return false;
      }
      return true;
    });

  const filteredReports = useMemo(() => {
    const source = timelineOpen ? timelineVisible : reports;
    return applyFilters(source);
  }, [timelineOpen, timelineVisible, reports, category, district]);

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
          <a className="info-card-faq" href="/dashboard">
            Статистика
          </a>
          <a className="info-card-faq" href="/announcements">
            Объявления
          </a>
          <button
            className="info-card-faq"
            onClick={() => {
              setScrubHours(0);
              setTimelineOpen((v) => !v);
            }}
          >
            {timelineOpen ? "Закрыть таймлайн" : "Таймлайн"}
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
        <select value={district} onChange={(e) => setDistrict(e.target.value)}>
          {DISTRICT_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
      </div>

      {!timelineOpen && (
        <a
          className="report-button"
          href={`${BOT_URL}?start=report`}
          target="_blank"
          rel="noreferrer"
        >
          ⚠️ Сообщить о проблеме
        </a>
      )}

      {timelineOpen && (
        <div className="timeline-bar">
          <div className="timeline-label">
            {scrubHours === 0 ? "Сейчас (live)" : `${formatClock(scrubTime)} · ${scrubHours} ч назад`}
          </div>
          <input
            type="range"
            min={0}
            max={TIMELINE_WINDOW_HOURS}
            step={0.5}
            value={scrubHours}
            onChange={(e) => setScrubHours(Number(e.target.value))}
            className="timeline-slider"
          />
          <div className="timeline-scale">
            <span>-{TIMELINE_WINDOW_HOURS} ч</span>
            <span>сейчас</span>
          </div>
        </div>
      )}

      <Weather />
      <PartnerAd />

      <div className="legend">
        <div className="legend-item">
          <span className="legend-dot" style={{ background: "#e74c3c" }} />
          Подтверждено соседями
        </div>
        <div className="legend-item">
          <span className="legend-dot" style={{ background: "#95a5a6" }} />
          Не подтверждено
        </div>
        <div className="legend-item">
          <span className="legend-dot" style={{ background: "#8e44ad" }} />
          Из паблика/канала ЖКХ
        </div>
      </div>

      {faqOpen && <Faq onClose={() => setFaqOpen(false)} />}

      <MapContainer
        center={ANGREN_CENTER}
        zoom={13}
        zoomControl={false}
        style={{ height: "100%", width: "100%" }}
      >
        <ZoomControl position="bottomright" />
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
              icon={buildIcon(report.category, report.status, report.source)}
            >
              <Popup>
                <div className="popup-content">
                  <div>
                    <b>
                      {info.emoji} {info.label}
                    </b>
                  </div>
                  <div>Сообщено: {formatTime(report.created_at)}</div>
                  {report.source === "channel" ? (
                    <div className="popup-status-channel">Из паблика/канала ЖКХ</div>
                  ) : (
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
                  )}
                </div>
              </Popup>
            </Marker>
          );
        })}
      </MapContainer>
    </div>
  );
}

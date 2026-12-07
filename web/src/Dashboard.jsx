import { useEffect, useMemo, useState } from "react";

import { CATEGORIES } from "./categories";
import { DISTRICT_OPTIONS, nearestDistrict } from "./districts";
import { supabase } from "./supabaseClient";

const ACTIVE_STATUSES = ["unconfirmed", "confirmed"];
const PERIODS = [
  { value: "week", label: "Неделя", days: 7 },
  { value: "month", label: "Месяц", days: 30 },
  { value: "quarter", label: "Квартал", days: 90 },
];
const DAY_LABELS = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"];
const HOUR_BUCKETS = [0, 6, 12, 18];

function formatDuration(minutes) {
  if (minutes == null) return "—";
  if (minutes < 60) return `${Math.round(minutes)} мин`;
  const hours = Math.floor(minutes / 60);
  const rest = Math.round(minutes % 60);
  return rest ? `${hours} ч ${rest} мин` : `${hours} ч`;
}

function median(values) {
  if (values.length === 0) return null;
  const sorted = [...values].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
}

// Mon=0..Sun=6, matching DAY_LABELS
function dayIndex(date) {
  const jsDay = date.getDay(); // Sun=0..Sat=6
  return (jsDay + 6) % 7;
}

export default function Dashboard({ onClose, page = false }) {
  const [period, setPeriod] = useState("week");
  const [district, setDistrict] = useState("all");
  const [allReports, setAllReports] = useState([]);
  const [activeNow, setActiveNow] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      setLoading(true);
      const since = new Date();
      since.setDate(since.getDate() - 90); // fetch widest period once, filter client-side

      const [periodRes, activeRes] = await Promise.all([
        supabase
          .from("reports")
          .select("category,status,created_at,resolved_at,latitude,longitude")
          .gte("created_at", since.toISOString()),
        supabase.from("reports").select("id", { count: "exact", head: true }).in(
          "status",
          ACTIVE_STATUSES,
        ),
      ]);

      if (cancelled) return;

      if (!periodRes.error) setAllReports(periodRes.data ?? []);
      if (!activeRes.error) setActiveNow(activeRes.count ?? 0);
      setLoading(false);
    }

    load();
    return () => {
      cancelled = true;
    };
  }, []);

  const periodDays = PERIODS.find((p) => p.value === period).days;

  const reportsInPeriod = useMemo(() => {
    const cutoff = Date.now() - periodDays * 24 * 60 * 60 * 1000;
    return allReports.filter((r) => {
      if (new Date(r.created_at).getTime() < cutoff) return false;
      if (district !== "all" && nearestDistrict(r.latitude, r.longitude) !== district) {
        return false;
      }
      return true;
    });
  }, [allReports, periodDays, district]);

  const typicalDurationMinutes = useMemo(() => {
    const durations = reportsInPeriod
      .filter((r) => r.resolved_at)
      .map(
        (r) =>
          (new Date(r.resolved_at).getTime() - new Date(r.created_at).getTime()) /
          60000,
      )
      .filter((m) => m > 0);
    return median(durations);
  }, [reportsInPeriod]);

  const categoryStats = useMemo(() => {
    const byCategory = {};
    for (const r of reportsInPeriod) {
      byCategory[r.category] ??= { count: 0, durations: [] };
      byCategory[r.category].count += 1;
      if (r.resolved_at) {
        const mins =
          (new Date(r.resolved_at).getTime() - new Date(r.created_at).getTime()) /
          60000;
        if (mins > 0) byCategory[r.category].durations.push(mins);
      }
    }
    return Object.entries(byCategory)
      .map(([category, { count, durations }]) => ({
        category,
        count,
        typical: median(durations),
      }))
      .sort((a, b) => b.count - a.count);
  }, [reportsInPeriod]);

  const heatmap = useMemo(() => {
    const grid = Array.from({ length: 7 }, () => Array(24).fill(0));
    for (const r of reportsInPeriod) {
      const d = new Date(r.created_at);
      grid[dayIndex(d)][d.getHours()] += 1;
    }
    const max = Math.max(1, ...grid.flat());
    return { grid, max };
  }, [reportsInPeriod]);

  const content = (
    <>
      <div className="faq-header">
        <h2>Статистика</h2>
        {page ? (
          <a className="faq-close" href="/" aria-label="Назад к карте">
            ← Карта
          </a>
        ) : (
          <button className="faq-close" onClick={onClose} aria-label="Закрыть">
            ✕
          </button>
        )}
      </div>

      {loading ? (
          <p>Загрузка…</p>
        ) : (
          <>
            <div className="dash-top-stats">
              <div className="dash-stat">
                <div className="dash-stat-value">{activeNow}</div>
                <div className="dash-stat-label">активных сейчас</div>
              </div>
              <div className="dash-stat">
                <div className="dash-stat-value">{reportsInPeriod.length}</div>
                <div className="dash-stat-label">случаев за период</div>
              </div>
              <div className="dash-stat">
                <div className="dash-stat-value">
                  {formatDuration(typicalDurationMinutes)}
                </div>
                <div className="dash-stat-label">обычно длится</div>
              </div>
            </div>

            <div className="dash-period-switch">
              {PERIODS.map((p) => (
                <button
                  key={p.value}
                  className={p.value === period ? "active" : ""}
                  onClick={() => setPeriod(p.value)}
                >
                  {p.label}
                </button>
              ))}
            </div>

            <div className="dash-district-filter">
              <label htmlFor="dash-district">Район:</label>
              <select
                id="dash-district"
                value={district}
                onChange={(e) => setDistrict(e.target.value)}
              >
                {DISTRICT_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>

            <h3 className="dash-section-title">Когда сообщают чаще</h3>
            <div className="dash-heatmap">
              <div className="dash-heatmap-hours">
                {HOUR_BUCKETS.map((h) => (
                  <span key={h}>{String(h).padStart(2, "0")}</span>
                ))}
              </div>
              {heatmap.grid.map((row, i) => (
                <div className="dash-heatmap-row" key={DAY_LABELS[i]}>
                  <span className="dash-heatmap-day">{DAY_LABELS[i]}</span>
                  <div className="dash-heatmap-cells">
                    {row.map((count, h) => (
                      <div
                        key={h}
                        className="dash-heatmap-cell"
                        title={`${DAY_LABELS[i]} ${h}:00 — ${count}`}
                        style={{
                          opacity: count === 0 ? 0.08 : 0.25 + 0.75 * (count / heatmap.max),
                        }}
                      />
                    ))}
                  </div>
                </div>
              ))}
            </div>

            <h3 className="dash-section-title">По категориям</h3>
            <table className="dash-table">
              <thead>
                <tr>
                  <th>Категория</th>
                  <th>Случаев</th>
                  <th>Обычно длится</th>
                </tr>
              </thead>
              <tbody>
                {categoryStats.map((row) => {
                  const info = CATEGORIES[row.category] ?? CATEGORIES.other;
                  return (
                    <tr key={row.category}>
                      <td>
                        {info.emoji} {info.label}
                      </td>
                      <td>{row.count}</td>
                      <td>{formatDuration(row.typical)}</td>
                    </tr>
                  );
                })}
                {categoryStats.length === 0 && (
                  <tr>
                    <td colSpan={3}>Нет данных за этот период</td>
                  </tr>
                )}
              </tbody>
            </table>
          </>
        )}
    </>
  );

  if (page) {
    return <div className="dashboard-page">{content}</div>;
  }

  return (
    <div className="faq-overlay" onClick={onClose}>
      <div className="faq-modal dashboard-modal" onClick={(e) => e.stopPropagation()}>
        {content}
      </div>
    </div>
  );
}

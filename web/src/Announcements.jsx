import { useEffect, useState } from "react";

import { supabase } from "./supabaseClient";

function formatTime(iso) {
  return new Date(iso).toLocaleString("ru-RU", {
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export default function Announcements() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      const { data, error } = await supabase
        .from("announcements")
        .select("*")
        .order("posted_at", { ascending: false })
        .limit(50);
      if (!error) setItems(data ?? []);
      setLoading(false);
    }
    load();
  }, []);

  return (
    <div className="announcements-page">
      <div className="faq-header">
        <h2>Официальные объявления</h2>
        <a className="faq-close" href="/" aria-label="Назад к карте">
          ← Карта
        </a>
      </div>
      <p className="announcements-intro">
        Посты из официальных каналов и групп коммунальных служб Ангрена — без
        привязки к карте, в исходном виде.
      </p>

      {loading && <div className="announcements-empty">Загрузка…</div>}
      {!loading && items.length === 0 && (
        <div className="announcements-empty">Пока нет объявлений.</div>
      )}

      <div className="announcements-list">
        {items.map((item) => (
          <div key={item.id} className="announcement-item">
            <div className="announcement-meta">
              <span className="announcement-source">{item.source_label}</span>
              <span className="announcement-time">{formatTime(item.posted_at)}</span>
            </div>
            {item.text_uz && (
              <div className="announcement-text announcement-text-uz">{item.text_uz}</div>
            )}
            <div className="announcement-text announcement-text-ru">{item.text}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

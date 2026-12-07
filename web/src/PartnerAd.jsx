import { useEffect, useState } from "react";

import { PARTNER_AD } from "./ads";

const SESSION_KEY = "angrensignal_ad_shown";

export default function PartnerAd() {
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    if (!PARTNER_AD) return;
    if (sessionStorage.getItem(SESSION_KEY)) return;
    sessionStorage.setItem(SESSION_KEY, "1");
    setVisible(true);
  }, []);

  if (!visible) return null;

  return (
    <div className="partner-ad">
      <button
        className="partner-ad-close"
        onClick={() => setVisible(false)}
        aria-label="Закрыть"
      >
        ✕
      </button>
      <a className="partner-ad-link" href={PARTNER_AD.url} target="_blank" rel="noreferrer">
        {PARTNER_AD.text}
      </a>
    </div>
  );
}

"use client";
import { useState } from "react";
import { Icon } from "@/components/ui";
import { LANGS } from "@/lib/i18n";
import { useI18n } from "@/components/Shell";

/** The globe icon is used only for choosing the language. */
export default function LangMenu() {
  const { lang, setLang, t } = useI18n();
  const [open, setOpen] = useState(false);
  return (
    <div className="lang">
      <button className="lang-btn" aria-label={t("language")} aria-haspopup="menu" aria-expanded={open} title={t("language")} onClick={() => setOpen(!open)}>
        <Icon name="globe" size={20} />
      </button>
      {open && (
        <>
          <div className="lang-scrim" onClick={() => setOpen(false)} />
          <div className="lang-pop" role="menu">
            {LANGS.map((l) => (
              <button key={l.code} role="menuitemradio" aria-checked={lang === l.code} className={lang === l.code ? "on" : ""}
                onClick={() => { setLang(l.code); setOpen(false); }}>
                <span>{l.native}</span>{lang === l.code && <span aria-hidden>✓</span>}
              </button>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

"use client";
import { useState } from "react";
import { Icon } from "@/components/ui";
import { LANGS, Lang } from "@/lib/i18n";
import { useI18n } from "@/components/Shell";

/** Presentational globe menu, usable before sign-in (the login page) as well as inside the app shell. */
export function LangMenuView({ lang, onChange, label }: { lang: Lang; onChange: (l: Lang) => void; label: string }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="lang">
      <button type="button" className="lang-btn" aria-label={label} aria-haspopup="menu" aria-expanded={open} title={label} onClick={() => setOpen(!open)}>
        <Icon name="globe" size={20} />
      </button>
      {open && (
        <>
          <div className="lang-scrim" onClick={() => setOpen(false)} />
          <div className="lang-pop" role="menu">
            {LANGS.map((l) => (
              <button type="button" key={l.code} role="menuitemradio" aria-checked={lang === l.code} className={lang === l.code ? "on" : ""}
                onClick={() => { onChange(l.code); setOpen(false); }}>
                <span>{l.native}</span>{lang === l.code && <Icon name="check" size={16} />}
              </button>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

/** The globe icon is used only for choosing the language. */
export default function LangMenu() {
  const { lang, setLang, t } = useI18n();
  return <LangMenuView lang={lang} onChange={setLang} label={t("language")} />;
}

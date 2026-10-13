"use client";
import { LANGS } from "@/lib/i18n";
import { useI18n } from "@/components/Shell";

/** Compact language chooser (Sinhala / Tamil / English) shown on the learner and teacher home pages. */
export default function LangCard() {
  const { lang, setLang, t } = useI18n();
  return (
    <div className="card row between" style={{ padding: "12px 18px", gap: 12 }}>
      <div style={{ minWidth: 0 }}>
        <strong style={{ fontSize: ".92rem" }}>{t("langCardTitle")}</strong>
        <div className="muted" style={{ fontSize: ".78rem" }}>{t("langCardSub")}</div>
      </div>
      <div className="lang-cards" role="radiogroup" aria-label={t("language")}>
        {LANGS.map((l) => (
          <label key={l.code} className="lang-card">
            <input type="radio" name="lang" checked={lang === l.code} onChange={() => setLang(l.code)} />
            {l.native}
          </label>
        ))}
      </div>
    </div>
  );
}

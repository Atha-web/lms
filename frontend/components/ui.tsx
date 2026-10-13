import type { ReactNode } from "react";
import type { TKey } from "@/lib/i18n";

const PATHS: Record<string, ReactNode> = {
  home: <path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z" />,
  book: <path d="M2 4h7a3 3 0 0 1 3 3v14a2 2 0 0 0-2-2H2z M22 4h-7a3 3 0 0 0-3 3v14a2 2 0 0 1 2-2h8z" />,
  target: <><circle cx="12" cy="12" r="9" /><circle cx="12" cy="12" r="5" /><circle cx="12" cy="12" r="1" /></>,
  chart: <path d="M3 3v18h18 M7 15l4-4 3 3 6-7" />,
  file: <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z M14 2v6h6 M8 13h8 M8 17h6" />,
  calc: <><rect x="5" y="2" width="14" height="20" rx="2" /><path d="M8 6h8 M8 11h.01 M12 11h.01 M16 11h.01 M8 15h.01 M12 15h.01 M16 15h.01" /></>,
  cards: <><rect x="3" y="7" width="14" height="14" rx="2" /><path d="M7 7V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2h-2" /></>,
  chat: <path d="M21 12a8 8 0 0 1-11.6 7.1L3 21l1.9-5.4A8 8 0 1 1 21 12z" />,
  users: <><circle cx="9" cy="8" r="3.5" /><path d="M2.5 20a6.5 6.5 0 0 1 13 0 M16 4.5a3.5 3.5 0 0 1 0 7 M18 14a6.5 6.5 0 0 1 3.5 6" /></>,
  menu: <path d="M4 7h16 M4 12h16 M4 17h16" />,
  logout: <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4 M16 17l5-5-5-5 M21 12H9" />,
  globe: <><circle cx="12" cy="12" r="9" /><path d="M3 12h18 M12 3a14 14 0 0 1 0 18 M12 3a14 14 0 0 0 0 18" /></>,
  forum: <path d="M21 15a2 2 0 0 1-2 2H8l-5 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z M8 9h8 M8 13h5" />,
  send: <path d="M22 2 11 13 M22 2l-7 20-4-9-9-4z" />,
};

export function Icon({ name, size = 20 }: { name: string; size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      {PATHS[name]}
    </svg>
  );
}

export function Avatar({ name, small }: { name: string; small?: boolean }) {
  const initials = name.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0]?.toUpperCase()).join("") || "?";
  return <span className={`avatar${small ? " sm" : ""}`} aria-hidden>{initials}</span>;
}

export function Progress({ pct, sun }: { pct: number; sun?: boolean }) {
  const v = Math.max(0, Math.min(100, pct));
  return <div className={`bar${sun ? " sun" : ""}`} role="progressbar" aria-valuenow={Math.round(v)} aria-valuemin={0} aria-valuemax={100}><i style={{ width: `${v}%` }} /></div>;
}

export function PageHead({ title, children, eyebrow }: { title: string; children?: ReactNode; eyebrow?: string }) {
  return <div className="page-head">{eyebrow && <div className="eyebrow">{eyebrow}</div>}<h1>{title}</h1>{children && <p>{children}</p>}</div>;
}

export function Empty({ emoji, children }: { emoji: string; children: ReactNode }) {
  return <div className="empty"><span className="big">{emoji}</span>{children}</div>;
}

/** Friendly colour + emoji per subject, used on cards across the app. */
export const SUBJECT: Record<string, { name: string; emoji: string; tint: string; chip: string }> = {
  accounting: { name: "Accounting", emoji: "🧾", tint: "tint-brand", chip: "brand" },
  economics: { name: "Economics", emoji: "📈", tint: "tint-sky", chip: "sky" },
  "business-studies": { name: "Business Studies", emoji: "🏪", tint: "tint-coral", chip: "coral" },
  "ol-business-accounting": { name: "O/L Business & Accounting", emoji: "🌱", tint: "tint-lilac", chip: "lilac" },
};
const SUBJECT_KEY: Record<string, TKey> = { accounting: "sAccounting", economics: "sEconomics", "business-studies": "sBusiness", "ol-business-accounting": "sOl" };
/** Subject name in the learner's language (falls back to the slug for unknown subjects). */
export const subjectName = (slug: string, t: (k: TKey) => string) => (SUBJECT_KEY[slug] ? t(SUBJECT_KEY[slug]) : slug);
export const subjectOf = (slug: string) => SUBJECT[slug] ?? { name: slug, emoji: "📘", tint: "", chip: "" };

export function greetingKey(d = new Date()): "goodMorning" | "goodAfternoon" | "goodEvening" {
  const h = d.getHours();
  return h < 12 ? "goodMorning" : h < 17 ? "goodAfternoon" : "goodEvening";
}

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
  alert: <path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z M12 9v4 M12 17h.01" />,
  check: <path d="M20 6 9 17l-5-5" />,
  checkc: <><circle cx="12" cy="12" r="9" /><path d="m8 12 3 3 5-6" /></>,
  x: <path d="M18 6 6 18 M6 6l12 12" />,
  bulb: <path d="M9 18h6 M10 21h4 M12 3a6 6 0 0 0-4 10.500c.8.800 1 1.500 1 2.500h6c0-1 .2-1.700 1-2.500A6 6 0 0 0 12 3z" />,
  award: <><circle cx="12" cy="9" r="6" /><path d="m8.500 14.500-1.500 7.500 5-3 5 3-1.500-7.500" /></>,
  flame: <path d="M12 22c4 0 7-2.800 7-7 0-3-2-5-3-7-1 1.500-2 2-3 2 0-3-1-6-3-8-1 4-5 6-5 12 0 4.200 3 8 7 8z" />,
  layers: <path d="M12 2 2 7l10 5 10-5z M2 17l10 5 10-5 M2 12l10 5 10-5" />,
  school: <path d="M3 21h18 M5 21V8l7-5 7 5v13 M9 21v-6h6v6 M12 11h.01" />,
  cap: <path d="M22 9 12 4 2 9l10 5z M6 11v5c0 1.500 2.700 3 6 3s6-1.500 6-3v-5 M22 9v6" />,
  trophy: <path d="M8 21h8 M12 17v4 M7 4h10v5a5 5 0 0 1-10 0z M7 6H4v1a3 3 0 0 0 3 3 M17 6h3v1a3 3 0 0 1-3 3" />,
  star: <path d="m12 2.500 2.900 6 6.600.9-4.800 4.600 1.200 6.500L12 17.400l-5.900 3.100 1.200-6.500L2.500 9.400l6.600-.9z" />,
  leaf: <path d="M11 20A7 7 0 0 1 9.800 6.100C15.500 5 17 4.500 19 2c1 2 2 4.200 2 8 0 5.500-4.800 10-10 10z M2 21c0-3 1.800-5.500 5-7" />,
  store: <path d="M3 9l1.500-5h15L21 9 M3 9v11h18V9 M3 9a3 3 0 0 0 6 0 3 3 0 0 0 6 0 3 3 0 0 0 6 0 M9 20v-6h6v6" />,
  trend: <path d="M3 17l6-6 4 4 8-8 M15 7h6v6" />,
  receipt: <path d="M5 2v20l2.500-1.500L10 22l2-1.500L14 22l2.500-1.500L19 22V2l-2.500 1.500L14 2l-2 1.500L10 2 7.500 3.500z M9 8h6 M9 12h6 M9 16h4" />,
  wrench: <path d="M14.700 6.300a1 1 0 0 0 0 1.400l1.600 1.600a1 1 0 0 0 1.400 0l3.800-3.800a6 6 0 0 1-7.900 7.900l-6.900 6.900a2.100 2.100 0 0 1-3-3l6.900-6.900a6 6 0 0 1 7.900-7.900z" />,
  inbox: <path d="M22 12h-6l-2 3h-4l-2-3H2 M5.500 5.100 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.500-6.900A2 2 0 0 0 16.700 4H7.300a2 2 0 0 0-1.800 1.100z" />,
  search: <><circle cx="11" cy="11" r="7" /><path d="m21 21-4.300-4.300" /></>,
  sparkles: <path d="M12 3l1.900 5.100L19 10l-5.100 1.900L12 17l-1.900-5.100L5 10l5.100-1.900z M19 3v4 M21 5h-4" />,
  flask: <path d="M9 3h6 M10 3v6L4.500 19a2 2 0 0 0 1.800 3h11.400a2 2 0 0 0 1.800-3L14 9V3 M7 15h10" />,
  bot: <><rect x="4" y="8" width="16" height="12" rx="2" /><path d="M12 8V4 M9 13h.01 M15 13h.01 M2 14v2 M22 14v2" /></>,
  clock: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>,
  note: <path d="M4 3h12l4 4v14H4z M16 3v4h4 M8 11h8 M8 15h8 M8 19h5" />,
  pin: <path d="M12 17v5 M8 3h8l-1 7 3 3H6l3-3z" />,
  trash: <path d="M4 7h16 M9 7V4h6v3 M6 7l1 13h10l1-13 M10 11v5 M14 11v5" />,
  plus: <path d="M12 5v14 M5 12h14" />,
  user: <><circle cx="12" cy="8" r="4" /><path d="M4 21a8 8 0 0 1 16 0" /></>,
};

export function Icon({ name, size = 17 }: { name: string; size?: number }) {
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

export function Empty({ icon, children }: { icon: string; children: ReactNode }) {
  return <div className="empty"><span className="big"><Icon name={icon} size={30} /></span>{children}</div>;
}

/** Colour + icon per subject, used on cards across the app. */
export const SUBJECT: Record<string, { name: string; icon: string; tint: string; chip: string }> = {
  accounting: { name: "Accounting", icon: "receipt", tint: "tint-brand", chip: "brand" },
  economics: { name: "Economics", icon: "trend", tint: "tint-sky", chip: "sky" },
  "business-studies": { name: "Business Studies", icon: "store", tint: "tint-coral", chip: "coral" },
  "ol-business-accounting": { name: "O/L Business & Accounting", icon: "leaf", tint: "tint-lilac", chip: "lilac" },
};
const SUBJECT_KEY: Record<string, TKey> = { accounting: "sAccounting", economics: "sEconomics", "business-studies": "sBusiness", "ol-business-accounting": "sOl" };
/** Subject name in the learner's language (falls back to the slug for unknown subjects). */
export const subjectName = (slug: string, t: (k: TKey) => string) => (SUBJECT_KEY[slug] ? t(SUBJECT_KEY[slug]) : slug);
export const subjectOf = (slug: string) => SUBJECT[slug] ?? { name: slug, icon: "book", tint: "", chip: "" };

export function greetingKey(d = new Date()): "goodMorning" | "goodAfternoon" | "goodEvening" {
  const h = d.getHours();
  return h < 12 ? "goodMorning" : h < 17 ? "goodAfternoon" : "goodEvening";
}

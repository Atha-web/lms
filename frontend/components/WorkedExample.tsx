"use client";
import { useState, type ReactNode } from "react";
import { useI18n } from "@/components/Shell";
import { Icon } from "@/components/ui";
import RichText from "@/components/RichText";
import { setExampleView, useExampleView } from "@/lib/useExampleView";

/** "Step 1:" in English, Sinhala or Tamil. */
const STEP = /^(?:(?:Step|Part|පියවර|කොටස|படி|நிலை|கட்டம்)\s*(\d+)\s*[:.)\-–]|(\d+)[.)])\s*/i;
const AMOUNT = /(?:Rs\.?\s*|රු\.?\s*)?\d[\d,]*(?:\.\d+)?\s*%?/g;
const DR = /\b(?:Dr\.?|Debit)\s+([^;,\d]+?)\s+(?:Rs\.?\s*)?(\d[\d,]*(?:\.\d+)?)/g;
const CR = /\b(?:Cr\.?|Credit)\s+([^;,\d]+?)\s+(?:Rs\.?\s*)?(\d[\d,]*(?:\.\d+)?)/g;

const toNumber = (s: string) => parseFloat(s.replace(/^[^\d]+/, "").replace(/,/g, ""));
/** Money, percentages and larger figures are highlighted; small plain numbers (dates, counts) are left alone. */
const isAmount = (s: string) => /Rs|රු|%|,|\./.test(s) || s.replace(/\D/g, "").length >= 3;

/** Highlights every figure; the first figure after the last "=" is the result. */
function figures(text: string): ReactNode[] {
  const eq = text.lastIndexOf("=");
  const out: ReactNode[] = [];
  let last = 0;
  let resultDone = false;
  for (const m of text.matchAll(AMOUNT)) {
    const i = m.index ?? 0;
    if (!isAmount(m[0])) continue;
    out.push(text.slice(last, i));
    const isResult = eq >= 0 && i > eq && !resultDone;
    if (isResult) resultDone = true;
    out.push(<b key={i} className={`lv-n${isResult ? " res" : ""}`}>{m[0].trim()}</b>);
    last = i + m[0].length;
  }
  out.push(text.slice(last));
  return out;
}

/** "label amount; label amount; ..." (three or more) becomes a bar chart. */
function parseBars(text: string): { title: string; items: { label: string; value: number }[] } | null {
  if (text.includes("=")) return null;
  const colon = text.indexOf(":");
  const title = colon > -1 && colon < 60 ? text.slice(0, colon).trim() : "";
  const body = title ? text.slice(colon + 1) : text;
  const parts = body.split(/;|(?<=\d)\.\s+(?=\S)/).map((s) => s.trim()).filter(Boolean);
  if (parts.length < 3 || parts.length > 10) return null;
  const items: { label: string; value: number }[] = [];
  for (const p of parts) {
    const nums = p.match(AMOUNT);
    if (!nums || nums.length !== 1) return null;
    const label = p.replace(AMOUNT, "").replace(/^[\s,.:\-–]+|[\s,.:\-–]+$/g, "").trim();
    const value = toNumber(nums[0]);
    if (!label || label.length > 45 || !(value > 0)) return null;
    items.push({ label, value });
  }
  return { title, items };
}

function journal(text: string): { dr: [string, string][]; cr: [string, string][] } | null {
  const dr = [...text.matchAll(DR)].map((m) => [m[1].trim(), m[2]] as [string, string]);
  const cr = [...text.matchAll(CR)].map((m) => [m[1].trim(), m[2]] as [string, string]);
  return dr.length && cr.length ? { dr, cr } : null;
}

type Kind = "scenario" | "step" | "result";
type Item = { kind: Kind; n: number; text: string };

function parse(rows: string[]): Item[] {
  let n = 0;
  return rows.filter((r) => r.trim()).map((raw, i, all) => {
    const m = raw.match(STEP);
    if (m) { n++; return { kind: "step" as Kind, n, text: raw.slice(m[0].length) }; }
    if (i === 0) return { kind: "scenario" as Kind, n: 0, text: raw };
    if (i === all.length - 1 && all.length >= 3) return { kind: "result" as Kind, n: 0, text: raw };
    n++;
    return { kind: "step" as Kind, n, text: raw };
  });
}

function Body({ text }: { text: string }) {
  const { t } = useI18n();
  const j = journal(text);
  const bars = j ? null : parseBars(text);
  if (j) {
    return (
      <div className="lv-journal">
        <div><small>{t("rvDr")}</small>{j.dr.map(([a, v], i) => <p key={i}>{a} <b className="lv-n">{v}</b></p>)}</div>
        <span aria-hidden>→</span>
        <div><small>{t("rvCr")}</small>{j.cr.map(([a, v], i) => <p key={i}>{a} <b className="lv-n">{v}</b></p>)}</div>
      </div>
    );
  }
  if (bars) {
    const max = Math.max(...bars.items.map((x) => x.value));
    return (
      <div>
        {bars.title && <p className="lv-bt">{bars.title}</p>}
        <div className="lv-bars">
          {bars.items.map((x, i) => (
            <div key={i} className="lv-bar">
              <span className="lv-bl">{x.label}</span>
              <span className="lv-track"><i style={{ width: `${Math.max(4, (100 * x.value) / max)}%` }} /></span>
              <b>{x.value.toLocaleString("en-US")}</b>
            </div>
          ))}
        </div>
      </div>
    );
  }
  return <p>{figures(text)}</p>;
}

function Flow({ rows }: { rows: string[] }) {
  const { t } = useI18n();
  const items = parse(rows);
  const [shown, setShown] = useState(Math.min(2, items.length));
  return (
    <div className="lv">
      <ol className="lv-flow">
        {items.slice(0, shown).map((it, i) => (
          <li key={i} className={`lv-${it.kind}`}>
            <span className="lv-badge" aria-hidden>
              {it.kind === "scenario" ? <Icon name="file" size={14} /> : it.kind === "result" ? <Icon name="check" size={14} /> : it.n}
            </span>
            <div className="lv-card">
              {it.kind !== "step" && <small>{it.kind === "scenario" ? t("lvScenario") : t("lvResult")}</small>}
              <Body text={it.text} />
            </div>
          </li>
        ))}
      </ol>
      <div className="row" style={{ marginTop: 8 }}>
        {shown < items.length ? (
          <>
            <button type="button" className="sm" onClick={() => setShown(shown + 1)}>{t("lvNext")} →</button>
            <button type="button" className="secondary sm" onClick={() => setShown(items.length)}>{t("lvAll")}</button>
          </>
        ) : items.length > 2 && <button type="button" className="secondary sm" onClick={() => setShown(2)}>{t("lvAgain")}</button>}
      </div>
    </div>
  );
}

/** A worked example in a lesson, as text or as a visual step-by-step flow. */
export default function WorkedExample({ rows }: { rows: string[] }) {
  const { t } = useI18n();
  const view = useExampleView();
  const hasTable = rows.some((r) => r.includes("|"));
  const mode = hasTable ? "text" : view;
  return (
    <div className="lb-ex">
      <div className="lb-ex-head">
        <strong>{t("lExample")}</strong>
        {!hasTable && (
          <div className="lv-toggle" role="group" aria-label={t("lExample")}>
            <button type="button" className={view === "text" ? "on" : ""} aria-pressed={view === "text"} onClick={() => setExampleView("text")}><Icon name="file" size={13} /> {t("lvText")}</button>
            <button type="button" className={view === "visual" ? "on" : ""} aria-pressed={view === "visual"} onClick={() => setExampleView("visual")}><Icon name="layers" size={13} /> {t("lvVisual")}</button>
          </div>
        )}
      </div>
      {mode === "visual"
        ? <Flow rows={rows} />
        : (hasTable ? <RichText text={rows.join("\n")} /> : rows.map((r, j) => (r.trim() ? <p key={j}>{r}</p> : null)))}
    </div>
  );
}

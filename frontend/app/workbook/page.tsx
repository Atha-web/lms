"use client";
import { useState } from "react";
import { api } from "@/lib/api";
import { useI18n } from "@/components/Shell";
import { Icon, PageHead } from "@/components/ui";

type Line = { account: string; debit: string; credit: string };
type Entry = { narration: string; lines: Line[] };
const blank = (): Entry => ({ narration: "", lines: [{ account: "", debit: "", credit: "" }, { account: "", debit: "", credit: "" }] });
const payload = (e: Entry) => ({ narration: e.narration, lines: e.lines.map((l) => ({ account: l.account, debit: Number(l.debit) || 0, credit: Number(l.credit) || 0 })) });

export default function Workbook() {
  const { t } = useI18n();
  const [entries, setEntries] = useState<Entry[]>([blank()]);
  const [checks, setChecks] = useState<Record<number, any>>({});
  const [ledger, setLedger] = useState<any>(null);
  const [tb, setTb] = useState<any>(null);
  const [err, setErr] = useState("");

  const upd = (ei: number, li: number, k: keyof Line, v: string) =>
    setEntries(entries.map((e, i) => i !== ei ? e : { ...e, lines: e.lines.map((l, j) => j === li ? { ...l, [k]: v } : l) }));

  async function check(i: number) { setChecks({ ...checks, [i]: await api("/workbook/journal/validate", { method: "POST", json: payload(entries[i]) }) }); }
  async function post() {
    setErr("");
    try {
      const body = { entries: entries.map(payload) };
      setLedger(await api("/workbook/ledger", { method: "POST", json: body }));
      setTb(await api("/workbook/trial-balance", { method: "POST", json: body }));
    } catch (e: any) { setErr(e.message); setLedger(null); setTb(null); }
  }

  return (
    <>
      <PageHead title={t("wTitle")} eyebrow={t("wEyebrow")}>{t("wSub")}</PageHead>
      {entries.map((e, ei) => (
        <div className="card" key={ei}>
          <div className="row" style={{ marginBottom: 12 }}>
            <span className="q-num">{ei + 1}</span>
            <input style={{ flex: 1, minWidth: 200 }} placeholder={t("wNarr")} aria-label={t("wNarr")} value={e.narration}
              onChange={(ev) => setEntries(entries.map((x, i) => i === ei ? { ...x, narration: ev.target.value } : x))} />
          </div>
          <div className="table-wrap"><table><thead><tr><th>{t("wAccount")}</th><th>{t("wDebit")}</th><th>{t("wCredit")}</th></tr></thead><tbody>
            {e.lines.map((l, li) => (
              <tr key={li}>
                <td><input style={{ width: "100%" }} aria-label={`${ei + 1}.${li + 1} ${t("wAccount")}`} value={l.account} placeholder={t("wAccountPh")} onChange={(ev) => upd(ei, li, "account", ev.target.value)} /></td>
                <td><input style={{ width: "100%" }} aria-label={`${ei + 1}.${li + 1} ${t("wDebit")}`} type="number" min="0" step="0.01" value={l.debit} onChange={(ev) => upd(ei, li, "debit", ev.target.value)} /></td>
                <td><input style={{ width: "100%" }} aria-label={`${ei + 1}.${li + 1} ${t("wCredit")}`} type="number" min="0" step="0.01" value={l.credit} onChange={(ev) => upd(ei, li, "credit", ev.target.value)} /></td>
              </tr>))}
          </tbody></table></div>
          <div className="row" style={{ marginTop: 12 }}>
            <button className="secondary sm" onClick={() => setEntries(entries.map((x, i) => i === ei ? { ...x, lines: [...x.lines, { account: "", debit: "", credit: "" }] } : x))}>{t("wAddLine")}</button>
            <button className="sm" onClick={() => check(ei)}>{t("wCheck")}</button>
          </div>
          {checks[ei] && (checks[ei].valid
            ? <div className="notice" style={{ marginTop: 12, background: "var(--ok-soft)" }}><span><Icon name="checkc" size={15} /></span><span>{t("wBalanced", { d: checks[ei].total_debit, c: checks[ei].total_credit })}</span></div>
            : <div className="notice err" style={{ marginTop: 12, flexDirection: "column" }}>
              {checks[ei].errors.map((m: string) => <div key={m}><Icon name="x" size={14} /> {m}</div>)}
              {checks[ei].hints.map((m: string) => <div key={m} style={{ color: "var(--fg)" }}><Icon name="bulb" size={14} /> {m}</div>)}
            </div>)}
        </div>
      ))}
      <div className="row">
        <button className="secondary" onClick={() => setEntries([...entries, blank()])}>{t("wAddEntry")}</button>
        <button onClick={post}>{t("wPost")}</button>
      </div>
      {err && <div className="notice err" role="alert" style={{ marginTop: 16 }}><Icon name="alert" size={15} /> {err}</div>}
      {ledger && (
        <div className="grid" style={{ marginTop: 20 }}>
          {Object.entries<any>(ledger).map(([acct, info]) => (
            <div className="card" key={acct}><strong>{acct}</strong>
              <table><tbody>{info.rows.map((r: any, i: number) => <tr key={i}><td>{r.debit !== "0.00" ? `Dr ${r.debit}` : `Cr ${r.credit}`}</td><td className="muted">{r.balance} {r.side}</td></tr>)}</tbody></table>
              <span className="chip brand" style={{ marginTop: 8 }}>{t("wBalance", { b: info.balance, s: info.side })}</span></div>
          ))}
        </div>
      )}
      {tb && (
        <div className="card">
          <h2>{t("wTb")}</h2>
          <div className="table-wrap"><table><thead><tr><th>{t("wAccount")}</th><th>{t("wDebit")}</th><th>{t("wCredit")}</th></tr></thead><tbody>
            {tb.rows.map((r: any) => <tr key={r.account}><td>{r.account}</td><td>{r.debit}</td><td>{r.credit}</td></tr>)}
            <tr><th>{t("wTotal")}</th><th>{tb.total_debit}</th><th>{tb.total_credit}</th></tr>
          </tbody></table></div>
          <div className={`notice ${tb.balanced ? "" : "err"}`} style={{ marginTop: 14, background: tb.balanced ? "var(--ok-soft)" : undefined }}>
            <span><Icon name={tb.balanced ? "checkc" : "search"} size={15} /></span><span>{tb.balanced ? t("wAgrees") : t("wDiff", { d: tb.difference })}</span>
          </div>
        </div>
      )}
    </>
  );
}

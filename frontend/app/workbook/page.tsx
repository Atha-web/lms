"use client";
import { useState } from "react";
import { api } from "@/lib/api";
import { PageHead } from "@/components/ui";

type Line = { account: string; debit: string; credit: string };
type Entry = { narration: string; lines: Line[] };
const blank = (): Entry => ({ narration: "", lines: [{ account: "", debit: "", credit: "" }, { account: "", debit: "", credit: "" }] });
const payload = (e: Entry) => ({ narration: e.narration, lines: e.lines.map((l) => ({ account: l.account, debit: Number(l.debit) || 0, credit: Number(l.credit) || 0 })) });

export default function Workbook() {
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
      <PageHead title="Accounting workbook" eyebrow="Learn by doing">
        Write journal entries, check that debits equal credits, then post them to the ledger and see your trial balance. The numbers are calculated exactly, so you can trust the result.
      </PageHead>
      {entries.map((e, ei) => (
        <div className="card" key={ei}>
          <div className="row" style={{ marginBottom: 12 }}>
            <span className="q-num">{ei + 1}</span>
            <input style={{ flex: 1, minWidth: 200 }} placeholder="What happened? (e.g. Bought goods for cash)" aria-label="Narration" value={e.narration}
              onChange={(ev) => setEntries(entries.map((x, i) => i === ei ? { ...x, narration: ev.target.value } : x))} />
          </div>
          <div className="table-wrap"><table><thead><tr><th>Account</th><th>Debit (Rs.)</th><th>Credit (Rs.)</th></tr></thead><tbody>
            {e.lines.map((l, li) => (
              <tr key={li}>
                <td><input style={{ width: "100%" }} value={l.account} placeholder="Account name" onChange={(ev) => upd(ei, li, "account", ev.target.value)} /></td>
                <td><input style={{ width: "100%" }} type="number" min="0" step="0.01" value={l.debit} onChange={(ev) => upd(ei, li, "debit", ev.target.value)} /></td>
                <td><input style={{ width: "100%" }} type="number" min="0" step="0.01" value={l.credit} onChange={(ev) => upd(ei, li, "credit", ev.target.value)} /></td>
              </tr>))}
          </tbody></table></div>
          <div className="row" style={{ marginTop: 12 }}>
            <button className="secondary sm" onClick={() => setEntries(entries.map((x, i) => i === ei ? { ...x, lines: [...x.lines, { account: "", debit: "", credit: "" }] } : x))}>+ Add a line</button>
            <button className="sm" onClick={() => check(ei)}>Check this entry</button>
          </div>
          {checks[ei] && (checks[ei].valid
            ? <div className="notice" style={{ marginTop: 12, background: "var(--ok-soft)" }}><span>✅</span><span>Balanced! {checks[ei].total_debit} Dr = {checks[ei].total_credit} Cr</span></div>
            : <div className="notice err" style={{ marginTop: 12, flexDirection: "column" }}>
              {checks[ei].errors.map((m: string) => <div key={m}>✗ {m}</div>)}
              {checks[ei].hints.map((m: string) => <div key={m} style={{ color: "var(--fg)" }}>💡 {m}</div>)}
            </div>)}
        </div>
      ))}
      <div className="row">
        <button className="secondary" onClick={() => setEntries([...entries, blank()])}>+ Another entry</button>
        <button onClick={post}>Post to ledger &amp; build trial balance</button>
      </div>
      {err && <div className="notice err" role="alert" style={{ marginTop: 16 }}>⚠️ {err}</div>}
      {ledger && (
        <div className="grid" style={{ marginTop: 20 }}>
          {Object.entries<any>(ledger).map(([acct, info]) => (
            <div className="card" key={acct}><strong>{acct}</strong>
              <table><tbody>{info.rows.map((r: any, i: number) => <tr key={i}><td>{r.debit !== "0.00" ? `Dr ${r.debit}` : `Cr ${r.credit}`}</td><td className="muted">{r.balance} {r.side}</td></tr>)}</tbody></table>
              <span className="chip brand" style={{ marginTop: 8 }}>Balance: {info.balance} {info.side}</span></div>
          ))}
        </div>
      )}
      {tb && (
        <div className="card">
          <h2>Trial balance</h2>
          <div className="table-wrap"><table><thead><tr><th>Account</th><th>Debit</th><th>Credit</th></tr></thead><tbody>
            {tb.rows.map((r: any) => <tr key={r.account}><td>{r.account}</td><td>{r.debit}</td><td>{r.credit}</td></tr>)}
            <tr><th>Total</th><th>{tb.total_debit}</th><th>{tb.total_credit}</th></tr>
          </tbody></table></div>
          <div className={`notice ${tb.balanced ? "" : "err"}`} style={{ marginTop: 14, background: tb.balanced ? "var(--ok-soft)" : undefined }}>
            <span>{tb.balanced ? "🎉" : "🔍"}</span><span>{tb.balanced ? "Your trial balance agrees. Well done!" : `Not quite: the difference is ${tb.difference}. Check your entries again.`}</span>
          </div>
        </div>
      )}
    </>
  );
}

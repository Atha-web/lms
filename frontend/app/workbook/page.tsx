"use client";
import { useState } from "react";
import { api } from "@/lib/api";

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
      <h1>Digital Accounting Workbook</h1>
      <p className="muted">Enter journal entries, check double entry, then post to the ledger and build a trial balance.</p>
      {entries.map((e, ei) => (
        <div className="card" key={ei}>
          <div className="row"><strong>Entry {ei + 1}</strong>
            <input placeholder="Narration" value={e.narration} onChange={(ev) => setEntries(entries.map((x, i) => i === ei ? { ...x, narration: ev.target.value } : x))} /></div>
          <table><thead><tr><th>Account</th><th>Debit</th><th>Credit</th></tr></thead><tbody>
            {e.lines.map((l, li) => (
              <tr key={li}>
                <td><input value={l.account} onChange={(ev) => upd(ei, li, "account", ev.target.value)} /></td>
                <td><input type="number" min="0" step="0.01" value={l.debit} onChange={(ev) => upd(ei, li, "debit", ev.target.value)} /></td>
                <td><input type="number" min="0" step="0.01" value={l.credit} onChange={(ev) => upd(ei, li, "credit", ev.target.value)} /></td>
              </tr>))}
          </tbody></table>
          <div className="row" style={{ marginTop: 8 }}>
            <button className="secondary" onClick={() => setEntries(entries.map((x, i) => i === ei ? { ...x, lines: [...x.lines, { account: "", debit: "", credit: "" }] } : x))}>+ Line</button>
            <button onClick={() => check(ei)}>Check entry</button>
          </div>
          {checks[ei] && (checks[ei].valid
            ? <p className="ok">✓ Balanced: {checks[ei].total_debit} Dr = {checks[ei].total_credit} Cr</p>
            : <div className="bad">{checks[ei].errors.map((m: string) => <div key={m}>✗ {m}</div>)}{checks[ei].hints.map((m: string) => <div key={m} className="muted">💡 {m}</div>)}</div>)}
        </div>
      ))}
      <div className="row">
        <button className="secondary" onClick={() => setEntries([...entries, blank()])}>+ Entry</button>
        <button onClick={post}>Post &amp; trial balance</button>
      </div>
      {err && <p className="bad">{err}</p>}
      {ledger && (
        <div className="grid" style={{ marginTop: 16 }}>
          {Object.entries<any>(ledger).map(([acct, info]) => (
            <div className="card" key={acct}><strong>{acct}</strong>
              <table><tbody>{info.rows.map((r: any, i: number) => <tr key={i}><td>{r.debit !== "0.00" ? `Dr ${r.debit}` : `Cr ${r.credit}`}</td><td className="muted">{r.balance} {r.side}</td></tr>)}</tbody></table>
              <small>Balance: {info.balance} {info.side}</small></div>
          ))}
        </div>
      )}
      {tb && (
        <div className="card">
          <h2>Trial balance</h2>
          <table><thead><tr><th>Account</th><th>Debit</th><th>Credit</th></tr></thead><tbody>
            {tb.rows.map((r: any) => <tr key={r.account}><td>{r.account}</td><td>{r.debit}</td><td>{r.credit}</td></tr>)}
            <tr><th>Total</th><th>{tb.total_debit}</th><th>{tb.total_credit}</th></tr>
          </tbody></table>
          <p className={tb.balanced ? "ok" : "bad"}>{tb.balanced ? "✓ Trial balance agrees" : `✗ Difference ${tb.difference}`}</p>
        </div>
      )}
    </>
  );
}

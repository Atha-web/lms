"use client";
import { useState } from "react";
import RichText from "@/components/RichText";
import { Icon } from "@/components/ui";
import { api } from "@/lib/api";
import { useI18n } from "@/components/Shell";

export type Q = { id: number; type: string; text: string; options?: string[]; marks: number; topic?: string };

export default function QuizRunner({ attemptId, questions, deadline, onDone }: {
  attemptId: number; questions: Q[]; deadline?: string | null; onDone: (result: any) => void;
}) {
  const { t } = useI18n();
  const [answers, setAnswers] = useState<Record<number, unknown>>({});
  const [busy, setBusy] = useState(false);
  const set = (id: number, v: unknown) => setAnswers((a) => ({ ...a, [id]: v }));
  const answered = Object.keys(answers).length;

  async function submit() {
    setBusy(true);
    try { onDone(await api(`/attempts/${attemptId}/submit`, { method: "POST", json: { answers } })); } finally { setBusy(false); }
  }

  return (
    <div className="card">
      <div className="row between">
        <span className="chip brand">{t("qAnswered", { n: answered, m: questions.length })}</span>
        {deadline && <span className="chip sun"><Icon name="clock" size={13} /> {t("qFinishBy", { time: new Date(deadline).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) })}</span>}
      </div>
      {questions.map((q, i) => (
        <div key={q.id} className="q">
          <div className="q-text"><span className="q-num">{i + 1}</span><span style={{ minWidth: 0, flex: 1 }}><RichText text={q.text} /> <small className="muted">({t(q.marks === 1 ? "qMark" : "qMarks", { n: q.marks })}){q.topic ? ` · ${q.topic}` : ""}</small></span></div>
          {q.type === "mcq" && q.options!.map((o, k) => (
            <label key={k} className="choice"><input type="radio" name={`q${q.id}`} onChange={() => set(q.id, k)} />{o}</label>
          ))}
          {q.type === "true_false" && [true, false].map((v) => (
            <label key={String(v)} className="choice"><input type="radio" name={`q${q.id}`} onChange={() => set(q.id, v)} />{v ? t("qTrue") : t("qFalse")}</label>
          ))}
          {q.type === "numeric" && <input type="number" step="any" placeholder={t("qType")} aria-label={`${i + 1}`} onChange={(e) => set(q.id, e.target.value)} />}
          {(q.type === "fill_blank" || q.type === "structured") && (
            <input style={{ width: "100%" }} placeholder={t("qType")} aria-label={`${i + 1}`} onChange={(e) => set(q.id, e.target.value)} />
          )}
        </div>
      ))}
      <button onClick={submit} disabled={busy} style={{ padding: "12px 28px" }}>{busy ? t("qChecking") : t("qCheck")}</button>
    </div>
  );
}

export function QuizResult({ result }: { result: any }) {
  const { t } = useI18n();
  const pct = Math.round(result.percentage);
  const msg = pct >= 80 ? t("qGreat") : pct >= 50 ? t("qGood") : t("qTry");
  return (
    <div className="card tint-brand">
      <div className="hero">
        <div className="score-ring" role="img" aria-label={`${pct}%`}>
          <svg viewBox="0 0 120 120" aria-hidden>
            <circle cx="60" cy="60" r="50" fill="none" stroke="var(--card)" strokeWidth="14" />
            <circle cx="60" cy="60" r="50" fill="none" stroke="var(--brand)" strokeWidth="14" strokeLinecap="round" pathLength="100"
              strokeDasharray={`${Math.max(0, Math.min(100, pct))} 100`} transform="rotate(-90 60 60)" />
          </svg>
          <span>{pct}%</span>
        </div>
        <div>
          <h2 style={{ marginBottom: 4 }}>{msg}</h2>
          <p style={{ margin: 0 }}>{t("qScored", { a: result.score, b: result.max_score })}</p>
          <div className="row" style={{ marginTop: 8 }}>
            <span className="chip sun">+{result.xp_awarded} XP</span>
            {result.late && <span className="chip bad">{t("qLate")}</span>}
          </div>
        </div>
      </div>
      <div className="stack" style={{ marginTop: 18 }}>
        {result.results.map((r: any, i: number) => (
          <div key={r.question_id} className={`notice ${r.correct ? "" : "err"}`} style={{ margin: 0, background: r.correct ? "var(--ok-soft)" : "var(--bad-soft)", color: "var(--fg)" }}>
            <span><Icon name={r.correct ? "checkc" : "bulb"} size={15} /></span>
            <span style={{ minWidth: 0, flex: 1 }}>
              <span className="res-q"><span className="q-num">{i + 1}</span><span style={{ minWidth: 0, flex: 1 }}><RichText text={r.question} /></span></span>
              <span className="res-meta">
                <span className={`chip ${r.correct ? "ok" : "bad"}`}>{t("rvYour")}: {r.your_answer ?? t("rvNone")}</span>
                {!r.correct && r.type !== "structured" && r.correct_answer && <span className="chip ok">{t("rvCorrect")}: {r.correct_answer}</span>}
                <span className="chip">{r.marks}/{r.max_marks}</span>
              </span>
              {r.review && !r.correct ? null : <span style={{ display: "block" }}>{r.feedback}</span>}
              {!r.correct && r.review && <Review rv={r.review} />}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

type Field = { label: string; answer: number; tol: number; abs?: boolean };
type EntryLine = { account: string; aliases: string[]; side: "Dr" | "Cr"; amount: number };
type Check =
  | { type: "fields"; fields: Field[] }
  | { type: "entry"; lines: EntryLine[] }
  | { type: "text"; groups: string[][] };
type Example = { title: string; problem: string; steps: string[]; answer: string; check: Check | null };
type ReviewData = { your_answer: string | null; correct_answer: string; why: string; how: string[]; example: Example | null };

/** For a wrong answer: what you answered, why it is wrong, how to work it out, and a similar example with other numbers. */
function Review({ rv }: { rv: ReviewData }) {
  const { t } = useI18n();
  return (
    <details className="review" open>
      <summary>{t("rvShow")}</summary>
      {rv.why && <><h4>{t("rvWhy")}</h4><p>{rv.why}</p></>}
      {rv.how.length > 0 && (<><h4>{t("rvHow")}</h4><ol>{rv.how.map((h, i) => <li key={i}>{h}</li>)}</ol></>)}
      {rv.example && <ExampleWorkspace ex={rv.example} />}
    </details>
  );
}

const num = (v: string) => { const x = parseFloat(v.replace(/[^0-9.\-]/g, "")); return Number.isNaN(x) ? null : x; };
const acct = (v: string) => v.toLowerCase().replace(/\(.*?\)|a\/c|account/g, "").replace(/[^a-z ]/g, "").replace(/\s+/g, " ").trim();
const hasWord = (text: string, k: string) => (k.length <= 3 ? new RegExp(`\\b${k}\\b`).test(text) : text.includes(k));
type Row = { account: string; dr: string; cr: string };

/** A similar example the learner can attempt in place: type the answer or journal entry, check it, or reveal it. */
function ExampleWorkspace({ ex }: { ex: Example }) {
  const { t } = useI18n();
  const chk = ex.check;
  const [vals, setVals] = useState<string[]>([]);
  const [text, setText] = useState("");
  const [rows, setRows] = useState<Row[]>([{ account: "", dr: "", cr: "" }, { account: "", dr: "", cr: "" }]);
  const [status, setStatus] = useState<"idle" | "right" | "wrong" | "unbalanced">("idle");
  const [bad, setBad] = useState<boolean[]>([]);
  const [shown, setShown] = useState(false);

  function check() {
    if (!chk) return;
    if (chk.type === "fields") {
      const wrong = chk.fields.map((f, i) => {
        const g = num(vals[i] ?? "");
        return g === null || Math.abs((f.abs ? Math.abs(g) : g) - f.answer) > f.tol;
      });
      setBad(wrong); setStatus(wrong.some(Boolean) ? "wrong" : "right");
    } else if (chk.type === "text") {
      const low = text.toLowerCase();
      setStatus(chk.groups.every((g) => g.some((k) => hasWord(low, k))) ? "right" : "wrong");
    } else {
      const used = rows.filter((r) => r.account.trim() || r.dr.trim() || r.cr.trim());
      const dr = used.reduce((a, r) => a + (num(r.dr) ?? 0), 0), cr = used.reduce((a, r) => a + (num(r.cr) ?? 0), 0);
      if (Math.abs(dr - cr) > 0.5) { setStatus("unbalanced"); return; }
      const ok = used.length === chk.lines.length && chk.lines.every((l) => used.some((r) => {
        const name = acct(r.account);
        const same = name === acct(l.account) || l.aliases.some((a) => acct(a) === name);
        const mine = num(l.side === "Dr" ? r.dr : r.cr), other = num(l.side === "Dr" ? r.cr : r.dr);
        return same && mine !== null && Math.abs(mine - l.amount) <= 0.5 && (other === null || other === 0);
      }));
      setStatus(ok ? "right" : "wrong");
    }
  }
  const open = shown || status === "right";
  const setRow = (i: number, k: keyof Row, v: string) => setRows(rows.map((r, j) => (j === i ? { ...r, [k]: v } : r)));

  return (
    <div className="rv-example">
      <h4>{t("rvExample")} · {ex.title}</h4>
      <div style={{ margin: "0 0 8px" }}><RichText text={ex.problem} /></div>
      {chk?.type === "fields" && (
        <div className="rv-work">
          {chk.fields.map((f, i) => (
            <label key={f.label} className={status === "wrong" && bad[i] ? "rv-bad" : status === "right" ? "rv-good" : ""}>
              {f.label}<input inputMode="decimal" value={vals[i] ?? ""} disabled={open} onChange={(e) => { const v = [...vals]; v[i] = e.target.value; setVals(v); setStatus("idle"); }} />
            </label>
          ))}
        </div>
      )}
      {chk?.type === "text" && (
        <textarea className="rv-text" rows={2} value={text} disabled={open} placeholder={t("rvYourWork")} aria-label={t("rvYourWork")} onChange={(e) => { setText(e.target.value); setStatus("idle"); }} />
      )}
      {chk?.type === "entry" && (
        <div className="rv-work">
          <table><thead><tr><th>{t("rvAccount")}</th><th>{t("rvDr")}</th><th>{t("rvCr")}</th></tr></thead><tbody>
            {rows.map((r, i) => (
              <tr key={i}>
                <td><input value={r.account} disabled={open} aria-label={`${t("rvAccount")} ${i + 1}`} onChange={(e) => { setRow(i, "account", e.target.value); setStatus("idle"); }} /></td>
                <td><input inputMode="decimal" value={r.dr} disabled={open} aria-label={`${t("rvDr")} ${i + 1}`} onChange={(e) => { setRow(i, "dr", e.target.value); setStatus("idle"); }} /></td>
                <td><input inputMode="decimal" value={r.cr} disabled={open} aria-label={`${t("rvCr")} ${i + 1}`} onChange={(e) => { setRow(i, "cr", e.target.value); setStatus("idle"); }} /></td>
              </tr>))}
          </tbody></table>
          {!open && <button type="button" className="secondary sm" onClick={() => setRows([...rows, { account: "", dr: "", cr: "" }])}>{t("rvAddLine")}</button>}
        </div>
      )}
      {status === "right" && <div className="rv-msg ok" role="status"><Icon name="checkc" size={15} /> {t("rvRight")}</div>}
      {status === "wrong" && <div className="rv-msg bad" role="status"><Icon name="alert" size={15} /> {t("rvWrong")}</div>}
      {status === "unbalanced" && <div className="rv-msg bad" role="status"><Icon name="alert" size={15} /> {t("rvUnbalanced")}</div>}
      {!open && (
        <div className="row" style={{ marginTop: 8 }}>
          {chk && <button type="button" className="sm" onClick={check}>{t("rvCheck")}</button>}
          <button type="button" className="secondary sm" onClick={() => setShown(true)}>{t("rvReveal")}</button>
        </div>
      )}
      {open && (
        <>
          <ol>{ex.steps.map((h, i) => <li key={i}>{h}</li>)}</ol>
          <p className="rv-answer"><Icon name="check" size={15} /> {t("rvAnswer")}: <strong>{ex.answer}</strong></p>
        </>
      )}
    </div>
  );
}

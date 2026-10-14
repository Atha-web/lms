"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useI18n } from "@/components/Shell";
import { Icon, PageHead } from "@/components/ui";
import RichText from "@/components/RichText";

type Entry = { kind: string; level: "OL" | "AL"; title: string; marks: number; parts: number; topic: string | null; band: string | null; likelihood: number | null };
type Cell = { i?: true; t?: string };
type Part = { label: string; title: string; instruction: string; columns: string[]; marks: number; rows: { label: string; cells: Cell[] }[] };
type Task = { kind: string; level: string; title: string; scenario: string; marks: number; parts: Part[] };
type Check = { parts: { cells: Record<string, boolean>; marks: number; max_marks: number }[]; score: number; max_score: number; all_correct: boolean };
type Solution = { parts: { values: Record<string, number>; working: string[] }[] };

export default function Tasks() {
  const { t, user } = useI18n();
  const [list, setList] = useState<Entry[] | null>(null);
  const [level, setLevel] = useState<"OL" | "AL">(user.grade === "OL" ? "OL" : "AL");
  const [seed, setSeed] = useState<number | null>(null);
  const [task, setTask] = useState<Task | null>(null);
  const [answers, setAnswers] = useState<Record<string, Record<string, string>>>({});
  const [result, setResult] = useState<Check | null>(null);
  const [sol, setSol] = useState<Solution | null>(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => { api("/tasks").then(setList).catch((e) => setErr(e.message)); }, []);

  async function open(kind: string, withSeed?: number) {
    setErr(""); setBusy(true);
    try {
      const r = await api("/tasks/new", { method: "POST", json: { kind, seed: withSeed ?? null } });
      setSeed(r.seed); setTask(r.task); setAnswers({}); setResult(null); setSol(null);
      window.scrollTo({ top: 0 });
    } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  }
  async function check() {
    if (!task || seed === null) return;
    setBusy(true);
    try { setResult(await api("/tasks/check", { method: "POST", json: { kind: task.kind, seed, answers } })); } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  }
  async function reveal() {
    if (!task || seed === null) return;
    try { setSol(await api("/tasks/reveal", { method: "POST", json: { kind: task.kind, seed } })); } catch (e: any) { setErr(e.message); }
  }
  const set = (p: number, key: string, v: string) => { setAnswers((a) => ({ ...a, [`p${p}`]: { ...a[`p${p}`], [key]: v } })); setResult(null); };

  if (task) {
    return (
      <>
        <button className="link" onClick={() => setTask(null)}>← {t("tkBack")}</button>
        <PageHead title={task.title} eyebrow={t("tkEyebrow")}>{t("tkMarks", { n: task.marks })}</PageHead>
        {err && <div className="notice err" role="alert"><Icon name="alert" size={15} /> {err}</div>}
        <div className="card"><RichText text={task.scenario} /></div>
        {task.parts.map((p, pi) => (
          <div className="card" key={p.label}>
            <h2 style={{ marginBottom: 2 }}>{p.label} {p.title} <small className="muted">({t("tkMarks", { n: p.marks })})</small></h2>
            <p className="muted" style={{ marginTop: 0 }}>{p.instruction}</p>
            <div className="rt-wrap">
              <table className="rt-table task-table">
                <thead><tr>{p.columns.map((c, i) => <th key={i} className={i > 0 ? "num" : ""}>{c}</th>)}</tr></thead>
                <tbody>
                  {p.rows.map((r, ri) => (
                    <tr key={ri} className={/^(total|closing balance|net profit|gross profit)/i.test(r.label) ? "rt-total" : ""}>
                      <td>{r.label}</td>
                      {r.cells.map((c, ci) => {
                        const key = `r${ri}c${ci}`;
                        if (!c.i) return <td key={ci} className="num">{c.t}</td>;
                        const ok = result?.parts[pi]?.cells[key];
                        const shown = sol?.parts[pi]?.values[key];
                        return (
                          <td key={ci} className="num">
                            {sol ? <span className="task-sol">{shown?.toLocaleString("en-US")}</span> : (
                              <input inputMode="decimal" value={answers[`p${pi}`]?.[key] ?? ""} aria-label={`${p.label} ${r.label}`}
                                className={ok === undefined ? "" : ok ? "task-ok" : "task-bad"} onChange={(e) => set(pi, key, e.target.value)} />
                            )}
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {result && !sol && <small className="muted">{t("tkScore", { a: result.parts[pi].marks, b: result.parts[pi].max_marks })}</small>}
            {sol && sol.parts[pi].working.length > 0 && (
              <div className="rv-example" style={{ marginTop: 10 }}>
                <h4>{t("tkWorking")}</h4>
                <ol>{sol.parts[pi].working.map((w, i) => <li key={i}>{w}</li>)}</ol>
              </div>
            )}
          </div>
        ))}
        {result && (
          <div className={`rv-msg ${result.all_correct ? "ok" : "bad"}`} role="status">
            <Icon name={result.all_correct ? "checkc" : "alert"} size={16} />
            {t("tkScore", { a: result.score, b: result.max_score })} · {result.all_correct ? t("tkAllRight") : t("tkTryAgain")}
          </div>
        )}
        <div className="row" style={{ marginTop: 12 }}>
          {!sol && <button disabled={busy} onClick={check}><Icon name="check" size={15} /> {t("tkCheck")}</button>}
          {!sol && <button className="secondary" onClick={reveal}>{t("tkReveal")}</button>}
          <button className="secondary" disabled={busy} onClick={() => open(task.kind)}><Icon name="sparkles" size={15} /> {t("tkNew")}</button>
        </div>
      </>
    );
  }

  const shown = (list ?? []).filter((x) => x.level === level);
  return (
    <>
      <PageHead title={t("navTasks")} eyebrow={t("tkEyebrow")}>{t("tkSub")}</PageHead>
      {err && <div className="notice err" role="alert"><Icon name="alert" size={15} /> {err}</div>}
      <div className="seg" role="tablist">
        {(["AL", "OL"] as const).map((l) => <button key={l} role="tab" aria-selected={level === l} className={level === l ? "on" : ""} onClick={() => setLevel(l)}>{l === "AL" ? "A/L" : "O/L"}</button>)}
      </div>
      <div className="grid">
        {shown.map((x) => (
          <div className="card lift" key={x.kind} style={{ margin: 0 }}>
            <h3 style={{ margin: "0 0 6px" }}>{x.title}</h3>
            <div className="row" style={{ marginBottom: 10 }}>
              <span className="chip">{t("tkMarks", { n: x.marks })}</span>
              <span className="chip">{t("tkParts", { n: x.parts })}</span>
              {x.band && <span className={`chip ${x.band === "very likely" ? "brand" : x.band === "likely" ? "sky" : ""}`}>{t("tkForecast")}: {x.band}</span>}
            </div>
            <button disabled={busy} onClick={() => open(x.kind)}>{t("tkStart")}</button>
          </div>
        ))}
      </div>
    </>
  );
}

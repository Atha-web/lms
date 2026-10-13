"use client";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { PageHead, SUBJECT } from "@/components/ui";
import { useI18n } from "@/components/Shell";

const TABS = ["accounting", "economics", "business-studies"];
const label = (p: any) => (p.kind === "forecast" ? `${p.year_forecast} forecast paper` : `Grade ${p.grade} · Term ${p.term}`);

export default function ExamPapers() {
  const { lang, t } = useI18n();
  const [subject, setSubject] = useState("accounting");
  const [list, setList] = useState<any[]>([]);
  const [paper, setPaper] = useState<any>(null);
  const [answers, setAnswers] = useState<Record<string, number | string>>({});
  const [result, setResult] = useState<any>(null);
  const [schemes, setSchemes] = useState<Record<number, any>>({});
  const [err, setErr] = useState("");
  const top = useRef<HTMLDivElement>(null);

  useEffect(() => { api(`/exam-papers?subject=${subject}`).then((r) => setList(r.items)).catch((e) => setErr(e.message)); }, [subject]);

  async function open(id: string) {
    setErr(""); setResult(null); setAnswers({}); setSchemes({});
    try { setPaper(await api(`/exam-papers/${id}`)); setTimeout(() => top.current?.scrollIntoView({ behavior: "smooth" }), 50); } catch (e: any) { setErr(e.message); }
  }
  async function submit() {
    try { setResult(await api(`/exam-papers/${paper.id}/grade`, { method: "POST", json: { answers } })); } catch (e: any) { setErr(e.message); }
  }
  async function scheme(no: number) {
    try { const r = await api(`/exam-papers/${paper.id}/marking-scheme/${no}`); setSchemes((s) => ({ ...s, [no]: r })); } catch (e: any) { setErr(e.message); }
  }
  const res = (no: number) => result?.results.find((r: any) => r.no === no);
  const forecasts = list.filter((p) => p.kind === "forecast");
  const terms = list.filter((p) => p.kind !== "forecast");

  const PaperRow = ({ p }: { p: any }) => (
    <div className="card lift" style={{ margin: 0 }}>
      <div className="row between top">
        <strong>{label(p)}</strong>
        <span className={`chip ${p.kind === "forecast" ? "sun" : "brand"}`}>{p.kind === "forecast" ? "Forecast" : "Term test"}</span>
      </div>
      <p className="muted" style={{ fontSize: ".85rem", margin: "8px 0 14px" }}>
        Paper I: {p.paper1_items} items ({p.paper1_marks} marks)<br />Paper II: answer {p.paper2_answer_n} of {p.paper2_questions} · {p.duration_minutes} min
      </p>
      <button className="sm" onClick={() => open(p.id)}>Open paper</button>
    </div>
  );

  return (
    <>
      <PageHead title="Model papers" eyebrow="Full practice">
        Original papers that follow the real A/L layout. Forecast papers focus on the topics most likely to appear; term papers cover what you've learned so far. These are not real exam questions.
      </PageHead>
      <div className="seg" role="tablist">
        {TABS.map((t) => <button key={t} role="tab" aria-selected={subject === t} className={subject === t ? "on" : ""}
          onClick={() => { setSubject(t); setPaper(null); }}>{SUBJECT[t].emoji} {SUBJECT[t].name}</button>)}
      </div>
      {err && <div className="notice err" role="alert">⚠️ {err}</div>}
      {lang !== "en" && <div className="notice"><span>🌐</span><span>{t("papersEnglishOnly")}</span></div>}

      {forecasts.length > 0 && <><h2>Forecast</h2><div className="grid tight" style={{ marginBottom: 24 }}>{forecasts.map((p) => <PaperRow key={p.id} p={p} />)}</div></>}
      {terms.length > 0 && <><h2>Term tests</h2><div className="grid tight">{terms.map((p) => <PaperRow key={p.id} p={p} />)}</div></>}

      <div ref={top} style={{ scrollMarginTop: 16 }} />
      {paper && (
        <>
          <div className="card tint-brand" style={{ marginTop: 24 }}>
            <h2>{paper.title}</h2>
            <p style={{ whiteSpace: "pre-wrap" }}>{paper.instructions}</p>
            <small className="muted">{paper.blueprint_notes}</small>
          </div>

          <div className="card">
            <h2>Paper I</h2>
            <p className="muted" style={{ whiteSpace: "pre-wrap" }}>{paper.paper1.instructions}</p>
            {result && (
              <div className="notice" style={{ background: "var(--brand-soft)" }}><span>🎯</span>
                <span><strong>Multiple-choice score: {result.score} / {result.max_score} ({result.percentage}%)</strong><br />{result.note}</span></div>
            )}
            {paper.paper1.questions.map((q: any) => {
              const r = res(q.no);
              return (
                <div key={q.no} className="q">
                  <div className="q-text"><span className="q-num">{q.no}</span>{q.text} <small className="muted">({q.marks}) · {q.topic}</small></div>
                  {q.type === "mcq" && q.options.map((o: string, k: number) => (
                    <label key={k} className={`choice ${r && k === r.answer_index ? "ok" : r && answers[q.no] === k ? "bad" : ""}`}>
                      <input type="radio" name={`p1-${q.no}`} disabled={!!result} onChange={() => setAnswers((a) => ({ ...a, [q.no]: k }))} />{o}
                    </label>
                  ))}
                  {q.type === "short" && <input style={{ width: "100%" }} placeholder="Write your answer" disabled={!!result} onChange={(e) => setAnswers((a) => ({ ...a, [q.no]: e.target.value }))} />}
                  {r && r.explanation && <p className="muted" style={{ marginTop: 6, fontSize: ".88rem" }}>💡 {r.explanation}</p>}
                  {r && r.type === "short" && <div className="notice" style={{ whiteSpace: "pre-wrap", marginTop: 8 }}><span>✅</span><span><strong>Model answer</strong><br />{r.model_answer}</span></div>}
                </div>
              );
            })}
            {!result && <button onClick={submit} style={{ padding: "12px 28px" }}>Check Paper I</button>}
          </div>

          <div className="card">
            <h2>Paper II</h2>
            <p className="muted" style={{ whiteSpace: "pre-wrap" }}>{paper.paper2.instructions}</p>
            {paper.paper2.questions.map((q: any) => (
              <div key={q.no} className="q">
                <h3><span className="q-num">{q.no}</span>Question {q.no} <small className="muted">({q.marks} marks) · {q.topic}</small></h3>
                {q.text && <p style={{ whiteSpace: "pre-wrap", background: "var(--bg-soft)", padding: 14, borderRadius: 12 }}>{q.text}</p>}
                {q.parts.map((x: any) => (
                  <p key={x.label} style={{ whiteSpace: "pre-wrap" }}><strong>{x.label}</strong> {x.text} <small className="muted">({x.marks})</small></p>
                ))}
                {schemes[q.no]
                  ? schemes[q.no].parts.map((x: any) => (
                    <div key={x.label} className="notice" style={{ whiteSpace: "pre-wrap" }}><span>✅</span><span><strong>{x.label} marking scheme</strong><br />{x.model_answer}</span></div>))
                  : <button className="secondary sm" onClick={() => scheme(q.no)}>Show the marking scheme</button>}
              </div>
            ))}
          </div>
        </>
      )}
    </>
  );
}

"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import QuizRunner, { Q, QuizResult } from "@/components/QuizRunner";
import { PageHead, Progress, SUBJECT } from "@/components/ui";

const BAND: Record<string, string> = { "very likely": "ok", likely: "brand", possible: "sun", unlikely: "" };
const TABS = ["accounting", "economics", "business-studies"];

export default function Predictions() {
  const [subject, setSubject] = useState("accounting");
  const [data, setData] = useState<any>(null);
  const [run, setRun] = useState<{ attemptId: number; questions: Q[] } | null>(null);
  const [result, setResult] = useState<any>(null);
  const [structured, setStructured] = useState<any[]>([]);
  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [showAll, setShowAll] = useState(false);
  const [err, setErr] = useState("");

  useEffect(() => { api(`/predictions/${subject}`).then(setData).catch((e) => setErr(e.message)); }, [subject]);

  async function practice(topic?: string) {
    setErr(""); setResult(null); setStructured([]);
    try {
      const r = await api(`/predictions/${subject}/practice`, { method: "POST", json: { topic, count: 10 } });
      setRun({ attemptId: r.attempt_id, questions: r.questions });
    } catch (e: any) { setErr(e.message); }
  }
  async function showStructured(topic: string) {
    setRun(null); setResult(null); setAnswers({});
    setStructured(await api(`/predictions/${subject}/structured?topic=${encodeURIComponent(topic)}`));
  }
  async function reveal(id: number) {
    const r = await api(`/predictions/structured/${id}/model-answer`);
    setAnswers((a) => ({ ...a, [id]: r.model_answer }));
  }
  const topics: any[] = data ? (showAll ? data.topics : data.topics.slice(0, 12)) : [];

  return (
    <>
      <PageHead title="Exam forecast" eyebrow="What's likely to come">See which topics have appeared most often in recent A/L papers, then practise them first.</PageHead>
      <div className="seg" role="tablist">
        {TABS.map((t) => <button key={t} role="tab" aria-selected={subject === t} className={subject === t ? "on" : ""}
          onClick={() => { setSubject(t); setData(null); setRun(null); setResult(null); setStructured([]); setShowAll(false); }}>{SUBJECT[t].emoji} {SUBJECT[t].name}</button>)}
      </div>
      {err && <div className="notice err" role="alert">⚠️ {err}</div>}
      {data && (
        <>
          <div className="notice"><span>ℹ️</span><span><strong>{data.disclaimer}</strong> Papers analysed: {data.years_analysed[0]}–{data.years_analysed[data.years_analysed.length - 1]}.</span></div>
          <div className="card tint-brand row between">
            <div><h2 style={{ margin: 0 }}>Start with the likeliest topics</h2><p className="muted" style={{ margin: 0 }}>10 mixed practice questions from the top of the list.</p></div>
            <button onClick={() => practice()}>Let's practise</button>
          </div>

          <div className="grid">
            {topics.map((t: any) => (
              <div className="card" key={t.topic}>
                <div className="row between top"><strong>{t.topic}</strong><span className={`chip ${BAND[t.band]}`}>{t.band}</span></div>
                <div style={{ margin: "12px 0 4px" }}><Progress pct={t.paper2_likelihood * 100} sun={t.band === "possible"} /></div>
                <small className="muted">{Math.round(t.paper2_likelihood * 100)}% chance in Paper II · ~{t.paper1_expected_questions} Paper I questions a year · trend {t.trend}</small>
                {t.practice_questions > 0 && (
                  <div className="row" style={{ marginTop: 12 }}>
                    <button className="sm" onClick={() => practice(t.topic)}>Practise</button>
                    <button className="secondary sm" onClick={() => showStructured(t.topic)}>Essay questions</button>
                  </div>
                )}
              </div>
            ))}
          </div>
          {data.topics.length > 12 && <p style={{ textAlign: "center" }}><button className="secondary" onClick={() => setShowAll(!showAll)}>{showAll ? "Show fewer topics" : `Show all ${data.topics.length} topics`}</button></p>}
        </>
      )}
      {run && <QuizRunner attemptId={run.attemptId} questions={run.questions} onDone={(r) => { setResult(r); setRun(null); }} />}
      {result && <QuizResult result={result} />}
      {structured.map((s) => (
        <div className="card" key={s.id}>
          <p style={{ whiteSpace: "pre-wrap" }}><strong>{s.text}</strong> <small className="muted">({s.marks} marks)</small></p>
          {answers[s.id] ? <div className="notice" style={{ whiteSpace: "pre-wrap" }}><span>💡</span><span><strong>Model answer</strong><br />{answers[s.id]}</span></div>
            : <button className="secondary sm" onClick={() => reveal(s.id)}>Show the model answer</button>}
        </div>
      ))}
    </>
  );
}

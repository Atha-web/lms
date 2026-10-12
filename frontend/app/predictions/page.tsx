"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import QuizRunner, { Q, QuizResult } from "@/components/QuizRunner";

const BAND_CLASS: Record<string, string> = { "very likely": "ok", likely: "ok", possible: "muted", unlikely: "muted" };

export default function Predictions() {
  const [subject, setSubject] = useState("accounting");
  const [data, setData] = useState<any>(null);
  const [run, setRun] = useState<{ attemptId: number; questions: Q[] } | null>(null);
  const [result, setResult] = useState<any>(null);
  const [structured, setStructured] = useState<any[]>([]);
  const [answers, setAnswers] = useState<Record<number, string>>({});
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

  return (
    <>
      <h1>Exam forecast</h1>
      <select value={subject} onChange={(e) => { setSubject(e.target.value); setRun(null); setResult(null); setStructured([]); }}>
        <option value="accounting">Accounting</option><option value="economics">Economics</option><option value="business-studies">Business Studies</option>
      </select>
      {err && <p className="bad">{err}</p>}
      {data && (
        <>
          <div className="card">
            <strong>{data.disclaimer}</strong>
            <p className="muted">{data.method}</p>
            <p className="muted">Papers analysed: {data.years_analysed.join(", ")}.</p>
            <button onClick={() => practice()}>Practise the most likely topics</button>
          </div>
          <div className="card">
            <table>
              <thead><tr><th>Topic</th><th>Paper II</th><th>Paper I (MCQs/yr)</th><th>Trend</th><th /></tr></thead>
              <tbody>
                {data.topics.slice(0, 25).map((t: any) => (
                  <tr key={t.topic}>
                    <td>{t.topic}</td>
                    <td className={BAND_CLASS[t.band]}>{t.band} ({Math.round(t.paper2_likelihood * 100)}%)</td>
                    <td>~{t.paper1_expected_questions}</td>
                    <td>{t.trend}</td>
                    <td>{t.practice_questions > 0 && (
                      <span className="row">
                        <button className="secondary" onClick={() => practice(t.topic)}>Practise</button>
                        <button className="secondary" onClick={() => showStructured(t.topic)}>Structured</button>
                      </span>)}</td>
                  </tr>))}
              </tbody>
            </table>
          </div>
        </>
      )}
      {run && <QuizRunner attemptId={run.attemptId} questions={run.questions} onDone={(r) => { setResult(r); setRun(null); }} />}
      {result && <QuizResult result={result} />}
      {structured.map((s) => (
        <div className="card" key={s.id}>
          <p style={{ whiteSpace: "pre-wrap" }}><strong>{s.text}</strong> <small className="muted">({s.marks} marks)</small></p>
          {answers[s.id] ? <p style={{ whiteSpace: "pre-wrap" }}><em>Model answer:</em> {answers[s.id]}</p>
            : <button className="secondary" onClick={() => reveal(s.id)}>Show model answer</button>}
        </div>
      ))}
    </>
  );
}

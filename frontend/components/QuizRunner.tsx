"use client";
import { useState } from "react";
import { api } from "@/lib/api";

export type Q = { id: number; type: string; text: string; options?: string[]; marks: number; topic?: string };

export default function QuizRunner({ attemptId, questions, deadline, onDone }: {
  attemptId: number; questions: Q[]; deadline?: string | null; onDone: (result: any) => void;
}) {
  const [answers, setAnswers] = useState<Record<number, unknown>>({});
  const set = (id: number, v: unknown) => setAnswers((a) => ({ ...a, [id]: v }));

  async function submit() {
    onDone(await api(`/attempts/${attemptId}/submit`, { method: "POST", json: { answers } }));
  }

  return (
    <div className="card">
      {deadline && <p className="muted">Finish by {new Date(deadline).toLocaleTimeString()}</p>}
      {questions.map((q, i) => (
        <div key={q.id} style={{ marginBottom: 16 }}>
          <strong>{i + 1}. {q.text}</strong> <small className="muted">({q.marks}){q.topic ? ` · ${q.topic}` : ""}</small>
          {q.type === "mcq" && q.options!.map((o, k) => (
            <label key={k}><input type="radio" name={`q${q.id}`} onChange={() => set(q.id, k)} /> {o}</label>
          ))}
          {q.type === "true_false" && [true, false].map((v) => (
            <label key={String(v)}><input type="radio" name={`q${q.id}`} onChange={() => set(q.id, v)} /> {v ? "True" : "False"}</label>
          ))}
          {q.type === "numeric" && <div><input type="number" step="any" onChange={(e) => set(q.id, e.target.value)} /></div>}
          {(q.type === "fill_blank" || q.type === "structured") && (
            <div><input style={{ width: "100%" }} onChange={(e) => set(q.id, e.target.value)} /></div>
          )}
        </div>
      ))}
      <button onClick={submit}>Submit</button>
    </div>
  );
}

export function QuizResult({ result }: { result: any }) {
  return (
    <div className="card">
      <h2>{result.score} / {result.max_score} ({result.percentage}%)</h2>
      <p className="ok">+{result.xp_awarded} XP {result.late && <span className="bad"> · submitted after the time limit</span>}</p>
      <ul>{result.results.map((r: any) => (
        <li key={r.question_id} className={r.correct ? "ok" : "bad"}>{r.correct ? "✓" : "✗"} {r.feedback}</li>
      ))}</ul>
    </div>
  );
}

"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

type Q = { id: number; type: string; text: string; options?: string[]; marks: number };

export default function Practice() {
  const [subject, setSubject] = useState("accounting");
  const [papers, setPapers] = useState<any[]>([]);
  const [links, setLinks] = useState<any>(null);
  const [run, setRun] = useState<{ attemptId: number; questions: Q[]; deadline?: string | null } | null>(null);
  const [answers, setAnswers] = useState<Record<number, unknown>>({});
  const [result, setResult] = useState<any>(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    api(`/assessments?subject=${subject}&type=past_paper`).then(setPapers);
    api(`/past-papers?subject=${subject}&level=AL&kind=paper`).then(setLinks);
  }, [subject]);

  function begin(r: any) { setRun({ attemptId: r.attempt_id, questions: r.questions, deadline: r.deadline }); setAnswers({}); setResult(null); setErr(""); }
  const guard = (p: Promise<any>) => p.then(begin).catch((e) => setErr(e.message));

  async function submit() {
    if (!run) return;
    setResult(await api(`/attempts/${run.attemptId}/submit`, { method: "POST", json: { answers } }));
    setRun(null);
  }

  return (
    <>
      <h1>Practice</h1>
      <div className="row">
        <select value={subject} onChange={(e) => setSubject(e.target.value)}>
          <option value="accounting">Accounting</option><option value="economics">Economics</option><option value="business-studies">Business Studies</option>
        </select>
        <button onClick={() => guard(api("/quizzes/generate", { method: "POST", json: { subject_slug: subject, count: 5 } }))}>Generate quiz</button>
      </div>
      {err && <p className="bad">{err}</p>}

      {run && (
        <div className="card">
          {run.deadline && <p className="muted">Finish by {new Date(run.deadline).toLocaleTimeString()}</p>}
          {run.questions.map((q, i) => (
            <div key={q.id} style={{ marginBottom: 16 }}>
              <strong>{i + 1}. {q.text}</strong> <small className="muted">({q.marks})</small>
              {q.type === "mcq" && q.options!.map((o, k) => (
                <label key={k}><input type="radio" name={`q${q.id}`} onChange={() => setAnswers({ ...answers, [q.id]: k })} /> {o}</label>
              ))}
              {q.type === "true_false" && [true, false].map((v) => (
                <label key={String(v)}><input type="radio" name={`q${q.id}`} onChange={() => setAnswers({ ...answers, [q.id]: v })} /> {v ? "True" : "False"}</label>
              ))}
              {q.type === "numeric" && <div><input type="number" step="any" onChange={(e) => setAnswers({ ...answers, [q.id]: e.target.value })} /></div>}
              {(q.type === "fill_blank" || q.type === "structured") && (
                <div><input style={{ width: "100%" }} onChange={(e) => setAnswers({ ...answers, [q.id]: e.target.value })} /></div>
              )}
            </div>
          ))}
          <button onClick={submit}>Submit</button>
        </div>
      )}

      {result && (
        <div className="card">
          <h2>{result.score} / {result.max_score} ({result.percentage}%)</h2>
          <p className="ok">+{result.xp_awarded} XP {result.late && <span className="bad"> · submitted after the time limit</span>}</p>
          <ul>{result.results.map((r: any) => (
            <li key={r.question_id} className={r.correct ? "ok" : "bad"}>{r.correct ? "✓" : "✗"} {r.feedback}</li>
          ))}</ul>
        </div>
      )}

      <div className="card">
        <h2>Interactive sample papers</h2>
        {papers.map((p) => (
          <div key={p.id} className="row">
            <span>{p.title} · {p.question_count} questions</span>
            <button className="secondary" onClick={() => guard(api(`/assessments/${p.id}/start`, { method: "POST", json: { timed: true } }))}>Start</button>
          </div>
        ))}
      </div>

      {links && (
        <div className="card">
          <h2>Official past papers (external links)</h2>
          <p className="muted">{links.notice}</p>
          <ul>{links.items.map((i: any) => <li key={i.url}><a href={i.url} target="_blank" rel="noreferrer noopener">{i.year}</a> <span className="muted">({i.media.join(", ")})</span></li>)}</ul>
        </div>
      )}
    </>
  );
}

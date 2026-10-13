"use client";
import { useEffect, useState } from "react";
import { api, API_BASE } from "@/lib/api";
import QuizRunner, { Q, QuizResult } from "@/components/QuizRunner";

export default function Practice() {
  const [subject, setSubject] = useState("accounting");
  const [papers, setPapers] = useState<any[]>([]);
  const [links, setLinks] = useState<any>(null);
  const [run, setRun] = useState<{ attemptId: number; questions: Q[]; deadline?: string | null } | null>(null);
  const [result, setResult] = useState<any>(null);
  const [err, setErr] = useState("");

  const isOL = subject === "ol-business-accounting";

  useEffect(() => {
    api(`/assessments?subject=${subject}&type=past_paper`).then(setPapers).catch(() => setPapers([]));
    api(`/past-papers?subject=${subject}&level=${isOL ? "OL" : "AL"}`).then(setLinks);
  }, [subject, isOL]);

  const begin = (r: any) => { setRun({ attemptId: r.attempt_id, questions: r.questions, deadline: r.deadline }); setResult(null); setErr(""); };
  const guard = (p: Promise<any>) => p.then(begin).catch((e) => setErr(e.message));

  return (
    <>
      <h1>Practice</h1>
      <div className="row">
        <select value={subject} onChange={(e) => setSubject(e.target.value)}>
          <option value="accounting">Accounting</option><option value="economics">Economics</option><option value="business-studies">Business Studies</option>
          <option value="ol-business-accounting">O/L Business &amp; Accounting</option>
        </select>
        {!isOL && <button onClick={() => guard(api("/quizzes/generate", { method: "POST", json: { subject_slug: subject, count: 5 } }))}>Generate quiz</button>}
      </div>
      {err && <p className="bad">{err}</p>}

      {run && <QuizRunner attemptId={run.attemptId} questions={run.questions} deadline={run.deadline}
        onDone={(r) => { setResult(r); setRun(null); }} />}
      {result && <QuizResult result={result} />}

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
          <h2>{isOL ? "O/L past papers and textbooks" : "Official past papers and teacher guides"}</h2>
          <p className="muted">{links.notice}</p>
          <ul>{links.items.filter((i: any) => i.kind !== "year_archive").map((i: any) => (
            <li key={i.url}>
              {i.kind === "paper" ? (i.title.includes("2024 (2025)") ? "2024/2025" : i.year) : i.title}{" "}
              {i.files.length > 0
                ? i.files.map((f: any) => <a key={f.url} href={`${API_BASE}${f.url}`} target="_blank" rel="noreferrer noopener" style={{ marginRight: 8 }}>{f.medium.toUpperCase()} PDF</a>)
                : <a href={i.url} target="_blank" rel="noreferrer noopener">source page</a>}
            </li>))}</ul>
        </div>
      )}
    </>
  );
}

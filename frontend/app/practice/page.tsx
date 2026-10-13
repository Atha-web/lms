"use client";
import { useEffect, useState } from "react";
import { api, API_BASE } from "@/lib/api";
import QuizRunner, { Q, QuizResult } from "@/components/QuizRunner";
import { Empty, PageHead, SUBJECT } from "@/components/ui";

const TABS = ["accounting", "economics", "business-studies", "ol-business-accounting"];
const MEDIUM: Record<string, string> = { si: "Sinhala", ta: "Tamil", en: "English" };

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
  const docs = (links?.items ?? []).filter((i: any) => i.kind !== "year_archive");

  return (
    <>
      <PageHead title="Practice" eyebrow="Test yourself">Short quizzes, sample papers and real past papers. Mistakes are how we learn, so don't worry about the score.</PageHead>
      <div className="seg" role="tablist">
        {TABS.map((t) => <button key={t} role="tab" aria-selected={subject === t} className={subject === t ? "on" : ""}
          onClick={() => { setSubject(t); setRun(null); setResult(null); }}>{SUBJECT[t].emoji} {SUBJECT[t].name}</button>)}
      </div>
      {err && <div className="notice err" role="alert">⚠️ {err}</div>}

      {!isOL && (
        <div className="card tint-brand">
          <div className="row between">
            <div><h2 style={{ margin: 0 }}>Quick quiz</h2><p className="muted" style={{ margin: 0 }}>5 fresh questions, any time you like.</p></div>
            <button onClick={() => guard(api("/quizzes/generate", { method: "POST", json: { subject_slug: subject, count: 5 } }))}>Start a quiz</button>
          </div>
        </div>
      )}

      {run && <QuizRunner attemptId={run.attemptId} questions={run.questions} deadline={run.deadline} onDone={(r) => { setResult(r); setRun(null); }} />}
      {result && <QuizResult result={result} />}

      {papers.length > 0 && (
        <div className="card">
          <h2>Interactive sample papers</h2>
          <div className="stack">
            {papers.map((p) => (
              <div key={p.id} className="row between">
                <span><strong>{p.title}</strong> <span className="muted">· {p.question_count} questions</span></span>
                <button className="secondary sm" onClick={() => guard(api(`/assessments/${p.id}/start`, { method: "POST", json: { timed: true } }))}>Start</button>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="card">
        <h2>{isOL ? "O/L past papers and textbooks" : "Past papers and teacher guides"} 📄</h2>
        {links && <p className="muted" style={{ fontSize: ".85rem" }}>{links.notice}</p>}
        {docs.length === 0 && <Empty emoji="📭">No documents listed for this subject yet.</Empty>}
        <div className="table-wrap"><table><tbody>
          {docs.map((i: any) => (
            <tr key={i.url}>
              <td style={{ fontWeight: 500 }}>{i.kind === "paper" ? (i.title.includes("2024 (2025)") ? "2024/2025" : i.year) : i.title}</td>
              <td style={{ textAlign: "right" }}>
                <span className="row" style={{ justifyContent: "flex-end" }}>
                  {i.files.length > 0
                    ? i.files.map((f: any) => <a key={f.url} className="chip brand" style={{ textDecoration: "none" }} href={`${API_BASE}${f.url}`} target="_blank" rel="noreferrer noopener">{MEDIUM[f.medium] ?? f.medium.replace("grade-", "Grade ")}</a>)
                    : <a className="chip" style={{ textDecoration: "none" }} href={i.url} target="_blank" rel="noreferrer noopener">Source page ↗</a>}
                </span>
              </td>
            </tr>
          ))}
        </tbody></table></div>
      </div>
    </>
  );
}

"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

const SUBJECTS: Record<string, string> = { accounting: "Accounting", "business-studies": "Business Studies", economics: "Economics" };

function label(p: any) {
  return p.kind === "forecast" ? `${p.year_forecast} forecast paper` : `Grade ${p.grade} · Term ${p.term}`;
}

export default function ExamPapers() {
  const [subject, setSubject] = useState("accounting");
  const [list, setList] = useState<any[]>([]);
  const [paper, setPaper] = useState<any>(null);
  const [answers, setAnswers] = useState<Record<string, number | string>>({});
  const [result, setResult] = useState<any>(null);
  const [schemes, setSchemes] = useState<Record<number, any>>({});
  const [err, setErr] = useState("");

  useEffect(() => {
    api(`/exam-papers?subject=${subject}`).then((r) => setList(r.items)).catch((e) => setErr(e.message));
  }, [subject]);

  async function open(id: string) {
    setErr(""); setResult(null); setAnswers({}); setSchemes({});
    try { setPaper(await api(`/exam-papers/${id}`)); } catch (e: any) { setErr(e.message); }
  }
  async function submit() {
    try { setResult(await api(`/exam-papers/${paper.id}/grade`, { method: "POST", json: { answers } })); }
    catch (e: any) { setErr(e.message); }
  }
  async function scheme(no: number) {
    try { const r = await api(`/exam-papers/${paper.id}/marking-scheme/${no}`); setSchemes((s) => ({ ...s, [no]: r })); }
    catch (e: any) { setErr(e.message); }
  }
  const res = (no: number) => result?.results.find((r: any) => r.no === no);

  return (
    <>
      <h1>Model papers</h1>
      <select value={subject} onChange={(e) => { setSubject(e.target.value); setPaper(null); }}>
        {Object.entries(SUBJECTS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
      </select>
      {err && <p className="bad">{err}</p>}
      <div className="card">
        <p className="muted">Original papers that follow the structure of the real A/L papers: forecast papers use the topic likelihoods from the past-paper analysis, term papers cover the syllabus up to that term. Not real exam questions.</p>
        {list.map((p) => (
          <div key={p.id} className="row">
            <span><strong>{label(p)}</strong> <span className="muted">· Paper I {p.paper1_items} items ({p.paper1_marks} marks) · Paper II {p.paper2_questions} × {p.paper2_marks_per_question}, answer {p.paper2_answer_n} · {p.duration_minutes} min</span></span>
            <button className="secondary" onClick={() => open(p.id)}>Open</button>
          </div>
        ))}
        {list.length === 0 && <p className="muted">No papers yet for this subject.</p>}
      </div>

      {paper && (
        <>
          <div className="card">
            <h2>{paper.title}</h2>
            <p style={{ whiteSpace: "pre-wrap" }}>{paper.instructions}</p>
            <p className="muted">{paper.blueprint_notes}</p>
          </div>
          <div className="card">
            <h2>Paper I</h2>
            <p style={{ whiteSpace: "pre-wrap" }}>{paper.paper1.instructions}</p>
            {result && <p><strong>MCQ score: {result.score} / {result.max_score} ({result.percentage}%)</strong> <span className="muted">{result.note}</span></p>}
            {paper.paper1.questions.map((q: any) => {
              const r = res(q.no);
              return (
                <div key={q.no} style={{ marginBottom: 16 }}>
                  <strong>{q.no}. {q.text}</strong> <small className="muted">({q.marks}) · {q.topic}</small>
                  {q.type === "mcq" && q.options.map((o: string, k: number) => (
                    <label key={k} className={r && k === r.answer_index ? "ok" : r && answers[q.no] === k ? "bad" : ""}>
                      <input type="radio" name={`p1-${q.no}`} disabled={!!result} onChange={() => setAnswers((a) => ({ ...a, [q.no]: k }))} /> {o}
                    </label>
                  ))}
                  {q.type === "short" && <div><input style={{ width: "100%" }} disabled={!!result} onChange={(e) => setAnswers((a) => ({ ...a, [q.no]: e.target.value }))} /></div>}
                  {r && r.explanation && <p className="muted">{r.explanation}</p>}
                  {r && r.type === "short" && <p style={{ whiteSpace: "pre-wrap" }}><em>Model answer:</em> {r.model_answer}</p>}
                </div>
              );
            })}
            {!result && <button onClick={submit}>Submit Paper I</button>}
          </div>
          <div className="card">
            <h2>Paper II</h2>
            <p style={{ whiteSpace: "pre-wrap" }}>{paper.paper2.instructions}</p>
            {paper.paper2.questions.map((q: any) => (
              <div key={q.no} style={{ marginBottom: 20 }}>
                <h3>Question {q.no} <small className="muted">({q.marks} marks) · {q.topic}</small></h3>
                {q.text && <p style={{ whiteSpace: "pre-wrap" }}>{q.text}</p>}
                {q.parts.map((x: any) => (
                  <p key={x.label} style={{ whiteSpace: "pre-wrap" }}><strong>{x.label}</strong> {x.text} <small className="muted">({x.marks})</small></p>
                ))}
                {schemes[q.no]
                  ? schemes[q.no].parts.map((x: any) => <p key={x.label} style={{ whiteSpace: "pre-wrap" }}><em>{x.label} marking scheme:</em> {x.model_answer}</p>)
                  : <button className="secondary" onClick={() => scheme(q.no)}>Show marking scheme</button>}
              </div>
            ))}
          </div>
        </>
      )}
    </>
  );
}

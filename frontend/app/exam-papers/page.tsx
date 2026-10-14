"use client";
import RichText from "@/components/RichText";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { Icon, PageHead, SUBJECT, subjectName } from "@/components/ui";
import { useI18n } from "@/components/Shell";

const TABS = ["accounting", "economics", "business-studies", "ol-business-accounting"];

export default function ExamPapers() {
  const { lang, t, user } = useI18n();
  const [subject, setSubject] = useState(user.grade === "OL" ? "ol-business-accounting" : "accounting");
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
  const label = (p: any) => (p.kind === "forecast" ? t("mForecastPaper", { y: p.year_forecast }) : t("mTermLabel", { g: p.grade, t: p.term }));

  const PaperRow = ({ p }: { p: any }) => (
    <div className="card lift" style={{ margin: 0 }}>
      <div className="row between top">
        <strong>{label(p)}</strong>
        <span className={`chip ${p.kind === "forecast" ? "sun" : "brand"}`}>{p.kind === "forecast" ? t("mForecast") : t("mTermTest")}</span>
      </div>
      <p className="muted" style={{ fontSize: ".85rem", margin: "8px 0 14px" }}>
        {t("mP1", { n: p.paper1_items, m: p.paper1_marks })}<br />{t("mP2", { a: p.paper2_answer_n, q: p.paper2_questions, d: p.duration_minutes })}
      </p>
      <button className="sm" onClick={() => open(p.id)}>{t("mOpen")}</button>
    </div>
  );

  return (
    <>
      <PageHead title={t("navPapers")} eyebrow={t("mEyebrow")}>{t("mSub")}</PageHead>
      <div className="seg" role="tablist">
        {TABS.map((x) => <button key={x} role="tab" aria-selected={subject === x} className={subject === x ? "on" : ""}
          onClick={() => { setSubject(x); setPaper(null); }}><Icon name={SUBJECT[x].icon} size={15} /> {subjectName(x, t)}</button>)}
      </div>
      {err && <div className="notice err" role="alert"><Icon name="alert" size={15} /> {err}</div>}
      {lang !== "en" && <div className="notice"><span><Icon name="globe" size={15} /></span><span>{t("papersEnglishOnly")}</span></div>}

      {forecasts.length > 0 && <><h2>{t("mForecast")}</h2><div className="grid tight" style={{ marginBottom: 24 }}>{forecasts.map((p) => <PaperRow key={p.id} p={p} />)}</div></>}
      {terms.length > 0 && <><h2>{t("mTerms")}</h2><div className="grid tight">{terms.map((p) => <PaperRow key={p.id} p={p} />)}</div></>}

      <div ref={top} style={{ scrollMarginTop: 16 }} />
      {paper && (
        <>
          <div className="card tint-brand" style={{ marginTop: 24 }}>
            <h2>{paper.title}</h2>
            <p style={{ whiteSpace: "pre-wrap" }}>{paper.instructions}</p>
            <small className="muted">{paper.blueprint_notes}</small>
          </div>

          <div className="card">
            <h2>{t("mPaper1")}</h2>
            <p className="muted" style={{ whiteSpace: "pre-wrap" }}>{paper.paper1.instructions}</p>
            {result && (
              <div className="notice" style={{ background: "var(--brand-soft)" }}><span><Icon name="target" size={15} /></span>
                <span><strong>{t("mScore", { a: result.score, b: result.max_score, p: result.percentage })}</strong><br />{result.note}</span></div>
            )}
            {paper.paper1.questions.map((q: any) => {
              const r = res(q.no);
              return (
                <div key={q.no} className="q">
                  <div className="q-text"><span className="q-num">{q.no}</span><span style={{ minWidth: 0, flex: 1 }}><RichText text={q.text} /> <small className="muted">({q.marks}) · {q.topic}</small></span></div>
                  {q.type === "mcq" && q.options.map((o: string, k: number) => (
                    <label key={k} className={`choice ${r && k === r.answer_index ? "ok" : r && answers[q.no] === k ? "bad" : ""}`}>
                      <input type="radio" name={`p1-${q.no}`} disabled={!!result} onChange={() => setAnswers((a) => ({ ...a, [q.no]: k }))} />{o}
                    </label>
                  ))}
                  {r && q.type === "mcq" && (
                    <div className="res-meta">
                      <span className={`chip ${r.correct ? "ok" : "bad"}`}>{t("rvYour")}: {answers[q.no] !== undefined ? q.options[answers[q.no]] : t("rvNone")}</span>
                      {!r.correct && <span className="chip ok">{t("rvCorrect")}: {q.options[r.answer_index]}</span>}
                    </div>
                  )}
                  {q.type === "short" && <input style={{ width: "100%" }} placeholder={t("mWrite")} disabled={!!result} onChange={(e) => setAnswers((a) => ({ ...a, [q.no]: e.target.value }))} />}
                  {r && r.explanation && <p className="muted" style={{ marginTop: 6, fontSize: ".88rem" }}><Icon name="bulb" size={15} /> {r.explanation}</p>}
                  {r && r.type === "short" && <div className="notice" style={{ whiteSpace: "pre-wrap", marginTop: 8 }}><span><Icon name="checkc" size={15} /></span><span><strong>{t("mModelAns")}</strong><br />{r.model_answer}</span></div>}
                </div>
              );
            })}
            {!result && <button onClick={submit} style={{ padding: "12px 28px" }}>{t("mCheck")}</button>}
          </div>

          <div className="card">
            <h2>{t("mPaper2")}</h2>
            <p className="muted" style={{ whiteSpace: "pre-wrap" }}>{paper.paper2.instructions}</p>
            {paper.paper2.questions.map((q: any) => (
              <div key={q.no} className="q">
                <h3><span className="q-num">{q.no}</span>{t("mQuestion", { n: q.no })} <small className="muted">({t("qMarks", { n: q.marks })}) · {q.topic}</small></h3>
                {q.text && <div style={{ background: "var(--bg-soft)", padding: 14, borderRadius: 12, margin: "0 0 12px" }}><RichText text={q.text} /></div>}
                {q.parts.map((x: any) => (
                  <div key={x.label} style={{ margin: "0 0 12px" }}><strong>{x.label}</strong> <RichText text={x.text} /> <small className="muted">({x.marks})</small></div>
                ))}
                {schemes[q.no]
                  ? schemes[q.no].parts.map((x: any) => (
                    <div key={x.label} className="notice" style={{ whiteSpace: "pre-wrap" }}><span><Icon name="checkc" size={15} /></span><span><strong>{t("mScheme", { l: x.label })}</strong><br />{x.model_answer}</span></div>))
                  : <button className="secondary sm" onClick={() => scheme(q.no)}>{t("mMarkingScheme")}</button>}
              </div>
            ))}
          </div>
        </>
      )}
    </>
  );
}

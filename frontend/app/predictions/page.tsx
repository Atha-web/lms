"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import QuizRunner, { Q, QuizResult } from "@/components/QuizRunner";
import { Icon, PageHead, Progress, SUBJECT, subjectName } from "@/components/ui";
import { useI18n } from "@/components/Shell";
import type { TKey } from "@/lib/i18n";

const BAND: Record<string, string> = { "very likely": "ok", likely: "brand", possible: "sun", unlikely: "" };
const BAND_KEY: Record<string, TKey> = { "very likely": "bVery", likely: "bLikely", possible: "bPossible", unlikely: "bUnlikely" };
const TREND_KEY: Record<string, TKey> = { steady: "trSteady", rising: "trRising", falling: "trFalling" };
const TABS = ["accounting", "economics", "business-studies"];

export default function Predictions() {
  const { t } = useI18n();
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
      <PageHead title={t("navForecast")} eyebrow={t("fEyebrow")}>{t("fSub")}</PageHead>
      <div className="seg" role="tablist">
        {TABS.map((x) => <button key={x} role="tab" aria-selected={subject === x} className={subject === x ? "on" : ""}
          onClick={() => { setSubject(x); setData(null); setRun(null); setResult(null); setStructured([]); setShowAll(false); }}><Icon name={SUBJECT[x].icon} size={15} /> {subjectName(x, t)}</button>)}
      </div>
      {err && <div className="notice err" role="alert"><Icon name="alert" size={15} /> {err}</div>}
      {data && (
        <>
          <div className="notice"><span>ℹ️</span><span><strong>{t("fDisclaimer")}</strong> {t("fYears", { a: data.years_analysed[0], b: data.years_analysed[data.years_analysed.length - 1] })}</span></div>
          <div className="card tint-brand row between">
            <div><h2 style={{ margin: 0 }}>{t("fStart")}</h2><p className="muted" style={{ margin: 0 }}>{t("fStartSub")}</p></div>
            <button onClick={() => practice()}>{t("fGo")}</button>
          </div>

          <div className="grid">
            {topics.map((x: any) => (
              <div className="card" key={x.topic}>
                <div className="row between top"><strong>{x.topic}</strong><span className={`chip ${BAND[x.band]}`}>{t(BAND_KEY[x.band] ?? "bPossible")}</span></div>
                <div style={{ margin: "12px 0 4px" }}><Progress pct={x.paper2_likelihood * 100} sun={x.band === "possible"} /></div>
                <small className="muted">{t("fLine", { p: Math.round(x.paper2_likelihood * 100), n: x.paper1_expected_questions, t: t(TREND_KEY[x.trend] ?? "trSteady") })}</small>
                {x.practice_questions > 0 && (
                  <div className="row" style={{ marginTop: 12 }}>
                    <button className="sm" onClick={() => practice(x.topic)}>{t("fPractise")}</button>
                    <button className="secondary sm" onClick={() => showStructured(x.topic)}>{t("fEssay")}</button>
                  </div>
                )}
              </div>
            ))}
          </div>
          {data.topics.length > 12 && <p style={{ textAlign: "center" }}><button className="secondary" onClick={() => setShowAll(!showAll)}>{showAll ? t("fFewer") : t("fAll", { n: data.topics.length })}</button></p>}
        </>
      )}
      {run && <QuizRunner attemptId={run.attemptId} questions={run.questions} onDone={(r) => { setResult(r); setRun(null); }} />}
      {result && <QuizResult result={result} />}
      {structured.map((s) => (
        <div className="card" key={s.id}>
          <p style={{ whiteSpace: "pre-wrap" }}><strong>{s.text}</strong> <small className="muted">({t(s.marks === 1 ? "qMark" : "qMarks", { n: s.marks })})</small></p>
          {answers[s.id] ? <div className="notice" style={{ whiteSpace: "pre-wrap" }}><span><Icon name="bulb" size={15} /></span><span><strong>{t("fModel")}</strong><br />{answers[s.id]}</span></div>
            : <button className="secondary sm" onClick={() => reveal(s.id)}>{t("fShowModel")}</button>}
        </div>
      ))}
    </>
  );
}

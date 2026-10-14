"use client";
import { useEffect, useRef, useState } from "react";
import { api, API_BASE } from "@/lib/api";
import QuizRunner, { Q, QuizResult } from "@/components/QuizRunner";
import { Icon, Empty, PageHead, SUBJECT, subjectName } from "@/components/ui";
import { useI18n } from "@/components/Shell";

const TABS = ["accounting", "economics", "business-studies", "ol-business-accounting"];
const MEDIUM: Record<string, string> = { si: "සිංහල", ta: "தமிழ்", en: "English" };

export default function Practice() {
  const { lang, t, user } = useI18n();
  const [allLangs, setAllLangs] = useState(false);
  const [subject, setSubject] = useState(user.grade === "OL" ? "ol-business-accounting" : "accounting");
  const [papers, setPapers] = useState<any[]>([]);
  const [links, setLinks] = useState<any>(null);
  const [run, setRun] = useState<{ attemptId: number; questions: Q[]; deadline?: string | null } | null>(null);
  const [result, setResult] = useState<any>(null);
  const [err, setErr] = useState("");
  const [starting, setStarting] = useState(false);
  const runRef = useRef<HTMLDivElement>(null);
  const isOL = subject === "ol-business-accounting";

  useEffect(() => {
    api(`/assessments?subject=${subject}&type=past_paper`).then(setPapers).catch(() => setPapers([]));
    api(`/past-papers?subject=${subject}&level=${isOL ? "OL" : "AL"}`).then(setLinks);
  }, [subject, isOL]);

  const begin = (r: any) => {
    setRun({ attemptId: r.attempt_id, questions: r.questions, deadline: r.deadline }); setResult(null); setErr("");
    setTimeout(() => runRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 80); // the paper opens below the cards
  };
  const guard = (p: Promise<any>) => { setStarting(true); setErr(""); return p.then(begin).catch((e) => setErr(e.message)).finally(() => setStarting(false)); };
  /** A mock exam is created first, then started like any assessment so that it gets a deadline. */
  const startMock = () => guard(api(`/mock-exams?subject_slug=${subject}`, { method: "POST" }).then((m) => api(`/assessments/${m.assessment_id}/start`, { method: "POST", json: { timed: true } })));
  const all = (links?.items ?? []).filter((i: any) => i.kind !== "year_archive");
  // Show only the learner's language: keep each document's files in that medium, drop documents with none.
  const mine = all.map((i: any) => ({ ...i, files: i.files.filter((f: any) => f.medium === lang || (lang === "en" && f.medium.startsWith("grade-"))) })).filter((i: any) => i.files.length > 0);
  const hidden = all.filter((i: any) => i.files.length > 0).length - mine.length;
  const docs = allLangs ? all : mine;

  return (
    <>
      <PageHead title={t("practiceTitle")} eyebrow={t("pEyebrow")}>{t("practiceSub")}</PageHead>
      <div className="seg" role="tablist">
        {TABS.map((x) => <button key={x} role="tab" aria-selected={subject === x} className={subject === x ? "on" : ""}
          onClick={() => { setSubject(x); setRun(null); setResult(null); }}><Icon name={SUBJECT[x].icon} size={15} /> {subjectName(x, t)}</button>)}
      </div>
      {err && <div className="notice err" role="alert"><Icon name="alert" size={15} /> {err}</div>}

      {(
        <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))" }}>
          <div className="card tint-brand" style={{ margin: 0 }}>
            <div className="row between">
              <div><h2 style={{ margin: 0 }}>{t("quickQuiz")}</h2><p className="muted" style={{ margin: 0 }}>{t("quickQuizSub")}</p></div>
              <button disabled={starting} onClick={() => guard(api("/quizzes/generate", { method: "POST", json: { subject_slug: subject, count: 5 } }))}>{starting ? t("pStarting") : t("startQuiz")}</button>
            </div>
          </div>
          <div className="card tint-sky" style={{ margin: 0 }}>
            <div className="row between">
              <div><h2 style={{ margin: 0 }}>{t("mockTitle")}</h2><p className="muted" style={{ margin: 0 }}>{isOL ? t("mockSubOl") : t("mockSub")}</p></div>
              <button disabled={starting} onClick={startMock}>{starting ? t("pStarting") : t("mockStart")}</button>
            </div>
          </div>
        </div>
      )}

      {run && <div ref={runRef} style={{ marginTop: 18, scrollMarginTop: 16 }}><QuizRunner attemptId={run.attemptId} questions={run.questions} deadline={run.deadline} onDone={(r) => { setResult(r); setRun(null); }} /></div>}
      {result && <QuizResult result={result} />}

      {papers.length > 0 && (
        <div className="card" style={{ marginTop: 18 }}>
          <h2>{t("pSample")}</h2>
          <div className="stack">
            {papers.map((p) => (
              <div key={p.id} className="row between">
                <span><strong>{p.title}</strong> <span className="muted">· {t("pNQ", { n: p.question_count })}</span></span>
                <button className="secondary sm" disabled={starting} onClick={() => guard(api(`/assessments/${p.id}/start`, { method: "POST", json: { timed: true } }))}>{t("pStart")}</button>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="card" style={{ marginTop: 18 }}>
        <h2><Icon name="file" size={20} /> {isOL ? t("docsOl") : t("docsAl")}</h2>
        <p className="muted" style={{ fontSize: ".85rem" }}>{t("pNotice")}</p>
        {docs.length === 0 && <Empty icon="inbox">{t("noDocsInLang")}</Empty>}
        <div className="table-wrap"><table><tbody>
          {docs.map((i: any) => (
            <tr key={i.url}>
              <td style={{ fontWeight: 500 }}>{i.kind === "paper" ? (i.title.includes("2024 (2025)") ? "2024/2025" : i.year) : i.title}</td>
              <td style={{ textAlign: "right" }}>
                <span className="row" style={{ justifyContent: "flex-end" }}>
                  {i.files.length > 0
                    ? i.files.map((f: any) => <a key={f.url} className="chip brand" style={{ textDecoration: "none" }} href={`${API_BASE}${f.url}`} target="_blank" rel="noreferrer noopener">{MEDIUM[f.medium] ?? t("tcGrade", { g: f.medium.replace("grade-", "") })}</a>)
                    : <a className="chip" style={{ textDecoration: "none" }} href={i.url} target="_blank" rel="noreferrer noopener">{t("pSource")}</a>}
                </span>
              </td>
            </tr>
          ))}
        </tbody></table></div>
        {(hidden > 0 || allLangs) && (
          <p className="muted" style={{ fontSize: ".85rem", marginTop: 12, marginBottom: 0 }}>
            {t("otherLangNote")}{" "}
            <button className="link" onClick={() => setAllLangs(!allLangs)}>{allLangs ? t("showMyLang") : t("showAllLangs")}</button>
          </p>
        )}
      </div>
    </>
  );
}

"use client";
import { useState } from "react";
import { Icon } from "@/components/ui";
import { api } from "@/lib/api";
import { useI18n } from "@/components/Shell";

export type Q = { id: number; type: string; text: string; options?: string[]; marks: number; topic?: string };

export default function QuizRunner({ attemptId, questions, deadline, onDone }: {
  attemptId: number; questions: Q[]; deadline?: string | null; onDone: (result: any) => void;
}) {
  const { t } = useI18n();
  const [answers, setAnswers] = useState<Record<number, unknown>>({});
  const [busy, setBusy] = useState(false);
  const set = (id: number, v: unknown) => setAnswers((a) => ({ ...a, [id]: v }));
  const answered = Object.keys(answers).length;

  async function submit() {
    setBusy(true);
    try { onDone(await api(`/attempts/${attemptId}/submit`, { method: "POST", json: { answers } })); } finally { setBusy(false); }
  }

  return (
    <div className="card">
      <div className="row between">
        <span className="chip brand">{t("qAnswered", { n: answered, m: questions.length })}</span>
        {deadline && <span className="chip sun">⏰ {t("qFinishBy", { time: new Date(deadline).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) })}</span>}
      </div>
      {questions.map((q, i) => (
        <div key={q.id} className="q">
          <div className="q-text"><span className="q-num">{i + 1}</span>{q.text} <small className="muted">({t(q.marks === 1 ? "qMark" : "qMarks", { n: q.marks })}){q.topic ? ` · ${q.topic}` : ""}</small></div>
          {q.type === "mcq" && q.options!.map((o, k) => (
            <label key={k} className="choice"><input type="radio" name={`q${q.id}`} onChange={() => set(q.id, k)} />{o}</label>
          ))}
          {q.type === "true_false" && [true, false].map((v) => (
            <label key={String(v)} className="choice"><input type="radio" name={`q${q.id}`} onChange={() => set(q.id, v)} />{v ? t("qTrue") : t("qFalse")}</label>
          ))}
          {q.type === "numeric" && <input type="number" step="any" placeholder={t("qType")} aria-label={`${i + 1}`} onChange={(e) => set(q.id, e.target.value)} />}
          {(q.type === "fill_blank" || q.type === "structured") && (
            <input style={{ width: "100%" }} placeholder={t("qType")} aria-label={`${i + 1}`} onChange={(e) => set(q.id, e.target.value)} />
          )}
        </div>
      ))}
      <button onClick={submit} disabled={busy} style={{ padding: "12px 28px" }}>{busy ? t("qChecking") : t("qCheck")}</button>
    </div>
  );
}

export function QuizResult({ result }: { result: any }) {
  const { t } = useI18n();
  const pct = Math.round(result.percentage);
  const msg = pct >= 80 ? t("qGreat") : pct >= 50 ? t("qGood") : t("qTry");
  return (
    <div className="card tint-brand">
      <div className="hero">
        <div className="score-ring" style={{ background: `conic-gradient(var(--brand) ${pct * 3.6}deg, var(--card) 0)` }}><span>{pct}%</span></div>
        <div>
          <h2 style={{ marginBottom: 4 }}>{msg}</h2>
          <p style={{ margin: 0 }}>{t("qScored", { a: result.score, b: result.max_score })}</p>
          <div className="row" style={{ marginTop: 8 }}>
            <span className="chip sun">+{result.xp_awarded} XP</span>
            {result.late && <span className="chip bad">{t("qLate")}</span>}
          </div>
        </div>
      </div>
      <div className="stack" style={{ marginTop: 18 }}>
        {result.results.map((r: any) => (
          <div key={r.question_id} className={`notice ${r.correct ? "" : "err"}`} style={{ margin: 0, background: r.correct ? "var(--ok-soft)" : "var(--bad-soft)", color: "var(--fg)" }}>
            <span><Icon name={r.correct ? "checkc" : "bulb"} size={15} /></span><span>{r.feedback}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

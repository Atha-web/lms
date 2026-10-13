"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useI18n } from "@/components/Shell";
import LangCard from "@/components/LangCard";
import { Icon, Avatar, Empty, PageHead, Progress, greetingKey } from "@/components/ui";

const daysSince = (iso: string) => Math.floor((Date.now() - new Date(iso).getTime()) / 86400000);
const scoreChip = (s: number | null) => (s === null ? "" : s >= 70 ? "ok" : s >= 40 ? "sky" : "bad");

export default function Teacher() {
  const { user, t } = useI18n();
  const [klass, setKlass] = useState<any>(null);
  const [concepts, setConcepts] = useState<any[]>([]);
  const [lessons, setLessons] = useState<any[]>([]);
  const [detail, setDetail] = useState<any>(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    api("/teacher/class").then(setKlass).catch((e) => setErr(e.message));
    api("/teacher/concept-mastery").then(setConcepts).catch(() => {});
    api("/teacher/content-analytics").then(setLessons).catch(() => {});
  }, []);

  async function open(id: number) {
    setDetail(await api(`/teacher/student/${id}`));
    setTimeout(() => document.getElementById("student-detail")?.scrollIntoView({ behavior: "smooth", block: "start" }), 50);
  }

  const n = (one: any, many: any, count: number) => t(count === 1 ? one : many, { n: count });
  const ago = (iso: string | null) => {
    if (!iso) return t("tcNever");
    const d = daysSince(iso);
    return d <= 0 ? t("tcToday") : d === 1 ? t("tcYesterday") : t("tcDaysAgo", { n: d });
  };
  const grade = (g: string | null) => (g === "OL" ? "O/L" : t("tcGrade", { g: g ?? "" }));
  /** Reasons arrive as language-neutral codes from the API so they can be translated. */
  const reasons = (codes: string[], avg: number | null) =>
    codes.map((c) => (c === "no_lessons" ? t("tcNoLessons") : c === "low_score" ? t("tcLowScore", { n: avg ?? 0 }) : c));

  if (err) return (
    <>
      <PageHead title={t("navClass")} eyebrow={t("tcEyebrow")} />
      <div className="card"><Empty icon="school">{err === "Insufficient role" ? t("tcTeachersOnly") : err === "Teacher is not attached to a school" ? t("tcNoSchool") : err}</Empty></div>
    </>
  );
  if (!klass) return <p className="muted">{t("tcLoading")}</p>;

  const sm = klass.summary;
  const needs = klass.students.filter((s: any) => s.at_risk);
  const maxCompletions = Math.max(1, ...lessons.map((l) => l.completions));
  const first = user.name.replace(/^(Mr|Mrs|Ms|Dr)\.?\s+/i, "").split(" ")[0];

  return (
    <>
      <PageHead title={`${t(greetingKey())}, ${first}`} eyebrow={t("tcEyebrow")}>{t("tcSub")}</PageHead>
      <LangCard />

      <div className="grid tight">
        <div className="card tint-brand"><div className="stat"><span className="emoji-tile" style={{ background: "var(--card)" }}><Icon name="cap" size={20} /></span><div><div className="num">{sm.students}</div><div className="lbl">{t("tcStudents")}</div></div></div></div>
        <div className="card tint-sky"><div className="stat"><span className="emoji-tile" style={{ background: "var(--card)" }}><Icon name="checkc" size={20} /></span><div><div className="num">{sm.active_this_week}<small className="muted"> / {sm.students}</small></div><div className="lbl">{t("tcActive")}</div></div></div></div>
        <div className="card tint-sun"><div className="stat"><span className="emoji-tile" style={{ background: "var(--card)" }}><Icon name="target" size={20} /></span><div><div className="num">{sm.avg_score === null ? "–" : `${sm.avg_score}%`}</div><div className="lbl">{t("tcAvgScore")}</div></div></div></div>
        <div className="card tint-lilac"><div className="stat"><span className="emoji-tile" style={{ background: "var(--card)" }}><Icon name="book" size={20} /></span><div><div className="num">{sm.lessons_completed}</div><div className="lbl">{t("tcLessonsDone", { n: sm.minutes_studied })}</div></div></div></div>
      </div>

      <div className="card">
        <h2>{t("tcNeeds")} {needs.length > 0 && <span className="chip bad">{needs.length}</span>}</h2>
        {needs.length === 0 && <Empty icon="sparkles">{t("tcAllGood")}</Empty>}
        <div className="stack">
          {needs.map((s: any) => (
            <div key={s.student_id} className="row between" style={{ flexWrap: "nowrap", gap: 12 }}>
              <div className="row" style={{ flexWrap: "nowrap", minWidth: 0 }}>
                <Avatar name={s.name} />
                <div style={{ minWidth: 0 }}>
                  <strong>{s.name}</strong>
                  <div className="muted" style={{ fontSize: ".82rem" }}>{reasons(s.reason_codes, s.avg_score).join(" · ")}</div>
                </div>
              </div>
              <button className="secondary sm" onClick={() => open(s.student_id)}>{t("tcView")}</button>
            </div>
          ))}
        </div>
      </div>

      <div className="card">
        <h2>{t("tcStudents")}</h2>
        <div className="table-wrap"><table>
          <thead><tr><th>{t("tcStudent")}</th><th>{t("tcLessons")}</th><th>{t("tcQuizzes")}</th><th>{t("tcAvg")}</th><th>{t("tcMastery")}</th><th>{t("tcStreak")}</th><th>{t("tcLastActive")}</th><th /></tr></thead>
          <tbody>
            {klass.students.map((s: any) => (
              <tr key={s.student_id}>
                <td><div className="row" style={{ flexWrap: "nowrap" }}><Avatar name={s.name} small /><strong style={{ whiteSpace: "nowrap" }}>{s.name}</strong>{s.at_risk && <span className="chip bad" style={{ whiteSpace: "nowrap" }}>{t("tcNeeds")}</span>}</div></td>
                <td>{s.lessons_completed}</td><td>{s.quizzes_taken}</td>
                <td>{s.avg_score === null ? <span className="muted">–</span> : <span className={`chip ${scoreChip(s.avg_score)}`}>{s.avg_score}%</span>}</td>
                <td style={{ minWidth: 110 }}>{s.mastery_avg === null ? <span className="muted">–</span> : <Progress pct={s.mastery_avg} sun={s.mastery_avg < 40} />}</td>
                <td>{s.streak > 0 ? <><Icon name="flame" size={14} /> {s.streak}</> : <span className="muted">–</span>}</td>
                <td className="muted" style={{ whiteSpace: "nowrap" }}>{ago(s.last_active)}</td>
                <td><button className="secondary sm" onClick={() => open(s.student_id)}>{t("tcDetails")}</button></td>
              </tr>
            ))}
          </tbody>
        </table></div>
      </div>

      {detail && (
        <div className="card tint-brand" id="student-detail" style={{ scrollMarginTop: 16 }}>
          <div className="row between top">
            <div className="row"><Avatar name={detail.student.name} /><div><h2 style={{ margin: 0 }}>{detail.student.name}</h2>
              <small className="muted">{grade(detail.student.grade)} · {n("tcLessonsWk1", "tcLessonsWk", detail.this_week.lessons_completed)}, {n("tcQuizzesWk1", "tcQuizzesWk", detail.this_week.quizzes_taken)} · {detail.this_week.xp} XP</small></div></div>
            <button className="secondary sm" onClick={() => setDetail(null)}>{t("tcClose")}</button>
          </div>
          {detail.reason_codes.length > 0 && <div className="notice err" style={{ marginTop: 14 }}><span><Icon name="bulb" size={15} /></span><span>{reasons(detail.reason_codes, detail.this_week.avg_score).join(" · ")}</span></div>}
          <h3 style={{ marginTop: 16 }}>{t("tcConceptMastery")}</h3>
          {detail.mastery.length === 0 && <p className="muted">{t("tcNoQuiz")}</p>}
          <div className="stack">
            {detail.mastery.map((m: any) => (
              <div key={m.concept}>
                <div className="row between"><span>{m.concept}</span><small className="muted">{m.mastery}% · {n("tcAttempts1", "tcAttempts", m.attempts)}</small></div>
                <Progress pct={m.mastery} sun={m.mastery < 40} />
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))" }}>
        <div className="card">
          <h2>{t("tcReteach")}</h2>
          <p className="muted" style={{ fontSize: ".85rem" }}>{t("tcReteachSub")}</p>
          {concepts.length === 0 && <Empty icon="layers">{t("tcNoData")}</Empty>}
          <div className="stack">
            {concepts.slice(0, 6).map((c) => (
              <div key={c.concept_id}>
                <div className="row between"><span style={{ fontWeight: 500 }}>{c.concept}</span><small className="muted">{c.avg_mastery}% · {n("tcStudents1", "tcStudentsN", c.students)}</small></div>
                <Progress pct={c.avg_mastery} sun={c.avg_mastery < 50} />
              </div>
            ))}
          </div>
        </div>
        <div className="card">
          <h2>{t("tcLessonAct")}</h2>
          <p className="muted" style={{ fontSize: ".85rem" }}>{t("tcLessonActSub")}</p>
          {lessons.length === 0 && <Empty icon="book">{t("tcNoAct")}</Empty>}
          <div className="stack">
            {lessons.slice(0, 6).map((l) => (
              <div key={l.lesson_id}>
                <div className="row between"><span style={{ fontWeight: 500 }}>{l.name}</span><small className="muted">{n("tcTimes1", "tcTimes", l.completions)}</small></div>
                <Progress pct={(100 * l.completions) / maxCompletions} />
              </div>
            ))}
          </div>
        </div>
      </div>
    </>
  );
}

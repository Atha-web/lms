"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useI18n } from "@/components/Shell";
import { Avatar, Empty, PageHead, Progress, greetingKey } from "@/components/ui";

function ago(iso: string | null) {
  if (!iso) return "never";
  const d = Math.floor((Date.now() - new Date(iso).getTime()) / 86400000);
  return d <= 0 ? "today" : d === 1 ? "yesterday" : `${d} days ago`;
}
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

  if (err) return (
    <>
      <PageHead title="Class overview" eyebrow="Teacher" />
      <div className="card"><Empty emoji="🏫">{err === "Insufficient role" ? "This page is for teachers." : err === "Teacher is not attached to a school" ? "Your account isn't linked to a school yet, so there's no class to show. Ask an administrator to add you to a school." : err}</Empty></div>
    </>
  );
  if (!klass) return <p className="muted">Loading your class…</p>;

  const sm = klass.summary;
  const needs = klass.students.filter((s: any) => s.at_risk);
  const maxCompletions = Math.max(1, ...lessons.map((l) => l.completions));
  const first = user.name.replace(/^(Mr|Mrs|Ms|Dr)\.?\s+/i, "").split(" ")[0];

  return (
    <>
      <PageHead title={`${t(greetingKey())}, ${first}`} eyebrow="Class overview">
        Here's how your students are getting on this week. Start with anyone who needs a hand.
      </PageHead>

      <div className="grid tight">
        <div className="card tint-brand"><div className="stat"><span className="emoji-tile" style={{ background: "var(--card)" }}>🧑‍🎓</span><div><div className="num">{sm.students}</div><div className="lbl">Students</div></div></div></div>
        <div className="card tint-sky"><div className="stat"><span className="emoji-tile" style={{ background: "var(--card)" }}>✅</span><div><div className="num">{sm.active_this_week}<small className="muted"> / {sm.students}</small></div><div className="lbl">Active this week</div></div></div></div>
        <div className="card tint-sun"><div className="stat"><span className="emoji-tile" style={{ background: "var(--card)" }}>🎯</span><div><div className="num">{sm.avg_score === null ? "–" : `${sm.avg_score}%`}</div><div className="lbl">Average quiz score</div></div></div></div>
        <div className="card tint-lilac"><div className="stat"><span className="emoji-tile" style={{ background: "var(--card)" }}>📚</span><div><div className="num">{sm.lessons_completed}</div><div className="lbl">Lessons done · {sm.minutes_studied} min</div></div></div></div>
      </div>

      <div className="card">
        <h2>Needs attention {needs.length > 0 && <span className="chip bad">{needs.length}</span>}</h2>
        {needs.length === 0 && <Empty emoji="🎉">Everyone is on track this week. Lovely!</Empty>}
        <div className="stack">
          {needs.map((s: any) => (
            <div key={s.student_id} className="row between" style={{ flexWrap: "nowrap", gap: 12 }}>
              <div className="row" style={{ flexWrap: "nowrap", minWidth: 0 }}>
                <Avatar name={s.name} />
                <div style={{ minWidth: 0 }}>
                  <strong>{s.name}</strong>
                  <div className="muted" style={{ fontSize: ".82rem" }}>{s.reasons.join(" · ")}</div>
                </div>
              </div>
              <button className="secondary sm" onClick={() => open(s.student_id)}>View</button>
            </div>
          ))}
        </div>
      </div>

      <div className="card">
        <h2>Students</h2>
        <div className="table-wrap"><table>
          <thead><tr><th>Student</th><th>Lessons</th><th>Quizzes</th><th>Avg score</th><th>Mastery</th><th>Streak</th><th>Last active</th><th /></tr></thead>
          <tbody>
            {klass.students.map((s: any) => (
              <tr key={s.student_id}>
                <td><div className="row" style={{ flexWrap: "nowrap" }}><Avatar name={s.name} small /><strong style={{ whiteSpace: "nowrap" }}>{s.name}</strong>{s.at_risk && <span className="chip bad" style={{ whiteSpace: "nowrap" }}>Needs attention</span>}</div></td>
                <td>{s.lessons_completed}</td><td>{s.quizzes_taken}</td>
                <td>{s.avg_score === null ? <span className="muted">–</span> : <span className={`chip ${scoreChip(s.avg_score)}`}>{s.avg_score}%</span>}</td>
                <td style={{ minWidth: 110 }}>{s.mastery_avg === null ? <span className="muted">–</span> : <Progress pct={s.mastery_avg} sun={s.mastery_avg < 40} />}</td>
                <td>{s.streak > 0 ? `🔥 ${s.streak}` : <span className="muted">–</span>}</td>
                <td className="muted" style={{ whiteSpace: "nowrap" }}>{ago(s.last_active)}</td>
                <td><button className="secondary sm" onClick={() => open(s.student_id)}>Details</button></td>
              </tr>
            ))}
          </tbody>
        </table></div>
      </div>

      {detail && (
        <div className="card tint-brand" id="student-detail" style={{ scrollMarginTop: 16 }}>
          <div className="row between top">
            <div className="row"><Avatar name={detail.student.name} /><div><h2 style={{ margin: 0 }}>{detail.student.name}</h2><small className="muted">Grade {detail.student.grade} · {detail.this_week.lessons_completed} {detail.this_week.lessons_completed === 1 ? "lesson" : "lessons"}, {detail.this_week.quizzes_taken} {detail.this_week.quizzes_taken === 1 ? "quiz" : "quizzes"} this week · {detail.this_week.xp} XP</small></div></div>
            <button className="secondary sm" onClick={() => setDetail(null)}>Close</button>
          </div>
          {detail.reasons.length > 0 && <div className="notice err" style={{ marginTop: 14 }}><span>💡</span><span>{detail.reasons.join(". ")}.</span></div>}
          <h3 style={{ marginTop: 16 }}>Concept mastery</h3>
          {detail.mastery.length === 0 && <p className="muted">No quiz data for this student yet.</p>}
          <div className="stack">
            {detail.mastery.map((m: any) => (
              <div key={m.concept}>
                <div className="row between"><span>{m.concept}</span><small className="muted">{m.mastery}% · {m.attempts} attempts</small></div>
                <Progress pct={m.mastery} sun={m.mastery < 40} />
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))" }}>
        <div className="card">
          <h2>What to re-teach</h2>
          <p className="muted" style={{ fontSize: ".85rem" }}>Concepts with the lowest class-average mastery.</p>
          {concepts.length === 0 && <Empty emoji="🧠">Not enough quiz data yet.</Empty>}
          <div className="stack">
            {concepts.slice(0, 6).map((c) => (
              <div key={c.concept_id}>
                <div className="row between"><span style={{ fontWeight: 500 }}>{c.concept}</span><small className="muted">{c.avg_mastery}% · {c.students} students</small></div>
                <Progress pct={c.avg_mastery} sun={c.avg_mastery < 50} />
              </div>
            ))}
          </div>
        </div>
        <div className="card">
          <h2>Lesson activity</h2>
          <p className="muted" style={{ fontSize: ".85rem" }}>How many times each lesson has been completed.</p>
          {lessons.length === 0 && <Empty emoji="📚">No lesson activity yet.</Empty>}
          <div className="stack">
            {lessons.slice(0, 6).map((l) => (
              <div key={l.lesson_id}>
                <div className="row between"><span style={{ fontWeight: 500 }}>{l.name}</span><small className="muted">{l.completions} {l.completions === 1 ? "completion" : "completions"}</small></div>
                <Progress pct={(100 * l.completions) / maxCompletions} />
              </div>
            ))}
          </div>
        </div>
      </div>
    </>
  );
}

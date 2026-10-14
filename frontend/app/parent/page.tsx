"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useI18n } from "@/components/Shell";
import LangCard from "@/components/LangCard";
import { Icon, Avatar, Empty, PageHead, subjectName } from "@/components/ui";

export default function Parent() {
  const { t } = useI18n();
  const [kids, setKids] = useState<any[] | null>(null);
  useEffect(() => { api("/parent/children").then(setKids); }, []);
  if (!kids) return <p className="muted">{t("pcLoading")}</p>;
  return (
    <>
      <PageHead title={t("pcTitle")} eyebrow={t("pcEyebrow")}>{t("pcSub")}</PageHead>
      <LangCard />
      {kids.length === 0 && <div className="card"><Empty icon="users">{t("pcEmpty")}</Empty></div>}
      <div className="grid">
        {kids.map((k) => (
          <div className="card" key={k.student_id}>
            <div className="row" style={{ marginBottom: 14 }}><Avatar name={k.name} /><h2 style={{ margin: 0 }}>{k.name}</h2></div>
            <div className="row" style={{ marginBottom: 12 }}>
              <span className="chip brand"><Icon name="book" size={14} /> {t("pcLessons", { n: k.lessons_completed })}</span>
              <span className="chip sky"><Icon name="file" size={14} /> {t("pcQuizzes", { n: k.quizzes_taken })}</span>
              {k.avg_score !== null && <span className="chip ok"><Icon name="star" size={14} /> {t("pcAvg", { n: k.avg_score })}</span>}
            </div>
            <p className="muted" style={{ margin: 0 }}>{t("pcLine", { m: k.minutes_studied, s: k.streak, x: k.xp })}</p>
            <Today today={k.today} />
          </div>
        ))}
      </div>
    </>
  );
}

type TodayData = { date: string; lessons: { name: string; subject: string | null; at: string }[]; quizzes: { title: string; score: number; max_score: number; pct: number; at: string }[] };

/** What the child finished today: the lessons completed and the quiz scores. */
function Today({ today }: { today: TodayData }) {
  const { t } = useI18n();
  const empty = today.lessons.length === 0 && today.quizzes.length === 0;
  return (
    <div className="today">
      <h3 style={{ margin: "16px 0 8px", fontSize: ".95rem" }}>{t("pcToday")}</h3>
      {empty && <p className="muted" style={{ margin: 0 }}>{t("pcNoneToday")}</p>}
      {today.lessons.length > 0 && (
        <>
          <small className="muted">{t("pcLessonsToday", { n: today.lessons.length })}</small>
          <ul className="today-list">
            {today.lessons.map((l, i) => (
              <li key={i}><Icon name="checkc" size={15} /><span>{l.name}{l.subject && <small className="muted"> · {subjectName(l.subject, t)}</small>}</span><small className="muted">{l.at}</small></li>
            ))}
          </ul>
        </>
      )}
      {today.quizzes.length > 0 && (
        <>
          <small className="muted">{t("pcQuizzesToday", { n: today.quizzes.length })}</small>
          <ul className="today-list">
            {today.quizzes.map((q, i) => (
              <li key={i}>
                <Icon name="file" size={15} /><span>{q.title}</span>
                <span className={`chip ${q.pct >= 75 ? "ok" : q.pct >= 50 ? "sun" : "bad"}`}>{q.score}/{q.max_score} · {q.pct}%</span>
                <small className="muted">{q.at}</small>
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}

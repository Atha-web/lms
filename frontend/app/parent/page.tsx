"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useI18n } from "@/components/Shell";
import LangCard from "@/components/LangCard";
import { Icon, Avatar, Empty, PageHead } from "@/components/ui";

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
          </div>
        ))}
      </div>
    </>
  );
}

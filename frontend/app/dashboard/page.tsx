"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useI18n } from "@/components/Shell";
import LangCard from "@/components/LangCard";
import ParentLinkCard from "@/components/ParentLinkCard";
import { Avatar, Empty, Icon, Progress, greetingKey, subjectOf } from "@/components/ui";

const ACTIONS = [
  ["/practice", "target", "actPractice", "actPracticeSub", "tint-brand"],
  ["/tutor", "chat", "actTutor", "actTutorSub", "tint-sky"],
  ["/cards", "cards", "actCards", "actCardsSub", "tint-sun"],
  ["/exam-papers", "file", "actPapers", "actPapersSub", "tint-coral"],
] as const;

const NEXT = { advance: "nextAdvance", review_prerequisites: "nextReview", keep_practising: "nextKeep" } as const;

export default function Dashboard() {
  const { user, t } = useI18n();
  const [stats, setStats] = useState<any>(null);
  const [enr, setEnr] = useState<any[] | null>(null);
  const [mastery, setMastery] = useState<any[] | null>(null);
  const [board, setBoard] = useState<any>(null);

  useEffect(() => {
    api("/me/stats").then(setStats).catch(() => {});
    api("/enrollments").then(setEnr).catch(() => setEnr([]));
    api("/mastery").then(setMastery).catch(() => setMastery([]));
    api("/leaderboard").then(setBoard).catch(() => {});
  }, []);

  const first = user.name.split(" ")[0];
  const levelPct = stats?.next_level_xp ? (100 * stats.xp) / stats.next_level_xp : 100;

  return (
    <>
      <div className="page-head">
        <div className="eyebrow">{t(greetingKey())}</div>
        <h1>{t("hi", { name: first })}</h1>
        <p>{t("hiSub")}</p>
      </div>

      <LangCard />

      {stats && (
        <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(230px, 1fr))" }}>
          <div className="card tint-brand">
            <div className="stat"><span className="emoji-tile" style={{ background: "var(--card)" }}><Icon name="trend" size={20} /></span>
              <div><div className="lbl">{t("level")} {stats.level}</div><div className="num" style={{ fontSize: "1.05rem" }}>{stats.title}</div></div></div>
            <div style={{ margin: "14px 0 6px" }}><Progress pct={levelPct} /></div>
            <small className="muted">{stats.next_level_xp ? t("nextLevel", { xp: stats.xp, n: Math.max(0, stats.next_level_xp - stats.xp) }) : t("topLevel", { xp: stats.xp })}</small>
          </div>
          <div className="card tint-sun">
            <div className="stat"><span className="emoji-tile" style={{ background: "var(--card)" }}><Icon name="flame" size={20} /></span>
              <div><div className="num">{stats.streak} {stats.streak === 1 ? t("day") : t("days")}</div><div className="lbl">{t("streak")}</div></div></div>
            <small className="muted" style={{ display: "block", marginTop: 12 }}>{stats.streak > 0 ? t("streakBest", { n: stats.longest_streak }) : t("streakStart")}</small>
          </div>
          <div className="card tint-lilac">
            <div className="stat"><span className="emoji-tile" style={{ background: "var(--card)" }}><Icon name="award" size={20} /></span>
              <div><div className="num">{stats.badges.length}</div><div className="lbl">{t("badges")}</div></div></div>
            <div className="row" style={{ marginTop: 10, gap: 6 }}>{stats.badges.length ? stats.badges.map((b: any) => <span key={b.code ?? b.name} className="chip" title={b.name}><Icon name="award" size={14} /> {b.name}</span>) : <small className="muted">{t("firstBadge")}</small>}</div>
          </div>
        </div>
      )}

      <div className="grid tight">
        {ACTIONS.map(([href, icon, title, sub, tint]) => (
          <Link key={href} href={href} className={`card lift ${tint}`} style={{ textDecoration: "none", color: "var(--fg)" }}>
            <div style={{ color: "var(--brand-deep)", marginBottom: 10 }}><Icon name={icon} size={26} /></div>
            <strong>{t(title)}</strong><div className="muted" style={{ fontSize: ".85rem" }}>{t(sub)}</div>
          </Link>
        ))}
      </div>

      <div className="card">
        <div className="row between"><h2>{t("mySubjects")}</h2><Link href="/courses" className="chip brand" style={{ textDecoration: "none" }}>{t("browseAll")}</Link></div>
        {enr && enr.length === 0 && <Empty icon="leaf">{t("noSubjects")} <Link href="/courses">{t("pickOne")}</Link></Empty>}
        <div className="stack">
          {enr?.map((e) => {
            const s = subjectOf(e.subject);
            return (
              <div key={e.subject} className="row" style={{ flexWrap: "nowrap", gap: 14 }}>
                <span className="emoji-tile"><Icon name={s.icon} size={20} /></span>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div className="row between"><strong>{e.name}</strong><small className="muted">{e.lessons_completed}/{e.lessons_total} {t("lessons")}</small></div>
                  <Progress pct={e.progress_pct} />
                </div>
              </div>
            );
          })}
        </div>
      </div>

      <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))" }}>
        <div className="card">
          <h2>{t("howDoing")}</h2>
          {mastery && mastery.length === 0 && <Empty icon="layers">{t("masteryEmpty")}</Empty>}
          <div className="stack">
            {mastery?.map((m) => (
              <div key={m.concept_id}>
                <div className="row between"><span style={{ fontWeight: 500 }}>{m.concept}</span><small className="muted">{Math.round(m.mastery * 100)}%</small></div>
                <Progress pct={m.mastery * 100} sun={m.mastery < 0.5} />
                <small className="muted">{t(NEXT[m.next_action as keyof typeof NEXT] ?? "nextKeep")}</small>
              </div>
            ))}
          </div>
        </div>

        {board && (
          <div className="card">
            <h2><Icon name="trophy" size={20} /> {t("topLearners")}</h2>
            {board.private_mode ? <p className="muted">{t("privateMode")}</p> : (
              <div className="stack">
                {board.entries.map((r: any, i: number) => (
                  <div key={r.user_id} className="row" style={{ flexWrap: "nowrap" }}>
                    <span style={{ width: 22, fontWeight: 700, color: i === 0 ? "var(--sun)" : "var(--muted)" }}>{i + 1}</span>
                    <Avatar name={r.name} small /><span style={{ flex: 1 }}>{r.name}</span><span className="chip sun">{r.xp} XP</span>
                  </div>
                ))}
                {board.entries.length === 0 && <Empty icon="star">{t("firstOnBoard")}</Empty>}
              </div>
            )}
          </div>
        )}
      </div>
      {user.role === "student" && <ParentLinkCard />}
    </>
  );
}

"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useI18n } from "@/components/Shell";
import { LANGS } from "@/lib/i18n";
import { Avatar, Empty, Icon, Progress, greetingKey, subjectOf } from "@/components/ui";

const ACTIONS = [
  ["/practice", "target", "actPractice", "actPracticeSub", "tint-brand"],
  ["/tutor", "chat", "actTutor", "actTutorSub", "tint-sky"],
  ["/cards", "cards", "actCards", "actCardsSub", "tint-sun"],
  ["/exam-papers", "file", "actPapers", "actPapersSub", "tint-coral"],
] as const;

const NEXT = { advance: "nextAdvance", review_prerequisites: "nextReview", keep_practising: "nextKeep" } as const;

export default function Dashboard() {
  const { user, lang, setLang, t } = useI18n();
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

      <div className="card row between" style={{ padding: "12px 18px", gap: 12 }}>
        <div style={{ minWidth: 0 }}>
          <strong style={{ fontSize: ".92rem" }}>{t("langCardTitle")}</strong>
          <div className="muted" style={{ fontSize: ".78rem" }}>{t("langCardSub")}</div>
        </div>
        <div className="lang-cards" role="radiogroup" aria-label={t("language")}>
          {LANGS.map((l) => (
            <label key={l.code} className="lang-card">
              <input type="radio" name="lang" checked={lang === l.code} onChange={() => setLang(l.code)} />
              {l.native}
            </label>
          ))}
        </div>
      </div>

      {stats && (
        <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(230px, 1fr))" }}>
          <div className="card tint-brand">
            <div className="stat"><span className="emoji-tile" style={{ background: "var(--card)" }}>🏅</span>
              <div><div className="lbl">{t("level")} {stats.level}</div><div className="num" style={{ fontSize: "1.05rem" }}>{stats.title}</div></div></div>
            <div style={{ margin: "14px 0 6px" }}><Progress pct={levelPct} /></div>
            <small className="muted">{stats.next_level_xp ? t("nextLevel", { xp: stats.xp, n: Math.max(0, stats.next_level_xp - stats.xp) }) : t("topLevel", { xp: stats.xp })}</small>
          </div>
          <div className="card tint-sun">
            <div className="stat"><span className="emoji-tile" style={{ background: "var(--card)" }}>🔥</span>
              <div><div className="num">{stats.streak} {stats.streak === 1 ? t("day") : t("days")}</div><div className="lbl">{t("streak")}</div></div></div>
            <small className="muted" style={{ display: "block", marginTop: 12 }}>{stats.streak > 0 ? t("streakBest", { n: stats.longest_streak }) : t("streakStart")}</small>
          </div>
          <div className="card tint-lilac">
            <div className="stat"><span className="emoji-tile" style={{ background: "var(--card)" }}>🎖️</span>
              <div><div className="num">{stats.badges.length}</div><div className="lbl">{t("badges")}</div></div></div>
            <div style={{ fontSize: "1.5rem", marginTop: 10, letterSpacing: 4 }}>{stats.badges.map((b: any) => b.icon).join(" ") || <small className="muted" style={{ letterSpacing: 0 }}>{t("firstBadge")}</small>}</div>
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
        {enr && enr.length === 0 && <Empty emoji="🌱">{t("noSubjects")} <Link href="/courses">{t("pickOne")}</Link></Empty>}
        <div className="stack">
          {enr?.map((e) => {
            const s = subjectOf(e.subject);
            return (
              <div key={e.subject} className="row" style={{ flexWrap: "nowrap", gap: 14 }}>
                <span className="emoji-tile">{s.emoji}</span>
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
          {mastery && mastery.length === 0 && <Empty emoji="🧠">{t("masteryEmpty")}</Empty>}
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
            <h2>{t("topLearners")} 🏆</h2>
            {board.private_mode ? <p className="muted">{t("privateMode")}</p> : (
              <div className="stack">
                {board.entries.map((r: any, i: number) => (
                  <div key={r.user_id} className="row" style={{ flexWrap: "nowrap" }}>
                    <span style={{ width: 22, fontWeight: 700, color: i === 0 ? "var(--sun)" : "var(--muted)" }}>{i + 1}</span>
                    <Avatar name={r.name} small /><span style={{ flex: 1 }}>{r.name}</span><span className="chip sun">{r.xp} XP</span>
                  </div>
                ))}
                {board.entries.length === 0 && <Empty emoji="🌟">{t("firstOnBoard")}</Empty>}
              </div>
            )}
          </div>
        )}
      </div>
    </>
  );
}

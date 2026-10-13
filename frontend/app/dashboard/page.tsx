"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useUser } from "@/components/Shell";
import { Avatar, Empty, Icon, Progress, greeting, subjectOf } from "@/components/ui";

const ACTIONS = [
  ["/practice", "target", "Practise", "Try a quick quiz", "tint-brand"],
  ["/tutor", "chat", "Ask the tutor", "Stuck? Just ask", "tint-sky"],
  ["/cards", "cards", "Flashcards", "Quick memory boost", "tint-sun"],
  ["/exam-papers", "file", "Model papers", "Full practice papers", "tint-coral"],
] as const;

const NEXT: Record<string, string> = { advance: "Ready for the next step 🚀", review_prerequisites: "Revisit the basics first", keep_practising: "Keep practising" };

export default function Dashboard() {
  const user = useUser();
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
        <div className="eyebrow">{greeting()}</div>
        <h1>Hi {first}, ready to learn something new? ✨</h1>
        <p>Small steps every day add up. Pick something below to get going.</p>
      </div>

      {stats && (
        <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(230px, 1fr))" }}>
          <div className="card tint-brand">
            <div className="stat"><span className="emoji-tile" style={{ background: "var(--card)" }}>🏅</span>
              <div><div className="lbl">Level {stats.level}</div><div className="num" style={{ fontSize: "1.2rem" }}>{stats.title}</div></div></div>
            <div style={{ margin: "14px 0 6px" }}><Progress pct={levelPct} /></div>
            <small className="muted">{stats.xp} XP{stats.next_level_xp ? ` · ${Math.max(0, stats.next_level_xp - stats.xp)} to the next level` : " · top level reached!"}</small>
          </div>
          <div className="card tint-sun">
            <div className="stat"><span className="emoji-tile" style={{ background: "var(--card)" }}>🔥</span>
              <div><div className="num">{stats.streak} {stats.streak === 1 ? "day" : "days"}</div><div className="lbl">Study streak</div></div></div>
            <small className="muted" style={{ display: "block", marginTop: 12 }}>{stats.streak > 0 ? `Your best is ${stats.longest_streak}. Keep it burning!` : "Complete a lesson today to start your streak."}</small>
          </div>
          <div className="card tint-lilac">
            <div className="stat"><span className="emoji-tile" style={{ background: "var(--card)" }}>🎖️</span>
              <div><div className="num">{stats.badges.length}</div><div className="lbl">Badges earned</div></div></div>
            <div style={{ fontSize: "1.5rem", marginTop: 10, letterSpacing: 4 }}>{stats.badges.map((b: any) => b.icon).join(" ") || <small className="muted" style={{ letterSpacing: 0 }}>Your first badge is waiting.</small>}</div>
          </div>
        </div>
      )}

      <div className="grid tight">
        {ACTIONS.map(([href, icon, title, sub, tint]) => (
          <Link key={href} href={href} className={`card lift ${tint}`} style={{ textDecoration: "none", color: "var(--fg)" }}>
            <div style={{ color: "var(--brand-deep)", marginBottom: 10 }}><Icon name={icon} size={26} /></div>
            <strong>{title}</strong><div className="muted" style={{ fontSize: ".85rem" }}>{sub}</div>
          </Link>
        ))}
      </div>

      <div className="card">
        <div className="row between"><h2>My subjects</h2><Link href="/courses" className="chip brand" style={{ textDecoration: "none" }}>Browse all →</Link></div>
        {enr && enr.length === 0 && <Empty emoji="🌱">You haven't joined a subject yet. <Link href="/courses">Pick one to begin.</Link></Empty>}
        <div className="stack">
          {enr?.map((e) => {
            const s = subjectOf(e.subject);
            return (
              <div key={e.subject} className="row" style={{ flexWrap: "nowrap", gap: 14 }}>
                <span className="emoji-tile">{s.emoji}</span>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div className="row between"><strong>{e.name}</strong><small className="muted">{e.lessons_completed}/{e.lessons_total} lessons</small></div>
                  <Progress pct={e.progress_pct} />
                </div>
              </div>
            );
          })}
        </div>
      </div>

      <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))" }}>
        <div className="card">
          <h2>How you're doing</h2>
          {mastery && mastery.length === 0 && <Empty emoji="🧠">Take a quick quiz and we'll show how well you know each idea.</Empty>}
          <div className="stack">
            {mastery?.map((m) => (
              <div key={m.concept_id}>
                <div className="row between"><span style={{ fontWeight: 500 }}>{m.concept}</span><small className="muted">{Math.round(m.mastery * 100)}%</small></div>
                <Progress pct={m.mastery * 100} sun={m.mastery < 0.5} />
                <small className="muted">{NEXT[m.next_action] ?? "Keep practising"}</small>
              </div>
            ))}
          </div>
        </div>

        {board && (
          <div className="card">
            <h2>Top learners 🏆</h2>
            {board.private_mode ? <p className="muted">Private mode is on, so your name stays hidden.</p> : (
              <div className="stack">
                {board.entries.map((r: any, i: number) => (
                  <div key={r.user_id} className="row" style={{ flexWrap: "nowrap" }}>
                    <span style={{ width: 22, fontWeight: 700, color: i === 0 ? "var(--sun)" : "var(--muted)" }}>{i + 1}</span>
                    <Avatar name={r.name} small /><span style={{ flex: 1 }}>{r.name}</span><span className="chip sun">{r.xp} XP</span>
                  </div>
                ))}
                {board.entries.length === 0 && <Empty emoji="🌟">Be the first on the board!</Empty>}
              </div>
            )}
          </div>
        )}
      </div>
    </>
  );
}

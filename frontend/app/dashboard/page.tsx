"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useUser } from "@/components/Shell";

export default function Dashboard() {
  const user = useUser();
  const [stats, setStats] = useState<any>(null);
  const [enr, setEnr] = useState<any[]>([]);
  const [mastery, setMastery] = useState<any[]>([]);
  const [board, setBoard] = useState<any>(null);

  useEffect(() => {
    api("/me/stats").then(setStats);
    api("/enrollments").then(setEnr);
    api("/mastery").then(setMastery);
    api("/leaderboard").then(setBoard);
  }, []);

  return (
    <>
      <h1>Welcome, {user.name}</h1>
      {stats && (
        <div className="grid">
          <div className="card"><div className="muted">Level {stats.level}</div><h2>{stats.title}</h2>
            <div className="bar"><i style={{ width: `${stats.next_level_xp ? Math.min(100, (100 * stats.xp) / stats.next_level_xp) : 100}%` }} /></div>
            <small className="muted">{stats.xp} XP{stats.next_level_xp ? ` / ${stats.next_level_xp}` : ""}</small></div>
          <div className="card"><div className="muted">Study streak</div><h2>🔥 {stats.streak} days</h2><small className="muted">Best: {stats.longest_streak}</small></div>
          <div className="card"><div className="muted">Badges</div><h2>{stats.badges.map((b: any) => b.icon).join(" ") || "—"}</h2></div>
        </div>
      )}
      <div className="card">
        <h2>My subjects</h2>
        {enr.length === 0 && <p className="muted">Not enrolled yet. <Link href="/courses">Pick a subject</Link>.</p>}
        {enr.map((e) => (
          <div key={e.subject}><strong>{e.name}</strong> <span className="muted">{e.lessons_completed}/{e.lessons_total} lessons</span>
            <div className="bar"><i style={{ width: `${e.progress_pct}%` }} /></div></div>
        ))}
      </div>
      <div className="card">
        <h2>Concept mastery</h2>
        {mastery.length === 0 && <p className="muted">Take a quiz to start tracking mastery.</p>}
        <table><tbody>
          {mastery.map((m) => (
            <tr key={m.concept_id}><td>{m.concept}</td><td>{Math.round(m.mastery * 100)}%</td>
              <td className="muted">{m.next_action === "advance" ? "Ready to advance" : m.next_action === "review_prerequisites" ? "Review prerequisites" : "Keep practising"}</td></tr>
          ))}
        </tbody></table>
      </div>
      {board && (
        <div className="card">
          <h2>Leaderboard</h2>
          {board.private_mode ? <p className="muted">Private mode is on.</p> : (
            <ol>{board.entries.map((r: any) => <li key={r.user_id}>{r.name} — {r.xp} XP</li>)}</ol>
          )}
        </div>
      )}
    </>
  );
}

"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { Avatar, Empty, PageHead } from "@/components/ui";

export default function Parent() {
  const [kids, setKids] = useState<any[] | null>(null);
  useEffect(() => { api("/parent/children").then(setKids); }, []);
  if (!kids) return <p className="muted">Loading…</p>;
  return (
    <>
      <PageHead title="This week" eyebrow="Your children">A quick look at how each child is getting on. Cheer them on. 👏</PageHead>
      {kids.length === 0 && <div className="card"><Empty emoji="👨‍👩‍👧">No linked students yet. Ask your child to link your phone number from their account.</Empty></div>}
      <div className="grid">
        {kids.map((k) => (
          <div className="card" key={k.student_id}>
            <div className="row" style={{ marginBottom: 14 }}><Avatar name={k.name} /><h2 style={{ margin: 0 }}>{k.name}</h2></div>
            <div className="row" style={{ marginBottom: 12 }}>
              <span className="chip brand">📚 {k.lessons_completed} lessons</span>
              <span className="chip sky">📝 {k.quizzes_taken} quizzes</span>
              {k.avg_score !== null && <span className="chip ok">⭐ avg {k.avg_score}%</span>}
            </div>
            <p className="muted" style={{ margin: 0 }}>{k.minutes_studied} minutes studied · 🔥 {k.streak}-day streak · {k.xp} XP</p>
          </div>
        ))}
      </div>
    </>
  );
}

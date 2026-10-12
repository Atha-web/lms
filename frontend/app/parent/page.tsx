"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

export default function Parent() {
  const [kids, setKids] = useState<any[] | null>(null);
  useEffect(() => { api("/parent/children").then(setKids); }, []);
  if (!kids) return <p className="muted">Loading…</p>;
  return (
    <>
      <h1>This week</h1>
      {kids.length === 0 && <p className="muted">No linked students yet. Ask your child to link your phone number from their account.</p>}
      <div className="grid">
        {kids.map((k) => (
          <div className="card" key={k.student_id}>
            <h2>{k.name}</h2>
            <p>{k.lessons_completed} lessons · {k.quizzes_taken} quizzes{k.avg_score !== null && ` · avg ${k.avg_score}%`}</p>
            <p className="muted">{k.minutes_studied} min studied · 🔥 {k.streak}-day streak · {k.xp} XP</p>
          </div>
        ))}
      </div>
    </>
  );
}

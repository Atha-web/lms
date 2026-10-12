"use client";
import { useParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";

export default function Lesson() {
  const { id } = useParams<{ id: string }>();
  const [lesson, setLesson] = useState<any>(null);
  const [res, setRes] = useState<any>(null);
  const started = useRef(0);

  useEffect(() => {
    started.current = Date.now();
    api(`/lessons/${id}`).then(setLesson);
  }, [id]);

  async function complete() {
    setRes(await api(`/lessons/${id}/complete`, { method: "POST", json: { time_spent_seconds: Math.round((Date.now() - started.current) / 1000) } }));
  }
  if (!lesson) return <p className="muted">Loading…</p>;
  return (
    <div className="card">
      <h1>{lesson.name}</h1>
      <p className="muted">Available in: {lesson.languages.join(", ")}</p>
      <p style={{ whiteSpace: "pre-wrap" }}>{lesson.body}</p>
      <button onClick={complete}>Mark complete</button>
      {res && <p className="ok">+{res.xp_awarded} XP · streak {res.streak}{res.new_badges.length ? ` · new badge: ${res.new_badges.join(", ")}` : ""}</p>}
    </div>
  );
}

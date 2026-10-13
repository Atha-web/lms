"use client";
import { useParams } from "next/navigation";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { useI18n } from "@/components/Shell";

export default function Lesson() {
  const { id } = useParams<{ id: string }>();
  const { lang, t } = useI18n();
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
  if (!lesson) return <p className="muted">Opening your lesson…</p>;
  return (
    <div style={{ maxWidth: 720 }}>
      <Link href="/courses" className="chip" style={{ textDecoration: "none", marginBottom: 14 }}>← Back to courses</Link>
      <div className="page-head"><div className="eyebrow">Lesson</div><h1>{lesson.name}</h1>
        <div className="row">{lesson.languages.map((l: string) => <span key={l} className="chip brand">{l}</span>)}</div></div>
      {!lesson.languages.includes(lang) && <div className="notice"><span>🌐</span><span>{t("lessonNotInLang")}</span></div>}
      <div className="card" style={{ padding: 28 }}>
        <p style={{ whiteSpace: "pre-wrap", fontSize: ".93rem", lineHeight: 1.75, margin: 0 }}>{lesson.body}</p>
      </div>
      {res ? (
        <div className="card tint-sun" role="status">
          <h2>Nicely done! 🎉</h2>
          <p style={{ margin: 0 }}>+{res.xp_awarded} XP · {res.streak}-day streak{res.new_badges.length ? ` · new badge: ${res.new_badges.join(", ")}` : ""}</p>
        </div>
      ) : <button onClick={complete} style={{ padding: "13px 26px" }}>I've finished this lesson ✓</button>}
    </div>
  );
}

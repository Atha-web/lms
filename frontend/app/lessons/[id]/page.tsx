"use client";
import { useParams } from "next/navigation";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { useI18n } from "@/components/Shell";
import { Icon } from "@/components/ui";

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
  if (!lesson) return <p className="muted">{t("lOpening")}</p>;
  return (
    <div style={{ maxWidth: 720 }}>
      <Link href="/courses" className="chip" style={{ textDecoration: "none", marginBottom: 14 }}>{t("lBack")}</Link>
      <div className="page-head"><div className="eyebrow">{t("lEyebrow")}</div><h1>{lesson.name}</h1>
        <div className="row">{lesson.languages.map((l: string) => <span key={l} className="chip brand">{l}</span>)}</div></div>
      {!lesson.languages.includes(lang) && <div className="notice"><span><Icon name="globe" size={15} /></span><span>{t("lessonNotInLang")}</span></div>}
      <div className="card" style={{ padding: 28 }}>
        <p style={{ whiteSpace: "pre-wrap", fontSize: ".93rem", lineHeight: 1.75, margin: 0 }}>{lesson.body}</p>
      </div>
      {res ? (
        <div className="card tint-sun" role="status">
          <h2>{t("lDone")}</h2>
          <p style={{ margin: 0 }}>{t("lResult", { xp: res.xp_awarded, s: res.streak })}{res.new_badges.length ? ` · ${t("lBadge", { b: res.new_badges.join(", ") })}` : ""}</p>
        </div>
      ) : <button onClick={complete} style={{ padding: "13px 26px" }}>{t("lFinish")}</button>}
    </div>
  );
}

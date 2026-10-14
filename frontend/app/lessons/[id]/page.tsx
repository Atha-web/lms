"use client";
import { useParams } from "next/navigation";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { useI18n } from "@/components/Shell";
import { Icon } from "@/components/ui";
import LessonBody from "@/components/LessonBody";
import { LANGS } from "@/lib/i18n";

export default function Lesson() {
  const { id } = useParams<{ id: string }>();
  const { lang } = useI18n();
  return <LessonView key={`${id}-${lang}`} id={id} />; // a new lesson or language remounts the view, which refetches it
}

function LessonView({ id }: { id: string }) {
  const { lang, t } = useI18n();
  const [lesson, setLesson] = useState<any>(null);
  const [res, setRes] = useState<any>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const started = useRef(0);

  useEffect(() => {
    started.current = Date.now();
    api(`/lessons/${id}`).then(setLesson).catch((e) => setErr(e.message));
    window.scrollTo({ top: 0 });
  }, [id]);

  async function complete() {
    setBusy(true); setErr("");
    try {
      const r = await api(`/lessons/${id}/complete`, { method: "POST", json: { time_spent_seconds: Math.round((Date.now() - started.current) / 1000) } });
      setRes(r);
      setLesson((l: any) => ({ ...l, completed: true }));
    } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  }

  if (err && !lesson) return <div className="notice err" role="alert"><Icon name="alert" size={15} /> {err}</div>;
  if (!lesson) return <p className="muted">{t("lOpening")}</p>;
  const done = lesson.completed || !!res;
  return (
    <div style={{ maxWidth: 720 }}>
      <Link href="/courses" className="chip" style={{ textDecoration: "none", marginBottom: 14 }}>{t("lBack")}</Link>
      <div className="page-head"><div className="eyebrow">{t("lEyebrow")}</div><h1>{lesson.name}</h1>
        <div className="row">
          {lesson.languages.map((l: string) => <span key={l} className="chip brand">{LANGS.find((x) => x.code === l)?.native ?? l}</span>)}
          {done && <span className="chip ok"><Icon name="check" size={13} /> {t("lCompleted")}</span>}
        </div></div>
      {!lesson.languages.includes(lang) && <div className="notice"><span><Icon name="globe" size={16} /></span><span>{t("lessonNotInLang")}</span></div>}
      <div className="card" style={{ padding: 28 }}>
        <LessonBody text={lesson.body} />
      </div>
      {err && <div className="notice err" role="alert"><Icon name="alert" size={15} /> {err}</div>}
      {done ? (
        <div className="card tint-sun" role="status">
          <h2 style={{ display: "flex", alignItems: "center", gap: 8 }}><Icon name="checkc" size={20} /> {res ? t("lDone") : t("lCompleted")}</h2>
          {res && res.first_time && <p style={{ margin: "0 0 12px" }}>{t("lResult", { xp: res.xp_awarded, s: res.streak })}{res.new_badges.length ? ` · ${t("lBadge", { b: res.new_badges.join(", ") })}` : ""}</p>}
          <div className="row">
            {lesson.next
              ? <Link href={`/lessons/${lesson.next.id}`} className="btn-link">{t("lNext")}: {lesson.next.name} →</Link>
              : <span className="muted">{t("lEnd")}</span>}
            <Link href="/courses" className="btn-link secondary">{t("lBack")}</Link>
          </div>
        </div>
      ) : <button onClick={complete} disabled={busy} style={{ padding: "13px 26px" }}><Icon name="check" size={16} /> {busy ? t("qChecking") : t("lMark")}</button>}
    </div>
  );
}

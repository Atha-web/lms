"use client";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useI18n } from "@/components/Shell";
import { Icon, Empty, PageHead, Progress, subjectName, subjectOf } from "@/components/ui";

export default function Courses() {
  const { t, user, lang } = useI18n();
  const [subjects, setSubjects] = useState<any[]>([]);
  const [enrolled, setEnrolled] = useState<any[]>([]);
  const [sel, setSel] = useState<string>("");
  const [mods, setMods] = useState<any[]>([]);
  const [open, setOpen] = useState<number | null>(null); // the topic whose lessons are showing
  const [lessons, setLessons] = useState<Record<number, any[]>>({});
  const [just, setJust] = useState(false); // just joined: show what to do next
  const [grade, setGrade] = useState("");
  const [err, setErr] = useState("");
  const [prog, setProg] = useState<Record<string, { total: number; done: number }>>({});

  const loadEnrolled = useCallback(() => api("/enrollments").then(setEnrolled).catch(() => setEnrolled([])), []);
  useEffect(() => { api("/subjects").then((s) => { setSubjects(s); const own = user.grade === "OL" ? s.find((x: any) => x.slug === "ol-business-accounting") : null; if (own || s[0]) setSel((own ?? s[0]).slug); }); loadEnrolled(); }, [loadEnrolled, user.grade]);
  useEffect(() => {
    if (!sel) return;
    api(`/subjects/${sel}/modules?lang=${lang}`).then(setMods);
    api(`/subjects/${sel}/progress`).then(setProg).catch(() => setProg({}));
  }, [sel, lang]);

  const mine = enrolled.find((e) => e.subject === sel);
  const s = subjectOf(sel);

  /** Opens (or closes) a topic and shows its lessons right under it. */
  async function toggle(id: number) {
    if (open === id) { setOpen(null); return; }
    setOpen(id);
    if (!lessons[id]) {
      try { const tp = await api(`/topics/${id}`); setLessons((l) => ({ ...l, [id]: tp.lessons })); } catch (e: any) { setErr(e.message); }
    }
  }
  function startHere() {
    const first = mods.filter((m) => !grade || m.grade === grade)[0]?.topics[0];
    if (!first) return;
    toggle(first.id).then(() => setTimeout(() => document.getElementById(`topic-${first.id}`)?.scrollIntoView({ behavior: "smooth", block: "center" }), 150));
  }
  async function enroll() {
    setErr("");
    try {
      await api("/enrollments", { method: "POST", json: { subject_slug: sel } });
      await loadEnrolled();
      setJust(true);
      startHere();
    } catch (e: any) { setErr(e.message); }
  }

  const grades = [...new Set(mods.map((m) => m.grade))];
  return (
    <>
      <PageHead title={t("navLearn")} eyebrow={t("cEyebrow")}>{t("cSub")}</PageHead>
      <div className="seg" role="tablist">
        {subjects.map((x) => (
          <button key={x.slug} role="tab" aria-selected={sel === x.slug} className={sel === x.slug ? "on" : ""}
            onClick={() => { setSel(x.slug); setOpen(null); setJust(false); setGrade(""); }}><Icon name={subjectOf(x.slug).icon} size={15} /> {subjectName(x.slug, t)}</button>
        ))}
      </div>
      {err && <div className="notice err" role="alert"><Icon name="alert" size={15} /> {err}</div>}

      {sel && (
        <div className={`card ${s.tint}`}>
          <div className="row between">
            <div className="row">
              <span className="emoji-tile" style={{ background: "var(--card)" }}><Icon name={s.icon} size={20} /></span>
              <div><h2 style={{ margin: 0 }}>{subjectName(sel, t)}</h2><small className="muted">{t("cModules", { n: mods.length })}</small></div>
            </div>
            {mine
              ? <button onClick={startHere}>{mine.lessons_completed > 0 ? t("cContinue") : t("cStart")}</button>
              : <button onClick={enroll}>{t("cJoin")}</button>}
          </div>
          {mine && (
            <div style={{ marginTop: 14 }}>
              <Progress pct={mine.progress_pct} />
              <small className="muted">{t("cProgress", { a: mine.lessons_completed, b: mine.lessons_total })}</small>
            </div>
          )}
          {just && <div className="notice" style={{ marginTop: 14, marginBottom: 0, background: "var(--card)" }} role="status"><Icon name="checkc" size={16} /><span>{t("cJoinedNext")}</span></div>}
        </div>
      )}

      {grades.length > 1 && (
        <div className="chips" style={{ margin: "4px 0 12px" }}>
          <button className={`chip${grade === "" ? " brand" : ""}`} onClick={() => setGrade("")}>{t("cAllGrades")}</button>
          {grades.map((g: any) => <button key={g} className={`chip${grade === g ? " brand" : ""}`} onClick={() => setGrade(g)}>{g === "OL" ? "O/L" : t("tcGrade", { g })}</button>)}
        </div>
      )}

      <div className="grid">
        {mods.filter((m) => !grade || m.grade === grade).map((m) => (
          <div className="card" key={m.id}>
            <span className="chip">{m.grade === "OL" ? "O/L" : t("tcGrade", { g: m.grade })}</span>
            <h3 style={{ margin: "10px 0" }}>{m.name}</h3>
            <div className="stack">
              {m.topics.map((x: any) => (
                <div key={x.id} id={`topic-${x.id}`}>
                  <button className={`secondary sm topic-btn${open === x.id ? " open" : ""}`} aria-expanded={open === x.id} onClick={() => toggle(x.id)}>
                    <span className="topic-name">{prog[x.id]?.total > 0 && prog[x.id].done === prog[x.id].total && <Icon name="checkc" size={15} />}{x.name}</span>
                    {prog[x.id]?.total > 0 && <small className="topic-count">{prog[x.id].done}/{prog[x.id].total}</small>}<span aria-hidden className="arrow">→</span>
                  </button>
                  {open === x.id && (
                    <div className="topic-lessons">
                      {!lessons[x.id] && <small className="muted">{t("loading")}</small>}
                      {lessons[x.id]?.length === 0 && <Empty icon="wrench">{t("cNoLessons")}</Empty>}
                      {lessons[x.id]?.map((l: any) => (
                        <Link key={l.id} href={`/lessons/${l.id}`} className={`lesson-link${l.completed ? " done" : ""}`}>
                          <Icon name={l.completed ? "checkc" : "book"} size={15} /><span>{l.name}</span>
                          <small className="muted"><Icon name="clock" size={12} /> {t("cMin", { n: l.duration_minutes })}</small>
                        </Link>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </>
  );
}

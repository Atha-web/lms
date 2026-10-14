"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useI18n } from "@/components/Shell";
import { Icon, Empty, PageHead, subjectName, subjectOf } from "@/components/ui";

export default function Courses() {
  const { t } = useI18n();
  const [subjects, setSubjects] = useState<any[]>([]);
  const [sel, setSel] = useState<string>("");
  const [mods, setMods] = useState<any[]>([]);
  const [topic, setTopic] = useState<any>(null);
  const [msg, setMsg] = useState("");
  const [grade, setGrade] = useState("");

  useEffect(() => { api("/subjects").then((s) => { setSubjects(s); if (s[0]) setSel(s[0].slug); }); }, []);
  useEffect(() => { if (sel) api(`/subjects/${sel}/modules`).then(setMods); }, [sel]);

  async function enroll() { await api("/enrollments", { method: "POST", json: { subject_slug: sel } }); setMsg(t("cJoined")); }
  const s = subjectOf(sel);

  return (
    <>
      <PageHead title={t("navLearn")} eyebrow={t("cEyebrow")}>{t("cSub")}</PageHead>
      <div className="seg" role="tablist">
        {subjects.map((x) => (
          <button key={x.slug} role="tab" aria-selected={sel === x.slug} className={sel === x.slug ? "on" : ""}
            onClick={() => { setSel(x.slug); setTopic(null); setMsg(""); }}><Icon name={subjectOf(x.slug).icon} size={15} /> {subjectName(x.slug, t)}</button>
        ))}
      </div>

      {sel && (
        <div className={`card ${s.tint}`}>
          <div className="row between">
            <div className="row"><span className="emoji-tile" style={{ background: "var(--card)" }}><Icon name={s.icon} size={20} /></span><div><h2 style={{ margin: 0 }}>{subjectName(sel, t)}</h2><small className="muted">{t("cModules", { n: mods.length })}</small></div></div>
            <div className="row">{msg && <span className="ok">{msg}</span>}<button onClick={enroll}>{t("cJoin")}</button></div>
          </div>
        </div>
      )}

      {[...new Set(mods.map((m) => m.grade))].length > 1 && (
        <div className="chips" style={{ margin: "4px 0 12px" }}>
          <button className={`chip${grade === "" ? " brand" : ""}`} onClick={() => setGrade("")}>{t("nAll")}</button>
          {[...new Set(mods.map((m) => m.grade))].map((g: any) => <button key={g} className={`chip${grade === g ? " brand" : ""}`} onClick={() => setGrade(g)}>{g === "OL" ? "O/L" : t("tcGrade", { g })}</button>)}
        </div>
      )}
      <div className="grid">
        {mods.filter((m) => !grade || m.grade === grade).map((m) => (
          <div className="card" key={m.id}>
            <span className="chip">{t("tcGrade", { g: m.grade })}</span>
            <h3 style={{ margin: "10px 0" }}>{m.name}</h3>
            <div className="stack">
              {m.topics.map((x: any) => (
                <button key={x.id} className="secondary sm" style={{ width: "100%", justifyContent: "space-between" }}
                  onClick={() => api(`/topics/${x.id}`).then(setTopic)}>{x.name}<span aria-hidden>→</span></button>
              ))}
            </div>
          </div>
        ))}
      </div>

      {topic && (
        <div className="card tint-brand">
          <h2>{topic.name}</h2>
          {topic.lessons.length === 0 && <Empty icon="wrench">{t("cNoLessons")}</Empty>}
          <div className="stack">
            {topic.lessons.map((l: any) => (
              <Link key={l.id} href={`/lessons/${l.id}`} className="card lift" style={{ display: "flex", justifyContent: "space-between", gap: 12, margin: 0, textDecoration: "none", color: "var(--fg)", padding: "14px 18px" }}>
                <strong>{l.name}</strong><span className="chip"><Icon name="clock" size={13} /> {t("cMin", { n: l.duration_minutes })}</span>
              </Link>
            ))}
          </div>
        </div>
      )}
    </>
  );
}

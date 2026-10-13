"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { Empty, PageHead, subjectOf } from "@/components/ui";

export default function Courses() {
  const [subjects, setSubjects] = useState<any[]>([]);
  const [sel, setSel] = useState<string>("");
  const [mods, setMods] = useState<any[]>([]);
  const [topic, setTopic] = useState<any>(null);
  const [msg, setMsg] = useState("");

  useEffect(() => { api("/subjects").then((s) => { setSubjects(s); if (s[0]) setSel(s[0].slug); }); }, []);
  useEffect(() => { if (sel) api(`/subjects/${sel}/modules`).then(setMods); }, [sel]);

  async function enroll() { await api("/enrollments", { method: "POST", json: { subject_slug: sel } }); setMsg("You're in! Find it on your home page. 🎉"); }
  const s = subjectOf(sel);

  return (
    <>
      <PageHead title="Learn" eyebrow="Courses">Choose a subject, then pick a topic to start a lesson.</PageHead>
      <div className="seg" role="tablist">
        {subjects.map((x) => (
          <button key={x.slug} role="tab" aria-selected={sel === x.slug} className={sel === x.slug ? "on" : ""}
            onClick={() => { setSel(x.slug); setTopic(null); setMsg(""); }}>{subjectOf(x.slug).emoji} {x.name}</button>
        ))}
      </div>

      {sel && (
        <div className={`card ${s.tint}`}>
          <div className="row between">
            <div className="row"><span className="emoji-tile" style={{ background: "var(--card)" }}>{s.emoji}</span><div><h2 style={{ margin: 0 }}>{s.name}</h2><small className="muted">{mods.length} modules</small></div></div>
            <div className="row">{msg && <span className="ok">{msg}</span>}<button onClick={enroll}>Join this subject</button></div>
          </div>
        </div>
      )}

      <div className="grid">
        {mods.map((m) => (
          <div className="card" key={m.id}>
            <span className="chip">Grade {m.grade}</span>
            <h3 style={{ margin: "10px 0" }}>{m.name}</h3>
            <div className="stack">
              {m.topics.map((t: any) => (
                <button key={t.id} className={`secondary sm`} style={{ width: "100%", justifyContent: "space-between" }}
                  onClick={() => api(`/topics/${t.id}`).then(setTopic)}>{t.name}<span aria-hidden>→</span></button>
              ))}
            </div>
          </div>
        ))}
      </div>

      {topic && (
        <div className="card tint-brand">
          <h2>{topic.name}</h2>
          {topic.lessons.length === 0 && <Empty emoji="🛠️">Lessons for this topic are on their way.</Empty>}
          <div className="stack">
            {topic.lessons.map((l: any) => (
              <Link key={l.id} href={`/lessons/${l.id}`} className="card lift" style={{ display: "flex", justifyContent: "space-between", gap: 12, margin: 0, textDecoration: "none", color: "var(--fg)", padding: "14px 18px" }}>
                <strong>{l.name}</strong><span className="chip">⏱ {l.duration_minutes} min</span>
              </Link>
            ))}
          </div>
        </div>
      )}
    </>
  );
}

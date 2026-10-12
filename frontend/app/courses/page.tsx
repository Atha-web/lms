"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

export default function Courses() {
  const [subjects, setSubjects] = useState<any[]>([]);
  const [sel, setSel] = useState<string>("");
  const [mods, setMods] = useState<any[]>([]);
  const [topic, setTopic] = useState<any>(null);
  const [msg, setMsg] = useState("");

  useEffect(() => { api("/subjects").then((s) => { setSubjects(s); if (s[0]) setSel(s[0].slug); }); }, []);
  useEffect(() => { if (sel) api(`/subjects/${sel}/modules`).then(setMods); }, [sel]);

  async function enroll() { await api("/enrollments", { method: "POST", json: { subject_slug: sel } }); setMsg("Enrolled ✓"); }

  return (
    <>
      <h1>Courses</h1>
      <div className="row">
        {subjects.map((s) => <button key={s.slug} className={sel === s.slug ? "" : "secondary"} onClick={() => { setSel(s.slug); setTopic(null); }}>{s.name}</button>)}
        <button className="secondary" onClick={enroll}>Enrol</button> <span className="ok">{msg}</span>
      </div>
      <div className="grid" style={{ marginTop: 16 }}>
        {mods.map((m) => (
          <div className="card" key={m.id}>
            <small className="muted">Grade {m.grade}</small>
            <h3>{m.name}</h3>
            <ul>{m.topics.map((t: any) => (
              <li key={t.id}><button className="link" onClick={() => api(`/topics/${t.id}`).then(setTopic)}>{t.name}</button></li>
            ))}</ul>
          </div>
        ))}
      </div>
      {topic && (
        <div className="card">
          <h2>{topic.name}</h2>
          {topic.lessons.length === 0 && <p className="muted">Lessons coming soon.</p>}
          <ul>{topic.lessons.map((l: any) => <li key={l.id}><Link href={`/lessons/${l.id}`}>{l.name}</Link> <span className="muted">· {l.duration_minutes} min</span></li>)}</ul>
        </div>
      )}
    </>
  );
}

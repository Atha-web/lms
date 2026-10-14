"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useI18n } from "@/components/Shell";
import { Icon, Avatar, Empty, PageHead, SUBJECT, subjectName } from "@/components/ui";

const TABS = ["accounting", "economics", "business-studies", "ol-business-accounting"];

type Post = { id: number; title: string | null; body: string; author: string; parent_post_id: number | null; created_at: string };

export default function Community() {
  const { lang, t, user } = useI18n();
  const [subject, setSubject] = useState(user.grade === "OL" ? "ol-business-accounting" : "accounting");
  const [posts, setPosts] = useState<Post[] | null>(null);
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [replyTo, setReplyTo] = useState<number | null>(null);
  const [reply, setReply] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  const load = () => api(`/forum/${subject}`).then(setPosts).catch((e) => setErr(e.message));
  useEffect(() => { api(`/forum/${subject}`).then(setPosts).catch((e) => setErr(e.message)); }, [subject]);

  async function send(parent: number | null, text: string, ttl?: string) {
    if (!text.trim() || busy) return;
    setBusy(true); setErr("");
    try {
      await api(`/forum/${subject}`, { method: "POST", json: { title: ttl?.trim() || null, body: text.trim(), parent_post_id: parent } });
      if (parent) { setReply(""); setReplyTo(null); } else { setTitle(""); setBody(""); }
      await load();
    } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  }

  const date = (iso: string) => new Date(iso).toLocaleDateString(lang === "en" ? "en-GB" : lang === "si" ? "si-LK" : "ta-LK", { day: "numeric", month: "short" });
  const top = (posts ?? []).filter((p) => p.parent_post_id === null);
  const repliesOf = (id: number) => (posts ?? []).filter((p) => p.parent_post_id === id).sort((a, b) => a.id - b.id);

  return (
    <>
      <PageHead title={t("cmTitle")} eyebrow={t("cmEyebrow")}>{t("cmSub")}</PageHead>
      <div className="seg" role="tablist">
        {TABS.map((x) => <button key={x} role="tab" aria-selected={subject === x} className={subject === x ? "on" : ""}
          onClick={() => { setSubject(x); setPosts(null); setReplyTo(null); }}><Icon name={SUBJECT[x].icon} size={15} /> {subjectName(x, t)}</button>)}
      </div>
      {err && <div className="notice err" role="alert"><Icon name="alert" size={15} /> {err}</div>}

      <form className="card" onSubmit={(e) => { e.preventDefault(); send(null, body, title); }}>
        <strong>{t("cmNew")}</strong>
        <input style={{ width: "100%", marginTop: 10 }} maxLength={200} value={title} onChange={(e) => setTitle(e.target.value)} placeholder={t("cmTitlePh")} aria-label={t("cmTitlePh")} />
        <textarea style={{ width: "100%", marginTop: 8, minHeight: 80 }} maxLength={5000} required value={body} onChange={(e) => setBody(e.target.value)} placeholder={t("cmBodyPh")} aria-label={t("cmBodyPh")} />
        <p style={{ margin: "10px 0 0" }}><button disabled={busy || !body.trim()}>{t("cmPost")}</button></p>
      </form>

      {posts && top.length === 0 && <div className="card"><Empty icon="forum">{t("cmEmpty")}</Empty></div>}
      {top.map((p) => (
        <div className="card" key={p.id}>
          <div className="row" style={{ flexWrap: "nowrap", alignItems: "flex-start" }}>
            <Avatar name={p.author} small />
            <div style={{ minWidth: 0, flex: 1 }}>
              {p.title && <strong style={{ display: "block" }}>{p.title}</strong>}
              <p style={{ whiteSpace: "pre-wrap", margin: "2px 0 4px", overflowWrap: "anywhere" }}>{p.body}</p>
              <small className="muted">{t("cmBy", { name: p.author })} · {date(p.created_at)} · {t("cmReplies", { n: repliesOf(p.id).length })}</small>
            </div>
          </div>
          {repliesOf(p.id).map((r) => (
            <div key={r.id} className="row" style={{ flexWrap: "nowrap", alignItems: "flex-start", marginTop: 12, marginLeft: 20, paddingLeft: 12, borderLeft: "2px solid var(--line)" }}>
              <Avatar name={r.author} small />
              <div style={{ minWidth: 0 }}>
                <p style={{ whiteSpace: "pre-wrap", margin: 0, overflowWrap: "anywhere" }}>{r.body}</p>
                <small className="muted">{t("cmBy", { name: r.author })} · {date(r.created_at)}</small>
              </div>
            </div>
          ))}
          {replyTo === p.id ? (
            <form className="row" style={{ flexWrap: "nowrap", marginTop: 12 }} onSubmit={(e) => { e.preventDefault(); send(p.id, reply); }}>
              <input style={{ flex: 1, minWidth: 0 }} autoFocus maxLength={5000} value={reply} onChange={(e) => setReply(e.target.value)} placeholder={t("cmReplyPh")} aria-label={t("cmReplyPh")} />
              <button disabled={busy || !reply.trim()}>{t("cmPost")}</button>
            </form>
          ) : <button className="secondary sm" style={{ marginTop: 12 }} onClick={() => { setReplyTo(p.id); setReply(""); }}>{t("cmReply")}</button>}
        </div>
      ))}
    </>
  );
}

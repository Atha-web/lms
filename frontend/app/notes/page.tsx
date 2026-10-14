"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { useI18n } from "@/components/Shell";
import { Empty, Icon, PageHead, SUBJECT, subjectName } from "@/components/ui";

type Note = { id: number; title: string; body: string; subject_slug: string | null; pinned: boolean; updated_at: string };
const TABS = ["accounting", "economics", "business-studies", "ol-business-accounting"];
const words = (s: string) => (s.trim() ? s.trim().split(/\s+/).length : 0);

export default function Notes() {
  const { lang, t } = useI18n();
  const [notes, setNotes] = useState<Note[] | null>(null);
  const [q, setQ] = useState("");
  const [filter, setFilter] = useState("");
  const [sel, setSel] = useState<number | null>(null);
  const [state, setState] = useState<"saved" | "saving">("saved");
  const [err, setErr] = useState("");
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const load = useCallback(() => {
    const qs = new URLSearchParams();
    if (q.trim()) qs.set("q", q.trim());
    if (filter) qs.set("subject", filter);
    return api(`/notes?${qs}`).then(setNotes).catch((e) => setErr(e.message));
  }, [q, filter]);
  useEffect(() => { const h = setTimeout(load, q ? 250 : 0); return () => clearTimeout(h); }, [load, q]);

  const note = notes?.find((n) => n.id === sel) ?? null;

  /** Edits show at once and are saved shortly after the last keystroke. */
  function edit(patch: Partial<Note>) {
    if (!note) return;
    const next = { ...note, ...patch };
    setNotes((all) => (all ?? []).map((n) => (n.id === next.id ? next : n)));
    setState("saving");
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(async () => {
      try {
        await api(`/notes/${next.id}`, { method: "PUT", json: { title: next.title, body: next.body, subject_slug: next.subject_slug, pinned: next.pinned } });
        setState("saved");
        if (patch.pinned !== undefined) load();
      } catch (e: any) { setErr(e.message); }
    }, 700);
  }

  async function create() {
    setErr("");
    try {
      const n = await api("/notes", { method: "POST", json: { title: "", body: "", subject_slug: filter || null } });
      setNotes((all) => [n, ...(all ?? [])]);
      setSel(n.id);
    } catch (e: any) { setErr(e.message); }
  }
  async function remove() {
    if (!note || !window.confirm(t("nConfirm"))) return;
    try { await api(`/notes/${note.id}`, { method: "DELETE" }); setSel(null); load(); } catch (e: any) { setErr(e.message); }
  }
  const when = (iso: string) => new Date(iso).toLocaleDateString(lang === "en" ? "en-GB" : lang === "si" ? "si-LK" : "ta-LK", { day: "numeric", month: "short" });

  return (
    <>
      <PageHead title={t("nTitle")} eyebrow={t("nEyebrow")}>{t("nSub")}</PageHead>
      {err && <div className="notice err" role="alert"><Icon name="alert" size={15} /> {err}</div>}
      <div className={`notes${note ? " editing" : ""}`}>
        <aside className="notes-list card">
          <div className="row" style={{ flexWrap: "nowrap" }}>
            <input style={{ flex: 1, minWidth: 0 }} value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("nSearch")} aria-label={t("nSearch")} />
            <button onClick={create}><Icon name="plus" size={15} /> {t("nNew")}</button>
          </div>
          <div className="chips" style={{ margin: "10px 0" }}>
            <button className={`chip${filter === "" ? " brand" : ""}`} onClick={() => setFilter("")}>{t("nAll")}</button>
            {TABS.map((x) => <button key={x} className={`chip${filter === x ? " brand" : ""}`} onClick={() => setFilter(x)}>{subjectName(x, t)}</button>)}
          </div>
          {notes && notes.length === 0 && <Empty icon="note">{t("nEmpty")}</Empty>}
          <div className="stack">
            {(notes ?? []).map((n) => (
              <button key={n.id} className={`note-item${n.id === sel ? " on" : ""}`} onClick={() => setSel(n.id)}>
                <strong>{n.pinned && <Icon name="pin" size={13} />} {n.title || t("nUntitled")}</strong>
                <span>{n.body.slice(0, 80) || "…"}</span>
                <small className="muted">{n.subject_slug ? subjectName(n.subject_slug, t) : t("nGeneral")} · {when(n.updated_at)}</small>
              </button>
            ))}
          </div>
        </aside>

        <section className="notes-edit card">
          {!note ? <Empty icon="note">{t("nNone")}</Empty> : (
            <>
              <button className="link notes-back" onClick={() => setSel(null)}>← {t("nBack")}</button>
              <input className="note-title" maxLength={200} value={note.title} onChange={(e) => edit({ title: e.target.value })} placeholder={t("nTitlePh")} aria-label={t("nTitlePh")} />
              <div className="row" style={{ margin: "8px 0" }}>
                <select value={note.subject_slug ?? ""} onChange={(e) => edit({ subject_slug: e.target.value || null })} aria-label={t("nTag")}>
                  <option value="">{t("nGeneral")}</option>
                  {TABS.map((x) => <option key={x} value={x}>{SUBJECT[x] ? subjectName(x, t) : x}</option>)}
                </select>
                <button className="secondary sm" onClick={() => edit({ pinned: !note.pinned })}><Icon name="pin" size={14} /> {note.pinned ? t("nUnpin") : t("nPin")}</button>
                <button className="secondary sm" onClick={remove}><Icon name="trash" size={14} /> {t("nDelete")}</button>
              </div>
              <textarea className="note-body" maxLength={20000} value={note.body} onChange={(e) => edit({ body: e.target.value })} placeholder={t("nBodyPh")} aria-label={t("nBodyPh")} />
              <small className="muted" role="status">{state === "saving" ? t("nSaving") : t("nSaved")} · {t("nWords", { n: words(note.body) })}</small>
            </>
          )}
        </section>
      </div>
    </>
  );
}

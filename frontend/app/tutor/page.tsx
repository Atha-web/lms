"use client";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { useI18n } from "@/components/Shell";
import { Icon, PageHead } from "@/components/ui";
import TutorVisual, { Visual } from "@/components/TutorVisual";

type Msg = { role: "user" | "bot"; text: string; meta?: string; visual?: Visual | null; question?: string; saved?: boolean };
// The tutor's syllabus notes are in English, so the starter questions stay in English in every language.
const OL_IDEAS = ["What is the difference between needs and wants?", "How do I write a cash book?", "Why do people buy insurance?", "How do I prepare a trial balance?"];
const IDEAS = ["How do I record a credit sale?", "Explain price elasticity of demand", "What is a SWOT analysis?", "Why must a trial balance agree?"];

export default function Tutor() {
  const { t, user } = useI18n();
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [session, setSession] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [msgs, busy]);

  async function ask(text: string) {
    text = text.trim();
    if (!text || busy) return;
    setInput("");
    setBusy(true);
    setMsgs((m) => [...m, { role: "user", text }]);
    try {
      const r = await api("/tutor/chat", { method: "POST", json: { message: text, session_id: session } });
      setSession(r.session_id);
      setMsgs((m) => [...m, { role: "bot", text: r.answer, meta: `${r.agent}${r.sources.length ? " · " + r.sources.join(", ") : ""}`, visual: r.visual, question: text }]);
    } catch (err: any) {
      setMsgs((m) => [...m, { role: "bot", text: err.message }]);
    } finally { setBusy(false); }
  }

  /** Keeps the tutor's answer in the learner's notepad. */
  async function saveNote(i: number) {
    const m = msgs[i];
    try {
      await api("/notes", { method: "POST", json: { title: (m.question ?? "").slice(0, 120), body: m.text, subject_slug: null } });
      setMsgs((all) => all.map((x, j) => (j === i ? { ...x, saved: true } : x)));
    } catch { /* leave the button so it can be tried again */ }
  }

  return (
    <>
      <PageHead title={t("navTutor")} eyebrow={t("uEyebrow")}>{t("uSub")}</PageHead>
      <div className="card chat">
        {msgs.length === 0 && (
          <div className="empty">
            <span className="big"><Icon name="chat" size={30} /></span>{t("uHello")}
            <div className="chips" style={{ justifyContent: "center", marginTop: 16 }}>
              {(user.grade === "OL" ? OL_IDEAS : IDEAS).map((x) => <button key={x} onClick={() => ask(x)}>{x}</button>)}
            </div>
          </div>
        )}
        {msgs.map((m, i) => (
          <div key={i} className={`msg ${m.role}${m.visual ? " has-viz" : ""}`}>{m.text}{m.visual && <TutorVisual visual={m.visual} label={t("uDiagram")} />}{m.meta && <div><small className="muted">{m.meta}</small></div>}{m.role === "bot" && m.question && <button className="secondary sm" style={{ marginTop: 8 }} disabled={m.saved} onClick={() => saveNote(i)}><Icon name="note" size={14} /> {m.saved ? t("nSavedTutor") : t("nFromTutor")}</button>}</div>
        ))}
        {busy && <div className="msg bot muted">{t("uThinking")}</div>}
        <div ref={end} />
      </div>
      <form className="row" style={{ flexWrap: "nowrap" }} onSubmit={(e) => { e.preventDefault(); ask(input); }}>
        <input style={{ flex: 1 }} value={input} onChange={(e) => setInput(e.target.value)} placeholder={t("uPlaceholder")} maxLength={2000} aria-label={t("uPlaceholder")} />
        <button disabled={busy || !input.trim()} aria-label={t("uSend")}><Icon name="send" size={15} />{t("uSend")}</button>
      </form>
    </>
  );
}

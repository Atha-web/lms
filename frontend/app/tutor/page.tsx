"use client";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { useI18n } from "@/components/Shell";
import { Icon, PageHead } from "@/components/ui";

type Msg = { role: "user" | "bot"; text: string; meta?: string };
// The tutor's syllabus notes are in English, so the starter questions stay in English in every language.
const IDEAS = ["How do I record a credit sale?", "Explain price elasticity of demand", "What is a SWOT analysis?", "Why must a trial balance agree?"];

export default function Tutor() {
  const { t } = useI18n();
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
      setMsgs((m) => [...m, { role: "bot", text: r.answer, meta: `${r.agent}${r.sources.length ? " · " + r.sources.join(", ") : ""}` }]);
    } catch (err: any) {
      setMsgs((m) => [...m, { role: "bot", text: err.message }]);
    } finally { setBusy(false); }
  }

  return (
    <>
      <PageHead title={t("navTutor")} eyebrow={t("uEyebrow")}>{t("uSub")}</PageHead>
      <div className="card chat">
        {msgs.length === 0 && (
          <div className="empty">
            <span className="big"><Icon name="chat" size={30} /></span>{t("uHello")}
            <div className="chips" style={{ justifyContent: "center", marginTop: 16 }}>
              {IDEAS.map((x) => <button key={x} onClick={() => ask(x)}>{x}</button>)}
            </div>
          </div>
        )}
        {msgs.map((m, i) => (
          <div key={i} className={`msg ${m.role}`}>{m.text}{m.meta && <div><small className="muted">{m.meta}</small></div>}</div>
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

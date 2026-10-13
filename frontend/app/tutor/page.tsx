"use client";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { Icon, PageHead } from "@/components/ui";

type Msg = { role: "user" | "bot"; text: string; meta?: string };
const IDEAS = ["How do I record a credit sale?", "Explain price elasticity of demand", "What is a SWOT analysis?", "Why must a trial balance agree?"];

export default function Tutor() {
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
      <PageHead title="AI Tutor" eyebrow="Ask anything">
        Ask about a journal entry, elasticity, SWOT and more. The tutor answers from your syllabus and tells you honestly when it isn't sure.
      </PageHead>
      <div className="card chat">
        {msgs.length === 0 && (
          <div className="empty">
            <span className="big">👋</span>Hi! I'm your study buddy. What would you like to understand today?
            <div className="chips" style={{ justifyContent: "center", marginTop: 16 }}>
              {IDEAS.map((t) => <button key={t} onClick={() => ask(t)}>{t}</button>)}
            </div>
          </div>
        )}
        {msgs.map((m, i) => (
          <div key={i} className={`msg ${m.role}`}>{m.text}{m.meta && <div><small className="muted">{m.meta}</small></div>}</div>
        ))}
        {busy && <div className="msg bot muted">Thinking…</div>}
        <div ref={end} />
      </div>
      <form className="row" style={{ flexWrap: "nowrap" }} onSubmit={(e) => { e.preventDefault(); ask(input); }}>
        <input style={{ flex: 1 }} value={input} onChange={(e) => setInput(e.target.value)} placeholder="Type your question…" maxLength={2000} aria-label="Your question" />
        <button disabled={busy || !input.trim()} aria-label="Send"><Icon name="send" size={18} />Send</button>
      </form>
    </>
  );
}

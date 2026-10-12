"use client";
import { useState } from "react";
import { api } from "@/lib/api";

type Msg = { role: "user" | "bot"; text: string; meta?: string };

export default function Tutor() {
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [session, setSession] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);

  async function send(e: React.FormEvent) {
    e.preventDefault();
    const text = input.trim();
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
      <h1>AI Tutor</h1>
      <div className="card chat">
        {msgs.length === 0 && <p className="muted">Ask about a journal entry, elasticity, SWOT… The tutor answers from syllabus material and says so when it is unsure.</p>}
        {msgs.map((m, i) => (
          <div key={i} className={`msg ${m.role}`}>{m.text}{m.meta && <div><small className="muted">{m.meta}</small></div>}</div>
        ))}
      </div>
      <form className="row" onSubmit={send}>
        <input style={{ flex: 1 }} value={input} onChange={(e) => setInput(e.target.value)} placeholder="Ask a question…" maxLength={2000} />
        <button disabled={busy}>Send</button>
      </form>
    </>
  );
}

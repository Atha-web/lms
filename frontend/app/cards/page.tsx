"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { Empty, PageHead } from "@/components/ui";

export default function Cards() {
  const [due, setDue] = useState<any[]>([]);
  const [flip, setFlip] = useState(false);
  const [front, setFront] = useState("");
  const [back, setBack] = useState("");
  const load = () => api("/cards/due").then((d) => { setDue(d); setFlip(false); });
  useEffect(() => { load(); }, []);

  async function rate(q: number) { await api(`/cards/${due[0].id}/review`, { method: "POST", json: { quality: q } }); load(); }
  async function add(e: React.FormEvent) {
    e.preventDefault();
    await api("/cards", { method: "POST", json: { front, back } });
    setFront(""); setBack(""); load();
  }

  return (
    <>
      <PageHead title="Flashcards" eyebrow="Memory boost">
        Short, regular reviews help ideas stick. {due.length > 0 ? `You have ${due.length} card${due.length === 1 ? "" : "s"} to review today.` : "You're all caught up."}
      </PageHead>
      {due[0] ? (
        <div className="card tint-sun flash">
          <span className="chip sun">Question</span>
          <h2>{due[0].front}</h2>
          {flip ? (
            <>
              <p style={{ fontSize: "1.1rem", maxWidth: "50ch" }}>{due[0].back}</p>
              <p className="muted" style={{ margin: 0 }}>How did that feel?</p>
              <div className="row" style={{ justifyContent: "center" }}>
                <button className="secondary" onClick={() => rate(1)}>😅 Again</button>
                <button className="secondary" onClick={() => rate(3)}>🤔 Hard</button>
                <button onClick={() => rate(4)}>🙂 Good</button>
                <button onClick={() => rate(5)}>😎 Easy</button>
              </div>
            </>
          ) : <button onClick={() => setFlip(true)} style={{ padding: "12px 28px" }}>Show the answer</button>}
        </div>
      ) : <div className="card"><Empty emoji="🎉">Nothing due right now. Great work, come back tomorrow!</Empty></div>}
      <form className="card" onSubmit={add}>
        <h2>Make your own card</h2>
        <p className="muted">Write a question on the front and the answer on the back.</p>
        <label>Front<input required value={front} onChange={(e) => setFront(e.target.value)} placeholder="e.g. What is a trial balance?" /></label>
        <label>Back<input required value={back} onChange={(e) => setBack(e.target.value)} placeholder="e.g. A list of ledger balances that checks debits equal credits" /></label>
        <p style={{ marginTop: 16, marginBottom: 0 }}><button>Add card</button></p>
      </form>
    </>
  );
}

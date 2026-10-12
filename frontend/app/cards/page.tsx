"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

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
      <h1>Flashcards</h1>
      <p className="muted">Spaced repetition (SM-2): {due.length} due.</p>
      {due[0] ? (
        <div className="card">
          <h2>{due[0].front}</h2>
          {flip ? (
            <>
              <p>{due[0].back}</p>
              <div className="row">
                <button className="secondary" onClick={() => rate(1)}>Again</button>
                <button className="secondary" onClick={() => rate(3)}>Hard</button>
                <button onClick={() => rate(4)}>Good</button>
                <button onClick={() => rate(5)}>Easy</button>
              </div>
            </>
          ) : <button onClick={() => setFlip(true)}>Show answer</button>}
        </div>
      ) : <p className="card">Nothing due. 🎉</p>}
      <form className="card" onSubmit={add}>
        <h3>New card</h3>
        <label>Front<input required style={{ width: "100%" }} value={front} onChange={(e) => setFront(e.target.value)} /></label>
        <label>Back<input required style={{ width: "100%" }} value={back} onChange={(e) => setBack(e.target.value)} /></label>
        <p><button>Add</button></p>
      </form>
    </>
  );
}

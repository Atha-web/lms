"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useI18n } from "@/components/Shell";
import { Empty, PageHead } from "@/components/ui";

export default function Cards() {
  const { t } = useI18n();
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
      <PageHead title={t("navCards")} eyebrow={t("kEyebrow")}>
        {t("kSub")} {due.length > 0 ? t("kDue", { n: due.length }) : t("kCaughtUp")}
      </PageHead>
      {due[0] ? (
        <div className="card tint-sun flash">
          <span className="chip sun">{t("kQuestion")}</span>
          <h2>{due[0].front}</h2>
          {flip ? (
            <>
              <p style={{ fontSize: "1rem", maxWidth: "50ch" }}>{due[0].back}</p>
              <p className="muted" style={{ margin: 0 }}>{t("kHow")}</p>
              <div className="row" style={{ justifyContent: "center" }}>
                <button className="secondary" onClick={() => rate(1)}>😅 {t("kAgain")}</button>
                <button className="secondary" onClick={() => rate(3)}>🤔 {t("kHard")}</button>
                <button onClick={() => rate(4)}>🙂 {t("kGood")}</button>
                <button onClick={() => rate(5)}>😎 {t("kEasy")}</button>
              </div>
            </>
          ) : <button onClick={() => setFlip(true)} style={{ padding: "12px 28px" }}>{t("kShow")}</button>}
        </div>
      ) : <div className="card"><Empty emoji="🎉">{t("kNone")}</Empty></div>}
      <form className="card" onSubmit={add}>
        <h2>{t("kMake")}</h2>
        <p className="muted">{t("kMakeSub")}</p>
        <label>{t("kFront")}<input required value={front} onChange={(e) => setFront(e.target.value)} placeholder={t("kFrontPh")} /></label>
        <label>{t("kBack")}<input required value={back} onChange={(e) => setBack(e.target.value)} placeholder={t("kBackPh")} /></label>
        <p style={{ marginTop: 16, marginBottom: 0 }}><button>{t("kAdd")}</button></p>
      </form>
    </>
  );
}

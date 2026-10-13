"use client";
import { Icon } from "@/components/ui";
import { useState } from "react";
import { api } from "@/lib/api";
import { useI18n } from "@/components/Shell";

/** Lets a student link a parent's phone number; the parent then signs in with a one-time code (see login page). */
export default function ParentLinkCard() {
  const { t } = useI18n();
  const [phone, setPhone] = useState("");
  const [done, setDone] = useState(false);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  async function link(e: React.FormEvent) {
    e.preventDefault();
    setErr(""); setBusy(true);
    try { await api("/auth/link-parent", { method: "POST", json: { phone: phone.trim() } }); setDone(true); }
    catch (x: any) { setErr(/pattern|string_pattern/i.test(x.message) ? "Use digits only, like +94771234567." : x.message); }
    finally { setBusy(false); }
  }

  return (
    <form className="card" onSubmit={link}>
      <strong style={{ fontSize: ".95rem" }}><Icon name="users" size={15} /> {t("parentTitle")}</strong>
      <p className="muted" style={{ fontSize: ".82rem", margin: "2px 0 10px" }}>{t("parentSub")}</p>
      <div className="row" style={{ flexWrap: "nowrap" }}>
        <input style={{ flex: 1, minWidth: 0 }} required inputMode="tel" autoComplete="tel" value={phone} onChange={(e) => { setPhone(e.target.value); setDone(false); }}
          placeholder="+94771234567" aria-label={t("parentPhone")} />
        <button disabled={busy || !phone.trim()}>{t("parentLink")}</button>
      </div>
      {done && <div className="notice" style={{ marginTop: 10, marginBottom: 0, background: "var(--ok-soft)" }}><span><Icon name="checkc" size={15} /></span><span>{t("parentLinked")}</span></div>}
      {err && <div className="notice err" role="alert" style={{ marginTop: 10, marginBottom: 0 }}><span><Icon name="alert" size={15} /></span><span>{err}</span></div>}
    </form>
  );
}

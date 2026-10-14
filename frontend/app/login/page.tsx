"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api, auth } from "@/lib/api";
import { Icon } from "@/components/ui";
import { LANGS, translate, TKey } from "@/lib/i18n";
import { DEMO_LOGINS, DEMO_PARENT, DEMO_PASSWORD, SHOW_DEMO } from "@/lib/demo";
import { hasStoredLang, setStoredLang, useStoredLang } from "@/lib/useStoredLang";
import { LangMenuView } from "@/components/LangMenu";

type Mode = "login" | "register" | "parent" | "forgot";
const MODES: [Mode, TKey][] = [["login", "aSignIn"], ["register", "aJoin"], ["parent", "aParent"]];
const PERKS: [string, TKey][] = [["book", "aPerk1"], ["target", "aPerk2"], ["bot", "aPerk3"]];

export default function Login() {
  const router = useRouter();
  const lang = useStoredLang();
  const t = (k: TKey, v?: Record<string, string | number>) => translate(lang, k, v);
  const [mode, setMode] = useState<Mode>("login");
  const [f, setF] = useState({ name: "", email: "", password: "", grade: "12", role: "student", phone: "", code: "", newPassword: "" });
  const [err, setErr] = useState("");
  const [info, setInfo] = useState("");
  const [busy, setBusy] = useState(false);
  const [otpSent, setOtpSent] = useState(false);
  const [devCode, setDevCode] = useState("");
  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value });
  const go = (m: Mode) => { setMode(m); setErr(""); setInfo(""); setOtpSent(false); setDevCode(""); };

  async function done(r: any) {
    auth.set(r.access_token);
    // a language picked on this page becomes the account's language
    if (hasStoredLang() && r.user.language !== lang) { try { await api("/auth/me", { method: "PATCH", json: { language: lang } }); } catch { /* keep going */ } }
    router.replace(r.user.role === "parent" ? "/parent" : r.user.role === "teacher" ? "/teacher" : "/dashboard");
  }
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setErr(""); setInfo(""); setBusy(true);
    try {
      if (mode === "login") await done(await api("/auth/login", { method: "POST", form: { username: f.email, password: f.password } }));
      else if (mode === "register")
        await done(await api("/auth/register", { method: "POST", json: { name: f.name, email: f.email, password: f.password, grade: f.grade, role: f.role, language: lang } }));
      else if (mode === "parent") {
        if (!otpSent) {
          const r = await api("/auth/otp/request", { method: "POST", json: { phone: f.phone } });
          setOtpSent(true);
          if (r.dev_code) { setDevCode(r.dev_code); setF({ ...f, code: r.dev_code }); } // only returned when the server runs in OTP dev mode
        } else await done(await api("/auth/otp/verify", { method: "POST", json: { phone: f.phone, code: f.code } }));
      } else if (!otpSent) {
        const r = await api("/auth/password-reset/request", { method: "POST", json: { email: f.email } });
        setOtpSent(true);
        if (r.dev_code) { setDevCode(r.dev_code); setF({ ...f, code: r.dev_code }); }
      } else {
        await api("/auth/password-reset/confirm", { method: "POST", json: { email: f.email, code: f.code, new_password: f.newPassword } });
        go("login"); setInfo(t("aResetDone"));
      }
    } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  }

  const title = mode === "login" ? t("aWelcome") : mode === "register" ? t("aStart") : mode === "parent" ? t("aHello") : t("aForgotTitle");
  const sub = mode === "login" ? t("aWelcomeSub") : mode === "register" ? t("aStartSub") : mode === "parent" ? t("aHelloSub") : t("aForgotSub");
  const button = busy ? t("aBusy") : mode === "parent" && !otpSent ? t("aSendCode") : mode === "register" ? t("aCreate")
    : mode === "forgot" ? (otpSent ? t("aReset") : t("aSendReset")) : t("aGo");

  return (
    <div className="auth">
      <section className="auth-hero">
        <div className="row" style={{ gap: 12 }}><span className="logo-mark" style={{ background: "rgba(255,255,255,.22)" }}><Icon name="cap" size={15} /></span><strong style={{ fontSize: "1.15rem" }}>Commerce LMS</strong></div>
        <h1>{t("aHeroTitle")}</h1>
        <p style={{ opacity: .92, maxWidth: "46ch" }}>{t("aHeroSub")}</p>
        {PERKS.map(([e, k]) => <div className="pt" key={k}><span><Icon name={e} size={15} /></span>{t(k)}</div>)}
      </section>

      <section className="auth-form">
        <div className="box">
          <div className="row between" style={{ marginBottom: 12, flexWrap: "nowrap" }}>
            {mode !== "forgot" ? (
              <div className="seg" role="tablist" style={{ flex: 1, margin: 0 }}>
                {MODES.map(([m, k]) => (
                  <button key={m} type="button" role="tab" aria-selected={mode === m} className={mode === m ? "on" : ""} style={{ flex: 1, padding: "8px 10px" }} onClick={() => go(m)}>{t(k)}</button>
                ))}
              </div>
            ) : <button type="button" className="link" onClick={() => go("login")}>← {t("aBack")}</button>}
            <LangMenuView lang={lang} onChange={setStoredLang} label={t("language")} />
          </div>

          {SHOW_DEMO && mode === "login" && (
            <div className="card tint-brand" style={{ padding: 16, marginBottom: 16 }}>
              <strong>{t("aDemoTitle")}</strong>
              <p className="muted" style={{ fontSize: ".82rem", margin: "2px 0 10px" }}>{t("aDemoSub")}</p>
              <div className="stack">
                {DEMO_LOGINS.map((d) => (
                  <div key={d.email} className="row between" style={{ flexWrap: "nowrap", gap: 10 }}>
                    <div style={{ minWidth: 0, fontSize: ".82rem", lineHeight: 1.4 }}>
                      <div style={{ fontWeight: 600 }}><Icon name={d.icon} size={15} /> {d.role === "Student" ? t("aStudent") : t("aTeacher")}</div>
                      <div style={{ wordBreak: "break-all" }}>{t("aEmail")}: <code>{d.email}</code></div>
                      <div>{t("aPassword")}: <code>{DEMO_PASSWORD}</code></div>
                    </div>
                    <button type="button" className="sm" onClick={() => { go("login"); setF({ ...f, email: d.email, password: DEMO_PASSWORD }); }}>{t("aUse")}</button>
                  </div>
                ))}
                <div className="row between" style={{ flexWrap: "nowrap", gap: 10 }}>
                  <div style={{ minWidth: 0, fontSize: ".82rem", lineHeight: 1.4 }}>
                    <div style={{ fontWeight: 600 }}><Icon name={DEMO_PARENT.icon} size={15} /> {t("aParent")}</div>
                    <div>{t("aPhone")}: <code>{DEMO_PARENT.phone}</code></div>
                    <div className="muted">{t("aDemoParentHint")}</div>
                  </div>
                  <button type="button" className="sm" onClick={() => { go("parent"); setF({ ...f, phone: DEMO_PARENT.phone }); }}>{t("aUse")}</button>
                </div>
              </div>
            </div>
          )}

          <h2 style={{ fontSize: "1.3rem" }}>{title}</h2>
          <p className="muted">{sub}</p>
          {info && <div className="notice" style={{ background: "var(--ok-soft)" }} role="status"><span><Icon name="checkc" size={15} /></span><span>{info}</span></div>}
          <form onSubmit={submit}>
            {mode === "parent" ? (
              <>
                <label>{t("aPhone")}<input required autoComplete="tel" value={f.phone} onChange={set("phone")} placeholder="+94771234567" /></label>
                {otpSent && devCode && <div className="notice" style={{ marginTop: 12 }}><span><Icon name="flask" size={15} /></span><span>{t("aDemoNotice", { code: devCode })}</span></div>}
                {otpSent && <label>{t("aCode")}<input required inputMode="numeric" autoComplete="one-time-code" value={f.code} onChange={set("code")} placeholder="123456" /></label>}
              </>
            ) : mode === "forgot" ? (
              <>
                <label>{t("aEmail")}<input required type="email" autoComplete="email" value={f.email} onChange={set("email")} placeholder="you@example.com" disabled={otpSent} /></label>
                {otpSent && devCode && <div className="notice" style={{ marginTop: 12 }}><span><Icon name="flask" size={15} /></span><span>{t("aDemoMailNotice", { code: devCode })}</span></div>}
                {otpSent && <label>{t("aCode")}<input required inputMode="numeric" autoComplete="one-time-code" value={f.code} onChange={set("code")} placeholder="123456" /></label>}
                {otpSent && <label>{t("aNewPassword")}<input required type="password" minLength={8} autoComplete="new-password" value={f.newPassword} onChange={set("newPassword")} placeholder={t("aPasswordPh")} /></label>}
              </>
            ) : (
              <>
                {mode === "register" && <label>{t("aName")}<input required autoComplete="name" value={f.name} onChange={set("name")} placeholder="e.g. Nimali Perera" /></label>}
                <label>{t("aEmail")}<input required type="email" autoComplete="email" value={f.email} onChange={set("email")} placeholder="you@example.com" /></label>
                <label>{t("aPassword")}<input required type="password" minLength={8} autoComplete={mode === "login" ? "current-password" : "new-password"} value={f.password} onChange={set("password")} placeholder={t("aPasswordPh")} /></label>
                {mode === "register" && (
                  <div className="field-row">
                    <label>{t("aGrade")}<select value={f.grade} onChange={set("grade")}><option value="OL">O/L</option><option value="12">{t("tcGrade", { g: 12 })}</option><option value="13">{t("tcGrade", { g: 13 })}</option></select></label>
                    <label>{t("aIam")}<select value={f.role} onChange={set("role")}><option value="student">{t("aStudent")}</option><option value="teacher">{t("aTeacher")}</option></select></label>
                  </div>
                )}
                {mode === "register" && f.role === "student" && (
                  <>
                    <label style={{ marginBottom: 6 }}>{t("prefLang")} · {t("prefLangSub")}</label>
                    <div className="lang-cards" role="radiogroup" aria-label={t("prefLang")}>
                      {LANGS.map((l) => (
                        <label key={l.code} className="lang-card">
                          <input type="radio" name="language" checked={lang === l.code} onChange={() => setStoredLang(l.code)} />
                          {l.native}
                        </label>
                      ))}
                    </div>
                  </>
                )}
                {mode === "login" && <p style={{ margin: "10px 0 0", fontSize: ".85rem" }}><button type="button" className="link" onClick={() => go("forgot")}>{t("aForgot")}</button></p>}
              </>
            )}
            {err && <div className="notice err" role="alert" style={{ marginTop: 14 }}><Icon name="alert" size={15} /> {err}</div>}
            <button disabled={busy} style={{ width: "100%", marginTop: 18, padding: "13px 20px" }}>{button}</button>
          </form>
        </div>
      </section>
    </div>
  );
}

"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api, auth } from "@/lib/api";
import { LANGS } from "@/lib/i18n";
import { DEMO_LOGINS, DEMO_PASSWORD, SHOW_DEMO } from "@/lib/demo";

const MODES = [["login", "Sign in"], ["register", "Join us"], ["parent", "Parent"]] as const;
const PERKS = [
  ["📚", "Lessons in Sinhala, Tamil and English"],
  ["🎯", "Past-paper practice and exam forecasts"],
  ["🤖", "A patient AI tutor that never rushes you"],
];

export default function Login() {
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "register" | "parent">("login");
  const [f, setF] = useState({ name: "", email: "", password: "", grade: "12", role: "student", phone: "", code: "", language: "en" });
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [otpSent, setOtpSent] = useState(false);
  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value });

  function done(r: any) {
    auth.set(r.access_token);
    router.replace(r.user.role === "parent" ? "/parent" : r.user.role === "teacher" ? "/teacher" : "/dashboard");
  }
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setErr(""); setBusy(true);
    try {
      if (mode === "login") done(await api("/auth/login", { method: "POST", form: { username: f.email, password: f.password } }));
      else if (mode === "register")
        done(await api("/auth/register", { method: "POST", json: { name: f.name, email: f.email, password: f.password, grade: f.grade, role: f.role, language: f.language } }));
      else if (!otpSent) { await api("/auth/otp/request", { method: "POST", json: { phone: f.phone } }); setOtpSent(true); }
      else done(await api("/auth/otp/verify", { method: "POST", json: { phone: f.phone, code: f.code } }));
    } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  }

  const title = mode === "login" ? "Welcome back 👋" : mode === "register" ? "Let's get you started" : "Hello, parent 👋";
  const sub = mode === "login" ? "Sign in to pick up where you left off."
    : mode === "register" ? "Create your free account. It takes less than a minute."
    : "See how your child is doing this week. We'll text you a code.";

  return (
    <div className="auth">
      <section className="auth-hero">
        <div className="row" style={{ gap: 12 }}><span className="logo-mark" style={{ background: "rgba(255,255,255,.22)" }}>🎓</span><strong style={{ fontSize: "1.15rem" }}>Commerce LMS</strong></div>
        <h1>Learn Accounting, Economics and Business Studies, your way.</h1>
        <p style={{ opacity: .92, maxWidth: "46ch" }}>Made for Sri Lanka's A/L Commerce students. Free for everyone, always.</p>
        {PERKS.map(([e, t]) => <div className="pt" key={t}><span>{e}</span>{t}</div>)}
      </section>

      <section className="auth-form">
        <div className="box">
          <div className="seg" role="tablist" style={{ width: "100%", display: "flex" }}>
            {MODES.map(([m, label]) => (
              <button key={m} type="button" role="tab" aria-selected={mode === m} className={mode === m ? "on" : ""} style={{ flex: 1, padding: "8px 10px" }}
                onClick={() => { setMode(m); setErr(""); setOtpSent(false); }}>{label}</button>
            ))}
          </div>
          {SHOW_DEMO && (
            <div className="card tint-brand" style={{ padding: 16, marginBottom: 16 }}>
              <strong>Try the demo ✨</strong>
              <p className="muted" style={{ fontSize: ".82rem", margin: "2px 0 10px" }}>Use one of these logins to look around.</p>
              <div className="stack">
                {DEMO_LOGINS.map((d) => (
                  <div key={d.email} className="row between" style={{ flexWrap: "nowrap", gap: 10 }}>
                    <div style={{ minWidth: 0, fontSize: ".82rem", lineHeight: 1.4 }}>
                      <div style={{ fontWeight: 600 }}>{d.emoji} {d.role}</div>
                      <div style={{ wordBreak: "break-all" }}>Email: <code>{d.email}</code></div>
                      <div>Password: <code>{DEMO_PASSWORD}</code></div>
                    </div>
                    <button type="button" className="sm" onClick={() => { setMode("login"); setErr(""); setOtpSent(false); setF({ ...f, email: d.email, password: DEMO_PASSWORD }); }}>Use</button>
                  </div>
                ))}
              </div>
            </div>
          )}
          <h2 style={{ fontSize: "1.3rem" }}>{title}</h2>
          <p className="muted">{sub}</p>
          <form onSubmit={submit}>
            {mode === "parent" ? (
              <>
                <label>Phone number<input required autoComplete="tel" value={f.phone} onChange={set("phone")} placeholder="+94771234567" /></label>
                {otpSent && <label>6-digit code<input required inputMode="numeric" autoComplete="one-time-code" value={f.code} onChange={set("code")} placeholder="123456" /></label>}
              </>
            ) : (
              <>
                {mode === "register" && <label>Your name<input required autoComplete="name" value={f.name} onChange={set("name")} placeholder="e.g. Nimali Perera" /></label>}
                <label>Email<input required type="email" autoComplete="email" value={f.email} onChange={set("email")} placeholder="you@example.com" /></label>
                <label>Password<input required type="password" minLength={8} autoComplete={mode === "login" ? "current-password" : "new-password"} value={f.password} onChange={set("password")} placeholder="At least 8 characters" /></label>
                {mode === "register" && (
                  <div className="field-row">
                    <label>Grade<select value={f.grade} onChange={set("grade")}><option value="OL">O/L</option><option value="12">Grade 12</option><option value="13">Grade 13</option></select></label>
                    <label>I am a<select value={f.role} onChange={set("role")}><option value="student">Student</option><option value="teacher">Teacher</option></select></label>
                  </div>
                )}
                {mode === "register" && f.role === "student" && (
                  <>
                    <label style={{ marginBottom: 6 }}>Preferred language · භාෂාව · மொழி</label>
                    <div className="lang-cards" role="radiogroup" aria-label="Preferred language">
                      {LANGS.map((l) => (
                        <label key={l.code} className="lang-card">
                          <input type="radio" name="language" checked={f.language === l.code} onChange={() => setF({ ...f, language: l.code })} />
                          {l.native}
                        </label>
                      ))}
                    </div>
                  </>
                )}
              </>
            )}
            {err && <div className="notice err" role="alert" style={{ marginTop: 14 }}>⚠️ {err}</div>}
            <button disabled={busy} style={{ width: "100%", marginTop: 18, padding: "13px 20px" }}>
              {busy ? "One moment…" : mode === "parent" && !otpSent ? "Send me a code" : mode === "register" ? "Create my account" : "Let's go →"}
            </button>
          </form>
        </div>
      </section>
    </div>
  );
}

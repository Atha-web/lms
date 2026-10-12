"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api, auth } from "@/lib/api";

export default function Login() {
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "register" | "parent">("login");
  const [f, setF] = useState({ name: "", email: "", password: "", grade: "12", role: "student", phone: "", code: "" });
  const [err, setErr] = useState("");
  const [otpSent, setOtpSent] = useState(false);
  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value });

  function done(r: any) {
    auth.set(r.access_token);
    router.replace(r.user.role === "parent" ? "/parent" : "/dashboard");
  }
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setErr("");
    try {
      if (mode === "login") done(await api("/auth/login", { method: "POST", form: { username: f.email, password: f.password } }));
      else if (mode === "register")
        done(await api("/auth/register", { method: "POST", json: { name: f.name, email: f.email, password: f.password, grade: f.grade, role: f.role } }));
      else if (!otpSent) { await api("/auth/otp/request", { method: "POST", json: { phone: f.phone } }); setOtpSent(true); }
      else done(await api("/auth/otp/verify", { method: "POST", json: { phone: f.phone, code: f.code } }));
    } catch (e: any) { setErr(e.message); }
  }

  return (
    <main style={{ maxWidth: 420 }}>
      <h1>Commerce LMS</h1>
      <p className="muted">A/L Accounting, Economics and Business Studies.</p>
      <div className="row">
        {(["login", "register", "parent"] as const).map((m) => (
          <button key={m} type="button" className={mode === m ? "" : "secondary"} onClick={() => { setMode(m); setErr(""); }}>
            {m === "login" ? "Sign in" : m === "register" ? "Register" : "Parent (OTP)"}
          </button>
        ))}
      </div>
      <form className="card" onSubmit={submit} style={{ marginTop: 16 }}>
        {mode === "parent" ? (
          <>
            <label>Phone number<input required value={f.phone} onChange={set("phone")} placeholder="+94771234567" /></label>
            {otpSent && <label>6-digit code<input required value={f.code} onChange={set("code")} /></label>}
          </>
        ) : (
          <>
            {mode === "register" && <label>Name<input required value={f.name} onChange={set("name")} /></label>}
            <label>Email<input required type="email" value={f.email} onChange={set("email")} /></label>
            <label>Password<input required type="password" minLength={8} value={f.password} onChange={set("password")} /></label>
            {mode === "register" && (
              <div className="row">
                <label>Grade<select value={f.grade} onChange={set("grade")}><option value="OL">O/L</option><option value="12">Grade 12</option><option value="13">Grade 13</option></select></label>
                <label>I am a<select value={f.role} onChange={set("role")}><option value="student">Student</option><option value="teacher">Teacher</option></select></label>
              </div>
            )}
          </>
        )}
        {err && <p className="bad">{err}</p>}
        <p><button>{mode === "parent" && !otpSent ? "Send code" : mode === "register" ? "Create account" : "Continue"}</button></p>
      </form>
    </main>
  );
}

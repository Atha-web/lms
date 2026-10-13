/** Public demo logins (created by `python -m app.seed`, see DEMO_USERS in backend/app/seed.py; keep in sync).
 *  Shown on the login page for demos. Set NEXT_PUBLIC_HIDE_DEMO=1 to hide them, and change them before any real deployment. */
export const SHOW_DEMO = process.env.NEXT_PUBLIC_HIDE_DEMO !== "1";
export const DEMO_PASSWORD = "Demo@2026";
export const DEMO_LOGINS = [
  { role: "Student", icon: "cap", email: "demo.student@lms-demo.com" },
  { role: "Teacher", icon: "school", email: "demo.teacher@lms-demo.com" },
] as const;

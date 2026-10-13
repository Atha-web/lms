"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, createContext, useContext } from "react";
import { api, auth, User } from "@/lib/api";

const Ctx = createContext<User | null>(null);
export const useUser = () => useContext(Ctx)!;

const NAV = [
  ["/dashboard", "Dashboard"], ["/courses", "Courses"], ["/practice", "Practice"], ["/predictions", "Exam forecast"], ["/exam-papers", "Model papers"], ["/workbook", "Workbook"],
  ["/cards", "Flashcards"], ["/tutor", "AI Tutor"],
];

export default function Shell({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const path = usePathname();
  const [user, setUser] = useState<User | null>(null);

  useEffect(() => {
    if (!auth.get()) return router.replace("/login");
    api<User>("/auth/me").then(setUser).catch(() => router.replace("/login"));
  }, [router]);

  if (!user) return <p className="muted pad">Loading…</p>;
  const nav = user.role === "parent" ? [["/parent", "My children"]] : NAV;
  return (
    <Ctx.Provider value={user}>
      <header className="top">
        <strong>Commerce LMS</strong>
        <nav>
          {nav.map(([href, label]) => (
            <Link key={href} href={href} className={path.startsWith(href) ? "active" : ""}>{label}</Link>
          ))}
        </nav>
        <span className="who">
          {user.name}{" "}
          <button className="link" onClick={() => { auth.clear(); router.replace("/login"); }}>Sign out</button>
        </span>
      </header>
      <main>{children}</main>
    </Ctx.Provider>
  );
}

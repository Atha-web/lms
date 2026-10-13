"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, createContext, useContext } from "react";
import { api, auth, User } from "@/lib/api";
import { Avatar, Icon } from "@/components/ui";

const Ctx = createContext<User | null>(null);
export const useUser = () => useContext(Ctx)!;

type Item = [href: string, label: string, icon: string];
const NAV: Item[] = [
  ["/dashboard", "Home", "home"], ["/courses", "Learn", "book"], ["/practice", "Practice", "target"], ["/exam-papers", "Model papers", "file"],
  ["/tutor", "AI Tutor", "chat"], ["/predictions", "Exam forecast", "chart"], ["/workbook", "Workbook", "calc"], ["/cards", "Flashcards", "cards"],
];
const MAIN_TABS = 4; // shown in the mobile tab bar; the rest live under "More"
const PARENT_NAV: Item[] = [["/parent", "My children", "users"]];

export default function Shell({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const path = usePathname();
  const [user, setUser] = useState<User | null>(null);
  const [more, setMore] = useState(false);

  useEffect(() => {
    if (!auth.get()) return router.replace("/login");
    api<User>("/auth/me").then(setUser).catch(() => router.replace("/login"));
  }, [router]);

  if (!user) return <p className="muted pad">Getting things ready…</p>;
  const nav = user.role === "parent" ? PARENT_NAV : NAV;
  const tabs = user.role === "parent" ? nav : nav.slice(0, MAIN_TABS);
  const rest = user.role === "parent" ? [] : nav.slice(MAIN_TABS);
  const active = (href: string) => (path.startsWith(href) ? "active" : "");
  const signOut = () => { auth.clear(); router.replace("/login"); };
  const grade = user.grade === "OL" ? "O/L" : user.grade ? `Grade ${user.grade}` : user.role;

  return (
    <Ctx.Provider value={user}>
      <div className="app">
        <aside className="side">
          <Link href="/" className="logo"><span className="logo-mark">🎓</span>Commerce LMS</Link>
          <nav className="nav" aria-label="Main">
            {nav.map(([href, label, icon]) => (
              <Link key={href} href={href} className={active(href)}><Icon name={icon} />{label}</Link>
            ))}
          </nav>
          <div className="me">
            <Avatar name={user.name} />
            <div className="who"><strong>{user.name}</strong><small className="muted">{grade}</small></div>
            <button className="secondary sm" onClick={signOut} aria-label="Sign out" title="Sign out"><Icon name="logout" size={16} /></button>
          </div>
        </aside>

        <div className="content">
          <header className="mobilebar">
            <Link href="/" className="logo" style={{ padding: 0 }}><span className="logo-mark" style={{ width: 34, height: 34 }}>🎓</span>Commerce LMS</Link>
            <Avatar name={user.name} small />
          </header>
          <main>{children}</main>
        </div>

        <nav className="tabbar" aria-label="Main">
          {tabs.map(([href, label, icon]) => (
            <Link key={href} href={href} className={active(href)}><Icon name={icon} />{label === "Model papers" ? "Papers" : label === "AI Tutor" ? "Tutor" : label}</Link>
          ))}
          {rest.length > 0 && <button onClick={() => setMore(true)}><Icon name="menu" />More</button>}
          {user.role === "parent" && <button onClick={signOut}><Icon name="logout" />Sign out</button>}
        </nav>

        {more && (
          <div className="sheet-wrap" onClick={() => setMore(false)}>
            <div className="sheet" onClick={(e) => e.stopPropagation()}>
              {rest.map(([href, label, icon]) => <Link key={href} href={href} onClick={() => setMore(false)}><Icon name={icon} />{label}</Link>)}
              <button className="item" onClick={signOut}><Icon name="logout" />Sign out</button>
            </div>
          </div>
        )}
      </div>
    </Ctx.Provider>
  );
}

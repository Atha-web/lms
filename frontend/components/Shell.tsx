"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useCallback, useEffect, useState, createContext, useContext } from "react";
import { api, auth, User } from "@/lib/api";
import Loader from "@/components/Loader";
import { Avatar, Icon } from "@/components/ui";
import LangMenu from "@/components/LangMenu";
import { asLang, Lang, TKey, translate } from "@/lib/i18n";

type Ctx = { user: User; lang: Lang; setLang: (l: Lang) => void; t: (key: TKey, vars?: Record<string, string | number>) => string };
const C = createContext<Ctx | null>(null);
export const useUser = () => useContext(C)!.user;
export const useI18n = () => useContext(C)!;

type Item = [href: string, key: TKey, icon: string];
const NAV: Item[] = [
  ["/dashboard", "navHome", "home"], ["/courses", "navLearn", "book"], ["/practice", "navPractice", "target"], ["/exam-papers", "navPapers", "file"],
  ["/tutor", "navTutor", "chat"], ["/notes", "navNotes", "note"], ["/community", "navCommunity", "forum"], ["/predictions", "navForecast", "chart"], ["/workbook", "navWorkbook", "calc"], ["/tasks", "navTasks", "layers"], ["/cards", "navCards", "cards"],
];
const TAB_LABEL: Partial<Record<TKey, TKey>> = { navPapers: "tabPapers", navTutor: "tabTutor" };
const MAIN_TABS = 4; // shown in the mobile tab bar; the rest live under "More"
const PARENT_NAV: Item[] = [["/parent", "navChildren", "users"]];
const TEACHER_NAV: Item[] = [
  ["/teacher", "navClass", "users"], ["/courses", "navLearn", "book"], ["/exam-papers", "navPapers", "file"], ["/tutor", "navTutor", "chat"],
  ["/notes", "navNotes", "note"], ["/community", "navCommunity", "forum"], ["/predictions", "navForecast", "chart"], ["/practice", "navPractice", "target"], ["/tasks", "navTasks", "layers"],
];

export default function Shell({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const path = usePathname();
  const [user, setUser] = useState<User | null>(null);
  const [more, setMore] = useState(false);

  useEffect(() => {
    if (!auth.get()) return router.replace("/login");
    api<User>("/auth/me").then(setUser).catch(() => router.replace("/login"));
  }, [router]);

  useEffect(() => {
    // parents only have the "My children" page; send them back if they open a learner page by URL
    if (user?.role === "parent" && !path.startsWith("/parent")) router.replace("/parent");
  }, [user, path, router]);

  const lang = asLang(user?.language);
  const t = useCallback((key: TKey, vars?: Record<string, string | number>) => translate(lang, key, vars), [lang]);
  const setLang = useCallback((l: Lang) => {
    setUser((u) => (u ? { ...u, language: l } : u)); // switch instantly, then save
    api("/auth/me", { method: "PATCH", json: { language: l } }).catch(() => {});
  }, []);

  if (!user) return <Loader label={translate("en", "loading")} />;
  const nav = user.role === "parent" ? PARENT_NAV : user.role === "teacher" ? TEACHER_NAV : NAV;
  const home = user.role === "parent" ? "/parent" : user.role === "teacher" ? "/teacher" : "/dashboard";
  const tabs = user.role === "parent" ? nav : nav.slice(0, MAIN_TABS);
  const rest = user.role === "parent" ? [] : nav.slice(MAIN_TABS);
  const active = (href: string) => (path.startsWith(href) ? "active" : "");
  const signOut = () => { auth.clear(); router.replace("/login"); };
  const grade = user.grade === "OL" ? "O/L" : user.grade ? `Grade ${user.grade}` : user.role;

  return (
    <C.Provider value={{ user, lang, setLang, t }}>
      <div className="app">
        <aside className="side">
          <div className="side-head">
            <Link href={home} className="logo" style={{ padding: 0 }}><span className="logo-mark"><Icon name="cap" size={20} /></span>Commerce LMS</Link>
            <LangMenu />
          </div>
          <nav className="nav" aria-label="Main">
            {nav.map(([href, key, icon]) => (
              <Link key={href} href={href} className={active(href)}><Icon name={icon} />{t(key)}</Link>
            ))}
          </nav>
          <div className="me">
            <Avatar name={user.name} />
            <div className="who"><strong>{user.name}</strong><small className="muted">{grade}</small></div>
            <button className="secondary sm" onClick={signOut} aria-label={t("signOut")} title={t("signOut")}><Icon name="logout" size={16} /></button>
          </div>
        </aside>

        <div className="content">
          <header className="mobilebar">
            <Link href={home} className="logo" style={{ padding: 0 }}><span className="logo-mark" style={{ width: 34, height: 34 }}><Icon name="cap" size={18} /></span>Commerce LMS</Link>
            <div className="row" style={{ gap: 8, flexWrap: "nowrap" }}><LangMenu /><Avatar name={user.name} small /></div>
          </header>
          <main>{children}</main>
        </div>

        <nav className="tabbar" aria-label="Main">
          {tabs.map(([href, key, icon]) => (
            <Link key={href} href={href} className={active(href)}><Icon name={icon} />{t(TAB_LABEL[key] ?? key)}</Link>
          ))}
          {rest.length > 0 && <button onClick={() => setMore(true)}><Icon name="menu" />{t("navMore")}</button>}
          {user.role === "parent" && <button onClick={signOut}><Icon name="logout" />{t("signOut")}</button>}
        </nav>

        {more && (
          <div className="sheet-wrap" onClick={() => setMore(false)}>
            <div className="sheet" onClick={(e) => e.stopPropagation()}>
              {rest.map(([href, key, icon]) => <Link key={href} href={href} onClick={() => setMore(false)}><Icon name={icon} />{t(key)}</Link>)}
              <button className="item" onClick={signOut}><Icon name="logout" />{t("signOut")}</button>
            </div>
          </div>
        )}
      </div>
    </C.Provider>
  );
}

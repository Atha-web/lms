"use client";
import type { ReactNode } from "react";
import { useI18n } from "@/components/Shell";
import RichText from "@/components/RichText";

/** Renders lesson text: "## " headings, "- " bullets, "> " worked-example lines, blank-line separated paragraphs. */
export default function LessonBody({ text }: { text: string }) {
  const { t } = useI18n();
  const lines = text.replace(/\r\n/g, "\n").split("\n");
  const out: ReactNode[] = [];
  let i = 0;
  let key = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) { i++; continue; }
    if (line.startsWith("## ")) { out.push(<h3 key={key++} className="lb-h">{line.slice(3)}</h3>); i++; continue; }
    if (line.startsWith("- ")) {
      const items: string[] = [];
      while (i < lines.length && lines[i].startsWith("- ")) items.push(lines[i++].slice(2));
      out.push(<ul key={key++} className="lb-ul">{items.map((x, j) => <li key={j}>{x}</li>)}</ul>);
      continue;
    }
    if (line.startsWith(">")) {
      const rows: string[] = [];
      while (i < lines.length && lines[i].startsWith(">")) rows.push(lines[i++].replace(/^>\s?/, ""));
      out.push(
        <div key={key++} className="lb-ex">
          <strong>{t("lExample")}</strong>
          {rows.some((r) => r.includes("|")) ? <RichText text={rows.join("\n")} /> : rows.map((r, j) => (r.trim() ? <p key={j}>{r}</p> : null))}
        </div>,
      );
      continue;
    }
    const para: string[] = [];
    while (i < lines.length && lines[i].trim() && !/^(## |- |>)/.test(lines[i])) para.push(lines[i++]);
    out.push(para.some((p) => p.includes("|")) ? <div key={key++} className="lb-p"><RichText text={para.join("\n")} /></div> : <p key={key++} className="lb-p">{para.join(" ")}</p>);
  }
  return <div className="lb">{out}</div>;
}

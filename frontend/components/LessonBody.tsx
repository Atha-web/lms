"use client";
import type { ReactNode } from "react";
import RichText from "@/components/RichText";
import WorkedExample from "@/components/WorkedExample";

/** Renders lesson text: "## " headings, "- " bullets, "> " worked-example lines, blank-line separated paragraphs. */
export default function LessonBody({ text }: { text: string }) {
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
      out.push(<WorkedExample key={key++} rows={rows} />);
      continue;
    }
    const para: string[] = [];
    while (i < lines.length && lines[i].trim() && !/^(## |- |>)/.test(lines[i])) para.push(lines[i++]);
    out.push(para.some((p) => p.includes("|")) ? <div key={key++} className="lb-p"><RichText text={para.join("\n")} /></div> : <p key={key++} className="lb-p">{para.join(" ")}</p>);
  }
  return <div className="lb">{out}</div>;
}

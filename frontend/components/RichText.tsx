import type { ReactNode } from "react";

const isRow = (line: string) => line.includes("|");
const isNumber = (s: string) => /^[\s(+\-−]*[\d.,]+\)?%?\s*$/.test(s);

/** A text table: first row is the header, short rows are padded, numbers align right, a "Total" row is emphasised. */
export function TextTable({ rows }: { rows: string[][] }) {
  const cols = Math.max(...rows.map((r) => r.length));
  const cells = rows.map((r) => Array.from({ length: cols }, (_, i) => r[i] ?? ""));
  const [head, ...body] = cells;
  return (
    <div className="rt-wrap">
      <table className="rt-table">
        <thead><tr>{head.map((c, i) => <th key={i} className={i > 0 ? "num" : ""}>{c}</th>)}</tr></thead>
        <tbody>
          {body.map((r, i) => (
            <tr key={i} className={/^total/i.test(r[0]) ? "rt-total" : ""}>
              {r.map((c, j) => <td key={j} className={j > 0 && (isNumber(c) || c === "") ? "num" : ""}>{c}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** Plain text that may contain "a | b | c" lines. Consecutive pipe lines become a table; everything else keeps its line breaks. */
export default function RichText({ text }: { text: string }) {
  const lines = String(text ?? "").replace(/\r\n/g, "\n").split("\n");
  const out: ReactNode[] = [];
  let buf: string[] = [];
  let i = 0;
  const flush = () => { if (buf.length) { out.push(<span key={out.length} style={{ whiteSpace: "pre-wrap" }}>{buf.join("\n")}</span>); buf = []; } };
  while (i < lines.length) {
    if (isRow(lines[i])) {
      const block: string[] = [];
      while (i < lines.length && isRow(lines[i])) block.push(lines[i++]);
      if (block.length >= 2) {
        flush();
        out.push(<TextTable key={out.length} rows={block.map((l) => l.split("|").map((c) => c.trim()))} />);
        continue;
      }
      buf.push(...block);
      continue;
    }
    buf.push(lines[i++]);
  }
  flush();
  return <>{out}</>;
}

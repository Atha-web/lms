"use client";
/** Draws the diagram the AI tutor attaches to an answer (see backend/app/services/visuals.py). */

type Line = { label: string; points: number[][]; tone?: string; dashed?: boolean };
type Mark = { label: string; at: number[] };
type Box = { title: string; body: string; tone: string };
type Entry = { label: string; amount: string };
type Account = { name: string; debit: Entry[]; credit: Entry[] };
export type Visual =
  | { kind: "chart"; title: string; x: string; y: string; lines: Line[]; marks: Mark[]; caption?: string }
  | { kind: "taccounts"; title: string; accounts: Account[]; caption?: string }
  | { kind: "boxes"; title: string; layout: string; ops: string[]; boxes: Box[]; caption?: string }
  | { kind: "flow"; title: string; steps: { title: string; body: string }[]; caption?: string };

const TONE: Record<string, string> = { demand: "#0278bd", supply: "#d9822b", alt: "#7a5cc7" };
const X0 = 44, Y0 = 196, W = 250, H = 170; // plot origin (bottom-left) and size inside a 320x240 viewBox
const px = (x: number) => X0 + (x / 100) * W;
const py = (y: number) => Y0 - (y / 100) * H;

function Chart({ v }: { v: Extract<Visual, { kind: "chart" }> }) {
  return (
    <svg className="viz-chart" viewBox="0 0 320 240" role="img" aria-label={v.title}>
      <path d={`M${X0} ${Y0 - H - 6} V${Y0} H${X0 + W + 6}`} fill="none" stroke="var(--muted)" strokeWidth="1.5" />
      <path d={`M${X0 - 4} ${Y0 - H + 2} L${X0} ${Y0 - H - 8} L${X0 + 4} ${Y0 - H + 2} M${X0 + W - 2} ${Y0 - 4} L${X0 + W + 8} ${Y0} L${X0 + W - 2} ${Y0 + 4}`} fill="none" stroke="var(--muted)" strokeWidth="1.5" />
      <text x={X0 + W / 2} y={228} textAnchor="middle" className="viz-axis">{v.x}</text>
      <text transform={`translate(12 ${Y0 - H / 2}) rotate(-90)`} textAnchor="middle" className="viz-axis">{v.y}</text>
      {v.marks.map((m) => (
        <g key={m.label}>
          <path d={`M${X0} ${py(m.at[1])} H${px(m.at[0])} V${Y0}`} fill="none" stroke="var(--muted)" strokeDasharray="3 4" />
        </g>
      ))}
      {v.lines.map((l) => {
        const [a, b] = [l.points[0], l.points[l.points.length - 1]];
        const c = TONE[l.tone ?? "demand"];
        return (
          <g key={l.label}>
            <line x1={px(a[0])} y1={py(a[1])} x2={px(b[0])} y2={py(b[1])} stroke={c} strokeWidth="3" strokeLinecap="round" strokeDasharray={l.dashed ? "7 5" : undefined} />
            <text x={px(b[0]) + (b[0] > 85 ? -4 : 6)} y={py(b[1]) + (b[1] > 50 ? -8 : 14)} fill={c} className="viz-label" textAnchor={b[0] > 85 ? "end" : "start"}>{l.label}</text>
          </g>
        );
      })}
      {v.marks.map((m) => (
        <g key={m.label + "d"}>
          <circle cx={px(m.at[0])} cy={py(m.at[1])} r="5" fill="#fff" stroke="var(--fg)" strokeWidth="2" />
          <text x={px(m.at[0]) + 9} y={py(m.at[1]) - 7} className="viz-label">{m.label}</text>
        </g>
      ))}
    </svg>
  );
}

function TAccounts({ v }: { v: Extract<Visual, { kind: "taccounts" }> }) {
  return (
    <div className="viz-t">
      {v.accounts.map((a) => (
        <div key={a.name} className="viz-tacc">
          <div className="viz-tname">{a.name}</div>
          <div className="viz-tcols">
            <div><small>Dr</small>{a.debit.map((e, i) => <div key={i} className="viz-entry">{e.label}<b>{e.amount}</b></div>)}</div>
            <div><small>Cr</small>{a.credit.map((e, i) => <div key={i} className="viz-entry">{e.label}<b>{e.amount}</b></div>)}</div>
          </div>
        </div>
      ))}
    </div>
  );
}

function Boxes({ v }: { v: Extract<Visual, { kind: "boxes" }> }) {
  const row = v.layout === "row";
  const cls = row ? "viz-row" : v.layout === "five" ? "viz-five" : v.layout === "grid3" ? "viz-grid3" : "viz-grid2";
  return (
    <div className={cls}>
      {v.boxes.map((b, i) => (
        <div key={b.title} style={{ display: "contents" }}>
          {row && i > 0 && <span className="viz-op" aria-hidden>{v.ops[i - 1] ?? "+"}</span>}
          <div className={`viz-box tint-${b.tone}`}><strong>{b.title}</strong><span>{b.body}</span></div>
        </div>
      ))}
    </div>
  );
}

function Flow({ v }: { v: Extract<Visual, { kind: "flow" }> }) {
  return (
    <ol className="viz-flow">
      {v.steps.map((s, i) => (
        <li key={s.title}><span className="q-num">{i + 1}</span><div><strong>{s.title}</strong><span>{s.body}</span></div></li>
      ))}
    </ol>
  );
}

export default function TutorVisual({ visual, label }: { visual: Visual; label: string }) {
  return (
    <figure className="viz">
      <figcaption><span className="chip brand">{label}</span> <strong style={{ flex: "1 1 120px" }}>{visual.title}</strong></figcaption>
      {visual.kind === "chart" && <Chart v={visual} />}
      {visual.kind === "taccounts" && <TAccounts v={visual} />}
      {visual.kind === "boxes" && <Boxes v={visual} />}
      {visual.kind === "flow" && <Flow v={visual} />}
      {visual.caption && <p className="viz-cap">{visual.caption}</p>}
    </figure>
  );
}

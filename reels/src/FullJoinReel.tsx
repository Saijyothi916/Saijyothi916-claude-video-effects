import React from "react";
import { AbsoluteFill, Easing, OffthreadVideo, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont } from "@remotion/fonts";
import FACES from "./fullJoinFaces.json";
import SEGS from "./fullJoinSegs.json";

const TELUGU = "ReelTelugu";
const INTER = "ReelInter";
const MONO = "ReelMono";
loadFont({ family: TELUGU, url: staticFile("fonts/telugu.woff2"), weight: "100 900", unicodeRange: "U+0951-0952, U+0964-0965, U+0C00-0C7F, U+1CDA, U+1CF2, U+200C-200D, U+25CC" });
loadFont({ family: INTER, url: staticFile("fonts/inter.woff2"), weight: "100 900" });
loadFont({ family: MONO, url: staticFile("fonts/mono.woff2"), weight: "100 900" });

// Times are SOURCE seconds. The rough cut removes silences, so output time maps to source time segment by segment.
const outToSrc = (rt: number) => {
  const segs = SEGS as number[][];
  let seg = segs[0];
  for (const sg of segs) if (rt >= sg[1]) seg = sg;
  return seg[0] + (rt - seg[1]);
};
const ACCENT = "#FFB547";
const TEXT_FONT = `${INTER}, ${TELUGU}, sans-serif`;

const ease = Easing.out(Easing.cubic);
const smooth = Easing.inOut(Easing.cubic);
const ramp = (t: number, a: number, dur = 0.45) =>
  interpolate(t, [a, a + dur], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });
const sramp = (t: number, a: number, dur = 0.6) =>
  interpolate(t, [a, a + dur], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: smooth });
const win = (t: number, a: number, b: number, inD = 0.45, outD = 0.3) => Math.min(ramp(t, a, inD), 1 - ramp(t, b - outD, outD));
const lerp = (a: number, b: number, k: number) => a + (b - a) * k;

// ---------------- layout (same as the GROUP BY reel) ----------------
const SEAM = 768;
const SEAM_BIG = 680;
const ENLARGE = { from: 32.0, to: 52.3 };
const OUTRO_ZOOM = 57.95;
const CAP_TOP = 1400, CAP_BOTTOM = 1567;
const OUT_TOP = 1570;

// ---------------- captions ----------------
type Cap = { a: number; b: number; text: string; code?: boolean };
const CAPS: Cap[] = [
  { a: 0.2, b: 2.85, text: "మీరు ఎప్పుడైనా online shopping చేశారా?" },
  { a: 2.95, b: 6.08, text: "ఒకసారి మీ దగ్గర రెండు tables ఉన్నాయనుకోండి." },
  { a: 6.1, b: 7.6, text: "ఒకటి Customers table," },
  { a: 7.6, b: 9.6, text: "ఇంకొకటి Orders table." },
  { a: 9.7, b: 12.2, text: "Customers table లో customer details ఉంటాయి." },
  { a: 12.3, b: 15.35, text: "Orders table లో వాళ్లు చేసిన orders ఉంటాయి." },
  { a: 15.45, b: 17.6, text: "ఇప్పుడు మనకు ఏం కావాలి అంటే," },
  { a: 17.7, b: 20.1, text: "orders చేసిన customers మాత్రమే కాదు," },
  { a: 20.2, b: 21.95, text: "ఇంకా ఒక్క order కూడా చేయని" },
  { a: 21.95, b: 23.6, text: "customers details కూడా కావాలి." },
  { a: 23.95, b: 25.55, text: "అలాగే, customer details" },
  { a: 25.55, b: 27.95, text: "match కాని orders కూడా చూడాలి అనుకుందాం." },
  { a: 28.0, b: 29.2, text: "అప్పుడు ఏం చేస్తాం?" },
  { a: 29.3, b: 32.0, text: "That's where we use FULL OUTER JOIN!" },
  { a: 32.05, b: 35.6, text: "ఇది రెండు tables లో ఉన్న అన్ని records ని చూపిస్తుంది." },
  { a: 35.7, b: 38.55, text: "Matching records ఉంటే కలిపి చూపిస్తుంది." },
  { a: 38.6, b: 39.85, text: "Match లేకపోతే" },
  { a: 39.9, b: 43.1, text: "ఆ table కి సంబంధించిన columns లో NULL వస్తుంది." },
  { a: 43.15, b: 45.15, text: "అంటే ఎవరు order చేశారు," },
  { a: 45.25, b: 46.85, text: "ఎవరు ఇంకా order చేయలేదు," },
  { a: 46.85, b: 49.55, text: "customer match కాని orders ఏమైనా ఉన్నాయా" },
  { a: 49.6, b: 51.2, text: "అన్నీ ఒకేసారి చూడొచ్చు!" },
  { a: 51.25, b: 52.2, text: "Simple కదా?" },
  { a: 52.25, b: 53.25, text: "ఇప్పుడు చెప్పండి," },
  { a: 53.3, b: 56.2, text: "రెండు tables లో ఉన్న అన్ని records కావాలంటే" },
  { a: 56.3, b: 57.95, text: "ఏ JOIN use చేస్తాం?" },
];
const KEYWORDS = ["FULL OUTER JOIN", "JOIN", "NULL", "Customers", "Orders", "Matching records", "అన్ని records"];
const MONO_KW = new Set(["FULL OUTER JOIN", "JOIN", "NULL"]);

const renderKeywords = (text: string, code?: boolean) => {
  const parts: React.ReactNode[] = [];
  let rest = text;
  let k = 0;
  while (rest.length) {
    let best = -1;
    let kw = "";
    for (const w of KEYWORDS) {
      const i = rest.indexOf(w);
      if (i >= 0 && (best < 0 || i < best || (i === best && w.length > kw.length))) {
        best = i;
        kw = w;
      }
    }
    if (best < 0) {
      parts.push(<span key={k++}>{rest}</span>);
      break;
    }
    if (best > 0) parts.push(<span key={k++}>{rest.slice(0, best)}</span>);
    parts.push(
      <span key={k++} style={{ color: ACCENT, fontFamily: code || MONO_KW.has(kw) ? MONO : TEXT_FONT, fontWeight: 900 }}>
        {kw}
      </span>,
    );
    rest = rest.slice(best + kw.length);
  }
  return parts;
};

const Captions: React.FC<{ t: number; hide: number }> = ({ t, hide }) => {
  const cap = CAPS.find((c) => t >= c.a && t < c.b);
  if (!cap || hide >= 1) return null;
  const p = ramp(t, cap.a, 0.22);
  const out = 1 - ramp(t, cap.b - 0.12, 0.12);
  const o = Math.min(p, out) * (1 - hide);
  return (
    <div style={{ position: "absolute", left: 40, width: 920, top: CAP_TOP, height: CAP_BOTTOM - CAP_TOP, display: "flex", alignItems: "center", justifyContent: "center" }}>
      <div
        style={{
          textAlign: "center",
          color: "white",
          fontFamily: cap.code ? MONO : TEXT_FONT,
          fontWeight: 900,
          fontSize: cap.code ? 50 : 58,
          lineHeight: 1.26,
          textShadow: "0 2px 10px rgba(0,0,0,0.6), 0 1px 2px rgba(0,0,0,0.5)",
          opacity: o,
          transform: `translateY(${(1 - p) * 12}px) scale(${0.96 + 0.04 * p})`,
        }}
      >
        {renderKeywords(cap.text, cap.code)}
      </div>
    </div>
  );
};

// ---------------- face track (for the outro push-in) ----------------
const faceAt = (rt: number) => {
  const f = FACES as number[][];
  let i = 0;
  while (i < f.length - 1 && f[i + 1][0] <= rt) i++;
  const a = f[i];
  const b = f[Math.min(i + 1, f.length - 1)];
  const k = b[0] === a[0] ? 0 : Math.min(1, Math.max(0, (rt - a[0]) / (b[0] - a[0])));
  return { x: a[1] + (b[1] - a[1]) * k, y: a[2] + (b[2] - a[2]) * k };
};
const smoothFace = (rt: number) => {
  let x = 0, y = 0, n = 0;
  for (let d = -0.75; d <= 0.75; d += 0.25) {
    const p = faceAt(Math.max(0, rt + d));
    x += p.x; y += p.y; n++;
  }
  return { x: x / n, y: y / n };
};

// ---------------- Workbench pieces ----------------
const TITLE_H = 42, TOOL_H = 52;
const BODY = TITLE_H + TOOL_H;
const C = {
  win: "#1e1f22", title: "#2b2d31", tool: "#26282c", gutter: "#6b7078", text: "#e8eaed",
  col: "#7fd1ff", punct: "#a8adb5", grid: "#36393f", head: "#2d3035", muted: "#8f949c",
  red: "#ff6b6b", green: "#7BE495",
};
const KIND: Record<string, string> = { match: "#7BE495", nocust: "#ff6b6b", noorder: "#FFB547" };

type Tok = { s: string; c: string };
const CodeLine: React.FC<{ toks: Tok[]; n: number; size: number; caret?: boolean; t: number }> = ({ toks, n, size, caret, t }) => {
  let left = n;
  const out: React.ReactNode[] = [];
  toks.forEach((tk, i) => {
    if (left <= 0) return;
    const s = tk.s.slice(0, left);
    left -= s.length;
    out.push(<span key={i} style={{ color: tk.c, fontWeight: tk.c === ACCENT ? 700 : 400 }}>{s}</span>);
  });
  const blink = Math.floor(t * 2.2) % 2 === 0;
  return (
    <span style={{ fontFamily: MONO, fontSize: size, whiteSpace: "pre" }}>
      {out}
      {caret ? <span style={{ display: "inline-block", width: 3, height: size * 1.1, marginLeft: 1, background: blink ? "#e8eaed" : "transparent", verticalAlign: "middle" }} /> : null}
    </span>
  );
};

const Pointer: React.FC<{ x: number; y: number; click?: number }> = ({ x, y, click = 0 }) => (
  <div style={{ position: "absolute", left: x, top: y, width: 0, height: 0, zIndex: 5 }}>
    {click > 0 && click < 1 ? (
      <div style={{ position: "absolute", left: -30 * (0.4 + click), top: -30 * (0.4 + click), width: 60 * (0.4 + click), height: 60 * (0.4 + click), borderRadius: "50%", border: `3px solid ${ACCENT}`, opacity: 1 - click }} />
    ) : null}
    <svg width="34" height="44" viewBox="0 0 30 40" style={{ position: "absolute", left: -3, top: -2 }}>
      <path d="M2 2 L2 32 L10 25 L15 37 L20 35 L15 23 L26 23 Z" fill="white" stroke="#111" strokeWidth="2" strokeLinejoin="round" />
    </svg>
  </div>
);
const PTR: [number, number, number][] = [
  [0, 980, 560], [9.6, 980, 560], [10.3, 200, 150], [12.0, 200, 150], [12.7, 700, 150], [15.3, 700, 150], [17.9, 250, 220],
  [20.3, 250, 230], [21.0, 250, 380], [23.8, 250, 380], [24.6, 760, 400], [27.9, 760, 400], [29.2, 980, 560], [30.9, 600, 250],
  [33.6, 600, 250], [34.35, 126, 68], [34.95, 126, 68], [35.9, 980, 600], [99, 980, 600],
];
const ptrAt = (t: number) => {
  let i = 0;
  while (i < PTR.length - 1 && PTR[i + 1][0] <= t) i++;
  const a = PTR[i];
  const b = PTR[Math.min(i + 1, PTR.length - 1)];
  if (a === b || t <= a[0]) return { x: a[1], y: a[2] };
  const k = smooth(Math.min(1, (t - a[0]) / (b[0] - a[0])));
  return { x: lerp(a[1], b[1], k), y: lerp(a[2], b[2], k) };
};

const Icon: React.FC<{ kind: "folder" | "save" | "bolt" | "boltCur" | "stop"; hot?: number }> = ({ kind, hot = 0 }) => {
  const col = "#c9ccd1";
  return (
    <div style={{ width: 44, height: 38, borderRadius: 6, display: "flex", alignItems: "center", justifyContent: "center", background: hot > 0 ? `rgba(255,181,71,${0.3 * hot})` : "transparent" }}>
      <svg width="28" height="28" viewBox="0 0 24 24">
        {kind === "folder" && <path d="M3 6h7l2 2h9v11H3z" fill="none" stroke={col} strokeWidth="1.8" />}
        {kind === "save" && <path d="M4 4h13l3 3v13H4zM8 4v5h8V4M8 20v-6h8v6" fill="none" stroke={col} strokeWidth="1.8" />}
        {kind === "bolt" && <path d="M13 2 4 14h7l-1 8 9-12h-7z" fill="#f2c94c" stroke="#b8901f" strokeWidth="1" />}
        {kind === "boltCur" && (<><path d="M11 2 3 13h6l-1 7 8-11h-6z" fill="#f2c94c" stroke="#b8901f" strokeWidth="1" /><path d="M17 13v8M14 17h6" stroke={col} strokeWidth="1.8" /></>)}
        {kind === "stop" && <circle cx="12" cy="12" r="7" fill="none" stroke={col} strokeWidth="1.8" />}
      </svg>
    </div>
  );
};
const hexRgb = (h: string) => {
  const n = parseInt(h.slice(1), 16);
  return `${(n >> 16) & 255},${(n >> 8) & 255},${n & 255}`;
};


// ---- view 0: interview question (thumbnail) ----
const QuestionView: React.FC = () => (
  <div style={{ position: "absolute", inset: 0, padding: "34px 48px" }}>
    <div style={{ fontFamily: INTER, fontWeight: 900, fontSize: 36, letterSpacing: "0.16em", color: ACCENT }}>SQL INTERVIEW QUESTION</div>
    <div style={{ marginTop: 20, fontFamily: INTER, fontWeight: 900, fontSize: 100, lineHeight: 1.04, letterSpacing: "-0.01em", color: "white", borderLeft: `10px solid ${ACCENT}`, paddingLeft: 30 }}>
      What is a <span style={{ color: ACCENT }}>FULL OUTER JOIN</span>?
    </div>
    <div style={{ marginTop: 26, display: "flex", gap: 14 }}>
      {["Customers", "Orders", "NULL"].map((s) => (
        <div key={s} style={{ fontFamily: MONO, fontWeight: 700, fontSize: 32, color: C.text, background: "#2a2d33", border: "1px solid #3d4048", padding: "8px 18px", borderRadius: 10 }}>{s}</div>
      ))}
    </div>
  </div>
);

// ---- view 1: Customers + Orders ----
const CUST: [string, string][] = [["1", "Ravi"], ["2", "Sita"], ["3", "Kiran"], ["4", "Anu"]];
const ORD: [string, string, string][] = [["101", "1", "Phone"], ["102", "2", "Laptop"], ["103", "1", "Shoes"], ["104", "6", "Watch"]];
const custKind = (id: string) => (ORD.some((o) => o[1] === id) ? "match" : "noorder");
const ordKind = (cid: string) => (CUST.some((c) => c[0] === cid) ? "match" : "nocust");
const TB = { top: 14, labelH: 44, headH: 56, rowH: 62 };
const RY = (i: number) => TB.top + TB.labelH + TB.headH + i * TB.rowH;

const Table: React.FC<{ x: number; cols: number[]; name: string; heads: string[]; rows: string[][]; appear: number; t: number; rowsAt: number; glow: number; tint: (i: number) => [string, number] }> = ({ x, cols, name, heads, rows, appear, t, rowsAt, glow, tint }) => {
  const cx = cols.map((_, i) => x + cols.slice(0, i).reduce((a, b) => a + b, 0));
  const w = cols.reduce((a, b) => a + b, 0);
  return (
    <div style={{ opacity: appear, transform: `translateY(${(1 - appear) * 14}px)` }}>
      <div style={{ position: "absolute", left: x, top: TB.top, width: w, height: TB.labelH, display: "flex", alignItems: "center", gap: 10, fontFamily: INTER, fontWeight: 800, fontSize: 27, color: glow > 0.5 ? ACCENT : C.text }}>
        <svg width="24" height="24" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="2" fill="none" stroke={C.col} strokeWidth="1.8" /><path d="M3 9h18M9 9v11" stroke={C.col} strokeWidth="1.8" /></svg>
        {name}
      </div>
      {heads.map((h, c) => (
        <div key={h} style={{ position: "absolute", left: cx[c], top: TB.top + TB.labelH, width: cols[c], height: TB.headH, background: C.head, borderBottom: `1px solid ${C.grid}`, display: "flex", alignItems: "center", paddingLeft: 14, fontFamily: INTER, fontWeight: 700, fontSize: 23, color: C.text }}>{h}</div>
      ))}
      {rows.map((r, i) => {
        const [col, k] = tint(i);
        return (
          <div key={i} style={{ opacity: ramp(t, rowsAt + i * 0.12, 0.3) }}>
            <div style={{ position: "absolute", left: x, top: RY(i), width: w, height: TB.rowH, background: `rgba(${hexRgb(col)},${0.18 * k})` }} />
            <div style={{ position: "absolute", left: x - 12, top: RY(i), width: 6, height: TB.rowH, background: col, opacity: k }} />
            {r.map((v, c) => (
              <div key={c} style={{ position: "absolute", left: cx[c], top: RY(i), width: cols[c], height: TB.rowH, borderBottom: `1px solid ${C.grid}`, display: "flex", alignItems: "center", paddingLeft: 14, fontFamily: /^\d+$/.test(v) ? MONO : INTER, fontSize: 31, color: k > 0.5 && c === (name === "Customers" ? 1 : 1) ? col : C.text, fontWeight: k > 0.5 ? 700 : 400 }}>{v}</div>
            ))}
          </div>
        );
      })}
      <div style={{ position: "absolute", left: x - 4, top: TB.top + TB.labelH - 4, width: w + 8, height: TB.headH + rows.length * TB.rowH + 8, border: `3px solid ${ACCENT}`, borderRadius: 10, opacity: glow }} />
    </div>
  );
};

const TablesView: React.FC<{ t: number }> = ({ t }) => {
  const cA = ramp(t, 6.3, 0.45);
  const oA = ramp(t, 7.65, 0.45);
  const cGlow = win(t, 9.75, 12.2, 0.35, 0.3);
  const oGlow = win(t, 12.35, 15.35, 0.35, 0.3);
  const m = ramp(t, 17.75, 0.45); // customers who ordered
  const no = ramp(t, 20.3, 0.45); // customers with no orders
  const nc = ramp(t, 24.7, 0.45); // orders with no customer
  const ask = win(t, 28.0, 29.3, 0.3, 0.2);
  const ct = (i: number): [string, number] => {
    const k = custKind(CUST[i][0]);
    return k === "match" ? [KIND.match, m] : [KIND.noorder, no];
  };
  const ot = (i: number): [string, number] => {
    const k = ordKind(ORD[i][1]);
    return k === "match" ? [KIND.match, m] : [KIND.nocust, nc];
  };
  const pills: [string, string, number][] = [
    [KIND.match, "ordered (match)", m],
    [KIND.noorder, "customer, no orders", no],
    [KIND.nocust, "order, no customer", nc],
  ];
  return (
    <div style={{ position: "absolute", inset: 0 }}>
      <Table x={24} cols={[170, 210]} name="Customers" heads={["Customer_ID", "Name"]} rows={CUST} appear={cA} t={t} rowsAt={6.45} glow={cGlow} tint={ct} />
      <Table x={460} cols={[160, 190, 246]} name="Orders" heads={["Order_ID", "Customer_ID", "Product"]} rows={ORD} appear={oA} t={t} rowsAt={7.8} glow={oGlow} tint={ot} />
      <div style={{ position: "absolute", left: 24, right: 24, top: RY(4) + 26, display: "flex", gap: 12, flexWrap: "wrap" }}>
        {pills.map(([c, l, o]) => (
          <div key={l} style={{ opacity: o, transform: `translateY(${(1 - o) * 8}px)`, display: "flex", alignItems: "center", gap: 10, fontFamily: INTER, fontWeight: 800, fontSize: 25, color: c, background: `rgba(${hexRgb(c)},0.12)`, border: `1.5px solid ${c}`, padding: "6px 14px", borderRadius: 10 }}>
            <span style={{ width: 12, height: 12, borderRadius: 6, background: c }} />{l}
          </div>
        ))}
      </div>
      <div style={{ position: "absolute", left: 0, right: 0, top: 150, textAlign: "center", opacity: ask, transform: `scale(${0.9 + 0.1 * ask})` }}>
        <span style={{ background: ACCENT, color: "#141414", fontFamily: INTER, fontWeight: 900, fontSize: 44, padding: "8px 24px", borderRadius: 14 }}>All of them at once?</span>
      </div>
    </div>
  );
};

// ---- view 2: the query ----
const K = ACCENT;
const LINES: Tok[][] = [
  [{ s: "SELECT", c: K }, { s: " c", c: C.text }, { s: ".Name", c: C.col }, { s: ", ", c: C.punct }, { s: "o", c: C.text }, { s: ".Order_ID", c: C.col }, { s: ", ", c: C.punct }, { s: "o", c: C.text }, { s: ".Product", c: C.col }],
  [{ s: "FROM", c: K }, { s: " Customers c", c: C.text }],
  [{ s: "FULL OUTER JOIN", c: K }, { s: " Orders o", c: C.text }],
  [{ s: "ON", c: K }, { s: " c", c: C.text }, { s: ".Customer_ID", c: C.col }, { s: " = ", c: C.punct }, { s: "o", c: C.text }, { s: ".Customer_ID", c: C.col }, { s: ";", c: C.punct }],
];
const TYPE: [number, number][][] = [
  [[0, 29.35], [37, 30.35]],
  [[0, 30.38], [16, 30.72]],
  [[0, 30.76], [15, 31.55], [24, 31.85]],
  [[0, 31.9], [33, 32.7]],
];
const typedChars = (t: number, sched: [number, number][]) => {
  if (t <= sched[0][1]) return 0;
  for (let i = 0; i < sched.length - 1; i++) {
    const [c0, t0] = sched[i];
    const [c1, t1] = sched[i + 1];
    if (t < t1) return Math.floor(c0 + (c1 - c0) * ((t - t0) / Math.max(0.001, t1 - t0)));
  }
  return sched[sched.length - 1][0];
};
const CODE_SIZE = 38;
const CH = CODE_SIZE * 0.6;
const CODE_X = 90;
const LINE_Y = (i: number) => 30 + i * 70;

const EditorView: React.FC<{ t: number }> = ({ t }) => {
  const n = TYPE.map((s) => typedChars(t, s));
  let current = 0;
  n.forEach((v, i) => { if (v > 0) current = i; });
  const z = 1 + 0.08 * Math.min(sramp(t, 32.1, 0.6), 1 - sramp(t, 34.2, 0.3));
  const hi = win(t, 30.76, 35.6, 0.35, 0.2);
  const lab = ramp(t, 32.55, 0.4);
  return (
    <div style={{ position: "absolute", inset: 0 }}>
      <div style={{ position: "absolute", inset: 0, transform: `scale(${z})`, transformOrigin: "0px 0px" }}>
        {[0, 1, 2, 3, 4, 5].map((i) => (
          <div key={i} style={{ position: "absolute", left: 0, width: 60, top: LINE_Y(i) + 6, textAlign: "right", color: i === current ? "#c9ccd1" : C.gutter, fontFamily: MONO, fontSize: 26 }}>{i + 1}</div>
        ))}
        <div style={{ position: "absolute", left: 72, top: LINE_Y(current) - 12, width: 1080, height: 70, background: "rgba(255,255,255,0.035)" }} />
        {hi > 0 ? (
          <>
            <div style={{ position: "absolute", left: CODE_X - 10, top: LINE_Y(2) - 8, width: 15 * CH + 20, height: CODE_SIZE * 1.45, borderRadius: 9, background: `rgba(255,181,71,${0.18 * hi})`, border: `3px solid rgba(255,181,71,${hi})` }} />
            <div style={{ position: "absolute", left: CODE_X - 10, top: LINE_Y(4) + 4, opacity: lab * hi, transform: `translateY(${(1 - lab) * 8}px)`, background: ACCENT, color: "#141414", fontFamily: INTER, fontWeight: 900, fontSize: 32, padding: "8px 18px", borderRadius: 10 }}>
              ALL rows from BOTH tables
            </div>
          </>
        ) : null}
        {LINES.map((toks, i) => (
          <div key={i} style={{ position: "absolute", left: CODE_X, top: LINE_Y(i) }}>
            <CodeLine toks={toks} n={n[i]} size={CODE_SIZE} caret={i === current && t < 34.4} t={t} />
          </div>
        ))}
      </div>
    </div>
  );
};

// ---- view 3: result grid with NULLs ----
type RRow = { name: string; oid: string; prod: string; kind: "match" | "noorder" | "nocust" };
const RES: RRow[] = [
  { name: "Ravi", oid: "101", prod: "Phone", kind: "match" },
  { name: "Ravi", oid: "103", prod: "Shoes", kind: "match" },
  { name: "Sita", oid: "102", prod: "Laptop", kind: "match" },
  { name: "Kiran", oid: "NULL", prod: "NULL", kind: "noorder" },
  { name: "Anu", oid: "NULL", prod: "NULL", kind: "noorder" },
  { name: "NULL", oid: "104", prod: "Watch", kind: "nocust" },
];
const ResultView: React.FC<{ t: number }> = ({ t }) => {
  const ly = (i: number) => 10 + i * 30;
  const run = ramp(t, 35.6, 0.3);
  const gridTop = 140;
  const rowAt = (r: RRow, i: number) => (r.kind === "match" ? 36.1 + i * 0.35 : 38.9 + (i - 3) * 0.4);
  const nullP = ramp(t, 42.0, 0.35);
  // which kind is being talked about
  const focus = t >= 49.6 ? "all" : t >= 46.85 ? "nocust" : t >= 45.25 ? "noorder" : t >= 43.15 ? "match" : "none";
  const status: Record<string, [string, string]> = {
    match: [KIND.match, "ordered"], noorder: [KIND.noorder, "not ordered yet"], nocust: [KIND.nocust, "order without customer"], all: [C.green, "✓ 6 rows: everything at once"], none: [C.muted, ""],
  };
  const cols = [{ x: 40, w: 300, h: "Name" }, { x: 340, w: 280, h: "Order_ID" }, { x: 620, w: 420, h: "Product" }];
  return (
    <div style={{ position: "absolute", inset: 0 }}>
      {LINES.map((toks, i) => (
        <div key={i} style={{ position: "absolute", left: 0, top: ly(i), display: "flex" }}>
          <span style={{ width: 60, textAlign: "right", color: C.gutter, fontFamily: MONO, fontSize: 18, marginRight: 30, marginTop: 3 }}>{i + 1}</span>
          <CodeLine toks={toks} n={99} size={21} t={t} />
        </div>
      ))}
      <div style={{ position: "absolute", left: 0, right: 0, top: gridTop - 8, height: 46, background: C.tool, display: "flex", alignItems: "center", padding: "0 24px", gap: 24, fontFamily: INTER, fontSize: 22, color: C.muted, borderTop: `1px solid ${C.grid}`, borderBottom: `1px solid ${C.grid}`, opacity: run }}>
        <span style={{ color: C.text, fontWeight: 600 }}>Result Grid</span>
        <div style={{ flex: 1 }} />
        <span style={{ color: status[focus][0], fontWeight: 800, fontSize: 24 }}>{status[focus][1]}</span>
      </div>
      {cols.map((c) => (
        <div key={c.h} style={{ position: "absolute", left: c.x, top: gridTop + 44, width: c.w, height: 60, background: C.head, borderBottom: `1px solid ${C.grid}`, display: "flex", alignItems: "center", paddingLeft: 22, fontFamily: INTER, fontWeight: 700, fontSize: 30, color: ACCENT, opacity: run }}>{c.h}</div>
      ))}
      {RES.map((r, i) => {
        const a = ramp(t, rowAt(r, i), 0.3);
        const y = gridTop + 104 + i * 62;
        const col = KIND[r.kind];
        const on = focus === r.kind || focus === "all";
        const dim = focus !== "none" && !on ? 0.4 : 1;
        const vals = [r.name, r.oid, r.prod];
        return (
          <div key={i} style={{ opacity: a * dim, transform: `translateY(${(1 - a) * 10}px)` }}>
            <div style={{ position: "absolute", left: 40, top: y, width: 1000, height: 62, background: on ? `rgba(${hexRgb(col)},0.14)` : "transparent" }} />
            <div style={{ position: "absolute", left: 22, top: y, width: 7, height: 62, background: col }} />
            {vals.map((v, c) => {
              const isNull = v === "NULL";
              return (
                <div key={c} style={{ position: "absolute", left: cols[c].x, top: y, width: cols[c].w, height: 62, borderBottom: `1px solid ${C.grid}`, display: "flex", alignItems: "center", paddingLeft: 22 }}>
                  {isNull ? (
                    <span style={{ opacity: nullP, fontFamily: MONO, fontWeight: 700, fontStyle: "italic", fontSize: 30, color: C.red, background: `rgba(255,107,107,${0.16 * nullP})`, padding: "0 10px", borderRadius: 6 }}>NULL</span>
                  ) : (
                    <span style={{ fontFamily: /^\d+$/.test(v) ? MONO : INTER, fontSize: 33, fontWeight: c === 0 ? 700 : 500, color: c === 0 ? col : C.text }}>{v}</span>
                  )}
                </div>
              );
            })}
          </div>
        );
      })}
    </div>
  );
};

// ---- view 4: challenge ----
const ChallengeView: React.FC<{ t: number }> = ({ t }) => {
  const q = ramp(t, 52.3, 0.45);
  const hi = ramp(t, 54.4, 0.35);
  const row = ramp(t, 56.3, 0.4);
  const qm = ramp(t, 56.7, 0.4);
  const pulse = 1 + 0.05 * Math.sin(Math.max(0, t - 56.7) * 6);
  return (
    <div style={{ position: "absolute", inset: 0, padding: "0 50px" }}>
      <div style={{ marginTop: 34, opacity: q, fontFamily: INTER, fontWeight: 900, fontSize: 28, letterSpacing: "0.18em", color: ACCENT }}>INTERVIEW CHALLENGE</div>
      <div style={{ marginTop: 16, opacity: q, transform: `translateY(${(1 - q) * 12}px)`, fontFamily: INTER, fontWeight: 900, fontSize: 62, lineHeight: 1.14, color: "white" }}>
        Need <span style={{ color: hi > 0.5 ? ACCENT : "white" }}>ALL</span> records from <span style={{ color: hi > 0.5 ? ACCENT : "white" }}>BOTH</span> tables?
      </div>
      <div style={{ position: "absolute", left: 50, right: 50, top: 290, display: "flex", alignItems: "center", justifyContent: "center", gap: 22, fontFamily: MONO, fontWeight: 900, fontSize: 40, opacity: row, flexWrap: "wrap" }}>
        {["INNER", "LEFT", "RIGHT"].map((s) => <span key={s} style={{ color: C.muted }}>{s} JOIN</span>)}
      </div>
      <div style={{ position: "absolute", left: 0, right: 0, top: 380, textAlign: "center", opacity: qm }}>
        <span style={{ display: "inline-block", transform: `scale(${pulse})`, background: ACCENT, color: "#141414", fontFamily: MONO, fontWeight: 900, fontSize: 72, padding: "4px 28px", borderRadius: 16 }}>? JOIN</span>
      </div>
    </div>
  );
};

// ---- Action Output pane ----
const OutputPane: React.FC<{ t: number; top: number }> = ({ t, top }) => {
  const rows = [
    { at: -1, n: 1, time: "00:13:52", sql: "SET search_path TO shop_db", msg: "OK" },
    { at: 6.3, n: 2, time: "00:14:06", sql: "SELECT * FROM Customers", msg: "4 row(s) returned" },
    { at: 7.65, n: 3, time: "00:14:08", sql: "SELECT * FROM Orders", msg: "4 row(s) returned" },
    { at: 35.6, n: 4, time: "00:14:35", sql: "SELECT c.Name, o.Order_ID, o.Product FROM Customers c FULL OUTER JOIN Orders o ...", msg: "6 row(s) returned" },
  ];
  return (
    <div style={{ position: "absolute", left: 0, top, width: 1080, height: 1920 - top, background: "#1a1b1e", borderTop: `1px solid ${C.grid}` }}>
      <div style={{ height: 44, background: C.tool, display: "flex", alignItems: "center", padding: "0 24px", gap: 18, fontFamily: INTER, fontSize: 21, color: C.muted, borderBottom: `1px solid ${C.grid}` }}>
        <span style={{ color: C.text, fontWeight: 600 }}>Output</span>
        <span>Action Output ▾</span>
      </div>
      <div style={{ display: "flex", padding: "8px 24px", fontFamily: INTER, fontSize: 18, color: C.muted }}>
        <span style={{ width: 70 }}>#</span><span style={{ width: 130 }}>Time</span><span style={{ flex: 1 }}>Action</span><span style={{ width: 230 }}>Message</span>
      </div>
      {rows.map((r) => (
        <div key={r.n} style={{ display: "flex", alignItems: "center", padding: "12px 24px", fontFamily: MONO, fontSize: 21, color: C.text, opacity: ramp(t, r.at, 0.3), borderTop: `1px solid ${C.grid}` }}>
          <span style={{ width: 70, color: C.green }}>✓ {r.n}</span>
          <span style={{ width: 130, color: C.muted }}>{r.time}</span>
          <span style={{ flex: 1, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis", paddingRight: 16 }}>{r.sql}</span>
          <span style={{ width: 230, color: C.muted }}>{r.msg}</span>
        </div>
      ))}
    </div>
  );
};

const Workbench: React.FC<{ t: number; top: number }> = ({ t, top }) => {
  const views: { from: number; to: number; el: React.ReactNode }[] = [
    { from: -1, to: 3.0, el: <QuestionView /> },
    { from: 3.0, to: 29.3, el: <TablesView t={t} /> },
    { from: 29.3, to: 35.6, el: <EditorView t={t} /> },
    { from: 35.6, to: 52.25, el: <ResultView t={t} /> },
    { from: 52.25, to: 99, el: <ChallengeView t={t} /> },
  ];
  const tab = t < 3.0 ? "Interview Q" : t < 29.3 ? "shop_db · Tables" : t < 52.25 ? "Query 1*" : "Interview Q";
  const ptr = ptrAt(t);
  const click = t > 34.35 && t < 34.95 ? (t - 34.35) / 0.6 : 0;
  const boltHot = win(t, 34.1, 35.2, 0.2, 0.3);
  const contentH = CAP_TOP - 8 - (top + BODY);
  return (
    <div style={{ position: "absolute", left: 0, top, width: 1080, height: 1920 - top, background: C.win, overflow: "hidden" }}>
      <div style={{ height: TITLE_H, background: C.title, display: "flex", alignItems: "center", padding: "0 22px", gap: 10 }}>
        {["#ff5f57", "#febc2e", "#28c840"].map((c) => <div key={c} style={{ width: 15, height: 15, borderRadius: 8, background: c }} />)}
        <div style={{ marginLeft: 18, fontFamily: INTER, fontWeight: 600, fontSize: 21, color: "#c9ccd1" }}>SQL Workbench</div>
        <div style={{ marginLeft: 10, fontFamily: INTER, fontSize: 20, color: C.muted }}>— PostgreSQL 16 · shop_db</div>
      </div>
      <div style={{ height: TOOL_H, background: C.tool, display: "flex", alignItems: "center", padding: "0 14px", gap: 4, borderBottom: `1px solid ${C.grid}` }}>
        <Icon kind="folder" /><Icon kind="save" /><Icon kind="bolt" hot={boltHot} /><Icon kind="boltCur" /><Icon kind="stop" />
        <div style={{ marginLeft: 18, background: C.win, color: C.text, fontFamily: INTER, fontSize: 21, padding: "9px 18px", borderRadius: "8px 8px 0 0", marginTop: 12 }}>{tab}</div>
      </div>
      <div style={{ position: "absolute", left: 0, top: BODY, width: 1080, height: contentH, overflow: "hidden" }}>
        {views.map((v, i) => {
          const o = Math.min(v.from < 0 ? 1 : ramp(t, v.from, 0.3), 1 - ramp(t, v.to - 0.2, 0.2));
          if (o <= 0) return null;
          return <div key={i} style={{ position: "absolute", inset: 0, opacity: o }}>{v.el}</div>;
        })}
      </div>
      <div style={{ position: "absolute", left: 0, right: 0, top: CAP_TOP - 8 - top, height: 1, background: C.grid }} />
      {t > 9.5 && t < 36.0 ? <Pointer x={ptr.x} y={ptr.y} click={click} /> : null}
    </div>
  );
};

const EndCard: React.FC<{ t: number }> = ({ t }) => {
  const o = ramp(t, 58.15, 0.45);
  if (o <= 0) return null;
  return (
    <div style={{ position: "absolute", left: 60, width: 900, top: 1150, opacity: o, transform: `translateY(${(1 - o) * 24}px)`, background: "rgba(17,19,23,0.86)", borderRadius: 26, padding: "30px 40px 34px", borderLeft: `7px solid ${ACCENT}` }}>
      <div style={{ fontFamily: INTER, fontWeight: 900, fontSize: 64, lineHeight: 1.12, color: "white" }}>
        <span style={{ color: ACCENT }}>Comment</span> your answer!
      </div>
      <div style={{ marginTop: 8, fontFamily: INTER, fontWeight: 800, fontSize: 38, color: "white" }}>
        Follow for more <span style={{ fontFamily: MONO, color: ACCENT }}>SQL</span> interview questions
      </div>
    </div>
  );
};

// ---------------- main ----------------
export const FullJoinReel: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const rt = frame / fps;
  const t = outToSrc(rt);
  const big = Math.min(sramp(t, ENLARGE.from, 0.6), 1 - sramp(t, ENLARGE.to - 0.6, 0.6));
  const outro = sramp(t, OUTRO_ZOOM, 0.6);
  const seam = lerp(lerp(SEAM, SEAM_BIG, big), 1920, outro);
  const shift = lerp(lerp(230, 280, big), 0, outro);
  const { x: fx, y: fy } = smoothFace(rt);
  const push = 1 + 0.08 * sramp(t, OUTRO_ZOOM + 0.1, 1.6);
  // jump cuts: alternate the framing slightly at every silence cut, so each cut reads as a deliberate shot change
  const segIdx = (SEGS as number[][]).reduce((k, sg, i) => (rt >= sg[1] ? i : k), 0);
  const cutZoom = segIdx % 2 === 1 ? 1.06 : 1.0;
  return (
    <AbsoluteFill style={{ background: C.win }}>
      <div style={{ position: "absolute", left: 0, top: 0, width: 1080, height: seam, overflow: "hidden" }}>
        <div style={{ position: "absolute", left: 0, top: -shift, width: 1080, height: 1920, transform: `scale(${push * cutZoom})`, transformOrigin: `${fx}px ${fy}px` }}>
          <OffthreadVideo src={staticFile("sqlfulljoin/video.mp4")} style={{ width: 1080, height: 1920 }} />
        </div>
      </div>
      {seam < 1919 ? <Workbench t={t} top={seam} /> : null}
      {seam < 1919 ? <OutputPane t={t} top={Math.max(OUT_TOP, seam)} /> : null}
      <Captions t={t} hide={outro} />
      <EndCard t={t} />
    </AbsoluteFill>
  );
};

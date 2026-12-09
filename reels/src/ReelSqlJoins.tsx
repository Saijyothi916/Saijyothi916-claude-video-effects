import React from "react";
import {
  AbsoluteFill, Easing, Freeze, continueRender, delayRender, OffthreadVideo, interpolate, spring,
  staticFile, useCurrentFrame, useVideoConfig,
} from "remotion";
import DATA from "./sqljoins-lines.json";

const INTER = "InterLocal";
const MONO = "JBMonoLocal";
if (typeof document !== "undefined") {
  const h = delayRender("fonts");
  const faces = [
    new FontFace(INTER, `url(${staticFile("fonts/Inter.ttf")})`, { weight: "100 900" }),
    new FontFace(MONO, `url(${staticFile("fonts/JetBrainsMono.woff2")})`, { weight: "100 800" }),
  ];
  Promise.all(faces.map((f) => f.load().then((ff) => (document.fonts as unknown as { add: (f: FontFace) => void }).add(ff))))
    .then(() => continueRender(h))
    .catch((e) => { console.error(e); continueRender(h); });
}

export const FPS = 30;
const VIDEO_DUR = DATA.duration; // 47.167
const END_CARD = 2.6;
export const TOTAL_FRAMES = Math.round((VIDEO_DUR + END_CARD) * FPS);

// ---------- palette (one system for the whole video) ----------
const C = {
  ink: "#0B1020",
  panel: "#161A26",
  panel2: "#1D2231",
  bar: "#232838",
  grid: "#2A3042",
  text: "#E8ECF4",
  mute: "#8A93A8",
  accent: "#FFD43B", // SQL keywords / highlights
  left: "#38BDF8", // left table
  right: "#C084FC", // right table
  ok: "#34D399",
  nul: "#F87171",
};

type Word = { text: string; start: number; end: number; key: boolean };
type Line = { i: number; text: string; start: number; end: number; words: Word[] };
const LINES = DATA.lines as Line[];
const L = (i: number) => LINES[i];
const findWord = (li: number, txt: string, n = 1) => {
  const norm = (s: string) => s.toLowerCase().replace(/[^a-z0-9]/g, "");
  const hits = LINES[li].words.filter((w) => norm(w.text) === norm(txt));
  if (hits.length < n) throw new Error(`no ${txt} in line ${li}`);
  return hits[n - 1].start;
};

const ease = Easing.bezier(0.22, 1, 0.36, 1);
const fade = (t: number, a: number, b: number, inDur = 0.4, outDur = 0.3) =>
  interpolate(t, [a, a + inDur, b - outDur, b], [0, 1, 1, 0], {
    extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease,
  });
const rise = (t: number, a: number, d = 0.45) =>
  interpolate(t, [a, a + d], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });

// ---------- modes / timeline ----------
type Mode = "talk" | "split";
type Shot = { from: number; mode: Mode; z: number; cx: number; cy: number; orbit: number; drift: number };
const SPLIT = { z: 1.05, cx: 540, cy: 1006 };
const SHOTS: Shot[] = [
  { from: 0, mode: "talk", z: 1.12, cx: 540, cy: 900, orbit: 2.2, drift: 0.04 },
  { from: L(1).start, mode: "split", ...SPLIT, orbit: 0.8, drift: 0.02 },
  { from: L(3).start, mode: "talk", z: 1.14, cx: 540, cy: 900, orbit: -2.6, drift: 0.03 },
  { from: L(4).start, mode: "split", ...SPLIT, orbit: 0.8, drift: 0.02 },
  { from: L(8).start, mode: "split", ...SPLIT, orbit: -0.8, drift: 0.02 },
  { from: L(10).start, mode: "talk", z: 1.16, cx: 540, cy: 900, orbit: 2.4, drift: 0.03 },
  { from: L(11).start, mode: "split", ...SPLIT, orbit: 0.8, drift: 0.02 },
  { from: L(13).start, mode: "split", ...SPLIT, orbit: -0.8, drift: 0.02 },
  { from: L(15).start, mode: "talk", z: 1.1, cx: 540, cy: 900, orbit: -2.2, drift: 0.04 },
  { from: L(16).start, mode: "talk", z: 1.3, cx: 540, cy: 860, orbit: 1.6, drift: 0.05 },
];
const shotAt = (t: number) => {
  let k = 0;
  for (let i = 0; i < SHOTS.length; i++) if (t >= SHOTS[i].from) k = i;
  return k;
};
const shotEnd = (k: number) => (k + 1 < SHOTS.length ? SHOTS[k + 1].from : VIDEO_DUR);
const TRANS = 0.33; // smooth zoom between shots

const camAt = (t: number) => {
  const k = shotAt(t);
  const s = SHOTS[k];
  const span = shotEnd(k) - s.from;
  const p = Math.min(1, Math.max(0, (t - s.from) / span));
  const base = { z: s.z * (1 + s.drift * p), cx: s.cx, cy: s.cy, rot: s.orbit * Math.sin(Math.PI * (p - 0.5)) };
  if (k > 0 && t - s.from < TRANS) {
    const prev = SHOTS[k - 1];
    const pspan = s.from - prev.from;
    const pe = { z: prev.z * (1 + prev.drift), cx: prev.cx, cy: prev.cy, rot: prev.orbit * Math.sin(Math.PI * 0.5) };
    void pspan;
    const q = ease((t - s.from) / TRANS);
    return {
      z: pe.z + (base.z - pe.z) * q, cx: pe.cx + (base.cx - pe.cx) * q,
      cy: pe.cy + (base.cy - pe.cy) * q, rot: pe.rot + (base.rot - pe.rot) * q,
    };
  }
  return base;
};
const clampCam = (z: number, cx: number, cy: number) => ({
  cx: Math.min(1080 - 540 / z, Math.max(540 / z, cx)),
  cy: Math.min(1920 - 960 / z, Math.max(960 / z, cy)),
});
// how "split" we are (0 talk .. 1 split), smoothed
const splitness = (t: number) => {
  const k = shotAt(t);
  const cur = SHOTS[k].mode === "split" ? 1 : 0;
  if (k === 0) return cur;
  const prev = SHOTS[k - 1].mode === "split" ? 1 : 0;
  const q = ease(Math.min(1, (t - SHOTS[k].from) / TRANS));
  return prev + (cur - prev) * q;
};

// ---------- camera layer ----------
const Footage: React.FC<{ t: number }> = ({ t }) => {
  const c = camAt(t);
  const extra = 1 + Math.abs(c.rot) * 0.012; // cover the edges while orbiting
  const z = c.z * extra;
  const { cx, cy } = clampCam(z, c.cx, c.cy);
  return (
    <AbsoluteFill style={{ perspective: 1600, overflow: "hidden", background: C.ink }}>
      <AbsoluteFill
        style={{
          transformOrigin: `${cx}px ${cy}px`,
          transform: `translate(${540 - cx}px, ${960 - cy}px) rotateY(${c.rot}deg) rotateX(${c.rot * -0.25}deg) scale(${z})`,
        }}
      >
        <OffthreadVideo src={staticFile("sql-joins/final.mp4")} style={{ width: 1080, height: 1920 }} />
      </AbsoluteFill>
      {/* soft vignette, DSLR-ish depth */}
      <AbsoluteFill
        style={{ background: "radial-gradient(ellipse 75% 60% at 50% 42%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.38) 100%)" }}
      />
    </AbsoluteFill>
  );
};

// ---------- headline above the head ----------
const Headline: React.FC<{ t: number; a: number; b: number; label: string; parts: { s: string; hi?: boolean; at?: number }[]; size?: number }> = ({
  t, a, b, label, parts, size = 84,
}) => {
  const o = fade(t, a, b, 0.35, 0.25);
  if (o <= 0) return null;
  return (
    <div style={{ position: "absolute", left: 60, right: 60, top: 232, display: "flex", flexDirection: "column", alignItems: "center", opacity: o }}>
      <div
        style={{
          fontFamily: INTER, fontWeight: 800, fontSize: 30, letterSpacing: "0.2em", color: C.ink, background: C.accent,
          padding: "6px 16px", borderRadius: 6, transform: `translateY(${(1 - rise(t, a)) * 16}px)`,
        }}
      >
        {label}
      </div>
      <div style={{ marginTop: 14, display: "flex", flexWrap: "wrap", justifyContent: "center", columnGap: 20, rowGap: 0 }}>
        {parts.map((p, i) => {
          const st = p.at ?? a + 0.08 * i;
          const r = rise(t, st, 0.4);
          const pop = p.hi ? spring({ frame: Math.max(0, (t - st) * FPS), fps: FPS, config: { damping: 14, mass: 0.6 } }) : 1;
          return (
            <span
              key={i}
              style={{
                fontFamily: INTER, fontWeight: 900, fontSize: size, lineHeight: 1.08, color: p.hi ? C.accent : "#FFFFFF",
                opacity: r, transform: `translateY(${(1 - r) * 28}px) scale(${p.hi ? 0.85 + 0.15 * pop : 1})`,
                display: "inline-block", letterSpacing: "-0.01em",
              }}
            >
              {p.s}
            </span>
          );
        })}
      </div>
    </div>
  );
};

// ---------- Workbench window ----------
const Window: React.FC<{ t: number; a: number; b: number; title: string; tab: string; venn?: "left" | "right" | "both"; children: React.ReactNode }> = ({
  t, a, b, title, tab, venn, children,
}) => {
  const o = fade(t, a, b, 0.35, 0.25);
  if (o <= 0) return null;
  const y = (1 - rise(t, a, 0.45)) * 60;
  return (
    <div
      style={{
        position: "absolute", left: 36, width: 970, top: 1095, height: 398, opacity: o, transform: `translateY(${y}px)`,
        background: C.panel, borderRadius: 18, overflow: "hidden", border: `1.5px solid ${C.grid}`,
        boxShadow: "0 24px 60px rgba(0,0,0,0.45)",
      }}
    >
      <div style={{ height: 46, background: C.bar, display: "flex", alignItems: "center", padding: "0 18px", gap: 10 }}>
        {["#FF5F57", "#FEBC2E", "#28C840"].map((c) => (
          <div key={c} style={{ width: 14, height: 14, borderRadius: 7, background: c }} />
        ))}
        <div style={{ marginLeft: 14, fontFamily: INTER, fontWeight: 700, fontSize: 21, color: C.mute }}>{title}</div>
        <div style={{ flex: 1 }} />
        {venn ? <Venn kind={venn} size={30} /> : null}
      </div>
      <div style={{ height: 38, background: C.panel2, display: "flex", alignItems: "flex-end", padding: "0 14px", gap: 6, borderBottom: `1px solid ${C.grid}` }}>
        <div style={{ fontFamily: INTER, fontWeight: 700, fontSize: 19, color: C.text, background: C.panel, padding: "6px 16px", borderRadius: "8px 8px 0 0", borderTop: `2px solid ${C.accent}` }}>
          {tab}
        </div>
        <div style={{ fontFamily: MONO, fontSize: 17, color: C.mute, padding: "6px 12px" }}>⚡ Execute</div>
      </div>
      <div style={{ position: "absolute", top: 84, left: 0, right: 0, bottom: 0 }}>{children}</div>
    </div>
  );
};

const Venn: React.FC<{ kind: "left" | "right" | "both"; size: number }> = ({ kind, size }) => {
  const r = size * 0.42;
  const w = size * 1.7;
  return (
    <svg width={w} height={size} viewBox={`0 0 ${w} ${size}`}>
      <defs>
        <clipPath id={`l${kind}${size}`}><circle cx={r + 1} cy={size / 2} r={r} /></clipPath>
      </defs>
      <circle cx={r + 1} cy={size / 2} r={r} fill={kind !== "right" ? C.left : "none"} stroke={C.left} strokeWidth={2} />
      <circle cx={w - r - 1} cy={size / 2} r={r} fill={kind !== "left" ? C.right : "none"} stroke={C.right} strokeWidth={2} />
      <circle cx={w - r - 1} cy={size / 2} r={r} fill={C.accent} clipPath={`url(#l${kind}${size})`} />
    </svg>
  );
};

// SQL syntax highlight + typing
const KW = new Set(["SELECT", "FROM", "LEFT", "RIGHT", "JOIN", "ON", "AS"]);
const SqlLine: React.FC<{ text: string; shown: number; hiWords?: string[]; glow?: number }> = ({ text, shown, hiWords = [], glow = 0 }) => {
  const vis = text.slice(0, Math.max(0, Math.floor(shown)));
  const toks = vis.split(/(\s+|[,;=.])/).filter((x) => x !== "");
  return (
    <span>
      {toks.map((tk, i) => {
        const up = tk.toUpperCase();
        const isKw = KW.has(tk);
        const isHi = hiWords.includes(up) && isKw;
        const col = isKw ? (up === "LEFT" ? C.left : up === "RIGHT" ? C.right : "#FF9E64") : /^[a-z_]+$/.test(tk) ? C.text : C.mute;
        return (
          <span
            key={i}
            style={{
              color: col, fontWeight: isKw ? 700 : 400,
              background: isHi ? `rgba(255,212,59,${0.28 * glow})` : "transparent", borderRadius: 4,
              boxShadow: isHi && glow > 0 ? `0 0 0 ${2 * glow}px rgba(255,212,59,${0.8 * glow})` : "none",
            }}
          >
            {tk}
          </span>
        );
      })}
    </span>
  );
};

const Editor: React.FC<{ t: number; a: number; lines: string[]; cps?: number; hiWords?: string[]; hiAt?: number }> = ({
  t, a, lines, cps = 45, hiWords, hiAt,
}) => {
  const typed = Math.max(0, (t - a) * cps);
  const glow = hiAt !== undefined ? interpolate(t, [hiAt, hiAt + 0.25], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) : 0;
  let before = 0;
  return (
    <div style={{ padding: "10px 0 8px 0", fontFamily: MONO, fontSize: 27, lineHeight: "40px", background: C.panel }}>
      {lines.map((ln, i) => {
        const shown = Math.min(ln.length, Math.max(0, typed - before));
        const caret = typed >= before && typed < before + ln.length;
        before += ln.length;
        return (
          <div key={i} style={{ display: "flex" }}>
            <div style={{ width: 50, textAlign: "right", paddingRight: 14, color: "#4B5368" }}>{i + 1}</div>
            <div style={{ whiteSpace: "pre" }}>
              <SqlLine text={ln} shown={shown} hiWords={hiWords} glow={glow} />
              {caret ? <span style={{ display: "inline-block", width: 3, height: 30, background: C.accent, verticalAlign: "middle" }} /> : null}
            </div>
          </div>
        );
      })}
    </div>
  );
};
const typingEnd = (a: number, lines: string[], cps = 45) => a + lines.reduce((s, l) => s + l.length, 0) / cps;

type Cell = string | null;
const Grid: React.FC<{
  t: number; a: number; cols: string[]; rows: Cell[][]; widths: number[]; colColors?: string[];
  rowStagger?: number; nullAt?: number; matchAt?: number; dim?: number; fontSize?: number; rowH?: number; title?: string; titleColor?: string; glowAll?: number;
}> = ({ t, a, cols, rows, widths, colColors = [], rowStagger = 0.12, nullAt, matchAt, fontSize = 26, rowH = 46, title, titleColor, glowAll }) => {
  const np = nullAt !== undefined ? interpolate(t, [nullAt, nullAt + 0.3], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) : 0;
  const pulse = np > 0 ? 0.75 + 0.25 * Math.sin((t - (nullAt ?? 0)) * 7) : 0;
  const mp = matchAt !== undefined ? interpolate(t, [matchAt, matchAt + 0.3], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) : 0;
  const ga = glowAll ?? 0;
  return (
    <div style={{ fontFamily: MONO, fontSize, color: C.text }}>
      {title ? (
        <div style={{ fontFamily: INTER, fontWeight: 800, fontSize: 24, color: titleColor ?? C.text, letterSpacing: "0.12em", marginBottom: 8, opacity: rise(t, a, 0.3) }}>
          {title}
        </div>
      ) : null}
      <div style={{ display: "flex", background: "#262C3D", borderRadius: "8px 8px 0 0", boxShadow: ga ? `0 0 0 ${3 * ga}px ${titleColor ?? C.accent}` : "none" }}>
        {cols.map((c, i) => (
          <div key={i} style={{ width: widths[i], height: rowH, lineHeight: `${rowH}px`, padding: "0 12px", fontWeight: 700, color: colColors[i] ?? C.mute, borderRight: `1px solid ${C.grid}` }}>
            {c}
          </div>
        ))}
      </div>
      {rows.map((r, ri) => {
        const o = rise(t, a + 0.15 + ri * rowStagger, 0.3);
        const hasNull = r.some((x) => x === null);
        const matched = !hasNull;
        const bg = matched && mp > 0 ? `rgba(52,211,153,${0.16 * mp})` : ri % 2 ? "#1A1F2C" : "#1E2433";
        return (
          <div key={ri} style={{ display: "flex", background: bg, opacity: o, transform: `translateX(${(1 - o) * -24}px)`, borderBottom: `1px solid ${C.grid}`, boxShadow: ga ? `inset 0 0 0 ${2 * ga}px ${(titleColor ?? C.accent)}55` : "none" }}>
            {r.map((cell, ci) => (
              <div
                key={ci}
                style={{
                  width: widths[ci], height: rowH, lineHeight: `${rowH}px`, padding: "0 12px", borderRight: `1px solid ${C.grid}`,
                  color: cell === null ? C.nul : C.text, fontStyle: cell === null ? "italic" : "normal", fontWeight: cell === null ? 700 : 400,
                  background: cell === null && np > 0 ? `rgba(248,113,113,${0.22 * np * pulse})` : "transparent",
                  boxShadow: cell === null && np > 0 ? `inset 0 0 0 ${2 * np}px rgba(248,113,113,${0.9 * np})` : "none",
                }}
              >
                {cell === null ? "NULL" : cell}
              </div>
            ))}
          </div>
        );
      })}
    </div>
  );
};

const Badge: React.FC<{ t: number; a: number; text: string; color: string; x: number; y: number }> = ({ t, a, text, color, x, y }) => {
  const s = spring({ frame: Math.max(0, (t - a) * FPS), fps: FPS, config: { damping: 16, mass: 0.6 } });
  if (t < a) return null;
  return (
    <div
      style={{
        position: "absolute", left: x, top: y, transform: `scale(${0.6 + 0.4 * s})`, opacity: s, transformOrigin: "left center",
        fontFamily: INTER, fontWeight: 800, fontSize: 24, color: C.ink, background: color, padding: "8px 14px", borderRadius: 10,
      }}
    >
      {text}
    </div>
  );
};

// ---------- data ----------
const EMP: Cell[][] = [["1", "Ravi", "10"], ["2", "Priya", "20"], ["3", "Kiran", "30"], ["4", "Anu", null]];
const DEP: Cell[][] = [["10", "HR"], ["20", "IT"], ["30", "Sales"], ["40", "Marketing"]];
const LEFT_RES: Cell[][] = [["Ravi", "HR"], ["Priya", "IT"], ["Kiran", "Sales"], ["Anu", null]];
const RIGHT_RES: Cell[][] = [["Ravi", "HR"], ["Priya", "IT"], ["Kiran", "Sales"], [null, "Marketing"]];
const Q = (kind: "LEFT" | "RIGHT") => ["SELECT e.name, d.dept_name", "FROM employees e", `${kind} JOIN departments d`, "  ON e.dept_id = d.dept_id;"];

// ---------- panels ----------
const PanelTables: React.FC<{ t: number }> = ({ t }) => {
  const a = L(1).start, b = L(3).start;
  const empAt = findWord(1, "Employees"), depAt = findWord(1, "Departments");
  const recAt = findWord(2, "records");
  const gEmp = interpolate(t, [empAt, empAt + 0.2, depAt - 0.1, depAt + 0.1], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const gDep = interpolate(t, [depAt, depAt + 0.2, recAt - 0.3, recAt], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const gRec = interpolate(t, [recAt, recAt + 0.25], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <Window t={t} a={a} b={b} title="MySQL Workbench — company_db" tab="Tables">
      <div style={{ display: "flex", gap: 26, padding: "12px 22px" }}>
        <div style={{ opacity: rise(t, a + 0.1) }}>
          <Grid t={t} a={a + 0.1} title="EMPLOYEES" titleColor={C.left} cols={["emp_id", "name", "dept_id"]} widths={[130, 150, 130]} rows={EMP} glowAll={Math.max(gEmp, gRec)} fontSize={24} rowH={44} />
        </div>
        <div style={{ opacity: rise(t, depAt - 0.6) }}>
          <Grid t={t} a={depAt - 0.6} title="DEPARTMENTS" titleColor={C.right} cols={["dept_id", "dept_name"]} widths={[130, 230]} rows={DEP} glowAll={gDep} fontSize={24} rowH={44} />
        </div>
      </div>
      <Badge t={t} a={recAt} text="Oka table lo ANNI records kaavaali?" color={C.accent} x={22} y={268} />
    </Window>
  );
};

const PanelJoin: React.FC<{ t: number; kind: "LEFT" | "RIGHT"; a: number; b: number; runAt: number; nullAt: number; hiAt: number; badgeAt: number }> = ({
  t, kind, a, b, runAt: runAt0, nullAt, hiAt, badgeAt,
}) => {
  let runAt = runAt0;
  const res = kind === "LEFT" ? LEFT_RES : RIGHT_RES;
  runAt = Math.max(runAt, typingEnd(a + 0.3, Q(kind)) + 0.25);
  const col = kind === "LEFT" ? C.left : C.right;
  const runP = interpolate(t, [runAt - 0.2, runAt, runAt + 0.3], [0, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <Window t={t} a={a} b={b} title={`MySQL Workbench — ${kind} JOIN`} tab="Query 1" venn={kind === "LEFT" ? "left" : "right"}>
      <div style={{ display: "flex", height: "100%" }}>
        <div style={{ width: 600, borderRight: `1px solid ${C.grid}` }}>
          <Editor t={t} a={a + 0.3} lines={Q(kind)} hiWords={[kind, "JOIN"]} hiAt={hiAt} />
          <div style={{ position: "absolute", left: 22, bottom: 18, fontFamily: INTER, fontWeight: 700, fontSize: 20, color: runP > 0 ? C.accent : C.mute }}>
            {t >= runAt ? "✓ 4 row(s) returned" : "⚡ Ctrl + Enter"}
          </div>
        </div>
        <div style={{ padding: "16px 16px", position: "relative" }}>
          {t >= runAt ? (
            <Grid t={t} a={runAt} title="RESULT GRID" titleColor={col} cols={["name", "dept_name"]} widths={[130, 200]} rows={res} rowStagger={0.15} nullAt={nullAt} fontSize={24} rowH={44} />
          ) : null}
        </div>
      </div>
      <Badge t={t} a={badgeAt} text={kind === "LEFT" ? "ALL employees ✓" : "ALL departments ✓"} color={col} x={22} y={196} />
    </Window>
  );
};

const PanelSummary: React.FC<{ t: number }> = ({ t }) => {
  const a = L(11).start, b = L(13).start, r = L(12).start;
  const Card: React.FC<{ at: number; kind: "left" | "right" }> = ({ at, kind }) => {
    const o = rise(t, at, 0.45);
    const col = kind === "left" ? C.left : C.right;
    return (
      <div style={{ width: 430, height: 262, background: C.panel2, borderRadius: 14, border: `2px solid ${col}`, opacity: o, transform: `translateY(${(1 - o) * 30}px)`, padding: 20, display: "flex", flexDirection: "column", alignItems: "center" }}>
        <Venn kind={kind} size={80} />
        <div style={{ fontFamily: MONO, fontWeight: 700, fontSize: 38, color: col, marginTop: 14 }}>{kind.toUpperCase()} JOIN</div>
        <div style={{ fontFamily: INTER, fontWeight: 700, fontSize: 26, color: C.text, marginTop: 8, textAlign: "center", lineHeight: 1.25 }}>
          ALL records from<br />the <span style={{ color: col }}>{kind}</span> table
        </div>
      </div>
    );
  };
  return (
    <Window t={t} a={a} b={b} title="MySQL Workbench — cheat sheet" tab="Summary">
      <div style={{ display: "flex", gap: 30, padding: "16px 26px" }}>
        <Card at={a + 0.15} kind="left" />
        <Card at={r} kind="right" />
      </div>
    </Window>
  );
};

const PanelNull: React.FC<{ t: number }> = ({ t }) => {
  const a = L(13).start, b = L(15).start;
  const matchAt = findWord(13, "Matching");
  const nullAt = findWord(14, "NULL");
  const noAt = findWord(14, "lekapothe");
  return (
    <Window t={t} a={a} b={b} title="MySQL Workbench — LEFT JOIN result" tab="Result 1" venn="left">
      <div style={{ display: "flex", gap: 26, padding: "18px 22px" }}>
        <Grid t={t} a={a + 0.1} cols={["name", "dept_id", "dept_name"]} widths={[150, 140, 220]} rows={[["Ravi", "10", "HR"], ["Priya", "20", "IT"], ["Kiran", "30", "Sales"], ["Anu", null, null]]} rowStagger={0.08} matchAt={matchAt} nullAt={nullAt} fontSize={25} rowH={44} title="RESULT GRID" titleColor={C.left} />
        <div style={{ display: "flex", flexDirection: "column", gap: 16, marginTop: 50 }}>
          <Badge2 t={t} a={matchAt + 0.2} color={C.ok} text="Match ✓ → details" />
          <Badge2 t={t} a={noAt} color={C.nul} text="No match ✗ → NULL" />
        </div>
      </div>
    </Window>
  );
};
const Badge2: React.FC<{ t: number; a: number; text: string; color: string }> = ({ t, a, text, color }) => {
  const o = rise(t, a, 0.35);
  return (
    <div style={{ opacity: o, transform: `translateX(${(1 - o) * 30}px)`, fontFamily: INTER, fontWeight: 800, fontSize: 25, color: C.ink, background: color, padding: "12px 16px", borderRadius: 10, width: 300 }}>
      {text}
    </div>
  );
};

// ---------- captions ----------
type Chunk = { words: Word[]; start: number; end: number };
const CHUNKS: Chunk[] = (() => {
  const out: Chunk[] = [];
  for (const ln of LINES) {
    let cur: Word[] = [];
    let len = 0;
    const push = () => { if (cur.length) out.push({ words: cur, start: cur[0].start, end: cur[cur.length - 1].end }); cur = []; len = 0; };
    ln.words.forEach((w, i) => {
      const add = w.text.length + (cur.length ? 1 : 0);
      if (cur.length && (len + add > 24 || cur.length >= 4)) push();
      cur.push(w); len += add;
      if (/[,?!.]$/.test(w.text) && i < ln.words.length - 1 && cur.length >= 2) push();
    });
    push();
  }
  // avoid one-word orphans: merge with previous chunk of same line when short
  for (let i = 0; i < out.length; i++) out[i].end = i + 1 < out.length ? Math.min(out[i + 1].start, out[i].end + 0.6) : out[i].end + 0.4;
  return out;
})();

const Captions: React.FC<{ t: number }> = ({ t }) => {
  const ch = CHUNKS.find((c) => t >= c.start && t < c.end);
  if (!ch || t >= VIDEO_DUR) return null;
  const sp = splitness(t);
  const top = interpolate(sp, [0, 1], [1262, 985]);
  const size = interpolate(sp, [0, 1], [60, 48]);
  const inP = rise(t, ch.start, 0.18);
  return (
    <div style={{ position: "absolute", left: 40, right: 120, top, display: "flex", justifyContent: "center" }}>
      <div
        style={{
          display: "flex", flexWrap: "wrap", justifyContent: "center", columnGap: 16, padding: "6px 20px", borderRadius: 14,
          background: "rgba(11,16,32,0.62)", transform: `translateY(${(1 - inP) * 10}px)`, opacity: inP, maxWidth: 900,
        }}
      >
        {ch.words.map((w, i) => {
          const active = t >= w.start && t < w.end + 0.05;
          const said = t >= w.start;
          const color = w.key ? C.accent : "#FFFFFF";
          return (
            <span
              key={i}
              style={{
                fontFamily: INTER, fontWeight: 800, fontSize: size, lineHeight: 1.2, color,
                opacity: said ? 1 : 0.55, display: "inline-block",
                borderBottom: active ? `5px solid ${C.accent}` : "5px solid transparent",
              }}
            >
              {w.text}
            </span>
          );
        })}
      </div>
    </div>
  );
};

// ---------- end card ----------
const EndCard: React.FC<{ t: number }> = ({ t }) => {
  const a = VIDEO_DUR;
  const o = rise(t, a, 0.4);
  return (
    <AbsoluteFill style={{ opacity: o }}>
      <AbsoluteFill style={{ background: "rgba(11,16,32,0.82)", backdropFilter: "blur(14px)" }} />
      <div style={{ position: "absolute", left: 70, right: 130, top: 640, display: "flex", flexDirection: "column", gap: 26 }}>
        <div style={{ fontFamily: INTER, fontWeight: 800, fontSize: 30, letterSpacing: "0.2em", color: C.ink, background: C.accent, padding: "6px 16px", borderRadius: 6, alignSelf: "flex-start", transform: `translateY(${(1 - rise(t, a + 0.1)) * 20}px)` }}>
          YOUR TURN
        </div>
        <div style={{ fontFamily: INTER, fontWeight: 900, fontSize: 76, color: "#fff", lineHeight: 1.08, opacity: rise(t, a + 0.2) }}>
          Employees andaroo kaavaali →{" "}
          <span style={{ fontFamily: MONO, color: C.left }}>LEFT</span> or <span style={{ fontFamily: MONO, color: C.right }}>RIGHT</span>{" "}
          <span style={{ fontFamily: MONO, color: C.accent }}>JOIN</span>?
        </div>
        <div style={{ fontFamily: INTER, fontWeight: 700, fontSize: 44, color: C.text, opacity: rise(t, a + 0.6) }}>💬 Comment your answer</div>
        <div style={{ fontFamily: INTER, fontWeight: 700, fontSize: 40, color: C.mute, opacity: rise(t, a + 0.9) }}>
          Follow for more <span style={{ color: C.accent }}>SQL</span> concepts
        </div>
      </div>
    </AbsoluteFill>
  );
};

// ---------- composition ----------
export const ReelSqlJoins: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const lastFrame = Math.round(VIDEO_DUR * fps) - 2;
  return (
    <AbsoluteFill style={{ background: C.ink }}>
      {t < VIDEO_DUR ? (
        <Footage t={t} />
      ) : (
        <Freeze frame={lastFrame}>
          <Footage t={VIDEO_DUR - 2 / fps} />
        </Freeze>
      )}
      {/* top darkening for headline legibility, only in talk mode */}
      <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(5,8,18,0.55) 0%, rgba(5,8,18,0) 24%)", opacity: 1 - splitness(t) }} />

      {/* headlines above the head (talk shots) */}
      <Headline t={t} a={0} b={L(1).start} label="SQL JOINS" size={70} parts={[{ s: "LEFT JOIN", hi: true }, { s: "vs" }, { s: "RIGHT JOIN", hi: true }]} />
      <Headline t={t} a={L(3).start} b={L(4).start} label="THAT'S WHERE" size={64} parts={[{ s: "LEFT JOIN", hi: true, at: findWord(3, "LEFT") }, { s: "&", at: findWord(3, "and") }, { s: "RIGHT JOIN", hi: true, at: findWord(3, "RIGHT") }]} />
      <Headline t={t} a={L(10).start} b={L(11).start} label="IN SIMPLE WORDS" parts={[{ s: "JOIN" , hi: true}, { s: "cheat sheet" }]} />
      <Headline t={t} a={L(15).start} b={L(16).start} label="QUICK QUIZ" size={60} parts={[{ s: "Employees?" }, { s: "LEFT", hi: true, at: findWord(15, "JOIN") }, { s: "or" , at: findWord(15, "JOIN")}, { s: "RIGHT?", hi: true, at: findWord(15, "JOIN") }]} />
      <Headline t={t} a={L(16).start} b={VIDEO_DUR + 0.05} label="YOUR ANSWER" parts={[{ s: "Comment" }, { s: "👇" }]} />

      {/* SQL Workbench panels */}
      <PanelTables t={t} />
      <PanelJoin t={t} kind="LEFT" a={L(4).start} b={L(8).start} runAt={L(5).start + 0.2} badgeAt={findWord(6, "andaroo")} nullAt={findWord(6, "kaakapoyinaa")} hiAt={findWord(7, "LEFT")} />
      <PanelJoin t={t} kind="RIGHT" a={L(8).start} b={L(10).start} runAt={findWord(8, "Departments") } badgeAt={findWord(8, "anni")} nullAt={findWord(9, "kaakapoyinaa")} hiAt={findWord(8, "RIGHT") + 0.05} />
      <PanelSummary t={t} />
      <PanelNull t={t} />

      <Captions t={t} />
      {t >= VIDEO_DUR ? <EndCard t={t} /> : null}
    </AbsoluteFill>
  );
};

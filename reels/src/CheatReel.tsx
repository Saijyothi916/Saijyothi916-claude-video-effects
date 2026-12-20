import React from "react";
import { AbsoluteFill, Easing, Freeze, OffthreadVideo, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont } from "@remotion/fonts";
import SEGS1 from "./cheatSegs1.json";
import SEGS2 from "./cheatSegs2.json";

const TELUGU = "ReelTelugu";
const INTER = "ReelInter";
const MONO = "ReelMono";
loadFont({ family: TELUGU, url: staticFile("fonts/telugu.woff2"), weight: "100 900", unicodeRange: "U+0951-0952, U+0964-0965, U+0C00-0C7F, U+1CDA, U+1CF2, U+200C-200D, U+25CC" });
loadFont({ family: INTER, url: staticFile("fonts/inter.woff2"), weight: "100 900" });
loadFont({ family: MONO, url: staticFile("fonts/mono.woff2"), weight: "100 900" });

const ACCENT = "#FFC93C"; // matches the PDF's yellow
const TEXT_FONT = `${INTER}, ${TELUGU}, sans-serif`;
const BG = "rgb(9,11,25)";
const ease = Easing.out(Easing.cubic);
const smooth = Easing.inOut(Easing.cubic);
const ramp = (t: number, a: number, d = 0.4) => interpolate(t, [a, a + d], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });
const sramp = (t: number, a: number, d = 0.6) => interpolate(t, [a, a + d], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: smooth });
const lerp = (a: number, b: number, k: number) => a + (b - a) * k;

// ---------------- speech (SOURCE seconds of the talking video) ----------------
type Cap = { a: number; b: number; text: string };
const CAPS: Cap[] = [
  { a: -1, b: 1.66, text: "SQL queries గుర్తుపెట్టుకోవడానికి" },
  { a: 1.66, b: 3.45, text: "ఇబ్బంది పడుతున్నారా?" },
  { a: 3.46, b: 4.97, text: "లేదా Data Analyst interviews కోసం" },
  { a: 4.97, b: 6.4, text: "prepare అవుతున్నారా?" },
  { a: 6.45, b: 8.5, text: "అయితే ఈ resource మీకోసమే!" },
  { a: 8.4, b: 11.2, text: "మీ కోసం ఒక SQL Tips and Tricks Sheet" },
  { a: 11.2, b: 12.35, text: "create చేశాను." },
  { a: 12.35, b: 14.9, text: "ఇందులో important SQL commands," },
  { a: 14.9, b: 16.6, text: "queries, aggregate functions," },
  { a: 16.6, b: 19.0, text: "Joins, Subqueries, CTEs," },
  { a: 19.0, b: 20.0, text: "Window Functions" },
  { a: 20.0, b: 21.4, text: "ఇంకా చాలా concepts ఉన్నాయి." },
  { a: 21.45, b: 23.8, text: "ప్రతి conceptకి practical examples," },
  { a: 23.8, b: 24.9, text: "queries ఉంటాయి." },
  { a: 24.9, b: 26.56, text: "ఏ query ఎప్పుడు use చేయాలి," },
  { a: 26.56, b: 27.5, text: "ఎలా write చేయాలి అనేది" },
  { a: 27.5, b: 29.3, text: "easyగా understand చేసుకోవచ్చు." },
  { a: 29.35, b: 30.4, text: "Beginners అయినా," },
  { a: 30.4, b: 32.2, text: "interview preparation చేస్తున్నా" },
  { a: 32.2, b: 34.3, text: "ఇది మీకు చాలా useful అవుతుంది." },
  { a: 34.4, b: 36.24, text: "ఈ SQL Tips and Tricks Sheet కావాలంటే" },
  { a: 36.24, b: 38.4, text: "నా pageని follow చేసి," },
  { a: 38.45, b: 40.8, text: "comments లో \"SQL\" అని type చేయండి." },
  { a: 40.8, b: 42.3, text: "Follow చేసి comment చేసిన వాళ్లకే" },
  { a: 42.3, b: 43.6, text: "link share చేస్తాను." },
];
const KEYWORDS = ["SQL Tips and Tricks Sheet", "Data Analyst", "SQL queries", "\"SQL\"", "Window Functions", "Subqueries", "CTEs", "Joins", "aggregate functions", "practical examples", "useful", "follow", "Follow", "comment", "link", "SQL"];
const renderKw = (text: string) => {
  const out: React.ReactNode[] = [];
  let rest = text;
  let k = 0;
  while (rest.length) {
    let best = -1, kw = "";
    for (const w of KEYWORDS) {
      const i = rest.indexOf(w);
      if (i >= 0 && (best < 0 || i < best || (i === best && w.length > kw.length))) { best = i; kw = w; }
    }
    if (best < 0) { out.push(<span key={k++}>{rest}</span>); break; }
    if (best > 0) out.push(<span key={k++}>{rest.slice(0, best)}</span>);
    out.push(<span key={k++} style={{ color: ACCENT }}>{kw}</span>);
    rest = rest.slice(best + kw.length);
  }
  return out;
};

// ---------------- the walkthrough video (pdf.mp4) pages, in its own seconds ----------------
// fully visible window of each page (its own fade-in / fade-out excluded)
const PAGES: [number, number][] = [[0, 2.75], [3.95, 10.07], [11.25, 19.37], [20.45, 25.77], [26.85, 34.2], [35.25, 41.17], [42.3, 48.57], [49.35, 53.6]];
type Slot = { page: number; from: number; to: number }; // from/to in SOURCE seconds of the talk
type Variant = {
  segs: number[][];
  talk: string;
  walkStart: number; // source second where the walkthrough starts (≈ 3 s of output)
  slots: Slot[];
  speechEnd: number;
  hookTitle: boolean;
  checklist: boolean;
};
const V1: Variant = {
  segs: SEGS1 as number[][], talk: "sqlcheat/talk1.mp4", walkStart: 3.45, speechEnd: 43.45, hookTitle: false, checklist: false,
  slots: [
    { page: 0, from: 3.45, to: 8.5 }, { page: 1, from: 8.5, to: 12.35 }, { page: 2, from: 12.35, to: 16.6 }, { page: 3, from: 16.6, to: 21.4 },
    { page: 4, from: 21.4, to: 24.9 }, { page: 5, from: 24.9, to: 29.3 }, { page: 6, from: 29.3, to: 34.35 }, { page: 7, from: 34.35, to: 99 },
  ],
};
const V2: Variant = {
  segs: SEGS2 as number[][], talk: "sqlcheat/talk2.mp4", walkStart: 11.45, speechEnd: 43.45, hookTitle: true, checklist: true,
  slots: [
    { page: 0, from: 11.45, to: 21.4 }, { page: 1, from: 21.4, to: 24.9 }, { page: 2, from: 24.9, to: 27.2 }, { page: 3, from: 27.2, to: 29.3 },
    { page: 4, from: 29.3, to: 31.75 }, { page: 5, from: 31.75, to: 34.35 }, { page: 6, from: 34.35, to: 37.4 }, { page: 7, from: 37.4, to: 99 },
  ],
};

const outToSrc = (segs: number[][], rt: number) => {
  let s = segs[0];
  for (const g of segs) if (rt >= g[1]) s = g;
  return s[0] + (rt - s[1]);
};
const srcToOut = (segs: number[][], src: number) => {
  for (const g of segs) if (src >= g[0] - 1e-6 && src < g[0] + g[2]) return g[1] + (src - g[0]);
  let best = segs[0];
  for (const g of segs) if (g[0] <= src) best = g;
  return Math.min(best[1] + best[2], best[1] + (src - best[0]));
};

// pdf-video second to show for a slot at output time rt
const pdfTime = (v: Variant, slot: Slot, rt: number) => {
  const [ps, pe] = PAGES[slot.page];
  const o0 = srcToOut(v.segs, slot.from);
  const o1 = slot.to > 90 ? v.segs[v.segs.length - 1][1] + v.segs[v.segs.length - 1][2] : srcToOut(v.segs, slot.to);
  const D = Math.max(0.5, o1 - o0);
  const hold = pe;
  const len = hold - ps;
  const rate = Math.min(1.6, Math.max(1.0, len / D));
  const start = Math.max(ps, hold - rate * D);
  return Math.min(hold, start + rate * Math.max(0, rt - o0));
};

const PdfLayer: React.FC<{ v: Variant; rt: number; t: number; fps: number }> = ({ v, rt, t, fps }) => {
  // active slot and the previous one (8-frame crossfade)
  const idx = v.slots.reduce((k, s, i) => (t >= s.from ? i : k), 0);
  const cur = v.slots[idx];
  const curOut0 = srcToOut(v.segs, cur.from);
  const fade = Math.min(1, Math.max(0, (rt - curOut0) / 0.27));
  const layers: { slot: Slot; o: number }[] = [];
  if (idx > 0 && fade < 1) layers.push({ slot: v.slots[idx - 1], o: 1 });
  layers.push({ slot: cur, o: idx > 0 ? fade : 1 });
  return (
    <>
      {layers.map(({ slot, o }) => {
        const pt = pdfTime(v, slot, rt);
        const lift = slot.page === 7 ? 260 * sramp(rt, srcToOut(v.segs, slot.from), 0.01) : 0;
        return (
          <AbsoluteFill key={slot.page} style={{ opacity: o, transform: `translateY(${-lift}px)`, WebkitMaskImage: lift ? "linear-gradient(180deg, #000 0%, #000 72%, transparent 86%)" : undefined }}>
            <Freeze frame={0}>
              <OffthreadVideo src={staticFile("sqlcheat/pdf.mp4")} startFrom={Math.round(pt * fps)} muted style={{ width: 1080, height: 1920 }} />
            </Freeze>
          </AbsoluteFill>
        );
      })}
    </>
  );
};

// ---------------- talking video: full screen (hook) -> card (walkthrough) -> slides down (end) ----------------
const CARD = { x: 40, y: 1285, w: 340, h: 452 };
const FACE = { cx: 538, cy: 800 }; // measured face centre in the talking video
const CARD_SCALE = 0.5;
const TalkLayer: React.FC<{ v: Variant; rt: number; k: number; down: number }> = ({ v, rt, k, down }) => {
  const x = lerp(0, CARD.x, k), y = lerp(0, CARD.y, k) + down * 760;
  const w = lerp(1080, CARD.w, k), h = lerp(1920, CARD.h, k);
  const s = lerp(1, CARD_SCALE, k);
  const ox = lerp(0, -(FACE.cx - CARD.w / CARD_SCALE / 2) * CARD_SCALE, k);
  const oy = lerp(0, -(FACE.cy - 30 - CARD.h / CARD_SCALE / 2) * CARD_SCALE, k);
  const segIdx = v.segs.reduce((kk, sg, i) => (rt >= sg[1] ? i : kk), 0);
  const cutZoom = k < 0.01 && segIdx % 2 === 1 ? 1.05 : 1.0; // jump cuts on the full-screen hook
  return (
    <div style={{ position: "absolute", left: x, top: y, width: w, height: h, overflow: "hidden", borderRadius: lerp(0, 26, k), boxShadow: k > 0.5 ? "0 18px 40px rgba(0,0,0,0.55)" : "none", border: k > 0.5 ? "2px solid rgba(255,255,255,0.18)" : "none" }}>
      <div style={{ position: "absolute", left: ox, top: oy, width: 1080, height: 1920, transform: `scale(${s * cutZoom})`, transformOrigin: k < 0.01 ? `${FACE.cx}px ${FACE.cy}px` : "0 0" }}>
        <OffthreadVideo src={staticFile(v.talk)} style={{ width: 1080, height: 1920 }} />
      </div>
    </div>
  );
};

// ---------------- captions ----------------
const HookCaption: React.FC<{ t: number; o: number }> = ({ t, o }) => {
  const cap = CAPS.find((c) => t >= c.a && t < c.b);
  if (!cap || o <= 0) return null;
  const first = cap.a <= 0 || cap.a === 8.4;
  const p = first ? 1 : ramp(t, cap.a, 0.18);
  return (
    <div style={{ position: "absolute", left: 50, width: 900, top: 1190, height: 300, display: "flex", alignItems: "center", justifyContent: "center", opacity: o * Math.min(p, 1 - ramp(t, cap.b - 0.08, 0.08)) }}>
      <div style={{ textAlign: "center", fontFamily: TEXT_FONT, fontWeight: 900, fontSize: 76, lineHeight: 1.2, color: "white", textShadow: "0 3px 14px rgba(0,0,0,0.75), 0 1px 3px rgba(0,0,0,0.6)", transform: `scale(${0.92 + 0.08 * p})` }}>
        {renderKw(cap.text)}
      </div>
    </div>
  );
};
const WalkCaption: React.FC<{ t: number; o: number }> = ({ t, o }) => {
  const cap = CAPS.find((c) => t >= c.a && t < c.b);
  if (!cap || o <= 0) return null;
  const p = ramp(t, cap.a, 0.18);
  return (
    <div style={{ position: "absolute", left: 412, width: 560, top: 1285, height: 300, display: "flex", alignItems: "center", opacity: o * Math.min(p, 1 - ramp(t, cap.b - 0.08, 0.08)) }}>
      <div style={{ fontFamily: TEXT_FONT, fontWeight: 900, fontSize: 52, lineHeight: 1.24, color: "white", textShadow: "0 2px 10px rgba(0,0,0,0.6)", transform: `translateY(${(1 - p) * 10}px)` }}>
        {renderKw(cap.text)}
      </div>
    </div>
  );
};

// Reel 2: value title on the hook, and a "what's inside" checklist on the cover page
const HookTitle: React.FC<{ o: number }> = ({ o }) => (
  <div style={{ position: "absolute", left: 50, right: 50, top: 236, textAlign: "center", opacity: o, transform: `translateY(${(1 - o) * -16}px)` }}>
    <span style={{ display: "inline-block", background: ACCENT, color: "#141414", fontFamily: INTER, fontWeight: 900, fontSize: 40, letterSpacing: "0.08em", padding: "4px 22px", borderRadius: 12 }}>FREE</span>
    <div style={{ marginTop: 10, fontFamily: INTER, fontWeight: 900, fontSize: 70, lineHeight: 1.05, color: "white", textShadow: "0 3px 14px rgba(0,0,0,0.7)" }}>
      SQL Tips &amp; Tricks Sheet
    </div>
  </div>
);
const TOPICS: [string, number][] = [["Commands", 14.3], ["Queries", 15.2], ["Aggregate Functions", 15.75], ["Joins", 17.0], ["Subqueries", 17.55], ["CTEs", 18.4], ["Window Functions", 19.3]];
const Checklist: React.FC<{ t: number; o: number }> = ({ t, o }) => (
  <div style={{ position: "absolute", left: 60, right: 60, top: 300, opacity: o }}>
    <div style={{ fontFamily: INTER, fontWeight: 900, fontSize: 30, letterSpacing: "0.14em", color: ACCENT }}>INSIDE THE SHEET</div>
    <div style={{ marginTop: 16, display: "flex", flexWrap: "wrap", gap: 14 }}>
      {TOPICS.map(([s, at]) => {
        const a = ramp(t, at, 0.3);
        return (
          <div key={s} style={{ opacity: 0.25 + 0.75 * a, display: "flex", alignItems: "center", gap: 10, fontFamily: INTER, fontWeight: 800, fontSize: 32, color: "white", background: a > 0.5 ? "rgba(255,201,60,0.14)" : "rgba(255,255,255,0.05)", border: `2px solid ${a > 0.5 ? ACCENT : "rgba(255,255,255,0.18)"}`, padding: "6px 16px", borderRadius: 12 }}>
            <span style={{ color: ACCENT, fontWeight: 900, transform: `scale(${a})`, display: "inline-block" }}>✓</span>{s}
          </div>
        );
      })}
    </div>
  </div>
);

const Outro: React.FC<{ o: number }> = ({ o }) => (
  <div style={{ position: "absolute", left: 60, right: 60, top: 1290, textAlign: "center", opacity: o, transform: `translateY(${(1 - o) * 20}px)` }}>
    <div style={{ fontFamily: INTER, fontWeight: 900, fontSize: 64, lineHeight: 1.18, color: "white" }}>
      Learn <span style={{ color: ACCENT }}>SQL</span>. Practice daily.
    </div>
    <div style={{ marginTop: 6, fontFamily: INTER, fontWeight: 900, fontSize: 64, color: ACCENT }}>Crack your interviews!</div>
  </div>
);

const CheatReel: React.FC<{ v: Variant }> = ({ v }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const rt = frame / fps;
  const t = outToSrc(v.segs, rt);
  const walkOut = srcToOut(v.segs, v.walkStart);
  const k = sramp(rt, walkOut, 0.55); // hook -> walkthrough
  const endOut = srcToOut(v.segs, v.speechEnd) + 0.05;
  const down = Easing.in(Easing.cubic)(Math.min(1, Math.max(0, (rt - endOut) / 0.7)));
  const outroO = ramp(rt, endOut + 0.3, 0.45);
  return (
    <AbsoluteFill style={{ background: BG }}>
      <AbsoluteFill style={{ opacity: k }}>
        <PdfLayer v={v} rt={rt} t={t} fps={fps} />
      </AbsoluteFill>
      {v.checklist ? <Checklist t={t} o={Math.min(ramp(rt, walkOut + 0.3, 0.4), 1 - ramp(t, 21.2, 0.25))} /> : null}
      {down < 1 ? <TalkLayer v={v} rt={rt} k={k} down={down} /> : null}
      {v.hookTitle ? <HookTitle o={Math.min(ramp(rt, 0, 0.01), 1 - k)} /> : null}
      <HookCaption t={t} o={1 - k} />
      <WalkCaption t={t} o={k * (1 - Math.min(1, down * 2))} />
      <Outro o={outroO} />
    </AbsoluteFill>
  );
};

export const CheatReel1: React.FC = () => <CheatReel v={V1} />;
export const CheatReel2: React.FC = () => <CheatReel v={V2} />;

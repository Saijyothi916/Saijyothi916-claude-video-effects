import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import { loadFont } from "@remotion/fonts";

const TELUGU = "ReelTelugu";
const INTER = "ReelInter";
const MONO = "ReelMono";
loadFont({ family: TELUGU, url: staticFile("fonts/telugu.woff2"), weight: "100 900", unicodeRange: "U+0951-0952, U+0964-0965, U+0C00-0C7F, U+1CDA, U+1CF2, U+200C-200D, U+25CC" });
loadFont({ family: INTER, url: staticFile("fonts/inter.woff2"), weight: "100 900" });
loadFont({ family: MONO, url: staticFile("fonts/mono.woff2"), weight: "100 900" });
const ACCENT = "#FFC93C";
const BG = "rgb(9,11,25)";
const TF = `${INTER}, ${TELUGU}, sans-serif`;

// Reel 1: curiosity
export const CheatThumb1: React.FC = () => (
  <AbsoluteFill style={{ background: `radial-gradient(ellipse 900px 600px at 20% 70%, rgba(110,60,200,0.45), transparent 70%), radial-gradient(ellipse 700px 600px at 90% 100%, rgba(40,80,190,0.45), transparent 70%), ${BG}` }}>
    {/* photo, faded into the page at its bottom */}
    <div style={{ position: "absolute", left: 0, top: 0, width: 1080, height: 1120, overflow: "hidden", WebkitMaskImage: "linear-gradient(180deg,#000 0%,#000 70%,transparent 100%)" }}>
      <Img src={staticFile("sqlcheat/face1.png")} style={{ position: "absolute", left: -60, top: -260, width: 1200, height: 2133 }} />
    </div>
    <div style={{ position: "absolute", left: 60, right: 60, top: 990 }}>
      <div style={{ fontFamily: INTER, fontWeight: 900, fontSize: 122, lineHeight: 1.0, letterSpacing: "-0.02em", color: "white", textShadow: "0 4px 18px rgba(0,0,0,0.6)" }}>
        SQL tricks you'll <span style={{ color: ACCENT }}>NEVER</span> forget
      </div>
      <div style={{ marginTop: 26, fontFamily: TF, fontWeight: 900, fontSize: 50, lineHeight: 1.25, color: "white" }}>
        <span style={{ color: ACCENT }}>SQL queries</span> గుర్తుపెట్టుకోవడానికి ఇబ్బంది పడుతున్నారా?
      </div>
      <div style={{ marginTop: 26, display: "inline-block", background: "#ff4d6d", color: "white", fontFamily: INTER, fontWeight: 900, fontSize: 38, padding: "8px 24px", borderRadius: 40 }}>
        6 memory tricks · #1 is the best one
      </div>
    </div>
  </AbsoluteFill>
);

// Reel 2: value
const TOPICS = ["Joins", "Subqueries", "CTEs", "Window Functions", "Aggregates", "Practical queries"];
export const CheatThumb2: React.FC = () => (
  <AbsoluteFill style={{ background: `radial-gradient(ellipse 900px 700px at 30% 0%, rgba(110,60,200,0.55), transparent 70%), radial-gradient(ellipse 700px 600px at 85% 100%, rgba(40,80,190,0.45), transparent 70%), ${BG}` }}>
    <div style={{ position: "absolute", left: 60, right: 60, top: 250 }}>
      <span style={{ display: "inline-block", background: ACCENT, color: "#141414", fontFamily: INTER, fontWeight: 900, fontSize: 48, letterSpacing: "0.08em", padding: "4px 26px", borderRadius: 14 }}>FREE</span>
      <div style={{ marginTop: 14, fontFamily: INTER, fontWeight: 900, fontSize: 104, lineHeight: 1.0, letterSpacing: "-0.02em", color: "white" }}>
        SQL Tips &amp; <span style={{ color: ACCENT }}>Tricks Sheet</span>
      </div>
    </div>
    {/* photo card */}
    <div style={{ position: "absolute", left: 60, top: 560, width: 460, height: 740, borderRadius: 30, overflow: "hidden", border: "3px solid rgba(255,255,255,0.2)", boxShadow: "0 20px 50px rgba(0,0,0,0.6)" }}>
      <Img src={staticFile("sqlcheat/face2.png")} style={{ position: "absolute", left: -328, top: -440, width: 1120, height: 1991 }} />
    </div>
    {/* page preview card */}
    <div style={{ position: "absolute", left: 560, top: 560, width: 460, height: 740, borderRadius: 30, overflow: "hidden", border: `3px solid ${ACCENT}`, boxShadow: "0 20px 50px rgba(0,0,0,0.6)", background: BG }}>
      <Img src={staticFile("sqlcheat/page1.png")} style={{ position: "absolute", left: -10, top: -95, width: 540, height: 960 }} />
    </div>
    <div style={{ position: "absolute", left: 60, right: 60, top: 1340, display: "flex", flexWrap: "wrap", gap: 14 }}>
      {TOPICS.map((s) => (
        <div key={s} style={{ display: "flex", alignItems: "center", gap: 10, fontFamily: INTER, fontWeight: 800, fontSize: 36, color: "white", background: "rgba(255,201,60,0.12)", border: `2px solid ${ACCENT}`, padding: "6px 18px", borderRadius: 12 }}>
          <span style={{ color: ACCENT, fontWeight: 900 }}>✓</span>{s}
        </div>
      ))}
    </div>
    <div style={{ position: "absolute", left: 60, right: 60, top: 1560, fontFamily: TF, fontWeight: 900, fontSize: 48, color: "white" }}>
      Comment <span style={{ color: ACCENT, fontFamily: MONO }}>"SQL"</span> to get it
    </div>
  </AbsoluteFill>
);

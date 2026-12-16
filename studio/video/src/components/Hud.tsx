import { AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate } from "remotion";
import { enter, POP } from "../motion";
import { HudT, ThemeT } from "../schema";

/** Game/explainer overlays: pill labels, timer chips, red arrows, highlight circles, gauges. */
export const HudLayer: React.FC<{ items: HudT[]; theme: ThemeT }> = ({ items, theme }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  return (
    <AbsoluteFill>
      {items.map((h, i) => {
        const s = enter(f, fps, Math.round(h.at * fps), POP);
        if (s <= 0.001) return null;
        const pos: React.CSSProperties = { position: "absolute", left: `${h.x}%`, top: `${h.y}%`, transform: `translate(-50%,-50%) scale(${s}) rotate(${h.rot}deg)` };
        const bold: React.CSSProperties = { fontWeight: 900, textTransform: "uppercase", whiteSpace: "nowrap" };
        if (h.kind === "pill") return <div key={i} style={{ ...pos, ...bold, background: "#E5252A", color: "#fff", fontSize: 44, padding: "12px 34px", borderRadius: 60, boxShadow: "0 8px 30px rgba(0,0,0,.5)" }}>{h.text}</div>;
        if (h.kind === "chip") return <div key={i} style={{ ...pos, ...bold, background: "rgba(0,0,0,.72)", color: "#fff", fontSize: 40, padding: "10px 26px", borderRadius: 18, border: "3px solid rgba(255,255,255,.25)" }}>{h.text}</div>;
        if (h.kind === "arrow") { const bob = Math.sin(f / 5) * 12;
          return <svg key={i} width={220} height={220} viewBox="0 0 100 100" style={{ ...pos, transform: `${pos.transform} translateY(${bob}px)` }}>
            <path d="M50 5 L50 70 M22 45 L50 78 L78 45" stroke="#E5252A" strokeWidth={13} strokeLinecap="round" strokeLinejoin="round" fill="none" style={{ filter: "drop-shadow(0 4px 8px rgba(0,0,0,.6))" }} />
          </svg>; }
        if (h.kind === "circle") { const draw = interpolate(f - h.at * fps, [0, 18], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
          return <svg key={i} width={420} height={420} style={{ position: "absolute", left: `${h.x}%`, top: `${h.y}%`, transform: "translate(-50%,-50%)" }}>
            <circle cx={210} cy={210} r={180} fill="none" stroke={theme.accent} strokeWidth={12} strokeDasharray="6 0" pathLength={1}
              style={{ strokeDasharray: 1, strokeDashoffset: 1 - draw, filter: `drop-shadow(0 0 14px ${theme.accent})` }} transform="rotate(-90 210 210)" />
          </svg>; }
        // gauge: label + bar that fills to `value` (0–1)
        const fill = interpolate(f - h.at * fps, [0, 40], [0, h.value], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
        return <div key={i} style={{ ...pos, width: 560, background: "rgba(0,0,0,.72)", borderRadius: 20, padding: "16px 22px", border: "3px solid rgba(255,255,255,.2)" }}>
          <div style={{ ...bold, color: "#fff", fontSize: 32, marginBottom: 10 }}>{h.text}</div>
          <div style={{ height: 22, background: "rgba(255,255,255,.15)", borderRadius: 11 }}>
            <div style={{ height: "100%", width: `${fill * 100}%`, background: fill > 0.8 ? "#E5252A" : theme.accent, borderRadius: 11 }} /></div>
        </div>;
      })}
    </AbsoluteFill>
  );
};

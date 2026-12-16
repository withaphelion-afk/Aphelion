import { AbsoluteFill, useCurrentFrame, useVideoConfig, spring } from "remotion";
import { ThemeT, VideoSpecT } from "../schema";

/** Punch captions (viral style): 1–3 words, ALL CAPS, white + thick black stroke, keyword in accent,
 *  at ~68% height. `keys` = words to colour (numbers are always coloured). */
export const Captions: React.FC<{ words: VideoSpecT["captions"]; theme: ThemeT; hide?: [number, number][]; keys?: string[] }> = ({ words, theme, hide = [], keys = [] }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig(); const t = f / fps;
  if (hide.some(([a, b]) => f >= a && f < b)) return null;
  const i = words.findIndex((w) => t >= w.start && t < w.end + 0.12);
  if (i < 0) return null;
  let a = i; while (a > 0 && i - a < 2 && !/[.,!?]$/.test(words[a - 1].word)) a--;
  if (i - a >= 2) a = i;
  let b = a + 1; while (b < words.length && b - a < 3 && !/[.,!?]$/.test(words[b - 1].word)) b++;
  const chunk = words.slice(a, Math.max(b, i + 1));
  const clean = (w: string) => w.replace(/[.,!?"“”]+/g, "");
  const hot = (w: string) => /\d/.test(w) || keys.includes(clean(w).toLowerCase());
  const s0 = spring({ frame: f - Math.round(words[a].start * fps), fps, config: { damping: 11, stiffness: 300, mass: 0.5 } });
  return (
    <AbsoluteFill style={{ alignItems: "center", paddingTop: 1240 }}>
      <div style={{ display: "flex", gap: "0 26px", flexWrap: "wrap", justifyContent: "center", maxWidth: 960, transform: `scale(${0.8 + 0.2 * s0})` }}>
        {chunk.map((w, k) => <span key={a + k} style={{ fontSize: 96, fontWeight: 900, textTransform: "uppercase", lineHeight: 1.05,
          color: hot(w.word) ? theme.accent : "#fff", WebkitTextStroke: "14px #000", paintOrder: "stroke fill",
          textShadow: "0 8px 24px rgba(0,0,0,.7)", opacity: t >= w.start - 0.04 ? 1 : 0 }}>{clean(w.word)}</span>)}
      </div>
    </AbsoluteFill>
  );
};

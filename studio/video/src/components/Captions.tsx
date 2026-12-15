import { AbsoluteFill, useCurrentFrame, useVideoConfig, spring } from "remotion";
import { ThemeT, VideoSpecT } from "../schema";

/** TikTok-style captions: 3-word chunks, active word pops and takes the accent colour. */
export const Captions: React.FC<{ words: VideoSpecT["captions"]; theme: ThemeT; hide?: [number, number][] }> = ({ words, theme, hide = [] }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig(); const t = f / fps;
  if (hide.some(([a, b]) => f >= a && f < b)) return null; // scenes whose on-screen text IS the narration
  let i = words.findIndex((w) => t >= w.start && t < w.end + 0.15);
  if (i < 0) return null;
  // Chunk on 3 words, or earlier at punctuation, so lines read like speech.
  let a = i; while (a > 0 && i - a < 2 && !/[.,!?]$/.test(words[a - 1].word)) a--;
  if (i - a >= 3) a = i;
  const chunk = words.slice(a, Math.min(words.length, a + 3));
  return (
    <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 300 }}>
      <div style={{ display: "flex", gap: "0 30px", flexWrap: "wrap", justifyContent: "center", maxWidth: 940 }}>
        {chunk.map((w, k) => { const on = w === words[i];
          const s = spring({ frame: f - Math.round(w.start * fps), fps, config: { damping: 10, stiffness: 260, mass: 0.5 } });
          return <span key={a + k} style={{ fontSize: 76, fontWeight: 900, textTransform: "uppercase", display: "inline-block",
            color: on ? theme.accent : "#fff", transform: `scale(${on ? 0.9 + 0.14 * s : 1})`, WebkitTextStroke: "10px #000", paintOrder: "stroke fill",
            textShadow: "0 6px 20px rgba(0,0,0,.8)", opacity: t >= w.start - 0.05 ? 1 : 0.55 }}>{w.word.replace(/[.,!?]+$/, "")}</span>; })}
      </div>
    </AbsoluteFill>
  );
};

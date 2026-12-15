import { useCurrentFrame, useVideoConfig, AbsoluteFill } from "remotion";
// Karaoke captions driven by word timestamps (from faster-whisper).
export const Captions: React.FC<{ words: { word: string; start: number; end: number }[]; accent: string }> = ({ words, accent }) => {
  const t = useCurrentFrame() / useVideoConfig().fps;
  const i = words.findIndex((w) => t >= w.start && t < w.end);
  if (i < 0) return null;
  const chunk = words.slice(Math.floor(i / 4) * 4, Math.floor(i / 4) * 4 + 4);
  return (
    <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 260 }}>
      <div style={{ fontSize: 64, fontWeight: 800, background: "rgba(0,0,0,.55)", padding: "12px 28px", borderRadius: 18 }}>
        {chunk.map((w, k) => <span key={k} style={{ color: w === words[i] ? accent : "white", marginRight: 16 }}>{w.word}</span>)}
      </div>
    </AbsoluteFill>
  );
};

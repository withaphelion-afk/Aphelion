import { useCurrentFrame, useVideoConfig, AbsoluteFill } from "remotion";
import { enter, fadeOut } from "../motion";
export const Kinetic: React.FC<{ lines: string[]; total: number }> = ({ lines, total }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ justifyContent: "center", padding: 80, gap: 24, opacity: fadeOut(f, total) }}>
      {lines.map((l, i) => { const s = enter(f, fps, i * 8);
        return <div key={i} style={{ fontSize: 80, fontWeight: 800, opacity: s,
          transform: `translateX(${(1 - s) * -120}px)`, filter: `blur(${(1 - s) * 8}px)` }}>{l}</div>; })}
    </AbsoluteFill>
  );
};

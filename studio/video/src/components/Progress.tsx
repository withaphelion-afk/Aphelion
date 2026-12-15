import { useCurrentFrame, useVideoConfig } from "remotion";
/** Thin retention bar along the top. */
export const Progress: React.FC<{ color: string }> = ({ color }) => {
  const f = useCurrentFrame(); const { durationInFrames } = useVideoConfig();
  return <div style={{ position: "absolute", top: 0, left: 0, height: 10, width: `${(f / durationInFrames) * 100}%`, background: color, boxShadow: `0 0 20px ${color}` }} />;
};

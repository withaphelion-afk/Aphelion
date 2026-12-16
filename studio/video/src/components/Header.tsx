import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { enter } from "../motion";
import { Rich } from "../text";
import { ThemeT } from "../schema";

/** Persistent two-tone question at the top (explainer format). Shown from `from` frame on. */
export const Header: React.FC<{ text: string; from: number; theme: ThemeT }> = ({ text, from, theme }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  if (f < from) return null;
  const s = enter(f, fps, from);
  return (
    <AbsoluteFill style={{ alignItems: "center", paddingTop: 150 }}>
      <div style={{ fontSize: 58, fontWeight: 900, textTransform: "uppercase", textAlign: "center", lineHeight: 1.05, maxWidth: 900, color: "#fff",
        WebkitTextStroke: "8px #000", paintOrder: "stroke fill", opacity: s, transform: `translateY(${(1 - s) * -40}px)` }}>
        <Rich text={text} accent={theme.accent} />
      </div>
    </AbsoluteFill>
  );
};

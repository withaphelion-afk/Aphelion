import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { enter, lerp, shake } from "../motion";

/** Wraps a scene: punch-in on entry, slow push-in after, optional impact shake. */
export const Camera: React.FC<{ d: number; impactAt?: number; children: React.ReactNode }> = ({ d, impactAt, children }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const punch = 1 + 0.06 * (1 - enter(f, fps, 0, { damping: 14, stiffness: 160, mass: 0.6 }));
  const push = lerp(f, [0, d], [1, 1.07], (x) => x);
  const s = impactAt !== undefined ? shake(f, impactAt) : { x: 0, y: 0 };
  return (
    <AbsoluteFill style={{ transform: `translate(${s.x}px, ${s.y}px) scale(${punch * push})` }}>{children}</AbsoluteFill>
  );
};

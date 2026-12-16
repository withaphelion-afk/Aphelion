import { AbsoluteFill, Img, staticFile, useCurrentFrame, useVideoConfig, interpolate } from "remotion";

/** Full-bleed picture with Ken Burns + "virtual cuts": every ~2.2s it snaps to a new framing
 *  (zoom + focal point), so one image gives 2–3 shots. Min zoom 1.12 also crops AI watermarks. */
const SHOTS = [[50, 40, 1.12], [30, 55, 1.35], [70, 35, 1.28], [50, 65, 1.45], [40, 30, 1.2]] as const;
export const Bleed: React.FC<{ src: string; d: number; seed?: number }> = ({ src, d, seed = 0 }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const cut = Math.round(fps * 2.2);
  const k = Math.floor(f / cut); const local = f - k * cut;
  const [x, y, z] = SHOTS[(k + seed) % SHOTS.length];
  const drift = interpolate(local, [0, cut], [0, 0.06]);
  const pop = interpolate(local, [0, 6], [1.04, 1], { extrapolateRight: "clamp" }); // punch on each cut
  const flash = k > 0 ? interpolate(local, [0, 4], [0.25, 0], { extrapolateRight: "clamp" }) : 0;
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#000" }}>
      <Img src={staticFile(src)} style={{ width: "100%", height: "100%", objectFit: "cover",
        transformOrigin: `${x}% ${y}%`, transform: `scale(${(z + drift) * pop})` }} />
      {/* readability: dark top for header, dark lower-middle for captions */}
      <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(0,0,0,.55) 0%, rgba(0,0,0,0) 22%, rgba(0,0,0,0) 50%, rgba(0,0,0,.55) 80%, rgba(0,0,0,.75) 100%)" }} />
      <AbsoluteFill style={{ background: "white", opacity: flash }} />
      {d > 0 && null}
    </AbsoluteFill>
  );
};

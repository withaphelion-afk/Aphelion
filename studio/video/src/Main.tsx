import { AbsoluteFill, Series, Audio, staticFile } from "remotion";
import { loadFont } from "@remotion/google-fonts/Inter";
import { VideoSpecT, SceneT } from "./schema";
import { Hook } from "./components/Hook";
import { Kinetic } from "./components/Kinetic";
import { Stat } from "./components/Stat";
import { Captions } from "./components/Captions";
const { fontFamily } = loadFont();

// Registry: add a component here + in schema.ts and every future video can use it.
const render = (s: SceneT, total: number, accent: string) => {
  switch (s.type) {
    case "hook": return <Hook text={s.text} accent={accent} total={total} />;
    case "kinetic": return <Kinetic lines={s.lines} total={total} />;
    case "stat": return <Stat {...s} accent={accent} total={total} />;
    case "outro": return <Hook text={s.text} accent={accent} total={total} />;
  }
};

export const Main: React.FC<VideoSpecT> = (spec) => (
  <AbsoluteFill style={{ background: spec.theme.bg, color: spec.theme.fg, fontFamily }}>
    <Series>
      {spec.scenes.map((s, i) => { const d = Math.round(s.duration * spec.fps);
        return <Series.Sequence key={i} durationInFrames={d}>{render(s, d, spec.theme.accent)}</Series.Sequence>; })}
    </Series>
    <Captions words={spec.captions} accent={spec.theme.accent} />
    {spec.audio && <Audio src={staticFile(spec.audio)} />}
  </AbsoluteFill>
);

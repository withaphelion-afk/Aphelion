import React from "react";
import { AbsoluteFill, Audio, staticFile, continueRender, delayRender } from "remotion";
import { TransitionSeries, springTiming } from "@remotion/transitions";
import { slide } from "@remotion/transitions/slide";
import { wipe } from "@remotion/transitions/wipe";
import { fade } from "@remotion/transitions/fade";
import { VideoSpecT, SceneT, ThemeT, timeline } from "./schema";
import { FONT, fontsReady } from "./fonts";
import { Backdrop } from "./components/Backdrop";
import { Captions } from "./components/Captions";
import { Progress } from "./components/Progress";
import { Bleed } from "./components/Bleed";
import { HudLayer } from "./components/Hud";
import { Header } from "./components/Header";
import * as S from "./components/scenes";

/** Registry: add a scene type here + in schema.ts and every future video can use it. */
const SCENES: { [K in SceneT["type"]]: React.FC<any> } = {
  hook: S.TitleCard, bigstat: S.BigStat, punch: S.Punch, kinetic: S.Kinetic, stat: S.Stat, list: S.List, compare: S.Compare, bigword: S.BigWord, outro: S.Outro,
};
import type { TransitionPresentation } from "@remotion/transitions";
const TRANSITIONS: (() => TransitionPresentation<any>)[] = [
  () => slide({ direction: "from-bottom" }), () => wipe({ direction: "from-right" }), () => slide({ direction: "from-right" }),
  () => fade(), () => wipe({ direction: "from-bottom-left" }), () => slide({ direction: "from-left" }),
];

const fontHandle = delayRender("fonts");
fontsReady.then(() => continueRender(fontHandle));

const SceneView: React.FC<{ s: SceneT; d: number; theme: ThemeT; i: number }> = ({ s, d, theme, i }) => {
  const C = SCENES[s.type];
  return (
    <AbsoluteFill style={{ textShadow: s.bg ? "0 6px 24px rgba(0,0,0,.85)" : undefined }}>
      {s.bg && <Bleed src={s.bg} d={d} seed={i} />}
      <C {...s} d={d} theme={theme} />
      {s.hud.length > 0 && <HudLayer items={s.hud} theme={theme} />}
    </AbsoluteFill>
  );
};

export const Main: React.FC<VideoSpecT> = (spec) => {
  const { durs, starts } = timeline(spec);
  const hide = spec.scenes.flatMap((s, i) => (["hook", "bigword", "bigstat", "stat"].includes(s.type) ? [[starts[i], starts[i] + durs[i]] as [number, number]] : []));
  // caption keywords = the *accent* words Claude marked anywhere in the script
  const keys = Array.from(JSON.stringify(spec.scenes).matchAll(/\*([^*"]+)\*/g)).flatMap((m) => m[1].toLowerCase().split(/\s+/));
  const timing = springTiming({ config: { damping: 200 }, durationInFrames: spec.transition, durationRestThreshold: 0.001 });
  return (
    <AbsoluteFill style={{ fontFamily: FONT, color: spec.theme.fg }}>
      <Backdrop theme={spec.theme} />
      <TransitionSeries>
        {spec.scenes.flatMap((s, i) => [
          ...(i > 0 ? [<TransitionSeries.Transition key={`t${i}`} presentation={TRANSITIONS[i % TRANSITIONS.length]()} timing={timing} />] : []),
          <TransitionSeries.Sequence key={`s${i}`} durationInFrames={durs[i]}>
            <SceneView s={s} d={durs[i]} theme={spec.theme} i={i} />
          </TransitionSeries.Sequence>,
        ])}
      </TransitionSeries>
      {spec.header && <Header text={spec.header} from={durs[0] - spec.transition} theme={spec.theme} />}
      <Captions words={spec.captions} theme={spec.theme} hide={hide} keys={keys} />
      <Progress color={spec.theme.accent} />
      {spec.audio && <Audio src={staticFile(spec.audio)} />}
    </AbsoluteFill>
  );
};

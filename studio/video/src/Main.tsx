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
import * as S from "./components/scenes";

/** Registry: add a scene type here + in schema.ts and every future video can use it. */
const SCENES: { [K in SceneT["type"]]: React.FC<any> } = {
  hook: S.Hook, kinetic: S.Kinetic, stat: S.Stat, list: S.List, compare: S.Compare, bigword: S.BigWord, outro: S.Outro,
};
import type { TransitionPresentation } from "@remotion/transitions";
const TRANSITIONS: (() => TransitionPresentation<any>)[] = [
  () => slide({ direction: "from-bottom" }), () => wipe({ direction: "from-right" }), () => slide({ direction: "from-right" }),
  () => fade(), () => wipe({ direction: "from-bottom-left" }), () => slide({ direction: "from-left" }),
];

const fontHandle = delayRender("fonts");
fontsReady.then(() => continueRender(fontHandle));

const SceneView: React.FC<{ s: SceneT; d: number; theme: ThemeT }> = ({ s, d, theme }) => {
  const C = SCENES[s.type];
  return <C {...s} d={d} theme={theme} />;
};

export const Main: React.FC<VideoSpecT> = (spec) => {
  const { durs, starts } = timeline(spec);
  const hide = spec.scenes.flatMap((s, i) => (s.type === "hook" || s.type === "bigword" ? [[starts[i], starts[i] + durs[i]] as [number, number]] : []));
  const timing = springTiming({ config: { damping: 200 }, durationInFrames: spec.transition, durationRestThreshold: 0.001 });
  return (
    <AbsoluteFill style={{ fontFamily: FONT, color: spec.theme.fg }}>
      <Backdrop theme={spec.theme} />
      <TransitionSeries>
        {spec.scenes.flatMap((s, i) => [
          ...(i > 0 ? [<TransitionSeries.Transition key={`t${i}`} presentation={TRANSITIONS[i % TRANSITIONS.length]()} timing={timing} />] : []),
          <TransitionSeries.Sequence key={`s${i}`} durationInFrames={durs[i]}>
            <SceneView s={s} d={durs[i]} theme={spec.theme} />
          </TransitionSeries.Sequence>,
        ])}
      </TransitionSeries>
      <Captions words={spec.captions} theme={spec.theme} hide={hide} />
      <Progress color={spec.theme.accent} />
      {spec.audio && <Audio src={staticFile(spec.audio)} />}
    </AbsoluteFill>
  );
};

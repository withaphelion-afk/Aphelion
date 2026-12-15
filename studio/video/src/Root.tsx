import { Composition } from "remotion";
import { Main } from "./Main";
import { VideoSpec } from "./schema";
import demo from "../../data/demo.json";
export const Root = () => (
  <Composition id="Main" component={Main} schema={VideoSpec} width={1080} height={1920}
    fps={60} durationInFrames={60}
    defaultProps={VideoSpec.parse(demo)}
    calculateMetadata={({ props }) => ({ fps: props.fps,
      durationInFrames: Math.round(props.scenes.reduce((a, s) => a + s.duration, 0) * props.fps) })} />
);

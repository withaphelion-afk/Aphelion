import { Composition } from "remotion";
import { Main } from "./Main";
import { VideoSpec, timeline } from "./schema";
import demo from "../../data/demo.json";

export const Root = () => (
  <Composition id="Main" component={Main} schema={VideoSpec} width={1080} height={1920} fps={60} durationInFrames={60}
    defaultProps={VideoSpec.parse(demo)}
    calculateMetadata={({ props }) => ({ fps: props.fps, durationInFrames: timeline(props).total })} />
);

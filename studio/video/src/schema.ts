import { z } from "zod";

// One schema = every video. Claude only ever outputs JSON matching this.
export const Scene = z.discriminatedUnion("type", [
  z.object({ type: z.literal("hook"), text: z.string(), duration: z.number() }),
  z.object({ type: z.literal("kinetic"), lines: z.array(z.string()), duration: z.number() }),
  z.object({ type: z.literal("stat"), value: z.number(), suffix: z.string().default(""), label: z.string(), duration: z.number() }),
  z.object({ type: z.literal("outro"), text: z.string(), duration: z.number() }),
]);

export const VideoSpec = z.object({
  fps: z.number().default(60),
  theme: z.object({ bg: z.string(), fg: z.string(), accent: z.string() }),
  scenes: z.array(Scene),
  captions: z.array(z.object({ word: z.string(), start: z.number(), end: z.number() })).default([]),
  audio: z.string().optional(),
});
export type VideoSpecT = z.infer<typeof VideoSpec>;
export type SceneT = z.infer<typeof Scene>;

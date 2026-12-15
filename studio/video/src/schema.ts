import { z } from "zod";

/**
 * One schema = every video. Claude writes JSON matching this; the pipeline
 * fills `duration` (from the voiceover) and `captions`/`audio`.
 * Text fields support *accent* markup: words wrapped in * get the accent colour.
 */
const base = { say: z.string().default(""), duration: z.number().default(3) };

export const Scene = z.discriminatedUnion("type", [
  z.object({ type: z.literal("hook"), text: z.string(), ...base }),
  z.object({ type: z.literal("kinetic"), lines: z.array(z.string()), ...base }),
  z.object({ type: z.literal("stat"), value: z.number(), prefix: z.string().default(""), suffix: z.string().default(""), label: z.string(), ...base }),
  z.object({ type: z.literal("list"), title: z.string(), items: z.array(z.string()), ...base }),
  z.object({ type: z.literal("compare"), left: z.object({ title: z.string(), points: z.array(z.string()) }), right: z.object({ title: z.string(), points: z.array(z.string()) }), ...base }),
  z.object({ type: z.literal("bigword"), word: z.string(), sub: z.string().default(""), ...base }),
  z.object({ type: z.literal("outro"), text: z.string(), cta: z.string().default("Follow for more"), ...base }),
]);

export const Word = z.object({ word: z.string(), start: z.number(), end: z.number() });

export const VideoSpec = z.object({
  fps: z.number().default(60),
  transition: z.number().default(14), // frames of overlap between scenes
  theme: z.object({ bg: z.string(), bg2: z.string(), fg: z.string(), accent: z.string(), accent2: z.string() }),
  scenes: z.array(Scene).min(1),
  captions: z.array(Word).default([]),
  audio: z.string().optional(),
});
export type VideoSpecT = z.infer<typeof VideoSpec>;
export type SceneT = z.infer<typeof Scene>;
export type ThemeT = VideoSpecT["theme"];

/** Frame layout shared by the renderer and the audio pipeline (keep in sync with pipeline/timeline.py). */
export const timeline = (spec: Pick<VideoSpecT, "fps" | "transition" | "scenes">) => {
  const durs = spec.scenes.map((s) => Math.max(spec.transition * 2 + 1, Math.round(s.duration * spec.fps)));
  const starts = durs.map((_, i) => durs.slice(0, i).reduce((a, b) => a + b, 0) - i * spec.transition);
  return { durs, starts, total: starts[starts.length - 1] + durs[durs.length - 1] };
};

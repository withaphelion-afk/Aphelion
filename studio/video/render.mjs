// Reusable renderer: node render.mjs <spec.json> <out.mp4>
// Bundles once per process; uses all cores; REMOTION_BROWSER overrides the Chrome binary.
import { bundle } from "@remotion/bundler";
import { renderMedia, selectComposition } from "@remotion/renderer";
import { readFileSync } from "node:fs";
import { cpus } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const [specPath, out] = process.argv.slice(2);
if (!specPath || !out) { console.error("usage: node render.mjs spec.json out.mp4"); process.exit(1); }
const inputProps = JSON.parse(readFileSync(specPath, "utf8"));
const preview = !!process.env.PREVIEW; // fast check: 30fps, half resolution
if (preview) inputProps.fps = 30;
const here = path.dirname(fileURLToPath(import.meta.url)); // safe with spaces in the path
const serveUrl = await bundle({ entryPoint: path.join(here, "src/index.ts"), publicDir: path.join(here, "public") });
const browserExecutable = process.env.REMOTION_BROWSER || null;
const composition = await selectComposition({ serveUrl, id: "Main", inputProps, browserExecutable });
let last = -1;
await renderMedia({
  composition, serveUrl, inputProps, browserExecutable, outputLocation: out,
  codec: "h264", crf: preview ? 28 : 18, pixelFormat: "yuv420p", audioBitrate: "192k", x264Preset: preview ? "veryfast" : "medium", scale: preview ? 0.5 : 1,
  concurrency: cpus().length, chromiumOptions: { gl: "angle" },
  onProgress: ({ progress }) => { const p = Math.floor(progress * 10); if (p !== last) { last = p; process.stdout.write(`render ${p * 10}%\n`); } },
});
console.log(`done → ${out}`);

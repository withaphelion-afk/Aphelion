import { loadFont } from "@remotion/fonts";
// Bundled locally: renders work offline and never wait on a font CDN.
import m800 from "@fontsource/montserrat/files/montserrat-latin-800-normal.woff2";
import m900 from "@fontsource/montserrat/files/montserrat-latin-900-normal.woff2";
export const FONT = "Montserrat";
export const fontsReady = Promise.all([
  loadFont({ family: FONT, url: m800, weight: "800" }),
  loadFont({ family: FONT, url: m900, weight: "900" }),
]);

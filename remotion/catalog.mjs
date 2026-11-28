import { bundle } from "@remotion/bundler";
import { getCompositions, renderStill } from "@remotion/renderer";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const [outJson, galleryDir] = process.argv.slice(2);
const serveUrl = await bundle({ entryPoint: path.join(here, "src/index.ts"), publicDir: path.join(here, "public") });
const comps = await getCompositions(serveUrl);
const catalog = {};
for (const c of comps) {
  catalog[c.id] = { width: c.width, height: c.height, example: c.defaultProps };
  if (galleryDir) {
    fs.mkdirSync(galleryDir, { recursive: true });
    const frame = c.id === "Thumbnail" ? 0 : Math.floor(c.durationInFrames * 0.85);
    try {
      await renderStill({ composition: c, serveUrl, output: path.join(galleryDir, `${c.id}.jpg`), frame, imageFormat: "jpeg", jpegQuality: 80, scale: 0.25 });
    } catch (e) {
      console.error("gallery failed", c.id, String(e.message).slice(0, 120));
    }
  }
}
fs.writeFileSync(outJson, JSON.stringify(catalog, null, 2));
console.log(Object.keys(catalog).length, "components");

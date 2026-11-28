import { bundle } from "@remotion/bundler";
import { renderMedia, renderStill, selectComposition } from "@remotion/renderer";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const [jobsFile] = process.argv.slice(2);
if (!jobsFile) {
  console.error("usage: node render.mjs jobs.json");
  process.exit(2);
}
const { publicDir, jobs } = JSON.parse(fs.readFileSync(jobsFile, "utf8"));

const serveUrl = await bundle({ entryPoint: path.join(here, "src/index.ts"), publicDir });
const concurrency = Math.max(1, Math.floor(os.cpus().length / 2));
const failures = [];

for (const job of jobs) {
  const inputProps = { ...job.props, theme: job.theme, durationInFrames: job.frames, ...(job.width ? { width: job.width, height: job.height } : {}) };
  const tmp = job.out.replace(/(\.[a-z0-9]+)$/i, ".part$1");
  try {
    const composition = await selectComposition({ serveUrl, id: job.component, inputProps });
    if (job.still) {
      await renderStill({ composition, serveUrl, output: tmp, inputProps, imageFormat: "jpeg", jpegQuality: 92 });
    } else if (job.transparent) {
      await renderMedia({
        composition, serveUrl, inputProps, outputLocation: tmp, concurrency,
        codec: "prores", proResProfile: "4444", imageFormat: "png", pixelFormat: "yuva444p10le",
      });
    } else {
      await renderMedia({
        composition, serveUrl, inputProps, outputLocation: tmp, concurrency,
        codec: "h264", crf: 18, imageFormat: "jpeg", jpegQuality: 92, pixelFormat: "yuv420p",
      });
    }
    fs.renameSync(tmp, job.out);
    console.log(JSON.stringify({ ok: job.out }));
  } catch (err) {
    failures.push({ out: job.out, component: job.component, error: String(err?.message ?? err).slice(0, 1500) });
    console.log(JSON.stringify({ failed: job.out, error: String(err?.message ?? err).slice(0, 300) }));
  }
}

if (failures.length) {
  fs.writeFileSync(jobsFile.replace(/\.json$/, ".errors.json"), JSON.stringify(failures, null, 2));
  process.exit(1);
}

---
name: talking-head
description: Edit the user's own talking-head video - transcribe with smart correction, cut silences and fillers, reframe to vertical on their face, karaoke captions, punch-ins on key words, giant words behind them, graphics and B-roll cutaways. E.g. "/talking-head media/take1.mp4 into a reel".
---

1. Create the project: `uv run studio new "<topic>" --style talking-head --voice footage --format 9:16` (16:9 for YouTube),
   add names/brand terms to `"vocabulary"`, and copy the video into `projects/<slug>/media/`.
2. `uv run studio ingest <slug> media/<file>`. Read the transcript and every `flagged_words` entry; decide from meaning and
   context whether each is right. Write real corrections to `transcript_fixes.json` (see `docs/VOICE.md`) and rerun with
   `--write-script` until the transcript is right.
3. Enrich `script.json` (keep each scene's `visual` footage block): title, description, `punch` with `at_word` on key
   words, `BackdropWord`/`CrayonWrite`/`HugeStrike` overlays with `"layer": "behind"` for the main points, `Stamp`,
   `LowerThird` for their name, and occasional cutaway scenes (photos, motion components) with a `duration`.
4. Build and run the quality pass (`docs/QUALITY.md`). Read `styles/talking-head/guide.md`.

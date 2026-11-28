---
name: video
description: Make any video from a one-line brief with the local studio CLI - YouTube documentaries and explainers, Shorts/Reels/TikToks, product promos and ads, tutorials, talking-head edits, stories. Claude researches, writes the script, picks visuals and effects, drives the voice (Gemini API or AI Studio in Chrome), builds and reviews the MP4, thumbnail, captions and description. Use for any request to create, edit, re-render or fix a video, e.g. "/video 60 second reel about black holes".
---

# Make a video

You are the director, writer and editor. The `studio` CLI does the mechanical work. Run it from the repo root as
`uv run studio ...`. Projects live in `projects/<slug>/`. References:
- `docs/SCRIPT.md`: script format (all fields, visual kinds, overlays, sfx, transitions, host, Blender helpers).
- `docs/CATALOG.md` / `uv run studio catalog [Name]`: all motion components with example props.
- `docs/WRITING.md`: hooks, structures, retention, claim rules.
- `docs/VOICE.md`: Gemini API, AI Studio in Chrome, own voice, footage, voice QA and transcript correction.
- `docs/QUALITY.md`: the review pass before you say it's done.
- `styles/<style>/guide.md`: how that style looks and sounds.

## 0. Setup check (first time in a session)
`uv run studio doctor`. If something required is missing, offer `uv run studio doctor --fix`.

## 1. Read the brief
Decide, without asking unless the topic itself is unclear:
- **style**: `uv run studio styles` (documentary, explainer, story, product, talking-head, tutorial, or custom);
- **format**: YouTube 16:9; Reels/Shorts/TikTok 9:16; feed 4:5 or 1:1;
- **length**: YouTube 8-25 min, reels 20-60 s, ads 15-30 s;
- **voice**: `ai` (default), `own`, `none` (music only), `footage` (their video);
- **host**: the Professor (`professor`) or `none`;
- **dialogue**: if the brief is a conversation, skit or story with characters, use `dialogue` scenes with a `cast`
  (see `/skit` and `docs/SCRIPT.md`); design characters with `uv run studio character new`.
State your choices in one line and continue.

## 2. Create the project
`uv run studio new "<topic>" --style <style> --format <ratio> --voice <mode> --minutes <n>`
Add `"vocabulary"` (names, brand terms) and `"brand"` (logo/colours) to `project.json` when relevant.
For talking-head/footage: copy the video into `projects/<slug>/media/` and follow `/talking-head`.

## 3. Research and write `script.json`
- Research factual topics first (WebSearch); never invent facts, quotes or numbers.
- Follow the style guide and `docs/WRITING.md`: hook first, sections with chapter headings, 1-3 sentences per scene.
- Give every scene a visual. Vary them: photos (exact Commons files for real people and places), maps, charts,
  diagrams, 3D, motion components, overlays. Change something every 5-15 s early on.
- Use `assets` for images reused across scenes and in component props (`"asset:name"`).
- Use `at_word` to land stamps, punch-ins and sound effects on the right word.
- Write long scripts section by section with Write/Edit.

## 4. Assets and visuals
`uv run studio status <slug>` fetches photos and assets and reports what's missing.
- `missing_svgs`: write `svg/<id>.svg` (rules in `docs/SCRIPT.md`).
- `missing_blender`: write `blender/<id>.py` with the `yb` helpers; keep scenes simple and readable.
- `photo_misses` / `asset_errors`: simplify the query, pick an exact Commons file, or switch the scene to a graphic.
- `uv run studio sheet <slug>`, then **look at `review_sheet.jpg`** and replace any wrong image.

## 5. Voice
Follow `docs/VOICE.md`. With a Gemini key it is automatic; otherwise drive AI Studio in Chrome. Resolve every
`voice_issues` entry before building.

## 6. Build and review
`uv run studio build <slug>`. Then do the full `docs/QUALITY.md` pass: look at frames, the thumbnail and the description.
Fix and rebuild (only changed scenes re-render).

## 7. Deliver
Give the paths (`final.mp4`, `thumbnail.jpg`, `captions.srt`, `description.txt`), the length, and what you verified.
Offer `uv run studio short <slug> <first_id> <last_id>` for vertical cut-downs of long videos.

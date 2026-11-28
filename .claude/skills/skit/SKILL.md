---
name: skit
description: Cartoon dialogue video with a cast of characters who talk to each other - each with their own look, voice, moods and gestures, in sets with an automatic camera. Comedy skits, problem/solution ads, learning stories, series episodes. E.g. "/skit two students panic the night before an exam", "/skit 30 second ad for my app as a conversation".
---

Run the `/video` workflow (read `.claude/skills/video/SKILL.md`) with `--style skit` (default 9:16; 16:9 for YouTube).
Read `styles/skit/guide.md`. Before writing lines, design the cast: run `uv run studio character list`, create new
characters with `uv run studio character new <name> --project <slug> ...`, and look at each preview image. Put the cast
(character, voice, style) in `script.json`. With no API key, the AI Studio voice step generates one job per line, each
with its speaker's voice listed in `voice_jobs/INSTRUCTIONS.md`.

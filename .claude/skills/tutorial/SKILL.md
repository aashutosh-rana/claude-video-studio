---
name: tutorial
description: How-to or software tutorial from screen recordings or steps - zooms on the right part of the screen, key phrases, numbered steps, checklists, the Professor or no host. E.g. "/tutorial how to set up a Remotion project, using my screen recording".
---

Run the `/video` workflow (read `.claude/skills/video/SKILL.md`) with `--style tutorial`. Put screen recordings in
`projects/<slug>/media/` and use `video` scenes with `punch` entries (x, y in 0-1) to zoom where the action is. Show the
result first, then steps, then a recap Checklist. Read `styles/tutorial/guide.md` first.

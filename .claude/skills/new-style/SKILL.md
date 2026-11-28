---
name: new-style
description: Create a new reusable video style preset (look, fonts, colours, host, voice, captions, transitions, music, sound) plus its own slash command. E.g. "/new-style true crime noir", "/new-style hindi facts reels".
---

1. Read `styles/*/style.json` and `guide.md` for the format, and `uv run studio catalog` for components.
2. Create `styles/<name>/style.json` (keys: description, format, host, host_defaults, voice{voice, style}, theme{bg, fg,
   accent, muted, danger, paper, ink, fontHeading, fontBody, fontMono}, look, photo_sources, captions{mode, size},
   transitions{default, section}, auto_sfx, progress_bar, chapter_titles, music{default_mood, volume}, ambience, wpm).
   Fonts available: Anton, ArchivoBlack, BebasNeue, Caveat, CourierPrime, Inter, InstrumentSerif, Lora, Montserrat,
   Mukta (Hindi), Oswald, PermanentMarker, PlayfairDisplay, SpaceMono, SpecialElite.
3. Write `styles/<name>/guide.md`: who it's for, structure, signature components and when to use them, visual rules.
4. Create `.claude/skills/<name>/SKILL.md` that runs `/video` with `--style <name>`.
5. Prove it: build a 30-60 s sample with `/video` and review it.

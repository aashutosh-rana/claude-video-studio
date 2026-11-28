# Quality pass (before telling the user a video is done)

1. `studio status <slug>`: no script errors, no `voice_issues`, `ready_to_build: true`.
2. `studio sheet <slug>` and look at `review_sheet.jpg`: every photo shows what the scene says (keyword searches often
   return the wrong thing; replace with an exact `"file": "File:..."` Commons asset or an `images/<id>.jpg` override).
3. Build, then sample frames: `work/timeline.json` has each scene's start/end; extract one frame per scene
   (`ffmpeg -ss <t> -i final.mp4 -frames:v 1 ...`), tile them, and look. Check:
   - text inside frames, nothing important under captions or the corner host;
   - captions readable and in sync; Hindi renders correctly;
   - host mode right (full-size opening/closing, corner otherwise);
   - no stretched or blank visuals; motion components not showing sample props.
4. `ffprobe` video and audio durations match; loudness about -14 LUFS (`ffmpeg -i final.mp4 -af ebur128 -f null -`).
5. Look at `thumbnail.jpg`. Read `description.txt` (chapters, image credits for CC BY images).
6. Report honestly: what was verified, what was not (for example a placeholder voice).

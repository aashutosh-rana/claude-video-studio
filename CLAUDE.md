# Claude video studio

A clone-and-go video studio driven from Claude Code. Claude writes scripts, SVG diagrams and Blender scenes itself;
the `studio` CLI (Python + FFmpeg + Remotion + Blender + Whisper) renders. No LLM API is called by the pipeline.

- For any request to make or edit a video, use the `/video` skill (or a style command: `/documentary`, `/explainer`,
  `/story`, `/product`, `/ad`, `/reel`, `/tutorial`, `/talking-head`, `/skit`, `/hooks`, `/series`, `/new-style`).
- References: `docs/SCRIPT.md` (format), `docs/CATALOG.md` (components), `docs/WRITING.md`, `docs/VOICE.md`, `docs/QUALITY.md`.
- Code: `src/claude_video_studio/` (`cli.py`, `pipeline.py` orchestration, `render.py` FFmpeg compositing, `host.py` the
  Professor rig, `audio.py` generated sound and music, `transcribe.py` Whisper alignment, `ingest.py` talking head, `dialogue.py` + `characters.py` cartoon cast and dialogue,
  `visuals.py` photo sources), `remotion/src/components/` (motion components), `assets/blender/` (3D helpers),
  `styles/` (presets), `tools/` (Mac Vision helpers).
- After changing a Remotion component: `uv run studio catalog --refresh --write`. Run `cd remotion && npx tsc --noEmit`.
- Every render step is cached by content and code version; don't delete `projects/*/work` to "fix" stale output.

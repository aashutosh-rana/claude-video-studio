# script.json reference

A project is a folder (`projects/<slug>/`) with `project.json` (settings) and `script.json` (the video).
Everything below is validated by `studio status`; unknown names are reported with the allowed values.

## project.json

```json
{
  "topic": "What the video is about",
  "style": "documentary | explainer | story | product | talking-head | tutorial | <your style>",
  "format": "16:9 | 9:16 | 1:1 | 4:5",
  "voice": "ai | own | none | footage",
  "host": "professor | none",
  "language": "auto | en | hi | ...",
  "vocabulary": ["Names", "Brand terms", "Jargon Whisper must spell right"],
  "word_timing": true,
  "music": "path/to/track.mp3 (optional; otherwise generated mood music)",
  "brand": {"logo": "brand/logo.png", "accent": "#f97316", "bg": "#0b1020", "fg": "#ffffff",
            "fontHeading": "ArchivoBlack", "fontBody": "Inter", "watermark": "top-right", "name": "Brand"}
}
```

| voice | Meaning |
|---|---|
| `ai` | Gemini TTS. Uses the API if `GEMINI_API_KEY` is set, else Claude drives Google AI Studio in Chrome. |
| `own` | You record each chunk yourself into `voice_inbox/`. |
| `none` | No narration (music-only promos). Every scene needs `"duration"`; optional on-screen `"caption"`. |
| `footage` | Your own video is the narration (talking head). Run `studio ingest` first. |

## script.json

```json
{
  "title": "Under 70 characters",
  "description": "YouTube description; chapters and credits are appended automatically",
  "tags": ["..."],
  "vocabulary": ["extra spellings for Whisper"],
  "thumbnail": {"text": "2-5 words", "asset": "name", "query": "stock search", "highlight": ["word"],
                "expression": "shocked", "pose": "point", "marks": [{"type": "arrow", "x": 0.5, "y": 0.4}],
                "badge": "1917", "host": true},
  "cast": {"asha": {"character": "asha", "voice": "Kore", "style": "bright, curious student"}},
  "assets": {
    "harbour": {"file": "File:Exact Wikimedia Commons title.jpg"},
    "modi": {"query": "search words", "source": "wikimedia | openverse | pexels"},
    "logo": {"path": "brand/logo.png"},
    "subject_cut": {"cutout_of": "modi"}
  },
  "sections": [
    {"heading": "Chapter title", "mood": "tension | sorrow | resolve | wonder | investigation | none",
     "ambience": "wind | rain | sea | fire | rumble | none", "scenes": [ ...scene... ]}
  ]
}
```

## Scene

```json
{
  "id": "s01_hook",
  "narration": "What is said over this scene (one to three sentences).",
  "visual": { ...see visual kinds... },
  "host": "full | corner | pop | desk | board | none",
  "expression": "neutral | shocked | sad | skeptical | smile | thinking",
  "prop": "mug | book | magnifier",
  "host_fx": ["walk_in", "walk_out", "wave_in", "wave_out"],
  "pop_hold": 3.5,
  "look": "none | archive | kodachrome | cold | alert | blueprint | noir",
  "transition": "cut | fade | whip | zoom | flash | black | glitch | slide | circle | burn | blueprint | page",
  "overlays": [{"component": "FailureClock", "props": {}, "layer": "front | behind", "at_word": "exploded", "offset": 0.0}],
  "sfx": [{"type": "whoosh | riser | boom | impact | typewriter | glitch | flash | heartbeat | stinger | creak | thunder | drone | musicbox | tick",
           "at": 1.2, "at_word": "boom", "gain": -3}],
  "punch": [{"at": 2.0, "at_word": "never", "scale": 1.2, "hold": 0.9, "x": 0.5, "y": 0.4}],
  "handheld": 1.0,
  "silence_before": false,
  "ambience": "rain",
  "duration": 4.0,
  "caption": "On-screen text when voice is none"
}
```

`at_word` cues use real word timing (Whisper) and fall back to an estimate. Punch-ins on footage centre on the face automatically.
The first and last scenes get the style's host defaults (usually full-size with walk-in / wave-out).

## Visual kinds

| kind | Fields | Notes |
|---|---|---|
| `photo` | `query` + optional `source`, or `asset` | Slow zoom/pan. Override any scene with `images/<scene_id>.jpg`. |
| `image` | `path` | Your own still. |
| `svg` | — | Claude writes `svg/<scene_id>.svg` (1920x1080 viewBox). Static. |
| `draw` / `chalk` | optional `title` | Same SVG, drawn on stroke by stroke (chalk = blackboard). |
| `motion` | `component`, `props` | Any component in `docs/CATALOG.md`. `asset:name` props are replaced by files. |
| `parallax` | `asset`, `motion: push/left/right` | Subject cut-out (Mac Vision); falls back to a photo move. |
| `blender` | optional `script`, `samples` | Claude writes `blender/<scene_id>.py` using the `yb` helper library. |
| `video` | `path`, `start`, `speed`, `fit: cover/contain`, `audio: mute/mix`, `volume` | Your footage or screen recording as B-roll. |
| `footage` | `path`, `ranges`, `reframe`, `matte` | Talking-head segments created by `studio ingest`; audio is the narration. |
| `dialogue` | `set`, `camera: auto/wide/two/close`, `order` | Characters from `cast` talk; the scene has `"lines"` instead of `"narration"`. |

## Dialogue scenes

```json
{"id": "k02_living", "visual": {"kind": "dialogue", "set": "living | classroom | office | street | study", "camera": "auto"},
 "lines": [{"who": "asha", "text": "Did you finish revising?", "mood": "skeptical", "direction": "whispering", "shot": "close"}]}
```

Each line is its own voice job (`voice_jobs/line_NN-<who>-<hash>.txt`) in that cast member's voice and style. Characters
lip-sync their own lines, listeners look at the speaker, moods set expressions (`neutral, shocked, sad, skeptical, smile,
thinking, angry`), and the camera picks wide / two-shot / close-up shots (follows the speaker in 9:16).
Characters: `studio character new <name> --project <slug> --skin ... --hair ... --outfit ...` (see `studio character list`);
the built-in `professor` works too.

## Blender helper (`yb`)

`yb.ground, water, box, cylinder, sphere, building, dam, ship, bridge, person, label, sun, camera, orbit, dolly,
fit_camera, keyframes, explosion, collapse, cutaway, exploded_view, scale_compare, vanish, appear` — see `assets/blender/yvm_blender.py`.
Globals available in scene scripts: `yb`, `bpy`, `FRAMES`, `FPS`.

## SVG rules

`<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080" viewBox="0 0 1920 1080">`, full-bleed background rect,
self-contained (no external files/fonts), `font-family="Helvetica, Arial, sans-serif"`, text 36px+, nothing important in the
bottom 220px (captions) or the bottom-right 460x480 (corner host).

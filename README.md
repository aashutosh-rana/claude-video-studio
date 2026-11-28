# Claude Video Studio

**Describe a video. Get the video.** A clone-and-go video studio for [Claude Code](https://claude.com/claude-code):
YouTube documentaries and explainers, Shorts/Reels/TikToks, product promos and ads, tutorials, talking-head edits and
cinematic stories, in 16:9, 9:16, 1:1 or 4:5.

Claude is the director, writer and editor: it researches the topic, writes the script, chooses visuals and effects,
writes SVG diagrams and Blender scenes, drives the voice, renders, watches the result and fixes it. The rendering engine
(Python + FFmpeg + Remotion + Blender + Whisper) runs on your machine. **The pipeline never calls an LLM API**: the
creative work happens in your Claude Code session.

![Component gallery](docs/hero.jpg)

```text
/documentary The Halifax Explosion, 20 minutes
/explainer Narendra Modi
/reel 3 facts about black holes
/product 30 second reel for my app
/talking-head media/take1.mp4 into a reel
```

## What's inside

| | |
|---|---|
| **66 motion components** | Maps and globe zooms, timelines, charts, counters, kinetic text, newspapers, documents, case files, verdict cards, blueprint X-ray, force diagrams, blast-wave and flood physics, size comparisons, receipts, tier lists, chat and telegram messages, before/after sliders, quizzes, leaderboards, phone mock-ups, logo reveals, brand outros, overlays (countdown clocks, lower thirds, stamps, giant words behind the speaker...). [See all with previews](docs/CATALOG.md). |
| **3D** | Blender scenes scripted by Claude: explosions, collapses (rigid bodies), cutaways, exploded views, scale comparisons, camera moves. |
| **A presenter** | "The Professor": an animated host who lip-syncs to the narration, blinks, gestures, has 6 expressions and props, and works full-size, in the corner, popping in, at a desk or at a chalkboard. Or no host. |
| **Cartoon dialogue** | A cast of characters you design (skin, hair, outfits, glasses, beards), each with their own voice, moods and gestures, talking in sets (living room, classroom, office, street, study) with an automatic camera. Skits, ads as conversations, learning stories. |
| **Talking head** | Bring your own footage: transcription with smart correction, silence and filler cuts, face-following reframe to vertical, karaoke captions, punch-ins on key words, words *behind* you (person cut-out). |
| **Voice** | Gemini TTS via API key, or Claude drives Google AI Studio in Chrome (free tier). Or your own recording, or music only. Whisper checks every voice chunk against the script. |
| **Sound** | Generated sound effects (whoosh, riser, boom, stinger, heartbeat, typewriter...), ambience and mood music; ducking under the voice; -14 LUFS loudness. No copyright claims. |
| **Images** | Wikimedia Commons, Openverse and Pexels with licences and credits tracked; a review sheet so Claude catches wrong pictures. |
| **Finishing** | 12 transitions, 7 film looks, captions (outline, box, karaoke; Hindi supported), chapters, progress bar, thumbnail, description, SRT, vertical Short cut-downs. |
| **7 styles** | `documentary`, `explainer`, `story`, `product`, `talking-head`, `tutorial`, `skit`; make your own with `/new-style`. |

## Examples

| Documentary (16:9) | Explainer as a Reel (9:16) |
|---|---|
| ![Halifax](docs/examples/halifax-documentary.jpg) | ![Modi](docs/examples/modi-explainer-vertical.jpg) |
| **Story (16:9, no host)** | **Product reel (9:16, music only)** |
| ![St. Francis Dam](docs/examples/st-francis-story.jpg) | ![Product](docs/examples/product-reel.jpg) |
| **Talking head (your footage → 9:16)** | **Cartoon dialogue skit (9:16)** |
| ![Talking head](docs/examples/talking-head.jpg) | ![Skit](docs/examples/exam-skit-vertical.jpg) |

The scripts for these are in [`examples/`](examples/). Build one with `uv run studio demo halifax-showcase`.

## Setup (macOS)

```bash
git clone https://github.com/aashutosh-rana/claude-video-studio.git && cd claude-video-studio
brew install uv
uv sync                      # Python deps (add --extra api for the Gemini voice API)
uv run studio doctor --fix      # ffmpeg, librsvg, node, whisper-cpp, libraqm, Remotion packages, Whisper model (~574 MB)
cp .env.example .env         # optional: GEMINI_API_KEY, PEXELS_API_KEY
uv run studio demo              # builds the Halifax showcase end to end
```

Optional: Blender for 3D (`uv run studio doctor --fix --with-blender`), and the
[Claude in Chrome](https://claude.com/claude-in-chrome) extension for the free AI Studio voice flow.
Linux works for everything except the Mac Vision features (photo cut-outs, talking-head person mask and face tracking).

## Use it

Open Claude Code in the repo and type a command, or just describe the video. The commands:

| Command | What it makes |
|---|---|
| `/video <brief>` | Anything: Claude picks style, format, length and voice |
| `/documentary`, `/explainer`, `/story` | Long-form YouTube |
| `/reel` | Any 15-60 s vertical video |
| `/product`, `/ad` | Promos with your logo, colours, screenshots; `/ad` builds 3 hook variants |
| `/tutorial` | Screen-recording walkthroughs with zooms and steps |
| `/talking-head` | Edits your own camera footage |
| `/skit` | Cartoon dialogue between characters you design |
| `/hooks`, `/series` | Hook lines; series and content calendars |
| `/new-style` | A new reusable look with its own command |

Under the hood Claude uses the `studio` CLI, which you can also run yourself:

```text
studio new "<topic>" --style explainer --format 9:16 --voice ai    create a project
studio status <project>       fetch images, import voice, report what's missing
studio sheet <project>        contact sheet of every image for review
studio ingest <project> media/talk.mp4   transcribe and draft scenes from your footage
studio build <project>        render final.mp4 + thumbnail + captions + description
studio short <project> <from> <to>       vertical cut-down
studio catalog [Component]    list components / example props
studio character new <name> --project <p> --hair long --outfit kurta ...   design a cast member
studio styles | doctor | demo
```

How a video is described: [`docs/SCRIPT.md`](docs/SCRIPT.md). Writing rules: [`docs/WRITING.md`](docs/WRITING.md).
Voice options: [`docs/VOICE.md`](docs/VOICE.md).

## Honest notes

- Claude drafts, you approve. Watch the result before publishing; check facts and image choices.
- The AI Studio browser flow depends on Google's page layout and free limits; an API key is more reliable.
- Rendering is local and CPU/GPU heavy: a 20-minute documentary takes a while; every step is cached so edits are fast.
- YouTube's "inauthentic content" policy targets mass-produced, templated uploads. Use this to make better videos, not
  more of the same one.

## Credits and licences

Code: MIT ([LICENSE](LICENSE)). Built on [Remotion](https://www.remotion.dev/) (free for individuals and companies of up
to 3 people; larger companies need a [Remotion licence](https://www.remotion.dev/license)),
[FFmpeg](https://ffmpeg.org/), [Blender](https://www.blender.org/), [whisper.cpp](https://github.com/ggml-org/whisper.cpp)
(MIT) with OpenAI Whisper weights (MIT), [Natural Earth](https://www.naturalearthdata.com/) map data (public domain) via
`world-atlas`, Mukta font (SIL OFL, `assets/fonts/OFL.txt`) and Google Fonts (OFL). Example images are from Wikimedia
Commons (public domain or as credited in each video's description). Ideas for some short-form effects were inspired by
[claude-video-effects](https://github.com/Vibha-Ramprakash/claude-video-effects) (MIT); all code here is original.

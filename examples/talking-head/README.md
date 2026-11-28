# Talking-head example

Uses a public-domain NASA video (astronaut Scott Kelly, 54 s). Fetch it, then build:

```bash
mkdir -p examples/talking-head/media
curl -L -A "claude-video-studio" -o /tmp/kelly.webm \
  "https://upload.wikimedia.org/wikipedia/commons/c/ce/Astronaut_Scott_Kelly_Speaks_Out_Against_Bullying.webm"
ffmpeg -i /tmp/kelly.webm -c:v libx264 -crf 18 -c:a aac examples/talking-head/media/talk.mp4
uv run studio demo talking-head
```

`script.json` here was drafted by `studio ingest` and then enriched (punch-ins, words behind the speaker, stamp, lower third).

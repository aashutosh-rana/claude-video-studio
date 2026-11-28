import argparse
import json
import os
import sys
from dataclasses import asdict
from datetime import date
from pathlib import Path

from . import styles
from .config import Settings
from .engines import EngineError
from .pipeline import Project, review_sheet, slugify


def _project(arg: str, settings: Settings) -> Project:
    path = Path(arg)
    if not path.exists():
        path = settings.projects_dir / arg
    if not (path / "project.json").exists():
        sys.exit(f"No project at {path}")
    return Project(path, settings, log=lambda m: print(m, file=sys.stderr))


def _print(data: dict) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False, default=str))


def cmd_new(args, settings: Settings) -> None:
    style = styles.load(args.style)
    slug = args.slug or f"{date.today():%Y%m%d}-{slugify(args.topic)}"
    root = settings.projects_dir / slug
    if (root / "project.json").exists():
        sys.exit(f"Project already exists: {root}")
    root.mkdir(parents=True, exist_ok=True)
    (root / "project.json").write_text(json.dumps({
        "topic": args.topic, "minutes": args.minutes, "audience": args.audience, "notes": args.notes,
        "style": style["name"], "format": args.format or style.get("format", "16:9"), "voice": args.voice,
        "host": args.host or style.get("host", "professor"), "music": args.music,
    }, indent=2))
    Project(root, settings)
    _print({"project": str(root), "style": style["name"], "style_guide": style.get("guide_path"),
            "next": "write script.json, then run `studio status`"})


def cmd_styles(args, settings: Settings) -> None:
    _print({"styles": styles.available()})


def cmd_status(args, settings: Settings) -> None:
    project = _project(args.project, settings)
    report, *_ = project.check()
    _print({**asdict(report), "ready_to_build": not report.blocked})


def cmd_build(args, settings: Settings) -> None:
    project = _project(args.project, settings)
    report, script, chunks, stills, assets = project.check()
    if report.blocked:
        _print({**asdict(report), "ready_to_build": False})
        sys.exit(2)
    music = args.music or project.meta.get("music")
    try:
        final = project.build(script, chunks, stills, assets, Path(music) if music else None)
    except EngineError as exc:
        sys.exit(str(exc))
    root = project.root
    _print({
        "video": str(final), "thumbnail": str(root / "thumbnail.jpg"), "description": str(root / "description.txt"),
        "captions": str(root / "captions.srt"), "metadata": str(root / "metadata.json"),
    })


def cmd_sheet(args, settings: Settings) -> None:
    project = _project(args.project, settings)
    report, script, _, stills, assets = project.check()
    items = [(f"asset:{k}", v) for k, v in assets.items()] + [(f"scene:{k}", v) for k, v in stills.items()]
    out = review_sheet(items, project.root / "review_sheet.jpg", settings.caption_font)
    _print({"sheet": str(out), "images": len(items), "ready_to_build": not report.blocked})


def cmd_ingest(args, settings: Settings) -> None:
    from . import ingest as ing

    project = _project(args.project, settings)
    script, _ = project.load_script()
    result = ing.ingest(project.root, args.video, project.vocabulary(script), project.meta.get("language", "auto"),
                        args.max_gap, not args.keep_fillers)
    draft = project.root / "script.json"
    if args.write_script or not draft.exists():
        draft.write_text(json.dumps({
            "title": "", "description": "", "tags": [],
            "sections": [{"heading": "Main", "scenes": result["scenes"]}],
        }, indent=2, ensure_ascii=False))
    _print({"scenes": len(result["scenes"]), "removed_fillers": result["removed_fillers"],
            "flagged_words": result["flagged"],
            "transcript": " ".join(w["text"] for w in result["words"]),
            "next": "review flagged_words; write corrections to transcript_fixes.json "
                    "([{\"index\": n, \"text\": \"right\"}] or [{\"find\": \"wrong words\", \"replace\": \"right\"}]), "
                    "rerun ingest with --write-script, then enrich script.json"})


def cmd_catalog(args, settings: Settings) -> None:
    from . import catalog

    if args.refresh:
        import subprocess

        from .engines import REMOTION

        subprocess.run(["node", str(REMOTION / "catalog.mjs"), str(catalog.CATALOG_JSON), str(catalog.CATALOG_JSON.parent / "gallery")],
                       cwd=REMOTION, check=True)
    if args.write:
        (catalog.CATALOG_JSON.parent / "CATALOG.md").write_text(catalog.markdown())
    data = catalog.load()
    if args.name:
        _print({args.name: data[args.name]})
    else:
        _print({k: {"category": v["category"], "use_as": v["use_as"], "description": v["description"]} for k, v in data.items()})


def cmd_doctor(args, settings: Settings) -> None:
    from . import doctor

    if args.fix:
        _print({"ran": doctor.fix(args.with_blender)})
    rows = doctor.checks()
    for r in rows:
        mark = "ok " if r["ok"] else ("MISSING" if r["required"] else "optional")
        print(f"[{mark:>8}] {r['check']:<24} {r['detail']}" + ("" if r["ok"] else f"\n           fix: {r['fix']}"))
    if any(not r["ok"] and r["required"] for r in rows):
        sys.exit(1)


def cmd_demo(args, settings: Settings) -> None:
    import shutil
    import subprocess

    from .doctor import EXAMPLES
    from .media import api_keys

    src = EXAMPLES / args.example
    if not src.exists():
        sys.exit(f"Unknown example. Available: {', '.join(p.name for p in EXAMPLES.iterdir() if p.is_dir())}")
    root = settings.projects_dir / f"demo-{args.example}"
    if not root.exists():
        shutil.copytree(src, root)
    project = Project(root, settings, log=lambda m: print(m, file=sys.stderr))
    report, *_ = project.check()
    if report.missing_voice and not api_keys():
        if shutil.which("say"):
            print("No Gemini API key: using your Mac's built-in voice as a placeholder narrator.", file=sys.stderr)
            voices = ["Samantha", "Daniel", "Karen", "Fred", "Moira", "Rishi", "Tessa", "Ralph"]
            speakers: dict[str, str] = {}
            for job in sorted([*(root / "voice_jobs").glob("chunk_*.txt"), *(root / "voice_jobs").glob("line_*.txt")]):
                cmd = ["say", "-r", "170", "-o", str(root / "voice_inbox" / f"{job.stem}.aiff"), "-f", str(job)]
                if job.stem.startswith("line_"):
                    who = job.stem.split("-")[1]
                    speakers.setdefault(who, voices[len(speakers) % len(voices)])
                    if subprocess.run(["say", "-v", speakers[who], "-o", "/dev/null", "x"], capture_output=True).returncode == 0:
                        cmd[1:1] = ["-v", speakers[who]]
                subprocess.run(cmd, check=True)
        else:
            sys.exit(f"Voice needed: generate the files listed in {root / 'voice_jobs'} and rerun `studio demo {args.example}`.")
    args.project, args.music = str(root), None
    cmd_build(args, settings)


def cmd_character(args, settings: Settings) -> None:
    from . import characters as ch
    from .dialogue import available_sets
    from .host import ASSETS, EXPRESSIONS, Rig

    out_dir = (_project(args.project, settings).root / "characters") if args.project else ASSETS
    if args.action == "list":
        found = sorted({p.stem for d in ([out_dir, ASSETS] if args.project else [ASSETS]) if d.exists() for p in d.glob("*.svg")})
        _print({"characters": found, "sets": available_sets(), "hair": ch.HAIRS, "outfits": ch.OUTFITS, "skins": list(ch.SKINS)})
        return
    if not args.name:
        sys.exit("give a character name")
    if args.action == "new":
        path = ch.build(args.name, args.skin, args.hair, args.hair_color, args.facial, args.glasses, args.outfit,
                        args.outfit_color, args.accent, args.bindi, args.earrings, args.lipstick, args.cap_color, out_dir)
        args.action = "preview"
        print(f"created {path}", file=sys.stderr)
    if args.action == "preview":
        from PIL import Image

        rig = Rig(args.name, 360, [out_dir])
        cells = [rig.frame(pose, *(EXPRESSIONS[e][:2]), m, 0, 0, 0) for pose, e, m in
                 (("rest", "neutral", "X"), ("explain", "smile", "C"), ("point", "shocked", "E"), ("wave", "angry", "frown"),
                  ("thinking", "thinking", "X"), ("rest", "sad", "frown"))]
        w, h = cells[0].size
        sheet = Image.new("RGBA", (w * len(cells), h), (40, 46, 60, 255))
        for i, c in enumerate(cells):
            sheet.alpha_composite(c, (i * w, 0))
        out = out_dir / f"{args.name}.preview.jpg"
        sheet.convert("RGB").save(out)
        _print({"character": args.name, "preview": str(out)})


def cmd_short(args, settings: Settings) -> None:
    project = _project(args.project, settings)
    _print({"short": str(project.short(args.start, args.end, args.title))})


def cmd_thumbnail(args, settings: Settings) -> None:
    project = _project(args.project, settings)
    report, script, _, stills, assets = project.check()
    if script is None:
        _print(asdict(report))
        sys.exit(2)
    project.thumbnail(script, stills, assets)
    _print({"thumbnail": str(project.root / "thumbnail.jpg")})


def _ensure_text_shaping() -> None:
    if sys.platform != "darwin":
        return
    if os.environ.get("YVM_SHAPING"):
        from PIL import features

        features.check("raqm")
        os.environ.pop("DYLD_LIBRARY_PATH", None)
        return
    from PIL import features

    lib = Path("/opt/homebrew/lib/libraqm.dylib")
    if not features.check("raqm") and lib.exists():
        env = dict(os.environ, YVM_SHAPING="1", DYLD_LIBRARY_PATH=f"{lib.parent}:{os.environ.get('DYLD_LIBRARY_PATH', '')}")
        os.execve(sys.executable, [sys.executable, "-m", "claude_video_studio.cli", *sys.argv[1:]], env)


def main() -> None:
    _ensure_text_shaping()
    settings = Settings()
    parser = argparse.ArgumentParser(prog="studio", description="Claude Video Studio: describe a video, get the video")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("new", help="create a project folder")
    p.add_argument("topic")
    p.add_argument("--style", default="documentary", help="style preset from styles/ (see `studio styles`)")
    p.add_argument("--format", default=None, choices=["16:9", "9:16", "1:1", "4:5"], help="frame format (default: style's)")
    p.add_argument("--minutes", type=int, default=20)
    p.add_argument("--voice", default="ai", choices=["ai", "own", "none", "footage"],
                   help="ai = AI Studio voice, own = you record it, none = music only, footage = your video's own audio")
    p.add_argument("--audience", default="curious general audience")
    p.add_argument("--notes", default="")
    p.add_argument("--music", default=None, help="optional music file to loop instead of generated mood music")
    p.add_argument("--slug", default=None)
    p.add_argument("--host", default=None, help="host character in assets/characters, or 'none' (default: style's host)")
    p.set_defaults(fn=cmd_new)

    p = sub.add_parser("styles", help="list available style presets")
    p.set_defaults(fn=cmd_styles)

    p = sub.add_parser("status", help="fetch photos/assets, rasterize SVGs, import voice files, report what is missing")
    p.add_argument("project")
    p.set_defaults(fn=cmd_status)

    p = sub.add_parser("build", help="render the final video once nothing is missing")
    p.add_argument("project")
    p.add_argument("--music", default=None)
    p.set_defaults(fn=cmd_build)

    p = sub.add_parser("sheet", help="contact sheet of every fetched image/asset for visual review")
    p.add_argument("project")
    p.set_defaults(fn=cmd_sheet)

    p = sub.add_parser("ingest", help="transcribe your own footage, flag unsure words, and draft scenes from it")
    p.add_argument("project")
    p.add_argument("video", help="path inside the project, e.g. media/talk.mp4")
    p.add_argument("--max-gap", type=float, default=0.6, help="pauses longer than this (s) are cut")
    p.add_argument("--keep-fillers", action="store_true")
    p.add_argument("--write-script", action="store_true", help="overwrite script.json with the fresh draft")
    p.set_defaults(fn=cmd_ingest)

    p = sub.add_parser("doctor", help="check (and with --fix, install) everything the studio needs")
    p.add_argument("--fix", action="store_true")
    p.add_argument("--with-blender", action="store_true")
    p.set_defaults(fn=cmd_doctor)

    p = sub.add_parser("demo", help="build a bundled example end to end")
    p.add_argument("example", nargs="?", default="halifax-showcase")
    p.set_defaults(fn=cmd_demo)

    p = sub.add_parser("catalog", help="list every motion component (or one, with example props)")
    p.add_argument("name", nargs="?")
    p.add_argument("--refresh", action="store_true", help="re-read components from Remotion and re-render the gallery")
    p.add_argument("--write", action="store_true", help="write docs/CATALOG.md")
    p.set_defaults(fn=cmd_catalog)

    p = sub.add_parser("character", help="create, preview or list cast characters for dialogue scenes")
    p.add_argument("action", choices=["new", "preview", "list"])
    p.add_argument("name", nargs="?")
    p.add_argument("--project", default=None, help="save into this project's characters/ (default: shared library)")
    p.add_argument("--skin", default="medium", help="light | medium | tan | brown | dark | #hex")
    p.add_argument("--hair", default="short", help="bald | short | buzz | long | bun | curly | cap | ponytail")
    p.add_argument("--hair-color", default="#2b1d14")
    p.add_argument("--facial", default="none", help="none | beard | mustache | stubble")
    p.add_argument("--glasses", default="none", help="none | round | square")
    p.add_argument("--outfit", default="tshirt", help="tshirt | shirt | jacket | kurta | hoodie | saree")
    p.add_argument("--outfit-color", default="#2563eb")
    p.add_argument("--accent", default="#f59e0b")
    p.add_argument("--cap-color", default="#dc2626")
    p.add_argument("--bindi", action="store_true")
    p.add_argument("--earrings", action="store_true")
    p.add_argument("--lipstick", action="store_true")
    p.set_defaults(fn=cmd_character)

    p = sub.add_parser("short", help="cut a vertical Short from the built video between two scene ids")
    p.add_argument("project")
    p.add_argument("start")
    p.add_argument("end")
    p.add_argument("--title", default=None)
    p.set_defaults(fn=cmd_short)

    p = sub.add_parser("thumbnail", help="re-render only the thumbnail")
    p.add_argument("project")
    p.set_defaults(fn=cmd_thumbnail)

    args = parser.parse_args()
    args.fn(args, settings)


if __name__ == "__main__":
    main()

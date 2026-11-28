import json
from pathlib import Path

from .engines import ROOT

CATALOG_JSON = ROOT / "docs" / "catalog.json"

INFO: dict[str, tuple[str, str]] = {
    "KineticText": ("Text", "Big words slam in line by line; emphasis words in the accent colour."),
    "StatCounter": ("Data", "A number counts up with a label and optional icon."),
    "QuoteCard": ("Text", "A quote fades in word by word with attribution."),
    "ChapterCard": ("Text", "Full-screen chapter number and title."),
    "LessonPlaque": ("Signature", "Engraved brass plaque with the rule or lesson learned."),
    "MapScene": ("Maps", "Natural Earth map: zoom between views, routes with moving markers, pins, ripple rings, highlighted countries."),
    "GlobeZoom": ("Maps", "Spinning globe that zooms down to a place."),
    "Headline": ("Paper", "Period newspaper front page with your headline."),
    "DocumentReveal": ("Paper", "Typewritten document with highlighted lines and a stamp."),
    "WarningLedger": ("Signature", "Ledger of warnings, each stamped IGNORED (or your status)."),
    "CaseFile": ("Signature", "Cork evidence board with pinned photos and red string."),
    "VerdictCard": ("Signature", "End-of-video scorecard with rows and a score meter."),
    "BarChart": ("Data", "Horizontal bars that grow, with a highlighted bar."),
    "LineChart": ("Data", "Line that draws itself, with annotations."),
    "PieChart": ("Data", "Pie that sweeps open with a legend."),
    "Timeline": ("Data", "Events pop onto a timeline while the camera pans."),
    "ProcessFlow": ("Diagrams", "Numbered steps with arrows; optional failing step."),
    "DrawSVG": ("Diagrams", "Any SVG you write draws itself stroke by stroke."),
    "ChalkBoard": ("Diagrams", "Any SVG drawn in chalk on a blackboard with a handwritten title."),
    "ForceDiagram": ("Diagrams", "Engineering truss: tension/compression colours, loads, supports, a member that fails."),
    "BlueprintReveal": ("Signature", "Photo dissolves into a blueprint; annotations, stress path and crack."),
    "PhotoAnnotate": ("Photo", "Photo with circles, boxes and arrows drawn on, optional zoom."),
    "SplitCompare": ("Compare", "Two panels side by side with VS badge; optional divergence label."),
    "LastNormalMoment": ("Signature", "Photo freezes with a time stamp and 'time left'."),
    "Parallax": ("Photo", "2.5D move: subject cut out (Mac Vision) floats over the background."),
    "BlastWave": ("Physics", "Sedov-Taylor blast wave with live HUD (time, radius, speed)."),
    "FloodFront": ("Physics", "Dam-break flood front along a path with live HUD."),
    "ScaleIt": ("Compare", "Size comparison against landmarks (Eiffel Tower, Burj Khalifa...)."),
    "Receipt": ("Signature", "A receipt prints out line by line with a total."),
    "TierList": ("Compare", "S-to-D tier list; one item flies into its tier."),
    "Messages": ("Social", "Chat bubbles or period telegram strips arriving one by one."),
    "BeforeAfter": ("Compare", "Before/after slider over two images."),
    "SelectResize": ("Text", "A selection box grabs a number and a cursor drags it bigger."),
    "DotReveal": ("Photo", "Image builds out of glowing dots, then snaps into focus."),
    "Tunnel": ("Transition", "Rabbit-hole: the image recedes into nested frames."),
    "MagazineCover": ("Photo", "Magazine cover with masthead behind the subject."),
    "HeadlineMontage": ("Paper", "Rapid cuts between front pages with a highlighted word."),
    "Checklist": ("Text", "Task list that ticks off item by item."),
    "GlassStat": ("Data", "Frosted-glass card with a counting number and sparkline."),
    "HighlightText": ("Text", "Paper quote with a highlighter sweeping the key phrase."),
    "KeyPhrase": ("Text", "Big phrase; [bracketed] words get a selection box."),
    "PaperNote": ("Paper", "Cutting mat, paper drops in, red-pen circle and ticks, sticky note, label."),
    "Quiz": ("Interactive", "Question with options; the right answer lights up."),
    "Versus": ("Compare", "Two cards with ≠ / vs / → badge (stacks vertically in 9:16)."),
    "ScoreRing": ("Data", "Circular score ring that fills, coloured by value."),
    "Leaderboard": ("Data", "Ranked rows that re-sort as values change."),
    "StatRoll": ("Data", "Slot-machine digit roll to a number."),
    "BigEmoji": ("Text", "Huge wobbling emoji with a line of text."),
    "PhoneMock": ("Product", "Phone frame showing your screenshot, optional scroll."),
    "LogoReveal": ("Product", "Your logo pops in with ring and shine, name and tagline."),
    "BrandOutro": ("Product", "Logo, name, tagline, pulsing call-to-action button and URL."),
    "FailureClock": ("Overlay", "Countdown or clock in the corner (T-minus)."),
    "LowerThird": ("Overlay", "Name and role bar, optional portrait."),
    "LocationStamp": ("Overlay", "Typewriter date and place stamp."),
    "ChapterTitle": ("Overlay", "Chapter banner at the top (added automatically by styles)."),
    "FactPop": ("Overlay", "Fact card with source in the corner."),
    "BackdropWord": ("Overlay", "Giant word; use layer 'behind' to put it behind the host or person."),
    "HugeStrike": ("Overlay", "Huge serif word that gets crossed out."),
    "CrayonWrite": ("Overlay", "Marker/crayon handwriting with underline."),
    "LedSign": ("Overlay", "Lights dim and a glowing LED dot sign types out."),
    "FlipClock": ("Overlay", "Flip-clock countdown (3, 2, 1 or any values)."),
    "TapeLabel": ("Overlay", "Strip of yellow tape with your line slaps on."),
    "Stamp": ("Overlay", "Big rubber stamp slams down with a shake."),
    "FilmFinish": ("Overlay", "Film grain, vignette and a drifting light leak."),
    "TrailerTitle": ("Overlay", "Trailer-style title: blurs and slams into focus."),
    "Thumbnail": ("Packaging", "1280x720 thumbnail: photo, big text, host reaction, arrows, badge."),
}

OVERLAYS = {k for k, (cat, _) in INFO.items() if cat == "Overlay"}


def load() -> dict:
    data = json.loads(CATALOG_JSON.read_text()) if CATALOG_JSON.exists() else {}
    out = {}
    for name, (category, description) in INFO.items():
        out[name] = {"category": category, "description": description, "use_as": "overlay" if name in OVERLAYS else "scene",
                     "example": data.get(name, {}).get("example", {})}
    return out


def markdown() -> str:
    cat = load()
    lines = ["# Component catalogue", "",
             "Every motion component you can use in `script.json`. Scenes go in `\"visual\": {\"kind\": \"motion\", \"component\": NAME, \"props\": {...}}`.",
             "Overlays go in a scene's `\"overlays\": [{\"component\": NAME, \"props\": {...}, \"layer\": \"front|behind\", \"at_word\": \"...\"}]`.",
             "Any prop value `\"asset:NAME\"` is replaced by the project asset of that name. Generated by `studio catalog --write`.", ""]
    for category in sorted({v["category"] for v in cat.values()}):
        lines += [f"## {category}", ""]
        for name, v in cat.items():
            if v["category"] != category:
                continue
            lines += [f"### {name} ({v['use_as']})", "", v["description"], "",
                      f"![{name}](gallery/{name}.jpg)", "", "```json", json.dumps(v["example"], indent=2, ensure_ascii=False), "```", ""]
    return "\n".join(lines)

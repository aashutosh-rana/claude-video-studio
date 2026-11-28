import re
from pathlib import Path

from .engines import ROOT

LIBRARY = ROOT / "assets" / "characters"
TEMPLATE = LIBRARY / "professor.svg"

SKINS = {
    "light": ("#f6d7c3", "#e8b99a", "#c28e6e"),
    "medium": ("#f0c39a", "#dca37a", "#b07d56"),
    "tan": ("#d9a37a", "#c48a60", "#94643f"),
    "brown": ("#b9805a", "#a06a46", "#73472b"),
    "dark": ("#8a5a3c", "#734a30", "#4e311f"),
}
HAIRS = ("bald", "short", "buzz", "long", "bun", "curly", "cap", "ponytail")
OUTFITS = ("tshirt", "shirt", "jacket", "kurta", "hoodie", "saree")
COPY = ("mouth_X", "mouth_A", "mouth_B", "mouth_C", "mouth_D", "mouth_E", "mouth_F", "mouth_G", "mouth_H", "mouth_smile",
        "mouth_frown", "eyes_open", "eyes_half", "eyes_closed", "eyes_wide", "eyes_happy", "eyes_up", "eyes_sad")


def _shade(hex_color: str, amount: int) -> str:
    n = int(hex_color.lstrip("#"), 16)
    c = lambda v: max(0, min(255, v + amount))  # noqa: E731
    return "#{:02x}{:02x}{:02x}".format(c((n >> 16) & 255), c((n >> 8) & 255), c(n & 255))


def _groups(svg: str) -> dict[str, str]:
    return {gid: body for gid, body in re.findall(r'<g id="([a-zA-Z_]+)">(.*?)</g>\n', svg, re.S)}


SHOULDERS = "M150,1000 C150,790 230,700 375,660 L450,720 L525,660 C670,700 750,790 750,1000 Z"


def _torso(outfit: str, color: str, accent: str, skin: tuple[str, str, str]) -> str:
    dark, light = _shade(color, -40), _shade(color, 40)
    neck = f'<rect x="395" y="560" width="110" height="120" rx="20" fill="{skin[1]}"/>'
    base = f'<path d="{SHOULDERS}" fill="{color}" stroke="{dark}" stroke-width="5"/>'
    if outfit == "tshirt":
        return neck + base + f'<path d="M392,662 Q450,730 508,662" fill="{skin[1]}" stroke="{dark}" stroke-width="5"/>' \
            f'<path d="M215,830 C230,900 235,950 240,1000 M685,830 C670,900 665,950 660,1000" stroke="{dark}" stroke-width="4" fill="none"/>'
    if outfit == "shirt":
        return neck + base + f'<path d="M380,660 L450,740 L520,660 L500,650 L450,700 L400,650 Z" fill="{skin[1]}"/>' \
            f'<path d="M380,660 L420,640 L450,705 L405,735 Z M520,660 L480,640 L450,705 L495,735 Z" fill="{light}" stroke="{dark}" stroke-width="4"/>' \
            f'<path d="M450,740 L450,1000" stroke="{dark}" stroke-width="4"/>' + "".join(
                f'<circle cx="460" cy="{y}" r="7" fill="{dark}"/>' for y in (790, 860, 930))
    if outfit == "jacket":
        return neck + base + f'<path d="M375,660 L450,790 L525,660 L490,650 L450,700 L410,650 Z" fill="#f4f1ea"/>' \
            f'<path d="M375,660 L330,700 L410,850 L450,790 Z M525,660 L570,700 L490,850 L450,790 Z" fill="{dark}" stroke="{_shade(color, -70)}" stroke-width="4"/>' \
            f'<path d="M438,710 L462,710 L470,800 L450,830 L430,800 Z" fill="{accent}"/>'
    if outfit == "kurta":
        return neck + base + f'<path d="M405,660 Q450,690 495,660 L495,640 Q450,668 405,640 Z" fill="{dark}"/>' \
            f'<path d="M450,670 L450,860" stroke="{accent}" stroke-width="10"/>' + "".join(
                f'<circle cx="450" cy="{y}" r="7" fill="{_shade(accent, -60)}"/>' for y in (700, 750, 800)) \
            + f'<path d="M180,980 L720,980" stroke="{accent}" stroke-width="12" opacity="0.6"/>'
    if outfit == "hoodie":
        return neck + f'<path d="M330,690 C330,600 570,600 570,690 L540,700 C520,650 380,650 360,700 Z" fill="{dark}"/>' + base \
            + f'<path d="M395,680 Q450,720 505,680" fill="none" stroke="{dark}" stroke-width="10"/>' \
            f'<path d="M425,700 L420,800 M475,700 L480,800" stroke="{light}" stroke-width="6" stroke-linecap="round"/>' \
            f'<path d="M330,880 L570,880 L550,960 L350,960 Z" fill="none" stroke="{dark}" stroke-width="5"/>'
    if outfit == "saree":
        return neck + base + f'<path d="M392,662 Q450,720 508,662" fill="{skin[1]}" stroke="{dark}" stroke-width="5"/>' \
            f'<path d="M300,700 C380,690 420,720 470,780 L650,1000 L560,1000 L400,800 C370,760 330,740 290,735 Z" fill="{accent}" stroke="{_shade(accent, -50)}" stroke-width="4"/>' \
            f'<path d="M300,712 C380,702 420,732 470,792 L640,1000" fill="none" stroke="#f5c542" stroke-width="8"/>'
    raise ValueError(f"outfit must be one of {OUTFITS}")


def _hand(x: float, y: float, skin: tuple[str, str, str], kind: str = "open") -> str:
    fill, stroke = skin[0], skin[2]
    if kind == "point":
        return f'<path d="M{x - 22},{y + 10} C{x - 30},{y - 10} {x - 20},{y - 28} {x},{y - 26} L{x + 48},{y - 52} C{x + 58},{y - 56} {x + 64},{y - 44} {x + 56},{y - 36} L{x + 22},{y - 12} C{x + 30},{y} {x + 22},{y + 26} {x},{y + 26} C{x - 10},{y + 26} {x - 18},{y + 20} {x - 22},{y + 10} Z" fill="{fill}" stroke="{stroke}" stroke-width="4"/>'
    return f'<path d="M{x - 40},{y + 30} C{x - 52},{y + 8} {x - 54},{y - 20} {x - 42},{y - 32} C{x - 34},{y - 40} {x - 26},{y - 30} {x - 24},{y - 18} C{x - 26},{y - 52} {x - 20},{y - 70} {x - 8},{y - 70} C{x + 4},{y - 70} {x + 6},{y - 54} {x + 6},{y - 30} C{x + 8},{y - 60} {x + 16},{y - 74} {x + 28},{y - 70} C{x + 38},{y - 66} {x + 36},{y - 46} {x + 32},{y - 22} C{x + 40},{y - 40} {x + 52},{y - 44} {x + 58},{y - 36} C{x + 66},{y - 26} {x + 54},{y} {x + 40},{y + 20} C{x + 24},{y + 40} {x - 20},{y + 46} {x - 40},{y + 30} Z" fill="{fill}" stroke="{stroke}" stroke-width="4"/>'


def _arm(path: str, color: str) -> str:
    return f'<path d="{path}" fill="{color}" stroke="{_shade(color, -40)}" stroke-width="5"/>'


def _bodies(outfit: str, color: str, accent: str, skin: tuple[str, str, str]) -> dict[str, str]:
    t = _torso(outfit, color, accent, skin)
    return {
        "body_rest": t,
        "body_explain": t + _arm("M640,1000 C650,930 640,880 600,825 L655,790 C700,850 725,930 725,1000 Z", color) + _hand(640, 790, skin),
        "body_point": t + _arm("M660,740 C720,730 770,680 800,620 L760,595 C740,640 700,680 640,700 Z", color) + _hand(790, 600, skin, "point"),
        "body_wave": t + _arm("M650,760 C700,720 745,640 760,560 L705,545 C695,620 660,690 620,720 Z", color) + _hand(735, 525, skin),
        "body_thinking": t + _arm("M700,1000 C700,900 640,820 560,740 L505,780 C580,850 620,920 625,1000 Z", color),
        "front_thinking": _hand(530, 720, skin),
    }


def _hair(style: str, color: str, cap_color: str = "#dc2626") -> tuple[str, str]:
    dark = _shade(color, -30)
    st = f'fill="{color}" stroke="{dark}" stroke-width="4"'
    if style == "bald":
        return "", ""
    if style == "buzz":
        return "", f'<path d="M305,330 C310,230 380,212 450,212 C520,212 590,230 595,330 C570,280 520,262 450,262 C380,262 330,280 305,330 Z" {st} opacity="0.85"/>'
    if style == "short":
        return "", f'<path d="M298,360 C285,240 360,195 450,198 C545,195 615,240 602,360 C590,320 575,300 560,292 C540,312 470,300 430,272 C400,300 340,300 320,300 C308,320 302,340 298,360 Z" {st}/>'
    if style == "curly":
        bumps = "".join(f'<circle cx="{450 + 150 * __import__("math").cos(a / 10)}" cy="{350 - 160 * abs(__import__("math").sin(a / 10))}" r="44" {st}/>'
                        for a in range(-14, 46, 6))
        return "", bumps
    if style == "cap":
        cd = _shade(cap_color, -40)
        return "", f'<path d="M296,330 C300,220 380,190 450,190 C520,190 600,220 604,330 Z" fill="{cap_color}" stroke="{cd}" stroke-width="4"/>' \
            f'<path d="M300,325 L640,325 C660,330 660,350 640,352 L300,352 Z" fill="{cd}"/>' \
            f'<circle cx="450" cy="196" r="10" fill="{cd}"/>'
    back = {
        "long": f'<path d="M290,360 C270,250 340,190 450,190 C560,190 630,250 610,360 L640,720 C600,760 520,740 500,700 L400,700 C380,740 300,760 260,720 Z" {st}/>',
        "bun": f'<circle cx="450" cy="190" r="62" {st}/>',
        "ponytail": f'<path d="M560,250 C660,260 690,380 650,520 C640,560 610,560 615,520 C640,420 620,320 560,300 Z" {st}/>',
    }[style]
    front = f'<path d="M298,380 C280,250 360,200 450,200 C540,200 620,250 602,380 C590,330 560,290 520,280 C490,320 420,318 380,280 C340,290 310,330 298,380 Z" {st}/>'
    return back, front


def _facial(kind: str, color: str) -> tuple[str, str]:
    dark = _shade(color, -30)
    beard = (f'<path d="M305,405 C300,520 350,640 450,652 C550,640 600,520 595,405 C585,460 560,485 530,488 C505,478 480,474 450,474 '
             f'C420,474 395,478 370,488 C340,485 315,460 305,405 Z" fill="{color}" stroke="{dark}" stroke-width="5"/>')
    mustache = (f'<path d="M370,522 C380,488 420,482 450,497 C480,482 520,488 530,522 C510,506 485,508 465,512 C458,508 442,508 435,512 '
                f'C415,508 390,506 370,522 Z" fill="{color}" stroke="{dark}" stroke-width="4"/>')
    if kind == "beard":
        return beard, mustache
    if kind == "stubble":
        return beard.replace(f'fill="{color}"', f'fill="{color}" fill-opacity="0.35"').replace('stroke-width="5"', 'stroke-width="0"'), ""
    if kind == "mustache":
        return "", mustache
    return "", ""


def build(name: str, skin: str = "medium", hair: str = "short", hair_color: str = "#2b1d14", facial: str = "none",
          glasses: str = "none", outfit: str = "tshirt", outfit_color: str = "#2563eb", accent: str = "#f59e0b",
          bindi: bool = False, earrings: bool = False, lipstick: bool = False, cap_color: str = "#dc2626",
          out_dir: Path | None = None) -> Path:
    if hair not in HAIRS:
        raise ValueError(f"hair must be one of {HAIRS}")
    tones = SKINS.get(skin) or (skin, _shade(skin, -20), _shade(skin, -60))
    tpl = _groups(TEMPLATE.read_text())
    groups: dict[str, str] = {}
    groups.update(_bodies(outfit, outfit_color, accent, tones))
    hair_back, hair_front = _hair(hair, hair_color, cap_color)
    beard, mustache = _facial(facial, hair_color if hair != "bald" else "#9a9a9a")
    ears = "".join(f'<ellipse cx="{x}" cy="410" rx="30" ry="46" fill="{tones[1]}" stroke="{tones[2]}" stroke-width="4"/>' for x in (302, 598))
    if earrings:
        ears += "".join(f'<circle cx="{x}" cy="462" r="10" fill="#f5c542" stroke="#b8860b" stroke-width="3"/>' for x in (300, 600))
    groups["head_base"] = (
        hair_back + ears
        + f'<ellipse cx="450" cy="390" rx="150" ry="172" fill="url(#skin)" stroke="{tones[2]}" stroke-width="5"/>'
        + f'<circle cx="372" cy="452" r="22" fill="#e88a7a" opacity="0.3"/><circle cx="528" cy="452" r="22" fill="#e88a7a" opacity="0.3"/>'
        + beard
    )
    groups["face"] = (
        f'<ellipse cx="450" cy="452" rx="22" ry="20" fill="{tones[1]}" stroke="{tones[2]}" stroke-width="4"/>'
        + (f'<circle cx="450" cy="318" r="7" fill="#c1121f"/>' if bindi else "")
        + mustache
    )
    for gid in COPY:
        body = tpl[gid].replace("#eab892", tones[1])
        if lipstick and gid.startswith("mouth"):
            body = body.replace("#6b2e24", "#b4233c")
        groups[gid] = body
    open_eyes = tpl["eyes_open"]
    groups["eyes_left"] = re.sub(r'<circle cx="(\d+)" cy="391" r="10"', lambda m: f'<circle cx="{int(m.group(1)) - 9}" cy="391" r="10"', open_eyes)
    groups["eyes_right"] = re.sub(r'<circle cx="(\d+)" cy="391" r="10"', lambda m: f'<circle cx="{int(m.group(1)) + 6}" cy="391" r="10"', open_eyes)
    brow_fill, brow_stroke = (hair_color, _shade(hair_color, -30)) if hair != "bald" else ("#8a8a8a", "#666")
    for gid in ("brows_normal", "brows_raised", "brows_sad", "brows_skeptical"):
        groups[gid] = tpl[gid].replace("#dcdcdc", brow_fill).replace("#a9a9a9", brow_stroke)
    groups["brows_angry"] = (
        f'<path d="M362,326 C380,330 405,340 428,352 C420,358 400,350 382,346 C372,342 364,336 362,326 Z" fill="{brow_fill}" stroke="{brow_stroke}" stroke-width="4"/>'
        f'<path d="M538,326 C520,330 495,340 472,352 C480,358 500,350 518,346 C528,342 536,336 538,326 Z" fill="{brow_fill}" stroke="{brow_stroke}" stroke-width="4"/>'
    )
    if glasses == "round":
        groups["glasses"] = tpl["glasses"]
    elif glasses == "square":
        groups["glasses"] = (
            '<rect x="350" y="356" width="90" height="68" rx="12" fill="#dff1ff" fill-opacity="0.12" stroke="#1f1f1f" stroke-width="7"/>'
            '<rect x="460" y="356" width="90" height="68" rx="12" fill="#dff1ff" fill-opacity="0.12" stroke="#1f1f1f" stroke-width="7"/>'
            '<path d="M440,384 L460,384 M350,378 L306,372 M550,378 L594,372" stroke="#1f1f1f" stroke-width="6"/>'
        )
    else:
        groups["glasses"] = ""
    if hair_front:
        groups["hair_front"] = hair_front
    defs = (
        f'<defs><radialGradient id="skin" cx="45%" cy="38%" r="65%"><stop offset="0%" stop-color="{tones[0]}"/>'
        f'<stop offset="100%" stop-color="{tones[1]}"/></radialGradient></defs>'
    )
    body = "\n".join(f'  <g id="{gid}">{content}</g>' for gid, content in groups.items())
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="900" height="1000" viewBox="0 0 900 1000">\n  {defs}\n{body}\n</svg>\n'
    out_dir = out_dir or LIBRARY
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}.svg"
    path.write_text(svg)
    return path

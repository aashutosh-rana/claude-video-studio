LOOKS = {
    "none": "",
    "archive": (
        "colorchannelmixer=.393:.769:.189:0:.349:.686:.168:0:.272:.534:.131,"
        "eq=contrast=1.12:brightness='0.015*sin(2*PI*t*9)':eval=frame,"
        "noise=alls=22:allf=t+u,vignette=PI/4"
    ),
    "kodachrome": "curves=preset=vintage,eq=saturation=1.18:contrast=1.06,noise=alls=7:allf=t",
    "cold": "colorbalance=rs=-0.08:bs=0.15:rm=-0.05:bm=0.08:bh=0.05,eq=saturation=0.78:contrast=1.08",
    "alert": "colorbalance=rs=0.25:rm=0.12:bs=-0.1:bm=-0.06,eq=saturation=1.2:contrast=1.15,vignette=PI/4",
    "blueprint": "hue=s=0,eq=contrast=1.5:brightness=0.05,colorchannelmixer=rr=0.25:gg=0.6:bb=1.0",
    "noir": "hue=s=0,eq=contrast=1.35,vignette=PI/3.5,noise=alls=10:allf=t",
}

_BLUEPRINT_WIPE = (
    "if(lt(X,W*P),B,if(lt(X,W*P+36),if(eq(PLANE,0),190,if(eq(PLANE,1),170,70)),A))"
)
_PAGE = "if(lt(X+Y,(W+H)*P),B,if(lt(X+Y,(W+H)*P+80),if(eq(PLANE,0),A*0.45,128+(A-128)*0.45),A))"
_BURN = (
    "if(eq(PLANE,0),A*(1-P)+B*P+190*sin(PI*P),"
    "if(eq(PLANE,2),A*(1-P)+B*P+45*sin(PI*P),A*(1-P)+B*P-30*sin(PI*P)))"
)

TRANSITIONS: dict[str, tuple[str, str | None, float]] = {
    "cut": ("fade", None, 1 / 30),
    "fade": ("fade", None, 0.6),
    "whip": ("hblur", None, 0.35),
    "zoom": ("zoomin", None, 0.5),
    "flash": ("fadewhite", None, 0.45),
    "black": ("fadeblack", None, 0.8),
    "glitch": ("pixelize", None, 0.4),
    "slide": ("slideleft", None, 0.45),
    "circle": ("circleopen", None, 0.6),
    "burn": ("custom", _BURN, 0.7),
    "blueprint": ("custom", _BLUEPRINT_WIPE, 0.7),
    "page": ("custom", _PAGE, 0.7),
}

TRANSITION_SFX = {"whip": "whoosh", "zoom": "whoosh", "slide": "whoosh", "flash": "flash", "glitch": "glitch", "burn": "flash"}


def look_filter(name: str | None) -> str:
    return LOOKS.get(name or "none", "")


def transition(name: str | None) -> tuple[str, str | None, float]:
    return TRANSITIONS.get(name or "cut", TRANSITIONS["cut"])

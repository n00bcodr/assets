#!/usr/bin/env python3
"""Builds the Skynet icons (solid tile favicons, line banners) and traces the original lettering.

    pip install fonttools skia-pathops resvg_py pillow potracer numpy
    python source/build.py

Colours are in COLORS. To add an icon: add its colour, a solid shape in solids() and a line
version in LINES. Every SVG is plain paths. The fonts (Outfit, Oxanium, both OFL) are fetched
once into ~/.cache/skynet-assets and only used to outline the lettering.
"""
import io, os, re, shutil, urllib.request
import pathops
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INK, WHITE, TILE = "#14171c", "#ffffff", "#14171c"

COLORS = dict(
    skynet="#c3ccd8", media="#ff4b3a", auth="#2e7dff", home="#ffb000", uptime="#1fc16b",
    photos="#00b8c4", tv="#ff7a1a", health="#f43f5e", tools="#93a1b3", link="#a6d930")

# ---------- geometry (64 grid) ----------
def P(d):
    p = pathops.Path(); parse_path(d, p.getPen()); return p
def stroke(d, w, src=None):
    p = src or P(d)
    p = pathops.Path(p); p.stroke(w, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
    p.convertConicsToQuads(); p.simplify(fix_winding=True); return p
def rrd(x, y, w, h, r):
    return (f"M{x+r} {y}H{x+w-r}A{r} {r} 0 0 1 {x+w} {y+r}V{y+h-r}A{r} {r} 0 0 1 {x+w-r} {y+h}"
            f"H{x+r}A{r} {r} 0 0 1 {x} {y+h-r}V{y+r}A{r} {r} 0 0 1 {x+r} {y}Z")
def rr(*a): return P(rrd(*a))
def cd(x, y, r): return f"M{x-r} {y}A{r} {r} 0 1 1 {x+r} {y}A{r} {r} 0 1 1 {x-r} {y}Z"
def circ(*a): return P(cd(*a))
def op(a, b, o): return pathops.op(a, b, o, fix_winding=True)
def U(*ps):
    r = pathops.Path()
    for p in ps: r = op(r, p, pathops.PathOp.UNION)
    return r
def D(a, *bs):
    for b in bs: a = op(a, b, pathops.PathOp.DIFFERENCE)
    return a
def soft(d, r): return U(P(d), stroke(d, r))          # filled shape with rounded corners
def T(p, a=1, b=0, c=0, d=1, e=0, f=0):
    q = pathops.Path(); p.draw(TransformPen(q.getPen(), (a, b, c, d, e, f))); return q
def svgd(p):
    pen = SVGPathPen(None, ntos=lambda v: re.sub(r"\.?0+$", "", f"{v:.2f}") if "." in f"{v:.2f}" else str(v))
    p.draw(pen); return pen.getCommands()

# ---------- lettering ----------
FONTS = {
    "b": ("outfit/Outfit%5Bwght%5D.ttf", {"wght": 700}),
    "c": ("oxanium/Oxanium%5Bwght%5D.ttf", {"wght": 500}),
}
_f = {}
def font(k):
    if k not in _f:
        path, ax = FONTS[k]; c = os.path.expanduser("~/.cache/skynet-assets"); os.makedirs(c, exist_ok=True)
        fn = os.path.join(c, path.split("/")[0] + ".ttf")
        if not os.path.exists(fn):
            urllib.request.urlretrieve("https://raw.githubusercontent.com/google/fonts/main/ofl/" + path, fn)
        _f[k] = instancer.instantiateVariableFont(TTFont(fn), ax)
    return _f[k]
def text(k, s, cap, track=0):
    """Outlined text, baseline at y=0, capitals `cap` high. Returns path (left edge at x=0)."""
    f = font(k); gs, cm = f.getGlyphSet(), f.getBestCmap()
    h = pathops.Path(); gs[cm[ord("H")]].draw(h.getPen(glyphSet=gs)); sc = cap / h.bounds[3]
    out, x = pathops.Path(), 0
    for ch in s:
        g = gs[cm[ord(ch)]]; q = pathops.Path(); g.draw(q.getPen(glyphSet=gs)); q.simplify(fix_winding=True)
        q.draw(TransformPen(out.getPen(), (sc, 0, 0, -sc, x, 0))); x += g.width*sc + track
    return T(out, e=-out.bounds[0])
def fit(p, x, y, w, h):
    b = p.bounds; s = min(w/(b[2]-b[0]), h/(b[3]-b[1]))
    return T(p, s, 0, 0, s, x+w/2-s*(b[0]+b[2])/2, y+h/2-s*(b[1]+b[3])/2)

# ---------- glyphs: solid = (main, second); line = (strokes, accent strokes) ----------
E_ = pathops.Path()
SHIELD = "M32 8L53 15V31C53 44 44 52 32 57C20 52 11 44 11 31V15Z"
HEART = "M32 54C20 45 8 37 8 24.500C8 16 14.5 10.5 21 10.500C26 10.5 30 13.5 32 17C34 13.5 38 10.5 43 10.500C49.5 10.5 56 16 56 24.500C56 37 44 45 32 54Z"
ROOF = "M9 30L32 11L55 30"
PULSE = "M7 36H16L25 13L36 51L43 31L46 36H48"
def _capsule(cx, cy, l=32, h=22):   # a chain link outline at 45 degrees
    return svgd(T(rr(-l/2, -h/2, l, h, h/2), .7071, -.7071, .7071, .7071, cx, cy))
LINK_UP, LINK_LO = _capsule(39.4, 24.6), _capsule(24.6, 39.4)
LINK_GAP = P("M90 -26V90H-26Z")   # below this diagonal the lower link is on top
def solids():
    s = {}
    s["media"] = (soft("M28 15L52 32L28 49Z", 5), U(rr(7, 24, 5.5, 16, 2.75), rr(15.5, 17, 5.5, 30, 2.75)))
    key = U(circ(32, 27, 5.5), soft("M31 29L29.5 40H34.500L33 29Z", 2)); sh = D(soft(SHIELD, 2), key)
    half = rr(32, 0, 40, 64, 0.01)
    s["auth"] = (D(sh, half), op(sh, half, pathops.PathOp.INTERSECTION))
    s["home"] = (D(soft("M15 28L32 14L49 28V53H15Z", 3), stroke(ROOF, 13), rr(26.5, 39, 11, 20, 2)), stroke(ROOF, 6.5))
    s["uptime"] = (stroke(PULSE, 6.5), circ(57, 36, 4.5))
    s["photos"] = (soft("M11 49L25 27L35 41L41 34L53 49Z", 5), circ(44, 19, 7))
    s["tv"] = (D(rr(7, 20, 50, 34, 7), rr(13.5, 26.5, 37, 21, 2)), U(stroke("M21 9L32 20L43 9", 5.5), circ(32, 37, 5.5)))
    s["tv"] = (s["tv"][0], D(s["tv"][1], s["tv"][0]))
    s["health"] = (D(P(HEART), stroke("M17 30H24L29 22L35 37L39 30H47", 4.5)), E_)
    k = [(42, 15), (21, 32), (38, 49)]
    s["tools"] = (D(stroke("M9 15H55M9 32H55M9 49H55", 5.5), *[circ(x, y, 10.5) for x, y in k]), U(*[circ(x, y, 7) for x, y in k]))
    # two chain links, each passing over the other once
    up, lo = stroke(LINK_UP, 6), stroke(LINK_LO, 6)
    s["link"] = (D(up, op(stroke(LINK_LO, 10.5), LINK_GAP, pathops.PathOp.INTERSECTION)),
                 D(lo, D(stroke(LINK_UP, 10.5), LINK_GAP)))
    return s
LINES = {
    "media": ("M26 14L52 32L26 50Z", "M9 27V37M17.5 20V44"),
    "auth": (SHIELD, cd(32, 27, 5) + "M32 32V41"),
    "home": (ROOF + "M15.5 25.500V53H48.500V25.5", "M26 53V39H38V53"),
    "uptime": ("M7 36H16L25 13L36 51L43 31L46 36H48", "M57 36H57.010"),
    "photos": (rrd(8, 11, 48, 42, 7) + "M9 45L23 30L34 42L41 35L55 48", cd(42, 22, 4)),
    "tv": (rrd(8, 20, 48, 33, 7) + "M21 9L32 20L43 9", "M27 30L38 36.500L27 43Z"),
    "health": (HEART, "M17 30H24L29 22L35 37L39 30H47"),
    "tools": ("M9 15H35M49 15H55M9 32H14M28 32H55M9 49H31M45 49H55", cd(42, 15, 7) + cd(21, 32, 7) + cd(38, 49, 7)),
    "link": (LINK_UP, LINK_LO),
}
NAMES = ["skynet", *LINES]
LABEL = {"tv": "TV"}

# ---------- styles: each returns [(path, role)], role in face/accent/dim ----------
def art(opt, n, sol, w=5):
    if n == "skynet":
        g = fit(text(opt, "S", 48), 8, 7, 48, 50)
        return [(g, "face")]
    if opt == "b": return [(sol[n][0], "face"), (sol[n][1], "dim")]
    m, a = LINES[n]; dot = 1.7 if n == "uptime" else 1
    m, a = stroke(m, w), stroke(a, w*dot)
    if n == "tv": a = soft("M27.5 30L38 36.5L27.5 43Z", 3)
    if n == "photos": a = circ(42, 22.5, 5)
    if n == "home": a = D(a, m)
    if n == "link":
        over = stroke(LINK_LO, w*1.8), stroke(LINK_UP, w*1.8)
        m, a = D(m, op(over[0], LINK_GAP, pathops.PathOp.INTERSECTION)), D(a, D(over[1], LINK_GAP))
    return [(m, "face"), (a, "accent")]
def box(parts):
    bs = [p.bounds for p, _ in parts if p.bounds and len(list(p.segments))]
    return min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs)
def place(parts, x, y, w, h, left=False):
    b = box(parts); s = min(w/(b[2]-b[0]), h/(b[3]-b[1]))
    ox = x - s*b[0] if left else x+w/2-s*(b[0]+b[2])/2
    return [(T(p, s, 0, 0, s, ox, y+h/2-s*(b[1]+b[3])/2), r) for p, r in parts if len(list(p.segments))], ox+s*b[2]
def paint(parts, pal):
    return "".join(f'<path fill="{pal[r]}" d="{svgd(p)}"/>' for p, r in parts if len(list(p.segments)))
def mix(c, o, t):
    f = lambda s: [int(s[i:i+2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x*(1-t)+y*t):02x}" for x, y in zip(f(c), f(o)))
def lum(c):
    v = [int(c[i:i+2], 16)/255 for i in (1, 3, 5)]; v = [x/12.92 if x <= .04 else ((x+.055)/1.055)**2.4 for x in v]
    return .2126*v[0]+.7152*v[1]+.0722*v[2]
def svg(w, h, body, title):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:g} {h:g}" role="img"><title>{title}</title>{body}</svg>\n'

def tile_pal(opt, c):
    if opt == "b":
        fg = INK if lum(c) > .3 else WHITE
        return c, {"face": fg, "dim": mix(c, fg, .55), "accent": fg}
    return TILE, {"face": WHITE, "accent": c, "dim": c}
def icon(opt, n, sol, rx=14, size=None):
    c = COLORS[n]; bg, pal = tile_pal(opt, c)
    size = size or {"b": 40, "c": 43}[opt]; m = (64-size)/2
    parts, _ = place(art(opt, n, sol), m, m, size, size)
    return svg(64, 64, f'<rect width="64" height="64" rx="{rx}" fill="{bg}"/>' + paint(parts, pal), title(n))
def title(n): return "Skynet" if n == "skynet" else "Skynet " + LABEL.get(n, n.capitalize())
def glyph(opt, n, sol):
    parts, _ = place([(p, r) for p, r in art(opt, n, sol)], 2, 2, 60, 60)
    return svg(64, 64, paint(parts, dict.fromkeys(("face", "accent", "dim"), "currentColor")), title(n))
def banner(opt, n, sol, light):
    c = COLORS[n]; fg = INK if light else WHITE
    # keep coloured lettering readable on white
    ct = c
    while light and lum(ct) > .30: ct = mix(ct, "#000000", .06)
    pal = {"face": fg, "accent": ct if opt == "c" else c, "dim": c}; name = LABEL.get(n, n.capitalize()); base = n == "skynet"
    if opt == "b":
        bg, tp = tile_pal(opt, c); parts, _ = place(art(opt, n, sol), 22, 22, 76, 76)
        body = f'<rect width="120" height="120" rx="27" fill="{bg}"/>' + paint(parts, tp)
        a = T(text("b", "Skynet", 58), e=144, f=89); body += paint([(a, "face")], pal); w = a.bounds[2]
        if not base:
            t = T(text("b", name, 58), e=w+20, f=89); body += paint([(t, "t")], {"t": ct}); w = t.bounds[2]
        return svg(round(w+4), 120, body, title(n))
    g, x = place(art(opt, n, sol, 4.2), 4, 8, 108, 104, True); body = paint(g, pal); x += 28
    a = T(text("c", "SKYNET", 54, 9), e=x, f=66 if not base else 87); body += paint([(a, "face")], pal); w = a.bounds[2]
    if not base:
        t = T(text("c", name.upper(), 21, 8), e=x+1, f=106); body += paint([(t, "t")], {"t": ct}); w = max(w, t.bounds[2])
    return svg(round(w+4), 120, body, title(n))

# ---------- output ----------
def png(s, w): 
    import resvg_py
    return bytes(resvg_py.svg_to_bytes(svg_string=s, width=w))
def build():
    from PIL import Image
    sol = solids(); out = os.path.join(ROOT, "skynet"); os.makedirs(out, exist_ok=True)
    def wr(name, data):
        with open(os.path.join(out, name), "wb") as f: f.write(data.encode() if isinstance(data, str) else data)
    for n in NAMES:
        b = "skynet" if n == "skynet" else "skynet-" + n
        ic = icon("b", n, sol); full = icon("b", n, sol, 0, 36)
        wr(b+"-favicon.svg", ic); wr(b+"-glyph.svg", glyph("c", n, sol))
        wr(b+"-favicon.png", png(ic, 256)); wr(b+"-icon-512.png", png(ic, 512)); wr(b+"-icon-192.png", png(ic, 192))
        wr(b+"-maskable-512.png", png(full, 512)); wr(b+"-apple-touch-icon.png", png(full, 180))
        ims = [Image.open(io.BytesIO(png(ic, z))).convert("RGBA") for z in (48, 32, 16)]
        buf = io.BytesIO(); ims[0].save(buf, "ICO", sizes=[(48, 48), (32, 32), (16, 16)], append_images=ims[1:]); wr(b+"-favicon.ico", buf.getvalue())
        for light, suf in ((False, ""), (True, "-light")):
            s = banner("c", n, sol, light); wr(f"{b}-banner{suf}.svg", s); wr(f"{b}-banner{suf}.png", png(s, 1200))
        if n in ("auth", "home", "media", "uptime"):   # old top-level names, still linked from CSS
            for k in ("banner", "favicon"): shutil.copy(os.path.join(out, f"{b}-{k}.png"), ROOT)
def original():
    """Vector trace of the original shaded lettering."""
    import numpy as np, potrace
    from PIL import Image, ImageFilter
    out = os.path.join(ROOT, "original"); os.makedirs(out, exist_ok=True); K = 4
    for src, name in (("banner-light.b113d4d1c6c07fcb73f0.png", "skynet-wordmark"), ("icon-transparent.baba78f2a106d9baee83.png", "skynet-s")):
        a = Image.open(os.path.join(ROOT, src)).getchannel("A"); w, h = a.size
        m = np.array(a.resize((w*K, h*K), Image.LANCZOS).filter(ImageFilter.GaussianBlur(2.5))) > 127
        d = ""; q = lambda p: f"{p.x/K:.2f} {p.y/K:.2f}"
        for c in potrace.Bitmap(~m).trace(turdsize=60, alphamax=0.9, opttolerance=1.2):
            d += "M" + q(c.start_point)
            for s in c.segments: d += f"L{q(s.c)}L{q(s.end_point)}" if s.is_corner else f"C{q(s.c1)} {q(s.c2)} {q(s.end_point)}"
            d += "Z"
        for suf, col in (("", WHITE), ("-black", "#000000")):
            with open(os.path.join(out, name+suf+".svg"), "w") as f: f.write(svg(w, h, f'<path fill="{col}" fill-rule="evenodd" d="{d}"/>', "Skynet"))
if __name__ == "__main__":
    build(); original()

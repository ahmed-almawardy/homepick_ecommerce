"""Generate the Homepick logo set: symbol, lockups, favicon and PNG icons.

The symbol is a custom capital "H" (see h_mark.py): a tall left upright, a shorter right
upright cut at the roof pitch and a crossbar sloping at the same pitch, so the letter is
also a saltbox house. The orange dot in its upper counter is "the pick".
The wordmark "homepick" is Manrope outlined to paths; the dot of the "i" is the
same pick dot as the symbol.
"""
import sys
from pathlib import Path

from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont

FONTS = Path(sys.argv[1])          # directory with manrope-latin-*-normal.woff
OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)

FOREST, PAPER, LIME, ORANGE = "#1c3326", "#fcfbf6", "#dcf88a", "#bf4b1c"

# ---------------------------------------------------------------- symbol (48-unit grid)
sys.path.insert(0, str(Path(__file__).parent))
import h_mark
MARK_BODY = h_mark.to_path(h_mark.shape())
PICK = h_mark.PICK                  # cx, cy, r


def mark_svg(body, dot, x=0, y=0, s=1):
    cx, cy, r = PICK
    return (f'<g transform="translate({x:.2f} {y:.2f}) scale({s:.4f})">'
            f'<path fill="{body}" fill-rule="evenodd" d="{MARK_BODY}"/>'
            f'<circle class="pick" fill="{dot}" cx="{cx}" cy="{cy}" r="{r}"/></g>')


# ---------------------------------------------------------------- wordmark
class Face:
    def __init__(self, weight):
        self.f = TTFont(FONTS / f"manrope-latin-{weight}-normal.woff")
        self.gs = self.f.getGlyphSet()
        self.cmap = self.f.getBestCmap()
        self.upm = self.f["head"].unitsPerEm

    def glyph(self, ch):
        return self.cmap[ord(ch)]


def contours(glyphset, name):
    rec = RecordingPen(); glyphset[name].draw(rec)
    out, cur = [], []
    for op, args in rec.value:
        cur.append((op, args))
        if op in ("closePath", "endPath"):
            out.append(cur); cur = []
    return out


def bounds_of(ops, glyphset):
    bp = BoundsPen(glyphset)
    for op, args in ops:
        getattr(bp, op)(*args)
    return bp.bounds


WORD = [("h", 700), ("o", 700), ("m", 700), ("e", 700),
        ("p", 500), ("i", 500), ("c", 500), ("k", 500)]
TRACK = -0.035                      # em; Manrope is wide at display sizes


def wordmark(size, color, dot, x0, baseline):
    """Return (svg, width, i_dot_info). size = font size in px."""
    faces = {w: Face(w) for w in (500, 700)}
    parts, x = [], x0
    dot_info = None
    for ch, w in WORD:
        face = faces[w]; gs = face.gs; name = face.glyph(ch)
        k = size / face.upm
        pen = SVGPathPen(gs)
        tp = TransformPen(pen, (k, 0, 0, -k, x, baseline))
        cs = contours(gs, name)
        if ch == "i":
            # Drop the tittle (the contour with the highest bottom) and keep its centre.
            b = [bounds_of(c, gs) for c in cs]
            top = max(range(len(cs)), key=lambda j: b[j][1])
            xmin, ymin, xmax, ymax = b[top]
            stem = [b[j] for j in range(len(cs)) if j != top][0]
            dot_info = (x + (stem[0] + stem[2]) / 2 * k, baseline - (ymin + ymax) / 2 * k,
                        (stem[2] - stem[0]) / 2 * k)
            cs = [c for j, c in enumerate(cs) if j != top]
        for c in cs:
            for op, args in c:
                getattr(tp, op)(*args)
        parts.append(pen.getCommands())
        x += gs[name].width * k + TRACK * size
    x -= TRACK * size
    d = " ".join(parts)
    cx, cy, stem_r = dot_info
    r = stem_r * 1.32                # a touch fuller than the stem, like the symbol's dot
    svg = (f'<path fill="{color}" d="{d}"/>'
           f'<circle class="pick" fill="{dot}" cx="{cx:.2f}" cy="{cy - r * 0.15:.2f}" r="{r:.2f}"/>')
    return svg, x - x0


def h_height(size):
    f = Face(700); gs = f.gs
    b = BoundsPen(gs); gs[f.glyph("h")].draw(b)
    return b.bounds[3] * size / f.upm


# ---------------------------------------------------------------- lockup
def lockup(body, dot, pad=0):
    size = 100.0                                 # wordmark font size (units)
    hh = h_height(size)                          # ascender height of "h"
    mark_h = hh * 1.32                           # symbol slightly taller than the h (spans y 4..44)
    s = mark_h / 40.0                            # symbol spans y 4..44 = 40 units
    baseline = pad + mark_h
    mark = mark_svg(body, dot, x=pad - 8 * s, y=pad - 4 * s, s=s)
    gap = mark_h * 0.30
    text_x = pad + 32 * s + gap
    text, tw = wordmark(size, body, dot, text_x, baseline)
    width = text_x + tw + pad
    height = baseline + size * 0.26 + pad        # room for the descender of "p"
    return width, height, mark + text


def write(name, content):
    (OUT / name).write_text(content)
    print("wrote", OUT / name)


def svg_doc(w, h, inner, title, bg=None):
    rect = f'<rect width="{w:.2f}" height="{h:.2f}" fill="{bg}"/>' if bg else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.2f} {h:.2f}" '
            f'role="img" aria-label="{title}"><title>{title}</title>{rect}{inner}</svg>\n')


w, h, inner = lockup(FOREST, ORANGE, pad=4)
write("homepick-logo.svg", svg_doc(w, h, inner, "Homepick"))
w2, h2, inner2 = lockup(PAPER, LIME, pad=4)
write("homepick-logo-reverse.svg", svg_doc(w2, h2, inner2, "Homepick"))
# Lockup using currentColor for the inline Vue component.
wc, hc, innerc = lockup("currentColor", "var(--brand-pick, #bf4b1c)", pad=0)
write("homepick-logo-currentcolor.svg", svg_doc(wc, hc, innerc, "Homepick"))

write("homepick-mark.svg", svg_doc(48, 48, mark_svg(FOREST, ORANGE), "Homepick"))
# Favicon: paper symbol on a forest tile, lime pick. Symbol (x 8..40, y 4..44) centred.
tile = f'<rect width="48" height="48" rx="11" fill="{FOREST}"/>'
write("favicon.svg", svg_doc(48, 48, tile + mark_svg(PAPER, LIME, x=24 - 24 * 0.8, y=24 - 24 * 0.8, s=0.8), "Homepick"))
# Full-bleed square for app icons (iOS/Android apply their own mask).
square = f'<rect width="48" height="48" fill="{FOREST}"/>'
write("homepick-app-icon.svg", svg_doc(48, 48, square + mark_svg(PAPER, LIME, x=24 - 24 * 0.66, y=24 - 24 * 0.66, s=0.66), "Homepick"))
print(f"lockup {w:.1f} x {h:.1f}")


# ---------------------------------------------------------------- Vue component pieces
# Two SVGs sharing one coordinate system (top of symbol .. bottom of descender) so they
# align exactly in a flex row and scale with the parent's font-size (1 unit = 0.01em).
import json
size = 100.0
hh = h_height(size); mark_h = hh * 1.32; s = mark_h / 40.0
baseline = mark_h; total_h = baseline + size * 0.26
sym = mark_svg("currentColor", "var(--brand-pick, #bf4b1c)", x=-8 * s, y=-4 * s, s=s)
sym_w = (h_mark.RIGHT[1] - 8) * s
text, tw = wordmark(size, "currentColor", "var(--brand-pick, #bf4b1c)", 0, baseline)
(OUT / "component.json").write_text(json.dumps({
    "symbol": sym, "symbol_vb": f"0 0 {sym_w:.2f} {total_h:.2f}",
    "word": text, "word_vb": f"0 0 {tw:.2f} {total_h:.2f}",
    "height_em": round(total_h / size, 4), "symbol_w_em": round(sym_w / size, 4), "word_w_em": round(tw / size, 4),
}))
print("component", total_h / size, sym_w / size, tw / size)

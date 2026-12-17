"""Homepick "saltbox H" on a 48-unit grid.

The left upright is tall with a rounded top; the right one is shorter and its top is cut
at the roof pitch. The crossbar slopes down to the right at the same pitch, so the letter
is also a saltbox house. The orange "pick" dot sits in the upper counter of the H.
"""
from shapely.geometry import box, Polygon, Point
from shapely.ops import unary_union

LEFT = (8.0, 17.0)              # x-range of the tall upright (9 wide)
RIGHT = (31.0, 40.0)            # x-range of the short upright
TOP_L, TOP_R, BASE = 4.0, 11.0, 44.0     # TOP_R: top-left corner of the angled cut
BAR_L = (19.0, 28.0)            # crossbar top/bottom where it meets the left upright
BAR_R = (25.0, 34.0)            # ... and the right upright (drops 6: the roof pitch)
PICK = (24.0, 10.0, 4.0)        # cx, cy, r — centred in the upper counter


def rounded_box(x0, y0, x1, y1, r):
    return box(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=24)


def shape():
    slope = (BAR_R[0] - BAR_L[0]) / (RIGHT[0] - LEFT[1])          # roof pitch of the crossbar
    left = unary_union([rounded_box(LEFT[0], TOP_L, LEFT[1], TOP_L + 12, 3.2), box(LEFT[0], TOP_L + 6, LEFT[1], BASE)])
    right = Polygon([(RIGHT[0], TOP_R), (RIGHT[1], TOP_R + slope * (RIGHT[1] - RIGHT[0])), (RIGHT[1], BASE), (RIGHT[0], BASE)])
    bar = Polygon([(LEFT[1] - 0.5, BAR_L[0]), (RIGHT[0] + 0.5, BAR_R[0]), (RIGHT[0] + 0.5, BAR_R[1]), (LEFT[1] - 0.5, BAR_L[1])])
    return unary_union([left, right, bar]).simplify(0.01)


def to_path(geom, nd=2):
    polys = [g for g in getattr(geom, "geoms", [geom]) if g.geom_type == "Polygon"]
    out = []
    for p in polys:
        for ring in [p.exterior, *p.interiors]:
            pts = list(ring.coords)[:-1]
            out.append("M" + "L".join(f"{x:.{nd}f} {y:.{nd}f}" for x, y in pts) + "Z")
    return "".join(out)


def points(geom):
    """Exterior ring points (for the Flutter painter)."""
    return [(round(x, 2), round(y, 2)) for x, y in list(geom.exterior.coords)[:-1]]

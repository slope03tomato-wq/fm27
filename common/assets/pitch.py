"""Common full-pitch drawing parts for PIL (2026-12-08).

Coordinates are metres: x 0..105 (left goal line -> right goal line),
y 0..68 (top touchline -> bottom touchline). One px-per-metre scale for
both axes. Dimensions: pitch-definition.json / pitch-full.svg.
fmlens replay must use this same definition (convert its coordinates to
metres first, flipping axes explicitly if its orientation differs).
"""
import math

PITCH = dict(length=105, width=68, halfway=52.5, centre=(52.5, 34),
             centre_circle_r=9.15, corner_arc_r=1,
             penalty_area=dict(depth=16.5, y0=13.84, y1=54.16),
             goal_area=dict(depth=5.5, y0=24.84, y1=43.16),
             penalty_spot=11, penalty_arc_r=9.15,
             goal=dict(y0=30.34, y1=37.66, depth=1.5),
             lane_y=[13.6, 27.2, 40.8, 54.4], third_x=[35, 70])
NAVY = (11, 37, 53); STEEL = (133, 151, 178); GOLD = (196, 147, 99)
BALL = (255, 212, 0); WHITE = (255, 255, 255)
PITCH_DARK = (23, 74, 42); PITCH_LIGHT = (30, 92, 52)


class Transform:
    def __init__(self, origin_x, origin_y, px_per_metre):
        self.ox, self.oy, self.s = origin_x, origin_y, px_per_metre
    def x(self, m): return self.ox + m * self.s
    def y(self, m): return self.oy + m * self.s
    def pt(self, p): return (self.x(p[0]), self.y(p[1]))


def draw_pitch(d, T, guides=True):
    L, W = PITCH["length"], PITCH["width"]
    for i in range(20):
        d.rectangle([T.x(i * L / 20), T.y(0), T.x((i + 1) * L / 20) + 1, T.y(W)],
                    fill=PITCH_LIGHT if i % 2 else PITCH_DARK)
    d.rectangle([T.x(0), T.y(0), T.x(L), T.y(W)], outline=WHITE, width=3)
    d.line([T.x(52.5), T.y(0), T.x(52.5), T.y(W)], fill=WHITE, width=3)
    r = PITCH["centre_circle_r"] * T.s
    d.ellipse([T.x(52.5) - r, T.y(34) - r, T.x(52.5) + r, T.y(34) + r],
              outline=WHITE, width=3)
    for box in [(0, 13.84, 16.5, 54.16), (88.5, 13.84, 105, 54.16),
                (0, 24.84, 5.5, 43.16), (99.5, 24.84, 105, 43.16)]:
        d.rectangle([T.x(box[0]), T.y(box[1]), T.x(box[2]), T.y(box[3])],
                    outline=WHITE, width=3)
    # Penalty arcs: only outside the penalty area.
    a = math.degrees(math.acos((16.5 - 11) / 9.15)); r = 9.15 * T.s
    d.arc([T.x(11) - r, T.y(34) - r, T.x(11) + r, T.y(34) + r], -a, a, fill=WHITE, width=3)
    d.arc([T.x(94) - r, T.y(34) - r, T.x(94) + r, T.y(34) + r], 180 - a, 180 + a,
          fill=WHITE, width=3)
    for cx, cy, st in [(0, 0, 0), (105, 0, 90), (105, 68, 180), (0, 68, 270)]:
        d.arc([T.x(cx) - T.s, T.y(cy) - T.s, T.x(cx) + T.s, T.y(cy) + T.s],
              st, st + 90, fill=WHITE, width=3)
    d.rectangle([T.x(-1.5), T.y(30.34), T.x(0), T.y(37.66)], fill=WHITE)
    d.rectangle([T.x(105), T.y(30.34), T.x(106.5), T.y(37.66)], fill=WHITE)
    for x in (52.5, 11, 94):
        d.ellipse([T.x(x) - 3.5, T.y(34) - 3.5, T.x(x) + 3.5, T.y(34) + 3.5], fill=WHITE)
    if guides:
        for y in PITCH["lane_y"]:
            for x in range(0, 105, 2):
                d.line([T.x(x), T.y(y), T.x(min(x + 1, 105)), T.y(y)],
                       fill=(255, 255, 255, 60), width=2)
        for x in PITCH["third_x"]:
            for y in range(0, 68, 2):
                d.line([T.x(x), T.y(y), T.x(x), T.y(min(y + 1, 68))],
                       fill=(255, 255, 255, 60), width=2)


def draw_player(d, T, pos_m, fill, stroke, number, number_colour, font, radius=11, wedge=None):
    """Small icon with number inside, no name label."""
    x, y = T.pt(pos_m)
    if wedge is not None:
        base = math.degrees(-2.55 + 1.0 * wedge); end = base + math.degrees(.85)
        d.pieslice([x - 30, y - 30, x + 30, y + 30], base, end,
                   fill=(196, 147, 99, 115), outline=GOLD, width=2)
        d.arc([x - 37, y - 37, x + 37, y + 37], base + 6, end + 6, fill=GOLD, width=3)
    d.ellipse([x - 12, y + 8, x + 12, y + 16], fill=(0, 0, 0, 70))
    d.ellipse([x - radius, y - radius, x + radius, y + radius],
              fill=fill, outline=stroke, width=3)
    s = str(number); w = d.textlength(s, font=font)
    d.text((x - w / 2, y - 8), s, font=font, fill=number_colour)


def draw_ball(d, T, pos_m, air=0):
    x, y = T.pt(pos_m); lift = air * 26; r = 11 + air * 3
    d.ellipse([x - 11, y + 4, x + 11, y + 12], fill=(0, 0, 0, 90))
    d.ellipse([x - r, y - lift - r, x + r, y - lift + r],
              fill=BALL, outline=NAVY, width=3)
    d.ellipse([x - 7.5, y - lift - 7.5, x - 0.5, y - lift - 0.5],
              fill=(255, 255, 255, 215))


# --- Overlay parts (2026-12-08 stock expansion) ---
def _overlay(d, fn):
    """Draw with real alpha blending (PIL shapes do not blend by themselves)."""
    from PIL import Image, ImageDraw
    base = d._image
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    fn(ImageDraw.Draw(layer))
    base.alpha_composite(layer)

def draw_zone(d, T, x0, y0, x1, y1, colour=GOLD):
    """Zone rect in metres, e.g. conditional zone (100,48,105,56)."""
    _overlay(d, lambda od: od.rectangle(
        [T.x(x0), T.y(y0), T.x(x1), T.y(y1)], fill=colour + (51,)))
    d.rectangle([T.x(x0), T.y(y0), T.x(x1), T.y(y1)], outline=colour, width=2)
    c = x0 + y0
    while c <= x1 + y1:  # 45-degree hatch lines x+y=c, clipped to the rect
        pts = []
        for xx, yy in [(x0, c - x0), (x1, c - x1), (c - y0, y0), (c - y1, y1)]:
            if x0 - 1e-9 <= xx <= x1 + 1e-9 and y0 - 1e-9 <= yy <= y1 + 1e-9:
                if all(abs(xx - qx) > 1e-9 or abs(yy - qy) > 1e-9 for qx, qy in pts):
                    pts.append((xx, yy))
        if len(pts) >= 2:
            d.line([T.x(pts[0][0]), T.y(pts[0][1]), T.x(pts[1][0]), T.y(pts[1][1])],
                   fill=colour, width=1)
        c += 1.4


def draw_sector(d, T, pos_m, direction_deg, radius_m=10, opening_deg=49):
    """Sector (pressing/cover shadow): apex pos_m, direction/radius/opening."""
    x, y = T.pt(pos_m); r = radius_m * T.s
    _overlay(d, lambda od: od.pieslice(
        [x - r, y - r, x + r, y + r],
        direction_deg - opening_deg / 2, direction_deg + opening_deg / 2,
        fill=GOLD + (102,)))
    d.arc([x - r, y - r, x + r, y + r],
          direction_deg - opening_deg / 2, direction_deg + opening_deg / 2,
          fill=GOLD, width=2)


def draw_arrow(d, T, from_m, to_m, kind="run", curve_m=6):
    """Arrow between metre points: pass=dashed steel, run=solid gold,
    cross=curved gold."""
    colour = STEEL if kind == "pass" else GOLD
    a, b = T.pt(from_m), T.pt(to_m)
    if kind == "cross":
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy) or 1
        c = (mx - dy / ln * curve_m * T.s, my + dx / ln * curve_m * T.s)
        pts = []
        for i in range(25):
            t = i / 24
            pts.append(((1-t)**2*a[0] + 2*(1-t)*t*c[0] + t*t*b[0],
                        (1-t)**2*a[1] + 2*(1-t)*t*c[1] + t*t*b[1]))
        d.line(pts, fill=colour, width=3)
        ang = math.atan2(b[1] - c[1], b[0] - c[0])
    elif kind == "pass":
        ln = math.hypot(b[0]-a[0], b[1]-a[1]) or 1
        ux, uy = (b[0]-a[0])/ln, (b[1]-a[1])/ln
        t = 0
        while t < ln - 12:
            d.line([a[0]+ux*t, a[1]+uy*t, a[0]+ux*min(t+7, ln), a[1]+uy*min(t+7, ln)],
                   fill=colour, width=3)
            t += 13
        ang = math.atan2(b[1]-a[1], b[0]-a[0])
    else:
        d.line([a, b], fill=colour, width=3)
        ang = math.atan2(b[1]-a[1], b[0]-a[0])
    d.polygon([b,
               (b[0]-12*math.cos(ang-0.42), b[1]-12*math.sin(ang-0.42)),
               (b[0]-12*math.cos(ang+0.42), b[1]-12*math.sin(ang+0.42))], fill=colour)

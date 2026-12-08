"""Presentation figure renderer built on the common asset stock.

Use this from analysis-presentation generators instead of redrawing a pitch
per document. It reuses pitch.py (105x68m, metre coordinates, real line
dimensions) and the design system: navy #0B2535 / steel #8597B2 /
gold #C49363, red #D64541 for warnings only, serif headings.

Static presentation figures keep player NAME labels (template rule);
number-only icons are for Lili animation. Coordinates are metres:
x 0..105 (left goal line -> right), y 0..68 (top touchline -> bottom).
For Nojima attacking right: screen top = Nojima left / opponent right,
screen bottom = Nojima right / opponent left.

Example:
    import sys; sys.path.insert(0, "files/assets")
    from presentation import render_pitch_figure
    img = render_pitch_figure(
        title="ノジマ右ワイドは条件ゾーンへ入ってから上げる",
        view="final-third-entry",
        players=[{"name": "Tomoe", "number": 7, "team": "nojima",
                  "pos": (96, 58)}],
        ball=(97, 59),
        zones=[(100, 48, 105, 56)],
        arrows=[((96, 58), (102, 52), "cross")],
        footer="模式図（実測ではない）／表示範囲 x 60-105m",
    )
    img.save("figure.png")
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
import pitch as P  # noqa: E402

NAVY = P.NAVY; STEEL = P.STEEL; GOLD = P.GOLD
WARN_RED = (214, 69, 65)          # warnings only
INK = (238, 242, 246); MUTED = (168, 182, 199)

# View name -> (x_min_m, x_max_m). Matches the pitch-*.svg stock files.
VIEWS = {
    "full": (0, 105),                    # pitch-full.svg (default)
    "final-third": (70, 105),            # pitch-final-third.svg (崩し)
    "final-third-entry": (60, 105),      # pitch-final-third-entry.svg
    "middle-third": (35, 70),            # pitch-middle-third.svg
    "defensive-third": (0, 35),          # pitch-defensive-third.svg
    "defensive-third-exit": (0, 45),     # pitch-defensive-third-exit.svg
    "half-attacking": (52.5, 105),       # pitch-half-attacking.svg
    "half-defensive": (0, 52.5),         # pitch-half-defensive.svg
}

_SERIF = ["/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
          "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"]
_SANS = ["/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
         "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"]


def _font(paths, size):
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _team_style(team):
    if team == "nojima":
        return STEEL, NAVY, NAVY
    if team == "gk":
        return GOLD, NAVY, NAVY
    return NAVY, GOLD, INK  # opponent


def render_pitch_figure(title, players=(), ball=None, view="full",
                        zones=(), sectors=(), arrows=(), kicker=None,
                        footer=None, size=(1920, 1080),
                        top_label="画面上＝ノジマ左／相手右",
                        bottom_label="画面下＝ノジマ右／相手左",
                        attack_label="ノジマ攻撃 →", guides=True, notes=()):
    """Render one presentation pitch figure (PIL Image, RGBA).

    players: dicts {name, number, team: nojima|opponent|gk, pos:(x_m,y_m)}
    zones: (x0,y0,x1,y1) in metres, drawn at true size with gold hatch.
    sectors: (pos_m, direction_deg[, radius_m[, opening_deg]])
    arrows: (from_m, to_m, kind) kind: run|pass|cross (pitch.draw_arrow)
    Cropped views show a gold dashed crop edge (not a pitch line) and the
    metre range in the footer; no fake goal/halfway line is drawn.
    """
    if view not in VIEWS:
        raise ValueError(f"unknown view {view!r}; choose from {sorted(VIEWS)}")
    x0, x1 = VIEWS[view]
    W, H = size
    img = Image.new("RGBA", (W, H), NAVY + (255,))
    d = ImageDraw.Draw(img, "RGBA")

    # Header: kicker + serif action title + gold rule.
    if kicker:
        d.text((72, 44), kicker, font=_font(_SANS, 26), fill=GOLD)
    d.text((72, 84 if kicker else 56), title, font=_font(_SERIF, 52), fill=INK)
    d.line([72, 168, W - 72, 168], fill=GOLD, width=3)

    # Pitch area: one px-per-metre scale for x and y (never distort).
    # Cropped views leave side space; notes fill it instead of stretching.
    right = W - 620 if notes else W - 72
    area = (72, 208, right, H - 118)           # left, top, right, bottom
    s = min((area[2] - area[0]) / (x1 - x0), (area[3] - area[1]) / 68)
    pw, ph = (x1 - x0) * s, 68 * s
    ox = area[0] + (area[2] - area[0] - pw) / 2 - x0 * s
    oy = area[1] + (area[3] - area[1] - ph) / 2
    T = P.Transform(ox, oy, s)

    # Clip pitch drawing to the view rectangle so cropped views stay cropped.
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer, "RGBA")
    P.draw_pitch(ld, T, guides=guides)
    for z in zones:
        P.draw_zone(ld, T, *z)
    for sec in sectors:
        P.draw_sector(ld, T, sec[0], sec[1],
                      *(sec[2:] if len(sec) > 2 else ()))
    for a in arrows:
        P.draw_arrow(ld, T, a[0], a[1], kind=a[2] if len(a) > 2 else "run")
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rectangle(
        [T.x(x0), T.y(0), T.x(x1), T.y(68)], fill=255)
    img.paste(Image.composite(layer, Image.new("RGBA", (W, H), (0, 0, 0, 0)),
                              mask), (0, 0), mask)
    d = ImageDraw.Draw(img, "RGBA")

    # Crop edge (gold dashed) where the view cuts the pitch.
    for cx in (x0, x1):
        if 0 < cx < 105:
            y = T.y(0)
            while y < T.y(68):
                d.line([T.x(cx), y, T.x(cx), min(y + 14, T.y(68))],
                       fill=GOLD, width=3)
                y += 24

    # Players: small icon + number inside + name label (static-figure rule).
    # label_offset=(dx,dy) px nudges a crowded label without moving the icon.
    num_font = _font(_SANS, 19); name_font = _font(_SANS, 24)
    for pl in players:
        fill, stroke, num_col = _team_style(pl.get("team", "opponent"))
        px, py = T.pt(pl["pos"]); r = 15
        d.ellipse([px - 13, py + 10, px + 13, py + 18], fill=(0, 0, 0, 70))
        d.ellipse([px - r, py - r, px + r, py + r], fill=fill,
                  outline=stroke, width=3)
        num = str(pl.get("number", ""))
        if num:
            bb = d.textbbox((0, 0), num, font=num_font)
            d.text((px - (bb[2] - bb[0]) / 2 - bb[0],
                    py - (bb[3] - bb[1]) / 2 - bb[1]),
                   num, font=num_font, fill=num_col)
        name = pl.get("name", "")
        if name:
            dx, dy = pl.get("label_offset", (0, 0))
            tw = d.textlength(name, font=name_font)
            ly = (py - 52 if pl["pos"][1] > 10 else py + 22) + dy
            lx = min(max(px - tw / 2 - 8 + dx, 8), W - tw - 24)
            d.rounded_rectangle([lx, ly, lx + tw + 16, ly + 34], radius=8,
                                fill=NAVY + (215,), outline=GOLD, width=1)
            d.text((lx + 8, ly + 4), name, font=name_font, fill=INK)
    if ball is not None:
        P.draw_ball(d, T, ball)

    # Orientation labels + attack direction (required on every figure).
    lab = _font(_SANS, 24)
    d.text((T.x(x0), T.y(0) - 38), top_label, font=lab, fill=MUTED)
    d.text((T.x(x0), T.y(68) + 10), bottom_label, font=lab, fill=MUTED)
    aw = d.textlength(attack_label, font=lab)
    d.text((T.x(x1) - aw, T.y(68) + 10), attack_label, font=lab, fill=GOLD)

    if notes:  # side panel in the space a cropped view leaves free
        nx = W - 560
        d.rounded_rectangle([nx, 208, W - 72, H - 118], radius=16,
                            fill=(16, 48, 68, 255), outline=STEEL, width=2)
        ny = 244
        for note in notes:
            head, _, body = note.partition("：")
            d.text((nx + 32, ny), head, font=_font(_SERIF, 30), fill=GOLD)
            ny += 48
            if body:
                # simple wrap at ~17 full-width chars
                line = ""
                for ch in body:
                    if d.textlength(line + ch, font=_font(_SANS, 25)) > 420:
                        d.text((nx + 32, ny), line, font=_font(_SANS, 25),
                               fill=INK); ny += 38; line = ""
                    line += ch
                if line:
                    d.text((nx + 32, ny), line, font=_font(_SANS, 25),
                           fill=INK); ny += 38
            ny += 26

    rng = f"表示範囲 x {x0:g}–{x1:g}m（105×68m・実寸ライン）"
    foot = f"{footer}　／　{rng}" if footer else rng
    d.text((72, H - 58), foot, font=_font(_SANS, 23), fill=MUTED)
    return img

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
BALL = (255, 255, 255); WHITE = (255, 255, 255)
PITCH_DARK = (23, 74, 42); PITCH_LIGHT = (30, 92, 52)
# ゾーン境界 (2026-12-13): 3サード x 境界は 35/70m。5レーン y 境界は
# 中央線 (y=34) から ±9.16m (中央/ハーフスペース境) と ±20.16m
# (ハーフスペース/ワイド境) で、13.84/24.84/43.16/54.16m。
ZONE_X = [0, 35, 70, 105]
ZONE_Y = [0, 13.84, 24.84, 43.16, 54.16, 68]


class Transform:
    def __init__(self, origin_x, origin_y, px_per_metre):
        self.ox, self.oy, self.s = origin_x, origin_y, px_per_metre
    def x(self, m): return self.ox + m * self.s
    def y(self, m): return self.oy + m * self.s
    def pt(self, p): return (self.x(p[0]), self.y(p[1]))


def draw_pitch(d, T, guides=True):
    L, W = PITCH["length"], PITCH["width"]
    # 市松模様 (2026-12-13): 2色の切り替えは 5レーンx3サードのゾーン境界
    # そのもので行う。セル (ix+iy) の偶奇で交互に塗り、区切りがそのまま
    # ゾーンの区切りになる。
    for ix in range(len(ZONE_X) - 1):
        for iy in range(len(ZONE_Y) - 1):
            d.rectangle([T.x(ZONE_X[ix]), T.y(ZONE_Y[iy]),
                         T.x(ZONE_X[ix + 1]) + 1, T.y(ZONE_Y[iy + 1]) + 1],
                        fill=PITCH_LIGHT if (ix + iy) % 2 else PITCH_DARK)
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
        # ゾーン境界線: 市松の色境界に重ねて細線を引き、区切りを明示する。
        for y in ZONE_Y[1:-1]:
            d.line([T.x(0), T.y(y), T.x(L), T.y(y)],
                   fill=(255, 255, 255, 90), width=2)
        for x in ZONE_X[1:-1]:
            d.line([T.x(x), T.y(0), T.x(x), T.y(W)],
                   fill=(255, 255, 255, 90), width=2)


def draw_player(d, T, pos_m, fill, stroke, number, number_colour, font, radius=11, wedge=None,
                facing=None):
    """Small icon with number inside, no name label.

    facing: 身体の向き (画面座標のラジアン、x右・y下が正の PIL 画面系)。
    与えられたとき、円の外側に小さな三角矢印を描く (2026-12-13追加)。
    三角は円の外にだけ出るので背番号とは重ならない。色はアイコンの地色
    + 白縁で、芝の上でも両チーム分とも見分けられるようにする。
    """
    x, y = T.pt(pos_m)
    if facing is not None:
        ux, uy = math.cos(facing), math.sin(facing)
        px, py = -uy, ux
        tip = (x + ux * (radius + 10), y + uy * (radius + 10))
        b1 = (x + ux * (radius + 1) + px * 5, y + uy * (radius + 1) + py * 5)
        b2 = (x + ux * (radius + 1) - px * 5, y + uy * (radius + 1) - py * 5)
        d.polygon([tip, b1, b2], fill=fill, outline=WHITE, width=2)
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
    """白い実物風ボール (2026-12-13): 白地に濃紺の太い輪郭と五角形の
    パッチ模様。黄色ボールは廃止し、芝・選手アイコンとの区別は
    輪郭と模様で付ける。空中は従来どおり影を地面に残して高さを示す。"""
    x, y = T.pt(pos_m); lift = air * 26; r = 11 + air * 3
    cy = y - lift
    d.ellipse([x - 11, y + 4, x + 11, y + 12], fill=(0, 0, 0, 90))
    # 白地+模様は円マスクで切り抜いてから重ね、模様が輪郭の外に出ない
    from PIL import Image, ImageDraw
    base = d._image
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.ellipse([x - r, cy - r, x + r, cy + r], fill=(255, 255, 255, 255))
    pent = [(x + (r * 0.40) * math.cos(-math.pi / 2 + i * 2 * math.pi / 5),
             cy + (r * 0.40) * math.sin(-math.pi / 2 + i * 2 * math.pi / 5))
            for i in range(5)]
    ld.polygon(pent, fill=NAVY + (255,))
    for i in range(5):
        a = -math.pi / 2 + i * 2 * math.pi / 5 + math.pi / 5
        sx, sy = x + r * 0.88 * math.cos(a), cy + r * 0.88 * math.sin(a)
        ld.ellipse([sx - r * 0.19, sy - r * 0.19, sx + r * 0.19, sy + r * 0.19],
                   fill=NAVY + (255,))
    mask = Image.new("L", base.size, 0)
    ImageDraw.Draw(mask).ellipse([x - r, cy - r, x + r, cy + r], fill=255)
    base.alpha_composite(Image.composite(layer, Image.new("RGBA", base.size, (0, 0, 0, 0)), mask))
    d.ellipse([x - r, cy - r, x + r, cy + r], outline=NAVY, width=3)
    d.ellipse([x - r * 0.62, cy - r * 0.80, x - r * 0.20, cy - r * 0.38],
              fill=(255, 255, 255, 160))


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


# --- fmlens座標と左右の共通変換（2026-12-11、FORMAT.md第9節18項） ---
# 生座標はピッチ中央が原点、x＝幅・y＝長さ（フレームはcm、イベントの
# lat/lon は x/y と同符号のm）、9試合とも halfW 34.3125m・halfL 50.325m。
# 攻撃方向は試合・ハーフごとにホームGKの平均yから判定し（ピリオド番号で
# 決め打ちしない。9試合中2試合は前半の向きが逆）、ホーム基準は
# lx=-s*x、ay=s*y、相手基準へは両方反転する180度回転（片軸だけ反転すると
# 左右が鏡像になる）。lx+＝そのチームの左、ay+＝攻撃方向（戦術画面の公称
# 配置で同定した選手の実位置が試合×ハーフ155単位中150単位で一致して
# 確定済み、再議論しない。実測は coordinate-left-right-audit-2026-12-11.md）。
# 描画は lx をそのまま画面の横軸に置かない。下の描画変換だけを使い、
# ピッチ図には攻撃方向と左右表示を入れ、実座標図は生成時に
# check_known_sides() か対象点の符号で機械検算する。
# 検算スクリプト: assets/pitch_coords_check.py（pitch.js と同仕様・同結果）。
FMLENS_HALF_W = 34.3125
FMLENS_HALF_L = 50.325
# 既知選手の期待符号（左WB Kitahara lx>0／右SB Shimabukuro lx<0）。
# 名前は coordinate-left-right-audit-2026-12-11.json の同定名。
KNOWN_SIDES = {"Shuka Kitahara": +1, "Namie Shimabukuro": -1}


def attack_sign_home(home_gk_mean_raw_y):
    """攻撃方向 s。ホームGKの生y平均が正なら s=-1（ホームは生の -y へ攻撃）。

    試合・ハーフごとに実測した平均を渡すこと。ピリオド番号で決め打ちしない。
    """
    return -1 if home_gk_mean_raw_y > 0 else 1


def raw_to_team(x, y, s, team="home"):
    """生座標（m。フレームのcmは /100 してから）→ チーム基準 (lx, ay)。

    ホーム基準 lx=-s*x、ay=s*y。相手（away）基準は両方反転する180度回転。
    lx+＝そのチームの左、ay+＝攻撃方向。
    """
    if team not in ("home", "away"):
        raise ValueError(f"team must be 'home' or 'away': {team!r}")
    if s not in (-1, 1):
        raise ValueError(f"s must be -1 or 1: {s!r}")
    lx, ay = -s * x, s * y
    return (lx, ay) if team == "home" else (-lx, -ay)


def team_to_raw(lx, ay, s, team="home"):
    """raw_to_team の逆変換。"""
    if team == "away":
        lx, ay = -lx, -ay
    elif team != "home":
        raise ValueError(f"team must be 'home' or 'away': {team!r}")
    return (-s * lx, s * ay)


def flip_team_basis(lx, ay):
    """一方のチーム基準 → 他方のチーム基準（180度回転。片軸反転は鏡像）。"""
    return (-lx, -ay)


def left_right(lx):
    """左右ラベルは必ず lx の符号から作る（添字・列順で左を決めない）。"""
    return "左" if lx > 0 else "右" if lx < 0 else "中央線"


def to_matplotlib_vertical(lx, ay):
    """攻撃↑の縦ピッチ（matplotlib、y上向き）: 画面x=-lx で左を画面左へ。"""
    return (-lx, ay)


def to_matplotlib_horizontal(lx, ay):
    """攻撃→の横ピッチ（matplotlib、y上向き）: 画面y=+lx で左を画面上へ。"""
    return (ay, lx)


def to_matplotlib_depth(lx, depth):
    """ゴールラインからの深さで描く図。ゴールを上（y=0）に置き同じ反転。

    depth はゴールラインからの距離（手前が正）。戻りは (-lx, -depth) で、
    左（lx+）が画面左、深いほど下になる。
    """
    return (-lx, -depth)


def to_screen_vertical(lx, ay, centre_x, centre_y, px_per_metre):
    """攻撃↑の縦ピッチ（PIL/HTML、y下向き）のピクセル座標。

    画面x＝中央−lx×縮尺（左が画面左）、画面y＝中央−ay×縮尺（攻撃が上）。
    """
    return (centre_x - lx * px_per_metre, centre_y - ay * px_per_metre)


def to_screen_horizontal(lx, ay, centre_x, centre_y, px_per_metre):
    """攻撃→の横ピッチ（PIL/HTML、y下向き）のピクセル座標。

    画面y＝中央−lx×縮尺で左を画面上へ、右サイドの形は画面下に来る。
    """
    return (centre_x + ay * px_per_metre, centre_y - lx * px_per_metre)


def to_pitch_m(lx, ay, halfL=FMLENS_HALF_L, halfW=FMLENS_HALF_W,
               length=None, width=None):
    """チーム基準 → 本モジュールのメートル座標（攻撃→、yは上タッチライン0）。

    既定は fmlens 実寸のまま（x 0..2*halfL、y 0..2*halfW、左が画面上）。
    ストックの 105×68m ピッチ（draw_pitch）へ重ねる場合だけ
    length=105, width=68 を明示して軸ごとに伸縮する（実寸ではないことに
    注意。距離感が要る図では実寸のまま描く）。
    """
    x, y = ay + halfL, halfW - lx
    if length is not None:
        x = x * length / (2 * halfL)
    if width is not None:
        y = y * width / (2 * halfW)
    return (x, y)


def check_known_sides(lx_by_name, expected=None):
    """既知選手の lx の符号の機械検算。不一致の一覧を返す（空なら合格）。

    実座標図の生成時に、描くチーム基準での平均位置等を渡すこと
    （既定は左WB Kitahara lx>0／右SB Shimabukuro lx<0。ノジマ基準前提。
    対象点の符号で検算する場合は expected={名前: +1/-1} を渡す）。
    名前が無い場合は検算できない分として不一致に含める。
    """
    expected = KNOWN_SIDES if expected is None else expected
    bad = []
    for name, sign in expected.items():
        lx = lx_by_name.get(name)
        if lx is None or lx == 0 or (lx > 0) != (sign > 0):
            bad.append(dict(name=name, expected_sign=sign, lx=lx))
    return bad

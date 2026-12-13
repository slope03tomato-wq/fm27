#!/usr/bin/env python3
"""【試作版v9・ボロノイ図＋局面連動ライン・1080p版／レイアウト改良2】fmlens再生データJSONからmp4を作る（試作v8のコピー）。

試作v9の変更点（2026-12-13ユーザー指示「上下の情報束をまとめて、
塊は左右どちらかにまとめておいたら、ピッチをもっと広くできないかな」
＋「ボールを受けたところのボロノイ図の四角を強調しなくていい」）:
  - 上部バー（タイトル）と下部バー（対応表）を廃止し、上下の情報束は
    すべて左端の1列のブロック（塊）へ統合した。縦の帯が消えた分、
    ピッチ表示は v8 の約1425×923px → 約1604×1039px（幅・高さとも
    約+12%、面積で約+27%）に拡大。出力は 1920×1080 のまま。
  - ブロックは左側だけに集約（上から: 試合情報／向き／凡例／情報／
    対応表）。右側にはブロックを置かず、ピッチを右へ寄せて広げた。
  - 保持者（ボールを受けた選手）のボロノイセルの太線強調を外し、
    全セルを同じ白線（幅2）で描く。凡例からも保持者強調の行を削除。
    選手アイコン周りの保持者リングは従来どおり残す。

試作v8の変更点（2026-12-13ユーザー指示「文字情報の配置を塊にするとか
工夫して、ピッチをもう少し広げてほしい」）:
  - 上部バーは60→42px（タイトル1行のみに集約）。
  - 下部バーは100→52px（対応表2行だけに集約。注記は下記ブロックへ移設）。
  - ピッチ内に散っていた文字（攻撃方向／相手ゴール／画面上・下の左右／
    実測座標の注記）は、ピッチ左右の芝余白に置く濃紺の「塊」
    （ブロック: 向きブロック＝左上、凡例ブロック＝左下、情報ブロック
    ＝右下）へ集約した。
  - ピッチ内の上下余白は 58/44px → 7/7px に圧縮。結果、ピッチ表示は
    約1200×777px → 約1425×923px（幅・高さとも約+19%）に拡大。
    出力は 1920×1080 のまま。

試作の変更点（2026-12-13ユーザー指示、形式の正本への反映は評価後）:
  1) 身体の向きは矢印/三角ではなく「両手」で表す（試作v2の広い開き）。
  2) フォーメーションの横のつながりの薄線を局面連動にする:
     - 保持チームは保持時（ポゼッション時）陣形のライン構成で結ぶ
     - 非保持チームは非保持時陣形のライン構成で結ぶ
     - トランジション区間は線を消す。線を消す区間の長さは、集計の
       定義（正本 templates/football-language.md の15秒）とは別に、
       見た目の判定として奪回または喪失から7秒に変更する
       （2026-12-13ユーザー指示「見た目の判定は、7秒にして」）。
       集計の定義15秒は変更しない。局面判定は fmlens の保持表示
       (frames.poss) の切り替わりを起点にする。
     ライン構成（先発）:
       ノジマ保持時: DF=Kitahara・Tsutsui・Sokolowska・Shimabukuro /
         MF=Barreiros・Hazekawa・Sasai / FW=Viklund・Otake・Tomoe
       ノジマ非保持時: Otake がAMへ下がるため MF に Otake が加わり
         FW=Viklund・Tomoe の2枚
       仙台保持時 (3-4-2-1): DF=Osajima・Henschen・Veefkind /
         MF=Kashimura・Sato・Imai・Briede / AM=Salvador・Endo / ST=Tsujisawa
       仙台非保持時: WBが下がって DF=Kashimura・Osajima・Henschen・
         Veefkind・Sato の5枚 / MF=Imai・Briede・Salvador・Endo / FW=Tsujisawa
     名前表に無い選手（交代出場等）はメタデータのポジションで振り分ける。

fmlens再生データJSONから、リリのアニメーションと同じフォーマットでmp4を作る。

フォーマット: 全22選手が動く / 小さいアイコン (半径11px) / アイコン内は背番号
(実番号が無い選手はポジション番号で、対応表と注記を下部バーに表示) /
ピッチはゾーン境界 (5レーンx3サード) の市松模様 / 白い実物風ボール (濃紺の
輪郭+五角形パッチ) / 選手アイコンの外側に身体の向きを示す小三角
(fmlens の angle、2026-12-13追加) / フレーム間補間は Catmull-Rom で
30fps 化 (角度は最短弧補間) / 静止区間スキップ (任意) /
デザイン統一 (深紺 #0B2535・スチールブルー #8597B2・金 #C49363、赤は警告のみ)。

ピッチ・選手・ボール描画は要素ストック files/assets/pitch.py (105×68m全面ピッチ)
を使用する。fmlens実測座標は実ピッチ寸法 (2*halfL × 2*halfW m) に対する
相対位置を保ったままストックのメートル座標へ変換する。

使い方 (既定はリアルタイム x1.0。試合時計の進み = 再生秒数):
  python3 make_replay_mp4.py replay.json out.mp4 --start 50:55 --end 51:18
  # 速く見たいときだけ明示する: --speed 2 / 静止区間を飛ばすときだけ: --still-skip

--start/--end は試合時計 (MM:SS)。--seconds は開始からの試合時間 (秒)。
再生時間 = 試合時間 / --speed。既定 --speed 1.0 では再生時間 = 試合時間で、
静止スキップも既定では行わない (明示時のみ短くなる)。
"""
import argparse, json, math, os, subprocess, sys, unicodedata
# 要素ストック (files/assets/pitch.py) を正として使う。ミラー側も探索する。
_here = os.path.dirname(os.path.abspath(__file__))
for _cand in (os.path.join(_here, "..", "..", "assets"),
              os.path.join(_here, "..", "..", "files", "assets"),
              os.path.join(_here, "..", "..", "common", "assets"),
              os.path.join(_here, "..", "..", "github-export", "fm27", "common", "assets")):
    if os.path.exists(os.path.join(_cand, "pitch.py")):
        sys.path.insert(0, os.path.normpath(_cand)); break
import pitch as stock
from scipy.spatial import Voronoi
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080         # v9: 上下バーを廃止し、全面をピッチ領域にする
TOP_BAR, BOT_BAR = 0, 0   # 情報束は左端のブロック列へ統合
LEFT_COL = 308            # v9: 左端のブロック列の幅（ピッチはこの右側へ寄せる）
NAVY = (11, 37, 53); STEEL = (133, 151, 178); GOLD = (196, 147, 99)
BALL = (255, 212, 0); WHITE = (255, 255, 255); PAPER = (238, 242, 246)
MUTED = (185, 198, 212); GRASS_A = (23, 74, 42); GRASS_B = (30, 92, 52)
F_SANS = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
F_SERIF = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
def font(size, serif=False):
    return ImageFont.truetype(F_SERIF if serif else F_SANS, size)
F11, F12, F13, F15, F17, F20 = font(14), font(15), font(16), font(19), font(21), font(25)

# 試作v3: ライン構成表（名前部分一致 → ライン名）。home=仙台、away=ノジマ。
LINES_IP = {
    "away": {"Kitahara": "DEF", "Tsutsui": "DEF", "Soko": "DEF",
             "Shimabukuro": "DEF", "Barreiros": "MID", "Hazekawa": "MID",
             "Sasai": "MID", "Viklund": "FWD", "Otake": "FWD", "Tomoe": "FWD"},
    "home": {"Osajima": "DEF", "Henschen": "DEF", "Veefkind": "DEF",
             "Kashimura": "MID", "Sato": "MID", "Imai": "MID", "Briede": "MID",
             "Salvador": "AM", "Endo": "AM", "Tsujisawa": "ST"},
}
LINES_OOP = {
    "away": {"Kitahara": "DEF", "Tsutsui": "DEF", "Soko": "DEF",
             "Shimabukuro": "DEF", "Barreiros": "MID", "Hazekawa": "MID",
             "Sasai": "MID", "Otake": "MID", "Viklund": "FWD", "Tomoe": "FWD"},
    "home": {"Kashimura": "DEF", "Osajima": "DEF", "Henschen": "DEF",
             "Veefkind": "DEF", "Sato": "DEF", "Imai": "MID", "Briede": "MID",
             "Salvador": "MID", "Endo": "MID", "Tsujisawa": "FWD"},
}


class Pitch:
    """実寸 (m) -> 画面座標。横: 右がfocusチームの相手ゴール、縦: 上がfocusチームの左。"""
    def __init__(self, meta):
        self.halfL, self.halfW = meta["halfL"], meta["halfW"]
        self.L, self.Wd = self.halfL * 2, self.halfW * 2
        margin_x, top, bottom = 16, 7, 7  # v8: ピッチ内余白を最小化（ラベルはブロックへ移設）
        self.scale = min((W - margin_x * 2) / self.L, (H - top - bottom) / self.Wd)
        self.pw, self.ph = self.L * self.scale, self.Wd * self.scale
        self.ox = (W - self.pw) / 2
        self.oy = top + (H - top - bottom - self.ph) / 2

    def X(self, m): return self.ox + (m + self.halfL) * self.scale
    def Y(self, m): return self.oy + (self.halfW - m) * self.scale

    def to_screen(self, x_cm, y_cm, period, dir_p1):
        d = dir_p1 if period == 1 else -dir_p1
        return self.X(y_cm / 100 * d), self.Y(-x_cm / 100 * d)


def draw_pitch(d, g, meta):
    halfL, halfW = g.halfL, g.halfW
    for i in range(12):
        d.rectangle([g.ox + g.pw / 12 * i, g.oy, g.ox + g.pw / 12 * (i + 1) + 1, g.oy + g.ph],
                    fill=GRASS_B if i % 2 else GRASS_A)
    d.rectangle([g.ox, g.oy, g.ox + g.pw, g.oy + g.ph], outline=WHITE, width=3)
    d.line([g.X(0), g.oy, g.X(0), g.oy + g.ph], fill=WHITE, width=3)
    r = 9.15 * g.scale
    d.ellipse([g.X(0) - r, g.Y(0) - r, g.X(0) + r, g.Y(0) + r], outline=WHITE, width=3)
    d.ellipse([g.X(0) - 3, g.Y(0) - 3, g.X(0) + 3, g.Y(0) + 3], fill=WHITE)
    for s in (1, -1):
        gx = s * halfL
        # ペナルティエリア 16.5 x 40.32 / ゴールエリア 5.5 x 18.32
        for depth, width in ((16.5, 40.32), (5.5, 18.32)):
            x1, x2 = sorted((gx, gx - s * depth))
            d.rectangle([g.X(x1), g.Y(width / 2), g.X(x2), g.Y(-width / 2)], outline=WHITE, width=3)
        px = gx - s * 11
        d.ellipse([g.X(px) - 3, g.Y(0) - 3, g.X(px) + 3, g.Y(0) + 3], fill=WHITE)
        a = math.acos(5.5 / 9.15)
        if s == 1:
            d.arc([g.X(px) - r, g.Y(0) - r, g.X(px) + r, g.Y(0) + r],
                  math.degrees(math.pi - a), math.degrees(math.pi + a), fill=WHITE, width=3)
        else:
            d.arc([g.X(px) - r, g.Y(0) - r, g.X(px) + r, g.Y(0) + r],
                  math.degrees(-a), math.degrees(a), fill=WHITE, width=3)
        # ゴール 幅7.32m、ライン外へ2m
        gx_px = g.X(gx)
        x1 = gx_px if s == 1 else gx_px - 2 * g.scale
        d.rectangle([x1, g.Y(3.66), x1 + 2 * g.scale, g.Y(-3.66)], fill=WHITE)
        # コーナーアーク 半径1m
        for cy in (halfW, -halfW):
            vx, vy = -s, (1 if cy > 0 else -1)
            a_h, a_v = math.atan2(0, vx), math.atan2(vy, 0)
            diff = a_v - a_h
            while diff > math.pi: diff -= 2 * math.pi
            while diff < -math.pi: diff += 2 * math.pi
            pts = [(g.X(gx) + math.cos(a_h + diff * i / 12) * g.scale,
                    g.Y(cy) + math.sin(a_h + diff * i / 12) * g.scale) for i in range(13)]
            d.line(pts, fill=WHITE, width=3)
    focus = meta["home"] if meta["focusSide"] == "home" else meta["away"]
    opp = meta["away"] if meta["focusSide"] == "home" else meta["home"]
    d.text((g.ox + 12, g.oy - 40), f"{focus} 攻撃 →", font=F17, fill=WHITE)
    t = f"{opp} ゴール"
    d.text((g.ox + g.pw - 12 - d.textlength(t, font=F17), g.oy - 40), t, font=F17, fill=WHITE)
    d.text((g.ox + 12, g.oy + 8), f"画面上＝{focus} 左／{opp} 右", font=F13, fill=WHITE)
    d.text((g.ox + 12, g.oy + g.ph - 24), f"画面下＝{focus} 右／{opp} 左", font=F13, fill=WHITE)
    t = f"実測座標（fmlens）｜ピッチ {g.L:.1f}m × {g.Wd:.1f}m"
    d.text((g.ox + g.pw - 12 - d.textlength(t, font=F13), g.oy + g.ph + 10), t, font=F13, fill=WHITE)


def clock_str(dt, tps=4):
    s = max(0, int(dt // tps))
    return f"{s // 60:02d}:{s % 60:02d}"


def parse_clock(text):
    m, s = text.split(":")
    return int(m) * 60 + int(s)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("data", help="replay-export.mjs / make-replay.mjs --json の出力JSON")
    ap.add_argument("out", help="出力mp4")
    ap.add_argument("--start", help="開始の試合時計 MM:SS")
    ap.add_argument("--end", help="終了の試合時計 MM:SS")
    ap.add_argument("--start-frame", type=int, help="開始フレーム")
    ap.add_argument("--seconds", type=float, help="開始からの試合時間（秒）")
    ap.add_argument("--speed", type=float, default=1.0, help="再生速度（試合時間/実時間）。既定1.0=リアルタイム")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--still-skip", action="store_true", help="静止区間を飛ばす（既定OFF。明示時のみ実時間より短くなる）")
    args = ap.parse_args()

    data = json.load(open(args.data))
    meta, players, frames = data["meta"], data["players"], data["frames"]
    n = meta["frameCount"]
    tps = meta.get("ticksPerSecond", 4)

    def frame_at_clock(sec):
        target = sec * tps
        lo, hi = 0, n - 1
        while lo < hi:
            mid = (lo + hi) // 2
            if frames["dt"][mid] < target: lo = mid + 1
            else: hi = mid
        return lo

    start = args.start_frame if args.start_frame is not None else \
        frame_at_clock(parse_clock(args.start)) if args.start else 0
    if args.end:
        end = frame_at_clock(parse_clock(args.end))
    elif args.seconds:
        end = min(n - 1, start + int(args.seconds * tps))
    else:
        end = n - 1
    if end <= start:
        sys.exit("end must be after start")

    g = Pitch(meta)
    focus_side = meta["focusSide"]

    # 局面判定（試作v3）: frames.poss の切り替わり = 奪回/喪失。
    # 線の消去は見た目の判定として切り替わりから7秒以内のみ
    # （試作v5、2026-12-13ユーザー指示）。集計の定義15秒は変更しない。
    # それ以降は保持/非保持（線ON）。poss=-1（不明）は直前の既知保持を継続する。
    TRANS_TICKS = 7 * tps
    phase_poss = []      # フレームごとの保持チーム (0=home, 1=away, -1=不明)
    phase_trans = []     # そのフレームがトランジション区間か
    _last_known, _change_dt = -1, None
    for i in range(n):
        p = frames["poss"][i]
        if p in (0, 1):
            if _last_known in (0, 1) and p != _last_known:
                _change_dt = frames["dt"][i]
            elif _last_known == -1:
                _change_dt = None  # 試合冒頭の初回確定は切り替わりとしない
            _last_known = p
        phase_poss.append(_last_known)
        phase_trans.append(_change_dt is not None
                           and frames["dt"][i] - _change_dt < TRANS_TICKS)

    def frame_map(fi):
        return {pi: pos for pi, pos in zip(frames["idx"][fi], frames["pos"][fi])}

    def is_still(fi):
        fj = min(fi + 8, n - 1)
        a, b = frames["ball"][fi], frames["ball"][fj]
        if math.hypot(b[0] - a[0], b[1] - a[1]) > 60:
            return False
        mb = frame_map(fj)
        for pi, pa in frame_map(fi).items():
            pb = mb.get(pi)
            if pb and math.hypot(pb[0] - pa[0], pb[1] - pa[1]) > 100:
                return False
        return True

    # 対応表（出場選手全員、番号順）
    roster_lines = []
    for side in ("home", "away"):
        lst = sorted((p for p in players if p["team"] == side), key=lambda p: p["number"])
        def surname(name):
            n = unicodedata.normalize("NFKD", name.split()[-1].replace("ł", "l").replace("Ł", "L"))
            return "".join(c for c in n if not unicodedata.combining(c))
        roster_lines.append(f"{meta[side]}: " + " ".join(
            f"{p['number']} {surname(p['name'])}" for p in lst))
    pos_only = [p["name"] for p in players if p["numberSource"] != "shirt"]
    # v8: 注記は下部バーの1行から、ピッチ左下の凡例ブロックへ移設した。

    def draw(playhead):
        img = Image.new("RGB", (W, TOP_BAR + H + BOT_BAR), NAVY)
        d = ImageDraw.Draw(img, "RGBA")
        fi = max(0, min(int(playhead), n - 1))
        fj = min(fi + 1, n - 1)
        k = max(0.0, min(1.0, playhead - fi))
        period = frames["per"][fi]
        # ピッチ部分: 要素ストックの全面ピッチ (105x68m) で描く
        pitch = Image.new("RGBA", (W, H), GRASS_A + (255,))
        pd = ImageDraw.Draw(pitch, "RGBA")
        # v9: ピッチは左端のブロック列を避けて右へ寄せ、残りの全面を使う
        scale = min((W - LEFT_COL - 8) / 105, (H - 16) / 68)
        T = stock.Transform(LEFT_COL + (W - LEFT_COL - 105 * scale) / 2,
                            (H - 68 * scale) / 2, scale)
        stock.draw_pitch(pd, T)
        focus = meta["home"] if meta["focusSide"] == "home" else meta["away"]
        opp = meta["away"] if meta["focusSide"] == "home" else meta["home"]
        # v9: 文字情報は全て左端の1列のブロック（塊）へ集約する
        # （上から: 試合情報／向き／凡例／情報／対応表）。右側には置かない。
        def short(name):
            return (name.replace("マイナビ", "").replace("レディース", "")
                        .replace("神奈川相模原", ""))
        def draw_block(lines, y, size0=17):
            size = size0
            while size > 10 and max(pd.textlength(s, font=font(size)) for s in lines) > LEFT_COL - 28:
                size -= 1
            f = font(size)
            bw = max(pd.textlength(s, font=f) for s in lines) + 20
            bh = len(lines) * (size + 6) + 14
            pd.rectangle([8, y, 8 + bw, y + bh], fill=(11, 37, 53, 205),
                         outline=GOLD + (255,), width=2)
            for i, s in enumerate(lines):
                pd.text((18, y + 7 + i * (size + 6)), s, font=f, fill=PAPER)
            return y + bh + 8
        # 試合情報ブロック（旧・上部バーのタイトルを移設）
        _score = frames["score"][fi]
        _period_label = "前半" if period == 1 else "後半" if period == 2 else "終了"
        _poss = frames["poss"][fi]
        _poss_name = meta["home"] if _poss == 0 else meta["away"] if _poss == 1 else "—"
        _focus_poss = phase_poss[fi] == (0 if focus_side == "home" else 1)
        if phase_trans[fi]:
            _phase_label = "攻撃トランジション" if _focus_poss else "守備トランジション"
        else:
            _phase_label = "保持" if _focus_poss else "非保持"
        _by = 10
        _by = draw_block([f"{_period_label} {clock_str(frames['dt'][fi], tps)}",
                          f"{short(meta['home'])} {_score[0]} - {_score[1]} {short(meta['away'])}",
                          f"保持: {short(_poss_name)}",
                          f"局面: {_phase_label}（ノジマ基準）",
                          f"再生 x{args.speed:g}"
                          + ("（リアルタイム）" if args.speed == 1.0 and not args.still_skip else "")], _by)
        _by = draw_block([f"{short(focus)} 攻撃 →",
                          f"画面上＝{short(focus)}左／{short(opp)}右",
                          f"画面下＝{short(focus)}右／{short(opp)}左"], _by)
        legend = ["ボロノイ図＝各選手の支配領域",
                  "薄線＝ラインの横のつながり",
                  "（トランジション中は消去・7秒）",
                  "両手＝身体の向き",
                  "数字＝実背番号（fmlens）" if not pos_only
                  else "数字＝実背番号（一部は位置番号）"]
        _by = draw_block(legend, _by)
        _by = draw_block(["実測座標（fmlens）",
                          f"実ピッチ {g.L:.1f}m × {g.Wd:.1f}m",
                          "試作v9・1080p／レイアウト改良2"], _by)
        # 対応表ブロック（旧・下部バーを移設）: 幅に合わせて折り返す
        def wrap_roster(line, size):
            f = font(size)
            out, cur = [], ""
            for w_ in line.split(" "):
                t = (cur + " " + w_).strip()
                if cur and pd.textlength(t, font=f) > LEFT_COL - 28:
                    out.append(cur); cur = w_
                else:
                    cur = t
            if cur:
                out.append(cur)
            return out
        roster_wrapped = []
        for line in roster_lines:
            roster_wrapped += wrap_roster(line, 13)
        draw_block(roster_wrapped, _by, size0=13)
        direction = meta["dirP1"] if period == 1 else -meta["dirP1"]
        def to_stock(x_cm, y_cm):
            # fmlens相対位置を保ち、ストックのメートル座標 (x 0..105, y 0..68) へ
            return ((y_cm / 100 * direction + g.halfL) / (2 * g.halfL) * 105,
                    (g.halfW + x_cm / 100 * direction) / (2 * g.halfW) * 68)
        # 補間 (2026-12-13): 位置は前後4フレームの Catmull-Rom で滑らかに
        # つなぎ、30fps の中間フレームを生成する。4点そろわない選手
        # (出場/交代の端) は線形補間に落とす。角度は最短弧で補間する。
        def cr(p0, p1, p2, p3, t):
            return 0.5 * ((2 * p1) + (-p0 + p2) * t
                          + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                          + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t)
        maps = [frame_map(max(0, fi - 1)), frame_map(fi), frame_map(fj),
                frame_map(min(n - 1, fj + 1))]
        def ang_map(f):
            if "ang" not in frames:
                return {}
            return {pi: a for pi, a in zip(frames["idx"][f], frames["ang"][f])}
        ang_a, ang_b = ang_map(fi), ang_map(fj)
        map_a, map_b = maps[1], maps[2]
        holder = frames["holder"][fi]
        entries = []
        for pi in sorted(set(map_a) | set(map_b)):
            a, b = map_a.get(pi), map_b.get(pi)
            pts = [m.get(pi) for m in maps]
            if all(p is not None for p in pts):
                x = cr(pts[0][0], pts[1][0], pts[2][0], pts[3][0], k)
                y = cr(pts[0][1], pts[1][1], pts[2][1], pts[3][1], k)
            elif a and b:
                x = a[0] + (b[0] - a[0]) * k; y = a[1] + (b[1] - a[1]) * k
            elif a:
                x, y = a
            else:
                x, y = b
            pos = to_stock(x, y)
            pl = players[pi]
            is_focus = pl["team"] == focus_side
            # 身体の向き: angle (度、0=ファイル+y・時計回り、ベクトル
            # (sin, cos)) を画面ベクトルへ変換する。画面では
            # dx ∝ cos*d, dy ∝ sin*d (d は攻撃方向係数、to_stock と同じ)。
            facing = None
            aa, ab = ang_a.get(pi, -1), ang_b.get(pi, -1)
            if aa >= 0 and ab >= 0:
                diff = (ab - aa + 540) % 360 - 180
                theta = math.radians(aa + diff * k)
            elif aa >= 0 or ab >= 0:
                theta = math.radians(aa if aa >= 0 else ab)
            else:
                theta = None
            if theta is not None:
                facing = math.atan2(math.sin(theta) * direction,
                                    math.cos(theta) * direction)
            entries.append((pi, pos, facing, pl, is_focus))
        # 試作v6) ボロノイ図: 全選手の位置（ストック座標 m）から各選手の
        # 支配領域（最も近い範囲）を計算し、ピッチ矩形で切り取って
        # チーム色の半透明で塗り、境界を白線で描く（選手・ボールの下）。
        def _clip_rect(poly, x0, y0, x1, y1):
            def clip(poly, inside, intersect):
                if not poly:
                    return poly
                out = []
                prev = poly[-1]
                pin = inside(prev)
                for cur in poly:
                    cin = inside(cur)
                    if cin:
                        if not pin:
                            out.append(intersect(prev, cur))
                        out.append(cur)
                    elif pin:
                        out.append(intersect(prev, cur))
                    prev, pin = cur, cin
                return out
            poly = clip(poly, lambda p: p[0] >= x0,
                        lambda a, b: (x0, a[1] + (b[1] - a[1]) * (x0 - a[0]) / (b[0] - a[0]) if b[0] != a[0] else a[1]))
            poly = clip(poly, lambda p: p[0] <= x1,
                        lambda a, b: (x1, a[1] + (b[1] - a[1]) * (x1 - a[0]) / (b[0] - a[0]) if b[0] != a[0] else a[1]))
            poly = clip(poly, lambda p: p[1] >= y0,
                        lambda a, b: (a[0] + (b[0] - a[0]) * (y0 - a[1]) / (b[1] - a[1]) if b[1] != a[1] else a[0], y0))
            poly = clip(poly, lambda p: p[1] <= y1,
                        lambda a, b: (a[0] + (b[0] - a[0]) * (y1 - a[1]) / (b[1] - a[1]) if b[1] != a[1] else a[0], y1))
            return poly
        if len(entries) >= 4:
            pts = [e[1] for e in entries]
            # 端のセルを有限化するため、ピッチ矩形の4辺で鏡像点を追加
            ext = list(pts)
            for (px_, py_) in pts:
                ext += [(-px_, py_), (210 - px_, py_), (px_, -py_), (px_, 136 - py_)]
            try:
                vor = Voronoi(ext)
                cells = []
                for ei, e in enumerate(entries):
                    region = vor.regions[vor.point_region[ei]]
                    if not region or -1 in region:
                        continue
                    poly = [tuple(vor.vertices[v]) for v in region]
                    poly = _clip_rect(poly, 0, 0, 105, 68)
                    if len(poly) < 3:
                        continue
                    cells.append(([T.pt(p) for p in poly], e))
                def _draw_vor(od):
                    for spoly, e in cells:
                        fillc = (133, 151, 178, 66) if e[4] else (196, 147, 99, 66)
                        od.polygon(spoly, fill=fillc)
                    # v9: 保持者セルの太線強調は外し、全セル同じ白線で描く
                    # （2026-12-13ユーザー指示）
                    for spoly, e in cells:
                        od.line(spoly + [spoly[0]], fill=(255, 255, 255, 120), width=2)
                stock._overlay(pd, _draw_vor)
            except Exception:
                pass
        # 試作v3) 横のつながりの薄線は局面連動: トランジション区間は
        # 消し、保持チームは保持時陣形、非保持チームは非保持時陣形の
        # ライン構成で、ライン内に横座標 (ストック座標の y) 順に隣同士を
        # 薄線で結ぶ (選手の下に描く)。
        def line_of(pl, in_possession):
            if pl["isGK"]:
                return None
            nm = pl["name"]
            table = LINES_IP if in_possession else LINES_OOP
            for key, ln in table.get(pl["team"], {}).items():
                if key in nm:
                    return ln
            posn = pl["position"]
            if posn.startswith(("DC", "DL", "DR", "WB")):
                return "DEF"
            if posn.startswith(("DM", "MC", "ML", "MR")):
                return "MID"
            if posn.startswith(("AM", "ST")):
                return "FWD"
            return None
        if not phase_trans[fi]:  # 試作v7: ボロノイと両立（トランジション中は消去、見た目の判定7秒）
            poss_team = "home" if phase_poss[fi] == 0 else \
                "away" if phase_poss[fi] == 1 else None
            groups = {}
            for pi, pos, facing, pl, is_focus in entries:
                ln = line_of(pl, pl["team"] == poss_team)
                if ln:
                    groups.setdefault((pl["team"], ln), []).append(pos)
            for (team, ln), pts in groups.items():
                if len(pts) < 2:
                    continue
                pts = sorted(pts, key=lambda p: p[1])
                col = (198, 214, 228, 150) if team == focus_side else (224, 188, 128, 150)
                pd.line([T.pt(p) for p in pts], fill=col, width=3)
        # 試作1) 身体の向きは「両手」で表す: 肩口から向きの左右斜め前へ
        # 腕を出し、先端に手の丸を描く (白縁→地色の順で重ねる)。
        def draw_hands(cx, cy, facing, fill):
            # v2 (2026-12-13): ユーザー指摘「手が狭い」を受けて、ネット事例を
            # 参考に腕の付け根と開きを人体比率へ寄せた。前回は肩口±8px・
            # 先端 (前18, 横±14) で腕が前方約22°の狭いV字だった。
            # 参考: (a) Arbués-Sangüesa et al. (ICIP 2020) — 身体の向きは
            # 上半身の法線で、肩ラインはその垂直方向。腕は肩から肩ライン
            # 方向へ出すのが自然。(b) OpenPose (CMU) のスティック
            # フィギュア描画 — 肩関節を左右に置き腕を横へ伸ばす。
            # (c) 人体比率 (肩幅2〜3頭身幅、腕は肩関節から横へ)。
            # 変更: 肩口を向きと垂直に±10px (アイコン半径11の縁=肩幅)、
            # 手先は (前+7, 横±25) で開き半角約74°、手の間隔は約50px
            # (アイコン直径の約2.3倍)。腕は真横より少し前へ倒し、
            # 前方向がどちらかも同時に読めるようにする。
            # v4 (2026-12-13): ユーザー指示「腕をもう少し短くして」を受け、
            # 開き (腕ベクトルの角度) はそのままに長さだけを約0.65倍へ。
            # 腕ベクトル (前6, 横15) → (前3.9, 横9.8)、長さ約16.2px→約10.5px。
            # 手先は (前+5, 横±20)、手の間隔は約50px→約40px。
            ux, uy = math.cos(facing), math.sin(facing)
            px, py = -uy, ux
            for s in (1, -1):
                bx, by = cx + ux * 1 + px * 12.5 * s, cy + uy * 1 + py * 12.5 * s
                tx, ty = cx + ux * 6 + px * 25 * s, cy + uy * 6 + py * 25 * s
                pd.line([bx, by, tx, ty], fill=WHITE, width=8)
                pd.line([bx, by, tx, ty], fill=fill, width=5)
                pd.ellipse([tx - 5, ty - 5, tx + 5, ty + 5], fill=fill, outline=WHITE, width=1)
        for pi, pos, facing, pl, is_focus in entries:
            if pi == holder:
                cx, cy = T.pt(pos)
                pd.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], outline=WHITE, width=3)
            fill = GOLD if pl["isGK"] else STEEL if is_focus else NAVY
            edge = NAVY if (pl["isGK"] or is_focus) else GOLD
            stock.draw_player(pd, T, pos, fill, edge, pl["number"],
                              NAVY if (pl["isGK"] or is_focus) else PAPER, F11, radius=14,
                              facing=None)
            if facing is not None:
                cx, cy = T.pt(pos)
                draw_hands(cx, cy, facing, fill)
        balls = [frames["ball"][max(0, fi - 1)], frames["ball"][fi],
                 frames["ball"][fj], frames["ball"][min(n - 1, fj + 1)]]
        bx = cr(balls[0][0], balls[1][0], balls[2][0], balls[3][0], k)
        by = cr(balls[0][1], balls[1][1], balls[2][1], balls[3][1], k)
        bz = cr(balls[0][2], balls[1][2], balls[2][2], balls[3][2], k) / 100
        stock.draw_ball(pd, T, to_stock(bx, by), air=min(max(bz, 0) / 3, 1))
        img.paste(pitch, (0, TOP_BAR), pitch)
        # v9: 上部バー（タイトル）と下部バー（対応表）は廃止。
        # 情報束はピッチ描画時に左端のブロック列へ描き済み。
        return img

    if args.speed <= 0:
        sys.exit("--speed must be positive")
    match_seconds = (frames["dt"][end] - frames["dt"][start]) / tps
    print(f"scene match-clock {match_seconds:.1f}s, speed x{args.speed:g}, "
          f"still-skip {'ON' if args.still_skip else 'OFF'}, "
          f"expected playback {match_seconds / args.speed:.1f}s"
          + (" (shorter with still-skip)" if args.still_skip else ""))
    out_h = TOP_BAR + H + BOT_BAR
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{out_h}",
         "-r", str(args.fps), "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium",
         "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart", args.out],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # 再生フレーム列: 1実秒 = speed 試合秒 = speed*tps フレーム進む
    step = args.speed * tps / args.fps
    playhead = float(start)
    count = 0
    while playhead <= end:
        proc.stdin.write(draw(playhead).tobytes())
        count += 1
        playhead += step
        if args.still_skip:
            fi = int(playhead)
            while fi < end and is_still(fi):
                fi += 4
                playhead = float(fi)
                if not is_still(fi):
                    break
    proc.stdin.close()
    proc.wait()
    print(f"wrote {args.out}: {count} frames, {count / args.fps:.1f}s, "
          f"match {clock_str(frames['dt'][start], tps)}-{clock_str(frames['dt'][end], tps)}, "
          f"speed x{args.speed}, rc={proc.returncode}")


if __name__ == "__main__":
    main()

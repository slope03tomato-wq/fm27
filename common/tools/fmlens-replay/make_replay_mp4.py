#!/usr/bin/env python3
"""fmlens再生データJSONから、リリのアニメーションと同じフォーマットでmp4を作る。

フォーマット: 全22選手が動く / 小さいアイコン (半径11px) / アイコン内は背番号
(実番号が無い選手はポジション番号で、対応表と注記を下部バーに表示) /
ピッチ色背景 / 黄色ボール / フレーム間補間 / 静止区間スキップ (任意) /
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
for _cand in (os.path.join(_here, "..", "..", "files", "assets"),
              os.path.join(_here, "..", "..", "common", "assets"),
              os.path.join(_here, "..", "..", "github-export", "fm27", "common", "assets")):
    if os.path.exists(os.path.join(_cand, "pitch.py")):
        sys.path.insert(0, os.path.normpath(_cand)); break
import pitch as stock
from PIL import Image, ImageDraw, ImageFont

W, H = 1120, 800          # ピッチ描画キャンバス (HTMLプレイヤーと同じ)
TOP_BAR, BOT_BAR = 54, 86 # スコア/時計バー、対応表バー
NAVY = (11, 37, 53); STEEL = (133, 151, 178); GOLD = (196, 147, 99)
BALL = (255, 212, 0); WHITE = (255, 255, 255); PAPER = (238, 242, 246)
MUTED = (185, 198, 212); GRASS_A = (23, 74, 42); GRASS_B = (30, 92, 52)
F_SANS = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
F_SERIF = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
def font(size, serif=False):
    return ImageFont.truetype(F_SERIF if serif else F_SANS, size)
F11, F12, F13, F15, F17, F20 = font(11), font(12), font(13), font(15), font(17), font(20)


class Pitch:
    """実寸 (m) -> 画面座標。横: 右がfocusチームの相手ゴール、縦: 上がfocusチームの左。"""
    def __init__(self, meta):
        self.halfL, self.halfW = meta["halfL"], meta["halfW"]
        self.L, self.Wd = self.halfL * 2, self.halfW * 2
        margin_x, top, bottom = 52, 58, 44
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
    ap.add_argument("--fps", type=int, default=20)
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
    note = ("※アイコン内の数字は実背番号（fmlensメタデータ）" if not pos_only else
            "※実背番号が確認できない選手（" + "、".join(pos_only) + "）はポジション番号で表示")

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
        scale = min(g.pw / 105, g.ph / 68)
        T = stock.Transform((W - 105 * scale) / 2, g.oy + (g.ph - 68 * scale) / 2, scale)
        stock.draw_pitch(pd, T)
        focus = meta["home"] if meta["focusSide"] == "home" else meta["away"]
        opp = meta["away"] if meta["focusSide"] == "home" else meta["home"]
        pd.text((T.x(0) + 12, T.y(0) - 40), f"{focus} 攻撃 →", font=F17, fill=WHITE)
        t = f"{opp} ゴール"
        pd.text((T.x(105) - 12 - pd.textlength(t, font=F17), T.y(0) - 40), t, font=F17, fill=WHITE)
        pd.text((T.x(0) + 12, T.y(0) + 8), f"画面上＝{focus} 左／{opp} 右", font=F13, fill=WHITE)
        pd.text((T.x(0) + 12, T.y(68) - 24), f"画面下＝{focus} 右／{opp} 左", font=F13, fill=WHITE)
        t = f"実測座標（fmlens）｜実ピッチ {g.L:.1f}m × {g.Wd:.1f}m → 要素ストック全面ピッチ"
        pd.text((T.x(105) - 12 - pd.textlength(t, font=F13), T.y(68) + 10), t, font=F13, fill=WHITE)
        direction = meta["dirP1"] if period == 1 else -meta["dirP1"]
        def to_stock(x_cm, y_cm):
            # fmlens相対位置を保ち、ストックのメートル座標 (x 0..105, y 0..68) へ
            return ((y_cm / 100 * direction + g.halfL) / (2 * g.halfL) * 105,
                    (g.halfW + x_cm / 100 * direction) / (2 * g.halfW) * 68)
        map_a, map_b = frame_map(fi), frame_map(fj)
        holder = frames["holder"][fi]
        for pi in sorted(set(map_a) | set(map_b)):
            a, b = map_a.get(pi), map_b.get(pi)
            if a and b:
                x = a[0] + (b[0] - a[0]) * k; y = a[1] + (b[1] - a[1]) * k
            elif a:
                x, y = a
            else:
                x, y = b
            pos = to_stock(x, y)
            pl = players[pi]
            is_focus = pl["team"] == focus_side
            if pi == holder:
                cx, cy = T.pt(pos)
                pd.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], outline=WHITE, width=2)
            fill = GOLD if pl["isGK"] else STEEL if is_focus else NAVY
            edge = NAVY if (pl["isGK"] or is_focus) else GOLD
            stock.draw_player(pd, T, pos, fill, edge, pl["number"],
                              NAVY if (pl["isGK"] or is_focus) else PAPER, F11, radius=11)
        ba, bb = frames["ball"][fi], frames["ball"][fj]
        bx = ba[0] + (bb[0] - ba[0]) * k; by = ba[1] + (bb[1] - ba[1]) * k
        bz = (ba[2] + (bb[2] - ba[2]) * k) / 100
        stock.draw_ball(pd, T, to_stock(bx, by), air=min(max(bz, 0) / 3, 1))
        img.paste(pitch, (0, TOP_BAR), pitch)
        # 上部バー: スコア・時計・保持
        score = frames["score"][fi]
        period_label = "前半" if period == 1 else "後半" if period == 2 else "終了"
        poss = frames["poss"][fi]
        poss_name = meta["home"] if poss == 0 else meta["away"] if poss == 1 else "—"
        title = (f"{period_label} {clock_str(frames['dt'][fi], tps)}｜"
                 f"{meta['home']} {score[0]} - {score[1]} {meta['away']}｜保持: {poss_name}"
                 f"｜再生 x{args.speed:g}" + ("（リアルタイム）" if args.speed == 1.0 and not args.still_skip else ""))
        tsize = 20
        while tsize > 12 and d.textlength(title, font=font(tsize)) > W - 24:
            tsize -= 1
        tf = font(tsize)
        d.text(((W - d.textlength(title, font=tf)) / 2, 14), title, font=tf, fill=PAPER)
        d.line([0, TOP_BAR - 2, W, TOP_BAR - 2], fill=GOLD, width=2)
        # 下部バー: 対応表と注記
        y0 = TOP_BAR + H
        d.line([0, y0, W, y0], fill=GOLD, width=2)
        for i, line in enumerate(roster_lines):
            size = 12
            while size > 8 and d.textlength(line, font=font(size)) > W - 24:
                size -= 1
            f = font(size)
            d.text(((W - d.textlength(line, font=f)) / 2, y0 + 8 + i * 22), line, font=f, fill=PAPER)
        d.text(((W - d.textlength(note, font=F12)) / 2, y0 + 54), note, font=F12, fill=MUTED)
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

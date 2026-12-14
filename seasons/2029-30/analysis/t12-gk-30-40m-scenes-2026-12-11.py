#!/usr/bin/env python3
"""T-12 他チームGK配球30〜40m・8本＋ノジマKitahara受け2本のfmlens実測再生。

母数は t12-receivers-by-distance-2026-12-11.json の明細そのまま（相手30〜40m
8/8本、全部左）。フォーマットは assets/animation-format.md 準拠:
全面ピッチ（fmlens実寸）・全22人・小アイコンに番号・大きい黄色ボール・
リアルタイム×1.0（章カード1秒のみ別）・90分制・攻撃方向矢印と左右ラベル。

左右の約束（検算つき）:
  集計座標 lx+ = そのチームの左、ay+ = 攻撃方向。
  各シーンは「蹴ったチームが画面右へ攻める」向きに統一する。右へ攻める
  チームの左は画面上なので、描画は screen_y = 中央 - lx*縮尺 とする
  （lx+＝左＝画面上）。生成時に (1) 8本全部の終点 lx>0 かつ描画yが中央より上、
  (2) 試合ごとの平均横位置で Kitahara(左WB,3) はノジマ基準 lx>0、
  Shimabukuro(右SB,17) は lx<0、を assert する。
番号: 実背番号が確認できる選手（長野戦再生HTMLのメタデータ＋浦和戦台本JSON、
選手IDで他試合へ移行）は実番号、未確認の相手選手は布陣順番号（スロット+1）とし
画面とレポートに明記する。実番号は捏造しない。

出力: .mp4 / .html（単体再生）/ -data.json / .md（シーン一覧と検算）/ 検算フレームPNG
再実行: python3 t12-gk-30-40m-scenes-2026-12-11.py [--no-mp4]
"""
import base64, gzip, json, math, pathlib, re, subprocess, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
import build_cross_ledger as B  # noqa: E402

STEM = "t12-gk-30-40m-scenes-2026-12-11"
SHORT = {"2029-08-26": "長野", "2029-09-01": "新潟", "2029-09-16": "ベレーザ",
         "2029-09-22": "大宮", "2029-10-13": "ジェフ", "2029-10-24": "浦和"}
KITAHARA, SHIMABUKURO = 2000333995, 2000231621
PRE, POST, CARD = 3.0, 4.0, 1.0   # 蹴る前/受けた後（秒、実時間）、章カード（秒）
FPS = 20

# ---------------------------------------------------------------- 番号・名前
def known_players():
    """選手ID -> (実背番号, 名前)。長野戦再生HTML（fmlensメタデータ由来）。"""
    html = (BASE / "data/2029-30/fmlens/replay-2029-08-26-nagano.html").read_text(encoding="utf-8")
    data = json.loads(gzip.decompress(base64.b64decode(re.search(r'DATA_B64\s*=\s*"([^"]+)"', html).group(1))))
    return {p["id"]: (p["shirt"], p["name"]) for p in data["players"] if p.get("numberSource") == "shirt"}

KNOWN = known_players()

def add_urawa_known(frames):
    lineup = json.loads((BASE / "matches/2029-10-24-urawa/fmlens-analysis.json")
                        .read_text(encoding="utf-8"))["lineup"]
    slot_pid = {}
    for f in frames[::500]:
        for p in f["players"]:
            slot_pid[p[0]] = p[1]
    for p in lineup:
        if p["slot"] in slot_pid:
            KNOWN[slot_pid[p["slot"]]] = (p["shirtNumber"], p["name"])

# ---------------------------------------------------------------- 抽出
def clock(dt):  # displayTick 4tick=1秒、90分制
    s = int(round(dt / 4)); return f"{s // 60}:{s % 60:02d}"

def extract():
    rows = json.loads((BASE / "t12-receivers-by-distance-2026-12-11.json")
                      .read_text(encoding="utf-8"))["rows"]
    opp = [r for r in rows if r["side"] == "相手" and r["band"] == "30〜40m"]
    assert len(opp) == 8 and all(r["end_lx"] > 0 for r in opp), "相手30〜40mは8本全部lx+（左）のはず"
    contrast = [r for r in rows if (r["date"], r["tick"]) in
                {("2029-08-26", 3860), ("2029-10-24", 10563)}]  # Kitahara受け
    assert len(contrast) == 2 and all(r["receiver_pid"] == KITAHARA for r in contrast)
    wanted = {}
    for i, r in enumerate(sorted(opp, key=lambda r: (r["date"], r["tick"]))):
        wanted.setdefault(r["date"], []).append((i + 1, "他チーム", r))
    for i, r in enumerate(sorted(contrast, key=lambda r: r["date"])):
        wanted.setdefault(r["date"], []).append((9 + i, "対照・ノジマ", r))

    matches = {m["date"]: m for m in B.collect_matches()}
    scenes, checks = [], {}
    for date in sorted(wanted, key=lambda d: d != "2029-10-24"):  # 浦和を先に読み番号表を揃える
        m = matches[date]
        frames, _ = B.parse(m["path"])
        frames = [f for f in frames if f["period"] < 3]
        if date == "2029-10-24":
            add_urawa_known(frames)
        B.ORIENT.clear()
        for period in (1, 2):  # ホームGKの平均yがある側がホームの守るゴール
            ys = [p[5] for f in frames[::200] if f["period"] == period
                  for p in f["players"] if p[0] == 0 and p[4]]
            if ys:
                B.ORIENT[period] = -1 if sum(ys) / len(ys) > 0 else 1
        sign = 1 if m["nojima"] == "home" else -1

        def nojima_xy(period, x, y):  # lx+ = ノジマ左、ay+ = ノジマ攻撃方向
            lx, ay = B.norm(period, x, y); return sign * lx, sign * ay

        # 検算: 既知選手の試合平均横位置（ノジマ基準）
        acc = {KITAHARA: [], SHIMABUKURO: []}
        for f in frames[::20]:
            for p in f["players"]:
                if p[4] and p[1] in acc:
                    acc[p[1]].append(nojima_xy(f["period"], p[3], p[5])[0])
        checks[date] = {str(k): round(sum(v) / len(v), 1) if v else None for k, v in acc.items()}
        if acc[KITAHARA]:
            assert sum(acc[KITAHARA]) > 0, (date, "Kitaharaが左(lx+)にいない")
        if acc[SHIMABUKURO]:
            assert sum(acc[SHIMABUKURO]) < 0, (date, "Shimabukuroが右(lx-)にいない")

        by_tick = {f["tick"]: i for i, f in enumerate(frames)}
        for num, group, r in wanted[date]:
            i, j = by_tick[r["tick"]], by_tick[r["completion_tick"]]
            s = 1 if r["team"] == m["nojima"] else -1  # 蹴ったチーム基準へ
            t0, t1 = frames[i]["displayTick"] - PRE * 4, frames[j]["displayTick"] + POST * 4
            win = [f for f in frames[max(0, i - 40):j + 60]
                   if t0 <= f["displayTick"] <= t1 and f["period"] == frames[i]["period"]]
            out_frames = []
            for f in win:
                players = []
                for p in f["players"]:
                    if not p[4]:
                        continue
                    lx, ay = nojima_xy(f["period"], p[3], p[5])
                    internal = p[0] - 18 if p[2] == "away" else p[0]
                    shirt, name = KNOWN.get(p[1], (None, None))
                    players.append(dict(slot=p[0], team=p[2], pid=p[1], gk=internal == 0,
                                        lx=round(s * lx, 2), ay=round(s * ay, 2),
                                        num=shirt if shirt else internal + 1,
                                        real=bool(shirt), name=name))
                blx, bay = nojima_xy(f["period"], f["ballX"] / 100, f["ballY"] / 100)
                out_frames.append(dict(dt=f["displayTick"], tick=f["tick"], players=players,
                                       ball=[round(s * blx, 2), round(s * bay, 2), f["ballZ"] / 100]))
            assert all(len(f["players"]) == 22 for f in out_frames), (date, r["tick"], "22人でない")
            kick_team = "ノジマ" if r["team"] == m["nojima"] else SHORT[date]
            gk = next(p for p in out_frames[0]["players"] if p["team"] == r["team"] and p["gk"])
            recv = next(p for p in out_frames[0]["players"] if p["pid"] == r["receiver_pid"])
            def label(p, role=None):
                return (f"{p['name']}（{p['num']}）" if p["name"]
                        else f"布陣順{p['num']}番" + (f"・{role}" if role else ""))
            scenes.append(dict(
                num=num, group=group, date=date, opponent=r["opponent"], short=SHORT[date],
                kick_team=kick_team, nojima_side=m["nojima"], kick_side=r["team"],
                tick=r["tick"], completion_tick=r["completion_tick"],
                kick_dt=frames[i]["displayTick"], comp_dt=frames[j]["displayTick"],
                clock=clock(frames[i]["displayTick"]), dist=r["dist"], fwd=r["fwd"], lat=r["lat"],
                start=[r["start_lx"], r["start_ay"]], end=[r["end_lx"], r["end_ay"]],
                lane=r["end_lane5"], third=r["end_third"], role=r["receiver"]["role"],
                gk_label=label(gk), recv_label=label(recv, r["receiver"]["role"]),
                gk_slot=gk["slot"], recv_slot=recv["slot"],
                unknown=sorted({p["team"] for p in out_frames[0]["players"] if not p["real"]}),
                halfL=round(frames[i]["halfL"], 3), halfW=round(frames[i]["halfW"], 3),
                frames=out_frames))
        print(date, "done", checks[date], flush=True)
    scenes.sort(key=lambda x: x["num"])
    for sc in scenes:  # 描画前の最終検算: 終点は左(lx+)＝画面上半分
        assert sc["end"][0] > 0 and pitch_xy(sc, *sc["end"])[1] < H / 2 + 60
    return scenes, checks

# ---------------------------------------------------------------- 描画（PIL）
W, H, TOP = 1280, 880, 142
NAVY, STEEL, GOLD, PITCH, LINE = (11, 37, 53), (133, 151, 178), (196, 147, 99), (23, 74, 42), (235, 240, 235)

def geom(sc):
    scale = min((W - 90) / (2 * sc["halfL"]), (H - TOP - 46) / (2 * sc["halfW"]))
    return scale, W / 2, TOP + (H - TOP - 20) / 2

def pitch_xy(sc, lx, ay):
    """ay+（攻撃）→画面右、lx+（左）→画面上。"""
    scale, cx, cy = geom(sc)
    return cx + ay * scale, cy - lx * scale

def fonts():
    from PIL import ImageFont
    sans = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
    bold = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
    import os
    if not os.path.exists(bold):
        bold = sans
    return {n: ImageFont.truetype(bold if b else sans, s) for n, s, b in
            [("title", 30, 1), ("sub", 20, 0), ("small", 17, 1), ("num", 14, 1), ("card", 38, 1), ("tag", 15, 1)]}

def draw_pitch(d, sc, F):
    hl, hw = sc["halfL"], sc["halfW"]
    x0, y0 = pitch_xy(sc, hw, -hl); x1, y1 = pitch_xy(sc, -hw, hl)
    d.rectangle([x0 - 14, y0 - 14, x1 + 14, y1 + 14], fill=PITCH)
    for k in range(10):  # 芝の縞
        a, _ = pitch_xy(sc, 0, -hl + 2 * hl * k / 10); b, _ = pitch_xy(sc, 0, -hl + 2 * hl * (k + 1) / 10)
        if k % 2:
            d.rectangle([a, y0, b, y1], fill=(27, 82, 47))
    def rect(lx1, ay1, lx2, ay2, **kw):
        a, b = pitch_xy(sc, lx1, ay1), pitch_xy(sc, lx2, ay2)
        d.rectangle([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])], **kw)
    def line(p, q, **kw):
        d.line([pitch_xy(sc, *p), pitch_xy(sc, *q)], **kw)
    rect(hw, -hl, -hw, hl, outline=LINE, width=2)
    line((hw, 0), (-hw, 0), fill=LINE, width=2)
    scale, cx, cy = geom(sc)
    d.ellipse([cx - 9.15 * scale, cy - 9.15 * scale, cx + 9.15 * scale, cy + 9.15 * scale], outline=LINE, width=2)
    for sgn in (-1, 1):
        rect(20.16, sgn * hl, -20.16, sgn * (hl - 16.5), outline=LINE, width=2)
        rect(9.16, sgn * hl, -9.16, sgn * (hl - 5.5), outline=LINE, width=2)
        rect(3.66, sgn * hl, -3.66, sgn * (hl + 1.2), outline=LINE, width=3)
        px, py = pitch_xy(sc, 0, sgn * (hl - 11))
        d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=LINE)
        a = math.degrees(math.acos(5.5 / 9.15))
        lo, hi = (180 - a, 180 + a) if sgn > 0 else (-a, a)
        d.arc([px - 9.15 * scale, py - 9.15 * scale, px + 9.15 * scale, py + 9.15 * scale],
              lo, hi, fill=LINE, width=2)
    d.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=LINE)

def interp(sc, dt):
    fs = sc["frames"]
    if dt <= fs[0]["dt"]:
        return fs[0]
    if dt >= fs[-1]["dt"]:
        return fs[-1]
    j = next(i for i in range(1, len(fs)) if fs[i]["dt"] >= dt)
    a, b = fs[j - 1], fs[j]
    t = 0 if b["dt"] == a["dt"] else (dt - a["dt"]) / (b["dt"] - a["dt"])
    bp = {p["slot"]: p for p in b["players"]}
    players = []
    for p in a["players"]:
        q = bp.get(p["slot"], p)
        players.append({**p, "lx": p["lx"] + (q["lx"] - p["lx"]) * t,
                        "ay": p["ay"] + (q["ay"] - p["ay"]) * t})
    return dict(dt=dt, players=players,
                ball=[a["ball"][k] + (b["ball"][k] - a["ball"][k]) * t for k in range(3)])

def header(d, sc, F, dt=None):
    d.rectangle([0, 0, W, 110], fill=NAVY)
    d.line([0, 110, W, 110], fill=GOLD, width=3)
    d.text((24, 10), f"{sc['num']}/10  {sc['group']}｜{sc['date']} {sc['short']}戦  {sc['clock']}",
           font=F["title"], fill=(255, 255, 255))
    d.text((24, 52), f"{sc['kick_team']}GK {sc['gk_label']} → {sc['recv_label']}　"
                     f"{sc['dist']:.1f}m（前進{sc['fwd']:.1f}・横{sc['lat']:.1f}）→ {sc['kick_team']}の{sc['lane']}",
           font=F["sub"], fill=(220, 228, 238))
    if dt is not None:
        d.text((W - 24, 12), f"{clock(dt)}　×1.0", font=F["title"], fill=GOLD, anchor="ra")
    note = "相手＝布陣順番号" if sc["unknown"] else "数字は実背番号"
    d.text((W - 24, 56), note, font=F["small"], fill=STEEL, anchor="ra")

def render(sc, F, dt, card=False):
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (W, H), NAVY); d = ImageDraw.Draw(img)
    header(d, sc, F, None if card else dt)
    draw_pitch(d, sc, F)
    other = "ノジマ" if sc["kick_team"] != "ノジマ" else sc["short"]
    d.text((W / 2, 114), f"画面上 ＝ {sc['kick_team']}の左（{other}の右）", font=F["small"],
           fill=(255, 224, 150), anchor="ma")
    d.text((W / 2, H - 26), f"画面下 ＝ {sc['kick_team']}の右（{other}の左）　　　{sc['kick_team']}攻撃 →",
           font=F["small"], fill=(255, 224, 150), anchor="ma")
    f = interp(sc, dt)
    if dt >= sc["kick_dt"]:  # 配球の弦（蹴った後だけ）
        a, b = pitch_xy(sc, *sc["start"]), pitch_xy(sc, *sc["end"])
        for k in range(0, 40, 2):
            p = [a[i] + (b[i] - a[i]) * k / 40 for i in (0, 1)]
            q = [a[i] + (b[i] - a[i]) * (k + 1) / 40 for i in (0, 1)]
            d.line([tuple(p), tuple(q)], fill=(255, 212, 0), width=2)
    for p in f["players"]:
        x, y = pitch_xy(sc, p["lx"], p["ay"]); r = 12
        if p["slot"] in (sc["gk_slot"], sc["recv_slot"]):
            d.ellipse([x - r - 5, y - r - 5, x + r + 5, y + r + 5], outline=(255, 212, 0), width=3)
        fill = (240, 190, 70) if p["gk"] else STEEL if p["team"] == sc["nojima_side"] else (16, 45, 68)
        edge = NAVY if p["team"] == sc["nojima_side"] or p["gk"] else GOLD
        d.ellipse([x - r, y - r, x + r, y + r], fill=fill, outline=edge, width=2)
        d.text((x, y), str(p["num"]), font=F["num"], anchor="mm",
               fill=NAVY if (p["gk"] or p["team"] == sc["nojima_side"]) else (255, 255, 255))
        if p["slot"] == sc["recv_slot"]:
            d.text((x, y + 26 if y < 190 else y - 24), "受け手", font=F["tag"], fill=(255, 224, 150), anchor="mm")
        if p["slot"] == sc["gk_slot"]:
            d.text((x, y - 24), "GK", font=F["tag"], fill=(255, 224, 150), anchor="mm")
    bx, by = pitch_xy(sc, f["ball"][0], f["ball"][1])
    lift = min(f["ball"][2], 6) * 4
    d.ellipse([bx - 7, by - 3, bx + 7, by + 3], fill=(10, 40, 22))
    d.ellipse([bx - 9, by - lift - 9, bx + 9, by - lift + 9], fill=(255, 212, 0), outline=(30, 30, 30), width=2)
    d.ellipse([bx - 3, by - lift - 3, bx + 3, by - lift + 3], fill=(30, 30, 30))
    d.text((24, H - 26), "水色=ノジマ 紺=相手 金=GK", font=F["small"], fill=STEEL)
    if card:
        d.rectangle([W/2 - 470, H/2 - 78, W/2 + 470, H/2 + 78], fill=NAVY, outline=GOLD, width=3)
        d.text((W/2, H/2 - 52), f"シーン{sc['num']}　{sc['date']} {sc['short']}戦 {sc['clock']}",
               font=F["card"], fill=(255, 255, 255), anchor="ma")
        d.text((W/2, H/2 + 2), f"{sc['kick_team']}GK → {sc['recv_label']}　{sc['dist']:.1f}m",
               font=F["sub"], fill=(220, 228, 238), anchor="ma")
        d.text((W/2, H/2 + 36), f"行き先は{sc['kick_team']}から見て左（{sc['lane']}）＝画面上　攻撃 →",
               font=F["sub"], fill=(255, 224, 150), anchor="ma")
    return img

def make_mp4(scenes, F):
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo",
                             "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
                             str(BASE / f"{STEM}.mp4")], stdin=subprocess.PIPE)
    total = 0
    for sc in scenes:
        card = render(sc, F, sc["frames"][0]["dt"], card=True).tobytes()
        for _ in range(int(CARD * FPS)):
            proc.stdin.write(card); total += 1
        t0, t1 = sc["frames"][0]["dt"], sc["frames"][-1]["dt"]
        n = int(round((t1 - t0) / 4 * FPS))
        for k in range(n + 1):
            proc.stdin.write(render(sc, F, t0 + (t1 - t0) * k / n).tobytes()); total += 1
        print("scene", sc["num"], f"{(t1-t0)/4:.1f}s realtime", flush=True)
    proc.stdin.close(); proc.wait()
    assert proc.returncode == 0
    return total / FPS

# ---------------------------------------------------------------- HTML
def make_html(scenes, checks):
    tpl = (BASE / f"{STEM}.template.html").read_text(encoding="utf-8")
    data = json.dumps(dict(scenes=scenes, checks=checks), ensure_ascii=False)
    (BASE / f"{STEM}.html").write_text(tpl.replace("__DATA__", data), encoding="utf-8")

if __name__ == "__main__":
    if "--from-data" in sys.argv:  # 描画だけ直すとき（fmlens再読なし）
        _d = json.loads((BASE / f"{STEM}-data.json").read_text(encoding="utf-8"))
        scenes, checks = _d["scenes"], _d["checks"]
    else:
        scenes, checks = extract()
    F = fonts()
    (BASE / f"{STEM}-data.json").write_text(json.dumps(
        dict(scenes=scenes, checks=checks), ensure_ascii=False), encoding="utf-8")
    # 検算フレーム: 各シーン「受けた瞬間」の一覧
    from PIL import Image
    shots = [render(sc, F, sc["comp_dt"]) for sc in scenes]
    sheet = Image.new("RGB", (W // 2 * 2, H // 2 * 5), NAVY)
    for i, s in enumerate(shots):
        sheet.paste(s.resize((W // 2, H // 2)), ((i % 2) * W // 2, (i // 2) * H // 2))
    sheet.save(BASE / f"{STEM}-check.png")
    make_html(scenes, checks)
    dur = None
    if "--no-mp4" not in sys.argv:
        dur = make_mp4(scenes, F)
    lines = []
    for sc in scenes:
        lines.append(f"| {sc['num']} | {sc['group']} | {sc['date']} {sc['short']}戦 {sc['clock']} | "
                     f"{sc['kick_team']}GK {sc['gk_label']} → {sc['recv_label']} | {sc['dist']:.1f}m"
                     f"（前進{sc['fwd']:.1f}・横{sc['lat']:.1f}） | {sc['kick_team']}から見て**左**"
                     f"・{sc['lane']}（終点 lx {sc['end'][0]:+.1f}m、画面上） |")
    chk = "\n".join(f"- {d}: Kitahara平均 lx {v[str(KITAHARA)]:+}m（左）／"
                    f"Shimabukuro平均 lx {v[str(SHIMABUKURO)]:+}m（右）"
                    for d, v in sorted(checks.items())
                    if v[str(KITAHARA)] is not None and v[str(SHIMABUKURO)] is not None)
    md = f"""# T-12 他チームGK配球30〜40m・8本の実測再生（2026-12-11）

他チームGK配球30〜40mが8/8本全部左、という集計
（`t12-receivers-by-distance-2026-12-11.md`）を、実際のシーンで見るための
fmlens実測再生。ピッチ図の左右反転が一度あったため、左右は生成時に機械検算した。

- 動画 `{STEM}.mp4`{f"（{dur:.0f}秒）" if dur else ""}／単体HTML `{STEM}.html`／
  生成スクリプト `{STEM}.py`／抽出データ `{STEM}-data.json`／
  受けた瞬間10シーン一覧 `{STEM}-check.png`
- 形式は `assets/animation-format.md` 準拠: 全面ピッチ（fmlens実寸）、全22人、
  小アイコンに番号、大きい黄色ボール（影つき）、リアルタイム×1.0
  （各シーン冒頭の章カード1秒のみ別）、90分制、攻撃方向矢印と左右ラベル。
  各シーンは蹴る3秒前から受けて4秒後まで。蹴った後は配球の弦を黄色破線で残す。
- 番号: 実背番号が確認できる選手（ノジマ全員、長野・浦和）は実番号。
  新潟・ベレーザ・大宮・ジェフの相手選手は手持ちの名簿に実背番号が無いため
  **布陣順番号（スロット+1）**で、画面右上にも明記した。実番号は捏造していない。

## 左右の約束と検算

集計座標は lx+＝そのチームの左、ay+＝攻撃方向。各シーンは
**蹴ったチームが画面右へ攻める**向きに統一した。右へ攻めるチームの左は画面上なので、
描画は `画面y = 中央 − lx×縮尺`（lx+＝左＝画面上）、`画面x = 中央 + ay×縮尺`。
画面上／下のラベルは両チーム分を書いた（例「画面上＝新潟の左（ノジマの右）」）。

生成スクリプトの assert で毎回検算している:
1. 相手30〜40m 8本全部の終点 lx>0 で、描画yが中央より上にあること。
2. 既知選手の試合平均横位置（ノジマ基準）で、左WB Kitahara（3）が lx>0、
   右SB Shimabukuro（17）が lx<0 であること。
{chk}
3. 全フレーム22人であること。

目視でも、受けた瞬間の一覧（`{STEM}-check.png`）で8本ともボールと受け手が
画面上のワイド／ハーフスペースにいて、ノジマ対照2本では Kitahara（3）が画面上、
Shimabukuro（17）が画面下にいることを確認した。

## シーン一覧

| # | 区分 | 試合・時刻 | 誰から誰へ | 距離 | 行き先 |
|---|---|---|---|---|---|
{chr(10).join(lines)}

## 読み方・留保

- 8本とも形は同じで、GKがほぼ中央から左の大外（左ワイド7本・左ハーフスペース1本）へ
  斜めに出し、受け手はDF列／中盤列の左サイドの選手。ノジマのKitahara受け2本と
  並べても、行き先の場所と受け手の空き方はよく似ている。
- これは「左に寄る」の実物の確認であって、理由（利き足かエンジン既定か）は
  `t12-gk-side-bias-kitahara-2026-12-11.md` のとおり左利きGKのサンプルが無く未分離。
- 相手選手名は長野・浦和以外同定していない（集計正本と同じ扱い）。
  受け手の「並び」は試合内の平均位置の代理で、公称ポジションではない。
"""
    (BASE / f"{STEM}.md").write_text(md, encoding="utf-8")
    print("duration", dur)
    for sc in scenes:
        print(sc["num"], sc["date"], sc["clock"], sc["kick_team"], sc["gk_label"], "->",
              sc["recv_label"], sc["dist"], sc["lane"], sc["end"], "unknown", sc["unknown"])

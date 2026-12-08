#!/usr/bin/env python3
"""浦和戦スカウティング プレゼンPDF v3（相手分析中心）。
深紺#0B2535 / スチールブルー#8597B2 / 金#C49363 / 赤#D64541は警告のみ。セリフ見出し。
Pillowで1280x720スライドを描画しPDF化。表紙イラスト全面、PREP、アクションタイトル。
ピッチ図は攻撃方向矢印・画面上/下のサイド表示・選手名・エリア名を必須とする。
ノジマ右攻撃: 画面上=ノジマ左/浦和右、画面下=ノジマ右/浦和左。
"""
from PIL import Image, ImageDraw, ImageFont
import pathlib
W, H = 1280, 720
BG = (11, 37, 53); FG = (230, 233, 239); PRI = (133, 151, 178); GOLD = (196, 147, 99)
RED = (214, 69, 65); MUT = (170, 182, 198); CARD = (22, 54, 74); CARD2 = (16, 44, 62)
PITCH = (24, 92, 64); LINE = (220, 235, 225); YEL = (255, 212, 0)
SERIF = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
SANS = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
SANSB = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
def F(p, s): return ImageFont.truetype(p, s)
def wrap(d, t, font, maxw):
    lines = []
    for para in t.split("\n"):
        cur = ""
        for ch in para:
            if d.textlength(cur + ch, font=font) > maxw and cur:
                lines.append(cur); cur = ch
            else:
                cur += ch
        lines.append(cur)
    return lines
def text(d, x, y, t, font, fill=FG, maxw=1100, lh=1.45):
    for ln in wrap(d, t, font, maxw):
        d.text((x, y), ln, font=font, fill=fill); y += int(font.size * lh)
    return y
def slide(kicker, title):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 10], fill=GOLD)
    d.text((56, 30), kicker, font=F(SANSB, 17), fill=GOLD)
    y = text(d, 56, 56, title, F(SERIF, 37), FG, 1168, 1.22)
    d.line([56, y + 8, W - 56, y + 8], fill=PRI, width=2)
    return im, d, y + 24
def bullets(d, x, y, items, maxw=560, size=20, gap=12):
    for it in items:
        d.ellipse([x, y + 9, x + 10, y + 19], fill=GOLD)
        y = text(d, x + 24, y, it, F(SANS, size), FG, maxw - 24, 1.38) + gap
    return y
def footer(d, n, total, note=""):
    d.text((56, H - 36), "浦和レッズレディース スカウティング｜2029-10-24｜" + note, font=F(SANS, 13), fill=MUT)
    d.text((W - 110, H - 36), f"{n} / {total}", font=F(SANS, 14), fill=MUT)
def pitch(d, x, y, w, h, players=(), arrows=(), zones=(), labels=(),
          attack="ノジマ攻撃 →", top="画面上＝ノジマ左／浦和右", bottom="画面下＝ノジマ右／浦和左"):
    d.rounded_rectangle([x, y, x + w, y + h], 18, fill=PITCH, outline=LINE, width=3)
    d.line([x + w / 2, y, x + w / 2, y + h], fill=LINE, width=2)
    d.ellipse([x + w / 2 - h * 0.16, y + h / 2 - h * 0.16, x + w / 2 + h * 0.16, y + h / 2 + h * 0.16], outline=LINE, width=2)
    for sx in (x, x + w):
        bw = w * 0.14; bh = h * 0.52
        bx = sx if sx == x else sx - bw
        d.rectangle([bx, y + (h - bh) / 2, bx + bw, y + (h + bh) / 2], outline=LINE, width=2)
    for (zx, zy, zw, zh, c) in zones:
        d.rectangle([x + zx * w, y + zy * h, x + (zx + zw) * w, y + (zy + zh) * h], fill=c)
    for (x1, y1, x2, y2, c) in arrows:
        d.line([x + x1 * w, y + y1 * h, x + x2 * w, y + y2 * h], fill=c, width=5)
        d.ellipse([x + x2 * w - 8, y + y2 * h - 8, x + x2 * w + 8, y + y2 * h + 8], fill=c)
    for item in players:
        px, py, c, name = item[:4]
        above = len(item) > 4 and item[4] == "above"
        cx, cy = x + px * w, y + py * h
        d.ellipse([cx - 15, cy - 15, cx + 15, cy + 15], fill=c, outline=(255, 255, 255), width=2)
        if name:
            tw = d.textlength(name, font=F(SANSB, 15))
            ly = cy - 38 if above else cy + 18
            d.rectangle([cx - tw / 2 - 4, ly - 2, cx + tw / 2 + 4, ly + 20], fill=(11, 37, 53))
            d.text((cx - tw / 2, ly), name, font=F(SANSB, 15), fill=(255, 255, 255))
    for (lx, ly, t, c) in labels:
        tw = d.textlength(t, font=F(SANSB, 16))
        d.rectangle([x + lx * w - 5, y + ly * h - 3, x + lx * w + tw + 5, y + ly * h + 22], fill=(11, 37, 53))
        d.text((x + lx * w, y + ly * h), t, font=F(SANSB, 16), fill=c)
    d.rectangle([x + 8, y + 8, x + 8 + d.textlength(attack, font=F(SANSB, 16)) + 16, y + 36], fill=(11, 37, 53))
    d.text((x + 16, y + 12), attack, font=F(SANSB, 16), fill=YEL)
    for txt, yy in ((top, y + 40), (bottom, y + h - 34)):
        d.rectangle([x + 8, yy, x + 8 + d.textlength(txt, font=F(SANSB, 14)) + 14, yy + 24], fill=(11, 37, 53))
        d.text((x + 15, yy + 3), txt, font=F(SANSB, 14), fill=(255, 255, 255))
def stat_card(d, x, y, w, h, label, value, sub="", accent=GOLD):
    d.rounded_rectangle([x, y, x + w, y + h], 14, fill=CARD)
    d.rectangle([x, y, x + 6, y + h], fill=accent)
    ly = text(d, x + 20, y + 10, label, F(SANSB, 15), MUT, w - 36, 1.2)
    vsize = 34 if len(value) <= 7 else 27
    vy = text(d, x + 20, ly + 2, value, F(SERIF, vsize), FG, w - 36, 1.12)
    if sub:
        text(d, x + 20, max(vy + 2, y + h - 48), sub, F(SANS, 14), MUT, w - 36, 1.25)
def hbars(d, x, y, w, rows, maxv=20, row_h=34, label_w=150, color=GOLD, weak_color=RED):
    """rows: (label, value or (lo,hi), note, is_weak)"""
    bar_x = x + label_w; bar_w = w - label_w - 92
    for i, row in enumerate(rows):
        label, val, note, weak = row
        yy = y + i * row_h
        d.text((x, yy + 2), label, font=F(SANSB, 17), fill=FG)
        d.rounded_rectangle([bar_x, yy + 3, bar_x + bar_w, yy + 21], 6, fill=(30, 62, 84))
        if isinstance(val, tuple):
            lo, hi = val
            # 範囲値は0から上限まで描き、下限に目盛りを入れる（区間だけ描くと小さく誤読される）
            d.rounded_rectangle([bar_x, yy + 3, bar_x + bar_w * hi / maxv, yy + 21], 6,
                                fill=weak_color if weak else color)
            lx = bar_x + bar_w * lo / maxv
            d.line([lx, yy + 1, lx, yy + 23], fill=BG, width=3)
            vtxt = f"{lo}-{hi}"
        else:
            d.rounded_rectangle([bar_x, yy + 3, bar_x + bar_w * val / maxv, yy + 21], 6,
                                fill=weak_color if weak else color)
            vtxt = str(val)
        d.text((bar_x + bar_w + 10, yy + 1), vtxt, font=F(SANSB, 18), fill=weak_color if weak else FG)
        if note:
            d.text((bar_x + bar_w + 52, yy + 3), note, font=F(SANS, 13), fill=MUT)
    return y + len(rows) * row_h
def paired_bars(d, x, y, w, rows, name_a, name_b, maxv=20, row_h=42):
    """rows: (label, a, b) a=浦和(red系でなく金), b=ノジマ(スチールブルー)"""
    d.ellipse([x, y, x + 14, y + 14], fill=GOLD)
    d.text((x + 22, y - 3), name_a, font=F(SANSB, 17), fill=FG)
    bx = x + 300
    d.ellipse([bx, y, bx + 14, y + 14], fill=PRI)
    d.text((bx + 22, y - 3), name_b, font=F(SANSB, 17), fill=FG)
    y += 30
    label_w = 148; bar_x = x + label_w; bar_w = w - label_w - 130
    for i, (label, a, b) in enumerate(rows):
        yy = y + i * row_h
        d.text((x, yy + 6), label, font=F(SANSB, 16), fill=FG)
        for j, (v, c) in enumerate(((a, GOLD), (b, PRI))):
            by = yy + j * 17
            d.rounded_rectangle([bar_x, by, bar_x + bar_w, by + 13], 5, fill=(30, 62, 84))
            if isinstance(v, tuple):
                lo, hi = v
                d.rounded_rectangle([bar_x, by, bar_x + bar_w * hi / maxv, by + 13], 5, fill=c)
                lx = bar_x + bar_w * lo / maxv
                d.line([lx, by - 2, lx, by + 15], fill=BG, width=3)
                vtxt = f"{lo}-{hi}"
            else:
                d.rounded_rectangle([bar_x, by, bar_x + bar_w * v / maxv, by + 13], 5, fill=c)
                vtxt = str(v)
            d.text((bar_x + bar_w + 8, by - 3), vtxt, font=F(SANSB, 16), fill=FG)
    return y + len(rows) * row_h

slides = []
notes = []
def add(kicker, title, fn, note=""):
    im, d, y = slide(kicker, title); fn(d, y); slides.append(im); notes.append(note)

# 1 cover
COVER = pathlib.Path(__file__).resolve().parent.parent / "media-generation-cover-illustration-0-fb0e0cde-6cfe-4416-9304-a0e5081048eb.webp"
src = Image.open(COVER).convert("RGB")
scale = max(W / src.width, H / src.height)
src = src.resize((round(src.width * scale), round(src.height * scale)), Image.LANCZOS)
im = src.crop(((src.width - W) // 2, (src.height - H) // 2, (src.width - W) // 2 + W, (src.height - H) // 2 + H))
ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
for x in range(W):
    a = int(248 * max(0.0, 1 - x / 800) ** 1.1)
    od.line([(x, 0), (x, H)], fill=(5, 18, 30, a))
for yy in range(H):
    a = int(150 * max(0.0, (yy - 430) / 290) ** 1.5)
    od.line([(0, yy), (W, yy)], fill=(5, 18, 30, a))
im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB"); d = ImageDraw.Draw(im)
d.rectangle([0, 0, W, 10], fill=GOLD)
panel = Image.new("RGBA", (660, 252), (5, 18, 30, 165))
im.paste(Image.alpha_composite(im.crop((48, 44, 708, 296)).convert("RGBA"), panel).convert("RGB"), (48, 44))
d = ImageDraw.Draw(im)
d.rectangle([56, 60, 64, 150], fill=GOLD)
d.text((84, 66), "WEリーグ 2029-30｜相手チーム スカウティング", font=F(SANSB, 20), fill=(240, 205, 160), stroke_width=2, stroke_fill=(5, 18, 30))
d.multiline_text((84, 100), "浦和レッズは\nどんなチームか", font=F(SERIF, 62), fill=FG, spacing=12, stroke_width=3, stroke_fill=(5, 18, 30))
concl = ["結論1｜浦和は中央の空中戦と2DMの持久力が強いが、火力はItoに寄っている。",
         "結論2｜浦和の左は利き足がねじれ、幅が空白になる。WBは両方速度11である。",
         "結論3｜監督はItoとSakakibaraの2局面を読み、設定は90分変えない。"]
cy = 388
for ln in concl:
    card = Image.new("RGBA", (680, 62), (8, 28, 44, 185))
    im.paste(Image.alpha_composite(im.crop((72, cy, 752, cy + 62)).convert("RGBA"), card).convert("RGB"), (72, cy))
    d = ImageDraw.Draw(im); d.rectangle([72, cy, 78, cy + 62], fill=GOLD)
    text(d, 94, cy + 9, ln, F(SANSB, 19), FG, 640, 1.3); cy += 74
d.line([84, 622, 740, 622], fill=GOLD, width=2)
text(d, 84, 636, "2029-10-24 15:00 相模原ギオンスタジアム 雨・10℃｜ノエル（戦術）・ミエル・ルチル・リリ・統括Claude", F(SANS, 17), FG, 1000, 1.4)
slides.append(im); notes.append("表紙イラスト全面")

# 2 conclusion
def s2(d, y):
    cards = [("結論1｜浦和の強み", "浦和は3CB＋Peñaの空中戦と2DM（スタミナ14）で中央を固める。\n理由：Hammond 178cm・ヘディング16・ジャンプ15、Peña空中戦15。"),
             ("結論2｜浦和の穴", "浦和は左の幅と足元に穴がある。\n理由：TochitaniもSakakibaraも右利きで内側へ入る。Hammondパス9、Peñaファーストタッチ5。"),
             ("結論3｜浦和の軸", "浦和の軸はItoとSakakibaraである。\n理由：最多得点はItoの4得点である。Chibaはベレーザ所属で不在、リーグxGは0.42/試合である。")]
    for i, (t, b) in enumerate(cards):
        x = 56 + i * 396
        d.rounded_rectangle([x, y + 16, x + 372, y + 380], 18, fill=CARD)
        text(d, x + 24, y + 40, t, F(SANSB, 21), GOLD, 324)
        text(d, x + 24, y + 92, b, F(SANS, 19), FG, 324, 1.5)
    text(d, 56, y + 418, "統合予想：2-1（ミエル本線2-0／ルチルは1-1か敗戦）。監督はスコアで仮説を判定しない。現行戦術は90分貫徹する。", F(SANSB, 21), FG, 1168)
add("PREP｜結論から", "結論：浦和は中央が固く、火力と左の幅を失っている", s2, "出典: 今季序盤画像・昨季CSV")

# 3 recent form
def s3(d, y):
    stat_card(d, 56, y + 8, 272, 138, "浦和 リーグ順位", "9位", "予想3位／3試合1勝2敗・勝点3", RED)
    stat_card(d, 348, y + 8, 272, 138, "浦和 リーグ得失点", "2得点 4失点", "直近3連敗：セレッソ1-2・広島0-3・ベレーザ0-1")
    stat_card(d, 640, y + 8, 272, 138, "浦和 リーグ保持率", "43%", "被シュート14.67本/試合")
    stat_card(d, 932, y + 8, 292, 138, "浦和 休養", "中9日", "雨・10℃。日程は浦和有利")
    # xG bars: league / cup / combined
    yy = y + 182
    text(d, 56, yy, "浦和のxGと被xG（1試合あたり）", F(SANSB, 19), GOLD, 700)
    rows = [("リーグ xG（3試合）", 0.42), ("リーグ 被xG", 1.44), ("カップ xG（6試合）", 0.94),
            ("カップ 被xG", 1.50), ("合算 xG（9試合）", 0.77), ("合算 被xG", 1.48)]
    for i, (label, v) in enumerate(rows):
        by = yy + 36 + i * 36
        d.text((56, by), label, font=F(SANSB, 17), fill=FG)
        d.rounded_rectangle([300, by + 2, 820, by + 22], 6, fill=(30, 62, 84))
        c = RED if "被" in label else GOLD
        d.rounded_rectangle([300, by + 2, 300 + 520 * v / 1.6, by + 22], 6, fill=c)
        d.text((836, by), f"{v:.2f}", font=F(SANSB, 18), fill=FG)
    bullets(d, 900, yy + 36, ["浦和の合算保持率は47.7%、クロスは18.9本/試合である。",
        "Itoの4得点はリーグ1＋カップ3。Smothersはリーグ無得点である。",
        "リーグ3試合は小サンプル。監督は過小評価を留保する。"], 324, 18, 10)
add("相手分析｜直近成績", "結論：浦和は直近3連敗で、リーグ戦の火力は特に薄い", s3, "出典: 今季序盤画像・夜間検証（小サンプル留保）")

# 4 previous meetings
def s4(d, y):
    stat_card(d, 56, y + 8, 272, 138, "昨季直接対決", "2勝1敗", "ノジマから見た3試合")
    stat_card(d, 348, y + 8, 272, 138, "昨季 得失点", "7得点 3失点", "xG 4.42 - 2.62")
    stat_card(d, 640, y + 8, 272, 138, "Otake 最初の2試合", "5得点", "再現性の核はOtake対3CBの相性")
    stat_card(d, 932, y + 8, 292, 138, "敗戦の主因 Chiba", "2得点 POTM", "今季ベレーザ所属で浦和に不在", RED)
    bullets(d, 56, y + 182, [
        "Hamadaは皇后杯で2アシスト、Barreirosはリーグ初戦で2アシストを記録した。",
        "ノジマが勝った2試合の被xGは0.13と0.60であり、浦和は保持できても決定機を作れなかった。",
        "敗戦時のクロス成功率は11%対31%だった。Chiba（昨季6得点4アシスト・xA5.76・クロス185本）の経路は今季再現しない。",
        "昨季はBarreirosがAP、DMはVidarsdottir、SasaiとTomoeは不在だった。監督は布陣差で再現性を割り引く。"], 1168, 21, 16)
add("相手分析｜前回対戦", "結論：昨季の勝ち方は布陣差とChiba不在で割り引いて読む", s4, "出典: 昨季直接対決3試合・昨季CSV")

# 5 Urawa shape
def s5(d, y):
    pl = [(.92, .5, RED, "Peña"), (.78, .78, RED, "Nagashima"), (.80, .5, RED, "Hammond", "above"), (.78, .22, RED, "Araújo"),
          (.58, .88, RED, "Tochitani"), (.60, .62, RED, "Takatsuka"), (.60, .38, RED, "Takarada", "above"), (.58, .12, RED, "Sakurai"),
          (.38, .70, RED, "Sakakibara"), (.38, .30, RED, "Ito", "above"), (.20, .5, RED, "Smothers")]
    pitch(d, 56, y, 660, 440, players=pl, attack="← 浦和攻撃（浦和は右ゴールを守る）",
          labels=[(.66, .03, "浦和 予想3-4-2-1（全体）", (255, 255, 255))])
    bullets(d, 756, y + 6, [
        "浦和の右はSakuraiが幅を取り、Itoが右ハーフスペースで受ける素直な形である。",
        "浦和の左はTochitaniもSakakibaraも右利きで内側へ入る。左ワイドの幅はNagashima（運動量17）の持ち出しに依存する。",
        "浦和は非保持時に5-4-1／5-2-2-1へ落ち、2DMがペナルティエリア手前を守る。",
        "浦和のセットプレーはItoのコーナー13-15、Smothersのフリーキック14-16、Hammondがターゲットである。",
        "浦和の穴はWB速度11、Hammondパス9・Peñaファーストタッチ5の足元である。"], 468, 19, 12)
add("相手分析｜浦和の形", "結論：浦和は3-4-2-1で、右は素直、左は利き足がねじれている", s5, "前提: 予想スタメン（実際の先発は未確認）")

# 6 key player Ito
def s6(d, y):
    stat_card(d, 56, y + 4, 250, 126, "Miki Ito｜AMR 34歳・右利き", "4得点", "8試合・最多得点・xG1.53")
    stat_card(d, 326, y + 4, 250, 126, "Ito 昨季", "2得点 5アシスト", "推定1,767分・xA4.35・KP1.94/90")
    bullets(d, 616, y + 4, [
        "Itoの本職はMF(C)であり、ライン間で受けて前を向く司令塔兼フィニッシャーである。",
        "Itoはコーナー13-15のキッカーでもある。リーグ戦では1得点、カップで3得点である。",
        "Itoが90分持つか、守備で戻る距離は未知である。"], 608, 19, 10)
    yy = y + 158
    text(d, 56, yy, "Itoの能力値（赤は弱み）", F(SANSB, 19), GOLD, 700)
    hbars(d, 56, yy + 34, 1168, [
        ("パス", 16, "", False), ("テクニック", 16, "", False), ("ファーストタッチ", 16, "", False),
        ("クロス", 14, "", False), ("視野", 14, "", False), ("決定力", 12, "", False),
        ("速度", 11, "", True), ("スタミナ", 11, "34歳", True),
        ("マーキング", (6, 8), "", True), ("タックル", 7, "", True), ("ジャンプ", 3, "150cm", True),
    ], row_h=27, label_w=190)
add("キープレイヤー①｜浦和の軸", "結論：Itoは浦和の司令塔兼フィニッシャーで、守備が穴である", s6, "出典: 選手別カード（今季画面）・昨季CSV")

# 7 key player Sakakibara
def s7(d, y):
    stat_card(d, 56, y + 4, 250, 126, "Sakakibara｜AML 25歳", "0得点", "9試合・xG0.64・平均6.51", RED)
    stat_card(d, 326, y + 4, 250, 126, "Sakakibara 昨季", "4得点 4アシスト", "推定1,056分・xG1.65・xA3.52")
    bullets(d, 616, y + 4, [
        "Sakakibaraは元ノジマ（23-25、44試合）で、左足が苦手である。",
        "Sakakibaraは左ハーフスペースから右足カットインとカウンター運搬が役割であり、仕留め役ではない。",
        "不調の理由は未知である。昨季の得点はxGに対して上振れていた。"], 608, 19, 10)
    yy = y + 158
    text(d, 56, yy, "Sakakibaraの能力値（赤は弱み）", F(SANSB, 19), GOLD, 700)
    hbars(d, 56, yy + 34, 1168, [
        ("ドリブル", 15, "", False), ("速度", 15, "", False), ("俊敏", 15, "", False),
        ("加速", 13, "", False), ("クロス", 13, "", False), ("パス", 13, "", False),
        ("スタミナ", 14, "", False), ("決定力", 9, "", True), ("意志の強さ", 4, "", True),
        ("ジャンプ", (8, 10), "159cm", True),
    ], row_h=27, label_w=190)
add("キープレイヤー②｜浦和の速度", "結論：Sakakibaraは速度運搬役であり、仕留め役ではない", s7, "出典: 選手別カード（今季画面）・昨季CSV")

# 8 matchup Ito vs Kitahara (screen top)
def s8(d, y):
    pl = [(.28, .22, PRI, "Kitahara"), (.20, .40, PRI, "Tsutsui"), (.48, .16, PRI, "Viklund"),
          (.42, .30, RED, "Ito"), (.58, .13, RED, "Sakurai"), (.72, .30, RED, "Araújo"),
          (.40, .50, PRI, "Barreiros"), (.55, .48, RED, "Takarada", "above"), (.36, .66, RED, "Smothers"),
          (.20, .82, PRI, "Shimabukuro", "above"), (.44, .82, RED, "Sakakibara")]
    pitch(d, 56, y, 600, 330, players=pl,
          arrows=[(.28, .20, .50, .13, YEL), (.42, .30, .31, .43, RED)], zones=[(.33, .16, .34, .26, (38, 122, 86))],
          labels=[(.60, .03, "ミドルサード左HS（画面上）", (255, 255, 255)), (.34, .05, "黄:オーバーラップ", YEL), (.12, .52, "赤:ライン間受領", (255, 170, 165))])
    bullets(d, 56, y + 348, [
        "監督はItoがKitaharaとTsutsuiの間で前を向いて受けた回数で判定する（最初の15分で3回以上は悪魔側）。",
        "Kitaharaは昨季2,653分4アシスト、ヘディング勝率34.6%、今季8試合全交代である。上がった裏は左ワイド被クロスの漏れと表裏である。"], 600, 17, 8)
    paired_bars(d, 700, y + 4, 524, [
        ("パス", 16, 15), ("視野", 14, 15), ("クロス", 14, 13), ("ドリブル", (13, 15), 13),
        ("速度", 11, 13), ("スタミナ", 11, 13), ("ジャンプ", 3, 4), ("強靭", 9, 4),
    ], "Ito（浦和AMR）", "Kitahara（左WB）", row_h=44)
    text(d, 700, y + 392, "ライン間受領はIto、オーバーラップはKitaharaが優位である。Itoの守備はマーキング6-8・タックル7と弱い。", F(SANSB, 18), GOLD, 524, 1.35)
add("マッチアップ①｜画面上", "結論：Ito対Kitaharaは受領の向きで優位が入れ替わる", s8, "出典: 選手別カード・能力値CSV")

# 9 matchup Sakakibara vs Shimabukuro (screen bottom)
def s9(d, y):
    pl = [(.30, .76, PRI, "Shimabukuro", "above"), (.14, .52, PRI, "Sokolowska"), (.50, .84, PRI, "Tomoe"),
          (.52, .60, RED, "Sakakibara"), (.66, .84, RED, "Tochitani"), (.80, .64, RED, "Nagashima"),
          (.30, .44, PRI, "Barreiros"), (.64, .48, RED, "Takatsuka"), (.44, .28, RED, "Smothers", "above"),
          (.22, .20, PRI, "Kitahara"), (.52, .14, RED, "Ito")]
    pitch(d, 56, y, 600, 330, players=pl,
          arrows=[(.52, .60, .41, .49, RED), (.30, .76, .48, .83, YEL)], zones=[(.33, .58, .34, .42, (38, 122, 86))],
          labels=[(.62, .03, "ミドルサード右ワイド（画面下）", (255, 255, 255)), (.44, .40, "赤:カットイン", (255, 170, 165)), (.34, .72, "黄:前に出る", YEL)])
    bullets(d, 56, y + 348, [
        "監督はSakakibaraが外（左足側）へ追いやられたか、内側へ入れたかで判定する。",
        "Shimabukuroは昨季2,737分3得点3アシスト、今季1得点2アシストである。前に出た裏を何回突かれるかを見る。"], 600, 17, 8)
    paired_bars(d, 700, y + 4, 524, [
        ("ドリブル/タックル", 15, 11), ("速度", 15, 13), ("加速", 13, 11), ("クロス/パス", 13, 14),
        ("テクニック", 14, 14), ("運動量", 13, 14), ("ヘディング", 10, 14), ("ジャンプ", (8, 10), 4),
    ], "Sakakibara（浦和AML）", "Shimabukuro（右SB）", row_h=44)
    text(d, 700, y + 392, "1対1はSakakibara、保持時のパス出しはShimabukuroが優位である。Sakakibaraは右利きで左足が苦手である。", F(SANSB, 18), GOLD, 524, 1.35)
add("マッチアップ②｜画面下", "結論：Sakakibara対Shimabukuroは追いやる方向で決まる", s9, "出典: 選手別カード・能力値CSV")

# 10 Urawa bench / subs summary
def s10(d, y):
    rows = [("Wakaba Goto｜D(C) 27歳", "昨季2,880分・評価6.89", "3CBの入れ替え。浦和が5バックのまま守り切る選択肢"),
            ("Jordyn Listro｜DM 33歳 左利き", "昨季2,181分・評価6.82・1得点", "2DMの入れ替え。形は大きく変わらない"),
            ("Akimi Kawafune｜ST/AM(L) 25歳", "昨季1,220分・2得点3アシスト・xG4.00", "前線の追加。追う展開で2トップ化がありうる"),
            ("Shiori Fukuda｜GK 26歳", "セーブ率61.6%・xG Saved -0.20/90", "GKの入れ替え。Peña（75.6%・0.00/90）との差は大きい")]
    yy = y + 6
    for a, b, c in rows:
        d.rounded_rectangle([56, yy, W - 56, yy + 76], 12, fill=CARD)
        text(d, 80, yy + 12, a, F(SANSB, 20), GOLD, 430)
        text(d, 520, yy + 12, b, F(SANS, 18), FG, 330)
        text(d, 870, yy + 12, c, F(SANS, 17), MUT, 330)
        yy += 88
    bullets(d, 56, yy + 6, [
        "浦和の2DMはスタミナ14、WBは13-14であり、交代は疲労より展開で起きる可能性が高い。Ito（34歳・スタミナ11）とSmothers（スタミナ10）は60分以降の入れ替え候補である。",
        "今季所属・起用とベンチ入りは未確認である。Chibaはベレーザ所属のため浦和の交代候補ではない。監督は交代で形が変わるか記録する。"], 1168, 19, 10)
add("相手まとめ｜浦和のベンチと交代", "結論：浦和の交代は形を変えるか、同じ形の入れ替えかで読む", s10, "出典: 昨季CSV掲載選手（今季所属・起用は未確認）")

# 11 settings proposal
def s11(d, y):
    rows = [("相手指示 DMCL／DMCR", "常にプレスを追加", "今試合は不採用。2DM前向き受領が悪魔側なら次戦で検証"),
            ("相手指示 AML Sakakibara", "左足側への逆足誘導を確認（維持）", "今試合は変更なし。右利き・左足苦手を外へ追いやる。内側の密集が代償"),
            ("相手指示 GK Peña", "常にプレスを追加検討", "今試合は不採用。Peñaが足元で繋ぐ場合に次戦で検証"),
            ("チーム指示：クロスの種類", "バランス → 低いクロス（ローボール）", "ミドルボール0.6-1.8mを増やす。ファーの高さが代償"),
            ("チーム指示：プレス頻度", "大きく上げる → 1段階下げる検討", "15-45分の後退と中盤距離崩壊が再現した場合"),
            ("個人指示 Tomoe：クロス頻度", "下げる（次戦以降）", "8試合50本中33本がエリア内3人以上・ハイボール。右供給量減が代償")]
    yy = y + 4
    for a, b, c in rows:
        d.rounded_rectangle([56, yy, W - 56, yy + 64], 12, fill=CARD)
        text(d, 80, yy + 16, a, F(SANSB, 19), GOLD, 400)
        text(d, 496, yy + 16, b, F(SANSB, 19), FG, 360)
        text(d, 872, yy + 10, c, F(SANS, 16), MUT, 330)
        yy += 74
    text(d, 56, yy + 4, "監督は今試合で変えない。試合後に主判定を見て、設定1項目だけを次戦で検証する。", F(SANSB, 21), FG, 1168)
add("設定提案｜fm27項目名で", "結論：提案は項目名で示す。今試合は変更しない", s11, "現行→提案→効果→代償→採用条件は台本7節")

# 12 Rutil thinking process
def s12(d, y):
    steps = [("1. 起点", "相手指示が浦和の中心5枚（3CB＋2DM）に当たっていない可能性"),
             ("2. 前進", "2DMが前向きに受け、Itoのライン間受領とSakakibara側への展開が成立する"),
             ("3. 被弾", "左ワイドの漏れ（8試合41本・xG増分1.36）から自陣サード中央（被xG5.23/7.26）へ戻される"),
             ("4. 逆向き", "条件の揃わないハイボール1.8m超がHammond／Peñaに処理され、Sakakibaraのカウンター起点になる"),
             ("5. 終盤", "60分以降の中盤疲労と、セットプレー（Itoのコーナー→Hammond）で失点する")]
    yy = y + 4
    for a, b in steps:
        d.rounded_rectangle([56, yy, 880, yy + 62], 12, fill=(62, 34, 40))
        text(d, 80, yy + 16, a, F(SANSB, 20), RED, 130)
        text(d, 224, yy + 10, b, F(SANS, 19), FG, 630, 1.3)
        if yy < y + 4 + 4 * 72:
            d.polygon([(468, yy + 62), (488, yy + 62), (478, yy + 72)], fill=RED)
        yy += 72
    d.rounded_rectangle([904, y + 4, 1224, y + 364], 14, fill=CARD)
    text(d, 928, y + 20, "ルチルの反証条件", F(SANSB, 21), GOLD, 272)
    bullets(d, 928, y + 62, ["2DM前向き受け7回以下、中央侵入2本以下なら前提は崩れる。",
        "Ito受け3回以下、Sakakibaraのカウンターシュート1回以下なら連鎖は止まる。",
        "失敗要因F1-F8の4つ以上で、勝敗にかかわらず戦略失敗と判定する。"], 272, 18, 12)
    text(d, 56, yy + 8, "ルチルは戦略を立てた時点で失敗理由を予測し、反証条件で自分の予測を縛る。", F(SANSB, 20), FG, 1168)
add("ルチル｜事前の失敗要因検討", "結論：失敗は一本道で連鎖する。反証条件で縛る", s12, "思考過程の全文は台本8節・付録B（F1-F8）")

# 13 verification
def s13(d, y):
    rows = [("浦和2DMの前向き受領（15分）", "前進への接続0回", "6回以上＋接続2回以上"),
            ("Itoのライン間前向き受領（15分）", "2回以下", "3回以上"),
            ("クロス条件（CK・SP除外）", "エリア内3人以上・1.8m以下が中心", "ハイボール1.8m超が過半数"),
            ("Sasaiの中央受領比率", "基準（8試合 中央47/右68）より中央寄り", "右ワイド浅帯が中心"),
            ("自陣サード中央の被シュート", "経路が限定", "左供給から中央へ"),
            ("xG", "1.4-1.9 対 0.4-0.8", "0.80-1.25 対 0.75-1.25")]
    yy = y + 4
    for a, b, c in rows:
        d.rounded_rectangle([56, yy, W - 56, yy + 62], 12, fill=CARD)
        text(d, 80, yy + 16, a, F(SANSB, 20), GOLD, 470)
        text(d, 572, yy + 16, "天使：" + b, F(SANS, 19), FG, 330)
        text(d, 922, yy + 16, "悪魔：" + c, F(SANS, 19), RED, 290)
        yy += 74
add("検証｜監督は", "結論：主判定6指標で決め、補助観察は主判定を覆せない", s13, "記録表は台本9節（15分刻み）")

# 14 closing
def s14(d, y):
    bullets(d, 56, y + 16, [
        "浦和は中央の空中戦と2DMの持久力が強く、火力はIto、速度はSakakibaraに寄っている。",
        "浦和の左は利き足がねじれて幅が空白になり、WBは両方速度11、HammondとPeñaは足元が弱い。",
        "監督は最初の15分で浦和2DMの前向き受領とItoのライン間受領を数え、設定は90分変えない。",
        "監督は試合後に主判定を見て、設定1項目だけを次戦で検証する。リリのアニメーションは現行維持である。"], 1168, 23, 18)
    text(d, 56, y + 340, "結論の再提示：浦和は噛み合っていない相手である。監督は2局面を読み、中央の自由を判定する。予想2-1。", F(SERIF, 30), GOLD, 1168, 1.35)
add("まとめ｜結論の再提示", "結論：監督はItoとSakakibaraを読み、浦和の噛み合いを判定する", s14, "未確認事項は台本10節")

# 15 motivation talk (closing slide, cover illustration world)
src15 = Image.open(COVER).convert("RGB")
scale15 = max(W / src15.width, H / src15.height)
src15 = src15.resize((round(src15.width * scale15), round(src15.height * scale15)), Image.LANCZOS)
im15 = src15.crop(((src15.width - W) // 2, (src15.height - H) // 2,
                   (src15.width - W) // 2 + W, (src15.height - H) // 2 + H))
ov15 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od15 = ImageDraw.Draw(ov15)
for x in range(W):
    a = int(252 * max(0.0, 1 - x / 940) ** 1.05)
    od15.line([(x, 0), (x, H)], fill=(5, 18, 30, a))
for yy in range(H):
    a = int(190 * max(0.0, (yy - 400) / 320) ** 1.4)
    od15.line([(0, yy), (W, yy)], fill=(5, 18, 30, a))
im15 = Image.alpha_composite(im15.convert("RGBA"), ov15).convert("RGB")
for (px, py, pw, ph, pa) in [(48, 44, 848, 476, 158), (48, 532, 980, 92, 170)]:
    panel15 = Image.new("RGBA", (pw, ph), (5, 18, 30, pa))
    im15.paste(Image.alpha_composite(
        im15.crop((px, py, px + pw, py + ph)).convert("RGBA"), panel15).convert("RGB"), (px, py))
d15 = ImageDraw.Draw(im15)
d15.rectangle([0, 0, W, 10], fill=GOLD)
d15.rectangle([24, 24, W - 24, H - 24], outline=GOLD, width=3)
d15.rectangle([34, 34, W - 34, H - 34], outline=(133, 151, 178), width=1)
d15.text((72, 54), "意気込み｜監督はチームに語る", font=F(SANSB, 19),
         fill=(240, 205, 160), stroke_width=2, stroke_fill=(5, 18, 30))
text(d15, 72, 92, "結論：ノジマは今日、浦和の噛み合わなさを自分たちの力で突く",
     F(SERIF, 44), FG, 780, 1.25)
d15.line([72, 224, 812, 224], fill=GOLD, width=3)
talk = [
    "ぼくたちは予想9位を覆してリーグ2位にいる。偶然じゃない。走って、奪って、運ぶ形を続けてきたからだ。",
    "今日やることは増やさない。右で条件を揃えてミドルボール、左でItoを前向きにさせない、中央は空けない。",
    "苦しい時間は必ず来る。その時こそ距離を縮めて声を出し、次の1本を取り返す。",
]
ty = 252
for para in talk:
    d15.rectangle([72, ty + 4, 78, ty + 62], fill=GOLD)
    ty = text(d15, 98, ty, para, F(SANSB, 22), FG, 740, 1.5) + 22
text(d15, 72, 548, "ノジマは90分、戦い切って勝つ。一緒に行こう。",
     F(SERIF, 40), (240, 205, 160), 1000, 1.3)
slides.append(im15); notes.append("意気込み（台本12節）")

total = len(slides)
for i, im in enumerate(slides):
    if i == 0:
        continue
    d = ImageDraw.Draw(im)
    footer(d, i + 1, total, notes[i])
out = pathlib.Path(__file__).resolve().parent.parent / "scouting-presentation.pdf"
slides[0].save(out, "PDF", save_all=True, append_images=slides[1:], resolution=96)
# previews for visual check
prev = pathlib.Path("/tmp/urawa_prev"); prev.mkdir(exist_ok=True)
for i, im in enumerate(slides):
    im.save(prev / f"slide-{i+1:02d}.png")
print(out, total)

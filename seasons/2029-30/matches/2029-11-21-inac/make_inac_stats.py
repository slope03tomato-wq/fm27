# -*- coding: utf-8 -*-
"""INAC神戸戦 キープレイヤー・スタッツ図（Q-1370、台本§4の実記録のみ）。
デザイン言語は presentation.py と共通（紺 #0B2535／金 #C49363／明朝見出し）。
per90 は WEリーグ分、得点・アシスト合計は全大会分（分母を混ぜず明記）。
能力値は FM の 1-20 スケール。範囲表示は範囲のまま描く（バーは上限値）。
"""
from PIL import Image, ImageDraw, ImageFont

OUT = "/home/hatch/workspace/goals/fm27-tactics-and-recruitment/files/matches/2029-11-21-inac/"
NAVY = (11, 37, 53); GOLD = (196, 147, 99); STEEL = (133, 151, 178)
INK = (238, 242, 246); MUTED = (168, 182, 199); PANEL = (16, 48, 68)

SERIF = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
SANS = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
SANS_R = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"

def F(path, size):
    return ImageFont.truetype(path, size)

W, H = 1920, 1080
img = Image.new("RGB", (W, H), NAVY)
d = ImageDraw.Draw(img)

d.text((72, 40), "キープレイヤー（台本§4）", font=F(SANS, 26), fill=GOLD)
d.text((72, 78), "キープレイヤー：Aikawaは運搬と供給、Uenoは終端。止める対象は供給側",
       font=F(SERIF, 46), fill=INK)
d.line([72, 158, W - 72, 158], fill=GOLD, width=3)

LW = 252   # ラベル幅
BW = 492   # バー最大幅

def bar(x, y, label, value, vmax, vlabel, color=GOLD):
    d.text((x, y - 2), label, font=F(SANS_R, 24), fill=INK)
    bx = x + LW
    bw = int(BW * value / vmax)
    d.rectangle([bx, y, bx + bw, y + 24], fill=color)
    d.rectangle([bx, y, bx + BW, y + 24], outline=(70, 92, 112), width=1)
    d.text((bx + BW + 14, y - 2), vlabel, font=F(SANS, 25), fill=GOLD)

def panel(x0, title, sub, threat, per90, per90_max, axis_note,
          attrs, weak, chips):
    x1 = x0 + 852
    d.rectangle([x0, 188, x1, 1006], fill=PANEL, outline=GOLD, width=2)
    x = x0 + 36
    d.text((x, 210), title, font=F(SERIF, 37), fill=INK)
    d.text((x, 262), sub, font=F(SANS_R, 24), fill=MUTED)
    y = 300
    if threat:
        d.text((x, y), threat, font=F(SANS, 23), fill=GOLD)
        y += 36
    d.text((x, y), "WEリーグ per90", font=F(SANS, 25), fill=GOLD); y += 36
    for label, v, vl in per90:
        bar(x, y, label, v, per90_max, vl)
        y += 40
    d.text((x, y), axis_note, font=F(SANS_R, 21), fill=MUTED); y += 38
    d.text((x, y), "主要能力値（1-20）", font=F(SANS, 25), fill=GOLD); y += 36
    for label, v, vl in attrs:
        bar(x, y, label, v, 20, vl)
        y += 40
    y += 6
    d.text((x, y), "穴（能力値）", font=F(SANS, 25), fill=STEEL); y += 36
    for label, v, vl in weak:
        bar(x, y, label, v, 20, vl, color=STEEL)
        y += 40
    y += 8
    for c in chips:
        d.text((x, y), c, font=F(SANS_R, 23), fill=INK)
        y += 34

panel(72,
      "#7 Haruna Aikawa（右W・25歳・右利き）",
      "全大会16試合 5得点 12アシスト／評価 7.75（チーム最高）",
      "脅威: 右サイドからのドリブル運搬とカットイン",
      [("ドリブル", 7.11, "7.11"), ("プログレッシブパス", 5.39, "5.39"),
       ("キーパス", 3.16, "3.16")],
      8.0, "バー軸: 0-8 回/90（xA は 0.35/90）",
      [("ドリブル", 15, "15"), ("俊敏性", 16, "16"), ("パス", 14, "14"),
       ("テクニック", 14, "14"), ("オフザボール", 14, "14"),
       ("クロス（成功率25%）", 13, "13")],
      [("マーキング", 7, "5-7"), ("タックル", 10, "7-10"), ("積極性", 9, "7-9")],
      [])

panel(996,
      "#9 Mami Ueno（ST・33歳・右利き）",
      "全大会14得点（チーム得点王）／WEリーグ 1,408分",
      None,
      [("得点", 0.56, "0.56"), ("xG", 0.53, "0.53")],
      0.6, "バー軸: 0-0.6 /90（量と転換の両方が安定）",
      [("決定力", 16, "16"), ("判断力", 16, "16"), ("意志の強さ", 15, "15"),
       ("テクニック", 14, "14"), ("オフザボール", 14, "14"), ("PK", 14, "14")],
      [("直観力", 5, "5"), ("強靭さ", 8, "8")],
      ["運搬は低い: ドリブル 0.90/90",
       "プログレッシブパス 0.67/90・左足は弱め",
       "→ 対策の本体は「彼女でなく供給側を止める」"])

d.text((72, 1022), "数値は台本§4の実記録のみ。per90 は WEリーグ分、試合数・得点・アシストは全大会分（分母は混在させていない）",
       font=F(SANS_R, 23), fill=MUTED)
img.save(OUT + "slide-keyplayers-stats.png")
print("saved stats")

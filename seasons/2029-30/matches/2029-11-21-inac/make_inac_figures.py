# -*- coding: utf-8 -*-
"""INAC神戸戦（2029-11-21）試合前プレゼン用 図解4点（Q-1370）。
仕様: files/assets/presentation.py の render_pitch_figure（全面・模式図）。
座標はメートル（x=0左ゴールライン〜105右, y=0画面上タッチライン〜68下）。

向きの規約（台本§3-1の図一覧どおり）:
  ノジマは左へ守る（ノジマGKは左端、INAC GKは右端）。
  画面上＝INAC左／ノジマ右、画面下＝INAC右／ノジマ左。
  → INAC左（Kingetsu・Yumura）は y 小、INAC右（Mizuno・Aikawa）は y 大。
  → ノジマ右（Shimabukuro・Tomoe）は y 小、ノジマ左（Nagao・Viklund）は y 大。
  ※セレッソ戦図（ノジマ左＝画面上）とはノジマの左右が逆。流用時は y を反転する。
背番号はチームシート§3bの実番号（INAC）／従来図の実番号（ノジマ）。
数値は台本§4・§5の実記録のみ。
"""
import sys
sys.path.insert(0, "/home/hatch/workspace/goals/fm27-tactics-and-recruitment/files/assets")
from presentation import render_pitch_figure
from PIL import Image, ImageDraw, ImageFont

OUT = "/home/hatch/workspace/goals/fm27-tactics-and-recruitment/files/matches/2029-11-21-inac/"

W, H = 1920, 1080
_right = W - 620
_area = (72, 208, _right, H - 118)
_s = min((_area[2] - _area[0]) / 105, (_area[3] - _area[1]) / 68)
_pw, _ph = 105 * _s, 68 * _s
_ox = _area[0] + (_area[2] - _area[0] - _pw) / 2
_oy = _area[1] + (_area[3] - _area[1] - _ph) / 2

def scr(p):
    return (_ox + p[0] * _s, _oy + p[1] * _s)

def draw_matchups(img, pairs, posmap):
    d = ImageDraw.Draw(img, "RGBA")
    for a, b in pairs:
        pa, pb = scr(posmap[a]), scr(posmap[b])
        d.line([pa, pb], fill=(197, 160, 90, 190), width=4)
        for p in (pa, pb):
            d.ellipse([p[0] - 5, p[1] - 5, p[0] + 5, p[1] + 5],
                      fill=(197, 160, 90, 220))
    return img

def P(name, number, team, pos):
    return {"name": name, "number": number, "team": team, "pos": pos}

TOP = "画面上＝INAC左／ノジマ右"
BOT = "画面下＝INAC右／ノジマ左"

# ---------------- 図1: INAC保持（攻撃←左）× ノジマ非保持ブロック ----------------
inac1 = [
    P("Miyaji", 46, "gk", (99, 34)),
    P("Kingetsu", 18, "opponent", (64, 8)), P("Miyake", 5, "opponent", (74, 25)),
    P("M.Ota", 3, "opponent", (74, 43)), P("Mizuno", 14, "opponent", (64, 60)),
    P("Kimura", 12, "opponent", (57, 34)),
    P("Taranto", 15, "opponent", (47, 22)), P("Hayashi", 8, "opponent", (47, 46)),
    P("Yumura", 11, "opponent", (33, 8)), P("Aikawa", 7, "opponent", (36, 58)),
    P("Ueno", 9, "opponent", (24, 31)),
]
nojima1 = [
    P("Iwasaki", 1, "gk", (5, 34)),
    P("Shimabukuro", 17, "nojima", (23, 12)), P("Sokolowska", 4, "nojima", (19, 27)),
    P("Tsutsui", 2, "nojima", (19, 41)), P("Nagao", 19, "nojima", (23, 56)),
    {**P("Barreiros", 16, "nojima", (31, 34)), "label_offset": (16, 16)},
    P("Sasai", 12, "nojima", (38, 23)), P("Hazekawa", 15, "nojima", (35, 47)),
    P("Tomoe", 32, "nojima", (43, 15)),
    {**P("Otake", 10, "nojima", (41, 34)), "label_offset": (-14, 20)},
    P("Viklund", 14, "nojima", (39, 52)),
]
pos1 = {p["name"]: p["pos"] for p in inac1 + nojima1}
pairs1 = [("Aikawa", "Nagao"), ("Yumura", "Shimabukuro"),
          ("Ueno", "Tsutsui"), ("Kimura", "Otake"), ("Taranto", "Sasai")]
img1 = render_pitch_figure(
    title="INAC保持：起点Kimura→右のAikawa→終端Ueno。断つのは起点と運び手",
    kicker="スライド5 保持（INACの攻撃）× ノジマ非保持 4-3-3系",
    players=inac1 + nojima1,
    ball=(54, 37),
    zones=[(48, 22, 64, 46)],
    top_label=TOP, bottom_label=BOT,
    attack_label="INAC攻撃 ←",
    notes=[
        "金ゾーン：Kimuraの受けエリア",
        "Otake＋Barreirosで挟む（§5-2）",
        "Kimura：プログレッシブパス9.24/90",
        "Aikawa：ドリブル7.11/90・カットイン",
        "Ueno：全大会14得点の終端",
        "左WはYumura本命",
        "（Kuwaharaの出場可否は微妙）",
        "金の線：主要対面（台本§3-1・§5）",
    ],
    footer="模式図（予想布陣・実測ではない）",
)
img1 = draw_matchups(img1, pairs1, pos1)
img1.save(OUT + "slide5-matchup-inac-possession.png")
print("saved fig1")

# ---------------- 図2: ノジマ保持（攻撃→右）× INAC非保持ブロック ----------------
nojima2 = [
    P("Iwasaki", 1, "gk", (6, 34)),
    P("Shimabukuro", 17, "nojima", (28, 11)), P("Sokolowska", 4, "nojima", (22, 26)),
    P("Tsutsui", 2, "nojima", (22, 42)), P("Nagao", 19, "nojima", (30, 59)),
    P("Barreiros", 16, "nojima", (36, 34)),
    {**P("Sasai", 12, "nojima", (52, 25)), "label_offset": (0, 18)},
    P("Hazekawa", 15, "nojima", (46, 22)),
    P("Tomoe", 32, "nojima", (69, 6)),
    P("Otake", 10, "nojima", (72, 34)),
    {**P("Viklund", 14, "nojima", (59, 53)), "label_offset": (-8, 0)},
]
inac2 = [
    P("Miyaji", 46, "gk", (99, 34)),
    P("Kingetsu", 18, "opponent", (80, 12)), P("Miyake", 5, "opponent", (84, 28)),
    P("M.Ota", 3, "opponent", (84, 40)), P("Mizuno", 14, "opponent", (80, 56)),
    P("Kimura", 12, "opponent", (70, 34)),
    P("Taranto", 15, "opponent", (64, 24)), P("Hayashi", 8, "opponent", (64, 44)),
    P("Yumura", 11, "opponent", (58, 10)), P("Aikawa", 7, "opponent", (58, 58)),
    P("Ueno", 9, "opponent", (52, 34)),
]
pos2 = {p["name"]: p["pos"] for p in nojima2 + inac2}
pairs2 = [("Viklund", "Mizuno"), ("Tomoe", "Kingetsu"),
          ("Otake", "M.Ota"), ("Sasai", "Taranto")]
img2 = render_pitch_figure(
    title="ノジマ保持：主戦場は左サイド。Aikawaの背後とMizuno対面から崩す",
    kicker="スライド6 非保持（INACの守備）× ノジマ保持",
    players=nojima2 + inac2,
    ball=(41, 29),
    zones=[(60, 44, 86, 67)],
    top_label=TOP, bottom_label=BOT,
    attack_label="ノジマ攻撃 →",
    notes=[
        "金ゾーン：主戦場候補＝ノジマ左",
        "Aikawaの背後〜Mizuno対面（§5-1）",
        "Aikawaの守備は薄い",
        "（マーキング5-7・タックル7-10）",
        "Mizuno：マーキング7・ヘディング6",
        "Miyaji：空中対応に弱さ",
        "（高さ9・飛び出し9・パンチング5）",
        "金の線：主要対面（台本§3-2・§5）",
    ],
    footer="模式図（予想布陣・実測ではない）",
)
img2 = draw_matchups(img2, pairs2, pos2)
img2.save(OUT + "slide6-matchup-nojima-possession.png")
print("saved fig2")

# ---------------- 図4: マッチアップ焦点（Aikawa対Nagao両方向／Kimura対プレス） ----------------
inac4 = [
    P("Aikawa", 7, "opponent", (36, 58)),
    P("Kimura", 12, "opponent", (58, 34)),
    P("Taranto", 15, "opponent", (47, 22)),
    P("Ueno", 9, "opponent", (28, 34)),
    P("Miyake", 5, "opponent", (76, 25)), P("M.Ota", 3, "opponent", (76, 43)),
]
nojima4 = [
    P("Nagao", 19, "nojima", (24, 54)),
    P("Viklund", 14, "nojima", (36, 48)),
    P("Barreiros", 16, "nojima", (46, 42)),
    P("Otake", 10, "nojima", (51, 28)),
    P("Sokolowska", 4, "nojima", (18, 30)),
]
img4 = render_pitch_figure(
    title="焦点の2局面：Aikawaは集団で受け、Kimuraは受ける前に潰す",
    kicker="マッチアップ図（台本§5）",
    players=inac4 + nojima4,
    ball=(32, 54),
    zones=[(18, 42, 44, 67), (48, 22, 66, 46)],
    arrows=[((36, 58), (27, 47), "run"),      # Aikawa カットイン
            ((58, 34), (42, 25), "pass"),      # Kimura プログレッシブパス
            ((51, 28), (55, 32), "run")],      # Otake のプレス
    top_label=TOP, bottom_label=BOT,
    attack_label="INAC攻撃 ←",
    notes=[
        "Aikawa対Nagao（ドリブル7.11/90）",
        "単独では分が悪い：",
        "Viklundの戻り＋Barreirosのカバー",
        "逆方向：Aikawaの守備は薄く",
        "（マーキング5-7・タックル7-10）",
        "Nagaoのオーバーラップが狙い目",
        "Kimura：プログレッシブパス9.24/90",
        "成功率94%／強靭さ3。受ける前に潰す",
    ],
    footer="模式図（予想布陣・実測ではない）／焦点選手のみ表示",
)
img4.save(OUT + "slide-matchup-focus.png")
print("saved fig4")

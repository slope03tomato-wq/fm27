#!/usr/bin/env python3
"""索引図版: 仮説判定マップと候補の優先度/検証容易さ図。
判定は各資料の仮説地図の現判定を4区分へ写したもの。候補図の位置は
議論のための順序付けであり、効果量・確率・工数の推定値ではない。
"""
import pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BASE = pathlib.Path(__file__).resolve().parent
NAVY, STEEL, GOLD = "#0B2535", "#8597B2", "#C49363"
plt.rcParams["font.family"] = "Noto Sans CJK JP"
plt.rcParams["axes.unicode_minus"] = False

# 区分: 0主因に含まれる 1部分・副因 2未分離・未測定 3主因として不支持
COLORS = [NAVY, STEEL, "#E8DFD2", "#FFFFFF"]
TCOLORS = ["#FFFFFF", "#FFFFFF", NAVY, "#8A8A8A"]
items = [
    ("1 長保持", [("A 時間効果",3),("B 累積・見かけ",0),("C 開始条件の選択",0),("D 前進・到達",0),("E 文脈",1),("F 代償",3)]),
    ("2 Kitahara", [("A 受け手一択",0),("B Hazekawa高さ",0),("C 役割分担",0),("D 個人の質",1),("E 定義・選択",0),("F 利得・代償",1)]),
    ("3 左被クロス", [("A 上げさせる過程",3),("B 到達・弾道",0),("C 人数・マーク",0),("D GK判断",3),("E 小標本",1),("F 設計の代償",2)]),
    ("4 ブロック出口", [("A 受け手不在",0),("B クリア着地",0),("C 逆因果",0),("D 設計の代償",1),("E 文脈",1),("F 再攻撃・消耗",1)]),
    ("5 奪取1本目", [("A 確保→出直し",0),("B 良い奪取の選択",2),("C 奪取ゾーン",1),("D 相手の戻り",1),("E 文脈",1),("F 機会の代償",1)]),
    ("6 ワイド入口", [("A HS経由パス",0),("B 運搬",3),("C クロス到達",0),("D こぼれ",3),("E 分母違い",1),("F 入口の偏り",3)]),
    ("7 Sasai集中", [("A 代替不在",1),("B 集める設計",2),("C 文脈の交絡",1),("D 疲労低下",3),("E 合理的集中",1),("F 同時喪失",1)]),
    ("8 プレス", [("A ロング化",1),("B 到達抑制",0),("C 第一選択の見かけ",1),("D ワイド着地回収",0),("E 相手差",1),("F 被クロス代償",1)]),
    ("9 Tomoe戻し", [("A 受領条件",1),("B 内側の寄せ",0),("C 作り直し機能",0),("D 相手SB対応",2),("E 反対側分岐",0),("F 代償",1)]),
    ("10 コーナー", [("A 弾道",1),("B 人数・配置",2),("C こぼれ回収",2),("D 定義差・偏り",0),("E 比較条件",0),("F 委任の代償",3)]),
]
fig, ax = plt.subplots(figsize=(13, 7.6))
ax.set_xlim(0, 6); ax.set_ylim(-1.25, 10); ax.axis("off")
for r, (name, hyps) in enumerate(items):
    y = 9 - r
    ax.text(-0.08, y + 0.5, name, ha="right", va="center", fontsize=10.5, color=NAVY, fontweight="bold")
    for c, (label, cat) in enumerate(hyps):
        box = FancyBboxPatch((c + 0.03, y + 0.08), 0.94, 0.84,
                             boxstyle="round,pad=0.02,rounding_size=0.06",
                             facecolor=COLORS[cat], edgecolor=STEEL, linewidth=0.9)
        ax.add_patch(box)
        ax.text(c + 0.5, y + 0.5, label, ha="center", va="center", fontsize=8.6,
                color=TCOLORS[cat], wrap=True)
ax.set_title("図1 10項目の仮説判定マップ（各資料の仮説地図の現判定を写したもの）",
             fontsize=13, color=NAVY, fontweight="bold", loc="left", pad=14)
legend = [("主因に含まれる", 0), ("部分支持・副因", 1), ("未分離・未測定", 2), ("主因として不支持", 3)]
for i, (lab, cat) in enumerate(legend):
    x = i * 1.55
    ax.add_patch(FancyBboxPatch((x, -0.62), 0.28, 0.3, boxstyle="round,pad=0.01,rounding_size=0.04",
                                facecolor=COLORS[cat], edgecolor=STEEL))
    ax.text(x + 0.34, -0.47, lab, fontsize=9, color=NAVY, va="center")
ax.text(0, -1.05, "注: 判定区分の写像であり、寄与率・効果量ではない。仮説は排他ではなく合成して現象を作りうる。詳細は各資料の仮説地図を参照。",
        fontsize=8.5, color="#555555")
fig.tight_layout()
fig.savefig(BASE / "fig1-hypothesis-judgment-map.png", dpi=200, bbox_inches="tight")
plt.close(fig)

# 候補図: x=検証の容易さ(左:記録・集計のみ / 中:2D確認・観察 / 右:設定変更を伴う観察)
# y=優先度の提案(上:他項目の前提・横断で効く / 下:単独・後段)。位置は順序付けのみ。
cands = [
    ("1-2 起点フラグ再集計", 0.6, 8.6), ("6-1 供給手段別集計", 0.6, 7.8),
    ("10-2 コーナー記録継続", 0.6, 6.4), ("1-1 検証指標の並行記録", 0.6, 7.1),
    ("8-1 プレス指標差し替え", 0.7, 8.2), ("5-1 A-1運用の明文化", 1.6, 8.4),
    ("2-3 候補場面14+9回2D確認", 1.6, 7.9), ("3-2 GK距離14本2D確認", 1.6, 6.7),
    ("4-3 候補への配球2D集計", 1.6, 7.4), ("8-2 ワイド着地配置2D確認", 1.6, 8.0),
    ("10-1 ミドルボール意図確認", 1.6, 6.1), ("9-1 反対側分岐の観察", 2.6, 8.3),
    ("2-1 Hazekawa高さ観察", 2.6, 7.6), ("3-1 左側別対応", 2.6, 7.2),
    ("4-1 受け手1枚の戻り上限", 2.6, 6.8), ("7-1 コーナー分散", 2.6, 6.0),
    ("2-2 IF/WB役割入替観察", 2.6, 5.6),
]
fig, ax = plt.subplots(figsize=(12.5, 7.4))
for x0, lab in [(0, "記録・集計のみ"), (1, "2D確認・観察の既定"), (2, "設定変更を伴う観察")]:
    ax.axvspan(x0 + 0.05, x0 + 0.95, color="#F3EEE6" if x0 % 2 == 0 else "#EAF0F6", zorder=0)
    ax.text(x0 + 0.5, 9.25, lab, ha="center", fontsize=10, color=NAVY, fontweight="bold")
for lab, x, y in cands:
    ax.scatter([x], [y], s=90, color=GOLD, edgecolors=NAVY, linewidths=1.1, zorder=3)
    ax.text(x + 0.045, y, lab, fontsize=9, color=NAVY, va="center")
ax.set_xlim(0, 3.62); ax.set_ylim(5.1, 9.6)
ax.set_xticks([]); ax.set_yticks([])
for s in ax.spines.values():
    s.set_color(STEEL)
ax.set_ylabel("優先度の提案（上ほど先）", fontsize=10.5, color=NAVY)
ax.set_xlabel("検証の容易さ →（右ほど実施の負担と現行戦術との衝突が大きい）", fontsize=10.5, color=NAVY)
ax.set_title("図2 候補の優先度と検証容易さ（議論のための順序付け）",
             fontsize=13, color=NAVY, fontweight="bold", loc="left")
fig.text(0.01, -0.01, "注: 位置は順序付けであり、効果量・成功確率・工数の推定値ではない。優先度は「他項目の判定の前提になるか」を基準にした提案で、承認で入れ替えてよい。",
         fontsize=8.5, color="#555555")
fig.tight_layout()
fig.savefig(BASE / "fig2-candidate-priority.png", dpi=200, bbox_inches="tight")
plt.close(fig)
print("done", list(BASE.glob("*.png")))

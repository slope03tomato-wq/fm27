#!/usr/bin/env python3
"""Sasai／Hazekawa負荷と代替 図版生成。数値は ../sasai-hazekawa-load-analysis.json のみ。
再実行: python3 make_visuals.py（このフォルダにPNG出力）"""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle
import numpy as np

OUT = Path(__file__).resolve().parent
D = json.loads((OUT.parent / "sasai-hazekawa-load-analysis.json").read_text())
NAVY, STEEL, GOLD, RED, INK, MUTED, BG, GRID = (
    "#0B2535", "#8597B2", "#C49363", "#D64541", "#1c2b36", "#5b6b78", "#f7f5f1", "#d9dee4")
SASAI, HAZE = "#2E6E8E", "#C49363"
for f in font_manager.findSystemFonts():
    if "NotoSansCJK" in f:
        font_manager.fontManager.addfont(f)
plt.rcParams.update({"font.family": "Noto Sans CJK JP", "text.color": INK,
                     "axes.edgecolor": GRID, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": INK,
                     "figure.facecolor": BG, "axes.facecolor": BG,
                     "savefig.facecolor": BG})


def header(fig, title, subtitle):
    fig.patches.append(Rectangle((0, 0.885), 1, 0.115, transform=fig.transFigure,
                                 facecolor=NAVY, edgecolor="none", zorder=0))
    fig.patches.append(Rectangle((0, 0.878), 1, 0.007, transform=fig.transFigure,
                                 facecolor=GOLD, edgecolor="none", zorder=0))
    fig.text(0.035, 0.982, title, fontsize=17, fontweight="bold", color="white", va="top")
    fig.text(0.035, 0.92, subtitle, fontsize=10.5, color="#c9d4e2", va="top")


def footer(fig, text):
    fig.text(0.035, 0.018, text, fontsize=8.5, color=MUTED, va="bottom", linespacing=1.5)


def save(fig, name):
    fig.savefig(OUT / name, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(name)


def label_bars(ax, bars, fmt="{:.1f}"):
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.02 * ax.get_ylim()[1],
                fmt.format(b.get_height()), ha="center", fontsize=9, color=INK)


# 図1 機能シェア（チーム総数に対する割合）
fig, ax = plt.subplots(figsize=(10, 5.6))
fig.subplots_adjust(top=0.82, bottom=0.16, left=0.09, right=0.97)
header(fig, "図1 機能の集中 ― チーム総数に占める割合（9試合）",
       "母数: 受け手4,293回／ファイナルサード受け手1,284回／前進10m以上完了パス1,240本／シュート86本／コーナー49本")
funcs = [("receptions", "受け手"), ("final_third_receptions", "ファイナルサード\n受け手"),
         ("progressive_passes_gain10", "前進10m以上\n完了パス"), ("shots", "シュート"),
         ("corner_crosses", "コーナー")]
x = np.arange(len(funcs)); w = 0.36
for i, (name, color) in enumerate((("Sasai", SASAI), ("Hazekawa", HAZE))):
    vals = [100 * D["roster"][name]["functions"].get(k, 0) / D["team_totals"][k]
            for k, _ in funcs]
    bars = ax.bar(x + (i - 0.5) * w, vals, w, color=color, label=name)
    label_bars(ax, bars, "{:.1f}%")
ax.set_xticks(x); ax.set_xticklabels([l for _, l in funcs])
ax.set_ylabel("チーム総数に占める割合（%）"); ax.set_ylim(0, 48)
ax.legend(frameon=False); ax.grid(axis="y", color=GRID, lw=0.7); ax.set_axisbelow(True)
for s in ("top", "right"): ax.spines[s].set_visible(False)
footer(fig, "Sasaiはコーナーの40.8%（20/49本）とファイナルサード受け手の14.6%（188/1,284回）。"
            "Hazekawaは受け手10.8%（463/4,293回）・前進パス10.6%（132/1,240本）。"
            "出場分はSasai 838分・Hazekawa 655分で、割合は出場分の差を含む。")
save(fig, "function-share.png")

# 図2 出場有無×スコア（チームのシュート/90）
fig, axes = plt.subplots(1, 2, figsize=(10, 5.6), sharey=True)
fig.subplots_adjust(top=0.82, bottom=0.18, left=0.08, right=0.97, wspace=0.12)
header(fig, "図2 出場有無とチームのシュート ― スコアで層別（1分単位、9試合）",
       "棒の下の分数が母数。Sasai不在は29分のみ（全てリード時・60分以降）で比較の母数がない")
for ax, name, color in zip(axes, ("Sasai", "Hazekawa"), (SASAI, HAZE)):
    states = ("リード", "同点", "ビハインド")
    x = np.arange(3); w = 0.36
    for i, key in enumerate(("on", "off")):
        vals, mins = [], []
        for st in states:
            v = D["stratified"][name]["by_score"][st][key]
            vals.append(v.get("shots_per90") or 0); mins.append(v.get("minutes", 0))
        bars = ax.bar(x + (i - 0.5) * w, vals, w,
                      color=color if key == "on" else STEEL,
                      label="出場中" if key == "on" else "不在")
        for b, v, m in zip(bars, vals, mins):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.35,
                    f"{v:.1f}\n({m}分)" if m else "0分", ha="center", fontsize=8.5)
    ax.set_xticks(x); ax.set_xticklabels(states); ax.set_title(name, fontsize=12)
    ax.set_ylim(0, 17); ax.grid(axis="y", color=GRID, lw=0.7); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
axes[0].set_ylabel("チームのシュート（本/90分）")
axes[0].legend(frameon=False, loc="upper right")
footer(fig, "Hazekawaはリード時だけ出場中のシュートが多い（14.2対4.4本/90）。同点時は不在の方が多い（7.2対11.1本/90）。"
            "全体の差（9.6対7.4本/90）はスコア構成の差を含むため、依存の証拠として単独では使わない。")
save(fig, "presence-by-score.png")

# 図3 時間帯別の個人出力（受け手/90と走行距離/90）
fig, axes = plt.subplots(1, 2, figsize=(10, 5.6))
fig.subplots_adjust(top=0.82, bottom=0.18, left=0.08, right=0.97, wspace=0.16)
header(fig, "図3 時間帯別の負荷と関与（9試合、出場分が分母）",
       "走行距離は1秒間隔座標の移動合計。Hazekawaの60分以降は96分のみで、残った試合への偏りを含む")
bands = ("0-30分", "30-60分", "60-75分", "75分以降")
for ax, key, ylabel in zip(axes, ("receptions_per90", "dist_km_per90"),
                           ("受け手（回/90分）", "走行距離（km/90分）")):
    x = np.arange(4); w = 0.36
    for i, (name, color) in enumerate((("Sasai", SASAI), ("Hazekawa", HAZE))):
        vals = [D["targets"][name]["bands"][b][key] or 0 for b in bands]
        bars = ax.bar(x + (i - 0.5) * w, vals, w, color=color, label=name)
        label_bars(ax, bars)
    ax.set_xticks(x); ax.set_xticklabels(bands, fontsize=9)
    ax.set_ylabel(ylabel); ax.grid(axis="y", color=GRID, lw=0.7); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
axes[0].legend(frameon=False)
footer(fig, "分母（出場分）: Sasai 270／289／126／153分、Hazekawa 270／288／58／38分。"
            "Hazekawaの受け手は終盤に減っていないが、60分以降も出続けた試合だけの数値であり、疲労がない証拠にはならない。")
save(fig, "load-by-band.png")

# 図4 代替候補の機能（受け手/90 × 前進パス/90、点の大きさ=出場分）
fig, ax = plt.subplots(figsize=(10, 5.8))
fig.subplots_adjust(top=0.82, bottom=0.16, left=0.09, right=0.97)
header(fig, "図4 代替候補の機能の近さ（9試合、90分換算）",
       "横=受け手（回/90）、縦=前進10m以上完了パス（本/90）。点の大きさは出場分")
names = ["Sasai", "Hazekawa", "Nakao", "Kiryu", "Hamada", "Kamogawa", "Barreiros"]
colors = {"Sasai": SASAI, "Hazekawa": HAZE}
for name in names:
    r = D["roster"][name]
    x = r["functions_per90"]["receptions"]; y = r["functions_per90"]["progressive_passes_gain10"]
    ax.scatter(x, y, s=r["minutes"] * 0.55, color=colors.get(name, STEEL),
               alpha=0.75, edgecolor="white", linewidth=1.2)
    off = {"Nakao": (-58, -4), "Kiryu": (10, 10), "Barreiros": (12, -16)}.get(name, (10, 8))
    ax.annotate(f"{name}\n{int(r['minutes'])}分", (x, y), textcoords="offset points",
                xytext=off, fontsize=9.5)
ax.set_xlabel("受け手（回/90分）"); ax.set_ylabel("前進10m以上完了パス（本/90分）")
ax.grid(color=GRID, lw=0.7); ax.set_axisbelow(True)
for s in ("top", "right"): ax.spines[s].set_visible(False)
footer(fig, "Hazekawa（63.7回・18.2本/90）に最も近いのはNakao（50.8回・13.3本/90、278分）とKiryu（51.2回・13.7本/90、171分）だが、"
            "受け手で約13回/90、前進パスで約5本/90届かない。Kiryuの受け手は右ワイド集中で、受領ゾーンが異なる。")
save(fig, "alternatives.png")

# 図5 受領ゾーン（5レーン×3サードの割合、ピッチ模式のヒートマップ）
fig, axes = plt.subplots(1, 2, figsize=(10, 6.0))
fig.subplots_adjust(top=0.84, bottom=0.14, left=0.07, right=0.97, wspace=0.14)
header(fig, "図5 受け手のゾーン分布（実測の集計、9試合）",
       "5レーンはペナルティエリア幅40.32m基準（中央9.16m以内・ハーフスペース20.16m以内）。攻撃方向は上、左が左")
lanes = ["左ワイド", "左ハーフスペース", "中央", "右ハーフスペース", "右ワイド"]
thirds = ["ファイナルサード", "ミドルサード", "自陣サード"]
for ax, name in zip(axes, ("Sasai", "Hazekawa")):
    zones = D["targets"][name]["reception_zones"]
    total = sum(zones.values())
    grid = np.array([[100 * zones.get(t + l, 0) / total for l in lanes] for t in thirds])
    im = ax.imshow(grid, cmap="YlGnBu", vmin=0, vmax=22, aspect="auto")
    for i in range(3):
        for j in range(5):
            ax.text(j, i, f"{grid[i, j]:.1f}%", ha="center", va="center", fontsize=9,
                    color="white" if grid[i, j] > 13 else INK)
    ax.set_xticks(range(5)); ax.set_xticklabels(
        ["左\nワイド", "左ハーフ\nスペース", "中央", "右ハーフ\nスペース", "右\nワイド"], fontsize=8.5)
    ax.set_yticks(range(3)); ax.set_yticklabels(thirds, fontsize=9)
    ax.set_title(f"{name}（受け手{total}回）", fontsize=12)
footer(fig, "Sasaiは右ハーフスペース（ミドル＋ファイナルで39.0%）と中央に寄り、Hazekawaは左ハーフスペースと中央に寄る。"
            "代替は人数ではなく、この受領ゾーンで受けられるかが条件になる。")
save(fig, "reception-zones.png")
print("done")

#!/usr/bin/env python3
"""長い保持攻撃（45秒超）の開始・滞在・終了エリアのピッチ図（図7）。

ノエル指示（2026-12-09）に基づきリリが作成。入力は
long-possession-zone-map.json（.fmlens 9試合の実集計）のみ。
再実行: python3 make_zone_map.py
"""
import json, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle
import matplotlib.colors as mcolors
import numpy as np

OUT = pathlib.Path(__file__).resolve().parent
D = json.loads((OUT.parent / "long-possession-zone-map.json").read_text(encoding="utf-8"))

NAVY, STEEL, GOLD, INK, MUTED, BG, GRID = (
    "#0B2535", "#8597B2", "#C49363", "#1c2b36", "#5b6b78", "#f7f5f1", "#d9dee4")
for f in font_manager.findSystemFonts():
    if "NotoSansCJK" in f:
        font_manager.fontManager.addfont(f)
plt.rcParams.update({"font.family": "Noto Sans CJK JP", "text.color": INK,
                     "figure.facecolor": BG, "axes.facecolor": BG,
                     "savefig.facecolor": BG})

N = D["definition"]["n_long"]
TOTAL_DWELL = D["definition"]["total_dwell_s"]
# レーン境界（横位置 m、中央線=0）: ワイド|HS|中央|HS|ワイド
LANE_EDGES = [34.0, 20.16, 9.16, -9.16, -20.16, -34.0]  # 画面上（自チーム左）→下
THIRD_EDGES = [0.0, 35.0, 70.0, 105.0]
THIRD_LABELS = ["自陣サード", "ミドルサード", "ファイナルサード"]
LANE_LABELS = ["左ワイド", "左ハーフ\nスペース", "中央", "右ハーフ\nスペース", "右ワイド"]

cmap = mcolors.LinearSegmentedColormap.from_list("nz", ["#eef1f5", STEEL, NAVY])


def header(fig, title, subtitle):
    fig.patches.append(Rectangle((0, 0.93), 1, 0.07, transform=fig.transFigure,
                                 facecolor=NAVY, edgecolor="none", zorder=0))
    fig.patches.append(Rectangle((0, 0.927), 1, 0.003, transform=fig.transFigure,
                                 facecolor=GOLD, edgecolor="none", zorder=0))
    fig.text(0.02, 0.985, title, fontsize=16, fontweight="bold", color="white", va="top")
    fig.text(0.02, 0.945, subtitle, fontsize=10, color="#c9d4e2", va="top")


def panel(ax, title, grid, mode):
    pcts = np.array([[grid[t][l]["pct"] for l in range(5)] for t in range(3)])
    vmax = max(pcts.max(), 1e-9)
    ax.set_title(title, fontsize=12.5, fontweight="bold", color=NAVY, loc="left", pad=6)
    # セル: x=サード(左→右=攻撃方向), y=レーン(上=自チーム左)
    for t in range(3):
        for l in range(5):
            x0, x1 = THIRD_EDGES[t], THIRD_EDGES[t + 1]
            y1, y0 = LANE_EDGES[l], LANE_EDGES[l + 1]  # 上端, 下端
            p = pcts[t][l]
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0,
                                   facecolor=cmap(p / vmax), edgecolor="white", lw=1.6))
            cell = grid[t][l]
            tc = "white" if p / vmax > 0.45 else NAVY
            if mode == "count":
                txt = f"{cell['n']}局面\n{p:.1f}%"
                fs = 10.5
            else:
                avg = D["dwell_avg_s_per_seq"][t][l]
                txt = f"{cell['n']:,.0f}秒\n{p:.1f}%（平均{avg:.1f}秒/局面）"
                fs = 9.5
            ax.text((x0 + x1) / 2, (y0 + y1) / 2, txt, ha="center", va="center",
                    fontsize=fs, fontweight="bold", color=tc, linespacing=1.45)
    # ピッチ外形と目印
    ax.add_patch(Rectangle((0, -34), 105, 68, fill=False, edgecolor=NAVY, lw=1.8))
    ax.plot([52.5, 52.5], [-34, 34], color="white", lw=1.2, alpha=0.7)
    ax.annotate("", xy=(101, -38.2), xytext=(93, -38.2),
                arrowprops=dict(arrowstyle="->", color=GOLD, lw=2), annotation_clip=False)
    ax.text(91, -38.2, "攻撃方向", fontsize=8.5, color=NAVY, va="center", ha="right",
            fontweight="bold")
    ax.set_xlim(-1, 106); ax.set_ylim(-41, 35.5)
    ax.set_xticks([17.5, 52.5, 87.5]); ax.set_xticklabels(THIRD_LABELS, fontsize=9.5, color=MUTED)
    ax.set_yticks([27.1, 14.7, 0, -14.7, -27.1]); ax.set_yticklabels(LANE_LABELS, fontsize=8.5, color=MUTED)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)


def main():
    fig, axes = plt.subplots(3, 1, figsize=(12, 12.4))
    header(fig, "長い保持攻撃（45秒超）の地理 ― 開始・滞在・終了エリア",
           f"図7　対象：9試合・45秒超の保持局面 {N}局面。色の濃さは各パネル内の割合の大きさ（パネル間で濃淡は比較しない）")
    panel(axes[0], f"パネル1　開始エリア（{N}局面・割合は{N}局面中の%）", D["start"], "count")
    panel(axes[1], f"パネル2　滞在エリア（合計{TOTAL_DWELL:,.0f}秒・割合は滞在合計中の%）", D["dwell"], "dwell")
    panel(axes[2], f"パネル3　終了エリア（{N}局面・割合は{N}局面中の%）", D["end"], "count")
    fig.text(0.02, 0.012,
             "注記：滞在・終了は保持の途中で決まる量のため、本図では過程の記述としてのみ扱い、原因や効果を示すものではない（開始=仮説Cの開始条件、滞在・終了=仮説Dの前進・到達過程の記述）。\n"
             "開始エリアの偏りは、長く続けられる条件の選択の結果の記述であり、狙って再現するものではない。滞在の「平均○秒/局面」は、そのエリアに入った局面だけではなく全158局面で割った値。\n"
             "終了エリアは「その保持局面が終わった位置」であり、得点位置やシュート位置ではない。本図は模式図ではなく、対象158局面の実集計に基づく。\n"
             "エリア定義：5レーン（中央=中央線から9.16m以内／ハーフスペース=20.16m以内／ワイド=20.16m超）×3サード（縦3等分）。画面上=自チーム左サイド、攻撃方向は右。",
             fontsize=8.5, color=MUTED, va="bottom", linespacing=1.55)
    fig.tight_layout(rect=[0, 0.08, 1, 0.925])
    fig.savefig(OUT / "zone-map.png", dpi=200)
    print("wrote zone-map.png")


if __name__ == "__main__":
    main()

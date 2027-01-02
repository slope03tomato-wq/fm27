#!/usr/bin/env python3
"""T-04 新主指標（2026-12-12、ユーザー見解）の図と手段マップの更新。

数値の正本: ../t04-main-indicators-2026-12-12.md／.json（既存9試合）。
図4=けん制（帯別の相手の押し込み、ノジマ守備と鏡像）、
図5=セカンドボール回収（クリアの回収・確保、空中戦。分母併記）。
手段マップは新主指標（けん制／セカンドボール／カウンター副次）と
保留（シーズン半分まで）の扱いに合わせて作り直す。
判定には使わない（保留中）。
"""
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch

plt.rcParams["font.family"] = "Noto Sans CJK JP"
plt.rcParams["axes.unicode_minus"] = False
BASE = pathlib.Path(__file__).resolve().parent
VIS = BASE / "visuals"
NAVY, STEEL, GOLD, PALE = "#0B2535", "#8597B2", "#C49363", "#EAF0F5"


def clean(ax):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(STEEL)
    ax.tick_params(colors=NAVY, labelsize=10)


def labels(ax, bars, texts, dy=0.02):
    top = ax.get_ylim()[1]
    for b, t in zip(bars, texts):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + top * dy, t,
                ha="center", va="bottom", fontsize=10.5, color=NAVY, fontweight="bold")


# ---------- 図4: けん制（帯別の押し込み） ----------
fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4))
fig.suptitle("図4 T-04 けん制（新主指標・保留中）：前線に残した局面では相手は人数を掛けず、ラインも低い（両軍共通の勾配）",
             fontsize=12, color=NAVY, fontweight="bold", y=1.0)
bands = ["A ライン際", "B 残しあり", "C 残しなし"]
ax = axes[0]
noj = [2.0, 1.0, 7.0]      # 相手が守備側サード内の人数（中央値）ノジマ守備
mir = [4.0, 2.0, 8.0]      # 鏡像
x = np.arange(3); w = 0.38
b1 = ax.bar(x - w / 2, noj, w, color=GOLD, edgecolor=NAVY, linewidth=0.6, label="ノジマ守備（415局面）")
b2 = ax.bar(x + w / 2, mir, w, color=STEEL, edgecolor=NAVY, linewidth=0.6, label="鏡像・相手守備（503局面）")
ax.set_xticks(x); ax.set_xticklabels(["A ライン際\n（40／57局面）", "B 残しあり\n（15／21局面）", "C 残しなし\n（360／425局面）"], fontsize=9)
ax.set_ylim(0, 9.5); ax.set_ylabel("相手フィールド選手のうち自陣サードにいる人数（中央値）", color=NAVY)
ax.set_title("押し込みの人数：残した帯ほど少ない", fontsize=10.5, color=NAVY)
labels(ax, b1, ["2.0人", "1人", "7.0人"]); labels(ax, b2, ["4人", "2人", "8人"])
ax.set_yticks([]); clean(ax)
ax.legend(fontsize=9, frameon=False, loc="upper left")

ax = axes[1]
noj = [57.9, 64.6, 44.2]   # 相手ラインから自ゴールまでの距離（中央値）。小さいほど押し込んでいる
mir = [55.6, 61.7, 47.7]
b1 = ax.bar(x - w / 2, noj, w, color=GOLD, edgecolor=NAVY, linewidth=0.6, label="ノジマ守備")
b2 = ax.bar(x + w / 2, mir, w, color=STEEL, edgecolor=NAVY, linewidth=0.6, label="鏡像・相手守備")
ax.set_xticks(x); ax.set_xticklabels(["A ライン際", "B 残しあり", "C 残しなし"], fontsize=9.5)
ax.set_ylim(0, 76); ax.set_ylabel("相手ラインから自ゴールまでの距離（m・中央値）", color=NAVY)
ax.set_title("相手ラインの高さ：残した帯ほどラインが低い（距離が大きい）", fontsize=10.5, color=NAVY)
labels(ax, b1, ["57.9m", "64.6m", "44.2m"]); labels(ax, b2, ["55.6m", "61.7m", "47.7m"])
ax.set_yticks([]); clean(ax)
ax.legend(fontsize=9, frameon=False, loc="lower left")
fig.tight_layout()
fig.savefig(VIS / "U-04-fig4.png", dpi=180, bbox_inches="tight")
plt.close(fig)

# ---------- 図5: セカンドボール回収 ----------
fig, ax = plt.subplots(figsize=(11.5, 4.4))
fig.suptitle("図5 T-04 セカンドボール回収（新主指標・保留中）：回収は両軍とも低く、拾えた後の確保はノジマが高い",
             fontsize=12, color=NAVY, fontweight="bold", y=1.0)
items = ["クリアの回収\n（着地後の最初の\nボールイベント）", "回収した分の確保\n（保持5秒以上または\n完了パスへ）", "クリア全体での確保", "空中戦の勝ち割合\n（自陣サード内）"]
noj = [15.9, 81.8, 13.0, 56.2]
mir = [18.9, 65.0, 12.3, 49.4]
denoms = ["11/69本", "9/11本", "9/69本", "64件"]
denoms_m = ["20/106本", "13/20本", "13/106本", "77件"]
y = np.arange(len(items)); h = 0.38
b1 = ax.barh(y + h / 2, noj, h, color=GOLD, edgecolor=NAVY, linewidth=0.6, label="ノジマ守備")
b2 = ax.barh(y - h / 2, mir, h, color=STEEL, edgecolor=NAVY, linewidth=0.6, label="鏡像・相手守備")
ax.set_yticks(y); ax.set_yticklabels(items, fontsize=9.5)
ax.invert_yaxis()
ax.set_xlim(0, 100); ax.set_xlabel("割合（分母は各バーの右に併記）", color=NAVY)
ax.set_title("分母: ノジマ守備のクリア69本／鏡像106本（相手はクリア自体が多い）", fontsize=10.5, color=NAVY)
for bars, vals, ds in ((b1, noj, denoms), (b2, mir, denoms_m)):
    for b, v, d in zip(bars, vals, ds):
        ax.text(v + 2, b.get_y() + b.get_height() / 2, f"{v:.1f}%（{d}）",
                va="center", fontsize=10, color=NAVY, fontweight="bold")
ax.set_xticks([]); clean(ax)
ax.legend(fontsize=9.5, frameon=False, loc="lower right")
fig.tight_layout()
fig.savefig(VIS / "U-04-fig5.png", dpi=180, bbox_inches="tight")
plt.close(fig)


# ---------- 手段マップ（新主指標向けに作り直し） ----------
def means_map(uid, title, rows):
    fig, ax = plt.subplots(figsize=(11.5, 0.62 * (len(rows) + 1) + 0.4))
    ax.set_xlim(0, 100); ax.set_ylim(0, len(rows) + 1); ax.axis("off")
    ax.add_patch(FancyBboxPatch((0, len(rows) + 0.12), 100, 0.8,
                                boxstyle="square,pad=0", fc=NAVY, ec=NAVY))
    ax.text(1.5, len(rows) + 0.52, title, fontsize=13, color="white",
            fontweight="bold", va="center")
    for i, (k, v) in enumerate(rows):
        y = len(rows) - 1 - i
        ax.add_patch(FancyBboxPatch((0, y + 0.08), 24, 0.8, boxstyle="square,pad=0",
                                    fc=GOLD if i == 0 else STEEL, ec="none"))
        ax.text(12, y + 0.48, k, fontsize=11, color="white", fontweight="bold",
                ha="center", va="center")
        ax.add_patch(FancyBboxPatch((25.5, y + 0.08), 74.5, 0.8, boxstyle="square,pad=0",
                                    fc="#F4F7FA", ec=STEEL, lw=0.8))
        ax.text(27, y + 0.48, v, fontsize=11, color=NAVY, va="center")
    fig.tight_layout()
    fig.savefig(VIS / f"{uid}-means.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


means_map("U-04", "T-04（旧U-04）手段マップ：けん制とセカンドボール回収を測る手段と現在の状態（保留中）", [
    ("主指標の置き換え", "済み（2026-12-12ユーザー見解）：けん制＋セカンドボール回収を主指標、カウンターは副次へ"),
    ("初回集計", "済み：9試合415／503局面。けん制の勾配は両軍共通、回収15.9%対18.9%（図4・図5）"),
    ("深さの統制", "一部：深い局面だけでは帯Aが9局面と小さく未分離。定点観測で母数を積む"),
    ("定点観測", "登録済み：試合ごとに同じ物差しで積み、シーズン半分の再集計で初めて判定する"),
    ("図示・可視化", "済み：帯別の押し込み（図4）と回収・確保（図5）。旧主指標の図1〜3は背景材料"),
    ("学術的方法", "帯と深さの結びつきを明記し、深さで揃えた比較を判定の前提にする。得と損は同じ分母で併記"),
])

print("figures done")

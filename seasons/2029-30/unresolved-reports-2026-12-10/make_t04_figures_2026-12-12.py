#!/usr/bin/env python3
"""T-04書き換え（2026-12-12）の図を復旧・新規作成する。

書き換え後のU-04.mdは図の埋め込みが全て消えていたため、元の個別レポートの
フォーマット（§2に図、§4に手段マップ）に合わせて図を入れ直す。
数値の正本は今朝の実測3件（いずれも材料であり、T-04の判定には使わない）:
- 図1 ライン際指標の初回実測: ../t04-line-counter-2026-12-12.md
- 図2 深さで揃えた鏡像: ../t04-depth-mirror-recheck-2026-12-12.md
- 図3 受け手のターン: ../t04-receive-turn-2026-12-12.md
手段マップは新問い（ロングカウンターの脅威）向けに作り直す。
旧図1・図2（確保の再現の会計図）は新問いの図と差し替える。旧会計は§2の表で残る。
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


# ---------- 図1: ライン際指標の初回実測（材料） ----------
fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4))
fig.suptitle("図1 T-04 ライン際アタッカーへの供給（初回実測・材料）：近いほどカウンターになるが、一番近い帯ほど出せていない",
             fontsize=12, color=NAVY, fontweight="bold", y=1.0)
ax = axes[0]
bands = ["ラインの裏\n（29局面）", "0〜5m\n（92局面）", "5〜10m\n（213局面）",
         "10〜15m\n（216局面）", "15m超\n（145局面）"]
sent = [10.3, 12.0, 22.5, 23.1, 21.4]     # 最初の3本以内に出せた
counter = [27.6, 33.7, 25.4, 12.5, 8.3]  # カウンター成立
x = np.arange(len(bands)); w = 0.38
b1 = ax.bar(x - w / 2, sent, w, color=STEEL, edgecolor=NAVY, linewidth=0.6, label="最初の3本以内に出せた")
b2 = ax.bar(x + w / 2, counter, w, color=GOLD, edgecolor=NAVY, linewidth=0.6, label="カウンター成立")
ax.set_xticks(x); ax.set_xticklabels(bands, fontsize=9)
ax.set_ylim(0, 40); ax.set_ylabel("割合（ノジマの自陣ハーフ奪回695局面）", color=NAVY)
ax.set_title("帯別：距離の勾配はカウンター成立にだけ出る", fontsize=10.5, color=NAVY)
labels(ax, b1, [f"{v:.1f}%" for v in sent]); labels(ax, b2, [f"{v:.1f}%" for v in counter])
ax.set_yticks([]); clean(ax)
ax.legend(fontsize=9, frameon=False, loc="upper right")

ax = axes[1]
items = ["ラインまで15m以内に\n受け手がいた", "最初の3本以内に\n出せた", "カウンター成立", "シュートあり"]
nojima = [79.1, 20.6, 19.0, 8.8]
mirror = [90.7, 18.4, 12.7, 5.4]
y = np.arange(len(items)); h = 0.38
b1 = ax.barh(y + h / 2, nojima, h, color=GOLD, edgecolor=NAVY, linewidth=0.6, label="ノジマ（695局面）")
b2 = ax.barh(y - h / 2, mirror, h, color=STEEL, edgecolor=NAVY, linewidth=0.6, label="相手・鏡像（717局面）")
ax.set_yticks(y); ax.set_yticklabels(items, fontsize=9.5)
ax.invert_yaxis()
ax.set_xlim(0, 100); ax.set_xlabel("割合（全体値。深さとラインの高さで揃えた比較は未実施）", color=NAVY)
ax.set_title("鏡像との全体比較：脅威の薄さは全体値では支持されない", fontsize=10.5, color=NAVY)
for bars, vals in ((b1, nojima), (b2, mirror)):
    for b, v in zip(bars, vals):
        ax.text(v + 2, b.get_y() + b.get_height() / 2, f"{v:.1f}%",
                va="center", fontsize=10.5, color=NAVY, fontweight="bold")
ax.set_xticks([]); clean(ax)
ax.legend(fontsize=9, frameon=False, loc="lower right")
fig.tight_layout()
fig.savefig(VIS / "U-04-fig1.png", dpi=180, bbox_inches="tight")
plt.close(fig)

# ---------- 図2: 深さで揃えた鏡像の候補率（背景材料） ----------
fig, ax = plt.subplots(figsize=(11.5, 4.4))
fig.suptitle("図2 T-04 深さで揃えた候補率（背景材料）：深くなるほど消える勾配は両軍共通、同じ深さでは差が残る",
             fontsize=12, color=NAVY, fontweight="bold", y=1.0)
bands = ["0-4m\n（ゴール際まで）", "4-8m", "8-12m", "12m以上\n（エリアに入ったばかり）"]
nojima = [10.7, 20.0, 53.6, 75.0]
mirror = [55.5, 78.9, 67.7, 75.0]
n_no = [169, 45, 28, 12]
n_mi = [247, 38, 31, 20]
x = np.arange(len(bands)); w = 0.38
b1 = ax.bar(x - w / 2, nojima, w, color=GOLD, edgecolor=NAVY, linewidth=0.6, label="ノジマ（254局面）")
b2 = ax.bar(x + w / 2, mirror, w, color=STEEL, edgecolor=NAVY, linewidth=0.6, label="相手・鏡像（336局面）")
ax.set_xticks(x); ax.set_xticklabels(bands, fontsize=9.5)
ax.set_ylim(0, 92); ax.set_ylabel("受け手候補がいた割合", color=NAVY)
labels(ax, b1, [f"{v:.1f}%\n（{n}局面）" for v, n in zip(nojima, n_no)])
labels(ax, b2, [f"{v:.1f}%\n（{n}局面）" for v, n in zip(mirror, n_mi)])
ax.text(0.99, 0.94, "深さ標準化：19.7% 対 61.1%（生の差とほぼ同じ）",
        transform=ax.transAxes, ha="right", fontsize=10.5, color=NAVY, fontweight="bold")
ax.set_yticks([]); clean(ax)
ax.legend(fontsize=9.5, frameon=False, loc="upper left")
fig.tight_layout()
fig.savefig(VIS / "U-04-fig2.png", dpi=180, bbox_inches="tight")
plt.close(fig)

# ---------- 図3: 受領時の向き別ターン（背景材料） ----------
fig, ax = plt.subplots(figsize=(11.5, 4.4))
fig.suptitle("図3 T-04 受け手のターン（材料）：後ろ向きで受けても約6割は前進する。向きは終わりではない",
             fontsize=12, color=NAVY, fontweight="bold", y=1.0)
groups = ["前向き\n（209件）", "横向き\n（318件）", "後ろ向き\n（88件）"]
turned = [None, 59.1, 37.5]   # 前向きは受領時すでに前向きのため「前を向けた」は定義上置かない
advance = [73.2, 62.9, 59.1]
arrive = [84.2, 80.8, 73.9]
x = np.arange(len(groups)); w = 0.26
b2 = ax.bar(x - w, [v if v is not None else 0 for v in turned], w, color=GOLD,
            edgecolor=NAVY, linewidth=0.6, label="前を向けた（2秒以内）")
b3 = ax.bar(x, advance, w, color=STEEL, edgecolor=NAVY, linewidth=0.6, label="前進した")
b4 = ax.bar(x + w, arrive, w, color=NAVY, edgecolor=NAVY, linewidth=0.6, label="ファイナルサード到達")
ax.set_xticks(x); ax.set_xticklabels(groups, fontsize=10)
ax.set_ylim(0, 100); ax.set_ylabel("割合（奪回局面の1本目の完了パス615件、受領時の向き別）", color=NAVY)
labels(ax, b2[1:], ["59.1%", "37.5%"])
ax.text(x[0] - w, 4, "受領時すでに\n前向き", ha="center", fontsize=8.5, color=NAVY)
labels(ax, b3, [f"{v:.1f}%" for v in advance]); labels(ax, b4, [f"{v:.1f}%" for v in arrive])
ax.set_yticks([]); clean(ax)
ax.legend(fontsize=9.5, frameon=False, loc="upper right")
fig.tight_layout()
fig.savefig(VIS / "U-04-fig3.png", dpi=180, bbox_inches="tight")
plt.close(fig)


# ---------- 手段マップ（新問い向けに作り直し） ----------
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


means_map("U-04", "T-04（旧U-04）手段マップ：ロングカウンターの脅威を測る手段と現在の状態", [
    ("物差しの置き換え", "済み：絶対的な候補率をやめ、相手ラインとの距離×鏡像の相対指標へ"),
    ("初回実測", "済み（材料）：帯の勾配と鏡像の全体比較は出た（図1）。定義の正式化は承認待ち"),
    ("深さの統制", "済み（背景材料）：深さ標準化でも候補率の差は残り、設計差として残る（図2）"),
    ("受け手の質", "済み（材料）：受領時の向きで測り直し、後ろ向きでも約6割は前進（図3）"),
    ("図示・可視化", "奪回→ライン際への供給→突破→到達・シュートの遷移図は、正式な再抽出の後に作る"),
    ("学術的方法", "距離は連続量で読み交絡は層別で統制。得と損は同じ分母で併記する"),
])

print("figures done")

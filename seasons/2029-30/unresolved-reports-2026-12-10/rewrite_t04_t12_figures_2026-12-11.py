#!/usr/bin/env python3
"""T-04のGK分をT-12へ移した再構成（2026-12-11ユーザー承認）の図。

数値の正本: ../downstream-t09-t04-f13-2026-12-11.json（T-04の37局面。
GKの長い未完了8局面＝候補へ失われた5＋候補外GK3、距離中央値55.6m・高さ15.3mは
同JSONのrowsから集計）と U-12.md §2（GK起点128局面、2026-12-11訂正後。旧80局面はスロット番号の誤り）。
対象は U-04-fig1/fig2/means、U-09-means（下流測定済み・重要度Bへ更新）、U-12-fig2 のみ。
T-20・F-13の図には触れない。
"""
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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


# ---------- T-04 図1: 37局面の会計と、確保対直行の下流 ----------
fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4))
fig.suptitle("図1 T-04 守り切った直後の1本目：GK分はT-12へ移し、残る問いは確保の再現",
             fontsize=13, color=NAVY, fontweight="bold", y=1.0)
ax = axes[0]
cats = ["確保\n（近い味方へ完了）", "候補へ\nつながった", "GKの長い配球が\n未完了（T-12へ）", "フィールド選手\nのクリア"]
vals = [20, 7, 8, 2]
bars = ax.bar(cats, vals, color=[GOLD, STEEL, NAVY, PALE], edgecolor=NAVY, linewidth=0.6)
ax.set_ylim(0, 25); ax.set_ylabel("局面数（候補あり・配球のあった37局面）", color=NAVY)
ax.set_title("会計：移行8局面は本項目の判定に入れない", fontsize=10.5, color=NAVY)
labels(ax, bars, ["20局面", "7局面", "8局面", "2局面"])
ax.set_yticks([]); clean(ax); ax.tick_params(axis="x", labelsize=9)

ax = axes[1]
x = [0, 1, 2]
w = 0.36
secure = [90.0, 60.0, 10.0]
direct = [85.7, 42.9, 0.0]
b1 = ax.bar([i - w / 2 for i in x], secure, width=w, color=GOLD, edgecolor=NAVY, linewidth=0.6, label="確保20局面")
b2 = ax.bar([i + w / 2 for i in x], direct, width=w, color=STEEL, edgecolor=NAVY, linewidth=0.6, label="候補へつながった7局面")
ax.set_xticks(x); ax.set_xticklabels(["ファイナルサード\n到達", "エリア到達\n（弾道を除く）", "シュートの\nあった局面"], fontsize=9.5)
ax.set_ylim(0, 112); ax.set_ylabel("同一局面の割合（%）", color=NAVY)
ax.set_title("下流：差は到達ではなく、その先にやや出る（選択込み）", fontsize=10.5, color=NAVY)
labels(ax, b1, ["18/20", "12/20", "2局面\n2本・xG0.120"])
labels(ax, b2, ["6/7", "3/7", "0"])
ax.set_yticks([]); clean(ax); ax.legend(frameon=False, fontsize=9.5, loc="upper right")
fig.tight_layout(); fig.savefig(VIS / "U-04-fig1.png", dpi=180, bbox_inches="tight"); plt.close(fig)

# ---------- T-04 図2: 候補の質と、確保の後の候補の関与 ----------
fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4))
fig.suptitle("図2 T-04 候補は空いていても前を向いておらず、確保の後に15/20局面で触っている",
             fontsize=13, color=NAVY, fontweight="bold", y=1.0)
ax = axes[0]
cats = ["フリー\n（最寄り相手3m以上）", "コース\n非遮断", "フリーかつ\n非遮断", "前向き\n（45度以内）", "3条件\nすべて"]
vals = [73, 56, 40, 9, 5]
bars = ax.bar(cats, vals, color=[STEEL, STEEL, STEEL, GOLD, NAVY], edgecolor=NAVY, linewidth=0.6)
ax.axhline(100, color=GOLD, linewidth=2)
ax.text(4.45, 102, "候補 延べ100人（37局面、蹴った時点）", ha="right", fontsize=10, color=NAVY, fontweight="bold")
ax.set_ylim(0, 116); ax.set_ylabel("人数", color=NAVY)
ax.set_title("候補の質：向きの中央値は137度（ほぼ自陣側向き）", fontsize=10.5, color=NAVY)
labels(ax, bars, [f"{v}人" for v in vals])
ax.set_yticks([]); clean(ax); ax.tick_params(axis="x", labelsize=9)

ax = axes[1]
cats = ["確保20局面で\n候補がその後触った", "確保20局面で\nフリーかつ非遮断の\n候補がいた", "37局面で\n3条件すべての\n候補がいた"]
vals = [75.0, 80.0, 10.8]
bars = ax.bar(cats, vals, color=[GOLD, STEEL, NAVY], edgecolor=NAVY, linewidth=0.6)
ax.set_ylim(0, 100); ax.set_ylabel("局面の割合（%）", color=NAVY)
ax.set_title("確保は候補を捨てる選択になっていない", fontsize=10.5, color=NAVY)
labels(ax, bars, ["15/20局面", "16/20局面", "4/37局面"])
ax.set_yticks([]); clean(ax); ax.tick_params(axis="x", labelsize=9.5)
fig.tight_layout(); fig.savefig(VIS / "U-04-fig2.png", dpi=180, bbox_inches="tight"); plt.close(fig)

# ---------- T-12 図2: 主母数128局面と、守り切った直後の移行8局面（128局面の部分集合） ----------
fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4))
fig.suptitle("図2 T-12 GKの長い配球（128局面）：50m級は競り合いで失われ、守り切った直後の未完了8局面もその中にある",
             fontsize=12.5, color=NAVY, fontweight="bold", y=1.0)
ax = axes[0]
cats = ["ロング30m以上\n73局面", "ショート30m未満\n55局面", "守り切った直後・\n未完了8局面（層）"]
reach = [30.1, 72.7, 0.0]
shot = [0.0, 14.5, 0.0]
w = 0.36
b1 = ax.bar([i - w / 2 for i in range(3)], reach, width=w, color=STEEL, edgecolor=NAVY, linewidth=0.6, label="ファイナルサード到達率")
b2 = ax.bar([i + w / 2 for i in range(3)], shot, width=w, color=GOLD, edgecolor=NAVY, linewidth=0.6, label="シュート局面率")
ax.set_xticks(range(3)); ax.set_xticklabels(cats, fontsize=9.5)
ax.set_ylim(0, 86); ax.set_ylabel("同一局面の割合（%）", color=NAVY)
ax.set_title("8局面は128局面の部分集合（照合済み・二重計上なし）", fontsize=10.5, color=NAVY)
labels(ax, b1, ["22/73", "40/55", "0/8"])
labels(ax, b2, ["0本", "8本", "0本"])
ax.set_yticks([]); clean(ax); ax.legend(frameon=False, fontsize=9.5, loc="upper right")

ax = axes[1]
cats = ["確保20局面\n（T-04）", "候補へつながった\n7局面（T-04）", "GKの長い配球・\n未完了8局面"]
dist = [16.8, 18.2, 55.6]
bars = ax.bar(cats, dist, color=[PALE, STEEL, NAVY], edgecolor=NAVY, linewidth=0.6)
ax.set_ylim(0, 72); ax.set_ylabel("パス距離の中央値（m）", color=NAVY)
ax.set_title("分かれたのは候補の質ではなくパスの質", fontsize=10.5, color=NAVY)
labels(ax, bars, ["16.8m\n高さ0.38m", "18.2m\n高さ0.3m", "55.6m\n高さ15.3m"])
ax.set_yticks([]); clean(ax); ax.tick_params(axis="x", labelsize=9.5)
fig.tight_layout(); fig.savefig(VIS / "U-12-fig2.png", dpi=180, bbox_inches="tight"); plt.close(fig)


def means_map(uid, title, rows):
    fig, ax = plt.subplots(figsize=(11.5, 0.62 * (len(rows) + 1) + 0.4))
    ax.set_xlim(0, 100); ax.set_ylim(0, len(rows) + 1); ax.axis("off")
    ax.add_patch(FancyBboxPatch((0, len(rows) + 0.12), 100, 0.8, boxstyle="square,pad=0", fc=NAVY, ec=NAVY))
    ax.text(1.5, len(rows) + 0.52, title, fontsize=13, color="white", fontweight="bold", va="center")
    for i, (k, v) in enumerate(rows):
        y = len(rows) - 1 - i
        ax.add_patch(FancyBboxPatch((0, y + 0.08), 24, 0.8, boxstyle="square,pad=0",
                                    fc=GOLD if i == 0 else STEEL, ec="none"))
        ax.text(12, y + 0.48, k, fontsize=11, color="white", fontweight="bold", ha="center", va="center")
        ax.add_patch(FancyBboxPatch((25.5, y + 0.08), 74.5, 0.8, boxstyle="square,pad=0",
                                    fc="#F4F7FA", ec=STEEL, lw=0.8))
        ax.text(27, y + 0.48, v, fontsize=11, color=NAVY, va="center")
    fig.tight_layout(); fig.savefig(VIS / f"{uid}-means.png", dpi=180, bbox_inches="tight"); plt.close(fig)


means_map("U-04", "T-04（旧U-04）手段マップ：確保の再現を確かめる手段と現在の状態", [
    ("物差しの訂正", "済み：クリア経路は閉じ、GKの長い配球8局面はT-12へ移した（2026-12-11）"),
    ("下流の価値", "済み：確保20局面は到達90.0%・エリア60.0%・シュート2本（選択込み）"),
    ("圧力の統制", "次の一手：奪回時点の寄せと最深位置で揃えた確保対直行の比較"),
    ("図示・可視化", "奪回→確保／直行→継続→到達の状態遷移図（図1・図2はその要約）"),
    ("他チーム比較", "鏡像の候補率58.9%対19.3%は既存。相手側の確保の下流までは未実施"),
    ("学術的方法", "到達の自動付与を避け下流で比べ、選択と交絡は層別で統制する"),
])
means_map("U-09", "T-09（旧U-09）手段マップ：ワイドの出口の損を測る手段と現在の状態", [
    ("物差しの訂正", "済み：着地を実軌跡で取り直し、回収37.5%・競り合い73.7%と確定"),
    ("図示・可視化", "済み：完了25本は蹴った時点で最寄りノジマ中央値17.4m、23/25本で10m以内に不在"),
    ("下流の価値", "済み（2026-12-11）：シュート2本・xG0.056と損は軽く、承認で重要度Bへ"),
    ("他チーム比較", "鏡像（ノジマGKのワイド出口を相手がどれだけ空けているか）は未実施"),
    ("FMの特徴", "GKのキック精度と、プレスライン・守備ラインの指示が立ち位置に出る形"),
    ("学術的方法", "30m境界の2群（出口と蹴らせたロング）を分け、損失の大きさで優先順位を決める"),
])
print("figures done: U-04-fig1/fig2/means, U-12-fig2, U-09-means")

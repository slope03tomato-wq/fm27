#!/usr/bin/env python3
"""F-13/T-09/T-04 書き直し（2026-12-11承認、事項3・4）の図を再生成する。

数値の正本: ../nightly-2d-recheck-2026-12-10.md（F-13、シュート単位xG帰属）
           ../nightly-gates-t04-t09-2026-12-10.md（T-09/T-04、着地基準）
新規集計はしない（転記のみ）。旧数字は訂正経緯として図中でも明示する。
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


# ---------- F-13: 6帯のシュート局面率と xG/局面（訂正後） ----------
bands = ["0〜15分\n152局面", "15〜30分\n160局面", "30〜45分\n152局面",
         "45〜60分\n171局面", "60〜75分\n145局面", "75分以降\n180局面"]
rate = [5.3, 4.4, 5.9, 5.3, 3.4, 9.4]
rate_n = ["8局面", "7局面", "9局面", "9局面", "5局面", "17局面"]
xg_new = [0.0056, 0.0098, 0.0113, 0.0083, 0.0019, 0.0080]
xg_old = [0.0077, 0.0079, 0.0111, 0.0187, 0.0017, 0.0057]

fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4))
fig.suptitle("図1 F-13 相手保持960局面：75分以降に被シュート局面が寄るが、1本は軽い",
             fontsize=13, color=NAVY, fontweight="bold", y=1.0)
ax = axes[0]
bars = ax.bar(bands, rate, color=[STEEL] * 5 + [GOLD], edgecolor=NAVY, linewidth=0.6)
ax.set_ylim(0, 11.5); ax.set_ylabel("被シュート局面の割合（%）", color=NAVY)
ax.set_title("回数：75分以降が最高（イベント数、訂正の影響なし）", fontsize=11, color=NAVY)
labels(ax, bars, [f"{r}%\n{n}" for r, n in zip(rate, rate_n)], dy=0.015)
ax.set_yticks([]); clean(ax); ax.tick_params(axis="x", labelsize=8.5)

ax = axes[1]
x = range(len(bands))
b1 = ax.bar([i - 0.2 for i in x], xg_old, width=0.4, color="white",
            edgecolor=STEEL, linewidth=1.2, hatch="///", label="旧（累積xG差分・無効）")
b2 = ax.bar([i + 0.2 for i in x], xg_new, width=0.4,
            color=[STEEL, STEEL, GOLD, STEEL, STEEL, STEEL],
            edgecolor=NAVY, linewidth=0.6, label="訂正後（シュート単位帰属）")
ax.set_xticks(list(x)); ax.set_xticklabels(bands, fontsize=8.5)
ax.set_ylim(0, 0.023); ax.set_ylabel("相手xG／局面", color=NAVY)
ax.set_title("重さ：「45〜60分帯が最高」は吸い込みで、訂正後は30〜45分帯", fontsize=11, color=NAVY)
labels(ax, b2, [f"{v:.4f}" for v in xg_new], dy=0.015)
ax.annotate("旧0.0187の過半は\n帯外シュートの吸い込み", xy=(2.8, 0.0187), xytext=(3.4, 0.0195),
            fontsize=9, color=NAVY, arrowprops=dict(arrowstyle="->", color=NAVY, lw=1))
ax.set_yticks([]); clean(ax); ax.legend(frameon=False, fontsize=8.5, loc="upper left")
fig.tight_layout()
fig.savefig(VIS / "U-13-fig1.png", dpi=180, bbox_inches="tight")
plt.close(fig)

# ---------- T-09: ワイド48本の2群と、レーン別完了率 ----------
fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4),
                         gridspec_kw={"width_ratios": [1.15, 1]})
fig.suptitle("図1 T-09 相手GKロングのワイド着地48本：競り合いは取れていて、通されるのはフリーな受け手",
             fontsize=13, color=NAVY, fontweight="bold", y=1.0)
ax = axes[0]
cats = ["完了した配球\n（フリーな受け手へ）", "未完了・ピッチ内\n（競り合い）", "未完了・ピッチ外"]
nojima = [0, 14, 4]
other = [25, 5, 0]
b1 = ax.bar(cats, nojima, color=GOLD, edgecolor=NAVY, linewidth=0.6, label="着地後の最初のボールイベントがノジマ")
b2 = ax.bar(cats, other, bottom=nojima, color=STEEL, edgecolor=NAVY, linewidth=0.6, label="相手")
ax.set_ylim(0, 30); ax.set_ylabel("本数（ワイド着地48本）", color=NAVY)
ax.set_title("着地基準の回収は18/48本（37.5%）。旧8.3%は飛行中を読んだ定義の産物",
             fontsize=10.5, color=NAVY)
for i, t in enumerate(["25本（52.1%）\n回収0本", "19本中14本\n（73.7%）回収", "4本\n再開がノジマ"]):
    ax.text(i, nojima[i] + other[i] + 0.7, t, ha="center", va="bottom",
            fontsize=10, color=NAVY, fontweight="bold")
ax.set_yticks([]); clean(ax); ax.tick_params(axis="x", labelsize=9)
ax.legend(frameon=False, fontsize=8.5, loc="upper right")

ax = axes[1]
lanes = ["ワイド\n48本", "ハーフスペース\n30本", "中央\n53本"]
comp = [52.1, 36.7, 15.1]
bars = ax.bar(lanes, comp, color=[GOLD, STEEL, STEEL], edgecolor=NAVY, linewidth=0.6)
ax.set_ylim(0, 65); ax.set_ylabel("相手GKロングの完了の割合（%）", color=NAVY)
ax.set_title("レーン間の本当の差は競り合いではなく完了の割合", fontsize=10.5, color=NAVY)
labels(ax, bars, ["25/48本\n52.1%", "11/30本\n36.7%", "8/53本\n15.1%"], dy=0.015)
ax.set_yticks([]); clean(ax)
fig.tight_layout()
fig.savefig(VIS / "U-09-fig1.png", dpi=180, bbox_inches="tight")
plt.close(fig)

# ---------- T-04: クリア経路の閉鎖と、パス経路37局面の内訳 ----------
fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4))
fig.suptitle("図1 T-04 受け手候補への配球：クリア経路は閉じ、残るのは候補へのパスの競り合い",
             fontsize=13, color=NAVY, fontweight="bold", y=1.0)
ax = axes[0]
cats = ["着地点が\n候補の5m以内", "着地後の最初の\nイベントが候補本人", "自陣サード発・GK以外\n18本ではどちらも"]
vals = [4, 4, 1]
bars = ax.bar(cats, vals, color=STEEL, edgecolor=NAVY, linewidth=0.6)
ax.axhline(46, color=GOLD, linewidth=2)
ax.text(2.45, 47.5, "候補がいたクリア 46本", ha="right", fontsize=10,
        color=NAVY, fontweight="bold")
ax.set_ylim(0, 54); ax.set_ylabel("本数", color=NAVY)
ax.set_title("クリア経路（旧「保持率58.7%対30.6%」は飛行中の表示）", fontsize=10.5, color=NAVY)
labels(ax, bars, ["4/46本（8.7%）", "4/46本（8.7%）", "1/18本"], dy=0.02)
ax.set_yticks([]); clean(ax); ax.tick_params(axis="x", labelsize=9)

ax = axes[1]
cats = ["候補へつながった", "候補へ出して\n競り合いで失った", "近くの安全な\n味方へつないだ", "その他\n（未完了・クリア等）"]
vals = [7, 5, 20, 5]  # 37 = 完了パス27(7+20) + 未完了パス8(候補5m以内5+他3) + クリア2
bars = ax.bar(cats, vals, color=[GOLD, NAVY, STEEL, PALE], edgecolor=NAVY, linewidth=0.6)
ax.set_ylim(0, 25); ax.set_ylabel("局面数（候補あり・配球のあった37局面）", color=NAVY)
ax.set_title("パス経路：候補を見ていないのではなく、12局面中7局面しかつながらない",
             fontsize=10.5, color=NAVY)
labels(ax, bars, ["7局面", "5局面", "20局面", "5局面"], dy=0.02)
ax.set_yticks([]); clean(ax); ax.tick_params(axis="x", labelsize=9)
fig.tight_layout()
fig.savefig(VIS / "U-04-fig1.png", dpi=180, bbox_inches="tight")
plt.close(fig)


# ---------- 手段マップ（新内容へ差し替え） ----------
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


means_map("U-13", "F-13（旧U-13）手段マップ：75分以降の本数と軽さを分ける手段と現在の状態", [
    ("物差しの訂正", "済み：xGをシュート単位帰属へ。45〜60分帯の山は吸い込みと確定"),
    ("図示・可視化", "時間帯×スコア状態の図と、帯別の被シュート地点を計画"),
    ("他チーム比較", "T-16と対照済み：終盤の本数増は両軍共通、重さが付くのはノジマ側だけ"),
    ("現実のサッカー", "終盤にシュートが増える通説と同方向。ただし1本の軽さは自軍の数字で判定"),
    ("FMの特徴", "疲労モデルと、AI監督の交代・戦術変更の時刻との重なり"),
    ("学術的方法", "スコア・交代・相手強度で層別し、帯の切り方の感度と小標本を明示"),
])
means_map("U-09", "T-09（旧U-09）手段マップ：ワイドの出口の損を測る手段と現在の状態", [
    ("物差しの訂正", "済み：着地を実軌跡で取り直し、回収37.5%・競り合い73.7%と確定"),
    ("図示・可視化", "済み：完了25本は蹴った時点で最寄りノジマ中央値17.4m、23/25本で10m以内に不在"),
    ("下流の価値", "次の一手：完了25本の15秒より先（同一局面の到達・シュート）を数える"),
    ("他チーム比較", "鏡像（ノジマGKのワイド出口を相手がどれだけ空けているか）は未実施"),
    ("FMの特徴", "GKのキック精度と、プレスライン・守備ラインの指示が立ち位置に出る形"),
    ("学術的方法", "30m境界の2群（出口と蹴らせたロング）を分け、損失の大きさで優先順位を決める"),
])
means_map("U-04", "T-04（旧U-04）手段マップ：候補へのパスの競り合いを分ける手段と現在の状態", [
    ("物差しの訂正", "済み：クリア経路は着地基準で支持されず閉じた。候補への配球率は測定済み"),
    ("図示・可視化", "奪回→候補へのパス／確保／クリアの状態遷移図を計画"),
    ("候補の質", "次の一手：候補の向き（angle）・最寄り相手・コースの開きを37局面へ付ける"),
    ("他チーム比較", "鏡像の候補率58.9%対19.3%は既存。相手側のつながり方までは未実施"),
    ("FMの特徴", "奪回後のファーストタッチ・判断力と、競り合いの裁定"),
    ("学術的方法", "到達の自動付与（候補は定義上ミドルサード以上）を避け、下流の価値で比べる"),
])
print("figures done")

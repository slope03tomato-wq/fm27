import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.patches import Rectangle, Circle, FancyArrowPatch, Ellipse
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "media")
BG = "#0B2535"; FG = "#E6E9EF"; BLUE = "#7FB0D9"; STEEL = "#8597B2"
GOLD = "#C49363"; RED = "#C06B6B"; PITCH = "#12344A"; LINE = "#5B7A90"; MUT = "#A8B6C2"

for cand in ["Noto Sans CJK JP"]:
    try:
        fm.findfont(cand, fallback_to_default=False)
        plt.rcParams["font.family"] = cand
        break
    except Exception:
        pass
plt.rcParams["axes.unicode_minus"] = False

def pitch(name, title_note=None):
    fig, ax = plt.subplots(figsize=(9, 4.0), dpi=200)
    fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
    ax.set_xlim(0, 105); ax.set_ylim(0, 68); ax.axis("off")
    ax.add_patch(Rectangle((2, 4), 101, 60, facecolor=PITCH, edgecolor=LINE, lw=1.6))
    # thirds
    for x in (36.3, 69.7):
        ax.plot([x, x], [4, 64], color=LINE, lw=0.8, ls=(0, (4, 4)), alpha=0.7)
    # lanes horizontal dividers (5 lanes visual guides)
    for y in (16, 28, 40, 52):
        ax.plot([2, 103], [y, y], color=LINE, lw=0.4, alpha=0.35)
    ax.plot([52.5, 52.5], [4, 64], color=LINE, lw=0.9, alpha=0.8)
    ax.add_patch(Circle((52.5, 34), 7.5, fill=False, edgecolor=LINE, lw=0.9, alpha=0.8))
    # boxes both ends
    for x0 in (2, 87):
        ax.add_patch(Rectangle((x0, 19), 16, 30, fill=False, edgecolor=LINE, lw=1.0))
        ax.add_patch(Rectangle((x0 if x0 == 2 else 97, 27), 6, 14, fill=False, edgecolor=LINE, lw=1.0))
    fig.tight_layout(pad=0.3)
    return fig, ax

def save(fig, name):
    fig.savefig(os.path.join(OUT, name), facecolor=BG)
    plt.close(fig)
    print(name)

def arrow(ax, x1, y1, x2, y2, color=BLUE, lw=3, style="-|>", ms=18, ls="-", alpha=1.0):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, mutation_scale=ms,
                                 color=color, lw=lw, linestyle=ls, alpha=alpha, shrinkA=0, shrinkB=0))

def dot(ax, x, y, color=BLUE, s=90, ec="white", z=5):
    ax.scatter([x], [y], s=s, color=color, edgecolors=ec, linewidths=1.0, zorder=z)

def label(ax, x, y, txt, color=FG, size=11, weight="bold", ha="center"):
    ax.text(x, y, txt, color=color, fontsize=size, fontweight=weight, ha=ha, va="center", zorder=6)

def zone(ax, x, y, w, h, color, alpha=0.35):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=color, edgecolor=color, alpha=alpha, zorder=1))

# 1 possession: dwell heat (attack -> right)
fig, ax = pitch("x")
ax.set_ylim(68, 0)  # 攻撃→では画面上=ノジマ左（2026-12-11左右監査で訂正。旧図は右が上）
zone(ax, 70, 52, 33, 12, BLUE, 0.55); label(ax, 86, 58, "右ワイド 12.8%", size=10)
zone(ax, 37, 52, 33, 12, BLUE, 0.40); label(ax, 53, 58, "右ワイド 10.4%", size=10)
zone(ax, 70, 4, 33, 12, BLUE, 0.38); label(ax, 86, 10, "左ワイド 10.0%", size=10)
zone(ax, 70, 28, 33, 12, GOLD, 0.30); label(ax, 86, 34, "中央 滞在3.3%\nシュート61本・xG 9.11", color=GOLD, size=10)
save(fig, "pitch-possession.png")

# 2 buildup routes
fig, ax = pitch("x")
ax.set_ylim(68, 0)  # 攻撃→では画面上=ノジマ左（2026-12-11左右監査で訂正。旧図は右が上）
dot(ax, 8, 34, STEEL); label(ax, 8, 27, "GK", size=9)
dot(ax, 22, 12, BLUE); dot(ax, 22, 56, BLUE)
arrow(ax, 10, 32, 20, 14, STEEL, 2); arrow(ax, 10, 36, 20, 54, STEEL, 2)
dot(ax, 30, 60, BLUE, 110); label(ax, 30, 55, "Shimabukuro", size=9)
dot(ax, 78, 62, BLUE, 110); label(ax, 78, 56, "Tomoe", size=9)
arrow(ax, 32, 60, 74, 62, BLUE, 5)
label(ax, 53, 55, "最太経路 108回", color=BLUE, size=11)
dot(ax, 30, 8, GOLD, 110); label(ax, 30, 13, "Kitahara", size=9)
dot(ax, 72, 6, GOLD, 110); label(ax, 72, 12, "Viklund", size=9)
arrow(ax, 32, 8, 68, 6, GOLD, 4)
label(ax, 50, 15, "左の幹線 83回", color=GOLD, size=11)
label(ax, 52, 34, "自陣起点 → ハーフウェイ 70% / ファイナル 51%", size=11)
save(fig, "pitch-buildup.png")

# 3 zone map entries
fig, ax = pitch("x")
ax.set_ylim(68, 0)  # 攻撃→では画面上=ノジマ左（2026-12-11左右監査で訂正。旧図は右が上）
for y, n, c in [(58, "右ワイド 206", BLUE), (46, "右ハーフ 85", STEEL), (34, "中央 63", GOLD), (22, "左ハーフ 83", STEEL), (10, "左ワイド 155", BLUE)]:
    arrow(ax, 62, y, 88, y, c, 4 if "ワイド" in n else 3)
    label(ax, 48, y, n, color=c, size=10, ha="right")
zone(ax, 87, 19, 16, 30, GOLD, 0.28)
label(ax, 95, 34, "仕上げ\n中央", color=GOLD, size=10)
save(fig, "pitch-zonemap.png")

# 4 Sasai
fig, ax = pitch("x")
ax.set_ylim(68, 0)  # 攻撃→では画面上=ノジマ左（2026-12-11左右監査で訂正。旧図は右が上）
zone(ax, 72, 26, 22, 16, GOLD, 0.45); label(ax, 83, 34, "中央受領 47回\n0.046 / 回", color=GOLD, size=10)
dot(ax, 83, 34, GOLD, 130)
zone(ax, 78, 52, 25, 12, RED, 0.45); label(ax, 90, 58, "右浅帯 38回\nxG 0 ・ 死にゾーン", color=RED, size=9)
zone(ax, 70, 42, 10, 7, STEEL, 0.45); label(ax, 75, 45.5, "ポケット 3回", size=8)
arrow(ax, 55, 34, 78, 34, GOLD, 3)
label(ax, 40, 34, "Sasai は中央で\n受けたときだけ接続点", size=11)
save(fig, "pitch-sasai.png")

# 5 winger diagonal
fig, ax = pitch("x")
ax.set_ylim(68, 0)  # 攻撃→では画面上=ノジマ左（2026-12-11左右監査で訂正。旧図は右が上）
dot(ax, 68, 60, BLUE, 110); label(ax, 58, 60, "右で持つ", size=9)
dot(ax, 92, 8, GOLD, 140); label(ax, 92, 14, "Viklund", color=GOLD, size=10)
arrow(ax, 70, 58, 90, 11, GOLD, 5)
label(ax, 62, 28, "対角の一本  0.164 / 回（9回）", color=GOLD, size=11)
arrow(ax, 30, 8, 62, 8, STEEL, 2.5, ls=(0, (4, 3)))
label(ax, 46, 13, "左発の循環 0.018 / 回（55回）", color=MUT, size=10)
label(ax, 86, 60, "Tomoe クロス50本\nうち B-high 33本", color=BLUE, size=9)
save(fig, "pitch-winger.png")

# 6 crossing origins
fig, ax = pitch("x")
ax.set_ylim(68, 0)  # 攻撃→では画面上=ノジマ左（2026-12-11左右監査で訂正。旧図は右が上）
for i, y in enumerate([58, 54, 50]):
    arrow(ax, 84, y, 97, 34 + i * 2, RED, 3)
label(ax, 78, 62, "右から 123本", color=RED, size=11)
for i, y in enumerate([10, 14]):
    arrow(ax, 84, y, 97, 30 + i * 3, GOLD, 3)
label(ax, 84, 8, "左から 52本", color=GOLD, size=11)
zone(ax, 87, 19, 16, 30, RED, 0.22)
label(ax, 60, 34, "B-high 103本 / 175本（59%）\n高く浮く球が主犯", color=RED, size=11)
save(fig, "pitch-crossing.png")

# 7 cross bands landing map
fig, ax = pitch("x")
zone(ax, 87, 19, 16, 30, STEEL, 0.25)
for (x, y) in [(92, 30), (95, 36), (90, 33), (96, 28)]:
    dot(ax, x, y, GOLD, 120)
label(ax, 95, 55, "中低球の到達点\n遷移 B-low 0.182", color=GOLD, size=10)
for (x, y) in [(88, 22), (99, 44), (91, 46)]:
    dot(ax, x, y, RED, 90)
label(ax, 60, 58, "B-high 0.015", color=RED, size=11)
for (x, y) in [(89, 34), (93, 34)]:
    dot(ax, x, y, MUT, 70)
label(ax, 55, 10, "正面の低球（0.6m未満）0.012 ・ xGゼロの球も", color=MUT, size=10)
label(ax, 45, 34, "効くのは帯 × 遷移 × 人数 × 到達点", size=11)
save(fig, "pitch-crossbands.png")

# 8 defense central
fig, ax = pitch("x")
zone(ax, 2, 16, 34, 36, RED, 0.50)
label(ax, 19, 34, "自陣中央\n被xG 5.23", color="#FFD9D9", size=11)
label(ax, 19, 58, "相手シュート 40本 / 60本", color=RED, size=10)
label(ax, 48, 58, "自陣 左ハーフ 0.61", color=GOLD, size=10)
label(ax, 48, 10, "自陣 右ハーフ 0.39", color=GOLD, size=10)
label(ax, 75, 34, "エリア内は味方7人 対 相手4人\n人数で勝って、中央が漏れる", size=11)
save(fig, "pitch-defense.png")

# 9 press distance
fig, ax = pitch("x")
# opponent attacks right-to-left; press distances by third (Nojima pressing)
for x, d, p in [(20, "9.29m", "3m以内 4.0%"), (52, "5.78m", "3m以内 21.4%"), (86, "3.74m", "3m以内 36.4%")]:
    dot(ax, x, 34, GOLD, 110); dot(ax, x + (9 if x < 80 else -7), 34, BLUE, 130)
    label(ax, x, 48, d, color=GOLD, size=12); label(ax, x, 20, p, size=9)
label(ax, 52, 60, "相手保持者（青）への最寄り距離 — 自陣に近いほど寄せが効く", size=10)
save(fig, "pitch-press.png")

# 10 line gaps
fig, ax = pitch("x")
for x, lab in [(18, "DFライン"), (32, "MFライン"), (40, "FWライン")]:
    ax.plot([x, x], [8, 60], color=BLUE if lab != "DFライン" else GOLD, lw=3)
    label(ax, x, 60, lab, size=8)
zone(ax, 18, 8, 14, 52, RED, 0.30)
label(ax, 25, 34, "10.3〜\n12.8m", color=RED, size=10)
label(ax, 36, 34, "5.7〜\n6.9m", size=9)
label(ax, 72, 44, "15〜45分相当で DFラインが下がり", size=11)
label(ax, 72, 36, "被xG 1.92 + 1.81 が集まる", color=RED, size=11)
label(ax, 72, 28, "終盤帯の被xGは 0.40 で最小", color=GOLD, size=11)
save(fig, "pitch-linegaps.png")

# 11 left leak (Nojima goal left, opponent from right; top = Nojima left flank)
fig, ax = pitch("x")
for i in range(3):
    arrow(ax, 24, 60 - i * 2, 10, 40 - i * 3, RED, 3.5)
label(ax, 38, 60, "左ワイドから 41本 ・ 直後xG 1.36", color=RED, size=11)
for i in range(2):
    arrow(ax, 24, 8 + i * 2, 10, 28 + i * 3, STEEL, 2.5)
label(ax, 38, 8, "右ワイドから 33本 ・ 直後xG 0.12", color=STEEL, size=11)
zone(ax, 2, 19, 16, 30, RED, 0.20)
label(ax, 45, 34, "ハーフスペース供給は\n左右とも成功 9.1% で抑制", size=11)
save(fig, "pitch-leftleak.png")

# 12 transition counter
fig, ax = pitch("x")
dot(ax, 52, 34, GOLD, 150); label(ax, 52, 42, "奪回", color=GOLD, size=11)
arrow(ax, 54, 34, 88, 34, GOLD, 5)
arrow(ax, 54, 30, 84, 12, BLUE, 3); arrow(ax, 54, 38, 84, 56, BLUE, 3)
label(ax, 72, 48, "15秒でファイナル到達 43.6%", color=GOLD, size=11)
label(ax, 40, 14, "奪回 741回 → シュート14本 ・ xG 3.84", size=11)
save(fig, "pitch-transition.png")

# 13 attack transition zones
fig, ax = pitch("x")
zone(ax, 2, 4, 34, 60, STEEL, 0.28); label(ax, 19, 34, "自陣奪回 405回\n到達 25.2%", size=10)
zone(ax, 37, 4, 33, 60, GOLD, 0.35); label(ax, 53, 34, "ミドル奪回 292回\n到達 60.6% ・ xG 1.83", color=GOLD, size=10)
zone(ax, 70, 4, 33, 60, BLUE, 0.35); label(ax, 86, 34, "ファイナル奪回 44回\nxG 1.13 ・ 単価最大", color=BLUE, size=10)
save(fig, "pitch-attacktrans.png")

# 14 defense transition loss zones
fig, ax = pitch("x")
zone(ax, 70, 4, 33, 60, BLUE, 0.32); label(ax, 86, 34, "ファイナル喪失 474回\n被シュート 0本 ・ 安全", color=BLUE, size=10)
zone(ax, 37, 4, 33, 60, RED, 0.30); label(ax, 53, 34, "ミドル喪失\n被xG 0.57", color=RED, size=10)
zone(ax, 2, 4, 34, 60, GOLD, 0.28); label(ax, 19, 34, "自陣喪失\n被xG 0.46", color=GOLD, size=10)
label(ax, 52, 61, "喪失 738回 → 15秒以内の被xG 1.03（収支はプラス）", size=9)
save(fig, "pitch-defensetrans.png")

# 15 midfield load
fig, ax = pitch("x")
for (x, y, n, s, c) in [(42, 34, "Barreiros", "スタミナ 8", RED), (56, 48, "Hazekawa", "スタミナ 9", RED), (62, 24, "Sasai", "スタミナ 13", GOLD)]:
    dot(ax, x, y, c, 170); label(ax, x, y - 7, f"{n}\n{s}", color=c, size=10)
label(ax, 30, 58, "先発中盤の平均 10.0（チーム平均 11.5）", size=11)
label(ax, 78, 58, "運動量13の2人が消耗集中", color=RED, size=10)
label(ax, 80, 34, "交代は構造\n時刻の前倒しは解ではない", size=11)
save(fig, "pitch-midfield.png")

print("pitches done")

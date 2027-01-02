import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "media")
BG = "#0F031A"; FG = "#FFE8F0"; PRI = "#F81E7B"; ACC = "#E7B647"
MUT = "#B9A3B4"; GRID = "#3A2438"

for cand in ["Noto Sans CJK JP", "Noto Serif CJK JP"]:
    try:
        fm.findfont(cand, fallback_to_default=False)
        plt.rcParams["font.family"] = cand
        break
    except Exception:
        continue
plt.rcParams["axes.unicode_minus"] = False

def base(fig, ax):
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    ax.tick_params(colors=FG, labelsize=13)
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.xaxis.label.set_color(FG); ax.yaxis.label.set_color(FG)
    ax.title.set_color(FG)

def hbar(name, labels, values, colors, xlabel="", vmax=None, fmt="{:.2f}", size=(7.4, 3.4)):
    fig, ax = plt.subplots(figsize=size, dpi=200)
    base(fig, ax)
    y = range(len(labels))
    ax.barh(list(y), values, color=colors, height=0.62)
    ax.set_yticks(list(y)); ax.set_yticklabels(labels, color=FG, fontsize=13)
    ax.invert_yaxis()
    ax.set_xlabel(xlabel, fontsize=12)
    ax.grid(axis="x", color=GRID, linewidth=0.6); ax.set_axisbelow(True)
    if vmax: ax.set_xlim(0, vmax)
    for i, v in enumerate(values):
        ax.text(v + (vmax or max(values)) * 0.02, i, fmt.format(v),
                va="center", color=FG, fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name), facecolor=BG)
    plt.close(fig)

def vbar2(name, cats, a, b, la, lb, ylabel="", size=(7.4, 3.6), fmt="{:.2f}"):
    import numpy as np
    fig, ax = plt.subplots(figsize=size, dpi=200)
    base(fig, ax)
    x = np.arange(len(cats)); w = 0.36
    ax.bar(x - w/2, a, w, color=PRI, label=la)
    ax.bar(x + w/2, b, w, color=ACC, label=lb)
    ax.set_xticks(x); ax.set_xticklabels(cats, color=FG, fontsize=13)
    ax.set_ylabel(ylabel, fontsize=12)
    ax.grid(axis="y", color=GRID, linewidth=0.6); ax.set_axisbelow(True)
    leg = ax.legend(facecolor=BG, edgecolor=GRID, labelcolor=FG, fontsize=12)
    for i, v in enumerate(a):
        ax.text(i - w/2, v, fmt.format(v), ha="center", va="bottom", color=FG, fontsize=12, fontweight="bold")
    for i, v in enumerate(b):
        ax.text(i + w/2, v, fmt.format(v), ha="center", va="bottom", color=FG, fontsize=12, fontweight="bold")
    ax.set_ylim(0, max(max(a), max(b)) * 1.22)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name), facecolor=BG)
    plt.close(fig)

# --- charts (all values from fourphase-2029-30.md) ---
vbar2("chart-season.png", ["シュート", "xG", "得点"], [81, 13.48, 12], [60, 7.26, 5],
      "ノジマステラ", "相手", fmt="{:.2f}")
hbar("chart-possession.png",
     ["ファイナル 右ワイド", "ミドル 右ワイド", "ファイナル 左ワイド", "ファイナル 中央"],
     [12.8, 10.4, 10.0, 3.3], [PRI, PRI, PRI, ACC], xlabel="ボール滞在シェア (%)",
     vmax=16, fmt="{:.1f}%")
hbar("chart-buildup.png",
     ["Shimabukuro → Tomoe", "Kitahara → Viklund"],
     [108, 83], [PRI, ACC], xlabel="保持者遷移の回数（7試合）", vmax=135, fmt="{:.0f}回")
hbar("chart-zonemap.png",
     ["右ワイド", "左ワイド", "右ハーフスペース", "左ハーフスペース", "中央"],
     [206, 155, 85, 83, 63], [PRI, PRI, ACC, ACC, FG], xlabel="ファイナルサード進入回数",
     vmax=250, fmt="{:.0f}回")
hbar("chart-sasai.png",
     ["ファイナル 中央で受領", "ファイナル 右で受領"],
     [0.046, 0.006], [ACC, PRI], xlabel="受領1回あたりの直後xG",
     vmax=0.058, fmt="{:.3f}")
hbar("chart-winger.png",
     ["右発 → ファイナル受領", "左発 → ファイナル受領"],
     [0.164, 0.018], [ACC, PRI], xlabel="Viklund 受領1回あたりの直後xG",
     vmax=0.2, fmt="{:.3f}")
hbar("chart-crossing.png",
     ["右から供給", "左から供給", "B-high（全体）"],
     [123, 52, 103], [PRI, ACC, FG], xlabel="オープンプレーのクロス本数（8試合）",
     vmax=150, fmt="{:.0f}本")
hbar("chart-crossbands.png",
     ["遷移局面の B-low", "真A（背後取得＋中球）", "B-high", "低球（0.6m未満）"],
     [0.182, 0.097, 0.015, 0.012], [ACC, ACC, PRI, PRI], xlabel="クロス1本あたりの直後xG",
     vmax=0.22, fmt="{:.3f}")
hbar("chart-defense.png",
     ["自陣サード 中央", "自陣 左ハーフスペース", "自陣 右ハーフスペース", "その他"],
     [5.23, 0.61, 0.39, 1.03], [PRI, ACC, ACC, MUT], xlabel="被xG（相手シュートの発生ゾーン別）",
     vmax=6.2, fmt="{:.2f}")

hbar("chart-press.png",
     ["相手自陣で相手保持", "ミドルサード", "自陣サード"],
     [9.29, 5.78, 3.74], [PRI, ACC, ACC], xlabel="保持者への最寄り距離・中央値 (m)",
     vmax=11, fmt="{:.2f}m")
hbar("chart-linegaps.png",
     ["第1帯（15〜30分相当）", "第2帯（30〜45分相当）", "終盤帯（第4帯）"],
     [1.92, 1.81, 0.40], [PRI, PRI, ACC], xlabel="時間帯別の被xG",
     vmax=2.3, fmt="{:.2f}")
hbar("chart-leftleak.png",
     ["左ワイドから", "右ワイドから"],
     [1.36, 0.12], [PRI, ACC], xlabel="相手クロスの直後xG（供給ゾーン別）",
     vmax=1.6, fmt="{:.2f}")
hbar("chart-attacktrans.png",
     ["ミドルサード奪回（292回）", "ファイナルサード奪回（44回）"],
     [1.83, 1.13], [PRI, ACC], xlabel="奪回15秒以内のxG",
     vmax=2.2, fmt="{:.2f}")
hbar("chart-defensetrans.png",
     ["奪回15秒以内の xG", "喪失15秒以内の 被xG"],
     [3.84, 1.03], [ACC, PRI], xlabel="トランジション収支（15秒窓、方向性として）",
     vmax=4.6, fmt="{:.2f}")
hbar("chart-midfield.png",
     ["Barreiros", "Hazekawa", "Sasai", "チーム平均"],
     [8, 9, 13, 11.5], [PRI, PRI, ACC, FG], xlabel="スタミナ（能力値）",
     vmax=16, fmt="{:.1f}")
hbar("chart-transition.png",
     ["奪回 → 15秒以内のxG", "喪失 → 15秒以内の被xG"],
     [3.84, 1.03], [ACC, PRI], xlabel="xG（15秒窓）",
     vmax=4.6, fmt="{:.2f}")
print("charts done")

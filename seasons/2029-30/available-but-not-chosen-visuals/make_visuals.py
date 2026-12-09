#!/usr/bin/env python3
"""fm27「受けられる位置にいたのに選ばれなかった場面」図版生成。
数値は available-but-not-chosen-analysis.md 本文のものだけを使う。
再実行: python3 make_visuals.py （このフォルダに PNG を出力）
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyArrowPatch, Rectangle
import numpy as np

OUT = Path(__file__).resolve().parent

# --- デザイン定数 ---
NAVY = "#0B2535"    # 深紺
STEEL = "#8597B2"   # 鋼青
GOLD = "#C49363"    # 金茶
RED = "#D64541"     # 警告のみ
INK = "#1c2b36"
MUTED = "#5b6b78"
BG = "#f7f5f1"
GRID = "#d9dee4"

for f in font_manager.findSystemFonts():
    if "NotoSansCJK" in f:
        font_manager.fontManager.addfont(f)
plt.rcParams.update({
    "font.family": "Noto Sans CJK JP",
    "text.color": INK, "axes.edgecolor": GRID, "axes.labelcolor": INK,
    "xtick.color": MUTED, "ytick.color": INK, "figure.facecolor": BG,
    "axes.facecolor": BG, "savefig.facecolor": BG,
})


def header(fig, title, subtitle):
    fig.patches.append(Rectangle((0, 0.885), 1, 0.115, transform=fig.transFigure,
                                 facecolor=NAVY, edgecolor="none", zorder=0))
    fig.patches.append(Rectangle((0, 0.878), 1, 0.007, transform=fig.transFigure,
                                 facecolor=GOLD, edgecolor="none", zorder=0))
    fig.text(0.035, 0.982, title, fontsize=18, fontweight="bold", color="white", va="top")
    fig.text(0.035, 0.918, subtitle, fontsize=10.5, color="#c9d4e2", va="top")


def footer(fig, text):
    fig.text(0.035, 0.018, text, fontsize=8.5, color=MUTED, va="bottom", linespacing=1.5)


def save(fig, name):
    fig.savefig(OUT / name, dpi=200)
    plt.close(fig)
    print("wrote", name)


# ============================================================ 1. funnel
def funnel():
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.4))
    header(fig, "受けられる位置から、実際に選ばれるまで",
           "幾何的に受けられる位置 → H-1第1段の座標条件 → 実際に選ばれた（9試合）")
    panels = [
        ("左：Kitahara → Hazekawa", "母数 406回（Hazekawa出場時のKitaharaパス試行）",
         [("幾何的に\n受けられる位置", 109, STEEL, "選ばれなかった 73回"),
          ("第1段の\n座標条件を満たした", 22, NAVY, "選ばれなかった 15回"),
          ("実際に\n選ばれた", 7, GOLD, "条件充足の31.8%")]),
        ("右：Shimabukuro → Sasai", "母数 451回（Sasai出場時のShimabukuroパス試行）",
         [("幾何的に\n受けられる位置", 143, STEEL, "選ばれなかった 107回"),
          ("第1段の\n座標条件を満たした", 20, NAVY, "選ばれなかった 14回"),
          ("実際に\n選ばれた", 6, GOLD, "条件充足の30.0%")]),
    ]
    for ax, (ttl, denom, rows) in zip(axes, panels):
        ax.set_xlim(0, 198); ax.set_ylim(-0.55, 3.4); ax.axis("off")
        ax.set_title(ttl, fontsize=14, fontweight="bold", color=NAVY, pad=2, loc="left")
        ax.text(0, 3.08, denom, fontsize=9.5, color=MUTED)
        for i, (label, n, color, note) in enumerate(rows):
            y = 2.35 - i * 1.02
            w = max(n, 7)  # 幅は回数に比例（最小表示幅のみ確保）
            ax.text(0, y + 0.42, label.replace("\n", ""), fontsize=11,
                    fontweight="bold", color=NAVY, va="center")
            ax.barh(y, w, height=0.52, color=color, zorder=3)
            ax.text(w + 5, y + 0.13, f"{n}回", fontsize=17, fontweight="bold",
                    color=NAVY, va="center")
            ax.text(w + 5, y - 0.20, note, fontsize=9, color=MUTED, va="center")
            if i < 2:
                nxt = rows[i + 1][1]
                ax.annotate("", xy=(10, y - 0.50), xytext=(10, y - 0.29),
                            arrowprops=dict(arrowstyle="-|>", color=GOLD, lw=2))
                ax.text(17, y - 0.40, f"{nxt/n*100:.1f}% が次段へ",
                        fontsize=9, color="#8a643c", va="center")
    footer(fig, "幾何的判定：距離30m以内・前方距離−2m以上・最寄り相手3m以上・コースに相手なし。"
                "第1段の座標条件は6項目すべての連言（本文の定義）。\n"
                "条件を厳しくしても選ばれる割合は約3割で上がらない。座標条件の充足は安全条件すべての充足と同義ではない（向き等は判定保留）。")
    fig.subplots_adjust(left=0.04, right=0.97, top=0.82, bottom=0.13, wspace=0.14)
    save(fig, "funnel.png")


# ============================================================ 2. bottleneck
def bottleneck():
    items = ["距離15m未満", "前方距離5m以上", "コースが空いている",
             "最寄り相手3m以上", "孤立していない", "次の選択肢の代理がある", "すべて満たした"]
    haz = [257, 146, 314, 257, 387, 348, 22]      # 母数406
    sas = [159, 374, 282, 223, 422, 383, 20]      # 母数451
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.6), sharex=True)
    header(fig, "律速項目は左右で逆",
           "H-1第1段の座標条件・各項目の充足率（安全条件は連言：1つ欠ければ選べない）")
    panels = [("左：Hazekawa（母数406回）", haz, 406, 1, "律速＝前方距離（高さ）"),
              ("右：Sasai（母数451回）", sas, 451, 0, "律速＝距離（次いで寄せ）")]
    y = np.arange(len(items))[::-1]
    for ax, (ttl, vals, denom, bottle, note) in zip(axes, panels):
        pct = [v / denom * 100 for v in vals]
        colors = [STEEL] * len(items)
        colors[bottle] = GOLD
        colors[-1] = NAVY
        if ttl.startswith("右"):
            colors[3] = "#b7c3d4"  # 寄せも低いことを淡く示す
        ax.barh(y, pct, height=0.62, color=colors, zorder=3)
        for yi, v, p in zip(y, vals, pct):
            ax.text(p + 1.5, yi, f"{p:.1f}%（{v}回）", fontsize=9.5,
                    va="center", color=NAVY, fontweight="bold")
        ax.set_yticks(y); ax.set_yticklabels(items, fontsize=10)
        ax.set_xlim(0, 124); ax.set_xticks([0, 25, 50, 75, 100])
        ax.set_xlabel("充足率（%）", fontsize=9.5)
        ax.grid(axis="x", color=GRID, lw=0.7, zorder=0)
        for s in ["top", "right", "left"]:
            ax.spines[s].set_visible(False)
        ax.set_title(ttl, fontsize=13.5, fontweight="bold", color=NAVY, loc="left", pad=10)
        by = y[bottle]; bp = pct[bottle]
        ax.text(bp - 2, by, "律速", fontsize=11, color="white",
                fontweight="bold", va="center", ha="right")
    footer(fig, "母数は候補受け手が出場している出し手のパス試行全体（ファイナルサード発を含む、本文表のとおり）。"
                "金茶＝各側の律速項目、濃紺＝全項目充足。\n"
                "Hazekawaは前方距離5m以上が146/406回（中央値+1.9m）。Sasaiは前方距離374/451回あるが、距離15m未満159回・最寄り相手3m以上223回。")
    fig.subplots_adjust(left=0.145, right=0.97, top=0.815, bottom=0.16, wspace=0.38)
    save(fig, "bottleneck.png")


# ============================================================ 3. choice breakdown
def choice_breakdown():
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.4))
    header(fig, "候補場面で、実際には何が選ばれたか",
           "第1段の座標条件を満たしたのに選ばれなかったビルドアップ場面の実際の選択（同段の選択を除く候補）")
    panels = [
        ("左：Hazekawa候補 14回", [("長い前進\n（距離15m以上・前進5m以上）", 8, NAVY),
                                   ("横・戻し\n（第2段の形）", 6, GOLD)],
         "横・戻し 6回（Tsutsui宛3・Iwasaki宛2・Barreiros宛1）\n長い前進 8回（うちViklund宛6）"),
        ("右：Sasai候補 9回", [("長い前進\n（距離15m以上・前進5m以上）", 8, NAVY),
                                ("横・戻し\n（第2段の形）", 1, GOLD)],
         "横・戻しは 1回のみ\n長い前進 8回"),
    ]
    for ax, (ttl, rows, note) in zip(axes, panels):
        total = sum(r[1] for r in rows)
        ax.set_xlim(0, 10); ax.set_ylim(-0.55, 2.6); ax.axis("off")
        ax.set_title(ttl, fontsize=14, fontweight="bold", color=NAVY, loc="left", pad=8)
        left = 0
        for label, n, color in rows:  # 100%積み上げ帯
            w = n / total * 10
            ax.barh(1.75, w, left=left, height=0.85, color=color, zorder=3,
                    edgecolor=BG, linewidth=2)
            ax.text(left + w / 2, 1.88, f"{n}回", fontsize=19, fontweight="bold",
                    color="white", ha="center", va="center")
            ax.text(left + w / 2, 1.52, f"{n/total*100:.0f}%", fontsize=10,
                    color="white", ha="center", va="center")
            ax.text(left + w / 2, 1.05, label, fontsize=9.5, ha="center",
                    va="top", linespacing=1.3, color=INK)
            left += w
        ax.text(0, 0.28, note, fontsize=10, color=MUTED, va="top", linespacing=1.6)
    footer(fig, "別注記（候補に含めない）：左は条件充足・未選択15回中、同段（第1段の形）の選択1回（Hamada宛）。"
                "右はビルドアップ11回中、同段の選択2回。右の崩し（ファイナルサード発）3回も候補外。\n"
                "横・戻しの左6回対右1回は小標本の差であり断定できない（本文・ルチル精査）。向きの2D確認までは判定保留。")
    fig.subplots_adjust(left=0.04, right=0.97, top=0.80, bottom=0.19, wspace=0.16)
    save(fig, "choice-breakdown.png")


# ============================================================ 4. pitch representative
def draw_pitch(ax):
    # ピッチ 68m幅 x 105m長、攻撃方向は上。x=中央線からの横位置, y=自陣ゴール側から
    # 自陣〜ミドルサードを拡大表示（ファイナルサードは省略し、図注に明記）
    ax.set_xlim(-40, 40); ax.set_ylim(-17, 78); ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(Rectangle((-34, 0), 68, 70, facecolor="#eef1f4",
                           edgecolor=STEEL, lw=1.4, zorder=1))
    # レーン帯（中央9.16m以内 / ハーフスペース20.16m以内）
    for x0, x1, c in [(-34, -20.16, "#e3e9f0"), (-20.16, -9.16, "#f3ead9"),
                      (-9.16, 9.16, "#e3e9f0"), (9.16, 20.16, "#f3ead9"),
                      (20.16, 34, "#e3e9f0")]:
        ax.add_patch(Rectangle((x0, 0), x1 - x0, 70, facecolor=c, edgecolor="none", zorder=1))
    for x in (-20.16, -9.16, 9.16, 20.16):
        ax.plot([x, x], [0, 70], color=STEEL, lw=1, ls=(0, (4, 3)), zorder=2)
    for yy in (35,):  # サード境界
        ax.plot([-34, 34], [yy, yy], color=STEEL, lw=1.1, zorder=2)
    for x, lab in [(-27, "左ワイド"), (-14.7, "左HS"), (0, "中央"), (14.7, "右HS"), (27, "右ワイド")]:
        ax.text(x, 72.5, lab, fontsize=9, ha="center", color=MUTED)
    for yy, lab in [(17.5, "自陣サード"), (52.5, "ミドルサード")]:
        ax.text(27, yy, lab, fontsize=9, ha="center", va="center", color=MUTED,
                bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="none", alpha=0.75))
    ax.annotate("", xy=(-37.5, 66), xytext=(-37.5, 48),
                arrowprops=dict(arrowstyle="-|>", color=GOLD, lw=2.6))
    ax.text(-37.5, 42, "攻撃\n方向", fontsize=9, ha="center", color="#8a643c",
            fontweight="bold", linespacing=1.2)


def player(ax, x, y, name, color, tx, ty, ha="left"):
    ax.scatter([x], [y], s=190, color=color, edgecolor="white", lw=1.6, zorder=6)
    ax.text(tx, ty, name, fontsize=10, fontweight="bold", color=NAVY, ha=ha,
            va="center", zorder=7,
            bbox=dict(boxstyle="round,pad=0.28", facecolor="white", edgecolor=GRID))


def arrow(ax, p0, p1, color, ls="-", rad=0.0):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle="-|>", mutation_scale=17,
                                 color=color, lw=3.0, linestyle=ls, zorder=5,
                                 connectionstyle=f"arc3,rad={rad}",
                                 shrinkA=9, shrinkB=9))


def pitch():
    fig, axes = plt.subplots(1, 2, figsize=(12, 7.2))
    header(fig, "代表場面2件（ピッチ模式図）",
           "本文記載のゾーン・前方距離・前進量の差を保った模式配置（自陣〜ミドルサード拡大）。絶対位置は実座標ではない")
    # --- 左：横戻し候補 2029-08-26 61分 ---
    ax = axes[0]; draw_pitch(ax)
    ax.set_title("横・戻し候補｜2029-08-26 AC長野戦 61分", fontsize=13,
                 fontweight="bold", color=NAVY, pad=26, loc="left")
    kit, haz, iwa = (-16, 18), (-14, 31.3), (-2, 3.5)  # 前方13.3m / 前進-14.5m の差を保持
    arrow(ax, kit, haz, GOLD, ls=(0, (4, 2)), rad=0.32)
    arrow(ax, kit, iwa, NAVY, rad=-0.18)
    player(ax, *kit, "Kitahara\n自陣左HS", NAVY, -27.5, 18, ha="center")
    player(ax, *haz, "Hazekawa\n自陣左HS", GOLD, -14, 40.5, ha="center")
    player(ax, *iwa, "Iwasaki（実際の選択）\n到達：自陣中央", STEEL, 8, 3.5, ha="left")
    ax.text(-6.5, 25, "選ばれなかった候補\n前方13.3m・距離13.3m", fontsize=9,
            color="#8a643c", fontweight="bold", linespacing=1.4)
    ax.text(-38, -4, "実際：Iwasakiへ戻し、前進量−14.5m。15秒以内に喪失。\n"
                       "Hazekawa最寄り相手7.1m・周囲の味方6.5m・次の選択肢の代理2つ。",
            fontsize=9.5, color=INK, va="top", linespacing=1.55)
    # --- 右：長い前進候補 2029-09-26 16分 ---
    ax = axes[1]; draw_pitch(ax)
    ax.set_title("長い前進候補｜2029-09-26 セレッソ大阪戦 16分", fontsize=13,
                 fontweight="bold", color=NAVY, pad=26, loc="left")
    kit, haz, vik = (-8.5, 3), (-13, 17.2), (-22.3, 34.2)  # 前方14.2m / 前進+31.2m の差を保持
    arrow(ax, kit, haz, GOLD, ls=(0, (4, 2)), rad=0.45)
    arrow(ax, kit, vik, NAVY, rad=-0.12)
    player(ax, *kit, "Kitahara\n自陣中央", NAVY, 4, 3, ha="left")
    player(ax, *haz, "Hazekawa\n自陣左HS", GOLD, -26, 17.2, ha="center")
    player(ax, *vik, "Viklund（実際の選択）\n到達：自陣左ワイド", STEEL, -16.5, 43, ha="center")
    ax.text(-2, 12, "選ばれなかった候補\n前方14.2m・距離14.7m", fontsize=9,
            color="#8a643c", fontweight="bold", linespacing=1.4)
    ax.text(-38, -4, "実際：Viklundへ長い前進、前進量+31.2m・距離34.1m。15秒以内に喪失。\n"
                       "Hazekawa最寄り相手5.8m・周囲の味方6.8m・次の選択肢の代理3つ。",
            fontsize=9.5, color=INK, va="top", linespacing=1.55)
    footer(fig, "金茶破線＝条件を満たしたが選ばれなかった候補、濃紺実線＝実際の選択。攻撃方向は上。"
                "レーン境界：中央9.16m以内、ハーフスペース（HS）20.16m以内。\n"
                "全選手配置は描いていない（関係する3選手のみ）。両場面とも受け手の向きの2D確認までは判定保留。")
    fig.subplots_adjust(left=0.03, right=0.98, top=0.80, bottom=0.115, wspace=0.10)
    save(fig, "pitch-representative.png")


# ============================================================ 5. sensitivity
def sensitivity():
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.4), sharey=True)
    header(fig, "閾値を動かすと、候補数は大きく変わる",
           "第1段の座標条件を満たした回数（うち選ばれなかった回数）｜前方距離・距離の閾値感度")
    labels = ["前方距離\n2m以上", "前方距離\n5m以上（基準）", "前方距離\n8m以上", "距離\n20m未満に緩和"]
    # (充足, うち未選択) 本文数値。Sasai前方8mは本文に記載なし
    panels = [("左：Hazekawa（母数406回）", [(35, 23), (22, 15), (15, 10), (44, 32)]),
              ("右：Sasai（母数451回）", [(30, 22), (20, 14), None, (67, 49)])]
    x = np.arange(4)
    for ax, (ttl, vals) in zip(axes, panels):
        for xi, v in zip(x, vals):
            if v is None:
                ax.bar(xi, 8, width=0.58, facecolor="none", edgecolor=STEEL,
                       hatch="///", zorder=3)
                ax.text(xi, 11, "本文に\n記載なし", fontsize=9.5, ha="center",
                        color=MUTED, linespacing=1.3)
                continue
            total, not_chosen = v
            chosen = total - not_chosen
            ax.bar(xi, not_chosen, width=0.58, color=STEEL, zorder=3)
            ax.bar(xi, chosen, bottom=not_chosen, width=0.58, color=GOLD, zorder=3)
            ax.text(xi, total + 1.6, f"{total}回", fontsize=14, fontweight="bold",
                    ha="center", color=NAVY)
            ax.text(xi, not_chosen / 2, f"未選択\n{not_chosen}", fontsize=9.5,
                    ha="center", va="center", color="white", fontweight="bold", linespacing=1.25)
            if chosen >= 5:
                ax.text(xi, not_chosen + chosen / 2, f"選択{chosen}", fontsize=9,
                        ha="center", va="center", color="white", fontweight="bold")
        ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=9.5)
        ax.set_ylim(0, 78); ax.grid(axis="y", color=GRID, lw=0.7, zorder=0)
        for s in ["top", "right"]:
            ax.spines[s].set_visible(False)
        ax.set_title(ttl, fontsize=13.5, fontweight="bold", color=NAVY, loc="left", pad=10)
    axes[0].set_ylabel("第1段の座標条件を満たした回数", fontsize=10)
    footer(fig, "鋼青＝満たしたが選ばれなかった回数、金茶＝選ばれた回数。距離20m未満への緩和で候補は左22→44回、右20→67回に増える。\n"
                "閾値を現実的な範囲で動かすと候補数は大きく変わるため、「選ばないのが正しかった」は判定保留として読む（ルチル精査）。"
                "崩れないのは、満たしても選ばれる割合が約3割であること。")
    fig.subplots_adjust(left=0.065, right=0.975, top=0.815, bottom=0.17, wspace=0.12)
    save(fig, "sensitivity.png")


if __name__ == "__main__":
    funnel(); bottleneck(); choice_breakdown(); pitch(); sensitivity()

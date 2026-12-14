#!/usr/bin/env python3
"""深掘り優先順位5 図版生成。数値は ../wide-to-central-and-regain-distribution-analysis.json のみ。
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
D = json.loads((OUT.parent / "wide-to-central-and-regain-distribution-analysis.json").read_text())
NAVY, STEEL, GOLD, RED, INK, MUTED, BG, GRID = (
    "#0B2535", "#8597B2", "#C49363", "#D64541", "#1c2b36", "#5b6b78", "#f7f5f1", "#d9dee4")
TEAL = "#2e7d6b"
for f in font_manager.findSystemFonts():
    if "NotoSansCJK" in f:
        font_manager.fontManager.addfont(f)
plt.rcParams.update({"font.family": "Noto Sans CJK JP", "text.color": INK,
                     "axes.edgecolor": GRID, "axes.labelcolor": INK, "xtick.color": MUTED,
                     "ytick.color": INK, "figure.facecolor": BG, "axes.facecolor": BG,
                     "savefig.facecolor": BG})


def header(fig, title, subtitle):
    fig.patches.append(Rectangle((0, 0.885), 1, 0.115, transform=fig.transFigure,
                                 facecolor=NAVY, edgecolor="none", zorder=0))
    fig.patches.append(Rectangle((0, 0.878), 1, 0.007, transform=fig.transFigure,
                                 facecolor=GOLD, edgecolor="none", zorder=0))
    fig.text(0.035, 0.982, title, fontsize=17, fontweight="bold", color="white", va="top")
    fig.text(0.035, 0.918, subtitle, fontsize=10.5, color="#c9d4e2", va="top")


def footer(fig, text):
    fig.text(0.035, 0.018, text, fontsize=8.5, color=MUTED, va="bottom", linespacing=1.5)


def save(fig, name):
    fig.savefig(OUT / name, dpi=200)
    plt.close(fig)
    print("wrote", name)


# 1. 入口レーン→同一局面の結末（積み上げ100%＋実数）
def fig1():
    m = D["conversion"]["全9試合"]["matrix"]
    mb = D["conversion"]["ベレーザ除外7試合"]["matrix"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.2), gridspec_kw={"width_ratios": [1.5, 1]})
    header(fig, "入口はワイド、シュートは中央――同一局面で接続すると",
           "ファイナルサード入口569局面（9試合）→ 同一保持局面内の最初のシュート")
    lanes = ["ワイド", "ハーフスペース", "中央"]
    cats = [("シュートなし", "no_shot", GRID), ("ハーフスペースからシュート", "shot_half", STEEL),
            ("中央からシュート", "shot_central", GOLD)]
    ax = axes[0]
    for i, lane in enumerate(lanes):
        left = 0
        for label, key, color in cats:
            v = 100 * m[lane][key] / m[lane]["entries"]
            ax.barh(i, v, left=left, height=0.55, color=color)
            if v > 6:
                ax.text(left + v / 2, i, f"{m[lane][key]}局面\n{v:.1f}%", ha="center",
                        va="center", fontsize=10, fontweight="bold",
                        color="white" if color != GRID else MUTED)
            left += v
        ax.text(101, i, f"入口{m[lane]['entries']}局面（{m[lane]['share_pct']}%）",
                va="center", fontsize=10.5, fontweight="bold", color=NAVY)
    ax.set_yticks(range(3), [f"{l}入口" for l in lanes], fontsize=12)
    ax.invert_yaxis(); ax.set_xlim(0, 132); ax.set_xlabel("入口局面に対する割合（%）")
    ax.legend([c[0] for c in cats], loc="lower center", bbox_to_anchor=(0.42, -0.24),
              ncol=3, frameon=False, fontsize=9.5)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax = axes[1]
    x = np.arange(3); w = 0.36
    ax.bar(x - w / 2, [m[l]["central_shot_rate_pct"] for l in lanes], w, color=NAVY, label="全9試合")
    ax.bar(x + w / 2, [mb[l]["central_shot_rate_pct"] for l in lanes], w, color=GOLD,
           label="ベレーザ除外7試合")
    for i, lane in enumerate(lanes):
        ax.text(i - w / 2, m[lane]["central_shot_rate_pct"] + 0.4,
                f"{m[lane]['central_shot_rate_pct']}%", ha="center", fontsize=10, fontweight="bold")
        ax.text(i + w / 2, mb[lane]["central_shot_rate_pct"] + 0.4,
                f"{mb[lane]['central_shot_rate_pct']}%", ha="center", fontsize=10)
    ax.set_xticks(x, [f"{l}入口" for l in lanes], fontsize=11)
    ax.set_ylabel("中央シュートに至る割合（%）"); ax.set_ylim(0, 19)
    ax.set_title("中央シュート率は入口レーンで大きく変わらない", fontsize=12,
                 fontweight="bold", color=NAVY, loc="left")
    ax.legend(frameon=False, fontsize=10)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    footer(fig, "母数: 保持局面内でボールが初めてファイナルサードに入った局面。ワイドから直接のシュートは0局面。\n"
                "入口の偏り（ワイド62.7%）とシュートの偏り（中央64/86本）は分母が違うため、同一局面で接続した値が本図。")
    fig.tight_layout(rect=(0, 0.06, 1, 0.86))
    save(fig, "entry-to-shot.png")


# 2. 中央化の手段
def fig2():
    c = D["centralize_means"]["全9試合"]
    means = c["means"]
    order = sorted(means, key=lambda k: -means[k])
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.2), gridspec_kw={"width_ratios": [1.4, 1]})
    header(fig, "中央へ移る瞬間は、パス到達とクロス到達がほぼ半々",
           f"ワイド／ハーフスペース入口→中央シュート {c['n']}局面の、中央レーンへ入った瞬間の手段（9試合）")
    ax = axes[0]
    colors = [NAVY if "パス" in k else GOLD if "クロス" in k else TEAL for k in order]
    vals = [means[k] for k in order]
    ax.barh(range(len(order)), vals, height=0.55, color=colors)
    for i, v in enumerate(vals):
        ax.text(v + 0.4, i, f"{v}局面（{100*v/c['n']:.0f}%）", va="center",
                fontsize=11, fontweight="bold", color=NAVY)
    ax.set_yticks(range(len(order)), order, fontsize=11.5)
    ax.invert_yaxis(); ax.set_xlim(0, max(vals) * 1.45); ax.set_xlabel("局面数")
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax = axes[1]
    ft = D["ft_lateral_passes"]["全9試合"]
    labels = ["横移動\n10m以上", "横移動\n15m以上", "ワイド→\nハーフ／中央", "ワイド→\n中央"]
    vals = [ft["lateral_ge10_pct"], ft["lateral_ge15_pct"],
            round(100 * ft["wide_to_half_or_central"] / ft["passes"], 1),
            round(100 * ft["wide_to_central"] / ft["passes"], 1)]
    ax.bar(range(4), vals, width=0.6, color=[STEEL, STEEL, NAVY, GOLD])
    for i, v in enumerate(vals):
        ax.text(i, v + 0.8, f"{v}%", ha="center", fontsize=11, fontweight="bold")
    ax.set_xticks(range(4), labels, fontsize=10)
    ax.set_ylabel("ファイナルサード発パスに対する割合（%）"); ax.set_ylim(0, 40)
    ax.set_title(f"一本でワイド→中央は稀（母数{ft['passes']}本）", fontsize=12,
                 fontweight="bold", color=NAVY, loc="left")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    footer(fig, "手段はシュート直前にボールが中央レーン（中央線から9.16m以内）へ入った瞬間の前後2秒のイベントで分類。\n"
                "到達点が中央レーンのパス／クロスのみをその手段とし、ドリブル運搬・こぼれは残りで判定した。")
    fig.tight_layout(rect=(0, 0.06, 1, 0.86))
    save(fig, "centralize-means.png")


# 3. ピッチ図: 入口位置と中央シュート位置
def pitch(ax, title):
    ax.set_xlim(36, -36); ax.set_ylim(12, 54);  # lx+=左、攻撃↑では左を画面左へ（2026-12-11訂正） ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(Rectangle((-34.3, 16.8), 68.6, 33.5, facecolor="#e8efe9", edgecolor=STEEL))
    for x in (-20.16, -9.16, 9.16, 20.16):
        ax.axvline(x, color=STEEL, lw=1, ls="--", alpha=0.7)
    ax.add_patch(Rectangle((-20.16, 33.8), 40.32, 16.5, fill=False, edgecolor=STEEL))
    ax.add_patch(Rectangle((-9.16, 44.8), 18.32, 5.5, fill=False, edgecolor=STEEL))
    ax.text(0, 52.2, "相手ゴール", ha="center", fontsize=10, color=MUTED)
    for x, t in ((-27, "ワイド"), (-14.5, "ハーフ"), (0, "中央"), (14.5, "ハーフ"), (27, "ワイド")):
        ax.text(x, 14.2, t, ha="center", fontsize=9.5, color=MUTED)
    ax.set_title(title, fontsize=12.5, fontweight="bold", color=NAVY, loc="left")


def fig3():
    rows = D["plot_entries"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.4))
    header(fig, "入口は両ワイドに散り、中央シュートはエリア手前に集まる",
           "ファイナルサード入口569局面と、その局面の最初のシュート（9試合）")
    pitch(axes[0], "入口位置（●=シュートに至った局面）")
    no = [r for r in rows if not r["shot"]]; yes = [r for r in rows if r["shot"]]
    axes[0].scatter([r["lx"] for r in no], [r["ay"] for r in no], s=14, color=STEEL, alpha=0.45)
    axes[0].scatter([r["lx"] for r in yes], [r["ay"] for r in yes], s=34, color=GOLD,
                    edgecolors=NAVY, linewidths=0.5)
    pitch(axes[1], "最初のシュート位置（入口レーン別）")
    for lane, color in (("ワイド", GOLD), ("ハーフスペース", TEAL), ("中央", NAVY)):
        sub = [r for r in rows if r["shot"] and r["lane"] == lane]
        axes[1].scatter([r["slx"] for r in sub], [r["say"] for r in sub], s=52, color=color,
                        edgecolors="white", linewidths=0.6, label=f"{lane}入口 {len(sub)}局面")
    axes[1].legend(loc="lower center", bbox_to_anchor=(0.5, -0.13), ncol=3, frameon=False, fontsize=9.5)
    footer(fig, "縦軸は中央線からの距離（m、相手ゴール方向が正）。破線は5レーン境界（中央9.16m、ハーフスペース20.16m）。")
    fig.tight_layout(rect=(0, 0.05, 1, 0.86))
    save(fig, "pitch-entry-shot.png")


# 4. 奪取後の1本目方向 × 奪取ゾーン
def fig4():
    r = D["regain"]["全9試合"]; rb = D["regain"]["ベレーザ除外7試合"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.2), gridspec_kw={"width_ratios": [1.35, 1]})
    header(fig, "奪取直後に後ろへ出す局面の方が、同一局面でシュートまで行く",
           "奪取854局面のうち1本目のパス／クロスがある713局面（9試合、方向は縦差±2mで判定）")
    ax = axes[0]
    dirs = ["後ろ", "横", "前"]
    for i, dname in enumerate(dirs):
        v = r["by_direction"][dname]; vb = rb["by_direction"][dname]
        ax.bar(i - 0.19, v["rate_pct"], 0.38, color=NAVY if dname == "後ろ" else STEEL)
        ax.bar(i + 0.19, vb["rate_pct"], 0.38, color=GOLD if dname == "後ろ" else "#d8c3a5")
        lo, hi = v["wilson95"]
        ax.plot([i - 0.19, i - 0.19], [lo, hi], color=INK, lw=1.4)
        ax.text(i - 0.19, hi + 0.7, f"{v['rate_pct']}%\n{v['hit']}/{v['n']}", ha="center",
                fontsize=10, fontweight="bold")
        ax.text(i + 0.19, vb["rate_pct"] + 0.7, f"{vb['rate_pct']}%", ha="center", fontsize=10)
    ax.set_xticks(range(3), ["1本目が後ろ", "1本目が横", "1本目が前"], fontsize=12)
    ax.set_ylabel("同一保持局面でシュートに至る割合（%）"); ax.set_ylim(0, 27)
    ax.set_title("濃色=全9試合（線は95%区間）、淡色=ベレーザ除外7試合", fontsize=11,
                 fontweight="bold", color=NAVY, loc="left")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax = axes[1]
    thirds = ["自陣サード", "ミドルサード", "ファイナルサード"]
    x = np.arange(3); w = 0.26
    for j, dname in enumerate(dirs):
        vals = [r["by_third_x_direction"][t].get(dname, {}).get("rate_pct", 0) for t in thirds]
        ns = [r["by_third_x_direction"][t].get(dname, {}).get("n", 0) for t in thirds]
        ax.bar(x + (j - 1) * w, vals, w, color=[NAVY, STEEL, GOLD][j], label=dname)
        for i, (v, n) in enumerate(zip(vals, ns)):
            ax.text(i + (j - 1) * w, v + 0.8, f"{v}%\nn={n}", ha="center", fontsize=8.5)
    ax.set_xticks(x, ["自陣サード奪取", "ミドルサード奪取", "ファイナルサード奪取"], fontsize=10.5)
    ax.set_ylabel("シュート率（%）"); ax.set_ylim(0, 40)
    ax.set_title("奪取ゾーンで分けても、自陣・ミドルでは後ろが高い", fontsize=11.5,
                 fontweight="bold", color=NAVY, loc="left")
    ax.legend(title="1本目の方向", frameon=False, fontsize=10, loc="upper left")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    footer(fig, "ただし後ろへ出す局面は奪取位置自体が高い（中央値 ay 後ろ-12.9m／前-23.9m）。方向そのものの効果とは分けて読む。\n"
                "奪取後15秒以内のシュートは後ろ1.1%・前2.6%で逆転する。後ろは速攻ではなく保持の作り直しとして効いている。")
    fig.tight_layout(rect=(0, 0.07, 1, 0.86))
    save(fig, "regain-direction.png")


# 5. 奪取の層別（方法代理・相手前方人数・深さ）
def fig5():
    r = D["regain"]["全9試合"]
    fig, axes = plt.subplots(1, 3, figsize=(12, 6.2))
    header(fig, "奪取の価値は、方法の代理分類より深さとゾーンで分かれる",
           "奪取854局面（9試合）の同一保持局面シュート率")
    panels = [
        ("奪取ゾーン", [(t, r["by_third"][t]) for t in ("自陣サード", "ミドルサード", "ファイナルサード")]),
        ("相手前方人数（ボールより相手ゴール側）",
         [(k, r["by_opp_ahead"][k]) for k in ("0-3人", "4-6人", "7人以上")]),
        ("直前イベントによる方法の代理分類",
         sorted(r["by_method"].items(), key=lambda kv: -kv[1]["n"])[:4]),
    ]
    for ax, (title, items) in zip(axes, panels):
        vals = [v["rate_pct"] for _, v in items]
        ax.barh(range(len(items)), vals, height=0.55,
                color=[NAVY if i == len(items) - 1 else STEEL for i in range(len(items))])
        for i, (k, v) in enumerate(items):
            ax.text(v["rate_pct"] + 0.5, i, f"{v['rate_pct']}%（{v['hit']}/{v['n']}）",
                    va="center", fontsize=9.5, fontweight="bold")
        ax.set_yticks(range(len(items)), [k for k, _ in items], fontsize=9.5)
        ax.invert_yaxis(); ax.set_xlim(0, max(vals) * 1.75)
        ax.set_title(title, fontsize=11.5, fontweight="bold", color=NAVY, loc="left")
        ax.set_xlabel("シュート率（%）", fontsize=9.5)
        for sp in ("top", "right", "left"):
            ax.spines[sp].set_visible(False)
    footer(fig, f"深い奪取（ay<-42m）は{r['deep_ay_lt_minus42']['n']}局面でシュート率{r['deep_ay_lt_minus42']['rate_pct']}%。"
                "方法はタックル／インターセプトを種別から一意に判定できないため、直前10秒のパス・クロス・シュートで代理分類した。")
    fig.tight_layout(rect=(0, 0.06, 1, 0.86))
    save(fig, "regain-strata.png")


if __name__ == "__main__":
    fig1(); fig2(); fig3(); fig4(); fig5()

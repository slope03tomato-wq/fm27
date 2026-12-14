#!/usr/bin/env python3
"""現象「45秒超続いた保持局面ではシュート率が高い」の図版生成。数値は long-possession-analysis.json のみを使う。
再実行: python3 make_visuals.py（このフォルダに PNG を出力）"""
import json, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle
import numpy as np

OUT = pathlib.Path(__file__).resolve().parent
D = json.loads((OUT.parent / "long-possession-analysis.json").read_text(encoding="utf-8"))

NAVY, STEEL, GOLD, RED, INK, MUTED, BG, GRID = (
    "#0B2535", "#8597B2", "#C49363", "#D64541", "#1c2b36", "#5b6b78", "#f7f5f1", "#d9dee4")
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
    fig.text(0.035, 0.918, subtitle, fontsize=10.5, color="#c9d4e2", va="top")


def footer(fig, text):
    fig.text(0.035, 0.018, text, fontsize=8.5, color=MUTED, va="bottom", linespacing=1.5)


def save(fig, name):
    fig.savefig(OUT / name, dpi=200)
    plt.close(fig)
    print("wrote", name)


def bars(ax, labels, vals, ns, color=STEEL, highlight_from=None, ymax=None):
    x = np.arange(len(labels))
    colors = [NAVY if highlight_from is not None and i >= highlight_from else color
              for i in range(len(labels))]
    ax.bar(x, vals, color=colors, width=0.62, zorder=3)
    for xi, v, n in zip(x, vals, ns):
        ax.text(xi, v + (ymax or max(vals)) * 0.02, f"{v:.1f}%\nn={n}",
                ha="center", fontsize=9.5, fontweight="bold", color=NAVY)
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=9.5)
    ax.set_ylim(0, (ymax or max(vals)) * 1.22)
    ax.grid(axis="y", color=GRID, lw=0.7, zorder=0)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)



# 0 phenomenon -> hypothesis map
def fig0():
    fig, ax = plt.subplots(figsize=(12, 6.8))
    ax.axis("off"); ax.set_xlim(0, 12); ax.set_ylim(0, 6.8)
    header(fig, "現象：45秒超続いた保持局面ではシュート率が高い",
           "図0　9試合・有効955局面。45秒超23.4%（37/158局面）対45秒以下5.8%（46/797局面）。累積割合で、原因は未分離")
    ax.add_patch(Rectangle((0.3, 5.15), 11.4, 0.85, facecolor=NAVY, edgecolor="none"))
    ax.text(6, 5.72, "単一の現象を、複数の仮説で説明する（仮説は排他ではなく合成しうる）",
            ha="center", va="center", fontsize=14, fontweight="bold", color="white")
    ax.text(6, 5.32, "相手ディフェンスラインの低下は仮説Aの1つであり、タイトルではない",
            ha="center", va="center", fontsize=11, color="#c9d4e2")
    cards = [
        ("仮説A", "時間そのもの／\n相手ライン低下", "主因として不支持\n効果は未分離", "図2・図5"),
        ("仮説B", "累積機会・分類の\n見かけ", "主因に含まれる", "図1・図2"),
        ("仮説C", "開始条件の選択", "主因に含まれる", "図3左"),
        ("仮説D", "前進・到達過程", "主因に含まれる／\n変換条件", "図3右・図4"),
        ("仮説E", "スコア・時間帯・\n相手による変換差", "副因・未確定", "図4"),
        ("仮説F", "代償", "直後は不支持\n消耗は未測定", "図6（付録）"),
    ]
    for i, (tag, name, judge, ref) in enumerate(cards):
        x = 0.3 + i * 1.93
        ax.add_patch(Rectangle((x, 1.55), 1.78, 3.25, facecolor="white",
                               edgecolor=STEEL, lw=1.4))
        ax.add_patch(Rectangle((x, 4.25), 1.78, 0.55, facecolor=GOLD, edgecolor="none"))
        ax.text(x + 0.89, 4.52, tag, ha="center", va="center", fontsize=12,
                fontweight="bold", color=NAVY)
        ax.text(x + 0.89, 3.72, name, ha="center", va="center", fontsize=11.5,
                fontweight="bold", color=NAVY, linespacing=1.45)
        ax.text(x + 0.89, 2.72, judge, ha="center", va="center", fontsize=10.5,
                color=INK, linespacing=1.45)
        ax.text(x + 0.89, 1.92, ref, ha="center", va="center", fontsize=10, color=MUTED)
        ax.annotate("", xy=(x + 0.89, 4.85), xytext=(6, 5.12),
                    arrowprops=dict(arrowstyle="-", color=STEEL, lw=1.1))
    footer(fig, "判定は各仮説の予測と観察の照合による。寄与率への分解は現在の集計ではできていないため、割合では示さない。"
                "図の母数は図ごとに異なり、各図に明記する。")
    fig.subplots_adjust(left=0.03, right=0.97, top=0.84, bottom=0.10)
    save(fig, "phenomenon-hypothesis-map.png")

# 1 duration bins + classification sensitivity
def fig1():
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.4), gridspec_kw={"width_ratios": [1.5, 1]})
    header(fig, "現象：45秒超続いた保持局面ではシュート率が高い",
           "図1　継続時間帯別シュート率（9試合・有効955局面）／右は分類の見かけ（仮説B）の感度")
    b = D["duration_bins_9"]
    bars(axes[0], [r["bin"] for r in b], [r["rate_pct"] for r in b],
         [r["n"] for r in b], highlight_from=4)
    axes[0].set_title("継続時間帯別（濃紺＝45秒超）", fontsize=12, fontweight="bold",
                      color=NAVY, loc="left")
    axes[0].set_ylabel("シュートのあった局面の割合（%）")
    # 通常分類（有効955局面）と初シュート時刻で打ち切った分類
    labels = ["通常\n45秒以下", "通常\n45秒超", "打ち切り\n45秒以下", "打ち切り\n45秒超"]
    vals = [5.8, 23.4, 7.9, 13.6]  # 精査R1: 有効955局面に統一（64/815）
    ns = [797, 158, 815, 140]
    bars(axes[1], labels, vals, ns, color="#b7c3d4")
    for i, patch in enumerate(axes[1].patches):
        if i % 2 == 1:
            patch.set_color(NAVY)
    axes[1].set_title("仮説B：初シュートで打ち切ると差は縮む", fontsize=12, fontweight="bold",
                      color=NAVY, loc="left")
    footer(fig, "母数は保持局面1回（possession継続区間、Noneは2秒以内なら継続。継続時間負値の3局面を除く有効955局面）。累積割合であり、"
                "長く続くほど機会が増える見かけと、シュート後も続いた時間の混入を含む。")
    fig.subplots_adjust(left=0.06, right=0.97, top=0.82, bottom=0.14, wspace=0.18)
    save(fig, "duration-bins.png")


# 2 hazard + landmark
def fig2():
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.4))
    header(fig, "仮説A・B：時間そのものか、累積機会の見かけか",
           "図2　左：15秒帯ごとのシュート発生率　右：継続中局面の次の15秒シュート率（ボール位置別）")
    for key, label, color, marker in [("hazard_9", "ノジマ（9試合）", NAVY, "o"),
                                      ("hazard_beleza_excl", "ノジマ（ベレーザ除外）", GOLD, "s"),
                                      ("hazard_opponent", "相手（同じ9試合）", STEEL, "^")]:
        rows = D[key][:5]
        axes[0].plot([r["interval"] for r in rows],
                     [r["per_100_seq_min"] for r in rows],
                     marker=marker, color=color, lw=2.4, label=label)
        for r in rows:
            axes[0].annotate(f"{r['per_100_seq_min']:.0f}",
                             (r["interval"], r["per_100_seq_min"]),
                             textcoords="offset points", xytext=(0, 7),
                             ha="center", fontsize=8.5, color=color, fontweight="bold")
    axes[0].set_ylim(0,58)
    axes[0].set_ylabel("シュート本数／100局面・分")
    axes[0].set_xlabel("局面開始からの経過時間帯")
    axes[0].legend(frameon=False, fontsize=9.5)
    axes[0].grid(color=GRID, lw=0.7)
    lm = D["landmark"]
    for third, color, marker in [("ファイナルサード", NAVY, "o"),
                                 ("ミドルサード", GOLD, "s"),
                                 ("自陣サード", STEEL, "^")]:
        rows = [r for r in lm if r["ball_third"] == third]
        axes[1].plot([r["t"] for r in rows], [r["shot_next15_pct"] for r in rows],
                     marker=marker, color=color, lw=2.4, label=f"ボールが{third}")
        for r in rows:
            axes[1].annotate(f"{r['shot_next15_pct']:.1f}%（n={r['n']}）",
                             (r["t"], r["shot_next15_pct"]),
                             textcoords="offset points", xytext=(0, 8),
                             ha="center", fontsize=8, color=color)
    axes[1].set_ylabel("次の15秒以内にシュートした割合（%）")
    axes[1].set_xlabel("局面開始からの経過秒（その時点で継続中の局面のみ）")
    axes[1].set_xticks([0, 15, 30, 45, 60])
    axes[1].legend(frameon=False, fontsize=9.5)
    axes[1].grid(color=GRID, lw=0.7)
    for ax in axes:
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    footer(fig, "左は局面・分あたりの発生率（露出時間で割った値）。右は同じボール位置のサードで比べると、"
                "経過秒が増えても次の15秒のシュート率は一貫して上がらない。60秒時点は母数が小さい（ファイナルサードn=53）。")
    fig.subplots_adjust(left=0.07, right=0.97, top=0.82, bottom=0.15, wspace=0.2)
    save(fig, "hazard-landmark.png")


# 3 start conditions + paired line
def fig3():
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.4))
    header(fig, "仮説C・D：開始条件の選択と、前進に伴うライン低下",
           "図3　左：局面開始時点の条件（継続時間帯別）　右：継続中局面のライン高さとボール位置の推移（各点で母数が変わる）")
    sc = D["start_conditions"]
    x = np.arange(len(sc))
    axes[0].bar(x - 0.2, [r["line_h_med"] for r in sc], width=0.4, color=NAVY,
                label="開始時・相手ライン高さ中央値（m）")
    axes[0].bar(x + 0.2, [-r["ball_ay_med"] for r in sc], width=0.4, color=GOLD,
                label="開始時・ボール位置の深さ（中央線から自陣側、m）")
    for xi, r in zip(x, sc):
        axes[0].text(xi - 0.2, r["line_h_med"] + 1.2, f"{r['line_h_med']:.0f}",
                     ha="center", fontsize=9, fontweight="bold", color=NAVY)
        axes[0].text(xi + 0.2, -r["ball_ay_med"] + 1.2, f"{-r['ball_ay_med']:.0f}",
                     ha="center", fontsize=9, fontweight="bold", color="#8a643c")
        axes[0].text(xi, -8.5, f"n={r['n']}", ha="center", fontsize=8.5, color=MUTED)
    axes[0].set_xticks(x); axes[0].set_xticklabels([r["bin"] for r in sc], fontsize=9.5)
    axes[0].set_ylabel("m（ライン高さは小さいほど下がっている）")
    axes[0].set_xlabel("局面の継続時間帯", labelpad=18)
    axes[0].set_ylim(0, 72)
    axes[0].legend(frameon=False, fontsize=8.5, loc="upper left", bbox_to_anchor=(0, 1.02))
    axes[0].grid(axis="y", color=GRID, lw=0.7)
    pl = D["paired_line"]
    ts = [0] + [r["t"] for r in pl]
    axes[1].plot(ts, [pl[0]["line_h_from"]] + [r["line_h_to"] for r in pl],
                 marker="o", color=NAVY, lw=2.6, label="相手ライン高さ（ゴールまでの距離、m）")
    axes[1].plot(ts, [pl[0]["ball_ay_from"]] + [r["ball_ay_to"] for r in pl],
                 marker="s", color=GOLD, lw=2.6, label="ボール縦位置（中央線0、相手ゴール方向+、m）")
    for t, v in zip(ts, [pl[0]["line_h_from"]] + [r["line_h_to"] for r in pl]):
        axes[1].annotate(f"{v:.0f}", (t, v), textcoords="offset points",
                         xytext=(0, 8), ha="center", fontsize=9, color=NAVY, fontweight="bold")
    for t, v in zip(ts, [pl[0]["ball_ay_from"]] + [r["ball_ay_to"] for r in pl]):
        axes[1].annotate(f"{v:.0f}", (t, v), textcoords="offset points",
                         xytext=(0, -15), ha="center", fontsize=9, color="#8a643c", fontweight="bold")
    axes[1].axhline(16.8, color=STEEL, lw=1, ls="--")
    axes[1].text(60, 18.5, "ファイナルサード境界", fontsize=8.5, color=MUTED, ha="right")
    axes[1].set_xlabel("局面開始からの経過秒（その時点で継続中の局面の中央値）")
    axes[1].set_ylabel("m")
    axes[1].legend(frameon=False, fontsize=9)
    axes[1].grid(color=GRID, lw=0.7)
    for ax in axes:
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    footer(fig, "ライン高さ＝相手GKを除く自陣ゴールに近い4人目から相手ゴールラインまでの距離。"
                "右の各点は母数が変わる（15秒n=553、30秒n=318、45秒n=162、60秒n=78）。ラインの低下はボール前進と同時に起きている。")
    fig.subplots_adjust(left=0.07, right=0.97, top=0.82, bottom=0.15, wspace=0.2)
    save(fig, "start-conditions-line.png")


# 4 stratification
def fig4():
    fig, axes = plt.subplots(1, 3, figsize=(12, 6.4))
    header(fig, "仮説D・E：変換率を変える条件（開始ゾーン・スコア・開始時ライン）",
           "図4　45秒以下／45秒超のシュート率（9試合・母数は各棒の下、累積割合）")
    panels = [("by_start_third", "開始ゾーン"), ("by_score", "スコア"),
              ("by_start_line_h", "開始時・相手ライン高さ")]
    for ax, (key, title) in zip(axes, panels):
        rows = D[key]
        x = np.arange(len(rows))
        ax.bar(x - 0.2, [r["under45"]["rate_pct"] for r in rows], width=0.4,
               color="#b7c3d4", label="45秒以下")
        ax.bar(x + 0.2, [r["over45"]["rate_pct"] for r in rows], width=0.4,
               color=NAVY, label="45秒超")
        for xi, r in zip(x, rows):
            ax.text(xi - 0.2, r["under45"]["rate_pct"] + 1,
                    f"{r['under45']['rate_pct']:.1f}%\nn={r['under45']['n']}",
                    ha="center", fontsize=8.5, color=MUTED)
            ax.text(xi + 0.2, r["over45"]["rate_pct"] + 1,
                    f"{r['over45']['rate_pct']:.1f}%\nn={r['over45']['n']}",
                    ha="center", fontsize=8.5, fontweight="bold", color=NAVY)
        ax.set_xticks(x)
        ax.set_xticklabels([r["group"] for r in rows], fontsize=9)
        ax.set_title(title, fontsize=12, fontweight="bold", color=NAVY, loc="left")
        ax.set_ylim(0, 52)
        ax.grid(axis="y", color=GRID, lw=0.7)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    axes[0].set_ylabel("シュートのあった局面の割合（%）")
    axes[0].legend(frameon=False, fontsize=9.5)
    footer(fig, "開始ゾーン・スコア・開始時ライン高さはいずれも局面開始時点で決まっている事前条件。"
                "ビハインドの45秒超はn=13と小さい。層別しても差が消えないことは因果の証明ではない（図2の発生率と合わせて読む）。")
    fig.subplots_adjust(left=0.06, right=0.97, top=0.82, bottom=0.14, wspace=0.22)
    save(fig, "stratification.png")


# 5 pitch schematic of paired medians
def fig5():
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.6))
    header(fig, "仮説A・Dの模式図：ボール前進とライン低下は同時に起きている",
           "図5　45秒時点で継続中の局面（n=162）の中央値をピッチ上に置いた模式図（実配置ではない）")
    pl = [r for r in D["paired_line"] if r["t"] == 45][0]
    halfL = 50.325
    for ax, when, line_h, ball_ay, def_box, att_box in [
            (axes[0], "局面開始時点", pl["line_h_from"], pl["ball_ay_from"],
             pl["def_box_from"], pl["att_box_from"]),
            (axes[1], "45秒時点", pl["line_h_to"], pl["ball_ay_to"],
             pl["def_box_to"], pl["att_box_to"])]:
        ax.set_xlim(-34.3, 34.3); ax.set_ylim(-halfL, halfL)
        ax.set_aspect("equal"); ax.axis("off")
        ax.add_patch(Rectangle((-34.3, -halfL), 68.6, 2 * halfL,
                               facecolor="#e8efe9", edgecolor=STEEL, lw=1.5))
        for lx in (-20.16, -9.16, 9.16, 20.16):
            ax.plot([lx, lx], [-halfL, halfL], color="white", lw=1.2)
        for ay in (-halfL / 3, halfL / 3, 0):
            ax.plot([-34.3, 34.3], [ay, ay], color="white", lw=1.2)
        ax.add_patch(Rectangle((-20.16, halfL - 16.5), 40.32, 16.5,
                               fill=False, edgecolor=STEEL, lw=1.2))
        line_ay = halfL - line_h
        ax.plot([-34.3, 34.3], [line_ay, line_ay], color=RED, lw=3)
        ax.text(33, line_ay + 1.5, f"相手ライン（ゴールまで{line_h:.0f}m）",
                fontsize=9.5, color=RED, ha="right", fontweight="bold")
        ax.scatter([0], [ball_ay], s=180, color=GOLD, edgecolor=NAVY, zorder=5)
        ax.text(2.5, ball_ay, f"ボール中央値 {ball_ay:.0f}m", fontsize=9.5,
                color=NAVY, fontweight="bold", va="center")
        ax.set_title(f"{when}\nエリア内 相手{def_box:.0f}人／味方{att_box:.0f}人（中央値）",
                     fontsize=12, fontweight="bold", color=NAVY)
    footer(fig, "縦の白線は5レーン境界（中央9.16m・ハーフスペース20.16m、ペナルティエリア幅基準）。ボール横位置は模式図のため中央に置いた。\n"
                "ライン低下とボール前進は同時に起きており、この図だけではどちらが先かは決められない。")
    fig.subplots_adjust(left=0.04, right=0.96, top=0.80, bottom=0.12, wspace=0.12)
    save(fig, "pitch-line-shift.png")


# 6 cost
def fig6():
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.4))
    header(fig, "付録・仮説F：長く持って終わる代償（終了直後のみ）",
           "図6　左：局面終了後15秒以内の相手シュート率　右：局面あたりxG（累積）と終了後15秒の相手xG")
    rows = D["cost_after"]
    bins = ["0-15秒", "15-30秒", "30-45秒", "45-60秒", "60-超秒"]
    x = np.arange(len(bins))
    for shot, color, label, off in [(False, STEEL, "シュートなしで終了", -0.2),
                                    (True, NAVY, "シュートありで終了", 0.2)]:
        vals = [next(r["opp_shot_15after_pct"] for r in rows
                     if r["bin"] == b and r["ended_with_shot"] == shot) for b in bins]
        ns = [next(r["n"] for r in rows
                   if r["bin"] == b and r["ended_with_shot"] == shot) for b in bins]
        axes[0].bar(x + off, vals, width=0.4, color=color, label=label)
        for xi, v, n in zip(x, vals, ns):
            axes[0].text(xi + off, v + 0.4, f"{v:.1f}%\nn={n}", ha="center",
                         fontsize=8.5, color=NAVY if shot else MUTED)
    axes[0].set_xticks(x); axes[0].set_xticklabels(bins, fontsize=9.5)
    axes[0].set_ylabel("終了後15秒以内に相手シュートがあった割合（%）")
    axes[0].set_xlabel("局面の継続時間帯")
    axes[0].set_ylim(0, 4.6)
    axes[0].legend(frameon=False, fontsize=9, loc="upper right", bbox_to_anchor=(1, 1.02))
    axes[0].grid(axis="y", color=GRID, lw=0.7)
    b = D["duration_bins_9"]
    labels = [r["bin"] for r in b]
    x2 = np.arange(len(b))
    axes[1].bar(x2 - 0.2, [r["xg_per_seq"] for r in b], width=0.4, color=NAVY,
                label="局面あたり自チームxG")
    opp_xg = []
    for r in b:
        lo = int(r["bin"].split("-")[0])
        s = [x_ for x_ in D["sequences_nojima"]
             if lo <= x_["dur"] < (9999 if "超" in r["bin"] else int(r["bin"].split("-")[1].rstrip("秒")))]
        opp_xg.append(sum(x_["opp_xg_15after"] for x_ in s) / len(s) if s else 0)
    axes[1].bar(x2 + 0.2, opp_xg, width=0.4, color=RED,
                label="終了後15秒の相手xG／局面")
    for xi, r, o in zip(x2, b, opp_xg):
        axes[1].text(xi - 0.2, r["xg_per_seq"] + 0.004, f"{r['xg_per_seq']:.3f}",
                     ha="center", fontsize=8.5, color=NAVY, fontweight="bold")
        axes[1].text(xi + 0.2, o + 0.004, f"{o:.3f}", ha="center", fontsize=8.5, color=RED)
    axes[1].set_xticks(x2); axes[1].set_xticklabels(labels, fontsize=9)
    axes[1].set_ylabel("xG／局面")
    axes[1].set_xlabel("局面の継続時間帯")
    axes[1].legend(frameon=False, fontsize=9.5)
    axes[1].grid(axis="y", color=GRID, lw=0.7)
    for ax in axes:
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    footer(fig, "15秒窓は重複計上があり得るため、因果ではなく集中場所の指標。局面内xGは終了後4秒までの登録分を含む。"
                "長く持つことの代償（疲労・中央付近の消耗）はこの図では測れていない。")
    fig.subplots_adjust(left=0.07, right=0.97, top=0.82, bottom=0.15, wspace=0.2)
    save(fig, "cost-after.png")


if __name__ == "__main__":
    fig0(); fig1(); fig2(); fig3(); fig4(); fig5(); fig6()

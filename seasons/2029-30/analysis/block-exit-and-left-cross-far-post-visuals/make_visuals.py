#!/usr/bin/env python3
"""「出口のない沈み込み＋左からファーポスト」図版生成。
数値は ../block-exit-and-left-cross-far-post-analysis-2026-12-09.json のみを使う。
再実行: python3 make_visuals.py（このフォルダにPNG 6点、幅2400px目安）
ピッチ図は実座標（クロス起点・到達点）。選手の向き・意図は描かない。
"""
import collections, json, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle
import numpy as np

OUT = pathlib.Path(__file__).resolve().parent
DATA = json.loads((OUT.parent / "block-exit-and-left-cross-far-post-analysis-2026-12-09.json")
                  .read_text(encoding="utf-8"))

NAVY, STEEL, GOLD = "#0B2535", "#8597B2", "#C49363"
INK, MUTED, BG, GRID, PALE = "#1c2b36", "#5b6b78", "#f7f5f1", "#d9dee4", "#c3cedd"
TEAL = "#3d7a74"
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
    fig.text(0.035, 0.015, text, fontsize=8.5, color=MUTED, va="bottom", linespacing=1.5)


def save(fig, name):
    fig.savefig(OUT / name, dpi=200)
    plt.close(fig)
    print("wrote", name)


def clean(ax):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(length=0)


# 図1 被クロス漏斗（左起点 vs 右起点）
def fig1():
    by = DATA["opp_crosses"]["by_origin_side"]
    stages = [("試行", "n"), ("到達点が\nエリア内", "end_in_box"),
              ("ファー側/\n中央到達", "far_or_central_end"), ("完了", "completed"),
              ("15秒内シュート\n（重複なし帰属）", "shot_15_dedup")]
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.2), sharey=True)
    header(fig, "図1 被クロスの漏斗：左起点と右起点",
           "相手オープンプレークロス試行全体が母数（9試合）。起点側はノジマ基準")
    for ax, side, color in zip(axes, ("左", "右"), (GOLD, STEEL)):
        d = by[side]
        vals = [d[k] for _, k in stages]
        bars = ax.bar(range(len(stages)), vals, color=color, width=0.62)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 1.2, str(v),
                    ha="center", fontsize=12, fontweight="bold")
        ax.set_xticks(range(len(stages)))
        ax.set_xticklabels([s for s, _ in stages], fontsize=9.5)
        ax.set_title(f"{side}起点 {d['n']}本 ／ 15秒内xG合計 {d['xg_15']:.2f}"
                     f"（1本あたり{d['xg_15_per']:.3f}）／失点{d['goals_15']}",
                     fontsize=11.5, fontweight="bold", pad=10)
        ax.set_ylim(0, max(by["左"]["n"], by["右"]["n"]) * 1.18)
        ax.grid(axis="y", color=GRID, lw=0.7)
        ax.set_axisbelow(True)
        clean(ax)
    footer(fig, "完了＝受け手が記録されたクロス。15秒窓は重複計上があり得るため、シュートは直近の先行クロスへ帰属した重複なし数。"
                "xGは15秒窓の合計で重複があり得る（集中場所の指標）。")
    fig.tight_layout(rect=(0, 0.06, 1, 0.86))
    save(fig, "cross-funnel.png")


# 図2 ピッチ図（実座標）完了クロスとファー側到達
def fig2():
    rows = [r for r in DATA["detail"]["opp_crosses"] if r["origin_side"] in ("左", "右")]
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.6), sharey=True)
    header(fig, "図2 被クロスの起点→到達点（実座標）",
           "自陣ゴールが下。左起点は図の左側から。線は起点と到達点を結ぶ直線で、実際の軌道ではない")
    for ax, side in zip(axes, ("左", "右")):
        sel = [r for r in rows if r["origin_side"] == side]
        # ピッチ（自陣ハーフ）: x=-lx（ノジマ左を図の左へ）、y=ay
        ax.add_patch(Rectangle((-34.3, -50.325), 68.6, 50.325, facecolor="#e9efe6",
                               edgecolor=STEEL, lw=1.2))
        ax.add_patch(Rectangle((-20.16, -50.325), 40.32, 16.5, fill=False,
                               edgecolor=STEEL, lw=1.2))
        ax.add_patch(Rectangle((-9.16, -50.325), 18.32, 5.5, fill=False,
                               edgecolor=STEEL, lw=1.0))
        for x in (-20.16, -9.16, 9.16, 20.16):
            ax.axvline(x, color=PALE, lw=0.8, ls="--")
        ax.axhline(-50.325 / 3, color=PALE, lw=0.8, ls="--")
        for r in sel:
            done = r["completed"]
            ax.plot([-r["origin_lx"], -r["end_lx"]], [r["origin_ay"], r["end_ay"]],
                    color=GOLD if done else PALE, lw=1.6 if done else 0.7,
                    alpha=0.95 if done else 0.55, zorder=3 if done else 2)
            ax.scatter([-r["end_lx"]], [r["end_ay"]], s=42 if done else 14,
                       color=NAVY if done else STEEL, zorder=4)
        ax.scatter([-3.66, 3.66], [-50.325, -50.325], marker="s", s=60, color=INK)
        ax.set_xlim(-34.6, 34.6); ax.set_ylim(-52.2, 0.6)
        ax.set_aspect("equal")
        ax.set_xticks([-20.16, -9.16, 0, 9.16, 20.16])
        ax.set_xticklabels(["-20.16", "-9.16", "中央", "9.16", "20.16"], fontsize=8)
        ax.set_title(f"{side}起点 {len(sel)}本（完了{sum(r['completed'] for r in sel)}本を金線）",
                     fontsize=11.5, fontweight="bold")
        clean(ax)
    axes[0].set_ylabel("中央線からの縦位置 ay (m、自陣ゴール -50.3)")
    footer(fig, "破線は5レーン境界（中央9.16m／ハーフスペース20.16m）とサード境界。点は到達点。"
                "完了クロスの到達点が反対側ハーフスペース／ワイドに寄るかを見る図で、マークの有無は描いていない。")
    fig.tight_layout(rect=(0, 0.06, 1, 0.86))
    save(fig, "cross-pitch.png")


# 図3 最前線選手の位置分布と出口候補
def fig3():
    box = DATA["detail"]["box_seqs"]
    mir = DATA["detail"]["box_seqs_mirror"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.2),
                             gridspec_kw={"width_ratios": [1.5, 1]})
    header(fig, "図3 ボックス守備局面の最前線選手と出口の受け手候補",
           "母数は局面（相手保持が自陣エリア内へ入った局面）。最深フレームで測定")
    ax = axes[0]
    bins = np.arange(-50, 27.5, 5)
    ax.hist([r["front_ay_from_center"] for r in box], bins=bins, color=GOLD,
            alpha=0.85, label=f"ノジマ守備 {len(box)}局面")
    ax.hist([r["front_ay_from_center"] for r in mir], bins=bins, color=STEEL,
            alpha=0.65, label=f"相手守備（鏡像）{len(mir)}局面")
    ax.axvline(-50.325 / 3, color=NAVY, lw=1.6, ls="--")
    ax.text(-50.325 / 3 + 0.6, ax.get_ylim()[1] * 0.92, "ミドルサード境界\n-16.8m", fontsize=9)
    ax.axvline(0, color=MUTED, lw=1.0, ls=":")
    ax.set_xlabel("最前線選手の中央線からの位置 (m、自陣側が負)")
    ax.set_ylabel("局面数")
    ax.legend(frameon=False, fontsize=10)
    ax.grid(axis="y", color=GRID, lw=0.7); ax.set_axisbelow(True); clean(ax)
    ax = axes[1]
    labels = ["ミドルサード以上\n（主定義）", "同・最寄り相手\n3m以上", "中央線以上", "-23.4m以上\n（感度）"]
    keys = ["exit_candidate_pct", "exit_candidate_safe_pct",
            "exit_candidate_half_pct", "exit_candidate_234_pct"]
    a, m = DATA["box_defence"]["all"], DATA["box_defence"]["mirror_all"]
    y = np.arange(len(labels))[::-1]
    ax.barh(y + 0.2, [a[k] for k in keys], height=0.36, color=GOLD, label="ノジマ守備")
    ax.barh(y - 0.2, [m[k] for k in keys], height=0.36, color=STEEL, label="相手守備（鏡像）")
    for yi, k in zip(y, keys):
        ax.text(a[k] + 1.5, yi + 0.2, f"{a[k]:.1f}%", va="center", fontsize=10, fontweight="bold")
        ax.text(m[k] + 1.5, yi - 0.2, f"{m[k]:.1f}%", va="center", fontsize=10)
    ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=9.5)
    ax.set_xlim(0, 112); ax.set_xlabel("出口の受け手候補がいる局面の割合 (%)")
    ax.legend(frameon=False, fontsize=10, loc="center right", bbox_to_anchor=(1.02, 0.62))
    ax.grid(axis="x", color=GRID, lw=0.7); ax.set_axisbelow(True); clean(ax)
    footer(fig, "出口の受け手候補＝最深フレームでミドルサード以上にいる選手（GK除く）。幾何条件のみで、"
                "実際にその選手へ出せたかは図5と本文で別に数える。")
    fig.tight_layout(rect=(0, 0.06, 1, 0.86))
    save(fig, "box-exit.png")


# 図4 クリアの着地点とその後
def fig4():
    cl = DATA["detail"]["clears_nojima"]
    by_end = DATA["clears"]["by_end_third"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.2))
    header(fig, "図4 クリア（種別24）の着地点と、その後の保持",
           f"ノジマのクリア {len(cl)}本（9試合）。着地点は軌道終点")
    ax = axes[0]
    order = ["自陣サード", "ミドルサード", "ファイナルサード"]
    lanes = ["中央", "ハーフスペース", "ワイド"]
    colors = {"中央": NAVY, "ハーフスペース": GOLD, "ワイド": STEEL}
    bottom = np.zeros(len(order))
    for ln in lanes:
        vals = [sum(1 for r in cl if r["end_third"] == t and r["end_lane"] == ln)
                for t in order]
        ax.bar(order, vals, bottom=bottom, color=colors[ln], label=f"着地{ln}", width=0.55)
        for i, (v, b) in enumerate(zip(vals, bottom)):
            if v:
                ax.text(i, b + v / 2, str(v), ha="center", va="center",
                        color="white", fontsize=11, fontweight="bold")
        bottom += np.array(vals)
    for i, t in enumerate(order):
        ax.text(i, bottom[i] + 1.2, f"{int(bottom[i])}本", ha="center",
                fontsize=12, fontweight="bold")
    ax.set_ylabel("本数"); ax.legend(frameon=False, fontsize=10)
    ax.grid(axis="y", color=GRID, lw=0.7); ax.set_axisbelow(True); clean(ax)
    ax = axes[1]
    metrics = [("着地後の保持が\nノジマ", "kept_pct"),
               ("15秒内に\nミドルサード到達", "reach_middle_15_pct"),
               ("15秒内に\n被シュート", "opp_shot_15_pct")]
    x = np.arange(len(metrics)); w = 0.24
    for j, t in enumerate(order):
        d = by_end.get(t, {})
        vals = [d.get(k) or 0 for _, k in metrics]
        bars = ax.bar(x + (j - 1) * w, vals, width=w,
                      color=[GOLD, TEAL, STEEL][j], label=f"{t}着地 {d.get('n', 0)}本")
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 1.5, f"{v:.0f}%",
                    ha="center", fontsize=9)
    ax.set_xticks(x); ax.set_xticklabels([m for m, _ in metrics], fontsize=9.5)
    ax.set_ylim(0, 112); ax.set_ylabel("割合 (%)")
    ax.legend(frameon=False, fontsize=9.5)
    ax.grid(axis="y", color=GRID, lw=0.7); ax.set_axisbelow(True); clean(ax)
    footer(fig, "種別24は自陣深部発・前方への長い軌道からクリアと推定したイベント（同定の限界は本文）。"
                "15秒窓は重複計上があり得る。")
    fig.tight_layout(rect=(0, 0.06, 1, 0.86))
    save(fig, "clear-landing.png")


# 図5 出口候補の有無×結末（ボックス局面と被クロス）
def fig5():
    be = DATA["box_defence"]["by_exit_candidate"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.2))
    header(fig, "図5 出口の受け手候補の有無と、その後の結末",
           "左: ボックス守備局面。右: 被クロス15秒内xG（1本あたり）")
    ax = axes[0]
    groups = ["出口候補なし", "出口候補あり"]
    metrics = [("局面中の被シュート率", "seq_shot_pct"),
               ("奪回後15秒\nミドルサード到達率", "reach_middle_15_pct"),
               ("奪回後15秒\n被シュート率", "opp_shot_15_pct")]
    x = np.arange(len(metrics)); w = 0.34
    for j, g in enumerate(groups):
        d = be[g]
        vals = [d[k] for _, k in metrics]
        bars = ax.bar(x + (j - 0.5) * w, vals, width=w,
                      color=[GOLD, TEAL][j], label=f"{g} {d['n']}局面")
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 1.5, f"{v:.1f}%",
                    ha="center", fontsize=9.5)
    ax.set_xticks(x); ax.set_xticklabels([m for m, _ in metrics], fontsize=9.5)
    ax.set_ylim(0, 105); ax.set_ylabel("割合 (%)")
    ax.legend(frameon=False, fontsize=10)
    ax.grid(axis="y", color=GRID, lw=0.7); ax.set_axisbelow(True); clean(ax)
    ax = axes[1]
    by = DATA["opp_crosses"]["by_exit_candidate_side"]
    cats = [("左", "出口候補なし"), ("左", "出口候補あり"),
            ("右", "出口候補なし"), ("右", "出口候補あり")]
    vals, labels = [], []
    for sd, g in cats:
        d = by.get(f"{sd}・{g}", {})
        vals.append(d.get("xg_15_per") or 0)
        labels.append(f"{sd}起点\n{g}\n{d.get('n', 0)}本")
    bars = ax.bar(range(4), vals, color=[GOLD, PALE, STEEL, PALE], width=0.58)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.002, f"{v:.3f}",
                ha="center", fontsize=10, fontweight="bold")
    ax.set_xticks(range(4)); ax.set_xticklabels(labels, fontsize=9.5)
    ax.set_ylabel("15秒内xG / クロス1本")
    ax.grid(axis="y", color=GRID, lw=0.7); ax.set_axisbelow(True); clean(ax)
    footer(fig, "出口候補は幾何条件（ミドルサード以上の選手の有無）で、因果の主張ではない。"
                "押し込まれる局面ほど候補が消える逆向きの関係もあり得る。")
    fig.tight_layout(rect=(0, 0.06, 1, 0.86))
    save(fig, "exit-outcome.png")


# 図6 ベレーザ除外感度と弾道・寄せ層別
def fig6():
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.2))
    header(fig, "図6 感度：ベレーザ2試合の除外と、弾道の層別",
           "被クロス15秒内xG（1本あたり）。母数は各棒に明記")
    ax = axes[0]
    sets = [("全9試合", DATA["opp_crosses"]["by_origin_side"]),
            ("ベレーザ除外\n7試合", DATA["opp_crosses"]["by_origin_side_no_belezza"])]
    x = np.arange(2); w = 0.34
    for j, sd in enumerate(("左", "右")):
        vals = [s[1][sd]["xg_15_per"] for s in sets]
        bars = ax.bar(x + (j - 0.5) * w, vals, width=w, color=[GOLD, STEEL][j],
                      label=f"{sd}起点")
        for b, v, s in zip(bars, vals, sets):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.002,
                    f"{v:.3f}\n({s[1][sd]['n']}本)", ha="center", fontsize=9)
    ax.set_xticks(x); ax.set_xticklabels([s[0] for s in sets], fontsize=10)
    ax.set_ylabel("15秒内xG / 1本"); ax.legend(frameon=False)
    ax.grid(axis="y", color=GRID, lw=0.7); ax.set_axisbelow(True); clean(ax)
    ax = axes[1]
    bh = DATA["opp_crosses"]["by_height_side"]
    cats = [(sd, h) for sd in ("左", "右")
            for h in ("ローボール", "ミドルボール", "ハイボール")]
    vals = [bh.get(f"{sd}・{h}", {}).get("xg_15_per") or 0 for sd, h in cats]
    ns = [bh.get(f"{sd}・{h}", {}).get("n", 0) for sd, h in cats]
    colors = [GOLD] * 3 + [STEEL] * 3
    bars = ax.bar(range(6), vals, color=colors, width=0.6)
    for b, v, n in zip(bars, vals, ns):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.002, f"{v:.3f}\n({n}本)",
                ha="center", fontsize=8.5)
    ax.set_xticks(range(6))
    ax.set_xticklabels([f"{sd}\n{h.replace('ボール','')}" for sd, h in cats], fontsize=9)
    ax.set_ylabel("15秒内xG / 1本")
    ax.grid(axis="y", color=GRID, lw=0.7); ax.set_axisbelow(True); clean(ax)
    footer(fig, "弾道: ロー最高点0.6m未満／ミドル0.6-1.8m／ハイ1.8m超。xG15秒窓は重複計上があり得る。")
    fig.tight_layout(rect=(0, 0.06, 1, 0.86))
    save(fig, "sensitivity.png")


if __name__ == "__main__":
    fig1(); fig2(); fig3(); fig4(); fig5(); fig6()

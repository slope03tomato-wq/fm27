#!/usr/bin/env python3
"""press-and-corner-analysis.json から図6枚を生成。"""
import json, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
for f in ["/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"]:
    font_manager.fontManager.addfont(f)
plt.rcParams["font.family"] = "Noto Sans CJK JP"
plt.rcParams["axes.unicode_minus"] = False

BASE = pathlib.Path(__file__).resolve().parent.parent
OUT = BASE / "press-and-corner-visuals"
R = json.loads((BASE / "press-and-corner-analysis.json").read_text())
A = R["all9"]
NAVY, TEAL, ORANGE, GREY, RED = "#1b3a5c", "#1f9d8a", "#f08c2e", "#9aa5b1", "#d64545"

def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(name)

fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), gridspec_kw={"width_ratios": [1.3, 1]})
for i, team in enumerate(["相手", "ノジマ"]):
    g = A["gk"][team]; left = 0
    for c, col in [("ショート", TEAL), ("ミドル", ORANGE), ("ロング", RED)]:
        axes[0].barh(i, g[c], left=left, color=col)
        axes[0].text(left + g[c] / 2, i, f"{c}\n{g[c]}本 {g[c+'_pct']}%", ha="center",
                     va="center", fontsize=8 if g[c] < 70 else 9, color="white", fontweight="bold")
        left += g[c]
    axes[0].text(left + 4, i, f"母数{g['n']}本", va="center", fontsize=10)
axes[0].set_yticks([0, 1]); axes[0].set_yticklabels(["相手GK配球", "自GK配球"])
axes[0].invert_yaxis(); axes[0].set_xlabel("本数（9試合）")
axes[0].set_title("GK配球の距離構成（母数付き）", fontweight="bold")
for i, team in enumerate(["相手", "ノジマ"]):
    d = A["gk"][team]["ロング_detail"]
    axes[1].barh(i, d["recovery_nojima"], color=TEAL, label="ノジマ回収" if i == 0 else None)
    axes[1].barh(i, d["recovery_opp"], left=d["recovery_nojima"], color=GREY,
                 label="相手回収" if i == 0 else None)
    axes[1].barh(i, d["recovery_unknown"], left=d["recovery_nojima"] + d["recovery_opp"],
                 color="#e3e7ec", label="不明" if i == 0 else None)
    axes[1].text(d["n"] + 2, i, f"ロング{d['n']}本", va="center", fontsize=10)
axes[1].set_yticks([0, 1]); axes[1].set_yticklabels(["相手GKロング", "自GKロング"])
axes[1].invert_yaxis(); axes[1].set_xlabel("本数")
axes[1].set_title("ロング配球の回収先", fontweight="bold")
axes[1].legend(ncol=3, fontsize=9, frameon=False, loc="lower center", bbox_to_anchor=(0.5, -0.28))
save(fig, "gk-distribution.png")

fig, ax = plt.subplots(figsize=(6.2, 7.5))
ax.set_xlim(36, -36); ax.set_ylim(-52, 52)  # lx+=左、攻撃↑では左を画面左へ（2026-12-11訂正）
ax.add_patch(plt.Rectangle((-34, -50.3), 68, 100.6, fill=False, lw=1.5))
ax.axhline(0, color=GREY, lw=1)
for y in (50.3 / 3, -50.3 / 3):
    ax.axhline(y, color=GREY, ls="--", lw=0.8)
for x in (-20.16, -9.16, 9.16, 20.16):
    ax.axvline(x, color=GREY, ls=":", lw=0.8)
ax.add_patch(plt.Rectangle((-20.16, 50.3 - 16.5), 40.32, 16.5, fill=False, lw=1))
ax.add_patch(plt.Rectangle((-20.16, -50.3), 40.32, 16.5, fill=False, lw=1))
pts = [r for r in R["detail"]["gk"] if r["team"] == "相手" and r["dist_class"] == "ロング"]
for rec, col, lab in [("ノジマ", TEAL, "ノジマ回収"), ("相手", RED, "相手回収"), ("不明", GREY, "不明")]:
    v = [r for r in pts if r["recovery"] == rec]
    ax.scatter([r["land_lx"] for r in v], [r["land_ay"] for r in v], s=55, color=col,
               alpha=0.85, edgecolors="white", label=f"{lab} {len(v)}本")
ax.set_xlabel("lx（m、+がノジマ左）"); ax.set_ylabel("ay（m、+がノジマ攻撃方向）")
ax.set_title(f"相手GKロング配球の着地（実座標、{len(pts)}本）\n縦点線=5レーン境界（9.16/20.16m）",
             fontweight="bold")
ax.legend(fontsize=9, frameon=False, loc="lower center", bbox_to_anchor=(0.5, -0.13), ncol=3)
ax.set_aspect("equal")
save(fig, "opp-gk-long-landing.png")

fig, ax = plt.subplots(figsize=(9, 4.4))
labels = ["ミドルサード到達", "ファイナルサード到達", "奪回後15秒シュート本数÷局面数"]
for i, (team, col) in enumerate([("相手", RED), ("ノジマ", NAVY)]):
    b = A["back"][team]
    vals = [100 * b["reached_middle"] / b["n"], 100 * b["reached_final"] / b["n"],
            100 * b["regain_shot15"] / b["n"]]
    ax.barh([y + (i - 0.5) * 0.36 for y in range(3)], vals, height=0.34, color=col,
            label=f"{'相手' if team == '相手' else '自軍'}後方開始局面（母数{b['n']}）")
    for y, v in zip(range(3), vals):
        ax.text(v + 1, y + (i - 0.5) * 0.36, f"{v:.1f}%", va="center", fontsize=10)
ax.set_yticks(range(3)); ax.set_yticklabels(labels); ax.invert_yaxis()
ax.set_xlabel("後方開始局面に対する割合（%）")
ax.set_title("後方開始局面の到達と奪回後のシュート（9試合）", fontweight="bold")
ax.legend(fontsize=9, frameon=False, loc="lower center", bbox_to_anchor=(0.5, -0.24))
save(fig, "back-sequence.png")

fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
lanes = ["中央", "ハーフスペース", "ワイド"]
for ax, key, title, unit in [
        (axes[0], "cross_any_pct", "受領後15秒以内に被クロスがあった割合", "%"),
        (axes[1], "xg_per100", "受領100回あたり被xG（15秒窓）", "xG/100回")]:
    vals = [A["escapes"]["by_lane"][ln][key] or 0 for ln in lanes]
    bars = ax.bar(lanes, vals, color=[GREY, ORANGE, RED])
    for b, v, ln in zip(bars, vals, lanes):
        ax.text(b.get_x() + b.get_width() / 2, v, f"{v}{unit}\n母数{A['escapes']['by_lane'][ln]['n']}",
                ha="center", va="bottom", fontsize=9)
    ax.set_title(title, fontweight="bold", fontsize=11)
    ax.set_ylim(0, max(vals) * 1.35 + 1)
fig.suptitle("相手の受領レーン別、その後15秒（ミドル／自陣サード受領、9試合）", fontweight="bold")
save(fig, "wide-escape.png")

fig, axes = plt.subplots(1, 2, figsize=(10, 4.4))
for ax, team in zip(axes, ["ノジマ", "相手"]):
    c = A["corners"][team]
    kinds = ["all", "direct", "short"]
    names = [f"全{c['all']['n']}本", f"直接{c['direct']['n']}本", f"ショート等{c['short']['n']}本"]
    xgper = [c[k]["xg_per"] or 0 for k in kinds]
    bars = ax.bar(names, xgper, color=[NAVY, TEAL, ORANGE])
    for b, k in zip(bars, kinds):
        ax.text(b.get_x() + b.get_width() / 2, c[k]["xg_per"] or 0,
                f"xG/本 {c[k]['xg_per']}\n15秒シュート{c[k]['shot15']}本\n得点{c[k]['goal15']}",
                ha="center", va="bottom", fontsize=9)
    ax.set_ylim(0, max(xgper + [0.05]) * 1.7)
    ax.set_title(f"{'自軍' if team == 'ノジマ' else '相手'}コーナー（統一定義）", fontweight="bold")
fig.suptitle("コーナー1本あたり15秒以内xG（9試合、窓の重複計上あり）", fontweight="bold")
save(fig, "corner-funnel.png")

fig, axes = plt.subplots(1, 2, figsize=(10, 5.2), sharex=True, sharey=True)
for ax, team in zip(axes, ["ノジマ", "相手"]):
    ax.set_xlim(36, -36); ax.set_ylim(8, 54)  # 同上
    ax.add_patch(plt.Rectangle((-34, 50.3 - 33), 68, 33, fill=False, lw=1.2))
    ax.add_patch(plt.Rectangle((-20.16, 50.3 - 16.5), 40.32, 16.5, fill=False, lw=1.2))
    for x in (-20.16, -9.16, 9.16, 20.16):
        ax.axvline(x, color=GREY, ls=":", lw=0.8)
    v = [r for r in R["detail"]["corners"] if r["team"] == team]
    for kind, col in [("直接", NAVY), ("ショート等", ORANGE)]:
        w = [r for r in v if r["kind"] == kind]
        ax.scatter([r["land_lx"] for r in w], [r["land_ay"] for r in w], s=50, color=col,
                   alpha=0.85, edgecolors="white", label=f"{kind} {len(w)}本")
    ax.set_title(f"{'自軍' if team == 'ノジマ' else '相手'}コーナー着地（攻撃側基準）", fontweight="bold")
    ax.legend(fontsize=9, frameon=False)
    ax.set_xlabel("lx（m）")
axes[0].set_ylabel("ay（m、ゴールライン50.3）")
save(fig, "corner-landing.png")
print("done")

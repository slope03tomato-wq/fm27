#!/usr/bin/env python3
"""T-07 図3・図4: エリア到達の入口別内訳・到達率・進入パターン・進入選手と、
最初のエリア進入点のピッチ図。入力 t07-box-entry-by-lane-2026-12-10.json"""
import json, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Arc
plt.rcParams["font.family"] = "Noto Sans CJK JP"
plt.rcParams["axes.unicode_minus"] = False

BASE = pathlib.Path(__file__).resolve().parent
d = json.loads((BASE / "t07-box-entry-by-lane-2026-12-10.json").read_text())
VIS = BASE / "unresolved-reports-2026-12-10/visuals"
NAVY, STEEL, GOLD, RED, GREEN = "#0B2535", "#8597B2", "#C49363", "#D64541", "#3E7C59"
LANES5 = ["左ワイド", "左ハーフスペース", "中央", "右ハーフスペース", "右ワイド"]
SHORT = ["左\nワイド", "左ハーフ\nスペース", "中央", "右ハーフ\nスペース", "右\nワイド"]
COL5 = [STEEL, GOLD, NAVY, GOLD, STEEL]

fig, axes = plt.subplots(2, 2, figsize=(12, 8.6))
fig.suptitle("崩しの入口別に見るペナルティエリア到達（9試合）\n"
             "分母：ファイナルサードへ入った646局面／うちエリア到達387局面",
             fontsize=14, fontweight="bold", color=NAVY)

ax = axes[0][0]
ft = [d["by_lane5"][l]["ft_phases"] for l in LANES5]
bx = [d["by_lane5"][l]["box_phases"] for l in LANES5]
ax.bar(SHORT, ft, color="#D9DEE6", label="入口の局面数")
ax.bar(SHORT, bx, color=COL5, label="うちエリア到達")
for i, l in enumerate(LANES5):
    a = d["by_lane5"][l]
    ax.text(i, ft[i] + 5, f'{bx[i]}/{ft[i]}\n到達率{a["box_rate_pct"]}%',
            ha="center", fontsize=9, fontweight="bold")
ax.set_ylim(0, max(ft) * 1.25); ax.set_ylabel("局面数")
ax.set_title("① 本数は大外が多いが、到達率は大差ない", fontsize=11, fontweight="bold")
ax.legend(fontsize=8, frameon=False, loc="upper center", bbox_to_anchor=(.5, -.14), ncol=2); ax.spines[["top", "right"]].set_visible(False)

ax = axes[0][1]
x = range(5); w = 0.38
v1 = [d["by_lane5"][l]["xg_per_ft"] for l in LANES5]
v2 = [d["by_lane5"][l]["xg_per_box"] for l in LANES5]
ax.bar([i - w/2 for i in x], v1, w, color=STEEL, label="入口1局面あたりxG")
ax.bar([i + w/2 for i in x], v2, w, color=NAVY, label="エリア到達1局面あたりxG")
for i in x:
    ax.text(i - w/2, v1[i] + .0015, f"{v1[i]:.3f}", ha="center", fontsize=8)
    ax.text(i + w/2, v2[i] + .0015, f"{v2[i]:.3f}", ha="center", fontsize=8, fontweight="bold")
ax.set_xticks(list(x)); ax.set_xticklabels(SHORT, fontsize=9)
ax.set_ylim(0, max(v2) * 1.22); ax.set_ylabel("xG／局面")
ax.set_title("② 価値は中央が最大、次が右ハーフスペース", fontsize=11, fontweight="bold")
ax.legend(fontsize=8, frameon=False); ax.spines[["top", "right"]].set_visible(False)

ax = axes[1][0]
lanes = ["中央", "ハーフスペース", "ワイド"]
methods = [("パス", NAVY), ("クロス", GOLD), ("コーナーキック", "#E4C9A8"),
            ("運び・その他", GREEN), ("シュートの弾道", RED)]
left = [0, 0, 0]
for mm, c in methods:
    vals = [d["by_lane"][l]["methods"][mm]["pct"] for l in lanes]
    ax.barh([f'{l}\n({d["by_lane"][l]["box_phases"]}局面)' for l in lanes],
            vals, left=left, color=c, label=mm)
    for i, v in enumerate(vals):
        if v >= 8:
            ax.text(left[i] + v/2, i, f"{v:.0f}%", ha="center", va="center",
                    color="white", fontsize=9, fontweight="bold")
    left = [a + b for a, b in zip(left, vals)]
ax.invert_yaxis(); ax.set_xlim(0, 100); ax.set_xlabel("最初のエリア進入の仕方（%）")
ax.set_title("③ 内側の入口ほどパス、大外ほどクロス", fontsize=11, fontweight="bold")
ax.legend(fontsize=8, frameon=False, ncol=3, loc="lower center", bbox_to_anchor=(.5, -.42))
ax.spines[["top", "right"]].set_visible(False)

ax = axes[1][1]
ps = [p for p in d["players"] if p["player"] not in
      ("受け手なし（未完了等）", "シュート（選手進入なし）")][:8][::-1]
names = [p["player"].split()[-1] for p in ps]
for ln, c in [("中央", NAVY), ("ハーフスペース", GOLD), ("ワイド", STEEL)]:
    vals = [p["by_lane"][ln] for p in ps]
    starts = [sum(p["by_lane"][k] for k in ("中央", "ハーフスペース", "ワイド")
                  if ("中央", "ハーフスペース", "ワイド").index(k) <
                  ("中央", "ハーフスペース", "ワイド").index(ln)) for p in ps]
    ax.barh(names, vals, left=starts, color=c, label=f"{ln}入口")
for i, p in enumerate(ps):
    ax.text(p["n"] + .6, i, str(p["n"]), va="center", fontsize=9, fontweight="bold")
ax.set_xlim(0, max(p["n"] for p in ps) * 1.18)
ax.set_xlabel("受け手・保持者としてエリアへ入った局面数")
ax.set_title("④ 進入した選手（上位8人）", fontsize=11, fontweight="bold")
ax.text(0, -2.0, "※387局面中181局面は受け手なしの供給（未完了クロス等）、10局面はシュート弾道",
        fontsize=8.5, color=RED)
ax.legend(fontsize=8, frameon=False, ncol=3, loc="lower center", bbox_to_anchor=(.5, -.42))
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout(rect=[0, .02, 1, .93])
fig.savefig(VIS / "U-07-fig3.png", dpi=180, bbox_inches="tight")
plt.close(fig)

# 図4 ピッチ図（攻撃方向は上、左がノジマの左）
fig, ax = plt.subplots(figsize=(8.5, 5.4))
ax.set_facecolor("#EAF0E9")
ax.add_patch(Rectangle((-34, 0), 68, 24, fill=False, lw=1.5, color=NAVY))
ax.add_patch(Rectangle((-20.16, 0), 40.32, 16.5, fill=False, lw=2, color=NAVY))
ax.add_patch(Rectangle((-9.16, 0), 18.32, 5.5, fill=False, lw=1.2, color=NAVY))
for x in (-20.16, -9.16, 9.16, 20.16):
    ax.plot([x, x], [0, 24], color=STEEL, lw=1, ls="--", alpha=.7)
ax.add_patch(Rectangle((-3.66, -1.2), 7.32, 1.2, fill=False, lw=2, color=NAVY))
for ln, c in [("ワイド", STEEL), ("ハーフスペース", GOLD), ("中央", NAVY)]:
    pts = [p for p in d["entry_points"] if p["lane"] == ln]
    # blx>0 が左なので、左を画面左に置くため符号を反転
    ax.scatter([-p["blx"] for p in pts], [p["depth_from_goalline"] for p in pts],
               s=26, c=c, alpha=.72, edgecolors="white", linewidths=.4,
               label=f'{ln}入口（{len(pts)}局面）')
ax.text(-14.6, 18.5, "左ポケット", ha="center", fontsize=10, color=NAVY)
ax.text(0, 18.5, "中央", ha="center", fontsize=10, color=NAVY)
ax.text(14.6, 18.5, "右ポケット", ha="center", fontsize=10, color=NAVY)
ax.set_xlim(-35, 35); ax.set_ylim(25, -3)  # ゴールを下、攻撃方向を下向きにしないため反転表示
ax.set_xticks([]); ax.set_ylabel("ゴールラインからの距離（m）")
ax.set_title("最初のエリア進入点（点1つ＝1局面、全387局面）\n"
             "分母：ファイナルサード到達646局面のうちエリア到達387局面／色＝崩しの入口レーン",
             fontsize=12, fontweight="bold", color=NAVY)
ax.legend(fontsize=9, frameon=True, loc="lower center", bbox_to_anchor=(.5, -.14), ncol=3)
ax.spines[["top", "right", "bottom"]].set_visible(False)
fig.tight_layout()
fig.savefig(VIS / "U-07-fig4.png", dpi=180, bbox_inches="tight")
print("saved fig3 fig4")

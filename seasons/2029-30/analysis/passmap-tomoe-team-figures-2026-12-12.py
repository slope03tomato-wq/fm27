#!/usr/bin/env python3
"""パスマップ図5点（passmap-tomoe-team-2026-12-12.json から生成）。
座標はノジマ基準: 横軸 lx（+が左、右ワイドは負側）、縦軸 ay（+が相手ゴール方向）。
ピッチ図は攻撃方向を上にして描く。左右はノジマ基準で、右ワイドが画面右に
来るよう lx を反転して表示する（FORMAT第9節18項: 図の左右明記）。"""
import collections, json, math, pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

BASE = pathlib.Path(__file__).resolve().parent
D = json.loads((BASE / "passmap-tomoe-team-2026-12-12.json").read_text())
plt.rcParams["font.family"] = "Noto Sans CJK JP"
NAVY, STEEL, GOLD, RED = "#0B2535", "#8597B2", "#C49363", "#D64541"
DIR_COLOR = {"前": GOLD, "横": STEEL, "後ろ": NAVY}
SHORT = {"Yua Sasai": "Sasai", "Namie Shimabukuro": "Shimabukuro",
         "Patrícia Barreiros": "Barreiros", "Mayu Otake": "Otake",
         "Aki Kiryu": "Kiryu", "Momo Nakao": "Nakao",
         "Daria Sokołowska": "Sokolowska", "Yuna Hazekawa": "Hazekawa",
         "Yurara Hamada": "Hamada", "Emma Viklund": "Viklund",
         "Shuka Kitahara": "Kitahara", "Riko Tsutsui": "Tsutsui",
         "Uruha Iwasaki": "Iwasaki", "Nonoka Nagao": "Nagao",
         "Sakurako Ohashi": "Ohashi", "Miho Kamogawa": "Kamogawa",
         "Momoka Ikeda": "Ikeda", "Moe Tomoe": "Tomoe",
         "不明（未同定）": "不明"}


def short(n):
    return SHORT.get(n, n)


# ---------- fig1: Tomoe 受け手別 完了パス（方向積み上げ） ----------
br = {r: v for r, v in D["tomoe"]["by_receiver"].items() if v["completed"] >= 4}
order = sorted(br, key=lambda r: br[r]["completed"])
fig, ax = plt.subplots(figsize=(8.6, 4.6))
for i, r in enumerate(order):
    left = 0
    for d in ("前", "横", "後ろ"):
        n = br[r]["dir_completed"].get(d, 0)
        if n:
            ax.barh(i, n, left=left, color=DIR_COLOR[d], label=d if i == 0 else None)
            left += n
    ax.text(left + 2, i, str(br[r]["completed"]), va="center", fontsize=10)
ax.set_yticks(range(len(order)), [short(r) for r in order], fontsize=10)
ax.set_xlabel("Tomoeの完了パス（本）　試行315本・完了267本（84.8%）")
ax.set_title("図1 Tomoeは誰にパスを出したか（受け手別・方向別、完了パスのみ）",
             loc="left", fontsize=12, color=NAVY)
ax.legend(title="方向（前進量±2m）", ncols=3, loc="lower right")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout(); fig.savefig(BASE / "passmap-tomoe-team-2026-12-12-fig1.png", dpi=180)
plt.close(fig)

# ---------- fig2: Tomoe ピッチ矢印図（受け手別の平均始点→平均終点） ----------
det = D["tomoe"]["detail"]
by_r = collections.defaultdict(list)
for p in det:
    by_r[p["receiver"]].append(p)
fig, ax = plt.subplots(figsize=(7.2, 8.6))
ax.add_patch(Rectangle((-34, -52.5), 68, 105, fill=False, lw=1.6, ec=NAVY))
ax.add_patch(Rectangle((-20.16, 35.85), 40.32, 16.65, fill=False, lw=1, ec=STEEL))
ax.add_patch(Rectangle((-20.16, -52.5), 40.32, 16.65, fill=False, lw=1, ec=STEEL))
ax.axhline(0, color=STEEL, lw=1)
for r, ps in sorted(by_r.items(), key=lambda kv: -len(kv[1])):
    if len(ps) < 5:
        continue
    sx = -sum(p["lx"] for p in ps) / len(ps); sy = sum(p["ay"] for p in ps) / len(ps)
    ex = -sum(p["elx"] for p in ps) / len(ps); ey = sum(p["eay"] for p in ps) / len(ps)
    fwd = sum(1 for p in ps if p["direction"] == "前") / len(ps)
    col = GOLD if fwd >= 0.4 else NAVY if fwd <= 0.2 else STEEL
    ax.add_patch(FancyArrowPatch((sx, sy), (ex, ey), arrowstyle="-|>",
                                 mutation_scale=13, lw=1 + len(ps) / 22, color=col,
                                 alpha=0.85, shrinkA=0, shrinkB=0))
    ax.annotate(f"{short(r)} {len(ps)}", (ex, ey), fontsize=9.5, color=NAVY,
                xytext=(4, 4), textcoords="offset points")
ax.set_xlim(-36, 36); ax.set_ylim(-55, 55); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("図2 Tomoeの完了パスの矢印図（受け手別の平均の始点→終点、太さ=本数）\n"
             "攻撃方向は上。画面の右がノジマの右ワイド（Tomoeの主戦場）",
             fontsize=11.5, color=NAVY)
fig.tight_layout(); fig.savefig(BASE / "passmap-tomoe-team-2026-12-12-fig2.png", dpi=180)
plt.close(fig)

# ---------- fig3: チーム全体 ネットワーク図 ----------
players = [p for p in D["team"]["players"] if p["completed"] >= 50]
names = [p["name"] for p in players]
avg = D["team"]["avg_start"]
mat = {}
for k, n in D["team"]["matrix"].items():
    s, r = k.split("→")
    mat[(s, r)] = n
fig, ax = plt.subplots(figsize=(8.8, 9.6))
ax.add_patch(Rectangle((-34, -52.5), 68, 105, fill=False, lw=1.4, ec=NAVY))
ax.axhline(0, color=STEEL, lw=0.8)
pos = {}
for p in players:
    a = avg[p["name"]]
    x = -(a["lx"] or 0); y = a["ay"] or 0
    pos[p["name"]] = (x, y)
for (s, r), n in mat.items():
    if s in pos and r in pos and n >= 40 and s != r:
        (x1, y1), (x2, y2) = pos[s], pos[r]
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                                     mutation_scale=10, lw=n / 38, color=STEEL,
                                     alpha=0.55, shrinkA=6, shrinkB=6,
                                     connectionstyle="arc3,rad=0.12"))
for nm, (x, y) in pos.items():
    ax.scatter([x], [y], s=170, color=NAVY, zorder=5)
    ax.annotate(short(nm), (x, y), fontsize=9.5, color=NAVY, ha="center",
                xytext=(0, 9), textcoords="offset points", zorder=6,
                fontweight="bold")
ax.set_xlim(-37, 37); ax.set_ylim(-56, 56); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("図3 チーム全体のパスネットワーク（完了50本以上の選手、矢印は40本以上）\n"
             "位置=その選手の完了パスの始点の中央値。攻撃方向は上、画面右がノジマの右",
             fontsize=11.5, color=NAVY)
fig.tight_layout(); fig.savefig(BASE / "passmap-tomoe-team-2026-12-12-fig3.png", dpi=180)
plt.close(fig)

# ---------- fig4: マトリクス（出し手×受け手） ----------
top = [p["name"] for p in D["team"]["players"][:12]]
import numpy as np
M = np.array([[mat.get((s, r), 0) for r in top] for s in top], dtype=float)
fig, ax = plt.subplots(figsize=(9.2, 7.6))
im = ax.imshow(M, cmap="Blues")
ax.set_xticks(range(len(top)), [short(n) for n in top], rotation=40, ha="left", fontsize=9)
ax.set_yticks(range(len(top)), [short(n) for n in top], fontsize=9)
for i in range(len(top)):
    for j in range(len(top)):
        if M[i, j] >= 20:
            ax.text(j, i, int(M[i, j]), ha="center", va="center", fontsize=8.5,
                    color="white" if M[i, j] > 70 else NAVY)
ax.set_xlabel("受け手"); ax.set_ylabel("出し手")
ax.set_title("図4 パスマトリクス（完了パス、上位12人同士）", loc="left",
             fontsize=12, color=NAVY)
fig.colorbar(im, ax=ax, shrink=0.85, label="完了パス（本）")
fig.tight_layout(); fig.savefig(BASE / "passmap-tomoe-team-2026-12-12-fig4.png", dpi=180)
plt.close(fig)

# ---------- fig5: Tomoe 下流（受け手別 到達・シュート接続） ----------
rows = [(r, v) for r, v in br.items() if v["downstream"]["n"] >= 8]
rows.sort(key=lambda kv: kv[1]["downstream"]["reached_ft"]["pct"])
fig, axes = plt.subplots(1, 2, figsize=(9.4, 4.4), sharey=True)
for ax, key, ttl in ((axes[0], "reached_ft", "15秒内にファイナルサード到達"),
                     (axes[1], "shot", "15秒内にシュート接続")):
    vals = [v["downstream"][key]["pct"] for _, v in rows]
    ax.barh(range(len(rows)), vals, color=STEEL if key == "reached_ft" else GOLD)
    for i, (r, v) in enumerate(rows):
        ax.text(vals[i] + 1.5, i, f"{vals[i]}%（{v['downstream'][key]['k']}/{v['downstream']['n']}）",
                va="center", fontsize=8.5)
    ax.set_xlim(0, 118); ax.set_title(ttl, fontsize=10.5, color=NAVY)
    ax.spines[["top", "right"]].set_visible(False)
axes[0].set_yticks(range(len(rows)), [short(r) for r, _ in rows], fontsize=10)
fig.suptitle("図5 Tomoeの完了パスの下流（受け手別、15秒窓・保持交代で打ち切り）",
             fontsize=12, color=NAVY, x=0.02, ha="left")
fig.tight_layout(rect=(0, 0, 1, 0.92))
fig.savefig(BASE / "passmap-tomoe-team-2026-12-12-fig5.png", dpi=180)
plt.close(fig)
print("figures done")

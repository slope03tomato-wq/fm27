#!/usr/bin/env python3
"""Q-1262 図: 奪取直後の1本目の方向（ピッチ図）。
数値は f05-q1262-split-2026-12-20.json の主範囲（ay<=0）の方向別・生値。
左=発見標本9試合（主範囲581局面）、右=新規3試合（主範囲187局面）。
矢印の起点は主範囲の代表点として中央線手前25mに置く模式図で、
個々の局面の実位置ではない。攻撃方向は上。
"""
import json, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyArrowPatch, Rectangle, Circle

BASE = pathlib.Path(__file__).resolve().parent
font_manager.fontManager.addfont("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
plt.rcParams["font.family"] = "Noto Sans CJK JP"

NAVY = "#0B2535"; GOLD = "#C49363"; STEEL = "#8597B2"
COL = {"後ろ": "#8597B2", "横": "#C49363", "前": "#B03A2E"}

d = json.loads((BASE / "f05-q1262-split-2026-12-20.json").read_text(encoding="utf-8"))
panels = [("発見標本 9試合（主範囲581局面）", d["discovery_main"]["全体"]["by_dir"]),
          ("新規3試合（主範囲187局面）", d["new3_main"]["全体"]["by_dir"])]

fig, axes = plt.subplots(1, 2, figsize=(11.5, 6.4))
for ax, (title, by_dir) in zip(axes, panels):
    # ピッチ（縦向き、攻撃は上）。x=レーン方向(-34..34), y=縦方向(-52.5..52.5)
    ax.add_patch(Rectangle((-34, -52.5), 68, 105, fill=False, ec=NAVY, lw=1.6))
    ax.plot([-34, 34], [0, 0], color=NAVY, lw=1.2)
    ax.add_patch(Circle((0, 0), 9.15, fill=False, ec=NAVY, lw=1.0))
    ax.add_patch(Rectangle((-20.16, 36), 40.32, 16.5, fill=False, ec=NAVY, lw=1.0))
    ax.add_patch(Rectangle((-20.16, -52.5), 40.32, 16.5, fill=False, ec=NAVY, lw=1.0))
    ax.annotate("攻撃方向", xy=(0, 54.5), ha="center", fontsize=10, color=NAVY)
    ox, oy = 0, -25  # 奪取点（模式）
    ax.plot([ox], [oy], marker="o", ms=9, color=NAVY)
    ax.annotate("奪った位置\n（中央線より手前）", xy=(ox - 3, oy - 1), fontsize=9,
                color=NAVY, ha="right", va="center")
    arrows = {"前": (0, 26), "横": (24, 0), "後ろ": (0, -16)}
    labels = {"前": (3, 30), "横": (8, 9), "後ろ": (3, -22)}
    for dirn in ("後ろ", "横", "前"):
        dx, dy = arrows[dirn]
        v = by_dir[dirn]
        ax.add_patch(FancyArrowPatch((ox, oy), (ox + dx, oy + dy),
                                     arrowstyle="-|>", mutation_scale=26,
                                     color=COL[dirn], lw=3.2))
        lx, ly = labels[dirn]
        ax.annotate(f"{dirn}へ  {v['n']}局面\nパス成功率 {v['pass_success_pct']}%\n"
                    f"30秒以内シュート率 {v['shot_seg_pct']}%",
                    xy=(ox + lx, oy + ly), fontsize=10.5, color=COL[dirn],
                    fontweight="bold", va="center")
    ax.set_title(title, fontsize=12.5, color=NAVY, fontweight="bold")
    ax.set_xlim(-40, 40); ax.set_ylim(-64, 58)
    ax.set_aspect("equal"); ax.axis("off")

fig.suptitle("奪った直後の1本目：方向ごとの「つながる率」と「30秒以内のシュート率」（生の値）",
             fontsize=13.5, color=NAVY, fontweight="bold", y=0.98)
fig.tight_layout(rect=[0, 0, 1, 0.94])
out = BASE / "unresolved-reports-2026-12-10" / "visuals" / "U-05-fig-direction-2026-12-20.png"
fig.savefig(out, dpi=150, facecolor="white")
print(out)

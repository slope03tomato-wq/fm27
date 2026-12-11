#!/usr/bin/env python3
"""Q-009 データストック3件の図（明細JSONから描く。数字はJSONと同版）。"""
import json, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = pathlib.Path(__file__).resolve().parent
for fnt in font_manager.findSystemFonts():
    if "Noto" in fnt and "CJK" in fnt:
        font_manager.fontManager.addfont(fnt)
plt.rcParams["font.family"] = ["Noto Sans CJK JP", "Noto Serif CJK JP", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

bins = json.loads((BASE / "minute-bins-canonical-2026-12-11.json").read_text(encoding="utf-8"))["rows"]
t09 = json.loads((BASE / "t09-gk-long-s16-2026-12-11.json").read_text(encoding="utf-8"))["rows"]
fig, axes = plt.subplots(1, 3, figsize=(15, 4.6))

ax = axes[0]
groups = [("両名出場", [r for r in bins if r["hazekawa_on"] and r["sasai_on"]]),
          ("Hazekawa不在\nSasai出場", [r for r in bins if not r["hazekawa_on"] and r["sasai_on"]]),
          ("Kiryu出場", [r for r in bins if r["kiryu_on"]]),
          ("Sasai不在", [r for r in bins if not r["sasai_on"]])]
for i, (lab, rs) in enumerate(groups):
    ax.bar(i - .2, len(rs), .4, color="#2e6f8e", label="区間数" if i == 0 else None)
    ax.bar(i + .2, sum(r["actual_minutes_frame_dt"] for r in rs), .4, color="#c0504d",
           label="実長（フレーム積算）" if i == 0 else None)
    ax.text(i - .2, len(rs) + 12, str(len(rs)), ha="center", fontsize=9)
    ax.text(i + .2, sum(r["actual_minutes_frame_dt"] for r in rs) + 12,
            f'{sum(r["actual_minutes_frame_dt"] for r in rs):.0f}', ha="center", fontsize=9)
ax.set_xticks(range(len(groups)), [g[0] for g in groups], fontsize=9)
ax.legend(fontsize=8, frameon=False); ax.set_ylim(0, 780)
ax.set_title("1分単位区間856行: 区間数と実長は別系統\n（45〜48分の26区間は約2分ぶん）", fontsize=11, loc="left")

ax = axes[1]
for lab, rs, col, mk in (
        ("ワイド完了25本", [r for r in t09 if r["land_lane"] == "ワイド" and r["completed"]], "#c0504d", "o"),
        ("ワイド未完了23本", [r for r in t09 if r["land_lane"] == "ワイド" and not r["completed"]], "#e0a458", "s"),
        ("中央53本", [r for r in t09 if r["land_lane"] == "中央"], "#2e6f8e", "^"),
        ("ハーフスペース30本", [r for r in t09 if r["land_lane"] == "ハーフスペース"], "#999999", "x")):
    ax.scatter([r["s16_fwd_m"] for r in rs], [r["s16_lat_m"] for r in rs],
               c=col, marker=mk, s=34, alpha=.85, label=lab)
ax.set_xlabel("前進成分（m、相手の攻撃方向）"); ax.set_ylabel("横成分（m）")
ax.legend(fontsize=8, frameon=False)
ax.set_title("T-09 相手GK 30m超131本（第9節16）\n距離でなく宛先で割れる", fontsize=11, loc="left")

ax = axes[2]
labs = ["専用行明細あり", "表・集計のみ"]
ax.barh([1, 0], [11, 6], height=.38, color="#bbbbbb", label="今夜の前")
ax.barh([1 - .42, 0 - .42], [14, 3], height=.38, color="#2e6f8e", label="今夜の後")
for y, v in ((1, 11), (0, 6), (.58, 14), (-.42, 3)):
    ax.text(v + .3, y, str(v), va="center", fontsize=11)
ax.set_yticks([.79, -.21], labs); ax.set_xlim(0, 17); ax.legend(fontsize=8, frameon=False)
ax.set_title("未解決17件の保管状態\n（残る3件=F-14表のみ・T-21・F-22母数待ち）", fontsize=11, loc="left")
for ax in axes:
    ax.spines[["top", "right"]].set_visible(False); ax.grid(alpha=.15)
fig.tight_layout()
fig.savefig(BASE / "data-stock-q009-2026-12-11.png", dpi=170)
print("done")

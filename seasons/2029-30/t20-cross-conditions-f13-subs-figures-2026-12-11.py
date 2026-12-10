#!/usr/bin/env python3
"""T-20仮説D（クロスが通る条件）図6とF-13仮説C（交代の時計）図3。
数値は t20-cross-conditions-f13-subs-2026-12-11.json のみから描く。"""
import json, pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = pathlib.Path(__file__).resolve().parent
VIS = BASE / "unresolved-reports-2026-12-10" / "visuals"
D = json.loads((BASE / "t20-cross-conditions-f13-subs-2026-12-11.json").read_text(encoding="utf-8"))
for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
    if pathlib.Path(p).exists():
        font_manager.fontManager.addfont(p)
        plt.rcParams["font.family"] = "Noto Sans CJK JP"; break
NAVY, TEAL, RUST, GREY, GOLD = "#1f3557", "#1b8a7a", "#c1553b", "#8a8f98", "#c49363"


def finish(fig, axes, name):
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=.18)
    fig.tight_layout(rect=(0, 0, 1, .93))
    fig.savefig(VIS / name, dpi=170)
    plt.close(fig)
    print(name)


# ---------------------------------------------------------------- T-20 図6
T = D["T-20D"]
fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.6))
fig.suptitle("T-20 仮説D クロスが通る条件（オープンプレー全174本、通った31本＝17.8%）",
             fontsize=13, color=NAVY, weight="bold")

ax = axes[0]
conds = [
    ("着地点に味方のほうが近い（蹴った時点）", "着地点に味方が近い"),
    ("折り返し向き（着地が蹴った場所より手前）", "折り返し向き"),
    ("保持15秒以内（速い攻撃）", "速い攻撃（保持15秒以内）"),
    ("リード時", "リード時"),
    ("ローボール（最高点0.6m未満）", "ローボール"),
    ("深い位置から（16.5m以内）", "深い位置から"),
    ("エリア内に走って前向きの味方がいる", "エリア内に走って前向き"),
    ("エリア内の味方3人以上", "エリア内の味方3人以上"),
    ("出し手がフリー（最寄り相手3m以上）", "出し手がフリー"),
    ("候補が前向き（45度以内）", "候補が前向き"),
]
ys = range(len(conds))[::-1]
for y, (key, lab) in zip(ys, conds):
    v = T["conditions_all"][key]
    ax.barh(y + .19, v["yes"]["completed_pct"], height=.36, color=TEAL)
    ax.barh(y - .19, v["no"]["completed_pct"], height=.36, color=GREY)
    ax.text(v["yes"]["completed_pct"] + .6, y + .19,
            f"{v['yes']['completed']}/{v['yes']['n']}", va="center", fontsize=8.5)
    ax.text(v["no"]["completed_pct"] + .6, y - .19,
            f"{v['no']['completed']}/{v['no']['n']}", va="center", fontsize=8.5, color="#555555")
ax.set_yticks(list(ys)); ax.set_yticklabels([c[1] for c in conds], fontsize=9.5)
ax.axvline(17.8, color=RUST, ls="--", lw=1.2)
ax.set_xlabel("通った割合（%）　緑＝条件あり／灰＝なし／破線＝全体17.8%", fontsize=9)
ax.set_title("分けた条件は上4つだけ", fontsize=11)
ax.set_xlim(0, 44)

ax = axes[1]
items = [("ワイド\nから", T["by_kick_lane"]["ワイド"], NAVY),
         ("ポケット\nから", T["by_kick_lane"]["ハーフスペース"], GOLD),
         ("ポケット・\n速い攻撃", T["combos"]["ポケットから・速い攻撃"], TEAL),
         ("ポケット・\n遅い保持", T["combos"]["ポケットから・遅い保持"], GREY),
         ("近さも折り\n返しもなし", T["combos"]["どちらでもない"], RUST),
         ("速い＋\n味方が近い", T["combos"]["速い攻撃（保持15秒以内）＋味方が近い"], TEAL)]
for i, (lab, v, c) in enumerate(items):
    ax.bar(i, v["completed_pct"], color=c)
    ax.text(i, v["completed_pct"] + 1, f"{v['completed']}/{v['n']}\n{v['completed_pct']}%",
            ha="center", fontsize=9)
ax.set_xticks(range(len(items))); ax.set_xticklabels([i[0] for i in items], fontsize=8.8)
ax.axhline(17.8, color=RUST, ls="--", lw=1.2)
ax.set_ylabel("通った割合（%）"); ax.set_ylim(0, 58)
ax.set_title("レーンは分けず、組み合わせだけが離れる", fontsize=11)

ax = axes[2]
rows = T["rows"]
for done, c, lab, z in ((False, GREY, "通らなかった143本", 2), (True, RUST, "通った31本", 3)):
    r = [x for x in rows if x["completed"] == done]
    ax.scatter([x["land_margin_m"] for x in r], [x["seq_sec"] or 0 for x in r],
               s=34, color=c, alpha=.75 if done else .5, label=lab, zorder=z,
               edgecolors="white", linewidths=.4)
ax.axvline(0, color=NAVY, lw=1.2); ax.axhline(15, color=NAVY, ls=":", lw=1.2)
ax.set_xlabel("蹴った時点の着地点への近さの差（m、右ほど味方が近い）", fontsize=9)
ax.set_ylabel("保持開始からの秒数")
ax.set_ylim(0, 70); ax.legend(fontsize=9, frameon=False)
ax.set_title("1本ずつ：右下（近く・速い）に寄るが重なりは大きい", fontsize=11)
finish(fig, axes, "T-20-fig6.png")

# ---------------------------------------------------------------- F-13 図3
F = D["F-13C"]
fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.6))
fig.suptitle("F-13 仮説C 交代の時計と被シュート（相手保持942局面、セットプレー除外）",
             fontsize=13, color=NAVY, weight="bold")

ax = axes[0]
for y, (key, lab, c) in enumerate((("opp", "相手の交代", RUST), ("nojima", "ノジマの交代", NAVY))):
    times = [t for t in F["sub_times"][key] if t >= 45]
    ax.scatter(times, [y] * len(times), s=70, color=c, marker="|", linewidths=2.2)
    ax.text(46, y + .22, f"{lab} {len(times)}回（45分以降）", fontsize=10, color=c)
shots = sorted(r["minute"] for r in F["rows"] if r["shot"] and r["minute"] >= 45)
ax.scatter(shots, [2] * len(shots), s=55, color=TEAL, marker="D", edgecolors="white", linewidths=.5)
ax.text(46, 2.22, "被シュート局面（45分以降）", fontsize=10, color=TEAL)
ax.axvspan(70.6, 84.3, color=GOLD, alpha=.18)
ax.text(77.5, -.62, "相手の交代が\n1回もない区間", ha="center", fontsize=9, color="#7a5a33")
ax.set_xlim(45, 96); ax.set_ylim(-1.0, 2.7); ax.set_yticks([])
ax.set_xlabel("試合時間（分、9試合を重ねた）")
ax.set_title("山は相手の交代の空白に立つ", fontsize=11)

ax = axes[1]
bands = [(k, v) for k, v in F["five_minute_bands"].items() if int(k.split("-")[0]) >= 55]
for i, (lab, v) in enumerate(bands):
    c = RUST if lab in ("75-80分", "80-85分") else NAVY if int(lab.split("-")[0]) < 75 else GREY
    ax.bar(i, v["rate_pct"], color=c)
    ax.text(i, v["rate_pct"] + .35, f"{v['shot_seqs']}/{v['n']}", ha="center", fontsize=8.8)
ax.set_xticks(range(len(bands)))
ax.set_xticklabels([b[0].replace("分", "") for b in bands], fontsize=9.5)
ax.set_xlabel("局面開始の時間帯（分）"); ax.set_ylabel("被シュート局面率（%）")
ax.set_ylim(0, 17)
ax.set_title("5分刻み：75〜80分が山の芯", fontsize=11)

ax = axes[2]
order = ["交代から5分以内", "5〜10分", "10〜20分", "20分超"]
labels = ["5分以内", "5〜10分", "10〜20分", "20分超"]
for j, (src, lab, c) in enumerate(((F["since_opp_sub_60plus"], "相手の交代から", RUST),
                                   (F["since_own_sub_60plus"], "自軍の交代から", NAVY))):
    vals = [src.get(k, {}) for k in order]
    ax.bar([i + (j - .5) * .38 for i in range(4)],
           [v.get("rate_pct") or 0 for v in vals], width=.38, color=c, label=lab)
    for i, v in enumerate(vals):
        if v.get("n"):
            ax.text(i + (j - .5) * .38, (v["rate_pct"] or 0) + .3,
                    f"{v['shot_seqs']}/{v['n']}", ha="center", fontsize=8.5)
ax.set_xticks(range(4)); ax.set_xticklabels(labels, fontsize=9.5)
ax.set_ylabel("被シュート局面率（%、60分以降321局面）")
ax.set_ylim(0, 15); ax.legend(fontsize=9, frameon=False)
ax.set_title("交代直後は静かで、時間が経つほど増える", fontsize=11)
finish(fig, axes, "U-13-fig3.png")

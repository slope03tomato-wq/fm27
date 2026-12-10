#!/usr/bin/env python3
"""T-20 図1〜図3: エリアへどのように入れたか（5W1H）とxG。
入力 t20-box-entry-method-2026-12-10.json
図1 核心（入口レーン対進入方法）／図2 5W1Hの6面／図3 軸ごとの説明力
分母は各図題に明記する。xG/局面＝その分類の局面1回あたりの平均xG。
"""
import json, pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch

plt.rcParams["font.family"] = "Noto Sans CJK JP"
plt.rcParams["axes.unicode_minus"] = False
BASE = pathlib.Path(__file__).resolve().parent
d = json.loads((BASE / "t20-box-entry-method-2026-12-10.json").read_text(encoding="utf-8"))
VIS = BASE / "unresolved-reports-2026-12-10/visuals"
VIS.mkdir(exist_ok=True)
NAVY, STEEL, GOLD, RED, GREEN, LIGHT = "#0B2535", "#8597B2", "#C49363", "#D64541", "#3E7C59", "#D9DEE6"
N = d["denominator"]["box_entries"]
NE = d["denominator"]["entrant_rows"]
AX = d["axes"]


def clean(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#E6E9EE", lw=.8)
    ax.set_axisbelow(True)


def bars(ax, table, order, colors=None, title="", ylabel="xG／局面", rot=0, fmt="{:.3f}"):
    cats = [c for c in order if c in table] + [c for c in table if c not in order]
    vals = [table[c]["xg_per"] or 0 for c in cats]
    cols = colors or [NAVY] * len(cats)
    cols = (cols + [STEEL] * len(cats))[:len(cats)]
    ax.bar(range(len(cats)), vals, color=cols, width=.68)
    top = max(vals) if vals else 1
    for i, c in enumerate(cats):
        v = table[c]
        ax.text(i, vals[i] + top * .03, fmt.format(vals[i]) + f'\nn={v["n"]}',
                ha="center", fontsize=8.5, fontweight="bold", color=NAVY)
    ax.set_xticks(range(len(cats)))
    SHORT = {"手前側の線から": "手前側の\n線から", "側面の線から": "側面の\n線から",
             "手前側の線と側面の角から": "角から", "局面開始時すでにエリア内": "開始時\nすでに中",
             "ゴールから6m以内": "6m以内", "ゴールから6〜11m": "6〜11m",
             "ゴールから11〜16.5m": "11〜16.5m", "エリア外で受けた": "エリア外",
             "ファイナルサードで奪って進入": "前で奪って",
             "後方・中盤から15秒以内に進入（速い攻撃）": "15秒以内\n（速い攻撃）",
             "後方・中盤から15秒超かけて進入（保持）": "15秒超\n（保持）",
             "こぼれ・その他": "こぼれ・\nその他"}
    ax.set_xticklabels([SHORT.get(c, c.replace("（", "\n（")) for c in cats], fontsize=8.5, rotation=rot,
                       ha="center")
    ax.set_ylim(0, top * 1.30 + .002)
    ax.set_ylabel(ylabel, fontsize=9)
    ax.set_title(title, fontsize=11, fontweight="bold", color=NAVY, loc="left")
    clean(ax)
    return cats


# ---------------------------------------------------------------- 図1 核心
def agg_records(rs):
    n = len(rs)
    return dict(n=n, xg_per=round(sum(r["xg"] for r in rs) / n, 4) if n else 0)


def heat(ax, rows, cols, cell, title):
    mat = np.array([[cell(a, b)["xg_per"] or 0 for b in cols] for a in rows], float)
    im = ax.imshow(mat, cmap="YlGnBu", vmin=0, vmax=max(.08, mat.max()))
    ax.set_xticks(range(len(cols))); ax.set_xticklabels(cols, fontsize=9)
    ax.set_yticks(range(len(rows))); ax.set_yticklabels(rows, fontsize=9.5)
    for i, a in enumerate(rows):
        for j, b in enumerate(cols):
            v = cell(a, b)
            ax.text(j, i, f'{v["xg_per"]:.3f}\nn={v["n"]}' if v["n"] else "—",
                    ha="center", va="center", fontsize=9, fontweight="bold",
                    color="white" if mat[i, j] > mat.max() * .62 else NAVY)
    ax.set_title(title, fontsize=11, fontweight="bold", color=NAVY, loc="left")
    return im


R = d["records"]
fig, axes = plt.subplots(2, 3, figsize=(15, 8.8))
fig.suptitle("T-20 エリアへ「どのように入れたか」は、入口レーンよりxGを分けるか\n"
             f"分母：オープンプレーでエリアへ入った{N}局面（9試合、弾道を除く、局面の最初の進入）／"
             f"xG合計{d['denominator']['xg_total']}。粗い方法は入口と同程度、大きく分けたのはどの線を越えたか",
             fontsize=13, fontweight="bold", color=NAVY)
bars(axes[0][0], AX["崩しの入口レーン（3レーン）"]["table"],
     ["中央", "ハーフスペース", "ワイド"], [NAVY, GOLD, STEEL],
     "① 崩しの入口レーン（説明できる割合1.0%）")
bars(axes[0][1], AX["何で入れたか（選択時点）"]["table"],
     ["パス", "クロス", "運び", "こぼれ・その他", "スローイン"],
     [NAVY, GOLD, GREEN, STEEL, LIGHT],
     "② What：何で入れたか（1.3%）")
bars(axes[0][2], AX["どの線を越えたか"]["table"],
     ["手前側の線から", "側面の線から", "手前側の線と側面の角から", "局面開始時すでにエリア内"],
     [RED, STEEL, GOLD, LIGHT],
     "③ Where：どの線を越えたか（5.5%）")
detail = {}
for label, pred in (
        ("パス\n受け手あり", lambda r: r["what_choice"] == "パス" and r["has_receiver"]),
        ("パス\n受け手なし", lambda r: r["what_choice"] == "パス" and not r["has_receiver"]),
        ("クロス\n受け手あり", lambda r: r["what_choice"] == "クロス" and r["has_receiver"]),
        ("クロス\n受け手なし", lambda r: r["what_choice"] == "クロス" and not r["has_receiver"]),
        ("運び", lambda r: r["what_choice"] == "運び"),
        ("こぼれ・\nその他", lambda r: r["what_choice"] in ("こぼれ・その他", "スローイン"))):
    detail[label] = agg_records([r for r in R if pred(r)])
bars(axes[1][0], detail, list(detail), [NAVY, LIGHT, GOLD, LIGHT, GREEN, STEEL],
     "④ 受け手の有無まで分けると（結果込み）")
lanes = ["中央", "ハーフスペース", "ワイド"]
heat(axes[1][1], lanes, ["パス", "クロス", "運び", "こぼれ・その他"],
     lambda a, b: agg_records([r for r in R if r["lane"] == a and r["what_choice"] == b]),
     "⑤ 入口×方法（互いの差は消えない）")
im = heat(axes[1][2], lanes, ["手前側の線から", "側面の線から"],
          lambda a, b: agg_records([r for r in R if r["lane"] == a and r["entry_edge"] == b]),
          "⑥ 入口×線（手前側では入口差が消える）")
fig.colorbar(im, ax=axes[1][2], shrink=.85, label="xG／局面")
fig.tight_layout(rect=[0, 0, 1, .92])
fig.savefig(VIS / "T-20-fig1.png", dpi=170)
plt.close(fig)

# ---------------------------------------------------------------- 図2 5W1H
fig, axes = plt.subplots(2, 3, figsize=(14, 8.6))
fig.suptitle("T-20 エリア進入の5W1Hと、その先のxG\n"
             f"分母：エリアへ入った{N}局面。HowとWho（進入者）は進入者がいた{NE}局面だけ"
             "（受け手なしの供給・こぼれには進入者がいない）",
             fontsize=13.5, fontweight="bold", color=NAVY)
who = {r["player"]: r for r in d["who"]["entrant"][:7]}
bars(axes[0][0], who, list(who), [NAVY, GOLD, GREEN, STEEL, NAVY, GOLD, GREEN],
     "Who：誰が入ったか（上位7人）", rot=15)
bars(axes[0][1], AX["何で入れたか（選択時点）"]["table"],
     ["パス", "クロス", "運び", "こぼれ・その他", "スローイン"],
     [NAVY, GOLD, GREEN, STEEL, LIGHT], "What：何で入れたか")
bars(axes[0][2], AX["受けた場所の深さ"]["table"],
     ["ゴールから6m以内", "ゴールから6〜11m", "ゴールから11〜16.5m", "エリア外で受けた"],
     [RED, NAVY, STEEL, LIGHT], "Where：受けた場所の深さ（結果寄り）")
bars(axes[1][0], AX["トランジション寄りか保持か"]["table"],
     ["ファイナルサードで奪って進入", "後方・中盤から15秒以内に進入（速い攻撃）",
      "後方・中盤から15秒超かけて進入（保持）"],
     [RED, GOLD, NAVY], "When：速い攻撃か、保持して崩したか")
bars(axes[1][1], AX["エリア内の相手人数"]["table"],
     ["相手3人以下", "相手4〜5人", "相手6人以上"], [GREEN, GOLD, RED],
     "Why：進入した瞬間のエリア内の相手（GK除く）")
ax = axes[1][2]
sp = AX["進入者の速度（進入瞬間）"]["table"]
fc = AX["進入者の身体の向き（進入瞬間）"]["table"]
sp_cats = [c for c in ("静止〜歩き（2.0m/s未満）", "ジョグ〜走り（2.0〜4.5m/s）",
                       "高速で走行（4.5m/s超）") if c in sp]
fc_cats = [c for c in ("前向き（45度以内）", "横向き（45〜135度）", "後ろ向き（135度超）") if c in fc]
cats = [("速度", c, sp[c]) for c in sp_cats] + [("向き", c, fc[c]) for c in fc_cats]
vals = [v["xg_per"] or 0 for _, _, v in cats]
ax.bar(range(len(cats)), vals,
       color=[GREEN if g == "速度" else NAVY for g, _, _ in cats], width=.68)
top = max(vals) if vals else 1
for i, (g, c, v) in enumerate(cats):
    ax.text(i, vals[i] + top * .03, f'{vals[i]:.3f}\nn={v["n"]}', ha="center",
            fontsize=8.5, fontweight="bold", color=NAVY)
ax.set_xticks(range(len(cats)))
ax.set_xticklabels([c.split("（")[0] + "\n（" + c.split("（")[1] if "（" in c else c
                    for _, c, _ in cats], fontsize=8)
ax.set_ylim(0, top * 1.30 + .002); ax.set_ylabel("xG／局面", fontsize=9)
ax.axvline(len(sp_cats) - .5, color=STEEL, lw=1, ls="--")
ax.set_title("How：走って入ったか／ゴールへ前向きか", fontsize=11,
             fontweight="bold", color=NAVY, loc="left")
ax.legend(handles=[Patch(color=GREEN, label="進入者の速度"),
                   Patch(color=NAVY, label="身体の向き（ゴール中央に対して）")],
          fontsize=8, frameon=False, loc="upper left")
clean(ax)
fig.tight_layout(rect=[0, 0, 1, .92])
fig.savefig(VIS / "T-20-fig2.png", dpi=170)
plt.close(fig)

# ---------------------------------------------------------------- 図3 説明力
WCOL = {"比較対象": RED, "What": NAVY, "Where": GOLD, "When": STEEL,
        "Why": "#7A5C8E", "Who": "#8A5A2B", "How": GREEN}
fig, axes = plt.subplots(1, 2, figsize=(14, 8.4),
                         gridspec_kw={"width_ratios": [1.25, 1]})
fig.suptitle("T-20 どの軸がxGを分ける力が強いか（分類ごとの平均の違いが、xGのばらつきに占める割合）\n"
             "斜線＝進入の後の結果を含む軸（受け手の有無・経路・受けた場所）で、選べる方法とは同じ土俵でない",
             fontsize=12.5, fontweight="bold", color=NAVY)
for ax, pop, title in ((axes[0], "全進入", f"全{N}局面"),
                       (axes[1], "進入者あり", f"進入者がいた{NE}局面だけ")):
    items = [(k, v) for k, v in AX.items() if v["population"] == pop]
    items.sort(key=lambda kv: kv[1]["xg_variance_explained_pct"])
    y = range(len(items))
    ax.barh(list(y), [v["xg_variance_explained_pct"] for _, v in items],
            color=[WCOL[v["w"]] for _, v in items], height=.68,
            hatch=["///" if v["includes_outcome"] else "" for _, v in items],
            edgecolor="white")
    ax.set_yticks(list(y))
    ax.set_yticklabels([f'[{v["w"]}] {k}（{v["categories"]}分類）' for k, v in items],
                       fontsize=8.5)
    for i, (k, v) in enumerate(items):
        ax.text(v["xg_variance_explained_pct"] + .4, i,
                f'{v["xg_variance_explained_pct"]}%  p={v["permutation_p"]}',
                va="center", fontsize=8.5, fontweight="bold", color=NAVY)
    ax.set_xlim(0, max(v["xg_variance_explained_pct"] for _, v in items) * 1.38 + 2)
    ax.set_xlabel("xGのばらつきのうち、その軸で説明できる割合（%）", fontsize=9)
    ax.set_title(title, fontsize=11.5, fontweight="bold", color=NAVY, loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", color="#E6E9EE", lw=.8); ax.set_axisbelow(True)
fig.tight_layout(rect=[0, 0, 1, .91])
fig.savefig(VIS / "T-20-fig3.png", dpi=170)
plt.close(fig)
print("saved", [str(VIS / f"T-20-fig{i}.png") for i in (1, 2, 3)])

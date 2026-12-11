#!/usr/bin/env python3
"""winger-brake-sb-acceleration-analysis.json から図を作る。再実行: python3 make_visuals.py"""
import json, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle

HERE = pathlib.Path(__file__).resolve().parent
D = json.loads((HERE.parent / "winger-brake-sb-acceleration-analysis.json")
               .read_text(encoding="utf-8"))
for f in font_manager.findSystemFonts():
    if "NotoSansCJK" in f:
        font_manager.fontManager.addfont(f)
plt.rcParams.update({"font.family": "Noto Sans CJK JP", "font.size": 11,
                     "axes.titlesize": 13, "figure.facecolor": "#faf8f4",
                     "axes.facecolor": "#faf8f4", "savefig.facecolor": "#faf8f4"})
NAVY, TEAL, GOLD, RED, GREY = "#0B2535", "#1B7A6E", "#C49363", "#B23A48", "#8597B2"


def save(fig, name):
    fig.tight_layout()
    fig.savefig(HERE / name, dpi=160)
    plt.close(fig)
    print(name)


# 図1 漏斗
fig, ax = plt.subplots(figsize=(9, 4.6))
stages = ["SB完了パス", "SB→ワイド選手", "ワイド受領\n(SBから)", "次が後ろ向き", "次が前向き", "次がクロス"]
r, l = D["funnel"]["right"], D["funnel"]["left"]
rv = [r["sb_completed_n"], r["sb_to_w_n"], r["w_wide_reception_n"],
      r["w_wide_next_action"]["後ろ向きパス"], r["w_wide_next_action"]["前向きパス"],
      r["w_wide_next_action"]["クロス"]]
lv = [l["sb_completed_n"], l["sb_to_w_n"], l["w_wide_reception_n"],
      l["w_wide_next_action"]["後ろ向きパス"], l["w_wide_next_action"]["前向きパス"],
      l["w_wide_next_action"]["クロス"]]
x = range(len(stages))
ax.bar([i - .2 for i in x], rv, .4, color=TEAL, label="右 Shimabukuro→Tomoe")
ax.bar([i + .2 for i in x], lv, .4, color=GOLD, label="左 Kitahara→Viklund（対照）")
for i, (a, b) in enumerate(zip(rv, lv)):
    ax.text(i - .2, a + 8, a, ha="center", fontsize=10)
    ax.text(i + .2, b + 8, b, ha="center", fontsize=10)
ax.set_xticks(list(x)); ax.set_xticklabels(stages)
ax.set_ylabel("本数／回数（9試合）"); ax.set_title("図1 漏斗：SBからワイド受領、その次行動まで")
ax.legend(frameon=False); ax.spines[["top", "right"]].set_visible(False)
save(fig, "funnel.png")

# 図2 次行動の内訳
fig, ax = plt.subplots(figsize=(9, 4.4))
groups = [("Tomoe右ワイド\nn=331", D["wide_reception"]["tomoe_right_wide"]),
          ("Viklund左ワイド\nn=191", D["wide_reception"]["viklund_left_wide"]),
          ("Hamada右ワイド\nn=68", D["wide_reception"]["hamada_right_wide"])]
cats = [("後ろ向きパス", RED), ("横向きパス", GOLD), ("前向きパス", TEAL),
        ("クロス", NAVY), ("シュート", "#5B8C5A")]
for i, (lab, g) in enumerate(groups):
    left = 0
    for cat, col in cats:
        v = 100 * g["next_action"].get(cat, 0) / g["n"]
        ax.barh(i, v, left=left, color=col, label=cat if i == 0 else None)
        if v > 6:
            ax.text(left + v / 2, i, f"{v:.1f}%", ha="center", va="center",
                    color="white", fontsize=9)
        left += v
    rest = 100 - left
    ax.barh(i, rest, left=left, color=GREY,
            label="次行動なし（喪失／保持継続）" if i == 0 else None)
    ax.text(left + rest / 2, i, f"{rest:.1f}%", ha="center", va="center",
            color="white", fontsize=9)
ax.set_yticks(range(len(groups))); ax.set_yticklabels([g[0] for g in groups])
ax.invert_yaxis(); ax.set_xlim(0, 100); ax.set_xlabel("ワイド受領に対する割合（%）")
ax.set_title("図2 ワイド受領後の次行動（9試合）")
ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(.5, -.18))
ax.spines[["top", "right"]].set_visible(False)
save(fig, "next-action.png")

# 図3 戻した後の展開
fig, axes = plt.subplots(1, 2, figsize=(10, 4.6), sharey=True)
labels = ["ファイナルサード\n中央／HS到達", "左HS／左ワイド到達",
          "右ワイド再到達", "シュートあり"]
keys = ["final_central_hs_pct", "left_pct", "right_wide_again_pct", "shot_pct"]
series = [("Tomoe戻し n=122", D["returns"]["tomoe_right_wide"]["all_return"]["after15"], TEAL),
          ("Viklund戻し n=83", D["returns"]["viklund_left_wide"]["all_return"]["after15"], GOLD),
          ("Hamada戻し n=25", D["returns"]["hamada_right_wide"]["all_return"]["after15"], GREY)]
for lab, s, col in series:
    axes[0].barh([i + (series.index((lab, s, col)) - 1) * .25 for i in range(4)],
                 [s[k] for k in keys], .25, color=col, label=lab)
axes[0].set_yticks(range(4)); axes[0].set_yticklabels(labels); axes[0].invert_yaxis()
axes[0].set_xlabel("戻し完了後15秒以内の割合（%）")
axes[0].set_title("戻した後の展開（全9試合）"); axes[0].legend(frameon=False, fontsize=9)
sens = D["sensitivity"]["tomoe_right_wide"]
for lab, key, col in [("ベレーザ除外7試合 n=92", "excluding_beleza7", TEAL),
                      ("ベレーザ2試合 n=30", "beleza_only2", RED)]:
    s = sens[key]["after_return15"]
    axes[1].barh([i + (-.18 if col == TEAL else .18) for i in range(4)],
                 [s[k] for k in keys], .36, color=col, label=lab)
    for i, k in enumerate(keys):
        axes[1].text(s[k] + 1, i + (-.18 if col == TEAL else .18),
                     f"{s[k]}%", va="center", fontsize=9)
axes[1].set_xlabel("Tomoe戻し完了後15秒以内の割合（%）")
axes[1].set_title("Tomoe戻し：ベレーザ感度"); axes[1].legend(frameon=False, fontsize=9)
for ax in axes:
    ax.spines[["top", "right"]].set_visible(False); ax.set_xlim(0, 70)
fig.suptitle("図3 戻しは作り直しの起点か（時間窓は集中場所の指標）", fontsize=13)
save(fig, "after-return.png")

# 図4 Sasai可用性と層別
fig, axes = plt.subplots(1, 2, figsize=(10, 4.6), sharey=True)
inner = D["inner_and_sb_support"]["tomoe_right_wide"]
for ax, title, pairs in [
    (axes[0], "Sasaiが受けられる位置か（受領時）",
     [("受けられる\nn=70", inner["inner_available"], TEAL),
      ("受けられない\nn=261", inner["inner_not_available"], RED)]),
    (axes[1], "受領サード",
     [("ファイナル\nn=149", D["tomoe_strata"]["by_third"]["ファイナルサード"]["reception"], NAVY),
      ("ミドル\nn=161", D["tomoe_strata"]["by_third"]["ミドルサード"]["reception"], GOLD)])]:
    cats4 = [("前向き", "next_forward_pct"), ("後ろ向き", "next_back_pct"),
             ("横向き", "next_lateral_pct"), ("クロス", "next_cross_pct")]
    for j, (lab, g, col) in enumerate(pairs):
        vals = [g[k] for _, k in cats4]
        ax.barh([i + (j - .5) * .36 for i in range(4)], vals, .36, color=col, label=lab)
        for i, v in enumerate(vals):
            ax.text(v + .7, i + (j - .5) * .36, f"{v}%", va="center", fontsize=9)
    ax.set_yticks(range(4)); ax.set_yticklabels([c[0] for c in cats4])
    ax.invert_yaxis(); ax.set_title(title); ax.legend(frameon=False, fontsize=9)
    ax.set_xlim(0, 58); ax.spines[["top", "right"]].set_visible(False)
    ax.set_xlabel("Tomoe右ワイド受領に対する次行動の割合（%）")
fig.suptitle("図4 Tomoeの次行動は条件で変わる（9試合、n=331）", fontsize=13)
save(fig, "strata.png")

# 図5 SB加速
fig, ax = plt.subplots(figsize=(9, 4.8))
sh, ki = D["sb"]["shimabukuro"], D["sb"]["kitahara"]
metrics = [("パス前進量\n中央値(m)", sh["gain_median_m"], ki["gain_median_m"]),
           ("プログレッシブ\n割合(%)", sh["progressive_pct"], ki["progressive_pct"]),
           ("後ろ向きパス\n割合(%)", sh["back_pass_pct"], ki["back_pass_pct"]),
           ("受領後の次が\n前向き(%)", sh["reception_carry"]["next_forward_pct"],
            ki["reception_carry"]["next_forward_pct"])]
x = range(len(metrics))
ax.bar([i - .2 for i in x], [m[1] for m in metrics], .4, color=TEAL,
       label="Shimabukuro（右SB、完了424本）")
ax.bar([i + .2 for i in x], [m[2] for m in metrics], .4, color=GOLD,
       label="Kitahara（左、完了399本）")
for i, m in enumerate(metrics):
    ax.text(i - .2, m[1] + 1, m[1], ha="center")
    ax.text(i + .2, m[2] + 1, m[2], ha="center")
ax.set_xticks(list(x)); ax.set_xticklabels([m[0] for m in metrics])
ax.set_title("図5 SBの前進の生み方（9試合、単位は指標ごと）")
ax.legend(frameon=False); ax.spines[["top", "right"]].set_visible(False)
save(fig, "sb-acceleration.png")

# 図6 ピッチ模式図（右サイドの形）
fig, ax = plt.subplots(figsize=(9, 5.2))
ax.add_patch(Rectangle((-34, -20), 68, 55, facecolor="#dce8dd", edgecolor=NAVY))
for lx, lab in [(-20.16, "右ワイド境界"), (-9.16, ""), (9.16, ""), (20.16, "左ワイド境界")]:
    ax.axvline(lx, color=GREY, ls="--", lw=1)
ax.axhline(16.77, color=GREY, ls="--", lw=1)
ax.text(-33, 18, "ファイナルサード", fontsize=9, color=GREY, ha="right")
ax.text(-33, -18, "ミドルサード", fontsize=9, color=GREY, ha="right")
# 模式配置: Tomoe右ワイド、Sasaiは約1m後方・内側、Shimabukuroは約13m後方
pts = [(-26, 10, "Tomoe\n右ワイド受領331回", TEAL),
       (-14, 9, "Sasai\nTomoeより中央値-1.0m\n最寄り相手2.92m", NAVY),
       (-25, -3, "Shimabukuro\nTomoeより中央値-12.9m\n前方にいるのは1.7%", GOLD)]
offsets = [(-90, 14), (-150, 10), (-170, -4)]
for (x0, y0, lab, col), off in zip(pts, offsets):
    ax.scatter([x0], [y0], s=260, color=col, zorder=3, edgecolor="white")
    ax.annotate(lab, (x0, y0), xytext=off, textcoords="offset points", fontsize=10)
ax.annotate("", xy=(-26, 8), xytext=(-25, -1),
            arrowprops=dict(arrowstyle="->", color=TEAL, lw=2))
ax.annotate("", xy=(-25, 1), xytext=(-26, 8),
            arrowprops=dict(arrowstyle="->", color=RED, lw=2, ls="--"))
ax.text(-33.5, 4.5, "SB→Tomoe 157本\n戻し→SB 51回", fontsize=9, color=NAVY, ha="right")
ax.set_xlim(34, -34); ax.set_ylim(-20, 35); ax.set_aspect("equal")  # lx+=左、攻撃↑では右サイドを画面右へ（2026-12-11訂正）
ax.set_xlabel("横位置 lx（m、左が正）"); ax.set_ylabel("縦位置 ay（m、相手ゴール方向が正）")
ax.set_title("図6 右サイドの形（模式図、実座標の1場面ではない）")
save(fig, "pitch-right.png")

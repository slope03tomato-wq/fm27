#!/usr/bin/env python3
"""T-20: ワイド内のパスから内側移行に至った29回と至らなかった51回の境目
（2026-12-11、ユーザー承認のB案=未解決のまま次を測る。決定C維持、設定試行なし）。

母数は t20-209-nontransition-2026-12-11.json の records（390起点、xGは
シュート単位帰属、セットプレー除外区間方式、弾道を除いた到達。FORMAT.md
第9節の物差しで抽出済み）をそのまま使い、新規抽出はしない。
  主対照: 前向き受け手あり273起点のうち、最初の供給がワイド内のパスで
    移行した29回 対 分類4「最初はワイド内のパスでその後も移行しなかった」51回。
  正直な補足: 最初の供給がワイド内のパスで移行しなかったのは実は58回で、
    差の7回は後で内側へのパスを試みて失敗したため分類1に入っている。
    58回版も併記する（分類の作り方で結論が動かないかの感度）。
境目は「2本目に何を選んだか」（定義上の同義反復に近い）と、その手前の
状態（起点の条件・1本目のワイド内パスの向きと着地・受け手記録・時間）を
分けて出す。移行には局面が生き残ることが必要なため、供給の本数や継続
時間の差は生存の偏りを含むことを明記する。しきい値の区切りは記述用で、
事前に固定した境界ではない。
出力: t20-wide-pass-boundary-2026-12-11.json / .png
"""
import collections, json, pathlib, statistics as st

BASE = pathlib.Path(__file__).resolve().parent
HALFL = 50.325  # 9試合共通（nightly-gates JSON の halfL）
R = json.loads((BASE / "t20-209-nontransition-2026-12-11.json").read_text(encoding="utf-8"))["records"]
fwd = [r for r in R if r["fwd_n"] > 0]
wide1 = lambda r: bool(r["first_action"] and r["first_action"]["kind"] == "パス"
                       and r["first_action"]["end_lane"] == "ワイド")
IN = [r for r in fwd if wide1(r) and r["inward"]]
CAT4 = [r for r in fwd if r["category"] and r["category"].startswith("4")]
FAIL7 = [r for r in fwd if wide1(r) and not r["inward"] and r not in CAT4]
assert (len(R), len(fwd), len(IN), len(CAT4), len(FAIL7)) == (390, 273, 29, 51, 7), \
    (len(R), len(fwd), len(IN), len(CAT4), len(FAIL7))


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), 2) if xs else None


def pct(k, n):
    return round(100 * k / n, 1) if n else None


def gain(r):  # 1本目の縦の変化（+ = ゴールへ近づいた）
    a = r["first_action"]; return round(a["end_ay"] - a["from_ay"], 2)


def end_depth(r):
    return round(HALFL - r["first_action"]["end_ay"], 2)


def second(r):
    acts = r["actions_pre_transition"] if r["inward"] else r["actions"]
    # 移行側は移行までの供給列、非移行側は決着までの供給列（既存明細の定義）
    return acts[1] if len(acts) > 1 else None


def second_class(r):
    a = second(r)
    if a is None:
        return "2本目の供給なし（運び・喪失・決着）"
    if a["kind"] == "クロス":
        return "クロス"
    if a["end_in_box"]:
        return "エリアへのパス"
    return "ワイド内のパス" if a["end_lane"] == "ワイド" else "内側へのパス"


def agg(G):
    n = len(G)
    hard = lambda r: (r["origin_depth_m"] <= 16.5 or all(x["depth_diff_m"] < 0 for x in r["fwd_receivers"])
                      or r["def_line_height_m"] <= 16.5)
    return dict(
        n=n, xg_per=round(sum(r["xg"] for r in G) / n, 4) if n else None,
        xg_total=round(sum(r["xg"] for r in G), 3), shots=sum(r["shots"] for r in G),
        goals=sum(r["goals"] for r in G), box=sum(r["box_reached"] for r in G),
        box_pct=pct(sum(r["box_reached"] for r in G), n),
        side=dict(collections.Counter(r["origin_side"] for r in G)),
        origin_depth_med=med([r["origin_depth_m"] for r in G]),
        deep_origin=sum(r["origin_depth_m"] <= 16.5 for r in G),
        all_receivers_behind=sum(all(x["depth_diff_m"] < 0 for x in r["fwd_receivers"]) for r in G),
        line_in_box=sum(r["def_line_height_m"] <= 16.5 for r in G),
        line_med=med([r["def_line_height_m"] for r in G]),
        hard_any=sum(hard(r) for r in G),
        carrier_pressure_3m=sum(r["carrier_nearest_opp_m"] < 3 for r in G),
        carrier_nearest_med=med([r["carrier_nearest_opp_m"] for r in G]),
        fwd_n_med=med([r["fwd_n"] for r in G]),
        best_dist_med=med([(r["best"] or {}).get("dist_m") for r in G]),
        usable_at_origin=sum(r["usable_any"] for r in G),
        ever_usable=sum(r["opportunity"]["ever_usable"] for r in G),
        first_sec_med=med([r["first_action"]["seconds"] for r in G]),
        first_backward=sum(r["first_action"]["backward"] for r in G),
        first_receiver_recorded=sum(r["first_action"]["receiver_recorded"] for r in G),
        first_gain_med=med([gain(r) for r in G]),
        first_gain_le0=sum(gain(r) <= 0 for r in G),
        first_gain_0_5=sum(0 < gain(r) <= 5 for r in G),
        first_gain_gt5=sum(gain(r) > 5 for r in G),
        end_depth_med=med([end_depth(r) for r in G]),
        end_deep_16_5=sum(end_depth(r) <= 16.5 for r in G),
        end_16_5_25=sum(16.5 < end_depth(r) <= 25 for r in G),
        end_gt25=sum(end_depth(r) > 25 for r in G),
        from_lx_abs_med=med([abs(r["first_action"]["from_lx"]) for r in G]),
        second_class=dict(collections.Counter(second_class(r) for r in G)),
        second_sec_med=med([(second(r) or {}).get("seconds") for r in G]),
        second_from_depth_med=med([HALFL - second(r)["from_ay"] for r in G if second(r)]),
        second_from_lx_abs_med=med([abs(second(r)["from_lx"]) for r in G if second(r)]),
        actions_to_resolution_med=med([len(r["actions_pre_transition"] if r["inward"] else r["actions"]) for r in G]),
        seconds_to_transition_med=med([r["seconds_to_transition"] for r in G]),
        seconds_to_resolution_med=med([r["seconds_to_resolution"] for r in G]),
        setpiece_won=sum(bool(r["setpiece_won"]) for r in G),
        carriers=dict(collections.Counter(r["carrier"] for r in G).most_common()),
        by_match=dict(collections.Counter(r["date"] for r in G)),
    )


def rate_table(pool, keyfn):
    out = {}
    for k in sorted({keyfn(r) for r in pool}, key=str):
        G = [r for r in pool if keyfn(r) == k]
        out[str(k)] = dict(n=len(G), inward=sum(r["inward"] for r in G),
                           inward_pct=pct(sum(r["inward"] for r in G), len(G)),
                           xg_per=round(sum(r["xg"] for r in G) / len(G), 4),
                           box_pct=pct(sum(r["box_reached"] for r in G), len(G)))
    return out


pool80 = IN + CAT4
pool87 = IN + CAT4 + FAIL7
out = dict(
    title="T-20 ワイド内のパスから移行に至った29回と至らなかった51回の境目（2026-12-11）",
    denominators=dict(records=len(R), fwd=len(fwd), inward29=len(IN), cat4_51=len(CAT4),
                      later_failed7=len(FAIL7), wide_first_total=len(pool87)),
    inward29=agg(IN), cat4_51=agg(CAT4), later_failed7=agg(FAIL7),
    noninward58=agg(CAT4 + FAIL7),
    rates_80=dict(
        by_first_gain=rate_table(pool80, lambda r: "戻した・横（縦の変化0m以下）" if gain(r) <= 0
                                 else "少し前へ（0〜5m）" if gain(r) <= 5 else "大きく前へ（5m超）"),
        by_end_depth=rate_table(pool80, lambda r: "着地が深い（ゴールから16.5m以内）" if end_depth(r) <= 16.5
                                else "着地16.5〜25m" if end_depth(r) <= 25 else "着地が浅い（25m超）"),
        by_receiver=rate_table(pool80, lambda r: "受け手記録あり" if r["first_action"]["receiver_recorded"] else "受け手記録なし"),
        by_origin_depth=rate_table(pool80, lambda r: "起点16.5m以内" if r["origin_depth_m"] <= 16.5
                                   else "起点16.5〜25m" if r["origin_depth_m"] <= 25 else "起点25m超"),
        by_side=rate_table(pool80, lambda r: r["origin_side"]),
    ),
    rates_87=dict(
        by_first_gain=rate_table(pool87, lambda r: "戻した・横（縦の変化0m以下）" if gain(r) <= 0
                                 else "少し前へ（0〜5m）" if gain(r) <= 5 else "大きく前へ（5m超）"),
        by_end_depth=rate_table(pool87, lambda r: "着地が深い（ゴールから16.5m以内）" if end_depth(r) <= 16.5
                                else "着地16.5〜25m" if end_depth(r) <= 25 else "着地が浅い（25m超）"),
    ),
    # 価値の対照: 最初の供給別の既存数字と並べるため、移行の速さでも切る
    inward29_by_speed=dict(
        within5=agg([r for r in IN if (r["seconds_to_transition"] or 99) <= 5]) if any((r["seconds_to_transition"] or 99) <= 5 for r in IN) else dict(n=0),
        over5=agg([r for r in IN if (r["seconds_to_transition"] or 99) > 5]) if any((r["seconds_to_transition"] or 99) > 5 for r in IN) else dict(n=0)),
    records=[dict(seq_id=r["seq_id"], date=r["date"], side=r["origin_side"], inward=r["inward"],
                  group="移行29" if r in IN else "分類4の51" if r in CAT4 else "後で試行失敗7",
                  origin_depth_m=r["origin_depth_m"], first_gain_m=gain(r),
                  first_end_depth_m=end_depth(r), first_sec=r["first_action"]["seconds"],
                  receiver_recorded=r["first_action"]["receiver_recorded"],
                  second=second_class(r), seconds_to_transition=r["seconds_to_transition"],
                  xg=r["xg"], shots=r["shots"], box=r["box_reached"], carrier=r["carrier"])
             for r in pool87],
)
(BASE / "t20-wide-pass-boundary-2026-12-11.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: v for k, v in out.items() if k != "records"}, ensure_ascii=False, indent=1))

# ---------------------------------------------------------------- 図
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
    if pathlib.Path(p).exists():
        font_manager.fontManager.addfont(p); plt.rcParams["font.family"] = "Noto Sans CJK JP"; break
NAVY, TEAL, RUST, GREY = "#1f3557", "#1b8a7a", "#c1553b", "#8a8f98"
fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
fig.suptitle("T-20 ワイド内のパスの境目：移行29回 対 分類4の51回（前向き受け手あり273起点のうち80回）",
             fontsize=12, color=NAVY, weight="bold")
ax = axes[0]
for G, c, lab, y in ((IN, TEAL, "移行29回", 1), (CAT4, RUST, "至らなかった51回", 0)):
    ax.scatter([gain(r) for r in G], [y + (i % 7 - 3) * 0.045 for i in range(len(G))],
               s=42, color=c, alpha=.75, label=lab, edgecolors="white", linewidths=.5)
ax.axvline(0, color=NAVY, lw=1.2); ax.set_yticks([0, 1]); ax.set_yticklabels(["51回", "29回"])
ax.set_xlabel("1本目のワイド内パスの縦の変化（m、+がゴール方向）"); ax.set_title("前に進めた1本目ほど移行しない", fontsize=10.5)
ax = axes[1]
tabs = [("戻した・横\n(0m以下)", out["rates_80"]["by_first_gain"].get("戻した・横（縦の変化0m以下）")),
        ("少し前へ\n(0〜5m)", out["rates_80"]["by_first_gain"].get("少し前へ（0〜5m）")),
        ("大きく前へ\n(5m超)", out["rates_80"]["by_first_gain"].get("大きく前へ（5m超）"))]
tabs = [(a, b) for a, b in tabs if b]
ax.bar([a for a, _ in tabs], [b["inward_pct"] for _, b in tabs], color=[TEAL, NAVY, RUST][:len(tabs)])
for i, (_, b) in enumerate(tabs):
    ax.text(i, b["inward_pct"] + 1.5, f"{b['inward']}/{b['n']}回\n{b['inward_pct']}%", ha="center", fontsize=9)
ax.set_ylim(0, 100); ax.set_ylabel("内側へ移行した割合（%）"); ax.set_title("1本目の向き別の移行率（80回）", fontsize=10.5)
ax = axes[2]
labels = ["移行29回", "至らなかった\n51回", "後で試行失敗\n7回"]
vals = [out["inward29"]["xg_per"], out["cat4_51"]["xg_per"], out["later_failed7"]["xg_per"]]
ax.bar(labels, vals, color=[TEAL, RUST, GREY])
for i, v in enumerate(vals):
    ax.text(i, v + .0007, f"{v:.4f}", ha="center", fontsize=10)
ax.set_ylim(0, max(vals)*1.25); ax.set_ylabel("xG／起点（シュート単位帰属）"); ax.set_title("移れても価値の上積みは小さい", fontsize=10.5)
for ax in axes:
    ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", alpha=.18)
fig.tight_layout(rect=[0, 0, 1, .92])
fig.savefig(BASE / "t20-wide-pass-boundary-2026-12-11.png", dpi=180)
import shutil; shutil.copy(BASE / "t20-wide-pass-boundary-2026-12-11.png", BASE / "unresolved-reports-2026-12-10" / "visuals" / "T-20-fig5.png")
print("figure written")

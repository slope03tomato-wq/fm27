#!/usr/bin/env python3
"""項目3再検証: 既存JSON明細から層別を再計算する（新規集計はしない）。
入力: block-exit-and-left-cross-far-post-analysis-2026-12-09.json
出力: phenomenon-03-recheck.json
"""
import json, pathlib, statistics as st
from collections import Counter
BASE = pathlib.Path(__file__).resolve().parent
D = json.loads((BASE / "block-exit-and-left-cross-far-post-analysis-2026-12-09.json").read_text(encoding="utf-8"))
OC = D["detail"]["opp_crosses"]

def agg(rows):
    n = len(rows)
    return {"n": n, "completed": sum(r["completed"] for r in rows),
            "xg15": round(sum(r["xg_15"] for r in rows), 3),
            "xg15_per": round(sum(r["xg_15"] for r in rows) / n, 4) if n else None,
            "goals15": sum(r["goal_15"] for r in rows),
            "shots15_dedup": sum(r["shot_15_dedup"] for r in rows)}

out = {"scope": "9試合・相手オープンプレークロス試行128本（既存明細の再計算）"}
for key in ("score_state", "time_band", "height", "origin_lane"):
    out[key] = {side: {k: agg([r for r in OC if r["origin_side"] == side and r[key] == k])
                       for k in sorted({r[key] for r in OC})} for side in ("左", "右")}
out["completed_split"] = {}
for side in ("左", "右"):
    for comp in (True, False):
        r = [x for x in OC if x["origin_side"] == side and x["completed"] == comp]
        out["completed_split"][f"{side}/{'完了' if comp else '未完了'}"] = {
            **agg(r), "nearest_def_end_median_m": round(st.median([x["nearest_def_end_m"] for x in r]), 2),
            "box_def_median": st.median([x["box_def_n"] for x in r]),
            "box_atk_median": st.median([x["box_atk_n"] for x in r]),
            "gk_dist_end_median_m": round(st.median([x["gk_dist_end_m"] for x in r]), 2)}
out["gk_distance_bins_high_ball"] = {}
for side in ("左", "右"):
    out["gk_distance_bins_high_ball"][side] = {
        label: agg([x for x in OC if x["origin_side"] == side and x["height"] == "ハイボール"
                    and lo <= x["gk_dist_end_m"] < hi])
        for label, lo, hi in (("6m未満", 0, 6), ("6m以上8m未満", 6, 8), ("8m以上", 8, 999))}
out["end_lane_side"] = {side: dict(Counter(f"{x['end_lane']}/{x['end_side']}"
                        for x in OC if x["origin_side"] == side)) for side in ("左", "右")}
out["kicker_pressure"] = {}
for side in ("左", "右"):
    out["kicker_pressure"][side] = {
        "最寄り守備者3m以内": agg([x for x in OC if x["origin_side"] == side and x["nearest_def_kicker_m"] <= 3]),
        "最寄り守備者3m超": agg([x for x in OC if x["origin_side"] == side and x["nearest_def_kicker_m"] > 3])}
# 精査ラウンド1追加: 起点レーン×弾道、ベレーザ分割、1試合除外、寄せ閾値感度
out["origin_lane_x_height"] = {side: {f"{lane}/{h}": agg([x for x in OC if x["origin_side"]==side and x["origin_lane"]==lane and x["height"]==h])
    for lane in ("ワイド","ハーフスペース") for h in ("ハイボール","ミドルボール","ローボール")} for side in ("左","右")}
out["belezza_split_wide_high"] = {("ベレーザ2試合" if b else "ベレーザ除外7試合"): {
    side: agg([x for x in OC if x["belezza"]==b and x["origin_side"]==side and x["origin_lane"]=="ワイド" and x["height"]=="ハイボール"])
    for side in ("左","右")} for b in (True,False)}
out["leave_one_match_out"] = {}
for d in sorted({x["date"] for x in OC}):
    L=[x for x in OC if x["date"]!=d and x["origin_side"]=="左"]; R=[x for x in OC if x["date"]!=d and x["origin_side"]=="右"]
    out["leave_one_match_out"][d]={"左":agg(L),"右":agg(R),
        "xg15_per_diff_left_minus_right":round(sum(x["xg_15"] for x in L)/len(L)-sum(x["xg_15"] for x in R)/len(R),4)}
out["kicker_pressure_thresholds"] = {f"{t}m": {side: {
    "以内":agg([x for x in OC if x["origin_side"]==side and x["nearest_def_kicker_m"]<=t]),
    "超":agg([x for x in OC if x["origin_side"]==side and x["nearest_def_kicker_m"]>t])}
    for side in ("左","右")} for t in (2,3,4,5)}
out["exit_candidate_at_cross"] = {side: {
    "候補あり": agg([x for x in OC if x["origin_side"] == side and x["exit_candidate"]]),
    "候補なし": agg([x for x in OC if x["origin_side"] == side and not x["exit_candidate"]])}
    for side in ("左", "右")}
(BASE / "phenomenon-03-recheck.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False)[:800])

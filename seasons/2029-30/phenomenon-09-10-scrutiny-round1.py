#!/usr/bin/env python3
"""項目9・10精査ラウンド1: 別経路再計算。
- 項目9: 既存深掘りJSONから戻し定義感度・窓感度・後ろ向き/横向き分離・Fisher正確検定
- 項目10: コーナー明細91本から弾道境界感度・キッカー×弾道・試合別FM照合。
  10秒/20秒窓と保持喪失打ち切りは press-and-corner-analysis.py の窓だけを
  差し替えて .fmlens 9試合から再抽出する（15秒/30秒が既存明細と一致するか照合）。
出力: phenomenon-09-10-scrutiny-round1.json
環境変数 SCRUTINY_REUSE_WINDOWS=1 のときだけ /tmp/corner-windows.json を再利用する。
"""
import collections, json, os, pathlib
from math import comb

HERE = pathlib.Path(__file__).parent

def fisher(a, b, c, d):
    n, r1, c1 = a + b + c + d, a + b, a + c
    def p(x):
        return comb(r1, x) * comb(n - r1, c1 - x) / comb(n, c1)
    lo, hi, po = max(0, c1 - (n - r1)), min(r1, c1), p(a)
    return round(sum(p(x) for x in range(lo, hi + 1) if p(x) <= po + 1e-12), 6)

def agg(rs, w):
    return {"n": len(rs), "shots": sum(r[f"shot{w}"] for r in rs),
            "corners_with_shot": sum(1 for r in rs if r[f"shot{w}"] > 0),
            "xg": round(sum(r[f"xg{w}"] for r in rs), 3)}

# ---- 項目9 ----
w = json.loads((HERE / "winger-brake-sb-acceleration-analysis.json").read_text())
t = w["wide_reception"]["tomoe_right_wide"]; na = t["next_action"]
ret = w["returns"]["tomoe_right_wide"]
item9 = {
    "next_action_sum_check": {"n": t["n"], "sum": sum(na.values()), "breakdown": na},
    "return_definition_sensitivity": {
        "back_attempt": {"k": na["後ろ向きパス"], "n": t["n"]},
        "back_completed": {"k": ret["back"]["n"], "n": t["n"]},
        "back_or_lateral_attempt": {"k": na["後ろ向きパス"] + na["横向きパス"], "n": t["n"]},
        "back_or_lateral_completed": {"k": ret["return_completed_n"], "n": t["n"]},
        "completion_rate_back": round(ret["back"]["n"] / na["後ろ向きパス"], 4),
        "completion_rate_lateral": round(ret["lateral"]["n"] / na["横向きパス"], 4),
    },
    "return_window_sensitivity": {k: ret["all_return"][f"after{k}"] for k in (10, 15, 30)},
    "back_vs_lateral_after15": {k: ret[k]["after15"] for k in ("back", "lateral")},
    "same_start_reception15": {k: v["after_reception15"]
                               for k, v in w["next_action_outcomes"]["tomoe_right_wide"].items()},
    "pair_denominators_all_lanes": {k: {"n": v["n"], "end_lane": v["end_lane"]}
                                    for k, v in w["pairs"].items()},
    "cross54_vs_next_action42": {"crosses_final_third_right_wide": w["crosses"]["tomoe_right_wide"],
                                 "next_action_cross": na["クロス"]},
    "fisher_exact_reference_only_cluster_unadjusted": {
        "sasai_available_forward_32of70_vs_50of261": fisher(32, 38, 50, 211),
        "sasai_available_back_19of70_vs_85of261": fisher(19, 51, 85, 176),
        "tomoe_back_vs_viklund": fisher(104, 227, 74, 117),
        "tomoe_cross_vs_hamada": fisher(42, 289, 17, 51),
        "beleza_back_vs_excl": fisher(28, 40, 76, 187),
    },
}

# ---- 項目10（明細からの別経路） ----
s = json.loads((HERE / "press-and-corner-analysis.json").read_text())
rows = s["detail"]["corners"]
own = [r for r in rows if r["team"] == "ノジマ"]
opp = [r for r in rows if r["team"] == "相手"]
per_match = []
for m in s["matches"]:
    o = sum(1 for r in rows if r["date"] == m["date"] and r["team"] == "ノジマ")
    p = sum(1 for r in rows if r["date"] == m["date"] and r["team"] == "相手")
    per_match.append({"date": m["date"], "fm": m["fm_corners"], "detail": [o, p],
                      "match": m["fm_corners"] == [o, p]})
threshold = {}
for th in (1.2, 1.5, 1.8, 2.0, 2.5, 3.0):
    lo = [r for r in own if r["max_h"] <= th]; hi = [r for r in own if r["max_h"] > th]
    threshold[str(th)] = {"le": agg(lo, 15), "gt": agg(hi, 15)}
kicker_height = {}
for k in sorted(set(r["kicker"] for r in own)):
    rs = [r for r in own if r["kicker"] == k]
    kicker_height[k] = {"n": len(rs), "height": dict(collections.Counter(r["height"] for r in rs)),
                        "shot15": sum(r["shot15"] for r in rs),
                        "xg15": round(sum(r["xg15"] for r in rs), 3)}

# ---- 項目10（窓感度: .fmlens再抽出） ----
cache = pathlib.Path("/tmp/corner-windows.json")
if os.environ.get("SCRUTINY_REUSE_WINDOWS") == "1" and cache.exists():
    wrows = json.loads(cache.read_text())
else:
    src = (HERE / "press-and-corner-analysis.py").read_text()
    src = src.replace('w30 = window_stats(i, r["raw_team"], delta=120)',
                      'w30 = window_stats(i, r["raw_team"], delta=120)\n'
                      '        w10 = window_stats(i, r["raw_team"], delta=40)\n'
                      '        w20 = window_stats(i, r["raw_team"], delta=80)\n'
                      '        w15cut = window_stats(i, r["raw_team"], delta=60, cut_loss=True)')
    src = src.replace('shot30=w30["shots"], xg30=w30["xg"]))',
                      'shot30=w30["shots"], xg30=w30["xg"], '
                      'shot10=w10["shots"], xg10=w10["xg"], goal10=w10["goals"], '
                      'shot20=w20["shots"], xg20=w20["xg"], goal20=w20["goals"], '
                      'shot15cut=w15cut["shots"], xg15cut=w15cut["xg"], '
                      'goal15cut=w15cut["goals"]))')
    ns = {"__name__": "press_mod",
          "__file__": str((HERE / "press-and-corner-analysis.py").resolve())}
    exec(compile(src, "press_mod", "exec"), ns)
    id2name, wrows = {}, []
    for m in sorted(ns["B"].collect_matches(), key=lambda m: m["date"] != "2029-10-24"):
        wrows += ns["extract"](m, id2name)["corners"]
    cache.write_text(json.dumps(wrows, ensure_ascii=False, indent=1))

def wagg(rs):
    return {f"{w}s": agg(rs, w) for w in (10, 15, 20, 30)} | {
        "15s_cut_at_loss": {"shots": sum(r["shot15cut"] for r in rs),
                            "xg": round(sum(r["xg15cut"] for r in rs), 3),
                            "goals": sum(r["goal15cut"] for r in rs)}}

item10 = {
    "per_match_fm_match": per_match,
    "height_threshold_sensitivity_own15s": threshold,
    "own_max_h_sorted_low": sorted(r["max_h"] for r in own)[:12],
    "kicker_x_height": kicker_height,
    "window_sensitivity": {
        "own_all": wagg([r for r in wrows if r["team"] == "ノジマ"]),
        "own_excl_beleza": wagg([r for r in wrows if r["team"] == "ノジマ" and not r["beleze"]]),
        "opp_all": wagg([r for r in wrows if r["team"] == "相手"]),
        "opp_excl_beleza": wagg([r for r in wrows if r["team"] == "相手" and not r["beleze"]]),
        "own_by_height": {h: wagg([r for r in wrows if r["team"] == "ノジマ" and r["height"] == h])
                          for h in ("ハイボール", "ミドルボール")},
        "own_by_kicker": {k: wagg([r for r in wrows if r["team"] == "ノジマ" and r["kicker"] == k])
                          for k in sorted(set(r["kicker"] for r in own))},
    },
    "fisher_exact_reference_only_cluster_unadjusted": {
        "middle_shot_0of7_vs_high_9of42": fisher(0, 7, 9, 33),
        "own_any_9of49_vs_opp_6of42": fisher(9, 40, 6, 36),
        "completed_shot_3of6_vs_6of43": fisher(3, 3, 6, 37),
    },
}
out = {"item9": item9, "item10": item10}
(HERE / "phenomenon-09-10-scrutiny-round1.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps({"item9_return_sensitivity": item9["return_definition_sensitivity"],
                  "item10_windows_own": item10["window_sensitivity"]["own_all"],
                  "item10_windows_opp": item10["window_sensitivity"]["opp_all"],
                  "per_match_all_match": all(x["match"] for x in per_match)},
                 ensure_ascii=False, indent=1))

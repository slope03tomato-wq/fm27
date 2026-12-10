#!/usr/bin/env python3
"""未検証項目（U項目）の2D確認 実施スクリプト（2026-12-10）。

経緯: 2Dゲートの実施順序の承認はユーザーが保留したが、「未検証リストの内容を
2D分析で確かめる作業自体はたくさんしてほしい」と明示されたため、順序を固定せず
実施可能な項目から確認を進める。記録と検証のみ。戦術設定変更は行わない。

対象と入力:
- U-04: block-exit detail JSON（ボックス守備254局面・クリア154本の明細）
- U-09: press-and-corner detail JSON（相手GK配球513件の明細）
- U-06: available-but-not-chosen JSON（第1段条件の場面明細の集計）
- U-12/U-13/U-14/U-15/U-16: .fmlens 9試合を LP（long-possession-analysis）で再集計
出力: 2d-gate-execution-2026-12-10.json
"""
import collections, json, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "data/2029-30/cross-ledger"))
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("LP", BASE / "long-possession-analysis.py")
LP = _ilu.module_from_spec(_spec); _spec.loader.exec_module(LP)
import build_cross_ledger as B  # noqa: E402

out = {}

# ---------------------------------------------------------------- U-04
D = json.loads((BASE / "block-exit-and-left-cross-far-post-analysis-2026-12-09.json")
               .read_text(encoding="utf-8"))
BOX, CL = D["detail"]["box_seqs"], D["detail"]["clears_nojima"]

def pct(k, n):
    return round(100 * k / n, 1) if n else None

def boxagg(rows):
    reg = [r for r in rows if r["regain"]]
    regf = [r for r in reg if r.get("first_player")]
    return {
        "n": len(rows), "regain_n": len(reg), "regain_with_first_event_n": len(regf),
        "first_to_front_pct": pct(sum(r["first_player"] == r["front_player"] for r in regf), len(regf)),
        "first_gain_median_m": round(st.median([r["first_event_gain_m"] for r in regf]), 1) if regf else None,
        "first_end_final_pct": pct(sum(r["first_event_end_third"] == "ファイナルサード" for r in regf), len(regf)),
        "reach_middle_15_pct": pct(sum(r["reach_middle_15"] for r in reg), len(reg)),
        "reach_final_15_pct": pct(sum(r["reach_final_15"] for r in reg), len(reg)),
        "shot_15_pct": pct(sum(r["shot_15"] for r in reg), len(reg)),
        "opp_shot_15_pct": pct(sum(r["opp_shot_15"] for r in reg), len(reg)),
        "seq_shot_pct": pct(sum(r["seq_shots"] > 0 for r in rows), len(rows)),
        "seq_xg_per": round(sum(r["seq_xg"] for r in rows) / len(rows), 4) if rows else None,
    }

def cagg(rows):
    n = len(rows)
    return {"n": n, "kept_pct": pct(sum(r["kept_by_clearing_team"] for r in rows), n),
            "opp_shot_15_n": sum(r["opp_shot_15"] for r in rows),
            "end_third": dict(collections.Counter(r["end_third"] for r in rows))}

out["U-04"] = {
    "denominator": "相手保持が自陣エリア内へ入った254局面（既存2D明細の再集計）",
    "candidate_present": boxagg([r for r in BOX if r["exit_candidate"]]),
    "candidate_absent": boxagg([r for r in BOX if not r["exit_candidate"]]),
    "candidate_present_no_beleza": boxagg([r for r in BOX if r["exit_candidate"] and not r["belezza"]]),
    "candidate_absent_no_beleza": boxagg([r for r in BOX if not r["exit_candidate"] and not r["belezza"]]),
    "clears_candidate_present": cagg([r for r in CL if r["exit_candidate"]]),
    "clears_candidate_absent": cagg([r for r in CL if not r["exit_candidate"]]),
}

# ---------------------------------------------------------------- U-09
PC = json.loads((BASE / "press-and-corner-analysis.json").read_text(encoding="utf-8"))
GK = PC["detail"]["gk"]
wide = [g for g in GK if g["team"] == "相手" and g["dist_class"] == "ロング"
        and g["land_lane"] == "ワイド"]

def gkagg(rows):
    n = len(rows)
    rec = collections.Counter(g["recovery"] for g in rows)
    after_opp = [g for g in rows if g["recovery"] == "相手"]
    return {"n": n, "recovery": dict(rec),
            "recovery_nojima_pct": pct(rec.get("ノジマ", 0), n),
            "completed_pct": pct(sum(g["completed"] for g in rows), n),
            "opp_shot15_after_opp_recovery_pct": pct(sum(g["opp_shot15"] for g in after_opp), len(after_opp)),
            "opp_xg15_sum": round(sum(g["opp_xg15"] for g in rows), 3),
            "nojima_xg15_sum": round(sum(g["nojima_xg15"] for g in rows), 3)}

def band_press(p):
    return "10m未満" if p < 10 else "10-15m" if p < 15 else "15m以上"

out["U-09"] = {
    "denominator": "相手GKロングパス・ワイド着地48本（既存2D明細の再集計）",
    "all": gkagg(wide),
    "by_land_third": {t: gkagg([g for g in wide if g["land_third"] == t])
                      for t in sorted({g["land_third"] for g in wide})},
    "by_press_band": {b: gkagg([g for g in wide if band_press(g["press_m"]) == b])
                      for b in ("10m未満", "10-15m", "15m以上")},
    "no_beleza": gkagg([g for g in wide if not g["beleze"]]),
    "beleza_only": gkagg([g for g in wide if g["beleze"]]),
}

# ---------------------------------------------------------------- U-06
AB = json.loads((BASE / "available-but-not-chosen-analysis.json").read_text(encoding="utf-8"))

def sagg(d):
    if not d:
        return None
    return {"n": d["n"], "actual_receivers_top": dict(
                collections.Counter(d["actual_receivers"]).most_common(4)),
            "actual_stage_like": d["actual_stage_like"],
            "actual_gain_median_m": d["actual_gain_median_m"],
            "shot15_pct": d["shot15_pct"], "loss15_pct": d.get("loss15_pct"),
            "xg15_per": d["xg15_per"]}

u06 = {}
for pair, label in (("kitahara_hazekawa", "左: Kitahara→Hazekawa"),
                    ("shimabukuro_sasai", "右: Shimabukuro→Sasai")):
    p = AB["pairs"][pair]
    u06[label] = {
        "stage1_not_chosen_buildup": sagg(p["stage1_coord_not_chosen_buildup"]),
        "stage1_not_chosen_final": sagg(p["stage1_coord_not_chosen_final"]),
        "stage1_chosen": sagg(p["stage1_coord_chosen"]),
        "not_chosen_lower_long": sagg(p["stage1_not_chosen_lower_long"]),
        "not_chosen_lower_recycle": sagg(p["stage1_not_chosen_lower_recycle"]),
        "examples": p["examples"],
    }
out["U-06"] = {"denominator": "第1段の座標条件を満たした場面（既存2D集計の明細区分）",
               "pairs": u06,
               "note": "体の向きは座標データに含まれないため本集計では判定しない。"
                       "向きの目視確認対象は examples の場面一覧。"}

# ---------------------------------------------------------------- LP再集計
matches = B.collect_matches()
noj_seqs, opp_seqs = [], []
gk_rows = []
for m in matches:
    frames, events = LP.prepare_frames(m)
    noj = m["nojima"]
    opp = "away" if noj == "home" else "home"
    ns = LP.enrich(m, frames, events, noj)
    os_ = LP.enrich(m, frames, events, opp)
    for s in os_:
        s["score_noj"] = -s["score"]
    for s in ns:
        s["score_noj"] = s["score"]
    noj_seqs += ns
    opp_seqs += os_
    # U-12: GK起点局面（局面の最初のイベントがGKのパス）
    gk_slot = 0 if noj == "home" else 18
    import math
    # ns は seq_indices(frames, noj) と同じ順序で enrich が生成する。並び順で対応付ける
    for (a, b), seq in zip(LP.seq_indices(frames, noj), ns):
        fa, fb = frames[a], frames[b]
        ev = [e for e in events if e["team"] == noj and fa["tick"] <= e["tick"] <= fb["tick"]]
        if not ev:
            continue
        e0 = min(ev, key=lambda e: e["tick"])
        if e0["playerSlot"] != gk_slot or e0["eventType"] not in (7, 8, 10, 11):
            continue
        dist = None
        if e0["traj"]:
            (x1, y1), (x2, y2) = e0["traj"][0], e0["traj"][-1]
            dist = math.hypot(x2 - x1, y2 - y1)
        if dist is None:
            continue
        gk_rows.append({"dist": dist, "dur": seq["dur"], "shots": seq["shots"],
                        "xg": seq["xg_seq"], "arrive_ft": seq["arrive_ft"],
                        "start_lane": seq["lane"], "end_bay": seq["end_bay"],
                        "max_bay": seq["max_bay"], "passes": seq["passes"],
                        "beleza": seq["beleza"]})

def rate(seqs):
    n = len(seqs)
    return {"n": n, "shot_pct": pct(sum(1 for s in seqs if s["shots"] > 0), n),
            "xg_per": round(st.mean([s["xg_seq"] for s in seqs]), 4) if n else None,
            "dur_med": round(st.median([s["dur"] for s in seqs]), 1) if n else None}

def band(minute):
    for lo, hi in [(0, 15), (15, 30), (30, 45), (45, 60), (60, 75), (75, 200)]:
        if lo <= minute < hi:
            return f"{lo}-{hi if hi < 200 else '90+'}分"

bands = ["0-15分", "15-30分", "30-45分", "45-60分", "60-75分", "75-90+分"]
out["U-13"] = {"all": {b: rate([s for s in opp_seqs if band(s["minute"]) == b]) for b in bands},
               "no_beleza": {b: rate([s for s in opp_seqs if band(s["minute"]) == b and not s["beleza"]])
                             for b in bands}}
out["U-16"] = {"all": {b: rate([s for s in noj_seqs if band(s["minute"]) == b]) for b in bands},
               "no_beleza": {b: rate([s for s in noj_seqs if band(s["minute"]) == b and not s["beleza"]])
                             for b in bands}}
out["U-14"] = {"all": {k: rate([s for s in opp_seqs if s["score_noj"] == v])
                       for k, v in (("リード", 1), ("同点", 0), ("ビハインド", -1))},
               "no_beleza": {k: rate([s for s in opp_seqs if s["score_noj"] == v and not s["beleza"]])
                             for k, v in (("リード", 1), ("同点", 0), ("ビハインド", -1))}}
# スコアは得点差そのものなので ±1 以上をまとめる
for sec in ("all", "no_beleza"):
    src = opp_seqs if sec == "all" else [s for s in opp_seqs if not s["beleza"]]
    out["U-14"][sec] = {
        "リード": rate([s for s in src if s["score_noj"] > 0]),
        "同点": rate([s for s in src if s["score_noj"] == 0]),
        "ビハインド": rate([s for s in src if s["score_noj"] < 0])}
ft = [s for s in opp_seqs if s["third"] == "ファイナルサード"]
out["U-15"] = {"all": rate(ft),
               "by_lane": {ln: rate([s for s in ft if s["lane"] == ln])
                           for ln in ("中央", "ハーフスペース", "ワイド")},
               "by_score_noj": {k: rate([s for s in ft if (s["score_noj"] > 0) == (k == "リード")
                                         and (s["score_noj"] == 0) == (k == "同点")
                                         and (s["score_noj"] < 0) == (k == "ビハインド")])
                                for k in ("リード", "同点", "ビハインド")},
               "compare_def_third": rate([s for s in opp_seqs if s["third"] == "自陣サード"])}

def gkr(rows):
    n = len(rows)
    return {"n": n, "shot_pct": pct(sum(1 for g in rows if g["shots"] > 0), n),
            "arrive_ft_pct": pct(sum(1 for g in rows if g["arrive_ft"]), n),
            "dur_med": round(st.median([g["dur"] for g in rows]), 1) if n else None,
            "xg_per": round(st.mean([g["xg"] for g in rows]), 4) if n else None,
            "end_final_pct": pct(sum(1 for g in rows if g["end_bay"] > 17.5), n),
            "end_own_pct": pct(sum(1 for g in rows if g["end_bay"] < -17.5), n)}

gl = [g for g in gk_rows if g["dist"] >= 30]
gs = [g for g in gk_rows if g["dist"] < 30]
out["U-12"] = {"long30m": gkr(gl), "short30m": gkr(gs),
               "long_by_start_lane": {ln: gkr([g for g in gl if g["start_lane"] == ln])
                                      for ln in ("中央", "ハーフスペース", "ワイド")},
               "long_no_beleza": gkr([g for g in gl if not g["beleza"]]),
               "short_no_beleza": gkr([g for g in gs if not g["beleza"]])}

(BASE / "2d-gate-execution-2026-12-10.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=1))

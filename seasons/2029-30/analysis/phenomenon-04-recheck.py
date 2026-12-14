#!/usr/bin/env python3
"""項目4再検証: 既存JSON明細から層別を再計算する（新規集計はしない）。
入力: block-exit-and-left-cross-far-post-analysis-2026-12-09.json
出力: phenomenon-04-recheck.json
"""
import json, pathlib, statistics as st
from collections import Counter
BASE = pathlib.Path(__file__).resolve().parent
D = json.loads((BASE / "block-exit-and-left-cross-far-post-analysis-2026-12-09.json").read_text(encoding="utf-8"))
BOX, MIR, CL = D["detail"]["box_seqs"], D["detail"]["box_seqs_mirror"], D["detail"]["clears_nojima"]

def bagg(rows):
    n = len(rows)
    return {"n": n, "exit_candidate_pct": round(100 * sum(r["exit_candidate"] for r in rows) / n, 1),
            "front_median_m_from_center_own_side": round(abs(st.median([r["front_ay_from_center"] for r in rows])), 1),
            "seq_xg_per": round(sum(r["seq_xg"] for r in rows) / n, 4),
            "seq_goals": sum(r["seq_goal"] for r in rows),
            "reach_middle_15_pct": round(100 * sum(r.get("reach_middle_15", False) for r in rows) / max(1, sum(r.get("regain", False) for r in rows)), 1),
            "reach_final_15_pct": round(100 * sum(r.get("reach_final_15", False) for r in rows) / max(1, sum(r.get("regain", False) for r in rows)), 1),
            "team_length_median_m": round(st.median([r["team_length_m"] for r in rows]), 1)}

def cagg(rows):
    n = len(rows)
    return {"n": n, "kept_pct": round(100 * sum(r["kept_by_clearing_team"] for r in rows) / n, 1) if n else None,
            "own_third_landings": sum(r["end_third"] == "自陣サード" for r in rows),
            "opp_shot_15": sum(r["opp_shot_15"] for r in rows)}

out = {"scope": "9試合・ボックス守備254局面／鏡像336局面／クリア154本（既存明細の再計算）",
       "box_all": bagg(BOX), "mirror_all": bagg(MIR),
       "box_no_belezza": bagg([r for r in BOX if not r["belezza"]]),
       "mirror_no_belezza": bagg([r for r in MIR if not r["belezza"]])}
for key in ("score_state", "time_band"):
    out[f"box_by_{key}"] = {k: bagg([r for r in BOX if r[key] == k]) for k in sorted({r[key] for r in BOX})}
    out[f"clear_by_{key}"] = {k: cagg([r for r in CL if r[key] == k]) for k in sorted({r[key] for r in CL})}
out["box_by_duration"] = {label: bagg([r for r in BOX if lo < r["duration_sec"] <= hi and r["duration_sec"] >= 0])
                          for label, lo, hi in (("15秒以下", 0, 15), ("15秒超30秒以下", 15, 30),
                                                ("30秒超60秒以下", 30, 60), ("60秒超", 60, 9999))}
out["exit_candidate_count"] = {"nojima": dict(Counter(r["exit_candidate_n"] for r in BOX)),
                               "mirror": dict(Counter(r["exit_candidate_n"] for r in MIR))}
out["clear_start_in_box_x_height"] = {
    f"{'エリア内発' if inbox else 'エリア外発'}/{h}": cagg(
        [r for r in CL if r["start_in_box"] == inbox and r["height"] == h])
    for inbox in (True, False) for h in ("ハイボール", "ミドルボール", "ローボール")}
out["clear_start_in_box_x_exit"] = {
    f"{'エリア内発' if inbox else 'エリア外発'}/{'候補あり' if ex else '候補なし'}": cagg(
        [r for r in CL if r["start_in_box"] == inbox and r["exit_candidate"] == ex])
    for inbox in (True, False) for ex in (True, False)}
# 精査ラウンド1追加: 継続時間欠測、候補閾値感度、着地サード×レーン、到達率分母
out["duration_unknown"] = {"box": sum(r["duration_sec"]<0 for r in BOX),
                           "mirror": sum(r["duration_sec"]<0 for r in MIR),
                           "note": "期間境界で継続時間が負値。継続時間帯層別は253局面"}
out["exit_threshold_sensitivity"] = {}
for t in (0,-10,-16.775,-20,-23.4):
    out["exit_threshold_sensitivity"][f"中央線から自陣側へ{abs(t)}m以内"] = {
        "nojima_pct": round(100*sum(r["front_ay_from_center"]>=t for r in BOX)/len(BOX),1),
        "mirror_pct": round(100*sum(r["front_ay_from_center"]>=t for r in MIR)/len(MIR),1)}
out["clear_landing_third_x_lane"] = {
    f"{th}/{lane}": cagg([r for r in CL if r["end_third"]==th and r["end_lane"]==lane])
    for th in ("自陣サード","ミドルサード","ファイナルサード") for lane in ("ワイド","ハーフスペース","中央")}
out["reach_denominators"] = {("候補あり" if c else "候補なし"): {
    "n": sum(r["exit_candidate"]==c for r in BOX),
    "regain_n": sum(r["exit_candidate"]==c and r["regain"] for r in BOX)} for c in (True,False)}
out["clear_belezza_split"] = {"ベレーザ2試合": cagg([r for r in CL if r["belezza"]]),
                              "ベレーザ除外7試合": cagg([r for r in CL if not r["belezza"]])}
(BASE / "phenomenon-04-recheck.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False)[:800])

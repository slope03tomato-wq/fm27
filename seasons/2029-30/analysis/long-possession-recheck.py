#!/usr/bin/env python3
"""現象中心への構成変更に伴う追加再検証。
入力: long-possession-analysis.json の sequences_nojima（9試合958局面）。
出力: long-possession-recheck.json
注意: 到達時刻・ファイナルサード滞在・クロス本数は局面途中で決まる量であり、
因果の層別ではなく、仮説の切り分け材料（記述）として出す。
"""
import collections, json, pathlib

BASE = pathlib.Path(__file__).resolve().parent
D = json.loads((BASE / "long-possession-analysis.json").read_text(encoding="utf-8"))
SEQ = [s for s in D["sequences_nojima"] if s["dur"] >= 0]
LONG = [s for s in SEQ if s["dur"] > 45]


def rate(rows):
    n = len(rows)
    k = sum(1 for s in rows if s["shots"] > 0)
    return {"n": n, "shot_seqs": k,
            "rate_pct": round(100 * k / n, 1) if n else None,
            "xg_per_seq": round(sum(s["xg_seq"] for s in rows) / n, 3) if n else None}


def grouped(rows, keyfn):
    g = collections.defaultdict(list)
    for s in rows:
        g[keyfn(s)].append(s)
    return {str(k): rate(v) for k, v in sorted(g.items(), key=lambda x: str(x[0]))}


out = {
    "denominator": {"valid_seqs": len(SEQ), "over45_seqs": len(LONG),
                    "over45": rate(LONG)},
    "long_by_start_lane": grouped(LONG, lambda s: s["lane"]),
    "long_by_minute_band": grouped(
        LONG, lambda s: "0-30分" if s["minute"] < 30 else
        "30-60分" if s["minute"] < 60 else "60-90分" if s["minute"] < 90 else "90分超"),
    "long_by_ft_entry_elapsed_descriptive": grouped(
        LONG, lambda s: "到達なし" if not s["arrive_ft"] else
        "15秒以内" if s["ft_entry_el"] <= 15 else
        "15-30秒" if s["ft_entry_el"] <= 30 else
        "30-45秒" if s["ft_entry_el"] <= 45 else "45秒超"),
    "long_by_ft_dwell_descriptive": grouped(
        LONG, lambda s: "0秒" if s["ft_time"] == 0 else
        "15秒以内" if s["ft_time"] <= 15 else
        "15-30秒" if s["ft_time"] <= 30 else "30秒超"),
    "long_by_crosses_descriptive": grouped(
        LONG, lambda s: "0本" if s["crosses"] == 0 else "1本" if s["crosses"] == 1 else "2本以上"),
    "long_by_passes_per_min_descriptive": grouped(
        LONG, lambda s: "7本/分未満" if s["passes"] / (s["dur"] / 60) < 7 else
        "7-10本/分" if s["passes"] / (s["dur"] / 60) < 10 else "10本/分以上"),
    "long_by_score_x_start_third": grouped(
        LONG, lambda s: f"{s['third']}・" +
        ("リード" if s["score"] > 0 else "同点" if s["score"] == 0 else "ビハインド")),
    "first_shot_timing_over45": {
        "shot_seqs": sum(1 for s in LONG if s["shots"] > 0),
        "first_shot_within45": sum(1 for s in LONG if s["shot_el"] and s["shot_el"][0] <= 45),
        "bands": dict(collections.Counter(
            "15秒以内" if s["shot_el"][0] <= 15 else "15-30秒" if s["shot_el"][0] <= 30 else
            "30-45秒" if s["shot_el"][0] <= 45 else "45-60秒" if s["shot_el"][0] <= 60 else "60秒超"
            for s in LONG if s["shots"] > 0)),
    },
    "landmark_by_ball_third_x_line_h": {},
}
for t in (0, 15, 30, 45, 60):
    rows = [s for s in SEQ if str(t) in s["lm"]]
    g = collections.defaultdict(list)
    for s in rows:
        m = s["lm"][str(t)]
        third = ("ファイナルサード" if m["ball_ay"] >= 17.5 else
                 "ミドルサード" if m["ball_ay"] >= -17.5 else "自陣サード")
        line = "ライン20m以内" if m["line_h"] <= 20 else "ライン20-35m" if m["line_h"] <= 35 else "ライン35m超"
        g[f"{third}・{line}"].append(s)
    out["landmark_by_ball_third_x_line_h"][str(t)] = {
        k: {"n": len(v),
            "shot_next15": sum(1 for s in v if any(t < e <= t + 15 for e in s["shot_el"])),
            "shot_next15_pct": round(100 * sum(1 for s in v if any(t < e <= t + 15 for e in s["shot_el"])) / len(v), 1)}
        for k, v in sorted(g.items())}

# 到達後・初シュート発生率を開始サード別に分ける（起点混入の再検証）
ft_hazard = {}
for third in ("ファイナルサード", "ミドルサード", "自陣サード"):
    rows = [s for s in SEQ if s["third"] == third and s["arrive_ft"]
            and s["ft_entry_el"] is not None]
    bands = {}
    for lo, hi in ((0, 15), (15, 30), (30, 60)):
        exposure_s = 0.0
        events = 0
        at_risk = 0
        for s in rows:
            start = s["ft_entry_el"]
            first = min([e for e in s["shot_el"] if e >= start], default=None)
            stop = min(s["dur"], first if first is not None else s["dur"])
            elapsed_stop = stop - start
            if elapsed_stop > lo:
                at_risk += 1
                exposure_s += max(0.0, min(hi, elapsed_stop) - lo)
                if first is not None and lo <= first - start < hi:
                    events += 1
        bands[f"{lo}-{hi}秒"] = {
            "events": events, "at_risk": at_risk,
            "exposure_min": round(exposure_s / 60, 1),
            "per_100_seq_min": round(events / (exposure_s / 60) * 100) if exposure_s else None}
    ft_hazard[third] = {"arrived_seqs": len(rows), "bands": bands}
out["ft_arrival_first_shot_hazard_by_start_third"] = ft_hazard
out["long_by_score_x_period"] = grouped(
    LONG, lambda s: ("リード" if s["score"] > 0 else "同点" if s["score"] == 0 else "ビハインド")
    + f"・{'前半' if s['period'] == 1 else '後半'}")
out["long_share_by_start_lane"] = {
    lane: {"all": len([s for s in SEQ if s["lane"] == lane]),
           "over45": len([s for s in LONG if s["lane"] == lane]),
           "over45_pct": round(100 * len([s for s in LONG if s["lane"] == lane]) /
                               len([s for s in SEQ if s["lane"] == lane]), 1)}
    for lane in ("中央", "ハーフスペース", "ワイド")}
out["long_by_pass_count_audit"] = grouped(
    LONG, lambda s: "パス3本以下" if s["passes"] <= 3 else "パス4本以上")
out["landmark_ft_censoring"] = {}
for t in (0, 15, 30, 45, 60):
    rows = [s for s in SEQ if str(t) in s["lm"] and s["lm"][str(t)]["ball_ay"] >= 17.5]
    nxt = lambda v: sum(1 for s in v if any(t < e <= t + 15 for e in s["shot_el"]))
    strict = [s for s in rows if s["dur"] >= t + 15]
    out["landmark_ft_censoring"][str(t)] = {
        "all_continuing": len(rows), "shot_next15": nxt(rows),
        "ended_in_window_without_shot": sum(
            1 for s in rows if s["dur"] < t + 15
            and not any(t < e <= t + 15 for e in s["shot_el"])),
        "strict_full_window_n": len(strict), "strict_shot_next15": nxt(strict)}

dest = BASE / "long-possession-recheck.json"
dest.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(dest)
print(json.dumps(out, ensure_ascii=False, indent=2))

#!/usr/bin/env python3
"""Q-197/Q-198/Q-199 仙台戦（2029-10-27）固定観測の追加集計（2026-12-14夜）。

入力は既存の現行明細だけ（新規抽出なし）:
- F-05: f05-window-fixed-2026-12-11.json の segments（Q-147で10試合分に書き戻し済み）
- T-12: t12-recovery-contrast-2026-12-11.json の rows（同上）
- T-17/T-19: minute-bins-canonical-2026-12-11.json の rows（同上）
  ＝ Q-147束 fixedobs-sendai-bundle-2026-12-13.json の仙台分と同一行であることを照合する。

検算条件（手順書の乙群と同形）: 仙台分を除いた既存9試合分の部分集合で旧件数を再現する。
再現しなければ追加分を信用しない。定義は既存のまま変えない。判定はしない。
フリー受領（T-12 TI-07指標の片方）は元チェーン
（t12-receivers-by-distance → t12-long-central-why → t12-gk-success-failure-reasons）が
288本（9試合）の assert のままで仙台分が生成されていないため、本集計では測らない
（推測・別定義で埋めない）。
"""
import collections, importlib.util, json, pathlib, statistics as st

BASE = pathlib.Path(__file__).resolve().parent
SENDAI = "2029-10-27"
out = {"match": SENDAI, "reproduction": {}, "sendai": {}}

def med(xs):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), 2) if xs else None

def rate(k, n):
    return dict(k=k, n=n, pct=round(100 * k / n, 1) if n else None)

# ---------------------------------------------------------------- 照合: 束と現行明細
bundle = json.loads((BASE / "fixedobs-sendai-bundle-2026-12-13.json").read_text(encoding="utf-8"))
BS = bundle["sources"]

# ---------------------------------------------------------------- Q-197 F-05
spec = importlib.util.spec_from_file_location("F05", BASE / "f05-window-fixed-2026-12-11.py")
F05 = importlib.util.module_from_spec(spec); spec.loader.exec_module(F05)
f05 = json.loads((BASE / "f05-window-fixed-2026-12-11.json").read_text(encoding="utf-8"))
segs = f05["segments"]
noj = [r for r in segs if r["team"] == "ノジマ"]
old = [r for r in noj if r["date"] != SENDAI]
new = [r for r in noj if r["date"] == SENDAI]
assert len(new) == BS["F-05 奪取局面"]["sendai_rows"] == 105
assert len(old) == 854, len(old)

def f05_summary(rows):
    wf = [r for r in rows if r["first_dir"]]
    main = [r for r in wf if r["regain_ay"] <= 0 and r["winner_facing"] != "不明"]
    layers = collections.defaultdict(lambda: collections.Counter())
    for r in main:
        layers[F05.layer_key(r, "位置3×向き3×奪い方2")][r["bundle"]] += 1
    return dict(
        regains=len(rows), with_first=len(wf), no_first=len(rows) - len(wf),
        by_dir=dict(collections.Counter(r["first_dir"] for r in wf)),
        main_ay_le_0=dict(
            n=len(main), bundles=dict(collections.Counter(r["bundle"] for r in main)),
            raw30={b: F05.raw([r for r in main if r["bundle"] == b], 30)
                   for b in ("確保（後ろ・横）", "前")},
            raw_all_windows={wk: {b: F05.raw([r for r in main if r["bundle"] == b], w)
                                  for b in ("確保（後ろ・横）", "前")}
                             for wk, w in (("15秒", 15), ("60秒", 60), ("局面全体", None))},
            layers30={str(k): dict(v) for k, v in sorted(layers.items(), key=lambda kv: str(kv[0]))},
            main_shots_30s_after_setpiece_cut=sum(
                1 for r in main for x in r["shots"] if x["sec"] <= 30 and not x["open_play"])),
        ay_gt_0_n=len([r for r in wf if r["regain_ay"] > 0]))

old_s = f05_summary(old)
std_old = F05.standardized(
    [r for r in old if r["first_dir"] and r["regain_ay"] <= 0 and r["winner_facing"] != "不明"], 30)
rep_f05 = dict(
    regains=old_s["regains"], with_first=old_s["with_first"], no_first=old_s["no_first"],
    by_dir=old_s["by_dir"], main_n=old_s["main_ay_le_0"]["n"],
    std30_ensure=std_old["確保（後ろ・横）"], std30_front=std_old["前"],
    expected=dict(regains=854, with_first=713, no_first=141,
                  by_dir={"後ろ": 181, "横": 102, "前": 430}, main_n=581,
                  std30_ensure=dict(shot_pct=3.5, xg_per_segment=0.0052),
                  std30_front=dict(shot_pct=4.7, xg_per_segment=0.0062)))
rep_f05["passed"] = (
    rep_f05["regains"] == 854 and rep_f05["with_first"] == 713 and rep_f05["no_first"] == 141
    and rep_f05["by_dir"] == {"後ろ": 181, "横": 102, "前": 430} and rep_f05["main_n"] == 581
    and std_old["確保（後ろ・横）"]["shot_pct"] == 3.5 and std_old["確保（後ろ・横）"]["xg_per_segment"] == 0.0052
    and std_old["前"]["shot_pct"] == 4.7 and std_old["前"]["xg_per_segment"] == 0.0062)
out["reproduction"]["F-05"] = rep_f05
out["sendai"]["F-05"] = f05_summary(new)

# ---------------------------------------------------------------- Q-198 T-12
t12 = json.loads((BASE / "t12-recovery-contrast-2026-12-11.json").read_text(encoding="utf-8"))
rows12 = t12["rows"]
EXP_BANDS = {"ノジマ": {"30m未満": 55, "30〜40m": 15, "40〜50m": 16, "50m以上": 42},
             "相手": {"30m未満": 101, "30〜40m": 8, "40〜50m": 14, "50m以上": 37}}

def t12_summary(rows):
    band_lane = collections.defaultdict(collections.Counter)
    for r in rows:
        band_lane[r["band"]][r["end_lane"]] += 1
    bands = {}
    for b in ("30m未満", "30〜40m", "40〜50m", "50m以上"):
        xs = [r for r in rows if r["band"] == b]
        bands[b] = dict(
            n=len(xs), lanes=dict(band_lane[b]),
            fwd_med=med([r["end_ay"] - r["start_ay"] for r in xs]),
            lat_med=med([abs(r["end_lx"] - r["start_lx"]) for r in xs]),
            recovered=rate(sum(r["next_ball"] == "自チーム" for r in xs), len(xs)),
            reach_final=sum(r["reach_final"] for r in xs),
            open_shots=sum(r["open_shots"] for r in xs),
            open_xg=round(sum(r["open_xg"] for r in xs), 4))
    return dict(
        n=len(rows), bands=bands,
        long30=rate(sum(r["dist"] >= 30 for r in rows), len(rows)),
        central50=rate(sum(r["dist"] >= 50 and r["end_lane"] == "中央" for r in rows), len(rows)),
        central50_of_50plus=rate(
            sum(r["dist"] >= 50 and r["end_lane"] == "中央" for r in rows),
            sum(r["dist"] >= 50 for r in rows)))

rep12 = {}
for side in ("ノジマ", "相手"):
    o = [r for r in rows12[side] if r["date"] != SENDAI]
    rep12[side] = dict(n=len(o), bands=dict(collections.Counter(r["band"] for r in o)),
                       expected_n=128 if side == "ノジマ" else 160, expected_bands=EXP_BANDS[side])
    rep12[side]["passed"] = (rep12[side]["n"] == rep12[side]["expected_n"]
                             and rep12[side]["bands"] == EXP_BANDS[side])
out["reproduction"]["T-12"] = rep12
out["sendai"]["T-12"] = {
    side: t12_summary([r for r in rows12[side] if r["date"] == SENDAI]) for side in ("ノジマ", "相手")}
assert out["sendai"]["T-12"]["ノジマ"]["n"] == BS["T-12 GK起点ノジマ"]["sendai_rows"] == 17
assert out["sendai"]["T-12"]["相手"]["n"] == BS["T-12 GK起点相手"]["sendai_rows"] == 24

# ---------------------------------------------------------------- Q-199 T-17/T-19
bins = json.loads((BASE / "minute-bins-canonical-2026-12-11.json").read_text(encoding="utf-8"))
BR = bins["rows"]
PIDS = {k: str(v) for k, v in bins["player_ids"].items()}
KIRYU = PIDS.get("Kiryu"); HAZE = PIDS.get("Hazekawa")
old_b = [r for r in BR if r["date"] != SENDAI]
new_b = [r for r in BR if r["date"] == SENDAI]
assert len(new_b) == BS["T-02/T-17/T-19 1分単位区間"]["sendai_rows"] == 97

def bins_summary(rows):
    A = [r for r in rows if r["sasai_on"] and not r["hazekawa_on"]]
    B = [r for r in rows if r["sasai_on"] and r["hazekawa_on"]]
    K = [r for r in rows if r["kiryu_on"]]
    def rec(S, pid):
        return sum(r["nojima_player_counts"].get(pid, {}).get("receptions", 0) for r in S) if pid else None
    return dict(
        bins=len(rows), actual_minutes=round(sum(r["actual_minutes_frame_dt"] for r in rows), 2),
        A_hazekawa_absent_sasai_on=dict(bins=len(A),
            actual_minutes=round(sum(r["actual_minutes_frame_dt"] for r in A), 2)),
        B_both_on=dict(bins=len(B),
            actual_minutes=round(sum(r["actual_minutes_frame_dt"] for r in B), 2)),
        sasai_absent_bins=len([r for r in rows if not r["sasai_on"]]),
        hazekawa_absent_all_bins=len([r for r in rows if not r["hazekawa_on"]]),
        K_kiryu_on=dict(bins=len(K),
            actual_minutes=round(sum(r["actual_minutes_frame_dt"] for r in K), 2),
            team_passes_completed=sum(r["nojima_passes_completed"] for r in K),
            kiryu_receptions=rec(K, KIRYU)),
        hazekawa_receptions_all=rec(rows, HAZE),
        team_passes_completed_all=sum(r["nojima_passes_completed"] for r in rows))

rep199 = bins_summary(old_b)
rep199["expected"] = dict(bins=856, A=189, B=638, K=177, sasai_absent=29)
rep199["passed"] = (rep199["bins"] == 856 and rep199["A_hazekawa_absent_sasai_on"]["bins"] == 189
                    and rep199["B_both_on"]["bins"] == 638 and rep199["K_kiryu_on"]["bins"] == 177
                    and rep199["sasai_absent_bins"] == 29)
out["reproduction"]["T-17/T-19"] = rep199
out["sendai"]["T-17/T-19"] = bins_summary(new_b)
out["sendai"]["T-17/T-19"]["kiryu_pid_found"] = KIRYU is not None
out["sendai"]["T-17/T-19"]["hazekawa_pid_found"] = HAZE is not None

out["all_reproduction_passed"] = bool(rep_f05["passed"] and rep12["ノジマ"]["passed"]
                                      and rep12["相手"]["passed"] and rep199["passed"])
(BASE / "night-q197-q199-fixedobs-2026-12-14.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=1))

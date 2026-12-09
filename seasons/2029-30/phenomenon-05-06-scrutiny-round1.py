#!/usr/bin/env python3
"""項目5・6 精査ラウンド1: 別経路再計算（2026-12-09）。
(1) 既存 extract() の行から方向閾値・レーン境界・除外感度と、
    中央化分類の窓／優先順位を変えた再分類一致率を計算する。
(2) 生フレーム／イベントから独立にセグメントを組み直し、
    1本目／入口より前のシュート・xG、15秒窓の重複、入口境界感度を監査する。
出力: phenomenon-05-06-scrutiny-round1.json
"""
import bisect, collections, importlib.util, json, math, pathlib, statistics
BASE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    "wc", BASE / "wide-to-central-and-regain-distribution-analysis.py")
wc = importlib.util.module_from_spec(spec); spec.loader.exec_module(wc)
B = wc.B

def rate(rows, key="shot"):
    n = len(rows); h = sum(1 for r in rows if r[key])
    return dict(n=n, hit=h, rate_pct=wc.pct(h, n))
def coarse(means):
    if means.startswith("パス到達"): return "パス到達"
    if means.startswith("クロス"): return "クロス到達"
    if means.startswith("保持者"): return "運搬"
    if "こぼれ" in means or "弾き返し" in means: return "こぼれ・弾き返し"
    return "判定保留"

def classify_variant(frames, seg_evs, entry_i, shot, nojima, opp, window, pass_first=False):
    cross_i = None
    for i in range(shot["frame_idx"], entry_i - 1, -1):
        if abs(frames[i]["_ball"][0]) > 9.16:
            cross_i = i + 1; break
    if cross_i is None: return "判定保留"
    cd = frames[cross_i]["displayTick"]
    win = [ev for ev in seg_evs if abs(ev["disp"] - cd) <= window]
    prior = [ev for ev in seg_evs if ev["team"] == nojima and ev["type"] in wc.SHOT_TYPES
             and ev["frame_idx"] < shot["frame_idx"] and ev["disp"] >= cd - 40]
    crosses = [ev for ev in win if ev["team"] == nojima and ev["type"] in wc.CROSS_TYPES and abs(ev["elx"]) <= 9.16]
    passes = [ev for ev in win if ev["team"] == nojima and ev["type"] in wc.PASS_TYPES and abs(ev["elx"]) <= 9.16]
    if prior and not crosses and not passes: return "こぼれ・弾き返し"
    order = [(passes, "パス到達"), (crosses, "クロス到達")] if pass_first else \
            [(crosses, "クロス到達"), (passes, "パス到達")]
    for evs_, label in order:
        if evs_: return label
    if [ev for ev in win if ev["team"] == opp]: return "こぼれ・弾き返し"
    holders = {frames[i]["holderSlot"] for i in range(max(entry_i, cross_i - 8),
                                                      min(shot["frame_idx"], cross_i + 8) + 1)}
    holders.discard(None)
    return "運搬" if len(holders) <= 1 else "判定保留"

orig_classify = wc.classify_centralize
def patched(frames, seg_evs, entry_i, shot, nojima, opp):
    out = orig_classify(frames, seg_evs, entry_i, shot, nojima, opp)
    out = dict(out)
    out["variants"] = {
        "window1s": classify_variant(frames, seg_evs, entry_i, shot, nojima, opp, 4),
        "window3s": classify_variant(frames, seg_evs, entry_i, shot, nojima, opp, 12),
        "window0s": classify_variant(frames, seg_evs, entry_i, shot, nojima, opp, 0),
        "pass_priority": classify_variant(frames, seg_evs, entry_i, shot, nojima, opp, 8, True),
    }
    return out
wc.classify_centralize = patched

entries, regains, ft_passes, all_shots = [], [], [], []
for m in B.collect_matches():
    e, r, p, s = wc.extract(m)
    entries += e; regains += r; ft_passes += p; all_shots += s
    print("extract", m["date"], len(e), len(r), flush=True)

out = {}
wf = [r for r in regains if r["first_dir"]]

# ---------- 項目5 感度 ----------
p5 = {}
thr = {}
for t in (0, 1, 2, 3, 5):
    if t == 0:
        back = [r for r in wf if r["first_gain_m"] < 0]
        fwd = [r for r in wf if r["first_gain_m"] >= 0]
    else:
        back = [r for r in wf if r["first_gain_m"] < -t]
        fwd = [r for r in wf if r["first_gain_m"] > t]
    thr[f"閾値{t}m"] = dict(back=rate(back), fwd=rate(fwd),
        fisher=wc.fisher(sum(r["shot"] for r in back), sum(not r["shot"] for r in back),
                         sum(r["shot"] for r in fwd), sum(not r["shot"] for r in fwd)))
p5["方向閾値感度"] = thr
p5["1本目クロス除外"] = {d: rate([r for r in wf if r["first_dir"] == d and r["first_type"] == "パス"])
                         for d in ("後ろ", "横", "前")}
p5["1本目種別構成"] = {d: dict(collections.Counter(r["first_type"] for r in wf if r["first_dir"] == d))
                       for d in ("後ろ", "横", "前")}
p5["パス限定完了率"] = {d: rate([r for r in wf if r["first_dir"] == d and r["first_type"] == "パス"],
                                "first_completed") for d in ("後ろ", "横", "前")}
p5["到達率_奪取時FT除外"] = {d: rate([r for r in wf if r["first_dir"] == d and r["regain_third"] != "ファイナルサード"],
                                      "reached_ft") for d in ("後ろ", "横", "前")}
p5["到達率_ay0以下限定"] = {d: rate([r for r in wf if r["first_dir"] == d and r["regain_ay"] <= 0],
                                     "reached_ft") for d in ("後ろ", "横", "前")}
p5["シュート率_ay0以下限定"] = {d: rate([r for r in wf if r["first_dir"] == d and r["regain_ay"] <= 0])
                                 for d in ("後ろ", "横", "前")}
# 5m帯標準化（共通重み=帯内後ろ+前）
bins = {}
for lo in range(-55, 35, 5):
    b = [r for r in wf if lo <= r["regain_ay"] < lo + 5 and r["first_dir"] == "後ろ"]
    f = [r for r in wf if lo <= r["regain_ay"] < lo + 5 and r["first_dir"] == "前"]
    if b or f: bins[f"{lo}〜{lo+5}"] = dict(back=rate(b), fwd=rate(f))
both = {k: v for k, v in bins.items() if v["back"]["n"] and v["fwd"]["n"]}
W = sum(v["back"]["n"] + v["fwd"]["n"] for v in both.values())
std_b = sum((v["back"]["n"] + v["fwd"]["n"]) / W * v["back"]["hit"] / v["back"]["n"] for v in both.values())
std_f = sum((v["back"]["n"] + v["fwd"]["n"]) / W * v["fwd"]["hit"] / v["fwd"]["n"] for v in both.values())
p5["奪取ay5m帯"] = bins
p5["5m帯標準化シュート率"] = dict(対象局面=W, 後ろ_pct=round(100 * std_b, 1), 前_pct=round(100 * std_f, 1),
                                  両方向ある帯数=len(both))
# ay帯 × 相手前方7人以上 同時層別
p5["ay帯x相手前方7人以上"] = {}
for label, fn in [("ay<-17", lambda r: r["regain_ay"] < -17),
                  ("-17〜0", lambda r: -17 <= r["regain_ay"] <= 0),
                  ("0<ay", lambda r: r["regain_ay"] > 0)]:
    sub = [r for r in wf if fn(r) and r["opp_ahead"] >= 7]
    p5["ay帯x相手前方7人以上"][label] = {d: rate([r for r in sub if r["first_dir"] == d]) for d in ("後ろ", "前")}
# leave-one-match-out
lomo = {}
for d in sorted({r["date"] for r in wf}):
    sub = [r for r in wf if r["date"] != d]
    b, f = rate([r for r in sub if r["first_dir"] == "後ろ"]), rate([r for r in sub if r["first_dir"] == "前"])
    lomo[d] = dict(back=b, fwd=f, diff_pt=round(b["rate_pct"] - f["rate_pct"], 1))
p5["1試合除外"] = lomo
p5["試合別符号"] = {d: {dir_: rate([r for r in wf if r["date"] == d and r["first_dir"] == dir_])
                        for dir_ in ("後ろ", "前")} for d in sorted({r["date"] for r in wf})}
out["phenomenon05"] = p5

# ---------- 項目6 感度 ----------
p6 = {}
def lane2(lx, c, w):
    return "中央" if abs(lx) <= c else "ハーフスペース" if abs(lx) <= w else "ワイド"
for c, w in [(7.16, 20.16), (9.16, 20.16), (11.16, 20.16), (9.16, 18.16), (9.16, 22.16)]:
    ent = {}
    for lane in ("ワイド", "ハーフスペース", "中央"):
        sub = [r for r in entries if lane2(r["entry_lx"], c, w) == lane]
        ent[lane] = dict(n=len(sub), share_pct=wc.pct(len(sub), len(entries)),
                         shot=rate(sub, "shot_after_entry"),
                         central_first_shot=rate(
                             [dict(r, _c=(r["first_shot_lx"] is not None and abs(r["first_shot_lx"]) <= c)) for r in sub], "_c"))
    shots_lane = collections.Counter(lane2(s["lx"], c, w) for s in all_shots)
    p6[f"レーン境界_中央{c}_ワイド{w}"] = dict(entries=ent, all_shots=dict(shots_lane))
cent = [r for r in entries if r["centralize"]]
agree = {}
for v in ("window1s", "window3s", "window0s", "pass_priority"):
    pairs = [(coarse(r["centralize"]["means"]), r["centralize"]["variants"][v]) for r in cent]
    agree[v] = dict(n=len(pairs), agree=sum(1 for a, b in pairs if a == b),
                    agree_pct=wc.pct(sum(1 for a, b in pairs if a == b), len(pairs)),
                    variant_counts=dict(collections.Counter(b for _, b in pairs)),
                    disagreements=[list(p) for p in pairs if p[0] != p[1]])
p6["中央化再分類一致率"] = agree
pass_det = [r["centralize"]["detail"] for r in cent
            if r["centralize"]["means"].startswith("パス到達") and r["centralize"]["detail"]]
cross_det = [r["centralize"]["detail"] for r in cent
             if r["centralize"]["means"].startswith("クロス") and r["centralize"]["detail"]]
p6["中央化パス限定_横移動中央値"] = dict(
    pass_n=len(pass_det), pass_median_lateral=round(statistics.median(d["lateral_m"] for d in pass_det), 2),
    pass_median_dist=round(statistics.median(d["dist_m"] for d in pass_det), 2),
    cross_n=len(cross_det),
    cross_median_lateral=round(statistics.median(d["lateral_m"] for d in cross_det), 2),
    all_detail_median_lateral=round(statistics.median(
        [d["lateral_m"] for d in pass_det + cross_det]), 2))
p6["xG集中"] = {}
for lane in ("ワイド", "ハーフスペース", "中央"):
    xs = sorted((r["xg"] for r in entries if r["entry_lane"] == lane), reverse=True)
    p6["xG集中"][lane] = dict(n=len(xs), xg_total=round(sum(xs), 2),
                              top1=round(xs[0], 2) if xs else 0,
                              top3_share_pct=wc.pct(sum(xs[:3]), sum(xs)) if sum(xs) else None)
lomo6 = {}
for d in sorted({r["date"] for r in entries}):
    sub = [r for r in entries if r["date"] != d]
    lomo6[d] = {lane: rate([r for r in sub if r["entry_lane"] == lane], "shot_after_entry")
                for lane in ("ワイド", "ハーフスペース", "中央")}
p6["1試合除外_入口別シュート率"] = lomo6
out["phenomenon06"] = p6

# ---------- 独立監査（生フレームから再構築） ----------
audit = dict(
    regain_shot_before_first=0, regain_xg_before_first=0.0, regain_shot_after_first=0,
    regain_first_corner=0, regain_first_throwin_excluded_segments=0,
    shot15_segment_bound_hits=0, shots_with_multiple_regains_in_prior15s=0,
    shots_with_any_regain_in_prior15s=0, all_shots=0,
    entry_shots_before=0, entry_xg_before=0.0, entry_shots_after=0, entry_xg_after=0.0,
    entry_xg_after_by_lane=collections.Counter(), entry_shots_after_by_lane=collections.Counter(),
    no_entry_seg_shots=0, entry_seg_shots_total=0,
    wide_half_first_noncentral_later_central=0,
    post_entry_dur_by_lane=collections.defaultdict(list),
    entry_boundary={str(d): collections.Counter() for d in (-2, 0, 2)},
    entry_boundary_shot={str(d): collections.Counter() for d in (-2, 0, 2)},
)
for m in B.collect_matches():
    frames, events = B.parse(m["path"])
    frames = [f for f in frames if f["period"] < 3]
    B.ORIENT.clear()
    for period in (1, 2):
        ys = [p[5] for f in frames[::200] if f["period"] == period
              for p in f["players"] if p[0] == 0 and p[4]]
        if ys: B.ORIENT[period] = -1 if sum(ys) / len(ys) > 0 else 1
    halfL = frames[-1]["halfL"] or 50.325
    nojima = m["nojima"]; opp = "away" if nojima == "home" else "home"
    sign = 1 if nojima == "home" else -1
    by_tick = {f["tick"]: i for i, f in enumerate(frames)}
    def ton(period, x, y):
        lx, ay = B.norm(period, x, y); return sign * lx, sign * ay
    cur = None
    for f in frames:
        if f["possession"] is not None: cur = f["possession"]
        f["_poss"] = cur
        f["_ball"] = ton(f["period"], f["ballX"] / 100, f["ballY"] / 100)
    evs = []
    for e in events:
        if e["tick"] not in by_tick: continue
        f = frames[by_tick[e["tick"]]]
        lx, ay = ton(f["period"], e["lat"], e["lon"])
        elx, eay = ton(f["period"], e["traj"][-1][0], e["traj"][-1][1]) if e["traj"] else (lx, ay)
        evs.append(dict(type=e["eventType"], flags=e["flags"], team=e["team"],
                        disp=f["displayTick"], period=f["period"], lx=lx, ay=ay,
                        elx=elx, eay=eay, frame_idx=by_tick[e["tick"]]))
    evs.sort(key=lambda r: r["frame_idx"])
    segs, start = [], 0
    for i in range(1, len(frames) + 1):
        if i == len(frames) or frames[i]["_poss"] != frames[start]["_poss"] \
                or frames[i]["period"] != frames[start]["period"]:
            segs.append((start, i - 1)); start = i
    ev_idx = [ev["frame_idx"] for ev in evs]
    regain_starts = []  # (disp, period)
    for si, (s, e_idx) in enumerate(segs):
        if frames[s]["_poss"] != nojima: continue
        prev = frames[segs[si - 1][0]]["_poss"] if si > 0 and \
            frames[segs[si - 1][0]]["period"] == frames[s]["period"] else None
        seg_evs = evs[bisect.bisect_left(ev_idx, s):bisect.bisect_right(ev_idx, e_idx)]
        shots = [ev for ev in seg_evs if ev["team"] == nojima and ev["type"] in wc.SHOT_TYPES]
        def xg_of(sh):
            j = min(sh["frame_idx"] + 20, len(frames) - 1)
            return max(0.0, frames[j][nojima]["xg"] - frames[sh["frame_idx"]][nojima]["xg"]) \
                if frames[j]["period"] == frames[s]["period"] else 0.0
        entry_i = next((i for i in range(s, e_idx + 1) if frames[i]["_ball"][1] > halfL / 3), None)
        for d in (-2, 0, 2):
            ei = next((i for i in range(s, e_idx + 1) if frames[i]["_ball"][1] > halfL / 3 + d), None)
            if ei is not None:
                lane = wc.lane_of(frames[ei]["_ball"][0])
                audit["entry_boundary"][str(d)][lane] += 1
                if any(sh["frame_idx"] >= ei for sh in shots):
                    audit["entry_boundary_shot"][str(d)][lane] += 1
        if entry_i is None:
            audit["no_entry_seg_shots"] += len(shots)
        else:
            lane = wc.lane_of(frames[entry_i]["_ball"][0])
            audit["entry_seg_shots_total"] += len(shots)
            audit["post_entry_dur_by_lane"][lane].append(
                (frames[e_idx]["displayTick"] - frames[entry_i]["displayTick"]) / 4)
            for sh in shots:
                if sh["frame_idx"] < entry_i:
                    audit["entry_shots_before"] += 1; audit["entry_xg_before"] += xg_of(sh)
                else:
                    audit["entry_shots_after"] += 1; audit["entry_xg_after"] += xg_of(sh)
                    audit["entry_xg_after_by_lane"][lane] += xg_of(sh)
                    audit["entry_shots_after_by_lane"][lane] += 1
            after = [sh for sh in shots if sh["frame_idx"] >= entry_i]
            if lane != "中央" and after and wc.lane_of(after[0]["lx"]) != "中央" \
                    and any(wc.lane_of(sh["lx"]) == "中央" for sh in after[1:]):
                audit["wide_half_first_noncentral_later_central"] += 1
        if prev != opp: continue
        regain_starts.append((frames[s]["displayTick"], frames[s]["period"]))
        dist = [ev for ev in seg_evs if ev["team"] == nojima
                and ev["type"] in wc.PASS_TYPES + wc.CROSS_TYPES and not (ev["flags"] & wc.THROW_IN_BIT)]
        throwins = [ev for ev in seg_evs if ev["team"] == nojima
                    and ev["type"] in wc.PASS_TYPES + wc.CROSS_TYPES and (ev["flags"] & wc.THROW_IN_BIT)]
        if throwins and (not dist or throwins[0]["frame_idx"] < dist[0]["frame_idx"]):
            audit["regain_first_throwin_excluded_segments"] += 1
        if any(sh["disp"] - frames[s]["displayTick"] <= 60 for sh in shots):
            audit["shot15_segment_bound_hits"] += 1
        if dist:
            first = dist[0]
            if first["flags"] & wc.CORNER_BIT: audit["regain_first_corner"] += 1
            for sh in shots:
                if sh["frame_idx"] < first["frame_idx"]:
                    audit["regain_shot_before_first"] += 1
                    audit["regain_xg_before_first"] += xg_of(sh)
                else:
                    audit["regain_shot_after_first"] += 1
    for ev in evs:
        if ev["team"] == nojima and ev["type"] in wc.SHOT_TYPES:
            audit["all_shots"] += 1
            k = sum(1 for disp, per in regain_starts
                    if per == ev["period"] and 0 <= ev["disp"] - disp <= 60)
            if k >= 1: audit["shots_with_any_regain_in_prior15s"] += 1
            if k >= 2: audit["shots_with_multiple_regains_in_prior15s"] += 1
    print("audit", m["date"], flush=True)

audit["regain_xg_before_first"] = round(audit["regain_xg_before_first"], 3)
audit["entry_xg_before"] = round(audit["entry_xg_before"], 3)
audit["entry_xg_after"] = round(audit["entry_xg_after"], 3)
audit["entry_xg_after_by_lane"] = {k: round(v, 3) for k, v in audit["entry_xg_after_by_lane"].items()}
audit["entry_shots_after_by_lane"] = dict(audit["entry_shots_after_by_lane"])
audit["post_entry_dur_median_by_lane"] = {
    k: round(statistics.median(v), 1) for k, v in audit["post_entry_dur_by_lane"].items()}
del audit["post_entry_dur_by_lane"]
audit["entry_boundary"] = {k: dict(v) for k, v in audit["entry_boundary"].items()}
audit["entry_boundary_shot"] = {k: dict(v) for k, v in audit["entry_boundary_shot"].items()}
out["independent_audit"] = audit

dest = BASE / "phenomenon-05-06-scrutiny-round1.json"
dest.write_text(json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps(out, ensure_ascii=False, indent=1))

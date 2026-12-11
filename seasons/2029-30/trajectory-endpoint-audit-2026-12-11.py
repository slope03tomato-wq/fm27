#!/usr/bin/env python3
"""軌跡終点の意味の精査（2026-12-11、決定C維持＝記録形式の検証のみ）。

問い: fmlensイベント traj[-1]（軌跡終点）は、実現した着地・遮断地点か、
蹴った時点でエンジンが持っていた行き先か、事後の投影か。

方法: 9試合・両チームのパス(7/8/10/11)・クロス(12/13/15/16)・
クリア等(24)・シュート(1-5)について、フレームの実ボール位置（4Hz、
フレーム間は線分で補間）が終点へどこまで近づいたかを、蹴ったフレームから
完了フレーム+4フレーム（completionTick が蹴った後8秒以内で正常な場合。
それ以外は8秒まで）で測る。+4は、フレームのボール位置がイベント時刻より
1〜2フレーム遅れて動き始める（実系列で確認。完了tickちょうどで切ると
通ったパスでも終点まで中央値2.84m残る）ための補正で、完了tickちょうどの
値と最接近の時刻ずれも診断として併記する。あわせて最接近点の弦上の進捗
（0=始点,1=終点）と
弦からの横ずれ、終点のピッチ外の程度、終点座標と近接イベント座標の完全一致、
終点への最寄り味方の距離（蹴った時点／完了時点）を出す。

座標はノジマ基準のまま（距離・幾何は回転で不変）。出力は同名JSON。
"""
import collections, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
_src = (BASE / "t07-open-play-recount-2026-12-10.py").read_text(encoding="utf-8")
_head, _sep, _ = _src.partition("# ------------------------------------------------------------ 全試合の処理")
assert _sep
G = {"__file__": str(BASE / "t07-open-play-recount-2026-12-10.py"), "__name__": "t07_head"}
exec(compile(_head, "t07-open-play-recount(head)", "exec"), G)
B, Match = G["B"], G["Match"]

KINDS = {**{t: "パス" for t in (7, 8, 10, 11)}, **{t: "クロス" for t in (12, 13, 15, 16)},
         24: "クリア等", **{t: "シュート" for t in (1, 2, 3, 4, 5)}}


def seg_dist(p, a, b):
    vx, vy = b[0] - a[0], b[1] - a[1]
    L2 = vx * vx + vy * vy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0]-a[0])*vx + (p[1]-a[1])*vy) / L2))
    c = (a[0] + t*vx, a[1] + t*vy)
    return math.hypot(p[0]-c[0], p[1]-c[1]), c, t


def q(xs, p):
    xs = sorted(xs)
    return round(xs[min(len(xs)-1, int(p*len(xs)))], 2) if xs else None


rows = []
for m in B.collect_matches():
    M = Match(m)
    F = M.frames
    # 完全一致照合用: 座標 -> イベント一覧
    by_coord = collections.defaultdict(list)
    for e in M.events:
        by_coord[(e["lat"], e["lon"])].append(e)
    for e in M.events:
        if e["eventType"] not in KINDS or not e.get("traj"):
            continue
        i, per = e["_i"], F[e["_i"]]["per"]
        comp = M.by_tick.get(e["completionTick"])
        comp_ok = comp is not None and 0 < e["completionTick"] - e["tick"] <= 32 and F[comp]["per"] == per
        j = comp if comp_ok else i
        if not comp_ok:
            while j + 1 < len(F) and F[j+1]["per"] == per and F[j+1]["dt"] - F[i]["dt"] <= 32:
                j += 1
        start = M.conv(per, e["traj"][0][0], e["traj"][0][1])
        end = M.conv(per, e["traj"][-1][0], e["traj"][-1][1])
        j_comp = j
        if comp_ok:  # ボール表示の1〜2フレーム遅れの補正
            while j < min(j_comp + 4, len(F)-1) and F[j+1]["per"] == per:
                j += 1
        ball = [(F[k]["blx"], F[k]["bay"]) for k in range(i, j + 1)]
        if len(ball) < 2:
            ball = ball * 2
        cands = [(seg_dist(end, ball[k], ball[k+1]), k) for k in range(len(ball)-1)]
        (min_d, closest, _t), k_min = min(cands, key=lambda x: x[0][0])
        ball_c = ball[:max(2, j_comp - i + 1)]
        min_d_comp = min(seg_dist(end, ball_c[k], ball_c[k+1])[0]
                         for k in range(len(ball_c)-1))
        vx, vy = end[0]-start[0], end[1]-start[1]
        L = math.hypot(vx, vy)
        b_end = closest
        prog = ((b_end[0]-start[0])*vx + (b_end[1]-start[1])*vy) / (L*L) if L else None
        lat = abs((b_end[0]-start[0])*vy - (b_end[1]-start[1])*vx) / L if L else None
        raw = M.raw_by_tick.get(F[i]["tick"]) or {}
        halfL, halfW = F[i]["halfL"], raw.get("halfW") or 34.0
        out_m = max(0.0, abs(end[1]) - halfL, abs(end[0]) - halfW)
        # 終点と完全一致する他イベント（前後40tick以内）
        exact = [o for o in by_coord.get(tuple(e["traj"][-1]), [])
                 if o is not e and abs(o["tick"] - e["tick"]) <= 40]
        def nearest_mate(k):
            pos = F[k][e["team"]]
            ds = [math.hypot(lx-end[0], ay-end[1]) for slot, lx, ay in pos
                  if slot % 18 != e["playerSlot"]]
            return min(ds) if ds else None
        rows.append(dict(
            date=m["date"], kind=KINDS[e["eventType"]], type=e["eventType"],
            completed=e["receiverSlot"] != 255, flags=e["flags"],
            n_traj=len(e["traj"]), mid_eq_end=len(e["traj"]) >= 2 and e["traj"][-2] == e["traj"][-1],
            start_eq_event=e["traj"][0] == (e["lat"], e["lon"]),
            comp_ok=bool(comp_ok), dur_ticks=(e["completionTick"]-e["tick"]) if comp_ok else None,
            chord_m=round(L, 2), min_ball_dist_m=round(min_d, 2),
            min_dist_at_completion_m=round(min_d_comp, 2),
            min_offset_frames=(i + k_min - j_comp) if comp_ok else None,
            progress_at_window_end=round(prog, 3) if prog is not None else None,
            lateral_at_window_end_m=round(lat, 2) if lat is not None else None,
            end_out_of_pitch_m=round(out_m, 2),
            exact_event_types=sorted({o["eventType"] for o in exact}),
            nearest_mate_kick_m=round(nearest_mate(i), 2) if nearest_mate(i) is not None else None,
            nearest_mate_end_m=round(nearest_mate(j), 2) if nearest_mate(j) is not None else None,
        ))
    print(m["date"], "done", len(rows), flush=True)


def summarize(rs):
    n = len(rs)
    if not n:
        return dict(n=0)
    md = [r["min_ball_dist_m"] for r in rs]
    far = [r for r in rs if r["min_ball_dist_m"] > 3]
    return dict(
        n=n, comp_ok=sum(r["comp_ok"] for r in rs),
        min_dist_median=q(md, .5), min_dist_p90=q(md, .9),
        within_1m=sum(d <= 1 for d in md), within_3m=sum(d <= 3 for d in md),
        over_3m=len(far), over_10m=sum(d > 10 for d in md),
        chord_median=q([r["chord_m"] for r in rs], .5),
        end_out_pitch=sum(r["end_out_of_pitch_m"] > 0 for r in rs),
        end_out_over_5m=sum(r["end_out_of_pitch_m"] > 5 for r in rs),
        end_out_max=max(r["end_out_of_pitch_m"] for r in rs),
        exact_event=sum(bool(r["exact_event_types"]) for r in rs),
        exact_types=dict(collections.Counter(t for r in rs for t in r["exact_event_types"])),
        far_progress_median=q([r["progress_at_window_end"] for r in far
                               if r["progress_at_window_end"] is not None], .5),
        far_progress_lt_0_8=sum((r["progress_at_window_end"] or 9) < 0.8 for r in far),
        far_lateral_median=q([r["lateral_at_window_end_m"] for r in far
                              if r["lateral_at_window_end_m"] is not None], .5),
        nearest_mate_kick_median=q([r["nearest_mate_kick_m"] for r in rs
                                    if r["nearest_mate_kick_m"] is not None], .5),
        nearest_mate_end_median=q([r["nearest_mate_end_m"] for r in rs
                                   if r["nearest_mate_end_m"] is not None], .5),
        far_nearest_mate_kick_median=q([r["nearest_mate_kick_m"] for r in far
                                        if r["nearest_mate_kick_m"] is not None], .5),
        far_nearest_mate_end_median=q([r["nearest_mate_end_m"] for r in far
                                       if r["nearest_mate_end_m"] is not None], .5),
        min_dist_at_completion_median=q([r["min_dist_at_completion_m"] for r in rs], .5),
        min_offset_frames_median=q([r["min_offset_frames"] for r in rs
                                    if r["min_offset_frames"] is not None], .5),
        far_progress_ge_0_95=sum((r["progress_at_window_end"] or 0) >= 0.95 for r in far),
    )


out = dict(
    title="軌跡終点 traj[-1] の意味の精査（9試合・両チーム）",
    structure=dict(
        n=len(rows),
        n_traj=dict(collections.Counter(r["n_traj"] for r in rows)),
        mid_eq_end=sum(r["mid_eq_end"] for r in rows),
        start_eq_event=sum(r["start_eq_event"] for r in rows)),
    by_kind_completed={f"{k}・{'受け手あり' if c else '受け手なし'}":
                       summarize([r for r in rows if r["kind"] == k and r["completed"] == c])
                       for k in ("パス", "クロス", "クリア等", "シュート") for c in (True, False)},
    by_type={str(t): summarize([r for r in rows if r["type"] == t])
             for t in sorted({r["type"] for r in rows})},
    # 完了時刻が正常なものだけ（窓の取り方の感度）
    comp_ok_only={f"{k}・{'受け手あり' if c else '受け手なし'}":
                  summarize([r for r in rows if r["kind"] == k and r["completed"] == c and r["comp_ok"]])
                  for k in ("パス", "クロス", "クリア等", "シュート") for c in (True, False)},
    # 弦の長さ帯（未完了パス・クロス。短い供給は終点に近づきやすい）
    incomplete_by_chord={
        f"{k} {lo}-{hi}m": summarize([r for r in rows if r["kind"] == k and not r["completed"]
                                      and lo <= r["chord_m"] < hi])
        for k in ("パス", "クロス") for lo, hi in ((0, 15), (15, 30), (30, 999))},
)
path = BASE / "trajectory-endpoint-audit-2026-12-11.json"
path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(out["structure"], ensure_ascii=False))
for k, v in out["by_kind_completed"].items():
    print(k, json.dumps(v, ensure_ascii=False))

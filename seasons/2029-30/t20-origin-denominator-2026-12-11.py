#!/usr/bin/env python3
"""T-20 起点側分母の測定（2026-12-11、決定C維持＝設定変更・試行なし）。

定義は t20-origin-denominator-definition-2026-12-11.md で結果を見る前に固定した
（2026-12-11 11:10 JST）。要旨:
- 土台: 9試合・両チーム、セットプレー除外区間方式のオープンプレー局面で、
  ボールが最初にエリア内に入るフレーム（最初のシュートより前）または最初の
  シュートのうち早いほうより前に蹴られた、自チームのパス・クロス
  （スローイン除外）。蹴った場所はエリア外。
- 対照分母（起点のみ）: ゴールラインからの深さ40m以内、狙いを問わない。
- 主分母（狙い代理）: 対照のうち、向きの直線がペナルティエリアの矩形に当たる
  供給。狙いは観測できないため代理である。向きは当初フレームのボール移動で
  取ったが、被覆診断で時刻ずれ（イベントのフレームが蹴る瞬間の1〜2フレーム前）
  とクロスの曲がりにより故障が判明し、定義書§7の改訂（v2）で、事前に感度と
  して列挙していたイベント軌跡の弦の方向を主とし、フレーム向きは感度に回した。
  軌跡終点の位置そのものと通ったかどうかは分母の判定に使わない。
- 狙った受け手代理: 直線から6m以内の味方候補のうち直線に一番近い1人。
  直線上の守備者は直線から3m以内・エリア入口予定点まで。
- 結末4区分: エリア到達・受け手あり／到達・受け手なし／手前で味方に通った
  （失敗ではない）／手前未完了（遮断・インターセプト・逸れ等、内訳は一意でない）。
- xG主 = その供給が局面の最初の進入供給だった場合だけ局面xG（シュート単位
  帰属）、それ以外0。補助 = 供給後の同一局面シュートxG合計（重複あり）。
- 予測は試合×チーム18組を抜く交差検証で 配置のみ8量／+狙い代理／+蹴った直後の
  ボール速度 の3段。境界は速度4.5m/s超・向き45度以内、角度帯10/20度で固定。
- 感度は定義書に列挙したものだけ（v1フレーム向き・深さ無制限・ファイナルサード
  のみ、候補の幅3m/10mの一致率）。
- 同時に仮説E味方分27%（走って前向き58局面 対 走って前向きでない83局面、
  味方シュート9対11局面）の台帳と恒等式分解を出す。小母数で結論はしない。

抽出は t20-opponent-contrast-2026-12-11.py の extract_entries を定義不変で
再実行し、585局面・進入者261・進入供給426本・通った160本・走って前向き32本と
主要フィールド・進入角度261件の一致を照合し、不一致なら停止する。
出力: t20-origin-denominator-2026-12-11.json ＋ -fig1.png / -fig2.png
"""
import collections, json, math, pathlib, statistics as st, sys

import numpy as np

BASE = pathlib.Path(__file__).resolve().parent

# --- Q-132（2026-12-12、承認A-6(1)）: 凍結assertの部分集合化 ---
# 既存9試合（発見標本）の日付。門（件数・照合・値のassert）は全行でなく
# この部分集合に対して旧件数を再現する形へ書き換えた。新規試合の行は
# 門の対象から外れるだけで、抽出・集計の流れからは落とさない。
# 定義・母数・境界は不変（postmatch-fixed-observation-2026-12-11.md §7-1）。
BASELINE_DATES = frozenset((
    "2029-08-26", "2029-09-01", "2029-09-16", "2029-09-22", "2029-09-26",
    "2029-10-07", "2029-10-13", "2029-10-20", "2029-10-24"))


def _base(rows):
    """既存9試合分の部分集合（発見標本）だけを返す。"""
    return [r for r in rows if r.get("date") in BASELINE_DATES]

sys.path.insert(0, str(BASE))
from fmlens_metrics import goal_angle_deg  # noqa: E402

_src = (BASE / "t20-opponent-contrast-2026-12-11.py").read_text(encoding="utf-8")
_head, _sep, _ = _src.partition("\n# ------------------------------------------------------------ 全試合\n")
assert _sep
_old = "        records.append(rec)\n    return records, ft_rows, dict(diag)"
_new = ('        rec.update(_k=k, _halfL=halfL, _a=a, _ob=ob,\n'
        '                   _supply_i=(e["_i"] if e is not None else None))\n'
        "        records.append(rec)\n    return records, ft_rows, dict(diag)")
assert _head.count(_old) == 1
G = {"__file__": str(BASE / "t20-opponent-contrast-2026-12-11.py"), "__name__": "t20_opp_head"}
exec(compile(_head.replace(_old, _new), "t20-opponent-contrast(head+refs)", "exec"), G)
B, LP, Match, View = G["B"], G["LP"], G["Match"], G["View"]
extract_entries, angle_between, in_box, lane_of = (G["extract_entries"], G["angle_between"],
                                                   G["in_box"], G["lane_of"])
PASS, CROSS, SHOT = G["PASS"], G["CROSS"], G["SHOT"]
setpiece_exclusion_intervals = G["setpiece_exclusion_intervals"]
apply_setpiece_split = G["apply_setpiece_split"]

FAST, FWD = 4.5, 45.0
DEPTH_MAX, CAND_W, DEF_W = 40.0, 6.0, 3.0
OUT4 = ("エリア到達・受け手あり", "エリア到達・受け手なし", "手前で味方に通った", "手前未完了")


def band(a):
    return "10度未満" if a < 10 else "10度以上20度未満" if a < 20 else "20度以上"


def ray_box(ox, oy, dx, dy, halfL):
    """原点(ox,oy)から単位方向(dx,dy)の直線とエリア矩形の交わり。 (t_in,t_out) か None。"""
    t0, t1 = 0.0, 1e9
    for o, d, lo, hi in ((ox, dx, -20.16, 20.16), (oy, dy, halfL - 16.5, halfL)):
        if abs(d) < 1e-12:
            if o < lo or o > hi:
                return None
            continue
        ta, tb = (lo - o) / d, (hi - o) / d
        if ta > tb:
            ta, tb = tb, ta
        t0, t1 = max(t0, ta), min(t1, tb)
        if t0 > t1:
            return None
    return (t0, t1) if t1 > 0 else None


def player_state(V, rf, p, halfL):
    u = V.body_vector(rf["period"], p["angle"])
    deg = angle_between(u, (0 - p["lx"], halfL - p["ay"]))
    depth = halfL - p["ay"]
    return dict(pid=p["pid"], lx=round(p["lx"], 2), ay=round(p["ay"], 2),
                depth_m=round(depth, 2), speed_ms=p["speed_ms"], facing_deg=deg,
                angle_deg=round(goal_angle_deg(p["lx"], depth), 2),
                goal_dist_m=round(math.hypot(p["lx"], depth), 2),
                fast_forward=bool((p["speed_ms"] or 0) > FAST and (deg or 999) <= FWD),
                in_box=bool(in_box(p["lx"], p["ay"], halfL)))


entries, supplies, diag = [], [], collections.Counter()
for m in B.collect_matches():
    M = Match(m)
    F = M.frames
    for lab, team in (("ノジマ", M.noj), ("相手", M.opp)):
        V = View(M, team)
        roles = V.roles()
        recs, _, _ = extract_entries(M, m, team, lab)
        for r in recs:
            r["team"] = lab
            # 味方分切り分け用のシュート・直前供給（進入者あり局面のみ）
            if r.get("entrant_pid") is not None and r.get("how_speed_x_facing"):
                a, ob, halfL = r["_a"], r["_ob"], r["_halfL"]
                shots = [e for e in M.events if e["team"] == team and a <= e["_i"] <= ob
                         and e["eventType"] in SHOT]
                r["_shot"] = None
                if shots:
                    s0 = shots[0]
                    slx, say = V.conv(F[s0["_i"]]["per"], s0["lat"], s0["lon"])
                    sup = [e for e in M.events if e["team"] == team and a <= e["_i"] < s0["_i"]
                           and e["eventType"] in tuple(PASS) + tuple(CROSS)]
                    e1 = sup[-1] if sup else None
                    r["_shot"] = dict(
                        shooter_pid=s0["playerId"], shot_xg=s0.get("_xg", 0.0),
                        shot_lx=round(slx, 2), shot_depth_m=round(halfL - say, 2),
                        shot_angle_deg=round(goal_angle_deg(slx, halfL - say), 2),
                        shot_goal_dist_m=round(math.hypot(slx, halfL - say), 2),
                        seconds_entry_to_shot=round((F[s0["_i"]]["dt"] - F[r["_k"]]["dt"]) / 4, 2),
                        goals=sum(x["eventType"] == 1 for x in shots),
                        prev_supply=(None if e1 is None else dict(
                            kind="クロス" if e1["eventType"] in CROSS else "パス",
                            supplier_pid=e1["playerId"],
                            supplier_is_entrant=bool(e1["playerId"] == r["entrant_pid"]),
                            receiver_is_shooter=bool(e1["receiverSlot"] != 255
                                                     and e1["receiverId"] == s0["playerId"]),
                            has_receiver=bool(e1["receiverSlot"] != 255),
                            throw=bool(e1["flags"] & 8),
                            seconds_after_entry=round((F[e1["_i"]]["dt"] - F[r["_k"]]["dt"]) / 4, 2),
                            seconds_before_shot=round((F[s0["_i"]]["dt"] - F[e1["_i"]]["dt"]) / 4, 2))))
            entries.append(r)
        entry_by_seq = {r["seq_id"]: r for r in recs}

        tev = M.team_events(team)
        intervals = setpiece_exclusion_intervals(F, team, tev)
        for n, (a, b) in enumerate(LP.seq_indices(F, team)):
            sp = apply_setpiece_split(a, b, intervals)
            ob = sp["open_b"]
            if ob < a:
                continue
            halfL = F[a]["halfL"]
            seq_id = f'{m["date"]}-{lab}-{n}'
            shots = [e for e in tev if a <= e["_i"] <= ob and e["eventType"] in SHOT]
            first_shot = shots[0]["_i"] if shots else None
            end_pre = (first_shot - 1) if shots else ob
            k_box = next((k for k in range(a, end_pre + 1) if in_box(*V.ball(F[k]), halfL)), None)
            stops = [x for x in (k_box, first_shot) if x is not None]
            stop = min(stops) if stops else ob + 1
            ent_rec = entry_by_seq.get(seq_id)
            for e in tev:
                i = e["_i"]
                if not (a <= i <= ob and i < stop and e["eventType"] in tuple(PASS) + tuple(CROSS)):
                    continue
                if e["flags"] & 8:
                    diag["スローイン除外"] += 1
                    continue
                klx, kay = V.conv(F[i]["per"], e["lat"], e["lon"])
                depth = halfL - kay
                r = dict(seq_id=seq_id, date=m["date"], opponent=m["opponent"], team=lab,
                         beleza=M.beleza, kick_i=i, tick=e["tick"], event_type=e["eventType"],
                         kind="クロス" if e["eventType"] in CROSS else "パス",
                         supplier_pid=e["playerId"], supplier_role=roles.get(e["playerId"]),
                         kick_lx=round(klx, 2), kick_ay=round(kay, 2),
                         kick_depth_m=round(depth, 2), kick_lane=lane_of(klx),
                         kick_in_box=bool(in_box(klx, kay, halfL)), halfL=round(halfL, 2),
                         has_receiver=bool(e["receiverSlot"] != 255),
                         receiver_pid=e["receiverId"] if e["receiverSlot"] != 255 else None,
                         minute=round(F[i]["dt"] / 240, 1))
                r["receiver_role"] = roles.get(r["receiver_pid"]) if r["receiver_pid"] else None
                # ---- 蹴った直後の向き（主）と軌跡終点方向（感度）
                bx, by = V.ball(F[i])
                direction = None
                for lag in (2, 3, 4):
                    j = i + lag
                    if j < len(F) and F[j]["per"] == F[i]["per"]:
                        cx, cy = V.ball(F[j])
                        d = math.hypot(cx - bx, cy - by)
                        if d >= 1.5:
                            direction = ((cx - bx) / d, (cy - by) / d, lag)
                            break
                r["direction_lag_frames"] = direction[2] if direction else None
                # v1フレーム向きは感度・診断（定義書§7。時刻ずれと曲がりで故障）
                r["frame_ray_hits_box"] = bool(
                    direction and ray_box(klx, kay, direction[0], direction[1], halfL))
                # 主（v2）: イベント軌跡の弦の方向。終点の位置は判定に使わない
                direction = None
                r["traj_end_in_box"] = None
                if e.get("traj"):
                    tx, ty = V.conv(F[i]["per"], *e["traj"][-1])
                    d = math.hypot(tx - klx, ty - kay)
                    r.update(traj_end_lx=round(tx, 2), traj_end_depth_m=round(halfL - ty, 2),
                             traj_end_in_box=bool(in_box(tx, ty, halfL)),
                             traj_chord_m=round(d, 2))
                    if d >= 0.5:
                        direction = ((tx - klx) / d, (ty - kay) / d, None)
                r["direction_known"] = direction is not None
                hit = ray_box(klx, kay, direction[0], direction[1], halfL) if direction else None
                r["ray_hits_box"] = bool(hit)
                # ---- 蹴った直後のボール速度（3フレーム間のフレーム間速度の最大）
                speeds = []
                for j in range(i, min(i + 3, len(F) - 1)):
                    if F[j + 1]["per"] == F[j]["per"] and F[j + 1]["dt"] > F[j]["dt"]:
                        p0, p1 = V.ball(F[j]), V.ball(F[j + 1])
                        speeds.append(math.hypot(p1[0] - p0[0], p1[1] - p0[1])
                                      / ((F[j + 1]["dt"] - F[j]["dt"]) / 4))
                r["initial_ball_speed_ms"] = round(max(speeds), 2) if speeds else None
                # ---- 蹴った瞬間の配置（供給時点測定の受け手非同定8量と同一）
                rf, plist = V.players_at(F[i]["tick"])
                own = [p for p in plist if p["team"] == team]
                dfn = [p for p in plist if p["team"] == V.def_team]
                dfield = [p for p in dfn if p["slot"] != V.gk_def]
                mates = [p for p in own if p["slot"] != V.gk_own and p["pid"] != e["playerId"]]
                mst = [player_state(V, rf, p, halfL) for p in mates] if rf else []
                depths = sorted(halfL - p["ay"] for p in dfield)
                near_goal = [s["angle_deg"] for s in mst if 0 <= s["depth_m"] <= 30]
                r.update(kick_cross=1 if r["kind"] == "クロス" else 0,
                         kick_abs_lx=abs(r["kick_lx"]),
                         kick_n_ff_mates=sum(s["fast_forward"] for s in mst),
                         kick_n_own_box=sum(s["in_box"] for s in mst),
                         kick_n_def_box=sum(1 for p in dfield if in_box(p["lx"], p["ay"], halfL)),
                         kick_line_depth_m=round(depths[3], 2) if len(depths) >= 4 else None,
                         kick_max_mate_angle=max(near_goal) if near_goal else 0.0)
                # ---- 狙い代理（候補・直線上の守備者）
                r["_mates_ray"], r["_defs_ray"] = [], []
                if hit:
                    t_in, t_out = hit
                    dx, dy = direction[0], direction[1]
                    r.update(ray_dist_to_box_m=round(t_in, 2), ray_exit_m=round(t_out, 2),
                             ray_entry_lx=round(klx + dx * t_in, 2),
                             ray_entry_depth_m=round(halfL - (kay + dy * t_in), 2))
                    r["ray_entry_abs_lx"] = abs(r["ray_entry_lx"])
                    r["ray_entry_region"] = "中央" if r["ray_entry_abs_lx"] <= 9.16 else "ポケット"
                    for s in mst:
                        vx, vy = s["lx"] - klx, s["ay"] - kay
                        t = vx * dx + vy * dy
                        perp = abs(vx * dy - vy * dx)
                        r["_mates_ray"].append(dict(s, t_m=round(t, 2), perp_m=round(perp, 2),
                                                    role=roles.get(s["pid"])))
                    for p in dfield:
                        vx, vy = p["lx"] - klx, p["ay"] - kay
                        t = vx * dx + vy * dy
                        r["_defs_ray"].append(dict(pid=p["pid"], t_m=round(t, 2),
                                                   perp_m=round(abs(vx * dy - vy * dx), 2)))
                    cand = [s for s in r["_mates_ray"]
                            if 3 <= s["t_m"] <= t_out + 5 and s["perp_m"] <= CAND_W]
                    cand.sort(key=lambda s: (s["perp_m"], s["t_m"]))
                    on_ray = [s for s in r["_defs_ray"] if 2 <= s["t_m"] <= t_in]
                    r.update(
                        n_candidates=len(cand),
                        candidate_pids=[s["pid"] for s in cand],
                        cand_max_angle=max((s["angle_deg"] for s in cand), default=0.0),
                        cand_min_goal_dist_m=min((s["goal_dist_m"] for s in cand), default=None),
                        cand_any_ff=int(any(s["fast_forward"] for s in cand)),
                        n_ff_candidates=sum(s["fast_forward"] for s in cand),
                        proxy=(None if not cand else {k: cand[0].get(k) for k in (
                            "pid", "role", "lx", "depth_m", "speed_ms", "facing_deg", "angle_deg",
                            "goal_dist_m", "fast_forward", "in_box", "t_m", "perp_m")}),
                        n_def_on_ray=sum(s["perp_m"] <= DEF_W for s in on_ray),
                        def_min_perp_m=round(min([s["perp_m"] for s in on_ray] + [10.0]), 2))
                    r["def_min_perp_capped"] = min(r["def_min_perp_m"], 10.0)
                # ---- 飛行と結末4区分
                comp_k = M.by_tick.get(e["completionTick"])
                if comp_k is None or not (0 < e["completionTick"] - e["tick"] <= 32):
                    diag["完了フレーム異常（8秒までで代用）"] += 1
                    comp_k = i
                    while (comp_k + 1 < len(F) and comp_k + 1 <= i + 32
                           and F[comp_k + 1]["per"] == F[i]["per"]):
                        comp_k += 1
                box_frames = [k for k in range(i + 1, comp_k + 1)
                              if k < len(F) and in_box(*V.ball(F[k]), halfL)]
                r["reached_box"] = bool(box_frames)
                r["reached_only_beyond_goalline"] = bool(
                    box_frames and all(V.ball(F[k])[1] > halfL for k in box_frames))
                r["flight_s"] = round((F[comp_k]["dt"] - F[i]["dt"]) / 4, 2)
                r["outcome4"] = (OUT4[0] if r["reached_box"] and r["has_receiver"] else
                                 OUT4[1] if r["reached_box"] else
                                 OUT4[2] if r["has_receiver"] else OUT4[3])
                r["entry_ff"] = r["entry_angle20"] = False
                if box_frames and r["has_receiver"]:
                    k = box_frames[0]
                    rf2, pl2 = V.players_at(F[k]["tick"])
                    p = next((x for x in pl2 if x["pid"] == r["receiver_pid"]), None)
                    if p is not None and rf2 is not None:
                        s = player_state(V, rf2, p, halfL)
                        r.update({f"entry_recv_{kk}": s[kk] for kk in (
                            "lx", "depth_m", "speed_ms", "facing_deg", "angle_deg", "goal_dist_m")})
                        r["entry_ff"] = bool(s["fast_forward"])
                        r["entry_angle20"] = bool(s["angle_deg"] >= 20)
                        r["seconds_kick_to_entry"] = round((F[k]["dt"] - F[i]["dt"]) / 4, 2)
                    else:
                        diag["進入フレームに受け手なし"] += 1
                # ---- xG（主=最初の進入供給のみ／補助=下流重複あり）
                is_entry = bool(ent_rec is not None and ent_rec.get("_supply_i") == i
                                and ent_rec.get("supplier_pid") == e["playerId"]
                                and ent_rec.get("event_type") == e["eventType"]
                                and ent_rec.get("what_choice") in ("パス", "クロス"))
                r["is_first_entry_supply"] = is_entry
                r["direct_xg"] = ent_rec["xg"] if is_entry else 0.0
                r["downstream_xg"] = round(sum(x.get("_xg", 0.0) for x in shots if x["_i"] > i), 4)
                supplies.append(r)
    print(m["date"], m["opponent"], "entries", len(entries), "supplies", len(supplies), flush=True)

# ---------------------------------------------------------------- 再現照合
ent = [r for r in entries if r.get("how_speed_x_facing")]
_old = json.loads((BASE / "t20-opponent-contrast-2026-12-11.json").read_text(encoding="utf-8"))
_old_by = {r["seq_id"]: r for t in ("ノジマ", "相手") for r in _old["teams"][t]["records"]}
assert len(_base(entries)) == 585 and len(_base(ent)) == 261, (len(_base(entries)), len(_base(ent)))  # Q-132
_mm = collections.Counter()
for r in _base(entries):
    o = _old_by.get(r["seq_id"])
    if o is None:
        _mm["seq_idなし"] += 1; continue
    for f in ("how_speed_x_facing", "xg", "shots", "goals", "entry_edge", "what_choice",
              "entrant_pid", "entry_speed_ms", "entry_facing_goal_deg"):
        if r.get(f) != o.get(f):
            _mm[f] += 1
assert not _mm, dict(_mm)
for r in ent:
    r["entry_angle_deg"] = round(goal_angle_deg(r["entry_lx"], r["entry_depth_m"]), 2)
    r["entry_goal_dist_m"] = round(math.hypot(r["entry_lx"], r["entry_depth_m"]), 2)
    r["entry_ff"] = bool(r["entry_speed_ms"] > FAST and r["entry_facing_goal_deg"] <= FWD)
_ga = json.loads((BASE / "t20-hypothesis-e-goal-angle-2026-12-11.json").read_text(encoding="utf-8"))
_ga_by = {r["seq_id"]: r for r in _ga["records"]}
assert not [r["seq_id"] for r in _base(ent)
            if abs(r["entry_angle_deg"] - _ga_by[r["seq_id"]]["entry_angle_deg"]) > 0.05]  # Q-132
entry_supply_recs = [r for r in entries if r["what_choice"] in ("パス", "クロス")]
assert len(_base(entry_supply_recs)) == 426, len(_base(entry_supply_recs))  # Q-132
_completed = [r for r in _base(entry_supply_recs) if r.get("entrant_pid") is not None
              and r.get("how_speed_x_facing")]
assert len(_completed) == 160 and sum(r["entry_ff"] for r in _completed) == 32
print("REPRO OK 585局面・進入者261・進入角度261件・進入供給426本・通った160本・走って前向き32本")

# ---------------------------------------------------------------- 分母
outside = [r for r in supplies if not r["kick_in_box"]]
D0 = [r for r in outside if r["kick_depth_m"] <= DEPTH_MAX]          # 対照（起点のみ）
D1 = [r for r in D0 if r["ray_hits_box"]]                             # 主（狙い代理）
SENS = {
    "v1フレーム向き版（故障診断）": [r for r in D0 if r["frame_ray_hits_box"]],
    "深さ無制限版": [r for r in outside if r["ray_hits_box"]],
    "ファイナルサードのみ版": [r for r in outside
                              if r["ray_hits_box"] and r["kick_depth_m"] <= 2 * r["halfL"] / 3],
}
for r in supplies:
    r["reached_completed"] = r["outcome4"] == OUT4[0]
    r["pre_incomplete"] = r["outcome4"] == OUT4[3]
    r["reached_ff"] = bool(r["reached_completed"] and r["entry_ff"])
    r["reached_angle20"] = bool(r["reached_completed"] and r["entry_angle20"])


def summ(rs):
    if not rs:
        return dict(n=0)
    return dict(
        n=len(rs), outcomes={o: sum(r["outcome4"] == o for r in rs) for o in OUT4},
        reached=sum(r["reached_box"] for r in rs),
        reached_ff=sum(r["reached_ff"] for r in rs),
        reached_angle20=sum(r["reached_angle20"] for r in rs),
        first_entry_supply=sum(r["is_first_entry_supply"] for r in rs),
        direct_xg_total=round(sum(r["direct_xg"] for r in rs), 4),
        direct_xg_per=round(st.mean([r["direct_xg"] for r in rs]), 4),
        downstream_xg_per=round(st.mean([r["downstream_xg"] for r in rs]), 4),
        kick_depth_median=round(st.median([r["kick_depth_m"] for r in rs]), 1))


def by(rs, keyfn, order):
    return {o: summ([r for r in rs if keyfn(r) == o]) for o in order
            if any(keyfn(r) == o for r in rs)}


def depth_band(r):
    d = r["kick_depth_m"]
    return ("16.5m以内" if d <= 16.5 else "16.5〜25m" if d <= 25
            else "25〜35m" if d <= 35 else "35〜40m")


def speed_band(r):
    v = r["initial_ball_speed_ms"]
    return None if v is None else "10m/s未満" if v < 10 else "10〜16m/s" if v < 16 else "16m/s以上"


# 426本の被覆と取りこぼし理由
matched = {(r["seq_id"], r["kick_i"]) for r in supplies if r["is_first_entry_supply"]}
supply_by_entry = {(r["seq_id"], r["kick_i"]): r for r in supplies if r["is_first_entry_supply"]}
coverage = collections.Counter()
for rec in entry_supply_recs:
    r = supply_by_entry.get((rec["seq_id"], rec["_supply_i"]))
    if r is None:
        coverage["在庫の供給として同定できず（打ち切り・スローイン等の外）"] += 1
    elif r["kick_in_box"]:
        coverage["蹴った場所がエリア内"] += 1
    elif r["kick_depth_m"] > DEPTH_MAX:
        coverage["深さ40m超"] += 1
    elif not r["direction_known"]:
        coverage["向き不明（軌跡なし・弦0.5m未満）"] += 1
    elif not r["ray_hits_box"]:
        coverage["直線がエリアに当たらない"] += 1
    else:
        coverage["主分母に入った"] += 1

# ---------------------------------------------------------------- 予測の部品
# （t20-supply-time-prediction-2026-12-11.py と同一手順・同一罰則）
def _std(Xtr, Xte):
    mu, sd = Xtr.mean(0), Xtr.std(0)
    sd = np.where(sd < 1e-9, 1.0, sd)
    return (Xtr - mu) / sd, (Xte - mu) / sd


def fit_logistic(X, y, lam=1.0, iters=200):
    X = np.column_stack([np.ones(len(X)), X]); b = np.zeros(X.shape[1])
    P = np.diag([0.0] + [lam] * (X.shape[1] - 1))
    for _ in range(iters):
        p = 1 / (1 + np.exp(-np.clip(X @ b, -30, 30)))
        W = np.clip(p * (1 - p), 1e-6, None)
        H = X.T @ (X * W[:, None]) + P + 1e-8 * np.eye(X.shape[1])
        step = np.linalg.solve(H, X.T @ (y - p) - P @ b)
        b += step
        if np.max(np.abs(step)) < 1e-9:
            break
    return b


def auc(y, p):
    pos, neg = p[y == 1], p[y == 0]
    if not len(pos) or not len(neg):
        return None
    return round(float(np.mean([(a > neg).mean() + 0.5 * (a == neg).mean() for a in pos])), 3)


def _cv(rs, feats, key, binary):
    use = [r for r in rs if all(r.get(f) is not None for f in feats)]
    groups = sorted({(r["date"], r["team"]) for r in use})
    pred, base = {}, {}
    for g in groups:
        tr = [r for r in use if (r["date"], r["team"]) != g]
        te = [r for r in use if (r["date"], r["team"]) == g]
        y = np.array([float(r[key]) for r in tr])
        Xtr, Xte = _std(np.array([[float(r[f]) for f in feats] for r in tr], float),
                        np.array([[float(r[f]) for f in feats] for r in te], float))
        if binary:
            b = fit_logistic(Xtr, y)
            p = 1 / (1 + np.exp(-np.clip(np.column_stack([np.ones(len(te)), Xte]) @ b, -30, 30)))
        else:
            Xtr1 = np.column_stack([np.ones(len(tr)), Xtr])
            P = np.diag([0.0] + [1.0] * (Xtr1.shape[1] - 1))
            b = np.linalg.solve(Xtr1.T @ Xtr1 + P, Xtr1.T @ y)
            p = np.column_stack([np.ones(len(te)), Xte]) @ b
        for r, v in zip(te, p):
            pred[id(r)] = float(v); base[id(r)] = float(y.mean())
    y = np.array([float(r[key]) for r in use])
    p = np.array([pred[id(r)] for r in use]); q = np.array([base[id(r)] for r in use])
    out = dict(n=len(use), dropped_missing=len(rs) - len(use), groups=len(groups),
               mse_reduction_pct=round(100 * (1 - np.mean((p - y) ** 2)
                                              / np.mean((q - y) ** 2)), 1), features=feats)
    if binary:
        out.update(events=int(y.sum()), rate=round(float(y.mean()), 3), auc=auc(y, p),
                   brier=round(float(np.mean((p - y) ** 2)), 4),
                   brier_base=round(float(np.mean((q - y) ** 2)), 4))
    else:
        out.update(mean=round(float(y.mean()), 4), nonzero=int((y > 0).sum()),
                   mae=round(float(np.mean(np.abs(p - y))), 4),
                   mae_base=round(float(np.mean(np.abs(q - y))), 4),
                   corr=round(float(np.corrcoef(p, y)[0, 1]), 3))
    return out


CONFIG = ["kick_cross", "kick_abs_lx", "kick_depth_m", "kick_n_ff_mates", "kick_n_own_box",
          "kick_n_def_box", "kick_line_depth_m", "kick_max_mate_angle"]
AIM = CONFIG + ["ray_dist_to_box_m", "ray_entry_abs_lx", "n_candidates", "cand_max_angle",
                "cand_any_ff", "n_def_on_ray", "def_min_perp_capped"]
KICK = AIM + ["initial_ball_speed_ms"]
models = {}
for key, lab in (("reached_box", "エリア到達"), ("reached_completed", "到達・受け手あり"),
                 ("pre_incomplete", "手前未完了"), ("reached_ff", "到達して走って前向き"),
                 ("reached_angle20", "到達して角度20度以上")):
    for stage, feats in (("配置のみ", CONFIG), ("配置+狙い代理", AIM),
                         ("配置+狙い代理+蹴り方", KICK)):
        models[f"{lab}／{stage}"] = _cv(D1, feats, key, binary=True)
for stage, feats in (("配置のみ", CONFIG), ("配置+狙い代理", AIM), ("配置+狙い代理+蹴り方", KICK)):
    models[f"直接のxG／{stage}"] = _cv(D1, feats, "direct_xg", binary=False)
# 対照分母では配置のみ（狙い代理の量は直線が当たらない供給に定義できない）
for key, lab in (("reached_box", "エリア到達"), ("reached_ff", "到達して走って前向き")):
    models[f"対照分母・{lab}／配置のみ"] = _cv(D0, CONFIG, key, binary=True)

# ---------------------------------------------------------------- 誰に通るか
def proxy_check(rs, width=CAND_W):
    done = [r for r in rs if r["has_receiver"]]
    rows = []
    for r in done:
        cand = sorted([s for s in r["_mates_ray"]
                       if 3 <= s["t_m"] <= r["ray_exit_m"] + 5 and s["perp_m"] <= width],
                      key=lambda s: (s["perp_m"], s["t_m"]))
        rows.append((r, cand))
    with_proxy = [(r, c) for r, c in rows if c]
    return dict(
        completed=len(done), proxy_exists=len(with_proxy),
        proxy_match=sum(c[0]["pid"] == r["receiver_pid"] for r, c in with_proxy),
        proxy_match_rate_of_proxy=(round(sum(c[0]["pid"] == r["receiver_pid"]
                                             for r, c in with_proxy) / len(with_proxy), 3)
                                   if with_proxy else None),
        receiver_in_candidates=sum(any(s["pid"] == r["receiver_pid"] for s in c) for r, c in rows),
        median_candidates=round(st.median([len(c) for _, c in rows]), 1) if rows else None)


who = dict(
    all_D1=proxy_check(D1),
    reached_completed=proxy_check([r for r in D1 if r["outcome4"] == OUT4[0]]),
    completed_before_box=proxy_check([r for r in D1 if r["outcome4"] == OUT4[2]]),
    width_3m=proxy_check(D1, 3.0), width_10m=proxy_check(D1, 10.0),
    receiver_role_reached=dict(collections.Counter(
        r["receiver_role"] for r in D1 if r["outcome4"] == OUT4[0])),
    receiver_role_before=dict(collections.Counter(
        r["receiver_role"] for r in D1 if r["outcome4"] == OUT4[2])),
    proxy_ff={lab: summ(rs) for lab, rs in (
        ("代理1人が走って前向き", [r for r in D1 if r.get("proxy") and r["proxy"]["fast_forward"]]),
        ("代理1人が走って前向きでない",
         [r for r in D1 if r.get("proxy") and not r["proxy"]["fast_forward"]]),
        ("代理なし（候補0人）", [r for r in D1 if not r.get("proxy")]))},
    proxy_angle_bands={b: dict(summ([r for r in D1 if r.get("proxy")
                                     and band(r["proxy"]["angle_deg"]) == b]),
                               proxy_goal_dist_median=(
                                   round(st.median([r["proxy"]["goal_dist_m"] for r in D1
                                                    if r.get("proxy")
                                                    and band(r["proxy"]["angle_deg"]) == b]), 1)
                                   if any(r.get("proxy") and band(r["proxy"]["angle_deg"]) == b
                                          for r in D1) else None))
                       for b in ("10度未満", "10度以上20度未満", "20度以上")},
)

# ---------------------------------------------------------------- 味方分27%
def group_of(r):
    fast = r["entry_speed_ms"] > FAST
    fwd = (r["entry_facing_goal_deg"] or 999) <= FWD
    return ("走って前向き" if fast and fwd else "走って前向きでない" if fast else
            "走らず前向き" if fwd else "走らず前向きでない")


FF = [r for r in ent if group_of(r) == "走って前向き"]
FNF = [r for r in ent if group_of(r) == "走って前向きでない"]
assert len(_base(FF)) == 58 and len(_base(FNF)) == 83  # Q-132
mate_ledger = []
for gname, rs in (("走って前向き", FF), ("走って前向きでない", FNF)):
    for r in rs:
        s = r.get("_shot")
        if not s or s["shooter_pid"] == r["entrant_pid"]:
            continue
        ps = s["prev_supply"]
        mate_ledger.append(dict(
            group=gname, seq_id=r["seq_id"], date=r["date"], team=r["team"],
            opponent=r["opponent"], entry_kind=r["what_choice"], entry_edge=r["entry_edge"],
            segment_xg=r["xg"], first_shot_xg=s["shot_xg"], goals=s["goals"],
            seconds_entry_to_shot=s["seconds_entry_to_shot"],
            time_band="2秒以内" if s["seconds_entry_to_shot"] <= 2 else "2秒超",
            shot_angle_deg=s["shot_angle_deg"], shot_angle_band=band(s["shot_angle_deg"]),
            shot_goal_dist_m=s["shot_goal_dist_m"], shot_lx=s["shot_lx"],
            shot_depth_m=s["shot_depth_m"],
            prev_supplier=("供給なし" if ps is None else
                           "進入者本人" if ps["supplier_is_entrant"] else "第三者"),
            prev_supply_kind=("なし" if ps is None else ps["kind"]),
            prev_receiver_is_shooter=(None if ps is None else ps["receiver_is_shooter"]),
            prev_supply=ps,
            entry_angle_deg=r["entry_angle_deg"], entry_goal_dist_m=r["entry_goal_dist_m"]))
mate_ff = [x for x in mate_ledger if x["group"] == "走って前向き"]
mate_fnf = [x for x in mate_ledger if x["group"] == "走って前向きでない"]


def mate_split(field, order):
    out = {}
    for o in order:
        a = [x for x in mate_ff if x[field] == o]
        c = [x for x in mate_fnf if x[field] == o]
        if not a and not c:
            continue
        out[o] = dict(
            ff_n=len(a), ff_xg_total=round(sum(x["segment_xg"] for x in a), 4),
            ff_xg_per_case=round(st.mean([x["segment_xg"] for x in a]), 4) if a else None,
            fnf_n=len(c), fnf_xg_total=round(sum(x["segment_xg"] for x in c), 4),
            fnf_xg_per_case=round(st.mean([x["segment_xg"] for x in c]), 4) if c else None,
            contribution_to_gap=round(sum(x["segment_xg"] for x in a) / 58
                                      - sum(x["segment_xg"] for x in c) / 83, 4),
            shot_dist_median_ff=round(st.median([x["shot_goal_dist_m"] for x in a]), 1) if a else None,
            shot_dist_median_fnf=round(st.median([x["shot_goal_dist_m"] for x in c]), 1) if c else None)
    return out


gap_total = round(st.mean([r["xg"] for r in FF]) - st.mean([r["xg"] for r in FNF]), 4)
mate_gap = round(sum(x["segment_xg"] for x in mate_ff) / 58
                 - sum(x["segment_xg"] for x in mate_fnf) / 83, 4)
loo = []
for x in mate_ledger:
    a = [y for y in mate_ff if y is not x]
    c = [y for y in mate_fnf if y is not x]
    loo.append(dict(seq_id=x["seq_id"], group=x["group"], segment_xg=x["segment_xg"],
                    mate_gap_without=round(sum(y["segment_xg"] for y in a) / 58
                                           - sum(y["segment_xg"] for y in c) / 83, 4)))
mate = dict(
    denominators=dict(ff=len(FF), fnf=len(FNF), mate_ff=len(mate_ff), mate_fnf=len(mate_fnf),
                      xg_per_ff=round(st.mean([r["xg"] for r in FF]), 4),
                      xg_per_fnf=round(st.mean([r["xg"] for r in FNF]), 4),
                      gap_total=gap_total, mate_gap=mate_gap,
                      mate_share_pct=round(100 * mate_gap / gap_total, 1) if gap_total else None),
    by_prev_supplier=mate_split("prev_supplier", ["進入者本人", "第三者", "供給なし"]),
    by_prev_supply_kind=mate_split("prev_supply_kind", ["パス", "クロス", "なし"]),
    by_time=mate_split("time_band", ["2秒以内", "2秒超"]),
    by_shot_angle_band=mate_split("shot_angle_band", ["10度未満", "10度以上20度未満", "20度以上"]),
    by_entry_kind=mate_split("entry_kind", ["運び", "パス", "クロス", "スローイン"]),
    by_team=mate_split("team", ["ノジマ", "相手"]),
    prev_receiver_is_shooter=dict(
        ff=f"{sum(bool(x['prev_receiver_is_shooter']) for x in mate_ff)}/{len(mate_ff)}",
        fnf=f"{sum(bool(x['prev_receiver_is_shooter']) for x in mate_fnf)}/{len(mate_fnf)}"),
    leave_one_out=sorted(loo, key=lambda x: x["mate_gap_without"]),
    ledger=sorted(mate_ledger, key=lambda x: (x["group"], -x["segment_xg"])),
)

out = dict(
    title="T-20 起点側分母（エリアへ届く前に遮断された供給まで含む、2026-12-11、決定C維持）",
    definition_file="t20-origin-denominator-definition-2026-12-11.md",
    reproduction=dict(entries=585, entrant=261, entry_supplies_426=len(entry_supply_recs),
                      completed_160=len(_completed), ff_32=sum(r["entry_ff"] for r in _completed),
                      coverage_of_426=dict(coverage),
                      direct_xg_426_total=round(sum(r["xg"] for r in entry_supply_recs), 4)),
    diagnostics=dict(diag, at_risk_supplies=len(supplies),
                     kick_in_box=sum(r["kick_in_box"] for r in supplies),
                     direction_unknown_D0=sum(not r["direction_known"] for r in D0),
                     frame_direction_unknown_D0=sum(r["direction_lag_frames"] is None for r in D0),
                     traj_end_in_box_D1=sum(bool(r["traj_end_in_box"]) for r in D1),
                     traj_end_in_box_D0=sum(bool(r["traj_end_in_box"]) for r in D0),
                     direction_lag_D0=dict(collections.Counter(
                         str(r["direction_lag_frames"]) for r in D0)),
                     ray_misses_D0=sum(r["direction_known"] and not r["ray_hits_box"]
                                       for r in D0),
                     reached_only_beyond_goalline_D1=sum(
                         r["reached_only_beyond_goalline"] for r in D1),
                     crosses_D0_not_aimed=sum(r["kind"] == "クロス" and not r["ray_hits_box"]
                                              for r in D0),
                     crosses_D0=sum(r["kind"] == "クロス" for r in D0)),
    denominators=dict(対照_起点のみ=summ(D0), 主_狙い代理=summ(D1),
                      主_種類別=by(D1, lambda r: r["kind"], ["パス", "クロス"]),
                      対照_種類別=by(D0, lambda r: r["kind"], ["パス", "クロス"]),
                      主_チーム別=by(D1, lambda r: r["team"], ["ノジマ", "相手"]),
                      対照_チーム別=by(D0, lambda r: r["team"], ["ノジマ", "相手"]),
                      主_試合チーム別={f"{d}・{t}": summ([r for r in D1
                                                        if r["date"] == d and r["team"] == t])
                                       for d in sorted({r["date"] for r in D1})
                                       for t in ("ノジマ", "相手")}),
    strata=dict(
        kind_lane={f"{k}・{l}": summ([r for r in D1 if r["kind"] == k and r["kick_lane"] == l])
                   for k in ("パス", "クロス") for l in ("中央", "ハーフスペース", "ワイド")
                   if any(r["kind"] == k and r["kick_lane"] == l for r in D1)},
        depth_bands=by(D1, depth_band, ["16.5m以内", "16.5〜25m", "25〜35m", "35〜40m"]),
        ray_entry_region=by(D1, lambda r: r["ray_entry_region"], ["中央", "ポケット"]),
        n_candidates=by(D1, lambda r: "0人" if r["n_candidates"] == 0 else
                        "1人" if r["n_candidates"] == 1 else "2人以上",
                        ["0人", "1人", "2人以上"]),
        cand_any_ff=by(D1, lambda r: "走って前向きの候補あり" if r["cand_any_ff"]
                       else "走って前向きの候補なし",
                       ["走って前向きの候補あり", "走って前向きの候補なし"]),
        cand_max_angle_bands={b: dict(
            summ([r for r in D1 if band(r["cand_max_angle"]) == b]),
            cand_min_goal_dist_median=(
                round(st.median([r["cand_min_goal_dist_m"] for r in D1
                                 if band(r["cand_max_angle"]) == b
                                 and r["cand_min_goal_dist_m"] is not None]), 1)
                if any(band(r["cand_max_angle"]) == b and r["cand_min_goal_dist_m"] is not None
                       for r in D1) else None))
            for b in ("10度未満", "10度以上20度未満", "20度以上")},
        n_def_on_ray=by(D1, lambda r: "0人" if r["n_def_on_ray"] == 0 else
                        "1人" if r["n_def_on_ray"] == 1 else "2人以上",
                        ["0人", "1人", "2人以上"]),
        initial_ball_speed=by(D1, speed_band, ["10m/s未満", "10〜16m/s", "16m/s以上"]),
        kind_x_def_on_ray={f"{k}・直線上守備者{d}": summ(
            [r for r in D1 if r["kind"] == k and
             ("0人" if r["n_def_on_ray"] == 0 else "1人" if r["n_def_on_ray"] == 1 else "2人以上") == d])
            for k in ("パス", "クロス") for d in ("0人", "1人", "2人以上")
            if any(r["kind"] == k for r in D1)},
        entry_state_medians=dict(
            reached_completed_n=sum(r["reached_completed"] for r in D1),
            entry_angle_median=round(st.median(
                [r["entry_recv_angle_deg"] for r in D1 if r.get("entry_recv_angle_deg") is not None]), 1),
            entry_goal_dist_median=round(st.median(
                [r["entry_recv_goal_dist_m"] for r in D1 if r.get("entry_recv_goal_dist_m") is not None]), 1),
            kick_to_entry_s_median=round(st.median(
                [r["seconds_kick_to_entry"] for r in D1 if r.get("seconds_kick_to_entry") is not None]), 2))),
    models_cv=models,
    who=who,
    sensitivity={k: summ(v) for k, v in SENS.items()},
    mate_27pct=mate,
    records_main=[{k: r.get(k) for k in (
        "seq_id", "date", "team", "opponent", "kind", "event_type", "kick_lane", "kick_lx",
        "kick_depth_m", "minute", "outcome4", "has_receiver", "receiver_role", "supplier_role",
        "ray_dist_to_box_m", "ray_entry_lx", "ray_entry_depth_m", "ray_entry_region",
        "n_candidates", "cand_max_angle", "cand_min_goal_dist_m", "cand_any_ff",
        "n_ff_candidates", "proxy", "n_def_on_ray", "def_min_perp_m",
        "initial_ball_speed_ms", "direction_lag_frames", "flight_s",
        "kick_n_ff_mates", "kick_n_own_box", "kick_n_def_box", "kick_line_depth_m",
        "kick_max_mate_angle", "entry_ff", "entry_angle20", "entry_recv_angle_deg",
        "entry_recv_goal_dist_m", "entry_recv_speed_ms", "entry_recv_facing_deg",
        "seconds_kick_to_entry", "is_first_entry_supply", "direct_xg", "downstream_xg")}
        for r in D1],
)
(BASE / "t20-origin-denominator-2026-12-11.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: out[k] for k in ("reproduction", "diagnostics", "denominators", "strata",
                                      "models_cv", "who", "sensitivity")},
                 ensure_ascii=False, indent=1))
print("MATE", json.dumps({k: v for k, v in mate.items() if k not in ("ledger",)},
                         ensure_ascii=False, indent=1))

# ---------------------------------------------------------------- 図
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
    if pathlib.Path(p).exists():
        font_manager.fontManager.addfont(p); plt.rcParams["font.family"] = "Noto Sans CJK JP"
NAVY, RED, TEAL, GREY, ORANGE = "#1b3a5c", "#c0392b", "#1a7f7a", "#8a8f98", "#e08a3c"
COLS = {OUT4[0]: RED, OUT4[1]: ORANGE, OUT4[2]: TEAL, OUT4[3]: "#3a3f47"}


def stacked(ax, items, title):
    ys = list(range(len(items)))[::-1]
    for y, (lab, d) in zip(ys, items):
        if not d.get("n"):
            continue
        left = 0.0
        for o in OUT4:
            w = 100 * d["outcomes"][o] / d["n"]
            ax.barh(y, w, left=left, color=COLS[o], height=.58,
                    label=o if y == ys[0] else None)
            if d["outcomes"][o] and w >= 4:
                ax.text(left + w / 2, y, str(d["outcomes"][o]), ha="center", va="center",
                        fontsize=9, color="white")
            left += w
        ax.text(101.5, y, f"n={d['n']}", va="center", fontsize=9.5)
    ax.set_yticks(ys); ax.set_yticklabels([i[0] for i in items], fontsize=9.5)
    ax.set_xlim(0, 114); ax.set_xlabel("結末の構成（%、数字は本数）", fontsize=9.5)
    ax.set_title(title, fontsize=11); ax.grid(axis="x", alpha=.25)


fig, axes = plt.subplots(1, 2, figsize=(13, 5.4), gridspec_kw=dict(width_ratios=[1, 1.2]))
fig.suptitle("起点側分母: エリアへ届く前に終わった供給まで数えると（9試合・両チーム）",
             fontsize=12.5, color=NAVY, weight="bold")
stacked(axes[0], [("対照: 起点のみ\n（深さ40m以内・全部）", out["denominators"]["対照_起点のみ"]),
                  ("主: 狙い代理\n（直線がエリアに当たる）", out["denominators"]["主_狙い代理"])],
        "分母の違いと結末4区分")
axes[0].legend(fontsize=8.5, loc="upper center", bbox_to_anchor=(.5, -.16), ncol=2, frameon=False)
stacked(axes[1], list(out["strata"]["kind_lane"].items()), "主分母: 種類×蹴ったレーン別")
fig.tight_layout(rect=(0, .04, 1, .93))
fig.savefig(BASE / "t20-origin-denominator-2026-12-11-fig1.png", dpi=170)
plt.close(fig)

fig, axes = plt.subplots(1, 2, figsize=(13, 5.4), gridspec_kw=dict(width_ratios=[1.15, 1]))
fig.suptitle(f"蹴った瞬間に決まっている量で、結末はどれだけ分かれるか（主分母{len(D1)}本）",
             fontsize=12.5, color=NAVY, weight="bold")
ax = axes[0]
targets = ["エリア到達", "到達・受け手あり", "手前未完了", "到達して走って前向き", "到達して角度20度以上"]
stages = [("配置のみ", GREY), ("配置+狙い代理", NAVY), ("配置+狙い代理+蹴り方", RED)]
w = .26
for si, (stage, c) in enumerate(stages):
    xs = [x + (si - 1) * w for x in range(len(targets))]
    vals = [models[f"{t}／{stage}"]["auc"] for t in targets]
    ax.bar(xs, vals, width=w, color=c, label=stage)
    for x, v in zip(xs, vals):
        ax.text(x, v + .012, f"{v:.2f}", ha="center", fontsize=7.5)
ax.axhline(.5, color=RED, ls="--", lw=1.1)
ax.text(-.45, .515, "0.5＝当てずっぽう", fontsize=8.5, color=RED, ha="left",
        bbox=dict(facecolor="white", edgecolor="none", pad=1.5))
ax.set_xticks(range(len(targets)))
_short = ["エリア到達", "到達・\n受け手あり", "手前未完了", "到達して\n走って前向き", "到達して\n角度20度以上"]
ax.set_xticklabels([f"{a}\n{models[t+'／配置のみ']['events']}/{models[t+'／配置のみ']['n']}"
                    for a, t in zip(_short, targets)], fontsize=8.5)
ax.set_ylim(0, 1.05); ax.set_ylabel("交差検証のAUC", fontsize=9.5)
ax.set_title("予測の3段（試合×チームを抜く交差検証）", fontsize=11)
ax.legend(fontsize=8.5, frameon=False, loc="upper center", bbox_to_anchor=(.5, -.18), ncol=2)
ax.grid(axis="y", alpha=.25)
items = ([(f"直線上の守備者{k}", v) for k, v in out["strata"]["n_def_on_ray"].items()]
         + [(f"候補{k}", v) for k, v in out["strata"]["n_candidates"].items()]
         + [(f"ボール速度{k}", v) for k, v in out["strata"]["initial_ball_speed"].items()])
stacked(axes[1], items, "狙い代理と蹴り方の層別（結末4区分）")
axes[1].legend(fontsize=8, loc="upper center", bbox_to_anchor=(.5, -.14), ncol=2, frameon=False)
fig.tight_layout(rect=(0, .04, 1, .93))
fig.savefig(BASE / "t20-origin-denominator-2026-12-11-fig2.png", dpi=170)
print("figures done")

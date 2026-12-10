#!/usr/bin/env python3
"""T-20 次の一手: 前向き受け手ありで内側へ移行しなかった209起点の切り分け
（2026-12-11、ユーザー承認の朝報告事項1。決定C: 設定変更の試行はしない）。

分母の再現（正は t20-hypothesis-c-denominator-2026-12-10.py/.json）:
  .fmlens 9試合、セットプレー除外区間方式（コーナーflags bit6／FK bit4で切り
  次の保持交代まで除外）、ファイナルサード到達616局面のうち、最初のエリア進入
  （弾道を除く）と最初のシュートより前にファイナルサードのワイドで保持した
  最初のフレームを起点とする390起点。内側への移行=進入／シュート前にエリア外の
  中央／ハーフスペースで再び保持（96回）。前向きの内側受け手=起点時点で
  ファイナルサードの中央／ハーフスペース・エリア外にいる味方（GK・保持者除く）の
  うち身体の向き（angle）がゴール中央への方向と45度以内。本書の対象は
  「前向きの内側受け手あり273起点のうち移行しなかった209起点」。
  本スクリプトは既存JSONと seq_id・分類・移行有無・xG を1件ずつ照合し、
  一致しない場合は停止する。xGはシュート単位帰属（シュート1本ごとの段差を
  1対1対応付けた局面合計。局面窓の累積xG差分は使わない）。

集計前に固定した追加定義（「なぜ」は意図でなく観測できる状態と実際の行動）:
  前向き受け手1人ごとに起点時点で測る:
    - 保持者からの距離、保持者より前／後ろ（縦差）、レーン（中央／同サイド
      ハーフスペース／逆サイドハーフスペース）、最寄り相手距離
    - パスコース遮断: 保持者→受け手の線分の内側（射影0.1〜0.9）に、線分から
      2.0m以内の相手フィールド選手がいること。コース余裕=その最小距離
    - 「使える受け手」= コース非遮断 かつ 最寄り相手3.0m以上 かつ 距離20m以下
  持続: 起点+1秒／+2秒／+3秒のフレーム（局面が続いている場合）に、前向きの
    内側受け手（起点保持者を除く）がまだいるか。+1秒で消えていれば「瞬間的」。
    1秒以内に進入／シュート／終了した起点は「決着が速い」として分ける。
  実際の行動（起点から進入／シュート／局面終了まで）:
    - 内側へのパス試行の失敗（前回と同一定義。ワイドから蹴られ軌道終点が
      エリア外の中央／ハーフスペースだったパスがあったが移行にならなかった）
    - クロスあり／クロスなしでエリア進入（パス・運び）／進入なしで供給あり
      （ワイド内・戻しのパス等）／供給イベントなし（運びの喪失・アウト等）
    - 最初の供給（種別・起点からの秒数・軌道終点レーン・受け手記録の有無）

  起点の静止画だけでは、移行までの数秒に受け手・相手が動くことを捉えられない
  ため、起点から移行／決着までの「ワイドで保持したフレーム」全部でも同じ
  「使える受け手」を探し、機会が一度でも開いたか・最初に開いた秒数を測る
  （長く生き残る局面ほど機会が開きやすい生存の偏りを含むため、対照と秒数を
  必ず併記する）。起点静止画の遮断／圧力／距離は対照表で判別力を確かめる。

  排他分類は、遮断・圧力の幾何を原因と決めつけず、観測できる「最初の供給の
  選び方」で切る（幾何・深さ・受け手位置は各分類の属性と、移行64回との
  判別表で別に確かめる。理由: 起点で全コース遮断でも移行した局面が多く、
  静止画の幾何をそのまま原因にすると対照と矛盾するため。この組み替えは
  対照表を見た後のもので、レポートに明記する）:
    1 内側へのパスがあったが移行にならなかった（試行失敗。前回定義27回＋
      ハーフスペースから出したが内側で保持フレームにならなかった1回）
    2 最初の供給がクロス
    3 最初の供給がエリアへのパス（そのまま入れる選択）
    4 最初はワイド内のパスで、その後も移行しなかった
    5 供給なしで運んでそのまま入れた
    6 供給なしで入れずに終わった（喪失・アウト等）
  しきい値（遮断2.0m／圧力3.0m／距離20m）は近似であり、
  感度（遮断1.5・2.5m、圧力2・4m）を併記する。コース遮断は静止画の幾何であり、
  相手の速度・パスの強さ・受け手の動き直しは含まない。

対照: 移行した96回全体と、そのうち前向き受け手のいた64回（条件を揃えた対照）。
出力: t20-209-nontransition-2026-12-11.json と図 t20-209-nontransition-2026-12-11.png
再実行: python3 t20-209-nontransition-2026-12-11.py
"""
import collections, csv, json, math, pathlib, statistics

BASE = pathlib.Path(__file__).resolve().parent
_recount = (BASE / "t07-open-play-recount-2026-12-10.py").read_text(encoding="utf-8")
_head, _sep, _ = _recount.partition("# ------------------------------------------------------------ 全試合の処理")
assert _sep
G = {"__file__": str(BASE / "t07-open-play-recount-2026-12-10.py"), "__name__": "t07_open_play"}
exec(compile(_head, "t07-open-play-recount(head)", "exec"), G)
B, LP = G["B"], G["LP"]
Match, segment_row = G["Match"], G["segment_row"]
setpiece_exclusion_intervals = G["setpiece_exclusion_intervals"]
apply_setpiece_split = G["apply_setpiece_split"]
in_box, lane_of, pct = G["in_box"], G["lane_of"], G["pct"]
PASS, CROSS, SHOT = G["PASS"], G["CROSS"], G["SHOT"]

CONTROL_RADIUS_M = 2.0
BLOCK_M, PRESSURE_M, FAR_M = 2.0, 3.0, 20.0
CATS = [
    "1 内側へのパスがあったが移行にならなかった",
    "2 最初の供給がクロス",
    "3 最初の供給がエリアへのパス",
    "4 最初はワイド内のパスでその後も移行しなかった",
    "5 供給なしで運んでそのまま入れた",
    "6 供給なしで入れずに終わった",
]


def med(xs, nd=2):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), nd) if xs else None


def players_at(M, tick):
    rf = M.raw_by_tick.get(tick)
    if rf is None:
        return None, []
    out = []
    for p in rf["players"]:
        if not p[4]:
            continue
        lx, ay = M.conv(rf["period"], p[3], p[5])
        out.append(dict(slot=p[0], pid=p[1], team=p[2], lx=lx, ay=ay,
                        angle=p[6] if len(p) > 6 else 361))
    return rf, out


def body_vector(M, period, ang):
    if ang is None or ang >= 361:
        return None
    s = B.ORIENT.get(period, -1 if period == 1 else 1)
    th = math.radians(ang)
    return (M.sign * (-s * math.sin(th)), M.sign * (s * math.cos(th)))


def angle_between(u, v):
    if u is None or math.hypot(*v) < 1e-9:
        return None
    c = (u[0] * v[0] + u[1] * v[1]) / math.hypot(*v)
    return round(math.degrees(math.acos(max(-1.0, min(1.0, c)))), 1)


def segment_clearance(a, b, opps):
    """線分a->bの内側（射影0.1〜0.9）にいる相手の線分からの最小距離。"""
    vx, vy = b[0] - a[0], b[1] - a[1]
    L2 = vx * vx + vy * vy
    if L2 < 1e-9:
        return None
    best = None
    for q in opps:
        t = ((q["lx"] - a[0]) * vx + (q["ay"] - a[1]) * vy) / L2
        if 0.1 <= t <= 0.9:
            d = math.hypot(q["lx"] - (a[0] + t * vx), q["ay"] - (a[1] + t * vy))
            best = d if best is None else min(best, d)
    return round(best, 2) if best is not None else 99.0


def fwd_receivers(M, tick, halfL, gk_own, exclude_pid, team, opp):
    rf, plist = players_at(M, tick)
    own = [p for p in plist if p["team"] == team]
    opps = [p for p in plist if p["team"] == opp]
    out, all_inner = [], []
    for p in own:
        if p["slot"] == gk_own or p["pid"] == exclude_pid:
            continue
        if abs(p["lx"]) <= 20.16 and p["ay"] > halfL / 3 and not in_box(p["lx"], p["ay"], halfL):
            u = body_vector(M, rf["period"], p["angle"]) if rf else None
            deg = angle_between(u, (-p["lx"], halfL - p["ay"]))
            all_inner.append(p)
            if deg is not None and deg <= 45:
                out.append((p, deg))
    return rf, own, opps, out, all_inner


ledger = list(csv.DictReader((BASE / "data/2029-30/cross-ledger/cross-ledger.csv").open(encoding="utf-8")))
id2name = {int(r["player_id"]): r["player"] for r in ledger if r["player"]}
records = []

for m in B.collect_matches():
    M = Match(m)
    frames, team, opp = M.frames, M.noj, M.opp
    if m["date"] == "2029-10-24":
        slot_names = B.player_names()
        for f in M.raw:
            for p in f["players"]:
                if p[2] == team and p[0] in slot_names:
                    id2name[p[1]] = slot_names[p[0]]
    gk_own = 0 if team == "home" else 18
    gk_opp = 18 if team == "home" else 0
    tev = M.team_events(team)
    intervals = setpiece_exclusion_intervals(frames, team, tev)

    def ball(k):
        return frames[k]["blx"], frames[k]["bay"]

    def controlled(k, seg_events):
        f = frames[k]
        if f["poss"] != team:
            return False
        if any(e["tick"] < f["tick"] < e["completionTick"] for e in seg_events):
            return False
        lx, ay = ball(k)
        return any(math.hypot(x - lx, y - ay) <= CONTROL_RADIUS_M for _, x, y in f[team])

    for n, (a, b) in enumerate(LP.seq_indices(frames, team)):
        sp = apply_setpiece_split(a, b, intervals)
        ob = sp["open_b"]
        if ob < a:
            continue
        r = segment_row(M, team, a, ob, f'{m["date"]}-ノジマ-{n}', sp["kind"], seq_b=b)
        if not r["ft"]:
            continue
        halfL = r["halfL"]
        shots = [e for e in tev if a <= e["_i"] <= ob and e["eventType"] in SHOT]
        first_shot_k = shots[0]["_i"] if shots else None
        end_pre = (first_shot_k - 1) if shots else ob
        box_k = next((k for k in range(a, end_pre + 1) if in_box(*ball(k), halfL)), None)
        shot_in_box_only = False
        if box_k is None and shots:
            slx, say = M.atk(team, frames[shots[0]["_i"]]["per"], shots[0]["lat"], shots[0]["lon"])
            shot_in_box_only = in_box(slx, say, halfL)
        box_reached = box_k is not None or shot_in_box_only
        seg_events = [e for e in M.events if e["eventType"] in PASS + CROSS + SHOT
                      and e["completionTick"] > frames[a]["tick"]
                      and e["tick"] < frames[ob]["tick"]]
        limit = min([k for k in (box_k, first_shot_k) if k is not None] or [ob + 1])
        origin_k = next((k for k in range(a, min(limit, ob + 1))
                         if ball(k)[1] > halfL / 3 and abs(ball(k)[0]) > 20.16
                         and controlled(k, seg_events)), None)
        if origin_k is None:
            continue
        of = frames[origin_k]
        olx, oay = ball(origin_k)
        rf, plist = players_at(M, of["tick"])
        own = [p for p in plist if p["team"] == team]
        opps = [p for p in plist if p["team"] == opp]
        carrier = min(own, key=lambda p: math.hypot(p["lx"] - olx, p["ay"] - oay), default=None)
        _, _, _, fwd, all_inner = fwd_receivers(M, of["tick"], halfL, gk_own,
                                                carrier["pid"] if carrier else None, team, opp)
        stratum = ("前向きの内側受け手あり" if fwd else
                   "内側受け手はいるが前向きなし" if all_inner else "内側受け手なし")
        opp_field = [p for p in opps if p["slot"] != gk_opp]
        receivers = []
        for p, deg in fwd:
            dist = math.hypot(p["lx"] - carrier["lx"], p["ay"] - carrier["ay"])
            clear = segment_clearance((carrier["lx"], carrier["ay"]), (p["lx"], p["ay"]), opp_field)
            nd = min((math.hypot(q["lx"] - p["lx"], q["ay"] - p["ay"]) for q in opps), default=None)
            ln = lane_of(p["lx"])
            receivers.append(dict(
                pid=p["pid"], lx=round(p["lx"], 2), ay=round(p["ay"], 2),
                facing_goal_deg=deg, dist_m=round(dist, 2),
                depth_diff_m=round(p["ay"] - oay, 2),
                lane=("中央" if ln == "中央" else
                      "同サイドハーフスペース" if p["lx"] * olx > 0 else "逆サイドハーフスペース"),
                nearest_opp_m=round(nd, 2) if nd is not None else None,
                lane_clearance_m=clear, blocked=bool(clear is not None and clear <= BLOCK_M),
                usable=bool(clear is not None and clear > BLOCK_M
                            and (nd or 0) >= PRESSURE_M and dist <= FAR_M)))
        trans_limit = limit
        trans_k = next((k for k in range(origin_k + 1, min(trans_limit, ob + 1))
                        if abs(ball(k)[0]) <= 20.16 and not in_box(*ball(k), halfL)
                        and controlled(k, seg_events)), None)
        inward = trans_k is not None

        # 実際の行動（起点〜進入/シュート/終了。イベント開始がその範囲内）
        act_end = min(trans_limit, ob + 1)
        acts = []
        for e in tev:
            if not (origin_k <= e["_i"] < act_end and e["eventType"] in PASS + CROSS):
                continue
            klx, kay = M.atk(team, frames[e["_i"]]["per"], e["lat"], e["lon"])
            elx = eay = None
            if e.get("traj"):
                elx, eay = M.atk(team, frames[e["_i"]]["per"], e["traj"][-1][0], e["traj"][-1][1])
            acts.append(dict(
                kind="クロス" if e["eventType"] in CROSS else "パス",
                seconds=round((frames[e["_i"]]["dt"] - of["dt"]) / 4, 2),
                from_lane=lane_of(klx), from_lx=round(klx, 2), from_ay=round(kay, 2),
                end_lane=lane_of(elx) if elx is not None else None,
                end_in_box=bool(elx is not None and in_box(elx, eay, halfL)),
                end_ay=round(eay, 2) if eay is not None else None,
                backward=bool(eay is not None and eay < kay - 3),
                receiver_recorded=bool(e.get("receiverSlot") != 255),
                player_pid=e.get("playerId")))
        failed_inward = bool(not inward and any(
            x["kind"] == "パス" and x["from_lane"] == "ワイド"
            and x["end_lane"] in ("中央", "ハーフスペース") and not x["end_in_box"]
            for x in acts))
        cross_any = any(x["kind"] == "クロス" for x in acts)
        if cross_any:
            action = "クロスあり"
        elif box_reached:
            action = "クロスなしでエリア進入（パス・運び）"
        elif acts:
            action = "進入なしで供給あり（ワイド内・戻し等）"
        else:
            action = "供給イベントなし（運びの喪失・アウト等）"

        # 持続（+1/+2/+3秒。決着フレームより前まで）
        persist = {}
        for T in (1, 2, 3):
            kk = next((k for k in range(origin_k, min(trans_limit, ob + 1))
                       if (frames[k]["dt"] - of["dt"]) / 4 >= T), None)
            if kk is None or (frames[kk]["dt"] - of["dt"]) / 4 > T + 0.6:
                persist[f"{T}s"] = None  # それまでに決着
            else:
                _, _, _, f2, _ = fwd_receivers(M, frames[kk]["tick"], halfL, gk_own,
                                               carrier["pid"] if carrier else None, team, opp)
                persist[f"{T}s"] = bool(f2)
        seconds_to_resolution = round(
            ((frames[min(trans_limit, ob)]["dt"] if trans_limit <= ob else frames[ob]["dt"])
             - of["dt"]) / 4, 2)

        # 起点〜移行/決着のワイド保持フレームで「使える受け手」の機会を追う
        track_end = min(trans_k if trans_k is not None else trans_limit, ob + 1)
        opp_frames = []
        wide_ctrl = 0
        deepest = halfL - oay
        for k in range(origin_k, track_end):
            lx, ay = ball(k)
            deepest = min(deepest, halfL - ay)
            if abs(lx) <= 20.16 or not controlled(k, seg_events):
                continue
            wide_ctrl += 1
            rf2, plist2 = players_at(M, frames[k]["tick"])
            own2 = [q for q in plist2 if q["team"] == team]
            opps2 = [q for q in plist2 if q["team"] == opp]
            if not own2:
                continue
            car2 = min(own2, key=lambda q: math.hypot(q["lx"] - lx, q["ay"] - ay))
            _, _, _, fwd2, _ = fwd_receivers(M, frames[k]["tick"], halfL, gk_own,
                                             car2["pid"], team, opp)
            sec = round((frames[k]["dt"] - of["dt"]) / 4, 2)
            for q, _deg in fwd2:
                dist = math.hypot(q["lx"] - car2["lx"], q["ay"] - car2["ay"])
                clear = segment_clearance((car2["lx"], car2["ay"]), (q["lx"], q["ay"]),
                                          [z for z in opps2 if z["slot"] != gk_opp])
                nd = min((math.hypot(z["lx"] - q["lx"], z["ay"] - q["ay"]) for z in opps2),
                         default=99)
                opp_frames.append(dict(seconds=sec, pid=q["pid"], dist_m=round(dist, 2),
                                       clearance_m=clear, nearest_opp_m=round(nd, 2),
                                       carrier_pid=car2["pid"],
                                       same_side_hs=bool(9.16 < abs(q["lx"]) <= 20.16
                                                         and q["lx"] * lx > 0),
                                       usable=bool(clear > BLOCK_M and nd >= PRESSURE_M
                                                   and dist <= FAR_M),
                                       usable_relaxed=bool(clear > 1.5 and nd >= 2.0
                                                           and dist <= 25.0)))
        usable_frames = [x for x in opp_frames if x["usable"]]
        opportunity = dict(
            wide_controlled_frames=wide_ctrl,
            ever_usable=bool(usable_frames),
            first_usable_seconds=min((x["seconds"] for x in usable_frames), default=None),
            usable_frame_seconds=sorted({x["seconds"] for x in usable_frames}),
            ever_usable_relaxed=any(x["usable_relaxed"] for x in opp_frames),
            ever_fwd_within_15m=any(x["dist_m"] <= 15 for x in opp_frames),
            ever_same_side_hs_fwd=any(x["same_side_hs"] for x in opp_frames),
            min_fwd_dist_m=min((x["dist_m"] for x in opp_frames), default=None),
            deepest_wide_m=round(deepest, 2),
            reached_box_depth=bool(deepest <= 16.5))
        actions_pre_transition = [x for x in acts if trans_k is None or
                                  x["seconds"] <= (frames[trans_k]["dt"] - of["dt"]) / 4 + 0.01]

        cu = body_vector(M, rf["period"], carrier["angle"]) if rf and carrier else None
        carrier_opp = min((math.hypot(q["lx"] - carrier["lx"], q["ay"] - carrier["ay"])
                           for q in opps), default=None)
        best = min(receivers, key=lambda x: (not x["usable"], x["blocked"], x["dist_m"]),
                   default=None)
        rec = dict(
            date=m["date"], opponent=m["opponent"], seq_id=r["seq_id"],
            minute=round(of["dt"] / 240, 1), origin_side="左" if olx > 0 else "右",
            origin_depth_m=round(halfL - oay, 2), origin_in_box_depth=bool(oay >= halfL - 16.5),
            carrier_pid=carrier["pid"] if carrier else None,
            carrier_facing_goal_deg=angle_between(cu, (-olx, halfL - oay)),
            carrier_facing_best_deg=(angle_between(cu, (best["lx"] - carrier["lx"],
                                                        best["ay"] - carrier["ay"]))
                                     if best else None),
            carrier_nearest_opp_m=round(carrier_opp, 2) if carrier_opp is not None else None,
            receiver_stratum=stratum, fwd_receivers=receivers,
            fwd_n=len(receivers), usable_any=any(x["usable"] for x in receivers),
            open_lane_any=any(not x["blocked"] for x in receivers),
            best=best, persist=persist, seconds_to_resolution=seconds_to_resolution,
            inward=inward,
            seconds_to_transition=(round((frames[trans_k]["dt"] - of["dt"]) / 4, 2)
                                   if trans_k is not None else None),
            failed_inward_pass=failed_inward, action=action, actions=acts,
            first_action=acts[0] if acts else None,
            cross_any=cross_any, box_reached=box_reached,
            opp_in_box=sum(1 for p in opp_field if in_box(p["lx"], p["ay"], halfL)),
            shots=r["shots"], xg=r["xg"], goals=sum(e["eventType"] == 1 for e in shots),
            opportunity=opportunity, actions_pre_transition=actions_pre_transition,
            setpiece_won=sp["kind"])
        # 排他分類（対象209のみ意味を持つ。最初の供給の選び方）
        inward_pass_any = any(x["kind"] == "パス" and x["end_lane"] in ("中央", "ハーフスペース")
                              and not x["end_in_box"] for x in acts)
        rec["inward_pass_any"] = inward_pass_any
        if receivers and not inward:
            fa = acts[0] if acts else None
            if failed_inward or (fa and fa["kind"] == "パス"
                                 and fa["end_lane"] in ("中央", "ハーフスペース")
                                 and not fa["end_in_box"]):
                rec["category"] = CATS[0]
            elif fa and fa["kind"] == "クロス":
                rec["category"] = CATS[1]
            elif fa and fa["end_in_box"]:
                rec["category"] = CATS[2]
            elif fa:
                rec["category"] = CATS[3]
            elif box_reached:
                rec["category"] = CATS[4]
            else:
                rec["category"] = CATS[5]
        else:
            rec["category"] = None
        records.append(rec)

for x in records:
    x["carrier"] = id2name.get(x["carrier_pid"], f'pid{x["carrier_pid"]}')
    for q in x["fwd_receivers"]:
        q["name"] = id2name.get(q["pid"], f'pid{q["pid"]}')
    if x["best"]:
        x["best"]["name"] = id2name.get(x["best"]["pid"], f'pid{x["best"]["pid"]}')

# ---------------------------------------------------------------- 既存JSONとの照合
prev = json.loads((BASE / "t20-hypothesis-c-denominator-2026-12-10.json").read_text(encoding="utf-8"))
prev_rs = {x["seq_id"]: x for x in prev["records"]["ノジマ"]}
assert len(records) == len(prev_rs) == 390, (len(records), len(prev_rs))
mismatch = []
for x in records:
    p = prev_rs.get(x["seq_id"])
    if p is None or p["inward"] != x["inward"] or p["receiver_stratum"] != x["receiver_stratum"] \
            or abs(p["xg"] - x["xg"]) > 1e-9 or p["failed_inward_pass"] != x["failed_inward_pass"] \
            or p["box_reached"] != x["box_reached"] or p["origin_side"] != x["origin_side"]:
        mismatch.append((x["seq_id"], p, {k: x[k] for k in
                         ("inward", "receiver_stratum", "xg", "failed_inward_pass", "box_reached")}))
    x["prev_category"] = p["category"] if p else None
    x["line_class"] = p["line_class"] if p else None
    x["def_line_height_m"] = p["def_line_height_m"] if p else None
    x["score_state"] = p["score_state"] if p else None
assert not mismatch, mismatch[:5]

target = [x for x in records if x["receiver_stratum"] == "前向きの内側受け手あり" and not x["inward"]]
inw96 = [x for x in records if x["inward"]]
inw64 = [x for x in inw96 if x["receiver_stratum"] == "前向きの内側受け手あり"]
assert (len(target), len(inw96), len(inw64)) == (209, 96, 64), (len(target), len(inw96), len(inw64))


def agg(rs, denom=None):
    n = len(rs)
    if not n:
        return dict(n=0)
    return dict(n=n, share_pct=pct(n, denom) if denom else None,
                xg_total=round(sum(x["xg"] for x in rs), 3),
                xg_per_origin=round(sum(x["xg"] for x in rs) / n, 4),
                shots=sum(x["shots"] for x in rs),
                shot_phases=sum(x["shots"] > 0 for x in rs),
                shot_pct=pct(sum(x["shots"] > 0 for x in rs), n),
                goals=sum(x["goals"] for x in rs),
                box_n=sum(x["box_reached"] for x in rs),
                box_pct=pct(sum(x["box_reached"] for x in rs), n),
                left=sum(x["origin_side"] == "左" for x in rs),
                right=sum(x["origin_side"] == "右" for x in rs),
                setpiece_won_n=sum(bool(x["setpiece_won"]) for x in rs),
                median_seconds_to_resolution=med([x["seconds_to_resolution"] for x in rs], 1),
                actions=dict(collections.Counter(x["action"] for x in rs)),
                prev_categories=dict(collections.Counter(x["prev_category"] for x in rs)))


def profile(rs):
    """起点時点の条件プロファイル（前向き受け手のいる起点用）。"""
    with_r = [x for x in rs if x["fwd_receivers"]]
    def share(f, sub=with_r):
        return dict(n=sum(bool(f(x)) for x in sub), denom=len(sub),
                    pct=pct(sum(bool(f(x)) for x in sub), len(sub)) if sub else None)
    return dict(
        n=len(rs), with_fwd_receiver=len(with_r),
        fwd_n_median=med([x["fwd_n"] for x in with_r], 1),
        usable_any=share(lambda x: x["usable_any"]),
        open_lane_any=share(lambda x: x["open_lane_any"]),
        all_blocked=share(lambda x: not x["open_lane_any"]),
        best_dist_median=med([x["best"]["dist_m"] for x in with_r], 1),
        best_clearance_median=med([min(x["best"]["lane_clearance_m"], 10) for x in with_r], 2),
        best_nearest_opp_median=med([x["best"]["nearest_opp_m"] for x in with_r], 2),
        best_depth_diff_median=med([x["best"]["depth_diff_m"] for x in with_r], 1),
        best_behind_carrier=share(lambda x: x["best"]["depth_diff_m"] < 0),
        best_lane=dict(collections.Counter(x["best"]["lane"] for x in with_r)),
        carrier_nearest_opp_median=med([x["carrier_nearest_opp_m"] for x in rs], 2),
        carrier_under_3m=share(lambda x: (x["carrier_nearest_opp_m"] or 99) < 3, rs),
        carrier_facing_goal_median=med([x["carrier_facing_goal_deg"] for x in rs], 0),
        carrier_facing_best_median=med([x["carrier_facing_best_deg"] for x in with_r], 0),
        origin_depth_median=med([x["origin_depth_m"] for x in rs], 1),
        origin_in_box_depth=share(lambda x: x["origin_in_box_depth"], rs),
        opp_in_box_median=med([x["opp_in_box"] for x in rs], 1),
        line_height_median=med([x["def_line_height_m"] for x in rs], 1),
        opportunity=dict(
            ever_usable=sum(x["opportunity"]["ever_usable"] for x in rs),
            ever_usable_pct=pct(sum(x["opportunity"]["ever_usable"] for x in rs), len(rs)),
            ever_relaxed=sum(x["opportunity"]["ever_usable_relaxed"] for x in rs),
            first_usable_median=med([x["opportunity"]["first_usable_seconds"] for x in rs], 1),
            ever_fwd_15m=sum(x["opportunity"]["ever_fwd_within_15m"] for x in rs),
            ever_same_side_hs=sum(x["opportunity"]["ever_same_side_hs_fwd"] for x in rs),
            min_fwd_dist_median=med([x["opportunity"]["min_fwd_dist_m"] for x in rs], 1),
            reached_box_depth=sum(x["opportunity"]["reached_box_depth"] for x in rs),
            wide_frames_median=med([x["opportunity"]["wide_controlled_frames"] for x in rs], 0)),
        persist={T: dict(still=sum(x["persist"][T] is True for x in with_r),
                         gone=sum(x["persist"][T] is False for x in with_r),
                         resolved_before=sum(x["persist"][T] is None for x in with_r))
                 for T in ("1s", "2s", "3s")})


def by_player(rs, key="carrier"):
    out = {}
    for k, c in collections.Counter(x[key] for x in rs).most_common():
        sub = [x for x in rs if x[key] == k]
        out[k] = dict(agg(sub, len(rs)),
                      categories=dict(collections.Counter(x["category"] for x in sub if x["category"])),
                      usable_any_n=sum(x["usable_any"] for x in sub))
    return out


# 感度: しきい値を変えた「使える受け手あり」
def usable_with(x, block, pressure, far=FAR_M):
    return any(q["lane_clearance_m"] > block and (q["nearest_opp_m"] or 0) >= pressure
               and q["dist_m"] <= far for q in x["fwd_receivers"])

sensitivity = {}
for label, (bl, pr) in {"基準 遮断2.0m/圧力3.0m": (2.0, 3.0), "遮断1.5m": (1.5, 3.0),
                       "遮断2.5m": (2.5, 3.0), "圧力2.0m": (2.0, 2.0),
                       "圧力4.0m": (2.0, 4.0)}.items():
    sensitivity[label] = dict(
        target209_usable=sum(usable_with(x, bl, pr) for x in target),
        inward64_usable=sum(usable_with(x, bl, pr) for x in inw64),
        target209_all_blocked=sum(not any(q["lane_clearance_m"] > bl for q in x["fwd_receivers"])
                                  for x in target),
        inward64_all_blocked=sum(not any(q["lane_clearance_m"] > bl for q in x["fwd_receivers"])
                                 for x in inw64))

# 条件別の移行率（前向き受け手あり273起点の中で）
fwd273 = target + inw64
def rate_table(conds):
    out = {}
    for label, f in conds.items():
        sub = [x for x in fwd273 if f(x)]
        out[label] = dict(n=len(sub), inward_n=sum(x["inward"] for x in sub),
                          inward_rate_pct=pct(sum(x["inward"] for x in sub), len(sub)) if sub else None,
                          xg_per_origin=round(sum(x["xg"] for x in sub) / len(sub), 4) if sub else None)
    return out

condition_rates = rate_table({
    "使える受け手あり": lambda x: x["usable_any"],
    "使える受け手なし": lambda x: not x["usable_any"],
    "全コース遮断": lambda x: not x["open_lane_any"],
    "コース開・圧力下か遠いのみ": lambda x: x["open_lane_any"] and not x["usable_any"],
    "保持者に相手3m未満": lambda x: (x["carrier_nearest_opp_m"] or 99) < 3,
    "保持者に相手3m以上": lambda x: (x["carrier_nearest_opp_m"] or 99) >= 3,
    "深い大外（ゴールから16.5m以内）": lambda x: x["origin_in_box_depth"],
    "浅い大外": lambda x: not x["origin_in_box_depth"],
    "左": lambda x: x["origin_side"] == "左",
    "右": lambda x: x["origin_side"] == "右",
    "使える受け手あり・浅い大外": lambda x: x["usable_any"] and not x["origin_in_box_depth"],
    "使える受け手あり・左": lambda x: x["usable_any"] and x["origin_side"] == "左",
    "使える受け手あり・右": lambda x: x["usable_any"] and x["origin_side"] == "右",
    "前向き受け手2人以上": lambda x: x["fwd_n"] >= 2,
    "前向き受け手1人": lambda x: x["fwd_n"] == 1,
    "最良受け手が保持者より後ろ": lambda x: x["best"] and x["best"]["depth_diff_m"] < 0,
    "最良受け手が保持者より前": lambda x: x["best"] and x["best"]["depth_diff_m"] >= 0,
    "機会が一度でも開いた（決着まで）": lambda x: x["opportunity"]["ever_usable"],
    "機会が開かなかった": lambda x: not x["opportunity"]["ever_usable"],
    "緩い機会も開かなかった": lambda x: not x["opportunity"]["ever_usable_relaxed"],
    "浅い大外・機会あり": lambda x: not x["origin_in_box_depth"] and x["opportunity"]["ever_usable"],
    "浅い大外・機会なし": lambda x: not x["origin_in_box_depth"] and not x["opportunity"]["ever_usable"],
    "前向き受け手が全員保持者より後ろ": lambda x: all(q["depth_diff_m"] < 0 for q in x["fwd_receivers"]),
    "保持者より前に前向き受け手あり": lambda x: any(q["depth_diff_m"] >= 0 for q in x["fwd_receivers"]),
    "浅い大外・全員後ろ": lambda x: not x["origin_in_box_depth"] and all(q["depth_diff_m"] < 0 for q in x["fwd_receivers"]),
    "起点の深さ16.5〜25m": lambda x: 16.5 < x["origin_depth_m"] <= 25,
    "起点の深さ25m超": lambda x: x["origin_depth_m"] > 25,
    "エリア内の相手3人以上": lambda x: x["opp_in_box"] >= 3,
    "エリア内の相手0人": lambda x: x["opp_in_box"] == 0,
    "相手ライン16.5m以内": lambda x: (x["def_line_height_m"] or 99) <= 16.5,
    "相手ライン25m超": lambda x: (x["def_line_height_m"] or 0) > 25,
    "同サイドハーフスペースに前向きあり": lambda x: any(q["lane"] == "同サイドハーフスペース" for q in x["fwd_receivers"]),
    "15m以内に前向きあり": lambda x: any(q["dist_m"] <= 15 for q in x["fwd_receivers"]),
    "最初の供給が内側へのパス": lambda x: bool(x["first_action"] and x["first_action"]["kind"] == "パス" and x["first_action"]["end_lane"] != "ワイド" and not x["first_action"]["end_in_box"]),
    "最初の供給がワイド内のパス": lambda x: bool(x["first_action"] and x["first_action"]["kind"] == "パス" and x["first_action"]["end_lane"] == "ワイド"),
    "最初の供給がクロス": lambda x: bool(x["first_action"] and x["first_action"]["kind"] == "クロス"),
    "最初の供給がエリアへのパス": lambda x: bool(x["first_action"] and x["first_action"]["kind"] == "パス" and x["first_action"]["end_in_box"]),
    "供給イベントなし": lambda x: not x["first_action"],
})

def cat_attrs(rs):
    return dict(deep_origin=sum(x["origin_in_box_depth"] for x in rs),
                all_fwd_behind=sum(all(q["depth_diff_m"] < 0 for q in x["fwd_receivers"]) for x in rs),
                all_blocked_origin=sum(not x["open_lane_any"] for x in rs),
                ever_usable=sum(x["opportunity"]["ever_usable"] for x in rs),
                ever_relaxed=sum(x["opportunity"]["ever_usable_relaxed"] for x in rs),
                opp_in_box_3plus=sum(x["opp_in_box"] >= 3 for x in rs),
                line_16_5_or_less=sum((x["def_line_height_m"] or 99) <= 16.5 for x in rs),
                origin_depth_median=med([x["origin_depth_m"] for x in rs], 1),
                first_action_seconds_median=med([x["first_action"]["seconds"] for x in rs if x["first_action"]], 1))

def first_kind(x):
    a = x["first_action"]
    if not a:
        return "供給なし"
    if a["kind"] == "クロス":
        return "クロス"
    if a["end_in_box"]:
        return "エリアへのパス"
    return "ワイド内のパス" if a["end_lane"] == "ワイド" else "内側へのパス"

def hard(x):
    """移行しにくかった条件の重なり（深い大外／前向き受け手全員が後ろ／相手ライン16.5m以内）。"""
    return (x["origin_in_box_depth"]
            or all(q["depth_diff_m"] < 0 for q in x["fwd_receivers"])
            or (x["def_line_height_m"] or 99) <= 16.5)

stratified = {}
for label, rs in (("浅い大外（16.5m超）", [x for x in fwd273 if not x["origin_in_box_depth"]]),
                  ("深さ25m超", [x for x in fwd273 if x["origin_depth_m"] > 25]),
                  ("前に前向き受け手あり",
                   [x for x in fwd273 if any(q["depth_diff_m"] >= 0 for q in x["fwd_receivers"])]),
                  ("相手ライン25m超", [x for x in fwd273 if (x["def_line_height_m"] or 0) > 25])):
    stratified[label] = {k: dict(n=len(sub), inward_n=sum(x["inward"] for x in sub),
                                 xg_per_origin=round(sum(x["xg"] for x in sub) / len(sub), 4) if sub else None,
                                 shots=sum(x["shots"] for x in sub))
                         for k in ("内側へのパス", "ワイド内のパス", "クロス", "エリアへのパス", "供給なし")
                         for sub in [[x for x in rs if first_kind(x) == k]]}
hard_conditions = dict(
    target209_any=sum(hard(x) for x in target), target209_none=sum(not hard(x) for x in target),
    inward64_any=sum(hard(x) for x in inw64), inward64_none=sum(not hard(x) for x in inw64),
    fwd273_any=dict(n=sum(hard(x) for x in fwd273), inward_n=sum(x["inward"] for x in fwd273 if hard(x))),
    fwd273_none=dict(n=sum(not hard(x) for x in fwd273),
                     inward_n=sum(x["inward"] for x in fwd273 if not hard(x))),
    none_target_categories=dict(collections.Counter(x["category"] for x in target if not hard(x))),
    note="3条件は互いに重なる（深い大外ではエリア外の受け手はほぼ全員後ろになる）ため合算しない")


result = dict(
    title="T-20 前向き受け手ありで移行しなかった209起点の切り分け（2026-12-11）",
    reproduction=dict(origins=len(records), target=len(target), inward96=len(inw96),
                      inward_with_fwd=len(inw64),
                      fwd_total=len(fwd273),
                      note="既存JSONとseq_id・移行・受け手層・xG・試行失敗・到達・サイドを全390件照合し不一致0"),
    thresholds=dict(block_m=BLOCK_M, pressure_m=PRESSURE_M, far_m=FAR_M),
    target_overall=agg(target), inward96_overall=agg(inw96), inward64_overall=agg(inw64),
    categories={c: dict(agg([x for x in target if x["category"] == c], len(target)),
                        attrs=cat_attrs([x for x in target if x["category"] == c])) for c in CATS},
    attrs_target=cat_attrs(target), attrs_inward64=cat_attrs(inw64), attrs_inward96=cat_attrs([x for x in inw96 if x["fwd_receivers"]]),
    category_by_side={c: {s: agg([x for x in target if x["category"] == c and x["origin_side"] == s])
                          for s in ("左", "右")} for c in CATS},
    actions_target={k: agg([x for x in target if x["action"] == k], len(target))
                    for k in sorted({x["action"] for x in target})},
    first_action_target=dict(collections.Counter(
        (x["first_action"]["kind"] + "→" + ("エリア内" if x["first_action"]["end_in_box"]
         else str(x["first_action"]["end_lane"]))) if x["first_action"] else "供給なし"
        for x in target)),
    profiles=dict(target209=profile(target), inward64=profile(inw64), inward96=profile(inw96)),
    condition_rates_fwd273=condition_rates, stratified_first_action=stratified,
    hard_conditions=hard_conditions,
    sensitivity=sensitivity,
    by_carrier_target=by_player(target),
    by_carrier_inward64=by_player(inw64),
    by_best_receiver_target=dict(collections.Counter(x["best"]["name"] for x in target).most_common()),
    by_best_receiver_inward64=dict(collections.Counter(x["best"]["name"] for x in inw64).most_common()),
    by_side={s: dict(target=agg([x for x in target if x["origin_side"] == s]),
                     inward64=agg([x for x in inw64 if x["origin_side"] == s]),
                     categories=dict(collections.Counter(
                         x["category"] for x in target if x["origin_side"] == s)))
             for s in ("左", "右")},
    by_match={f'{d}': dict(target=agg([x for x in target if x["date"] == d]),
                           inward64_n=sum(x["date"] == d for x in inw64),
                           opponent=next(x["opponent"] for x in records if x["date"] == d))
              for d in sorted({x["date"] for x in records})},
    # 「増やせる余地」の上限試算に使う素朴な量（因果ではない。レポートで留保つき）
    usable_not_tried=dict(
        n=sum(x["category"] in CATS[1:4] for x in target),
        note="分類2〜4（供給はあったが内側へ出さなかった）。移行64回の平均xGを"
             "そのまま当てはめる試算は選択バイアスを含む上限寄りで、見返りの約束ではない"),
    records=records,
)
(BASE / "t20-209-nontransition-2026-12-11.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")

print(result["reproduction"])
print("対象", result["target_overall"])
for c, v in result["categories"].items():
    print(c, v)
print("移行96", result["inward96_overall"]); print("移行64", result["inward64_overall"])
print(json.dumps(result["profiles"], ensure_ascii=False, indent=1))
print(json.dumps(condition_rates, ensure_ascii=False, indent=1))
print(json.dumps(sensitivity, ensure_ascii=False))
print("保持者209", {k: (v["n"], v["xg_per_origin"], v["usable_any_n"]) for k, v in result["by_carrier_target"].items()})
print("保持者64", {k: v["n"] for k, v in result["by_carrier_inward64"].items()})
print("受け手209", result["by_best_receiver_target"]); print("受け手64", result["by_best_receiver_inward64"])
print("最初供給", result["first_action_target"]); print("行動", json.dumps(result["actions_target"], ensure_ascii=False))
print("左右", json.dumps(result["by_side"], ensure_ascii=False))
print("試合", json.dumps(result["by_match"], ensure_ascii=False))


# ---------------------------------------------------------------- 図
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "Noto Sans CJK JP"
NAVY, STEEL, GOLD = "#0B2535", "#8597B2", "#C49363"
fig, axes = plt.subplots(1, 3, figsize=(15, 5.2))
cats = result["categories"]
labels = [c[2:] for c in CATS]
ns = [cats[c]["n"] for c in CATS]
axes[0].barh(labels[::-1], ns[::-1], color=[NAVY, STEEL, GOLD, STEEL, NAVY, GOLD][::-1])
for i, c in enumerate(CATS[::-1]):
    axes[0].text(cats[c]["n"] + 1, i, f'{cats[c]["n"]}回  xG/起点{cats[c]["xg_per_origin"]:.4f}',
                 va="center", fontsize=9)
axes[0].set_xlim(0, max(ns) * 1.75); axes[0].set_title("209起点の切り分け（最初の供給）", fontsize=12)
axes[0].tick_params(labelsize=9)
cr = result["condition_rates_fwd273"]
keys = ["深い大外（ゴールから16.5m以内）", "起点の深さ16.5〜25m", "起点の深さ25m超",
        "前向き受け手が全員保持者より後ろ", "保持者より前に前向き受け手あり",
        "相手ライン16.5m以内", "相手ライン25m超",
        "全コース遮断", "使える受け手あり", "機会が一度でも開いた（決着まで）", "機会が開かなかった"]
short = ["深い大外", "深さ16.5〜25m", "深さ25m超", "受け手全員が後ろ", "前に受け手あり",
         "相手ライン深い", "ライン25m超", "全コース遮断(起点)", "使える受け手(起点)",
         "機会が開いた", "機会なし"]
rates = [cr[k]["inward_rate_pct"] for k in keys]
cols = [GOLD]*7 + [STEEL]*4
axes[1].barh(short[::-1], rates[::-1], color=cols[::-1])
for i, k in enumerate(keys[::-1]):
    axes[1].text(cr[k]["inward_rate_pct"] + .6, i, f'{cr[k]["inward_rate_pct"]}% ({cr[k]["inward_n"]}/{cr[k]["n"]})',
                 va="center", fontsize=9)
axes[1].set_xlim(0, 48); axes[1].set_title("条件別の移行率（273起点）\n金=分けた条件／灰=分けなかった幾何", fontsize=12)
axes[1].tick_params(labelsize=9)
fk = ["最初の供給が内側へのパス", "最初の供給がワイド内のパス", "最初の供給がクロス",
      "最初の供給がエリアへのパス", "供給イベントなし"]
fl = ["内側へのパス", "ワイド内のパス", "クロス", "エリアへのパス", "供給なし"]
axes[2].barh(fl[::-1], [cr[k]["n"] - cr[k]["inward_n"] for k in fk[::-1]], color=STEEL, label="移行しなかった")
axes[2].barh(fl[::-1], [cr[k]["inward_n"] for k in fk[::-1]],
             left=[cr[k]["n"] - cr[k]["inward_n"] for k in fk[::-1]], color=NAVY, label="移行した")
for i, k in enumerate(fk[::-1]):
    axes[2].text(cr[k]["n"] + 2, i, f'移行{cr[k]["inward_n"]}/{cr[k]["n"]}', va="center", fontsize=9)
axes[2].set_xlim(0, 115); axes[2].legend(fontsize=9, loc="lower right", bbox_to_anchor=(1.0, -0.18), ncol=2)
axes[2].set_title("最初の供給と移行（273起点）", fontsize=12); axes[2].tick_params(labelsize=9)
for ax in axes:
    ax.spines[["top", "right"]].set_visible(False)
fig.suptitle("T-20 前向き受け手ありで移行しなかった209起点（2026-12-11、9試合・セットプレー除外）",
             fontsize=14, color=NAVY, fontweight="bold")
fig.tight_layout(rect=(0, 0, 1, .93))
fig.savefig(BASE / "t20-209-nontransition-2026-12-11.png", dpi=180)
print("figure done")

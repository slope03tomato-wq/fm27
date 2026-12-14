#!/usr/bin/env python3
"""承認済み「次に測る順番」3件（2026-12-11。決定C維持、設定試行なし）。

(i) T-09: 相手GKの長い配球がワイドのフリーな受け手へ完了した25本の下流
    （同一保持局面のその後）。対照は、ワイドで始まった通常の相手局面
    （相手基準で自陣／ミドルサード開始、対象48本の局面を除く）と、
    競り合い19本の拾った側の局面。
(ii) T-04: 受け手候補の質（蹴った時点の最寄り相手・身体の向き・コース余裕）
    と、確保20局面 対 候補へ出した12局面（つながった7／失われた5）の下流。
(iii) F-13: 相手960局面のセットプレー除外（除外区間方式、除外前後を併記）と
    スコア状態の層別。被シュート位置の内訳も同じ分母で足す。

物差しは FORMAT.md 第9節＋ fmlens_metrics.py（xGはシュート単位帰属のみ、
種別24の完了tickを着地に使わない＝着地は既存明細の着地基準をそのまま使う、
セットプレー除外区間方式、エリア到達は弾道を除いた到達）。
対象の同定は既存明細 nightly-gates-t04-t09-2026-12-10.json の tick を使い、
母数（ワイド48本・完了25本・候補あり配球37局面・相手960局面と帯別表）の
再現を確認してから下流だけを足す。保持局面は long-possession-analysis の
seq_indices（possession、None 2秒超で切断）で、既存集計と同一。
「下流」はイベントのフレームから、その局面の終了まで。局面が生き残ること
自体が結果の一部なので、継続時間の差を原因として読まない。
候補の質のしきい値（フリー=最寄り相手3m以上、コース非遮断=線分2m超、
前向き=ゴール中央へ45度以内）は T-20 と同じ近似で、感度ではなく記述。
出力: downstream-t09-t04-f13-2026-12-11.json と図3点
  （unresolved-reports-2026-12-10/visuals/U-09-fig2.png ほか）
"""
import collections, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))  # angle保持版を先に
import build_cross_ledger as B  # noqa: E402
import fmlens_metrics as FM  # noqa: E402
import importlib.util as _ilu  # noqa: E402
_spec = _ilu.spec_from_file_location("LP", BASE / "long-possession-analysis.py")
LP = _ilu.module_from_spec(_spec); _spec.loader.exec_module(LP)

_parse_cache = {}
_orig_parse = B.parse
def _cached_parse(path):
    if path not in _parse_cache:
        _parse_cache[path] = _orig_parse(path)
    return _parse_cache[path]
B.parse = _cached_parse

GATES = json.loads((BASE / "nightly-gates-t04-t09-2026-12-10.json").read_text(encoding="utf-8"))
RECHECK = json.loads((BASE / "nightly-2d-recheck-2026-12-10.json").read_text(encoding="utf-8"))


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), 2) if xs else None


def pct(k, n):
    return round(100 * k / n, 1) if n else None


class Match:
    def __init__(self, m):
        self.m = m
        self.frames, self.events = LP.prepare_frames(m)   # ノジマ基準座標
        self.noj = m["nojima"]
        self.opp = "away" if self.noj == "home" else "home"
        self.by_tick = {f["tick"]: i for i, f in enumerate(self.frames)}
        self.beleza = m["date"] in FM.BELEZA_DATES
        self.halfL = self.frames[-1]["halfL"]
        for e in self.events:
            e["_i"] = self.by_tick.get(e["tick"])
        self.events = sorted((e for e in self.events if e["_i"] is not None),
                             key=lambda e: (e["_i"], e["tick"]))
        self.xg_diag = {t: FM.assign_shot_xg(
            self.frames, self.events, t,
            xg_of_frame=lambda f, tt: f["hxg" if tt == "home" else "axg"],
            idx_key="_i", type_key="eventType") for t in ("home", "away")}
        raw, _ = B.parse(m["path"])
        self.raw = [f for f in raw if f["period"] < 3]
        B.ORIENT.clear()
        for period in (1, 2):
            ys = [p[5] for f in self.raw[::200] if f["period"] == period
                  for p in f["players"] if p[0] == 0 and p[4]]
            if ys:
                B.ORIENT[period] = -1 if sum(ys) / len(ys) > 0 else 1
        self.orient = dict(B.ORIENT)  # B.ORIENT は全体共有のため試合ごとに保持
        self.raw_by_tick = {f["tick"]: f for f in self.raw}
        self.sign = 1 if self.noj == "home" else -1
        self.seqs = {t: LP.seq_indices(self.frames, t) for t in ("home", "away")}

    def conv(self, period, x, y):
        B.ORIENT.clear(); B.ORIENT.update(self.orient)
        lx, ay = B.norm(period, x, y)
        return self.sign * lx, self.sign * ay

    def players_at(self, tick):
        rf = self.raw_by_tick.get(tick)
        if rf is None:
            return None, []
        out = []
        for p in rf["players"]:
            if not p[4]:
                continue
            lx, ay = self.conv(rf["period"], p[3], p[5])
            out.append(dict(slot=p[0], pid=p[1], team=p[2], lx=lx, ay=ay,
                            angle=p[6] if len(p) > 6 else 361))
        return rf, out

    def body_vector(self, period, ang):
        if ang is None or ang >= 361:
            return None
        s = self.orient.get(period, -1 if period == 1 else 1)
        th = math.radians(ang)
        return (self.sign * (-s * math.sin(th)), self.sign * (s * math.cos(th)))

    def seq_containing(self, team, i):
        for a, b in self.seqs[team]:
            if a <= i <= b:
                return a, b
        return None

    def downstream(self, team, i, seq=None):
        """フレーム i から局面終了まで（team の攻撃方向基準）。"""
        seq = seq or self.seq_containing(team, i)
        if seq is None:
            # 保持表示の遅れでイベントが局面の直前にある場合は、5秒以内に
            # 始まる同チームの次の局面へつなぐ（競り合い直後など）
            seq = next(((a, b) for a, b in self.seqs[team]
                        if a > i and self.frames[a]["dt"] - self.frames[i]["dt"] <= 20
                        and self.frames[a]["per"] == self.frames[i]["per"]), None)
        if seq is None:
            return None
        a, b = seq
        s = 1 if team == self.noj else -1
        F = self.frames
        coords = [(s * F[k]["blx"], s * F[k]["bay"]) for k in range(i, b + 1)]
        ev = [e for e in self.events if e["team"] == team and i <= e["_i"] <= b]
        shots = [e for e in ev if e["eventType"] in FM.SHOT_TYPES]
        fs = shots[0] if shots else None
        fs_xy = None
        if fs is not None:
            lx, ay = self.conv(F[fs["_i"]]["per"], fs["lat"], fs["lon"])
            fs_xy = (s * lx, s * ay)
        arr = FM.box_arrival_excl_shot_flight(
            coords, (fs["_i"] - i) if fs else None, fs_xy, self.halfL)
        ft = next((k for k in range(i, b + 1) if s * F[k]["bay"] > self.halfL / 3), None)
        return dict(
            seq=[a, b], seq_start_sec_before=round((F[i]["dt"] - F[a]["dt"]) / 4, 2),
            remain_sec=round((F[b]["dt"] - F[i]["dt"]) / 4, 2),
            passes=sum(e["eventType"] in FM.PASS_TYPES for e in ev),
            crosses=sum(e["eventType"] in FM.CROSS_TYPES for e in ev),
            max_ay=round(max(y for _, y in coords), 2),
            reach_middle=any(y >= -self.halfL / 3 for _, y in coords),
            reach_final=ft is not None,
            sec_to_final=round((F[ft]["dt"] - F[i]["dt"]) / 4, 2) if ft is not None else None,
            box=arr["box_excl_flight"], pocket=arr["pocket_excl_flight"],
            shots=len(shots), xg=round(sum(e.get("_xg") or 0 for e in shots), 4),
            shot_secs=[round((F[e["_i"]]["dt"] - F[i]["dt"]) / 4, 2) for e in shots],
            setpiece_after=any(e["flags"] & (FM.CORNER_BIT | FM.FK_BIT) for e in ev if e["_i"] > i),
            end_ay=coords[-1][1],
            event_pids=[e.get("playerId") for e in ev],
        )


def agg_down(rows):
    rows = [r for r in rows if r and "remain_sec" in r]
    n = len(rows)
    if not n:
        return dict(n=0)
    return dict(
        n=n, remain_sec_med=med([r["remain_sec"] for r in rows]),
        passes_med=med([r["passes"] for r in rows]),
        reach_final=sum(r["reach_final"] for r in rows),
        reach_final_pct=pct(sum(r["reach_final"] for r in rows), n),
        sec_to_final_med=med([r["sec_to_final"] for r in rows]),
        box=sum(r["box"] for r in rows), box_pct=pct(sum(r["box"] for r in rows), n),
        shot_seqs=sum(r["shots"] > 0 for r in rows),
        shot_pct=pct(sum(r["shots"] > 0 for r in rows), n),
        shots=sum(r["shots"] for r in rows), xg_total=round(sum(r["xg"] for r in rows), 3),
        xg_per=round(sum(r["xg"] for r in rows) / n, 4),
        max_ay_med=med([r["max_ay"] for r in rows]),
        setpiece_after=sum(r["setpiece_after"] for r in rows),
        crosses=sum(r["crosses"] for r in rows),
    )


def angle_between(u, v):
    if u is None or math.hypot(*v) < 1e-9:
        return None
    c = (u[0] * v[0] + u[1] * v[1]) / math.hypot(*v)
    return round(math.degrees(math.acos(max(-1.0, min(1.0, c)))), 1)


matches = {}
for m in B.collect_matches():
    M = Match(m); matches[m["date"]] = M
    print(m["date"], m["opponent"], "seqs", {t: len(v) for t, v in M.seqs.items()}, flush=True)

out = dict(xg_diag={d: {t: {k: v for k, v in x.items() if k != "delay_frames"}
                        for t, x in M.xg_diag.items()} for d, M in matches.items()})

# ============================================================ (i) T-09
gk = [r for r in GATES["detail"]["gk_opp_long"] if r["land_lane"] == "ワイド"]
done25 = [r for r in gk if r["completed"]]
contest19 = [r for r in gk if not r["completed"] and r["land_in_pitch"]]
BASELINE_DATES = {"2029-08-26","2029-09-01","2029-09-16","2029-09-22","2029-09-26","2029-10-07","2029-10-13","2029-10-20","2029-10-24"}  # Q-147当日分: 門は既存9試合分の部分集合で再現（Q-132と同形）
assert (len([r for r in gk if r["date"] in BASELINE_DATES]), len([r for r in done25 if r["date"] in BASELINE_DATES]), len([r for r in contest19 if r["date"] in BASELINE_DATES])) == (48, 25, 19)
target_seqs = set()
t09_rows = []
for r in gk:
    M = matches[r["date"]]; i = M.by_tick[r["tick"]]
    seq = M.seq_containing(M.opp, i)
    if seq:
        target_seqs.add((r["date"], tuple(seq)))
for r in done25:
    M = matches[r["date"]]; i = M.by_tick[r["tick"]]
    d = M.downstream(M.opp, i)
    t09_rows.append(dict(date=r["date"], opponent=r["opponent"], beleza=M.beleza,
                         minute=r["minute"], dist=r["dist"], land_ay_nojima=r["land_ay"],
                         land_third_nojima=r["land_third"], press_m=r["press_m"],
                         receiver_pid=r.get("receiver_pid"), **{k: v for k, v in (d or {}).items()
                                                                if k != "event_pids"}))
# 競り合い19本: 拾った側（着地基準の最初のボールイベント）の局面を、そのイベントから
contest_rows = []
for r in contest19:
    M = matches[r["date"]]
    nb = r.get("next_ball_event")
    if not nb:
        continue
    team = M.noj if nb["team"] == "ノジマ" else M.opp
    j = M.by_tick.get(nb["tick"])
    d = M.downstream(team, j) if j is not None else None
    contest_rows.append(dict(date=r["date"], won_by=nb["team"], beleza=M.beleza,
                             **{k: v for k, v in (d or {}).items() if k != "event_pids"}))
# 対照: ワイドで始まった通常の相手局面（相手基準で自陣／ミドル開始。48本の局面を除く）
controls = []
for date, M in matches.items():
    s = -1
    for a, b in M.seqs[M.opp]:
        if (date, (a, b)) in target_seqs:
            continue
        lx, ay = s * M.frames[a]["blx"], s * M.frames[a]["bay"]
        if FM.lane_of(lx) != "ワイド" or ay > M.halfL / 3:
            continue
        d = M.downstream(M.opp, a, seq=(a, b))
        controls.append(dict(date=date, beleza=M.beleza,
                             start_third="自陣サード" if ay < -M.halfL / 3 else "ミドルサード",
                             start_ay=round(ay, 2),
                             **{k: v for k, v in d.items() if k != "event_pids"}))
out["T-09"] = dict(
    denominators=dict(wide48=len(gk), completed25=len(done25), contest19=len(contest19),
                      downstream_found=sum("remain_sec" in r for r in t09_rows),
                      shots_within15_repro=sum(r["opp_shot15"] for r in gk)),
    completed25_downstream=agg_down(t09_rows),
    completed25_no_beleza=agg_down([r for r in t09_rows if not r["beleza"]]),
    completed25_beleza=agg_down([r for r in t09_rows if r["beleza"]]),
    completed25_by_landing={k: agg_down([r for r in t09_rows if r["land_third_nojima"] == k])
                            for k in ("ファイナルサード", "ミドルサード")},
    control_wide_start=agg_down(controls),
    control_by_third={k: agg_down([r for r in controls if r["start_third"] == k])
                      for k in ("自陣サード", "ミドルサード")},
    control_no_beleza=agg_down([r for r in controls if not r["beleza"]]),
    contest_nojima_won=agg_down([r for r in contest_rows if r["won_by"] == "ノジマ"]),
    contest_opp_won=agg_down([r for r in contest_rows if r["won_by"] == "相手"]),
    rows=t09_rows, contest_rows=contest_rows,
    control_n_by_date=dict(collections.Counter(r["date"] for r in controls)),
)

# ============================================================ (ii) T-04
seqs254 = GATES["detail"]["box_seqs"]
c37 = [s for s in seqs254 if s.get("exit_candidate") and s.get("first_distribution")]
assert (len([s for s in seqs254 if s["date"] in BASELINE_DATES]), len([s for s in c37 if s["date"] in BASELINE_DATES])) == (254, 37)
t04_rows = []
for s in c37:
    M = matches[s["date"]]; fd = s["first_distribution"]; i = M.by_tick[fd["tick"]]
    if fd.get("landing_within5m_candidate"):
        group = "候補へ・つながった" if fd.get("candidate_next_touch") or fd.get("to_candidate_receiver") else "候補へ・失われた"
    elif fd["type"] in FM.PASS_TYPES and fd.get("receiver_recorded"):
        group = "確保（近い味方へ完了）"
    else:
        group = "その他（候補外の未完了・クリア）"
    # 候補の質（蹴った時点、最深フレーム候補の現在位置）
    rf, players = M.players_at(fd["tick"])
    opps = [p for p in players if p["team"] == M.opp and p["slot"] not in (0, 18)]
    actor = next((p for p in players if p["pid"] == fd["actor_pid"]), None)
    cands = []
    for c in s["candidates"]:
        p = next((x for x in players if x["pid"] == c["pid"]), None)
        if p is None:
            continue
        nearest = min((math.hypot(p["lx"] - o["lx"], p["ay"] - o["ay"]) for o in opps), default=None)
        clearance = None; dist = None
        if actor is not None:
            vx, vy = p["lx"] - actor["lx"], p["ay"] - actor["ay"]
            dist = math.hypot(vx, vy)
            ds = []
            for o in opps:
                t = ((o["lx"] - actor["lx"]) * vx + (o["ay"] - actor["ay"]) * vy) / (dist ** 2) if dist else 0
                if 0.1 <= t <= 0.9:
                    ds.append(math.hypot(o["lx"] - (actor["lx"] + t * vx), o["ay"] - (actor["ay"] + t * vy)))
            clearance = round(min(ds), 2) if ds else 99.0
        facing = angle_between(M.body_vector(rf["period"], p["angle"]),
                               (0 - p["lx"], M.halfL - p["ay"])) if rf else None
        cands.append(dict(pid=c["pid"], name=c["name"], lx=round(p["lx"], 2), ay=round(p["ay"], 2),
                          lane=FM.lane_of(p["lx"]), nearest_opp_m=round(nearest, 2) if nearest else None,
                          dist_from_actor_m=round(dist, 2) if dist else None,
                          course_clearance_m=clearance, facing_goal_deg=facing,
                          free=bool(nearest and nearest >= 3),
                          course_open=bool(clearance is not None and clearance > 2),
                          forward=bool(facing is not None and facing <= 45)))
    d = M.downstream(M.noj, i)
    cand_pids = {c["pid"] for c in s["candidates"]}
    later = [pid for pid in (d or {}).get("event_pids", [])[1:] if pid in cand_pids]
    t04_rows.append(dict(
        date=s["date"], opponent=s["opponent"], beleza=M.beleza, group=group,
        minute=s["minute"], actor=fd["actor"], type=fd["type"], pass_dist=fd["dist"],
        pass_height_m=fd.get("height_m"), pass_gain_m=fd.get("gain_m"),
        receiver=fd.get("receiver"), candidate_n=len(s["candidates"]),
        candidates=cands,
        any_free=any(c["free"] for c in cands), any_course_open=any(c["course_open"] for c in cands),
        any_forward=any(c["forward"] for c in cands),
        any_free_and_open=any(c["free"] and c["course_open"] for c in cands),
        any_free_open_forward=any(c["free"] and c["course_open"] and c["forward"] for c in cands),
        best_nearest_opp=max((c["nearest_opp_m"] or 0 for c in cands), default=None),
        candidate_touched_later=bool(later),
        opp_shot15_from_regain=s.get("opp_shot15"), opp_xg15_from_regain=s.get("opp_xg15_shot_unit"),
        **{k: v for k, v in (d or {}).items() if k != "event_pids"}))
groups = ["候補へ・つながった", "候補へ・失われた", "確保（近い味方へ完了）", "その他（候補外の未完了・クリア）"]
print("T-04 groups", collections.Counter(r["group"] for r in t04_rows))


def t04_agg(rows):
    base = agg_down(rows)
    if not rows:
        return base
    base.update(
        pass_dist_med=med([r["pass_dist"] for r in rows]),
        pass_height_med=med([r["pass_height_m"] for r in rows]),
        candidate_n_med=med([r["candidate_n"] for r in rows]),
        any_free=sum(r["any_free"] for r in rows),
        any_course_open=sum(r["any_course_open"] for r in rows),
        any_forward=sum(r["any_forward"] for r in rows),
        any_free_and_open=sum(r["any_free_and_open"] for r in rows),
        any_free_open_forward=sum(r["any_free_open_forward"] for r in rows),
        best_nearest_med=med([r["best_nearest_opp"] for r in rows]),
        candidate_touched_later=sum(r["candidate_touched_later"] for r in rows),
        opp_shot15=sum(r["opp_shot15_from_regain"] or 0 for r in rows),
        opp_xg15=round(sum(r["opp_xg15_from_regain"] or 0 for r in rows), 3))
    return base


all_cands = [c for r in t04_rows for c in r["candidates"]]
out["T-04"] = dict(
    denominators=dict(box254=len(seqs254), candidate37=len(c37),
                      groups=dict(collections.Counter(r["group"] for r in t04_rows))),
    by_group={g: t04_agg([r for r in t04_rows if r["group"] == g]) for g in groups},
    candidate12=t04_agg([r for r in t04_rows if r["group"].startswith("候補へ")]),
    all37=t04_agg(t04_rows),
    candidate_quality_all=dict(
        candidates_total=len(all_cands),
        free=sum(c["free"] for c in all_cands), course_open=sum(c["course_open"] for c in all_cands),
        forward=sum(c["forward"] for c in all_cands),
        free_and_open=sum(c["free"] and c["course_open"] for c in all_cands),
        free_open_forward=sum(c["free"] and c["course_open"] and c["forward"] for c in all_cands),
        nearest_opp_med=med([c["nearest_opp_m"] for c in all_cands]),
        dist_med=med([c["dist_from_actor_m"] for c in all_cands]),
        facing_med=med([c["facing_goal_deg"] for c in all_cands]),
        lanes=dict(collections.Counter(c["lane"] for c in all_cands))),
    rows=t04_rows,
)

# ============================================================ (iii) F-13
BANDS = ["0-15分", "15-30分", "30-45分", "45-60分", "60-75分", "75-90+分"]


def band(minute):
    for lo, hi in [(0, 15), (15, 30), (30, 45), (45, 60), (60, 75), (75, 200)]:
        if lo <= minute < hi:
            return f"{lo}-{hi if hi < 200 else '90+'}分"


f13 = []
for date, M in matches.items():
    intervals = FM.setpiece_exclusion_intervals(
        M.frames, M.opp, [e for e in M.events if e["team"] == M.opp])
    for a, b in M.seqs[M.opp]:
        fa = M.frames[a]
        ng = fa["hg"] if M.noj == "home" else fa["ag"]
        og = fa["ag"] if M.noj == "home" else fa["hg"]
        split = FM.apply_setpiece_split(a, b, intervals)
        ob = split["open_b"]

        def shots_in(x, y):
            rows = []
            for e in M.events:
                if e["team"] == M.opp and e["eventType"] in FM.SHOT_TYPES and x <= e["_i"] <= y:
                    lx, ay = M.conv(M.frames[e["_i"]]["per"], e["lat"], e["lon"])
                    rows.append(dict(xg=e.get("_xg") or 0, lx=round(-lx, 2), ay=round(-ay, 2),
                                     in_box=FM.in_box(-lx, -ay, M.halfL), lane=FM.lane_of(-lx),
                                     dist_goal=round(math.hypot(lx, M.halfL + ay), 2),
                                     setpiece_flag=bool(e["flags"] & (FM.CORNER_BIT | FM.FK_BIT))))
            return rows
        f13.append(dict(
            date=date, beleza=M.beleza, minute=round(fa["dt"] / 240, 1),
            band=band(round(fa["dt"] / 240, 1)),
            score_nojima="リード" if ng > og else "ビハインド" if ng < og else "同点",
            dur=round((M.frames[b]["dt"] - fa["dt"]) / 4, 2),
            shots=shots_in(a, b),
            open_exists=ob >= a, cut_type=split["cut_type"], cut_kind=split["kind"],
            open_dur=round((M.frames[ob]["dt"] - fa["dt"]) / 4, 2) if ob >= a else None,
            open_shots=shots_in(a, ob) if ob >= a else []))
assert len([r for r in f13 if r["date"] in BASELINE_DATES]) == 960


def f13_agg(rows, key="shots", dur_key="dur"):
    n = len(rows); sh = [s for r in rows for s in r[key]]
    return dict(n=n, shot_seqs=sum(bool(r[key]) for r in rows),
                rate_pct=pct(sum(bool(r[key]) for r in rows), n), shots=len(sh),
                xg_total=round(sum(s["xg"] for s in sh), 3),
                xg_per=round(sum(s["xg"] for s in sh) / n, 4) if n else None,
                xg_per_shot=round(sum(s["xg"] for s in sh) / len(sh), 4) if sh else None,
                dur_med=med([r[dur_key] for r in rows]),
                in_box_shots=sum(s["in_box"] for s in sh),
                shot_dist_med=med([s["dist_goal"] for s in sh]),
                shot_lanes=dict(collections.Counter(s["lane"] for s in sh)))


open_rows = [r for r in f13 if r["open_exists"]]
repro = {b: f13_agg([r for r in f13 if r["band"] == b]) for b in BANDS}
old = RECHECK["F-13_opp_by_band"]["all"]
out["F-13"] = dict(
    denominators=dict(opp_seqs=len(f13), open_play_seqs=len(open_rows),
                      fully_excluded=len(f13) - len(open_rows),
                      cut_types=dict(collections.Counter(r["cut_type"] for r in f13 if r["cut_type"])),
                      repro_check={b: dict(n=(repro[b]["n"], old[b]["n"]),
                                           shots=(repro[b]["shots"], old[b]["shots"]),
                                           xg=(repro[b]["xg_total"], old[b]["xg_total_new"]))
                                   for b in BANDS}),
    all_by_band=repro,
    open_by_band={b: f13_agg([r for r in open_rows if r["band"] == b], "open_shots", "open_dur")
                  for b in BANDS},
    open_no_beleza_by_band={b: f13_agg([r for r in open_rows if r["band"] == b and not r["beleza"]],
                                       "open_shots", "open_dur") for b in BANDS},
    late_vs_rest=dict(
        all_75plus=f13_agg([r for r in f13 if r["band"] == "75-90+分"]),
        all_before75=f13_agg([r for r in f13 if r["band"] != "75-90+分"]),
        open_75plus=f13_agg([r for r in open_rows if r["band"] == "75-90+分"], "open_shots", "open_dur"),
        open_before75=f13_agg([r for r in open_rows if r["band"] != "75-90+分"], "open_shots", "open_dur")),
    score_distribution_by_band={b: dict(collections.Counter(r["score_nojima"] for r in f13 if r["band"] == b))
                                for b in BANDS},
    open_by_score_late={sc: dict(
        before75=f13_agg([r for r in open_rows if r["score_nojima"] == sc and r["band"] != "75-90+分"],
                         "open_shots", "open_dur"),
        late75=f13_agg([r for r in open_rows if r["score_nojima"] == sc and r["band"] == "75-90+分"],
                       "open_shots", "open_dur"))
        for sc in ("リード", "同点", "ビハインド")},
    open_by_band_score={b: {sc: f13_agg([r for r in open_rows if r["band"] == b and r["score_nojima"] == sc],
                                        "open_shots", "open_dur")
                            for sc in ("リード", "同点", "ビハインド")} for b in BANDS},
    excluded_shots=dict(
        total=sum(len(r["shots"]) - len(r["open_shots"]) for r in f13),
        xg=round(sum(sum(s["xg"] for s in r["shots"]) - sum(s["xg"] for s in r["open_shots"]) for r in f13), 3),
        by_band={b: sum(len(r["shots"]) - len(r["open_shots"]) for r in f13 if r["band"] == b) for b in BANDS}),
)
(BASE / "downstream-t09-t04-f13-2026-12-11.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
brief = json.loads(json.dumps(out))
for k in ("rows", "contest_rows"):
    brief["T-09"].pop(k, None)
brief["T-04"].pop("rows", None); brief.pop("xg_diag")
print(json.dumps(brief, ensure_ascii=False, indent=1))

# ---------------------------------------------------------------- 図
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
    if pathlib.Path(p).exists():
        font_manager.fontManager.addfont(p); plt.rcParams["font.family"] = "Noto Sans CJK JP"; break
NAVY, TEAL, RUST, GREY = "#1f3557", "#1b8a7a", "#c1553b", "#8a8f98"
VIS = BASE / "unresolved-reports-2026-12-10" / "visuals"

# T-09
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
fig.suptitle("T-09 ワイドの出口へ完了した25本の下流（同一局面のその後）", fontsize=12, color=NAVY, weight="bold")
items = [("完了25本", out["T-09"]["completed25_downstream"], RUST),
         ("対照：ワイド開始の\n通常の相手局面", out["T-09"]["control_wide_start"], NAVY),
         ("競り合いを\nノジマが拾った後", out["T-09"]["contest_nojima_won"], TEAL)]
ax = axes[0]; x = range(len(items)); w = .26
for j, (key, lab) in enumerate((("reach_final_pct", "ファイナルサード到達"),
                                ("box_pct", "エリア到達（弾道除く）"), ("shot_pct", "シュート"))):
    ax.bar([i + (j - 1) * w for i in x], [d[key] or 0 for _, d, _ in items], width=w,
           label=lab, color=[NAVY, TEAL, RUST][j])
ax.set_xticks(list(x)); ax.set_xticklabels([f"{a}\n(n={d['n']})" for a, d, _ in items], fontsize=9)
ax.set_ylabel("局面の割合（%）"); ax.legend(fontsize=8.5, frameon=False); ax.set_title("どこまで進んだか", fontsize=10.5)
ax = axes[1]
ax.bar([a for a, _, _ in items], [d["xg_per"] for _, d, _ in items], color=[c for _, _, c in items])
for i, (_, d, _) in enumerate(items):
    ax.text(i, d["xg_per"] + .001, f"{d['xg_per']:.4f}\n({d['shots']}本)", ha="center", fontsize=9.5)
ax.set_ylabel("xG／局面（シュート単位帰属）"); ax.set_title("下流の重さ", fontsize=10.5)
for ax in axes: ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", alpha=.18)
fig.tight_layout(rect=[0, 0, 1, .9]); fig.savefig(VIS / "U-09-fig2.png", dpi=180); plt.close(fig)

# T-04
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
fig.suptitle("T-04 候補がいた37局面：確保と候補への直行の下流、候補の質", fontsize=12, color=NAVY, weight="bold")
gs = [("つながった", groups[0], TEAL), ("失われた", groups[1], RUST),
      ("確保", groups[2], NAVY), ("その他", groups[3], GREY)]
ax = axes[0]; x = range(len(gs)); w = .26
for j, (key, lab) in enumerate((("reach_final_pct", "ファイナルサード到達"),
                                ("box_pct", "エリア到達"), ("shot_pct", "シュート"))):
    ax.bar([i + (j - 1) * w for i in x],
           [out["T-04"]["by_group"][g][key] or 0 for _, g, _ in gs], width=w,
           label=lab, color=[NAVY, TEAL, RUST][j])
ax.set_xticks(list(x))
ax.set_xticklabels([f"{a}\n(n={out['T-04']['by_group'][g]['n']})" for a, g, _ in gs], fontsize=9.5)
ax.set_ylabel("局面の割合（%）"); ax.legend(fontsize=8.5, frameon=False); ax.set_title("奪回後の下流（小母数）", fontsize=10.5)
ax = axes[1]; q = out["T-04"]["candidate_quality_all"]
labs = ["候補の延べ", "フリー\n(相手3m以上)", "コース非遮断\n(線分2m超)", "前向き\n(45度以内)", "フリーかつ\n非遮断", "3条件\nすべて"]
vals = [q["candidates_total"], q["free"], q["course_open"], q["forward"], q["free_and_open"], q["free_open_forward"]]
ax.bar(labs, vals, color=[GREY, NAVY, NAVY, NAVY, TEAL, RUST])
for i, v in enumerate(vals): ax.text(i, v + .6, str(v), ha="center", fontsize=10)
ax.set_ylabel("候補の延べ人数（37局面、蹴った時点）"); ax.set_title("「候補がいた」の中身", fontsize=10.5)
ax.tick_params(axis="x", labelsize=8.5)
for ax in axes: ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", alpha=.18)
fig.tight_layout(rect=[0, 0, 1, .9]); fig.savefig(VIS / "U-04-fig2.png", dpi=180); plt.close(fig)

# F-13
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
fig.suptitle("F-13 セットプレーを除くと終盤の山はどうなるか（相手局面）", fontsize=12, color=NAVY, weight="bold")
short = ["0-15", "15-30", "30-45", "45-60", "60-75", "75+"]
ax = axes[0]; x = range(6); w = .38
ax.bar([i - w / 2 for i in x], [out["F-13"]["all_by_band"][b]["rate_pct"] for b in BANDS], width=w, label="除外前（960局面）", color=GREY)
ax.bar([i + w / 2 for i in x], [out["F-13"]["open_by_band"][b]["rate_pct"] for b in BANDS], width=w, label="オープンプレーのみ", color=NAVY)
for i, b in enumerate(BANDS):
    d = out["F-13"]["open_by_band"][b]
    ax.text(i + w / 2, d["rate_pct"] + .25, f"{d['shot_seqs']}/{d['n']}", ha="center", fontsize=8.5)
ax.set_xticks(list(x)); ax.set_xticklabels(short); ax.set_xlabel("局面開始の時間帯（分、90分制）")
ax.set_ylabel("被シュート局面率（%）"); ax.legend(fontsize=9, frameon=False); ax.set_title("本数", fontsize=10.5)
ax = axes[1]
scs = ["リード", "同点", "ビハインド"]; x = range(3)
ax.bar([i - w / 2 for i in x], [out["F-13"]["open_by_score_late"][s]["before75"]["rate_pct"] or 0 for s in scs],
       width=w, label="75分より前", color=GREY)
ax.bar([i + w / 2 for i in x], [out["F-13"]["open_by_score_late"][s]["late75"]["rate_pct"] or 0 for s in scs],
       width=w, label="75分以降", color=RUST)
for i, s in enumerate(scs):
    for j, k in enumerate(("before75", "late75")):
        d = out["F-13"]["open_by_score_late"][s][k]
        if d["n"]: ax.text(i + (j - .5) * w, (d["rate_pct"] or 0) + .3, f"{d['shot_seqs']}/{d['n']}", ha="center", fontsize=8.5)
ax.set_xticks(list(x)); ax.set_xticklabels([f"ノジマ{s}" for s in scs])
ax.set_ylabel("被シュート局面率（%、オープンプレーのみ）"); ax.legend(fontsize=9, frameon=False)
ax.set_title("スコア状態で分けると", fontsize=10.5)
for ax in axes: ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", alpha=.18)
fig.tight_layout(rect=[0, 0, 1, .9]); fig.savefig(VIS / "U-13-fig2.png", dpi=180); plt.close(fig)
print("figures written")

#!/usr/bin/env python3
"""fm27日中2026-12-11 第2巡集計A（ノエル）: T-12（旧U-12）／T-16（旧U-16）。

T-12: GK起点80局面（30m以上43局面シュート0回）を元の切り方で再現する。
照合の途中で、元の条件（アウェイでは playerSlot=18）がイベント側のスロット番号
（チーム内番号で、GKはホーム・アウェイとも0）と合わず、80局面がホーム6試合だけ
だったことが分かったため、旧件数の再現を残したうえで playerSlot=0 へ直した
9試合のGK起点母数を主母数とし、
T-04から移行した守り切った直後のGKの長い未完了配球8局面を (試合日, tick) で
イベント単位に照合する。一本化した台帳は
  訂正後のGK起点母数 ∪ 自陣ペナルティエリア内へ入られた254局面の奪回後15秒以内の
  最初の配球がGKのパス（種別7・8・10・11）だったもの（完了・未完了、長短を含む）
で、同一イベントは1行だけ数え、「守り切った直後／それ以外」の層を付ける。
種別24（クリア）のGK配球はT-12のパス定義の外なので台帳へ入れず件数を明記する。
受け手候補がいた37局面由来の部分層も併記する（移行8局面の直接の分母）。
未完了は「受け手の記録なし」で数え、回収はFORMAT第9節どおり蹴った後の最初の
ボールイベント（fmlens_metrics.first_ball_event）を主物差しとして併記する。
短いつなぎ先は蹴ったフレームの配置で段階別に測る:
  30m未満の味方フィールド選手 → うち最寄り相手3m以上かつコース余裕2m超
  → うち身体の向きがゴール中央へ45度以内。20m未満も感度として出す。
ポジション名（CB・SB・DM）はフレームから一意に決められないため使わない。
次3試合待ちの卒業判定は先取りしない。

T-16: ノジマ保持958局面と帯別表を再現してから、交代時刻明細
（t20-cross-conditions-f13-subs-2026-12-11.json の F-13C.subs、F-13仮説Cで作成。
両軍の交代機会の分と人数）を再利用し、局面開始が自軍／相手の交代機会から
何分後か（交代前／5分以内／5〜10分／10分超）、スコア状態、セットプレー除外
（除外区間方式）、ベレーザ除外で分ける。シーズン終わりの判定は先取りせず材料化する。
交代明細に選手IDは無いため、入った選手本人の関与は本集計では測らない。

物差しは FORMAT.md 第9節＋ fmlens_metrics.py（xGはシュート単位帰属のみ、
セットプレー除外区間方式、エリア到達は弾道を除いた到達、レーン境界9.16/20.16m）。
保持局面は long-possession-analysis の seq_indices（None 2秒超で切断）で既存と同一。
時間は90分制の分表記。記録と検証のみで、戦術設定変更の決定は含まない。
出力: daytime-t12-t16-2026-12-11.json と図2点。
"""
import collections, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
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
SUBS = json.loads((BASE / "t20-cross-conditions-f13-subs-2026-12-11.json")
                  .read_text(encoding="utf-8"))["F-13C"]["subs"]


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), 2) if xs else None


def pct(k, n):
    return round(100 * k / n, 1) if n else None


def angle_between(u, v):
    if u is None or math.hypot(*v) < 1e-9:
        return None
    c = (u[0] * v[0] + u[1] * v[1]) / math.hypot(*v)
    return round(math.degrees(math.acos(max(-1.0, min(1.0, c)))), 1)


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
        self.orient = dict(B.ORIENT)
        self.raw_by_tick = {f["tick"]: f for f in self.raw}
        self.sign = 1 if self.noj == "home" else -1
        self.seqs = {t: LP.seq_indices(self.frames, t) for t in ("home", "away")}
        self.halfW = next((f["halfW"] for f in self.raw if f.get("halfW")), None)
        # FM.first_ball_event 用の行（tick順）
        self.noj_intervals = None  # 遅延生成（events確定後）
        self.ball_rows = [dict(tick=e["tick"], period=self.frames[e["_i"]]["per"],
                               type=e["eventType"], disp=self.frames[e["_i"]]["dt"],
                               team=e["team"], _e=e) for e in self.events]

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

    def score_state(self, f):
        ng = f["hg"] if self.noj == "home" else f["ag"]
        og = f["ag"] if self.noj == "home" else f["hg"]
        return "リード" if ng > og else "ビハインド" if ng < og else "同点"

    def intervals(self):
        if self.noj_intervals is None:
            self.noj_intervals = FM.setpiece_exclusion_intervals(
                self.frames, self.noj, [e for e in self.events if e["team"] == self.noj])
        return self.noj_intervals

    def shots_between(self, team, a, b):
        return [e for e in self.events if e["team"] == team
                and e["eventType"] in FM.SHOT_TYPES and a <= e["_i"] <= b]


matches = {}
for m in B.collect_matches():
    M = Match(m); matches[m["date"]] = M
    print(m["date"], m["opponent"], "noj seqs", len(M.seqs[M.noj]), flush=True)

out = dict(
    definitions=dict(
        t12_main="ノジマ保持局面の最初のイベントがGKのパス（種別7・8・10・11）、距離は軌跡始点・終点間、30m以上／30m未満（元の切り方）",
        t12_defended="自陣ペナルティエリア内へ入られた254局面（nightly-gates-t04-t09-2026-12-10.json）の奪回後15秒以内の最初の配球がGKのパスだったもの。同一イベントの重複行は1行へ畳む",
        t12_incomplete="受け手の記録なし（receiverSlot=255）。回収の主物差しは蹴った後30秒以内の最初のボールイベントのチーム（FORMAT第9節3）",
        t12_short_outlet="蹴ったフレームでGKから30m未満（感度20m未満）の味方フィールド選手。フリー=最寄り相手3m以上、コース非遮断=線分の内側10〜90%で相手まで2m超、前向き=身体の向きがゴール中央へ45度以内",
        t16_subs="t20-cross-conditions-f13-subs-2026-12-11.json F-13C.subs の交代機会（分・人数）を再利用。局面開始分との差で交代前／5分以内／5〜10分／10分超",
        setpiece="除外区間方式（コーナー／FKから次の保持交代まで）。除外前を主再現、除外後を併記",
    ),
    xg_diag={d: {t: {k: v for k, v in x.items() if k != "delay_frames"}
                 for t, x in M.xg_diag.items()} for d, M in matches.items()})

# ============================================================ T-12
# --- 主母数80局面の再現（nightly-2d-recheck と同一手順）
main80, main_corrected = {}, {}
slot_audit = {}
for date, M in matches.items():
    gk_slot_old = 0 if M.noj == "home" else 18
    slot_audit[date] = dict(
        nojima=M.noj, old_condition_slot=gk_slot_old,
        event_player_slots=sorted({e["playerSlot"] for e in M.events if e["team"] == M.noj}),
        slot0_player_ids=sorted({e["playerId"] for e in M.events
                                 if e["team"] == M.noj and e["playerSlot"] == 0}))
    for a, b in M.seqs[M.noj]:
        fa, fb = M.frames[a], M.frames[b]
        ev = [e for e in M.events if e["team"] == M.noj and fa["tick"] <= e["tick"] <= fb["tick"]]
        if not ev:
            continue
        e0 = min(ev, key=lambda e: e["tick"])
        if e0["eventType"] not in FM.PASS_TYPES or not e0["traj"]:
            continue
        if e0["playerSlot"] == gk_slot_old:
            main80[(date, e0["tick"])] = dict(seq=(a, b))
        if e0["playerSlot"] == 0:      # イベントのスロットはチーム内番号（GK=0）
            main_corrected[(date, e0["tick"])] = dict(seq=(a, b))

# --- 守り切った直後（254局面由来）と移行8局面
box = GATES["detail"]["box_seqs"]
BASELINE_DATES = {"2029-08-26","2029-09-01","2029-09-16","2029-09-22","2029-09-26","2029-10-07","2029-10-13","2029-10-20","2029-10-24"}  # Q-147当日分: 門は既存9試合分の部分集合で再現（Q-132と同形）
assert len([s for s in box if s["date"] in BASELINE_DATES]) == 254
gk_names = {}
for s in box:
    fd = s.get("first_distribution")
    if fd and fd["actor"] in ("Uruha Iwasaki", "Momoka Ikeda"):
        gk_names[fd["actor_pid"]] = fd["actor"]
defended, defended_clear, dup_rows = {}, [], 0
for s in box:
    fd = s.get("first_distribution")
    if not fd or fd["actor_pid"] not in gk_names:
        continue
    if fd["type"] not in FM.PASS_TYPES:
        defended_clear.append(dict(date=s["date"], tick=fd["tick"], type=fd["type"],
                                   dist=fd["dist"], actor=fd["actor"]))
        continue
    k = (s["date"], fd["tick"])
    if k in defended:
        dup_rows += 1
        defended[k]["box_rows"] += 1
        defended[k]["candidate_present"] |= bool(s.get("exit_candidate"))
        continue
    defended[k] = dict(box_rows=1, candidate_present=bool(s.get("exit_candidate")),
                       sec_after_regain=s.get("first_distribution_sec_after_regain"),
                       fd=fd, box_minute=s["minute"])

c37 = [s for s in box if s.get("exit_candidate") and s.get("first_distribution")]
assert len([s for s in c37 if s["date"] in BASELINE_DATES]) == 37
migrated8 = {}
for s in c37:
    fd = s["first_distribution"]
    if fd.get("landing_within5m_candidate"):
        group = ("候補へ・つながった" if fd.get("candidate_next_touch")
                 or fd.get("to_candidate_receiver") else "候補へ・失われた")
    elif fd["type"] in FM.PASS_TYPES and fd.get("receiver_recorded"):
        group = "確保（近い味方へ完了）"
    else:
        group = "その他（候補外の未完了・クリア）"
    if fd["actor_pid"] in gk_names and not fd.get("receiver_recorded") \
            and fd["type"] in FM.PASS_TYPES:
        migrated8[(s["date"], fd["tick"])] = group
assert len([k for k in migrated8 if k[0] in BASELINE_DATES]) == 8, migrated8


def short_outlets(M, e):
    """蹴ったフレームの短いつなぎ先（段階別）。"""
    rf, players = M.players_at(e["tick"])
    if rf is None:
        return dict(measured=False)
    actor = next((p for p in players if p["pid"] == e["playerId"]), None)
    if actor is None:
        return dict(measured=False)
    opps = [p for p in players if p["team"] == M.opp and p["slot"] not in (0, 18)]
    mates = [p for p in players if p["team"] == M.noj and p["pid"] != e["playerId"]
             and p["slot"] not in (0, 18)]
    rows = []
    for p in mates:
        vx, vy = p["lx"] - actor["lx"], p["ay"] - actor["ay"]
        dist = math.hypot(vx, vy)
        nearest = min((math.hypot(p["lx"] - o["lx"], p["ay"] - o["ay"]) for o in opps),
                      default=None)
        ds = []
        for o in opps:
            t = ((o["lx"] - actor["lx"]) * vx + (o["ay"] - actor["ay"]) * vy) / dist ** 2 if dist else 0
            if 0.1 <= t <= 0.9:
                ds.append(math.hypot(o["lx"] - (actor["lx"] + t * vx),
                                     o["ay"] - (actor["ay"] + t * vy)))
        clearance = min(ds) if ds else 99.0
        facing = angle_between(M.body_vector(rf["period"], p["angle"]),
                               (0 - p["lx"], M.halfL - p["ay"]))
        rows.append(dict(pid=p["pid"], dist=round(dist, 2), ay=round(p["ay"], 2),
                         lane=FM.lane_of(p["lx"]), nearest_opp_m=round(nearest, 2) if nearest else None,
                         course_clearance_m=round(clearance, 2), facing_goal_deg=facing,
                         free=bool(nearest and nearest >= 3), course_open=clearance > 2,
                         forward=bool(facing is not None and facing <= 45)))
    d = dict(measured=True, nearest_mate_m=med([min(r["dist"] for r in rows)]) if rows else None,
             press_on_gk_m=round(min(math.hypot(actor["lx"] - o["lx"], actor["ay"] - o["ay"])
                                     for o in opps), 2) if opps else None)
    for lim in (30, 20):
        near = [r for r in rows if r["dist"] < lim]
        good = [r for r in near if r["free"] and r["course_open"]]
        d[f"within{lim}"] = dict(
            mates=len(near), any_mate=bool(near),
            free_open=len(good), any_free_open=bool(good),
            any_free_open_forward=any(r["forward"] for r in good),
            any_forward=any(r["forward"] for r in near),
            best_nearest_opp=max((r["nearest_opp_m"] or 0 for r in near), default=None))
    d["mates_within30_detail"] = [r for r in rows if r["dist"] < 30]
    return d


def t12_row(date, tick):
    M = matches[date]
    e = next(x for x in M.events if x["tick"] == tick and x["team"] == M.noj)
    i = e["_i"]; f = M.frames[i]
    (x1, y1), (x2, y2) = e["traj"][0], e["traj"][-1]
    dist = math.hypot(x2 - x1, y2 - y1)
    slx, say = M.conv(f["per"], x1, y1)
    elx, eay = M.conv(f["per"], x2, y2)
    seq = (main_corrected.get((date, tick)) or {}).get("seq") or M.seq_containing(M.noj, i)
    row = dict(
        date=date, opponent=M.m["opponent"], beleza=M.beleza, tick=tick,
        minute=round(f["dt"] / 240, 1), type=e["eventType"], flags=e["flags"],
        gk=gk_names.get(e["playerId"], str(e["playerId"])), gk_pid=e["playerId"],
        dist=round(dist, 2), long30=dist >= 30,
        receiver_recorded=e["receiverSlot"] != 255,
        start_lx=round(slx, 2), start_ay=round(say, 2), end_lx=round(elx, 2), end_ay=round(eay, 2),
        end_lane=FM.lane_of(elx), end_third=FM.third_of(eay, M.halfL),
        end_in_pitch=bool(M.halfW and abs(elx) <= M.halfW and abs(eay) <= M.halfL),
        score=M.score_state(f),
        in_main80=(date, tick) in main80,
        in_corrected_main=(date, tick) in main_corrected,
        player_slot=e["playerSlot"], home=M.noj == "home",
        defended=(date, tick) in defended,
        candidate_present=(defended.get((date, tick)) or {}).get("candidate_present"),
        migrated8=(date, tick) in migrated8,
        migrated_group=migrated8.get((date, tick)),
        sec_after_regain=(defended.get((date, tick)) or {}).get("sec_after_regain"),
        box_rows=(defended.get((date, tick)) or {}).get("box_rows"),
        short_outlet=short_outlets(M, e),
    )
    nb = FM.first_ball_event(M.ball_rows, tick, f["per"], f["dt"], within_sec=30)
    row["next_ball_team"] = (None if nb is None else
                             "ノジマ" if nb["team"] == M.noj else "相手")
    row["next_ball_sec"] = round((nb["disp"] - f["dt"]) / 4, 2) if nb else None
    row["next_ball_type"] = nb["type"] if nb else None
    if seq is None:
        row.update(seq=None, seq_status="ノジマ保持局面の外（保持表示が相手または無所属）",
                   possession_at_kick=f["poss"])
        end_i = i
    else:
        a, b = seq
        coords = [(M.frames[k]["blx"], M.frames[k]["bay"]) for k in range(i, b + 1)]
        shots = M.shots_between(M.noj, i, b)
        fs = shots[0] if shots else None
        fs_xy = M.conv(M.frames[fs["_i"]]["per"], fs["lat"], fs["lon"]) if fs else None
        arr = FM.box_arrival_excl_shot_flight(coords, (fs["_i"] - i) if fs else None,
                                             fs_xy, M.halfL)
        ev_seq = [x for x in M.events if x["team"] == M.noj
                  and M.frames[a]["tick"] <= x["tick"] <= M.frames[b]["tick"]]
        first = min(ev_seq, key=lambda x: x["tick"]) if ev_seq else None
        row.update(
            seq=[a, b], seq_status="局面内",
            seq_dur=round((M.frames[b]["dt"] - M.frames[a]["dt"]) / 4, 2),
            remain_sec=round((M.frames[b]["dt"] - f["dt"]) / 4, 2),
            sec_from_seq_start=round((f["dt"] - M.frames[a]["dt"]) / 4, 2),
            is_first_event_of_seq=bool(first and first["tick"] == tick),
            first_event_type=first["eventType"] if first else None,
            first_event_slot=first["playerSlot"] if first else None,
            events_before_in_seq=sum(x["tick"] < tick for x in ev_seq),
            reach_final=any(y > M.halfL / 3 for _, y in coords),
            box=arr["box_excl_flight"], pocket=arr["pocket_excl_flight"],
            shots=len(shots), xg=round(sum(x.get("_xg") or 0 for x in shots), 4),
            end_ay_seq=coords[-1][1], max_ay=round(max(y for _, y in coords), 2),
            setpiece_after=any(x["flags"] & (FM.CORNER_BIT | FM.FK_BIT)
                               for x in ev_seq if x["tick"] > tick))
        _sp = FM.apply_setpiece_split(a, b, M.intervals())
        _ob = _sp["open_b"]
        _osh = M.shots_between(M.noj, i, _ob) if _ob >= i else []
        row.update(open_exists=_ob >= a, open_cut_type=_sp["cut_type"],
                   open_shots=len(_osh),
                   open_xg=round(sum(x.get("_xg") or 0 for x in _osh), 4),
                   open_reach_final=any(M.frames[k]["bay"] > M.halfL / 3
                                        for k in range(i, _ob + 1)) if _ob >= i else False)
        end_i = b
    # 回避の価値の材料: 次の相手局面の開始位置と、その局面の被シュート／被xG
    nxt = next(((a, b) for a, b in M.seqs[M.opp]
                if a > end_i and M.frames[a]["per"] == f["per"]), None)
    if nxt:
        a, b = nxt
        osh = M.shots_between(M.opp, a, b)
        row.update(next_opp_seq_start_ay=M.frames[a]["bay"],
                   next_opp_seq_start_third_nojima=FM.third_of(M.frames[a]["bay"], M.halfL),
                   next_opp_shots=len(osh),
                   next_opp_xg=round(sum(x.get("_xg") or 0 for x in osh), 4),
                   next_opp_sec_after=round((M.frames[a]["dt"] - M.frames[end_i]["dt"]) / 4, 2))
    return row


ledger = [t12_row(d, t) for d, t in sorted(set(main_corrected) | set(defended))]


def t12_agg(rows):
    n = len(rows)
    if not n:
        return dict(n=0)
    with_seq = [r for r in rows if r.get("seq")]
    meas = [r for r in rows if r["short_outlet"].get("measured")]
    return dict(
        n=n, long30=sum(r["long30"] for r in rows), short30=sum(not r["long30"] for r in rows),
        dist_med=med([r["dist"] for r in rows]),
        incomplete=sum(not r["receiver_recorded"] for r in rows),
        incomplete_pct=pct(sum(not r["receiver_recorded"] for r in rows), n),
        next_ball=dict(collections.Counter(r["next_ball_team"] or "30秒内なし" for r in rows)),
        next_ball_opp_pct=pct(sum(r["next_ball_team"] == "相手" for r in rows), n),
        end_in_pitch=sum(r["end_in_pitch"] for r in rows),
        no_seq=n - len(with_seq),
        remain_sec_med=med([r.get("remain_sec") for r in with_seq]),
        seq_dur_med=med([r.get("seq_dur") for r in with_seq]),
        reach_final=sum(bool(r.get("reach_final")) for r in with_seq),
        reach_final_pct_of_seq=pct(sum(bool(r.get("reach_final")) for r in with_seq), len(with_seq)),
        box=sum(bool(r.get("box")) for r in with_seq),
        shot_seqs=sum((r.get("shots") or 0) > 0 for r in with_seq),
        shots=sum(r.get("shots") or 0 for r in with_seq),
        shot_rate_pct_of_seq=pct(sum((r.get("shots") or 0) > 0 for r in with_seq), len(with_seq)),
        xg_total=round(sum(r.get("xg") or 0 for r in with_seq), 3),
        xg_per_seq=round(sum(r.get("xg") or 0 for r in with_seq) / len(with_seq), 4) if with_seq else None,
        open_shot_seqs=sum((r.get("open_shots") or 0) > 0 for r in with_seq),
        open_shots=sum(r.get("open_shots") or 0 for r in with_seq),
        open_xg_total=round(sum(r.get("open_xg") or 0 for r in with_seq), 3),
        open_reach_final=sum(bool(r.get("open_reach_final")) for r in with_seq),
        mates30_med=med([r["short_outlet"]["within30"]["mates"] for r in meas]),
        free_open_n_med=med([r["short_outlet"]["within30"]["free_open"] for r in meas]),
        press_on_gk_med=med([r["short_outlet"].get("press_on_gk_m") for r in meas]),
        nearest_mate_med=med([r["short_outlet"].get("nearest_mate_m") for r in meas]),
        outlet30_any=sum(r["short_outlet"]["within30"]["any_mate"] for r in meas),
        outlet30_free_open=sum(r["short_outlet"]["within30"]["any_free_open"] for r in meas),
        outlet30_free_open_forward=sum(r["short_outlet"]["within30"]["any_free_open_forward"] for r in meas),
        outlet20_any=sum(r["short_outlet"]["within20"]["any_mate"] for r in meas),
        outlet20_free_open=sum(r["short_outlet"]["within20"]["any_free_open"] for r in meas),
        outlet_measured=len(meas),
        next_opp_start_ay_med=med([r.get("next_opp_seq_start_ay") for r in rows]),
        next_opp_shots=sum(r.get("next_opp_shots") or 0 for r in rows),
        next_opp_xg_total=round(sum(r.get("next_opp_xg") or 0 for r in rows), 3),
        next_opp_xg_per=round(sum(r.get("next_opp_xg") or 0 for r in rows) / n, 4),
        types=dict(collections.Counter(str(r["type"]) for r in rows)),
        gk=dict(collections.Counter(r["gk"] for r in rows)),
        scores=dict(collections.Counter(r["score"] for r in rows)),
    )


def strata(rows):
    return dict(
        all=t12_agg(rows),
        long30=t12_agg([r for r in rows if r["long30"]]),
        short30=t12_agg([r for r in rows if not r["long30"]]),
        long_incomplete=t12_agg([r for r in rows if r["long30"] and not r["receiver_recorded"]]),
        long_completed=t12_agg([r for r in rows if r["long30"] and r["receiver_recorded"]]),
        long_no_beleza=t12_agg([r for r in rows if r["long30"] and not r["beleza"]]),
        short_no_beleza=t12_agg([r for r in rows if not r["long30"] and not r["beleza"]]),
    )


main_rows = [r for r in ledger if r["in_main80"]]
corr_rows = [r for r in ledger if r["in_corrected_main"]]
def_rows = [r for r in ledger if r["defended"]]
other_rows = [r for r in ledger if not r["defended"]]
cand_rows = [r for r in def_rows if r["candidate_present"]]
mig_rows = [r for r in ledger if r["migrated8"]]
old12 = RECHECK["T-12_gk_start"]
out["T-12（旧U-12）"] = dict(
    reproduction=dict(
        main80=len(main_rows),
        long30=t12_agg([r for r in main_rows if r["long30"]]),
        short30=t12_agg([r for r in main_rows if not r["long30"]]),
        expected_from_recheck=dict(
            long_n=old12["long30m"]["n"], long_shots=old12["long30m"]["shots"],
            long_arrive_ft=old12["long30m"]["arrive_ft_n"], long_dur_med=old12["long30m"]["dur_med"],
            short_n=old12["short30m"]["n"], short_shots=old12["short30m"]["shots"],
            short_arrive_ft=old12["short30m"]["arrive_ft_n"], short_dur_med=old12["short30m"]["dur_med"],
            short_xg=old12["short30m"]["xg_total_new"]),
        note="到達は本集計では配球フレームから局面終了まで、旧集計は局面全体。GK配球が局面の最初のイベントのため差が出れば局面開始直後のボール位置の分"),
    reconciliation=dict(
        box254=len(box), candidate37=len(c37),
        defended_gk_pass_events=len(defended), duplicate_box_rows_folded=dup_rows,
        defended_gk_clear_excluded=defended_clear,
        migrated8=len(mig_rows),
        migrated8_in_main80=sum(r["in_main80"] for r in mig_rows),
        migrated8_in_corrected_main=sum(r["in_corrected_main"] for r in mig_rows),
        slot_audit=slot_audit,
        old80_by_date=dict(collections.Counter(r["date"] for r in main_rows)),
        corrected_main=len(corr_rows),
        corrected_by_date=dict(collections.Counter(r["date"] for r in corr_rows)),
        corrected_added_away=len([r for r in corr_rows if not r["in_main80"]]),
        migrated8_rows=[{k: r.get(k) for k in (
            "date", "minute", "tick", "gk", "type", "dist", "migrated_group", "in_main80",
            "in_corrected_main", "home", "player_slot",
            "seq_status", "is_first_event_of_seq", "events_before_in_seq", "first_event_type",
            "first_event_slot", "sec_from_seq_start", "next_ball_team", "remain_sec",
            "reach_final", "shots")} for r in mig_rows],
        defended_in_main80=sum(r["in_main80"] for r in def_rows),
        defended_not_in_main80=sum(not r["in_main80"] for r in def_rows),
        defended_in_corrected_main=sum(r["in_corrected_main"] for r in def_rows),
        defended_not_in_corrected_main=sum(not r["in_corrected_main"] for r in def_rows),
        not_in_corrected_main_reasons=dict(collections.Counter(
            ("ノジマ保持局面の外" if not r.get("seq") else
             "局面の最初のイベントではない" if not r.get("is_first_event_of_seq") else
             "その他（要確認）") for r in def_rows if not r["in_corrected_main"])),
        main80_not_defended=sum(not r["defended"] for r in main_rows),
        unified_ledger=len(ledger),
        unified_by_stratum=dict(守り切った直後=len(def_rows), それ以外=len(other_rows)),
        candidate_present_defended=len(cand_rows)),
    unified=dict(all=strata(ledger), 守り切った直後=strata(def_rows),
                 それ以外=strata(other_rows)),
    corrected_main=dict(all=strata(corr_rows),
                        守り切った直後=strata([r for r in corr_rows if r["defended"]]),
                        それ以外=strata([r for r in corr_rows if not r["defended"]]),
                        added_away=strata([r for r in corr_rows if not r["in_main80"]]),
                        by_match={d: t12_agg([r for r in corr_rows if r["date"] == d])
                                  for d in matches}),
    within_main80=dict(守り切った直後=strata([r for r in main_rows if r["defended"]]),
                       それ以外=strata([r for r in main_rows if not r["defended"]])),
    start_position_note=dict(
        fixed_deep_start=t12_agg([r for r in ledger if r["start_ay"] <= -47]),
        fixed_deep_rows=[{k: r.get(k) for k in ("date", "minute", "tick", "flags", "dist",
                                                "start_lx", "start_ay", "defended",
                                                "sec_from_seq_start", "receiver_recorded",
                                                "shots", "reach_final")}
                         for r in ledger if r["start_ay"] <= -47],
        note="自陣ゴール前 ay<=-47m の定位置からの配球。フラグから再開の種類は同定できないため名前で呼ばない"),
    candidate_present_layer=strata(cand_rows),
    defended_long_by_outlet=dict(
        free_open_outlet_present=t12_agg(
            [r for r in def_rows if r["long30"]
             and r["short_outlet"].get("within30", {}).get("any_free_open")]),
        free_open_outlet_absent=t12_agg(
            [r for r in def_rows if r["long30"]
             and not r["short_outlet"].get("within30", {}).get("any_free_open")]),
        migrated8=t12_agg(mig_rows)),
    distance_bands={
        layer: {b: t12_agg([r for r in rows if lo <= r["dist"] < hi])
                for b, lo, hi in (("30m未満", 0, 30), ("30〜40m", 30, 40),
                                  ("40〜50m", 40, 50), ("50m以上", 50, 999))}
        for layer, rows in (("全体", ledger), ("守り切った直後", def_rows),
                            ("それ以外", other_rows))},
    no_short_outlet=t12_agg([r for r in ledger
                             if not r["short_outlet"].get("within30", {}).get("any_mate")]),
    rows=ledger,
)

# ============================================================ T-16
BANDS = ["0-15分", "15-30分", "30-45分", "45-60分", "60-75分", "75-90+分"]


def band(minute):
    for lo, hi in [(0, 15), (15, 30), (30, 45), (45, 60), (60, 75), (75, 200)]:
        if lo <= minute < hi:
            return f"{lo}-{hi if hi < 200 else '90+'}分"


def since_class(v):
    if v is None:
        return "交代前"
    return "交代から5分以内" if v <= 5 else "5〜10分" if v <= 10 else "10分超"


SINCE = ["交代前", "交代から5分以内", "5〜10分", "10分超"]
t16 = []
for date, M in matches.items():
    intervals = FM.setpiece_exclusion_intervals(
        M.frames, M.noj, [e for e in M.events if e["team"] == M.noj])
    own_w = SUBS[date]["nojima_windows"]; opp_w = SUBS[date]["opp_windows"]
    for a, b in M.seqs[M.noj]:
        fa = M.frames[a]
        minute = round(fa["dt"] / 240, 1)
        split = FM.apply_setpiece_split(a, b, intervals)
        ob = split["open_b"]

        def since(windows):
            past = [w for w in windows if w["minute"] <= minute + 0.05]
            return (round(minute - past[-1]["minute"], 1) if past else None,
                    sum(w["n"] for w in past), len(past),
                    past[-1]["minute"] if past else None)
        so, no_, wo, lo = since(own_w)
        sp, np_, wp, lp = since(opp_w)

        def shot_rows(x, y):
            rows = []
            for e in M.shots_between(M.noj, x, y):
                lx, ay = M.conv(M.frames[e["_i"]]["per"], e["lat"], e["lon"])
                rows.append(dict(xg=e.get("_xg") or 0, minute=round(M.frames[e["_i"]]["dt"] / 240, 1),
                                 in_box=FM.in_box(lx, ay, M.halfL), lane=FM.lane_of(lx),
                                 goal=e["eventType"] == 1,
                                 setpiece_flag=bool(e["flags"] & (FM.CORNER_BIT | FM.FK_BIT))))
            return rows
        t16.append(dict(
            date=date, opponent=M.m["opponent"], beleza=M.beleza, minute=minute,
            band=band(minute), score=M.score_state(fa),
            dur=round((M.frames[b]["dt"] - fa["dt"]) / 4, 2),
            start_ay=fa["bay"], start_third=FM.third_of(fa["bay"], M.halfL),
            reach_final=any(M.frames[k]["bay"] > M.halfL / 3 for k in range(a, b + 1)),
            shots=shot_rows(a, b),
            open_exists=ob >= a, cut_type=split["cut_type"], cut_kind=split["kind"],
            open_dur=round((M.frames[ob]["dt"] - fa["dt"]) / 4, 2) if ob >= a else None,
            open_shots=shot_rows(a, ob) if ob >= a else [],
            open_reach_final=any(M.frames[k]["bay"] > M.halfL / 3
                                 for k in range(a, ob + 1)) if ob >= a else None,
            since_own_sub=so, own_subs_made=no_, own_sub_windows=wo, last_own_sub=lo,
            since_opp_sub=sp, opp_subs_made=np_, opp_sub_windows=wp, last_opp_sub=lp,
            own_since_class=since_class(so), opp_since_class=since_class(sp)))


def t16_agg(rows, key="shots", dur_key="dur"):
    n = len(rows); sh = [s for r in rows for s in r[key]]
    if not n:
        return dict(n=0)
    return dict(n=n, shot_seqs=sum(bool(r[key]) for r in rows),
                rate_pct=pct(sum(bool(r[key]) for r in rows), n), shots=len(sh),
                goals=sum(s["goal"] for s in sh),
                xg_total=round(sum(s["xg"] for s in sh), 3),
                xg_per=round(sum(s["xg"] for s in sh) / n, 4),
                xg_per_shot=round(sum(s["xg"] for s in sh) / len(sh), 4) if sh else None,
                dur_med=med([r[dur_key] for r in rows]),
                start_ay_med=med([r["start_ay"] for r in rows]),
                reach_final_pct=pct(sum(bool(r["reach_final" if key == "shots"
                                              else "open_reach_final"]) for r in rows), n),
                in_box_shots=sum(s["in_box"] for s in sh),
                own_subs_made_med=med([r["own_subs_made"] for r in rows]),
                opp_subs_made_med=med([r["opp_subs_made"] for r in rows]))


def table(rows, keyfn, order, shot_key="shots", dur_key="dur"):
    return {k: t16_agg([r for r in rows if keyfn(r) == k], shot_key, dur_key)
            for k in order if any(keyfn(r) == k for r in rows)}


open16 = [r for r in t16 if r["open_exists"]]
late = [r for r in t16 if r["band"] == "75-90+分"]
late_open = [r for r in open16 if r["band"] == "75-90+分"]
after45 = [r for r in t16 if r["minute"] >= 45]
after45_open = [r for r in open16 if r["minute"] >= 45]


def sub_block(rows, shot_key="shots", dur_key="dur"):
    return dict(
        own=table(rows, lambda r: r["own_since_class"], SINCE, shot_key, dur_key),
        opp=table(rows, lambda r: r["opp_since_class"], SINCE, shot_key, dur_key),
        own_within5=t16_agg([r for r in rows if r["since_own_sub"] is not None
                             and r["since_own_sub"] <= 5], shot_key, dur_key),
        own_within10=t16_agg([r for r in rows if r["since_own_sub"] is not None
                              and r["since_own_sub"] <= 10], shot_key, dur_key),
        own_over10_or_before=t16_agg([r for r in rows if r["since_own_sub"] is None
                                      or r["since_own_sub"] > 10], shot_key, dur_key),
        cross_10min={
            f"自軍{ '10分以内' if o else 'それ以外'}×相手{'10分以内' if p else 'それ以外'}":
            t16_agg([r for r in rows
                     if (r["since_own_sub"] is not None and r["since_own_sub"] <= 10) == o
                     and (r["since_opp_sub"] is not None and r["since_opp_sub"] <= 10) == p],
                    shot_key, dur_key)
            for o in (True, False) for p in (True, False)})


old16 = RECHECK["T-16_noj_by_band"]
out["T-16（旧U-16）"] = dict(
    reproduction=dict(
        n=len(t16),
        by_band={b: t16_agg([r for r in t16 if r["band"] == b]) for b in BANDS},
        expected={b: dict(n=old16["all"][b]["n"], shot_seqs=old16["all"][b]["shot_seqs"],
                          shots=old16["all"][b]["shots"], xg=old16["all"][b]["xg_total_new"],
                          dur_med=old16["all"][b]["dur_med"]) for b in BANDS},
        no_beleza_by_band={b: t16_agg([r for r in t16 if r["band"] == b and not r["beleza"]])
                           for b in BANDS}),
    sub_windows={d: dict(nojima=SUBS[d]["nojima_windows"], opp=SUBS[d]["opp_windows"],
                         nojima_total=SUBS[d]["nojima_subs_total"],
                         opp_total=SUBS[d]["opp_subs_total"]) for d in SUBS},
    setpiece_excluded=dict(
        open_seqs=len(open16), fully_excluded=len(t16) - len(open16),
        cut_types=dict(collections.Counter(r["cut_type"] for r in t16 if r["cut_type"])),
        by_band={b: t16_agg([r for r in open16 if r["band"] == b], "open_shots", "open_dur")
                 for b in BANDS},
        no_beleza_by_band={b: t16_agg([r for r in open16 if r["band"] == b and not r["beleza"]],
                                      "open_shots", "open_dur") for b in BANDS},
        excluded_shots_by_band={b: dict(
            shots=sum(len(r["shots"]) - len(r["open_shots"]) for r in t16 if r["band"] == b),
            xg=round(sum(sum(s["xg"] for s in r["shots"]) - sum(s["xg"] for s in r["open_shots"])
                         for r in t16 if r["band"] == b), 3)) for b in BANDS}),
    late75=dict(
        all=t16_agg(late), open=t16_agg(late_open, "open_shots", "open_dur"),
        no_beleza=t16_agg([r for r in late if not r["beleza"]]),
        open_no_beleza=t16_agg([r for r in late_open if not r["beleza"]], "open_shots", "open_dur"),
        subs=sub_block(late), subs_open=sub_block(late_open, "open_shots", "open_dur"),
        subs_no_beleza=sub_block([r for r in late if not r["beleza"]]),
        by_score=table(late, lambda r: r["score"], ["リード", "同点", "ビハインド"]),
        by_score_open=table(late_open, lambda r: r["score"], ["リード", "同点", "ビハインド"],
                            "open_shots", "open_dur"),
        by_score_no_beleza=table([r for r in late if not r["beleza"]], lambda r: r["score"],
                                 ["リード", "同点", "ビハインド"]),
        by_match={d: t16_agg([r for r in late if r["date"] == d]) for d in matches},
        shot_seqs_detail=[{k: r[k] for k in ("date", "minute", "score", "since_own_sub",
                                             "since_opp_sub", "own_subs_made", "opp_subs_made",
                                             "start_third", "open_exists")}
                          | dict(shots=len(r["shots"]),
                                 xg=round(sum(s["xg"] for s in r["shots"]), 3),
                                 open_shots=len(r["open_shots"]))
                          for r in late if r["shots"]]),
    after45=dict(subs=sub_block(after45),
                 subs_open=sub_block(after45_open, "open_shots", "open_dur"),
                 subs_no_beleza=sub_block([r for r in after45 if not r["beleza"]]),
                 by_band_own_since={b: table([r for r in t16 if r["band"] == b],
                                             lambda r: r["own_since_class"], SINCE)
                                    for b in BANDS[3:]},
                 by_score_band={b: table([r for r in t16 if r["band"] == b],
                                         lambda r: r["score"],
                                         ["リード", "同点", "ビハインド"]) for b in BANDS},
                 score_distribution={b: dict(collections.Counter(
                     r["score"] for r in t16 if r["band"] == b)) for b in BANDS}),
    before75=dict(all=t16_agg([r for r in t16 if r["band"] != "75-90+分"]),
                  open=t16_agg([r for r in open16 if r["band"] != "75-90+分"],
                               "open_shots", "open_dur")),
    rows=t16,
)

(BASE / "daytime-t12-t16-2026-12-11.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
brief = json.loads(json.dumps(out))
brief["T-12（旧U-12）"].pop("rows"); brief["T-16（旧U-16）"].pop("rows")
brief.pop("xg_diag"); brief["T-16（旧U-16）"].pop("sub_windows")
print(json.dumps(brief, ensure_ascii=False, indent=1))

# ---------------------------------------------------------------- 図
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
    if pathlib.Path(p).exists():
        font_manager.fontManager.addfont(p)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=p).get_name()
        break
NAVY, TEAL, ORANGE, GREY = "#14335c", "#0e7c7b", "#e07a2f", "#8a94a6"
plt.rcParams.update({"axes.edgecolor": GREY, "axes.labelcolor": NAVY, "text.color": NAVY,
                     "xtick.color": NAVY, "ytick.color": NAVY})

# 図1 T-12: 一本化台帳の層×長短（未完了率・シュート率）と短いつなぎ先
U = out["T-12（旧U-12）"]["unified"]
fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4))
fig.suptitle("T-12（旧U-12）GKの最初の配球：一本化した台帳の層と長短", fontsize=12.5,
             color=NAVY, weight="bold")
cats = [("守り切った直後\n30m以上", U["守り切った直後"]["long30"]),
        ("守り切った直後\n30m未満", U["守り切った直後"]["short30"]),
        ("それ以外\n30m以上", U["それ以外"]["long30"]),
        ("それ以外\n30m未満", U["それ以外"]["short30"])]
ax = axes[0]; x = range(len(cats)); w = 0.36
ax.bar([i - w / 2 for i in x], [c[1].get("incomplete_pct") or 0 for c in cats], width=w,
       color=ORANGE, label="未完了（受け手の記録なし）")
ax.bar([i + w / 2 for i in x], [c[1].get("shot_rate_pct_of_seq") or 0 for c in cats], width=w,
       color=TEAL, label="同一局面のシュート")
for i, (_, c) in enumerate(cats):
    ax.text(i - w / 2, (c.get("incomplete_pct") or 0) + 2,
            f"{c.get('incomplete')}/{c['n']}", ha="center", fontsize=9)
    ax.text(i + w / 2, (c.get("shot_rate_pct_of_seq") or 0) + 2,
            f"{c.get('shot_seqs')}/{c['n'] - c.get('no_seq', 0)}", ha="center", fontsize=9)
ax.set_xticks(list(x)); ax.set_xticklabels([f"{a}\n(n={c['n']})" for a, c in cats], fontsize=9)
ax.set_ylabel("%"); ax.set_ylim(0, 112); ax.legend(fontsize=8.5, frameon=False)
ax.set_title("未完了率とシュート率（分母は各層の配球）", fontsize=10.5)
ax = axes[1]
dl = U["守り切った直後"]["long30"]; di = U["守り切った直後"]["long_incomplete"]
dc = U["守り切った直後"]["long_completed"]; mg = out["T-12（旧U-12）"]["defended_long_by_outlet"]["migrated8"]
groups = [("30m以上\n全体", dl), ("30m以上\n未完了", di), ("30m以上\n完了", dc), ("移行8局面", mg)]
labels = [("30m未満に味方", "outlet30_any", GREY),
          ("フリー＋コース非遮断", "outlet30_free_open", TEAL),
          ("＋前向き", "outlet30_free_open_forward", NAVY)]
w = 0.26
for j, (lab, key, col) in enumerate(labels):
    vals = [pct(c.get(key, 0), c["n"]) or 0 for _, c in groups]
    ax.bar([i + (j - 1) * w for i in range(len(groups))], vals, width=w, color=col, label=lab)
    for i, (_, c) in enumerate(groups):
        ax.text(i + (j - 1) * w, vals[i] + 2, f"{c.get(key, 0)}/{c['n']}",
                ha="center", fontsize=8.5)
ax.set_xticks(range(len(groups)))
ax.set_xticklabels([f"{a}\n(n={c['n']})" for a, c in groups], fontsize=9)
ax.set_ylabel("%"); ax.set_ylim(0, 132); ax.legend(fontsize=8.5, frameon=False, loc="upper center", ncol=1)
ax.set_title("守り切った直後に長く蹴った時点の短いつなぎ先", fontsize=10.5)
fig.tight_layout(rect=(0, 0, 1, 0.92))
fig.savefig(BASE / "daytime-t12-t16-2026-12-11-fig1.png", dpi=180)
plt.close(fig)

# 図2 T-16: 帯別（除外前後）と75分以降の交代・スコア
T = out["T-16（旧U-16）"]
fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4))
fig.suptitle("T-16（旧U-16）ノジマ局面の時間帯：セットプレー除外と75分以降の内訳",
             fontsize=12.5, color=NAVY, weight="bold")
ax = axes[0]; x = range(len(BANDS)); w = 0.36
allb = [T["reproduction"]["by_band"][b] for b in BANDS]
opb = [T["setpiece_excluded"]["by_band"][b] for b in BANDS]
ax.bar([i - w / 2 for i in x], [c["rate_pct"] for c in allb], width=w, color=NAVY, label="除外前")
ax.bar([i + w / 2 for i in x], [c["rate_pct"] for c in opb], width=w, color=TEAL,
       label="セットプレー除外後")
for i, (c, o) in enumerate(zip(allb, opb)):
    ax.text(i - w / 2, c["rate_pct"] + .3, f"{c['shot_seqs']}/{c['n']}", ha="center", fontsize=7.5)
    ax.text(i + w / 2, o["rate_pct"] + .3, f"{o['shot_seqs']}/{o['n']}", ha="center", fontsize=7.5)
ax.set_xticks(list(x)); ax.set_xticklabels(BANDS, fontsize=9)
ax.set_ylabel("シュートのあった局面の割合（%）"); ax.legend(fontsize=8.5, frameon=False)
ax.set_title("時間帯別シュート率", fontsize=10.5)
ax = axes[1]
own = T["late75"]["subs_open"]["own"]; score = T["late75"]["by_score_open"]
cats2 = [(f"自軍交代\n{k}", own[k]) for k in SINCE if k in own] + \
        [(f"スコア\n{k}", score[k]) for k in ("リード", "同点", "ビハインド") if k in score]
cols = [TEAL] * sum(k in own for k in SINCE) + [ORANGE] * 3
ax.bar(range(len(cats2)), [c["rate_pct"] or 0 for _, c in cats2],
       color=cols[:len(cats2)], width=.62)
for i, (_, c) in enumerate(cats2):
    ax.text(i, (c["rate_pct"] or 0) + .4, f"{c['shot_seqs']}/{c['n']}\nxG/局面{c['xg_per']}",
            ha="center", fontsize=7.5)
ax.set_xticks(range(len(cats2))); ax.set_xticklabels([a for a, _ in cats2], fontsize=8)
ax.set_ylabel("シュートのあった局面の割合（%）")
ax.set_ylim(0, max((c["rate_pct"] or 0) for _, c in cats2) * 1.35 + 2)
ax.set_title("75分以降：自軍交代からの時間とスコア（セットプレー除外後）", fontsize=10.5)
fig.tight_layout(rect=(0, 0, 1, 0.92))
fig.savefig(BASE / "daytime-t12-t16-2026-12-11-fig2.png", dpi=180)
print("figures done")

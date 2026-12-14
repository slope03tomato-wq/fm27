#!/usr/bin/env python3
"""承認済み測定2件（2026-12-11。決定C維持、戦術設定変更の試行なし）。

1) T-20 仮説D「クロスの問題は通る割合で、通る条件は特定できる」。
   分母は仮説Dの測定方法どおり、クロスで進入した103局面にエリアへ
   届かなかったクロスも足した全クロス（ノジマ、オープンプレー、
   種別12/13/15/16）。指標は条件別の受け手記録あり割合（＝通った）。
   クロスはゲーム側イベント種別で供給位置条件がなくポケットからの
   折り返しが混ざるため、蹴ったレーン・深さ・エリア内かどうかで
   分けて数える（FORMAT.md 第9節6）。受け手の向き・速度は、通らな
   かったクロスには受け手がいないため、蹴った時点の候補（エリア内の
   味方、着地点に最も近い味方）で測る。着地点への近さは結果に近い量
   なので、選べる側の条件（蹴った場所・人数・ライン・時間・弾道）と
   分けて出す。103局面の同定は既存明細 t20-box-entry-method-2026-12-10.json
   の日付・種別・出し手・蹴った座標で照合し、再現を確認する。
2) F-13（旧U-13）仮説C「交代と疲労の時計」。分母は既存の相手保持
   960局面のセットプレー除外942局面（downstream-t09-t04-f13 と同一の
   切り方で再現確認）。交代時刻は fmlens の選手IDの初出場から特定する
   （先発は試合開始時の11人。以後に初めてピッチへ現れたID＝交代で
   入った選手。ハーフタイム交代は後半開始時刻）。相手の戦術変更は
   直接データがないため、相手保持フレームの平均位置（重心・最終ライン・
   前線・幅・ファイナルサード人数、ボール位置との差）で代理し、限界を
   明示する。スコア・得点時刻との接続も同じ分母で見る。

物差しは FORMAT.md 第9節＋ fmlens_metrics.py（xGはシュート単位帰属のみ、
種別24の完了tickを着地に使わない＝着地は FM.landing_frame、弾道の高さは
蹴った次フレームから着地まで、セットプレー除外区間方式）。
p値はFisher正確検定の目安で、条件を多く測っているため多重性に注意。
出力: t20-cross-conditions-f13-subs-2026-12-11.json
"""
import collections, json, math, pathlib, statistics as st, sys, types
from math import comb

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))

# ---- speed保持パーサー（t20-box-entry-method と同じメモリ上置換。元ファイル不変）
_parser_path = BASE / "data/2029-30/angle-ledger/build_cross_ledger.py"
_src = _parser_path.read_text(encoding="utf-8")
_patches = [
    ("x = r.i16() / 100; y = r.i16() / 100; r.varuint(); ang = r.varuint()",
     "x = r.i16() / 100; y = r.i16() / 100; spd = r.varuint(); ang = r.varuint()"),
    ("p = [slot, pid, team, x, False, y, ang]",
     "p = [slot, pid, team, x, False, y, ang, spd]"),
    ("                pf = r.byte()\n                if pf & 4: r.varint()",
     "                pf = r.byte()\n"
     "                spd = prior[7] if len(prior) > 7 else 0\n"
     "                if pf & 4: spd = spd + r.varint()"),
    ("                if len(p) > 6: p[6] = ang\n                else: p.append(ang)",
     "                if len(p) > 6: p[6] = ang\n                else: p.append(ang)\n"
     "                if len(p) > 7: p[7] = spd\n                else: p.append(spd)"),
]
for _old, _new in _patches:
    assert _src.count(_old) == 1, f"parser patch target not unique: {_old[:60]}"
    _src = _src.replace(_old, _new)
B = types.ModuleType("build_cross_ledger")
B.__file__ = str(_parser_path)
sys.modules["build_cross_ledger"] = B
exec(compile(_src, str(_parser_path), "exec"), B.__dict__)

import fmlens_metrics as FM  # noqa: E402
import importlib.util as _ilu  # noqa: E402
_spec = _ilu.spec_from_file_location("LP", BASE / "long-possession-analysis.py")
LP = _ilu.module_from_spec(_spec); _spec.loader.exec_module(LP)
assert LP.B is B, "speed parser was not the one imported"

_cache = {}
_orig = B.parse
B.parse = lambda p: _cache.setdefault(p, _orig(p))


def med(xs, nd=2):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), nd) if xs else None


def mean(xs, nd=2):
    xs = [x for x in xs if x is not None]
    return round(st.mean(xs), nd) if xs else None


def pct(k, n):
    return round(100 * k / n, 1) if n else None


def fisher(a, b, c, d):
    """2x2 [[a,b],[c,d]] 両側Fisher正確検定（目安）。"""
    n = a + b + c + d
    if n == 0 or a + b == 0 or c + d == 0 or a + c == 0 or b + d == 0:
        return None
    r1, c1 = a + b, a + c
    def p_of(x):
        return comb(c1, x) * comb(n - c1, r1 - x) / comb(n, r1)
    lo, hi = max(0, r1 - (n - c1)), min(r1, c1)
    p0 = p_of(a)
    return round(sum(p_of(x) for x in range(lo, hi + 1) if p_of(x) <= p0 * (1 + 1e-9)), 4)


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
        # FM.landing_frame / max_height（B系前提）への別名
        for f in self.frames:
            rf = self.raw_by_tick.get(f["tick"])
            f["period"], f["displayTick"] = f["per"], f["dt"]
            f["ballZ"] = rf["ballZ"] if rf else 0
            f["_ball"] = (f["blx"], f["bay"])
        self.subs = self._detect_subs()
        self.goals = self._detect_goals()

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
                            angle=p[6] if len(p) > 6 else 361,
                            speed_ms=round(p[7] / 100, 2) if len(p) > 7 else None))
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
        return ("リード" if ng > og else "ビハインド" if ng < og else "同点"), ng, og

    def _detect_subs(self):
        """選手IDの初出場から交代を特定。先発=最初に11人揃ったフレームのID。"""
        out = {}
        for team in ("home", "away"):
            starters, seen, entries, last_seen = None, set(), [], {}
            for f in self.raw:
                pids = {p[1] for p in f["players"] if p[4] and p[2] == team}
                if starters is None:
                    if len(pids) >= 11:
                        starters, seen = set(pids), set(pids)
                    continue
                for pid in pids - seen:
                    entries.append(dict(pid=pid, minute=round(f["displayTick"] / 240, 1),
                                        period=f["period"], tick=f["tick"]))
                    seen.add(pid)
                for pid in pids:
                    last_seen[pid] = round(f["displayTick"] / 240, 1)
            # 同時刻（±0.6分）の投入を1回の交代機会にまとめる
            windows = []
            for e in sorted(entries, key=lambda x: x["minute"]):
                if windows and e["minute"] - windows[-1]["minute"] <= 0.6:
                    windows[-1]["pids"].append(e["pid"])
                else:
                    windows.append(dict(minute=e["minute"], period=e["period"],
                                        tick=e["tick"], pids=[e["pid"]]))
            for w in windows:
                f = self.frames[self.by_tick[w["tick"]]] if w["tick"] in self.by_tick else None
                w["score_nojima"] = self.score_state(f)[0] if f else None
                w["n"] = len(w["pids"])
            out[team] = dict(starters=sorted(starters or []), entries=entries,
                             windows=windows,
                             sub_pids=sorted(e["pid"] for e in entries),
                             last_seen={str(k): v for k, v in last_seen.items()})
        return out

    def _detect_goals(self):
        out, prev = [], (0, 0)
        for f in self.frames:
            cur = (f["hg"], f["ag"])
            if cur != prev:
                who = "home" if cur[0] > prev[0] else "away"
                out.append(dict(minute=round(f["dt"] / 240, 1),
                                team="ノジマ" if who == self.noj else "相手",
                                score=f"{cur[0]}-{cur[1]}"))
                prev = cur
        return out


matches = {}
for m in B.collect_matches():
    M = Match(m); matches[m["date"]] = M
    print(m["date"], m["opponent"], "noj subs",
          [(w["minute"], w["n"]) for w in M.subs[M.noj]["windows"]],
          "opp subs", [(w["minute"], w["n"]) for w in M.subs[M.opp]["windows"]],
          "goals", M.goals, flush=True)

out = dict(xg_diag={d: {t: {k: v for k, v in x.items() if k != "delay_frames"}
                        for t, x in M.xg_diag.items()} for d, M in matches.items()})

# ============================================================ 1) T-20 仮説D
crosses = []
for date, M in matches.items():
    F, halfL = M.frames, M.halfL
    gk_own = 0 if M.noj == "home" else 18
    gk_opp = 18 if M.noj == "home" else 0
    intervals = FM.setpiece_exclusion_intervals(
        F, M.noj, [e for e in M.events if e["team"] == M.noj])
    for e in M.events:
        if e["team"] != M.noj or e["eventType"] not in FM.CROSS_TYPES:
            continue
        i = e["_i"]
        if e["flags"] & (FM.CORNER_BIT | FM.FK_BIT):
            continue
        if any(lo <= i <= hi for lo, hi, _, _ in intervals):
            continue   # セットプレー除外区間（こぼれ球の継続も含む）
        f = F[i]
        klx, kay = M.conv(f["per"], e["lat"], e["lon"])
        if e.get("traj"):
            elx, eay = M.conv(f["per"], e["traj"][-1][0], e["traj"][-1][1])
        else:
            elx, eay = klx, kay
        r = dict(frame_idx=i, type=e["eventType"], comp=e["completionTick"],
                 tick=e["tick"], elx=elx, eay=eay)
        land_i, land_d, land_how = FM.landing_frame(F, r, M.by_tick)
        height = FM.max_height(F, r, land_i)
        rf, plist = M.players_at(f["tick"])
        own = [p for p in plist if p["team"] == M.noj and p["slot"] != gk_own]
        opp = [p for p in plist if p["team"] == M.opp and p["slot"] != gk_opp]
        kicker = next((p for p in own if p["pid"] == e["playerId"]), None)
        cand = [p for p in own if p["pid"] != e["playerId"]]
        own_box = [p for p in cand if FM.in_box(p["lx"], p["ay"], halfL)]
        opp_box = [p for p in opp if FM.in_box(p["lx"], p["ay"], halfL)]

        def facing(p):
            return angle_between(M.body_vector(f["per"], p["angle"]),
                                 (0 - p["lx"], halfL - p["ay"]))
        for p in cand + opp:
            p["_facing"] = facing(p)
        near_own = min(cand, key=lambda p: math.hypot(p["lx"] - elx, p["ay"] - eay), default=None)
        near_opp = min(opp, key=lambda p: math.hypot(p["lx"] - elx, p["ay"] - eay), default=None)
        d_own = round(math.hypot(near_own["lx"] - elx, near_own["ay"] - eay), 2) if near_own else None
        d_opp = round(math.hypot(near_opp["lx"] - elx, near_opp["ay"] - eay), 2) if near_opp else None
        # 着地瞬間の近さ（結果に近い機械的な量）
        _, lplist = M.players_at(F[land_i]["tick"])
        lown = [p for p in lplist if p["team"] == M.noj and p["slot"] != gk_own
                and p["pid"] != e["playerId"]]
        lopp = [p for p in lplist if p["team"] == M.opp and p["slot"] != gk_opp]
        ld_own = round(min((math.hypot(p["lx"] - elx, p["ay"] - eay) for p in lown), default=99), 2)
        ld_opp = round(min((math.hypot(p["lx"] - elx, p["ay"] - eay) for p in lopp), default=99), 2)
        days = sorted((p["ay"] for p in opp), reverse=True)
        line_h = round(halfL - days[3], 2) if len(days) >= 4 else None
        seq = M.seq_containing(M.noj, i)
        seq_sec = ft_sec = start_third = passes_before = None
        down_shots, down_xg, shot_5s = 0, 0.0, 0
        if seq:
            a, b = seq
            split = FM.apply_setpiece_split(a, b, intervals)
            ob = max(i, split["open_b"])
            seq_sec = round((f["dt"] - F[a]["dt"]) / 4, 2)
            start_third = FM.third_of(F[a]["bay"], halfL)
            kft = next((k for k in range(a, i + 1) if F[k]["bay"] > halfL / 3), None)
            ft_sec = round((f["dt"] - F[kft]["dt"]) / 4, 2) if kft is not None else None
            passes_before = sum(1 for x in M.events if x["team"] == M.noj
                                and a <= x["_i"] < i and x["eventType"] in FM.PASS_TYPES)
            sh = [x for x in M.events if x["team"] == M.noj and i < x["_i"] <= ob
                  and x["eventType"] in FM.SHOT_TYPES]
            down_shots, down_xg = len(sh), round(sum(x.get("_xg") or 0 for x in sh), 4)
            shot_5s = sum(1 for x in sh if (F[x["_i"]]["dt"] - F[land_i]["dt"]) / 4 <= 5)
        completed = e["receiverSlot"] != 255
        crosses.append(dict(
            date=date, opponent=M.m["opponent"], beleza=M.beleza,
            minute=round(f["dt"] / 240, 1), period=f["per"], tick=e["tick"],
            type=e["eventType"], flags=e["flags"], supplier_pid=e["playerId"],
            receiver_pid=e["receiverId"] if completed else None, completed=completed,
            kick_lx=round(klx, 2), kick_ay=round(kay, 2),
            kick_lane=FM.lane_of(klx), kick_side=FM.side_of(klx),
            kick_depth_m=round(halfL - kay, 2), kick_in_box=FM.in_box(klx, kay, halfL),
            kick_pocket=FM.is_pocket(klx, kay, halfL),
            end_lx=round(elx, 2), end_ay=round(eay, 2), end_lane=FM.lane_of(elx),
            end_depth_m=round(halfL - eay, 2), end_in_box=FM.in_box(elx, eay, halfL),
            dist_m=round(math.hypot(elx - klx, eay - kay), 1),
            forward_m=round(eay - kay, 1),
            height_m=round(height, 2), height_class=FM.height_class(height),
            land_how=land_how, flight_sec=round((F[land_i]["dt"] - f["dt"]) / 4, 2),
            own_box_n=len(own_box), opp_box_n=len(opp_box),
            box_diff=len(own_box) - len(opp_box),
            own_box_facing_n=sum(1 for p in own_box if (p["_facing"] or 999) <= 45),
            own_box_run_fwd=any((p["speed_ms"] or 0) > 4.5 and (p["_facing"] or 999) <= 45
                                for p in own_box),
            own_box_max_speed=max((p["speed_ms"] or 0 for p in own_box), default=None),
            line_h_m=line_h,
            kicker_pressure_m=(round(min(math.hypot(p["lx"] - klx, p["ay"] - kay)
                                         for p in opp), 2) if opp else None),
            kicker_speed=kicker["speed_ms"] if kicker else None,
            cand_dist_m=d_own, opp_land_dist_m=d_opp,
            land_margin_m=round(d_opp - d_own, 2) if None not in (d_own, d_opp) else None,
            cand_speed=near_own["speed_ms"] if near_own else None,
            cand_facing_deg=near_own["_facing"] if near_own else None,
            cand_nearest_opp_m=(round(min(math.hypot(p["lx"] - near_own["lx"],
                                                     p["ay"] - near_own["ay"]) for p in opp), 2)
                                if near_own and opp else None),
            land_own_dist_m=ld_own, land_opp_dist_m=ld_opp,
            seq_sec=seq_sec, ft_sec=ft_sec, start_third=start_third,
            passes_before=passes_before,
            score=M.score_state(f)[0],
            down_shots=down_shots, down_xg=down_xg, shot_within_5s=bool(shot_5s),
        ))

# 既存明細のクロス進入103局面との照合（再現確認）
_old = json.loads((BASE / "t20-box-entry-method-2026-12-10.json").read_text(encoding="utf-8"))
_old_cross = [r for r in _old["records"] if r["what_choice"] == "クロス"]
matched, used = 0, set()
for r in _old_cross:
    cands = [c for c in crosses if c["date"] == r["date"] and c["type"] == r["event_type"]
             and c["supplier_pid"] == r["supplier_pid"]
             and abs(c["kick_lx"] - r["kick_lx"]) <= 0.05
             and abs(c["kick_depth_m"] - r["kick_depth_m"]) <= 0.05
             and id(c) not in used]
    if cands:
        cands[0]["entry103"] = True
        cands[0]["entry_seq_xg"] = r["xg"]
        used.add(id(cands[0])); matched += 1
for c in crosses:
    c.setdefault("entry103", False)
print(f"crosses={len(crosses)} completed={sum(c['completed'] for c in crosses)} "
      f"entry103 old={len(_old_cross)} matched={matched} "
      f"matched completed={sum(c['completed'] for c in crosses if c['entry103'])}")


def c_agg(rows):
    n = len(rows)
    if not n:
        return dict(n=0)
    k = sum(c["completed"] for c in rows)
    return dict(n=n, completed=k, completed_pct=pct(k, n),
                shot_5s=sum(c["shot_within_5s"] for c in rows),
                shot_5s_pct=pct(sum(c["shot_within_5s"] for c in rows), n),
                down_xg_per=round(sum(c["down_xg"] for c in rows) / n, 4),
                down_shots=sum(c["down_shots"] for c in rows))


def c_table(rows, key, order=None):
    g = collections.defaultdict(list)
    for c in rows:
        k = key(c) if callable(key) else c.get(key)
        if k is not None:
            g[str(k)].append(c)
    keys = order or sorted(g)
    return {k: c_agg(g[k]) for k in keys if k in g}


def band_of(v, cuts, labels):
    if v is None:
        return None
    for cut, lab in zip(cuts, labels):
        if v <= cut:
            return lab
    return labels[-1]


wide = [c for c in crosses if c["kick_lane"] == "ワイド"]
notbox = [c for c in crosses if not c["kick_in_box"]]

CONDITIONS = {
    "蹴った場所がエリア内（折り返し型）": lambda c: c["kick_in_box"],
    "蹴ったレーンがワイド": lambda c: c["kick_lane"] == "ワイド",
    "深い位置から（16.5m以内）": lambda c: c["kick_depth_m"] <= 16.5,
    "浅い位置から（25m超）": lambda c: c["kick_depth_m"] > 25,
    "ローボール（最高点0.6m未満）": lambda c: c["height_class"] == "ローボール",
    "ハイボール（最高点1.8m超）": lambda c: c["height_class"] == "ハイボール",
    "エリア内の味方3人以上": lambda c: c["own_box_n"] >= 3,
    "エリア内の相手3人以下": lambda c: c["opp_box_n"] <= 3,
    "エリア内の人数差-1以上": lambda c: c["box_diff"] >= -1,
    "相手ラインがエリアの外（16.5m超）": lambda c: (c["line_h_m"] or 0) > 16.5,
    "相手ラインが深い（10m以内）": lambda c: (c["line_h_m"] or 99) <= 10,
    "エリア内に走って前向きの味方がいる": lambda c: c["own_box_run_fwd"],
    "エリア内に前向きの味方がいる": lambda c: c["own_box_facing_n"] >= 1,
    "出し手がフリー（最寄り相手3m以上）": lambda c: (c["kicker_pressure_m"] or 0) >= 3,
    "入口から5秒以内（即クロス）": lambda c: c["ft_sec"] is not None and c["ft_sec"] <= 5,
    "入口から15秒超": lambda c: c["ft_sec"] is not None and c["ft_sec"] > 15,
    "保持15秒以内（速い攻撃）": lambda c: c["seq_sec"] is not None and c["seq_sec"] <= 15,
    "折り返し向き（着地が蹴った場所より手前）": lambda c: c["forward_m"] < 0,
    "着地が中央レーン": lambda c: c["end_lane"] == "中央",
    "着地がゴールから6m以内": lambda c: c["end_depth_m"] <= 6,
    "着地がエリア内": lambda c: c["end_in_box"],
    "距離15m以下": lambda c: c["dist_m"] <= 15,
    "距離25m超": lambda c: c["dist_m"] > 25,
    "左から": lambda c: c["kick_side"] == "左",
    "リード時": lambda c: c["score"] == "リード",
    "ベレーザ戦": lambda c: c["beleza"],
    "着地点に味方のほうが近い（蹴った時点）": lambda c: (c["land_margin_m"] or -99) > 0,
    "候補が前向き（45度以内）": lambda c: (c["cand_facing_deg"] or 999) <= 45,
    "候補が走っている（4.5m/s超）": lambda c: (c["cand_speed"] or 0) > 4.5,
    "候補がフリー（最寄り相手3m以上）": lambda c: (c["cand_nearest_opp_m"] or 0) >= 3,
}


def condition_rows(rows):
    res = {}
    for name, fn in CONDITIONS.items():
        yes = [c for c in rows if fn(c)]
        no = [c for c in rows if not fn(c)]
        a, cc = sum(c["completed"] for c in yes), sum(c["completed"] for c in no)
        res[name] = dict(yes=c_agg(yes), no=c_agg(no),
                         diff_pt=(round(pct(a, len(yes)) - pct(cc, len(no)), 1)
                                  if yes and no else None),
                         fisher_p=fisher(a, len(yes) - a, cc, len(no) - cc))
    return res


out["T-20D"] = dict(
    denominator=dict(
        all_crosses=len(crosses), completed=sum(c["completed"] for c in crosses),
        entry103_old=len(_old_cross), entry103_matched=matched,
        entry103_completed=sum(c["completed"] for c in crosses if c["entry103"]),
        by_type=dict(collections.Counter(str(c["type"]) for c in crosses)),
        throw_flag=sum(bool(c["flags"] & FM.THROW_BIT) for c in crosses),
        no_seq=sum(c["seq_sec"] is None for c in crosses),
        land_how=dict(collections.Counter(c["land_how"] for c in crosses)),
        per_match={d: c_agg([c for c in crosses if c["date"] == d]) for d in matches}),
    overall=c_agg(crosses),
    by_kick_lane=c_table(crosses, "kick_lane", ["中央", "ハーフスペース", "ワイド"]),
    by_kick_lane_inbox=c_table(crosses, lambda c: f'{c["kick_lane"]}・'
                               + ("エリア内から" if c["kick_in_box"] else "エリア外から")),
    by_depth=c_table(crosses, lambda c: band_of(
        c["kick_depth_m"], [6, 11, 16.5, 25],
        ["6m以内", "6〜11m", "11〜16.5m", "16.5〜25m", "25m超"]),
        ["6m以内", "6〜11m", "11〜16.5m", "16.5〜25m", "25m超"]),
    by_height=c_table(crosses, "height_class", ["ローボール", "ミドルボール", "ハイボール"]),
    by_type=c_table(crosses, lambda c: f'種別{c["type"]}'),
    by_own_box=c_table(crosses, lambda c: band_of(c["own_box_n"], [1, 2, 3],
                       ["1人以下", "2人", "3人", "4人以上"]),
                       ["1人以下", "2人", "3人", "4人以上"]),
    by_opp_box=c_table(crosses, lambda c: band_of(c["opp_box_n"], [3, 5],
                       ["3人以下", "4〜5人", "6人以上"]), ["3人以下", "4〜5人", "6人以上"]),
    by_box_diff=c_table(crosses, lambda c: band_of(c["box_diff"], [-4, -2, -1],
                        ["-4以下", "-3〜-2", "-1", "0以上"]), ["-4以下", "-3〜-2", "-1", "0以上"]),
    by_line=c_table(crosses, lambda c: band_of(c["line_h_m"], [10, 16.5],
                    ["深い（10m以内）", "エリア付近（10〜16.5m）", "エリアの外（16.5m超）"]),
                    ["深い（10m以内）", "エリア付近（10〜16.5m）", "エリアの外（16.5m超）"]),
    by_ft_sec=c_table(crosses, lambda c: band_of(c["ft_sec"], [5, 15],
                      ["5秒以内（即クロス）", "5〜15秒", "15秒超"]),
                      ["5秒以内（即クロス）", "5〜15秒", "15秒超"]),
    by_seq_sec=c_table(crosses, lambda c: band_of(c["seq_sec"], [10, 15, 25],
                       ["10秒以内", "10〜15秒", "15〜25秒", "25秒超"]),
                       ["10秒以内", "10〜15秒", "15〜25秒", "25秒超"]),
    by_start_third=c_table(crosses, "start_third"),
    by_forward=c_table(crosses, lambda c: ("折り返し向き（手前へ）" if c["forward_m"] < 0 else
                       "ほぼ横（0〜5m前）" if c["forward_m"] <= 5 else "前へ（5m超）"),
                       ["折り返し向き（手前へ）", "ほぼ横（0〜5m前）", "前へ（5m超）"]),
    by_end_depth=c_table(crosses, lambda c: band_of(c["end_depth_m"], [0, 6, 11, 16.5],
                         ["ゴールライン外", "6m以内", "6〜11m", "11〜16.5m", "エリア手前"]),
                         ["ゴールライン外", "6m以内", "6〜11m", "11〜16.5m", "エリア手前"]),
    by_land_margin=c_table(crosses, lambda c: band_of(
        c["land_margin_m"], [-3, 0, 3],
        ["相手が3m超近い", "相手が近い（3m以内）", "味方が近い（3m以内）", "味方が3m超近い"]),
        ["相手が3m超近い", "相手が近い（3m以内）", "味方が近い（3m以内）", "味方が3m超近い"]),
    by_cand_facing_speed=c_table(crosses, lambda c:
        ("走って前向き" if (c["cand_speed"] or 0) > 4.5 and (c["cand_facing_deg"] or 999) <= 45 else
         "走らず前向き" if (c["cand_facing_deg"] or 999) <= 45 else
         "走って前向きでない" if (c["cand_speed"] or 0) > 4.5 else "走らず前向きでない"),
        ["走って前向き", "走らず前向き", "走って前向きでない", "走らず前向きでない"]),
    conditions_all=condition_rows(crosses),
    conditions_wide=condition_rows(wide),
    conditions_notbox=condition_rows(notbox),
    wide_overall=c_agg(wide), notbox_overall=c_agg(notbox),
    wide_by_depth=c_table(wide, lambda c: band_of(
        c["kick_depth_m"], [11, 16.5, 25], ["11m以内", "11〜16.5m", "16.5〜25m", "25m超"]),
        ["11m以内", "11〜16.5m", "16.5〜25m", "25m超"]),
    wide_by_height=c_table(wide, "height_class", ["ローボール", "ミドルボール", "ハイボール"]),
    wide_depth_x_height={d: c_table(
        [c for c in wide if band_of(c["kick_depth_m"], [16.5, 25],
                                   ["16.5m以内", "16.5〜25m", "25m超"]) == d],
        "height_class", ["ローボール", "ミドルボール", "ハイボール"])
        for d in ["16.5m以内", "16.5〜25m", "25m超"]},
    medians_completed_vs_not={
        k: dict(completed=med([c[k] for c in crosses if c["completed"]]),
                not_completed=med([c[k] for c in crosses if not c["completed"]]))
        for k in ("kick_depth_m", "height_m", "own_box_n", "opp_box_n", "box_diff",
                  "line_h_m", "ft_sec", "seq_sec", "dist_m", "forward_m", "end_depth_m",
                  "land_margin_m", "cand_dist_m", "cand_speed", "cand_facing_deg",
                  "kicker_pressure_m", "flight_sec", "land_own_dist_m", "land_opp_dist_m")},
    value_when_completed=dict(
        completed=c_agg([c for c in crosses if c["completed"]]),
        not_completed=c_agg([c for c in crosses if not c["completed"]]),
        note="down_xg は同一局面のその後のシュートxG合計（シュート単位帰属）。"
             "1局面に複数クロスがあると重複しうる集中場所の指標で因果ではない"),
    rows=crosses,
)

# ============================================================ 2) F-13 仮説C
BANDS = ["0-15分", "15-30分", "30-45分", "45-60分", "60-75分", "75-90+分"]


def band(minute):
    for lo, hi in [(0, 15), (15, 30), (30, 45), (45, 60), (60, 75), (75, 200)]:
        if lo <= minute < hi:
            return f"{lo}-{hi if hi < 200 else '90+'}分"


f13 = []
for date, M in matches.items():
    F = M.frames
    intervals = FM.setpiece_exclusion_intervals(
        F, M.opp, [e for e in M.events if e["team"] == M.opp])
    own_w = M.subs[M.noj]["windows"]; opp_w = M.subs[M.opp]["windows"]
    for a, b in M.seqs[M.opp]:
        fa = F[a]
        minute = round(fa["dt"] / 240, 1)
        split = FM.apply_setpiece_split(a, b, intervals)
        ob = split["open_b"]
        if ob < a:
            continue
        sh = []
        for e in M.events:
            if e["team"] == M.opp and e["eventType"] in FM.SHOT_TYPES and a <= e["_i"] <= ob:
                lx, ay = M.conv(F[e["_i"]]["per"], e["lat"], e["lon"])
                sh.append(dict(xg=e.get("_xg") or 0, minute=round(F[e["_i"]]["dt"] / 240, 1),
                               shooter_pid=e["playerId"],
                               shooter_is_sub=e["playerId"] in M.subs[M.opp]["sub_pids"],
                               goal=e["eventType"] == 1,
                               in_box=FM.in_box(-lx, -ay, M.halfL),
                               dist_goal=round(math.hypot(lx, M.halfL + ay), 2)))
        _, plist = M.players_at(fa["tick"])
        on = {t: {p["pid"] for p in plist if p["team"] == t} for t in ("home", "away")}

        def since(windows):
            past = [w for w in windows if w["minute"] <= minute + 0.05]
            return (round(minute - past[-1]["minute"], 1) if past else None,
                    sum(w["n"] for w in past), len(past))
        s_own, n_own, w_own = since(own_w)
        s_opp, n_opp, w_opp = since(opp_w)
        past_goals = [g for g in M.goals if g["minute"] <= minute]
        ev = [e for e in M.events if e["team"] == M.opp and a <= e["_i"] <= ob]
        f13.append(dict(
            date=date, opponent=M.m["opponent"], beleza=M.beleza, minute=minute,
            band=band(minute), score=M.score_state(fa)[0],
            dur=round((F[ob]["dt"] - fa["dt"]) / 4, 2),
            start_ay_opp=round(-fa["bay"], 2),
            max_ay_opp=round(max(-F[k]["bay"] for k in range(a, ob + 1)), 2),
            passes=sum(e["eventType"] in FM.PASS_TYPES for e in ev),
            crosses=sum(e["eventType"] in FM.CROSS_TYPES for e in ev),
            shots=sh, shot=bool(sh), xg=round(sum(s["xg"] for s in sh), 4),
            since_own_sub=s_own, own_subs_made=n_own, own_sub_windows=w_own,
            since_opp_sub=s_opp, opp_subs_made=n_opp, opp_sub_windows=w_opp,
            own_starters_on=len(on[M.noj] & set(M.subs[M.noj]["starters"])),
            opp_starters_on=len(on[M.opp] & set(M.subs[M.opp]["starters"])),
            own_subs_on=len(on[M.noj] & set(M.subs[M.noj]["sub_pids"])),
            opp_subs_on=len(on[M.opp] & set(M.subs[M.opp]["sub_pids"])),
            since_goal=(round(minute - past_goals[-1]["minute"], 1) if past_goals else None),
            last_goal_team=past_goals[-1]["team"] if past_goals else None,
        ))
print(f"F13 open seqs={len(f13)} 75+ {sum(r['shot'] for r in f13 if r['band']=='75-90+分')}"
      f"/{sum(r['band']=='75-90+分' for r in f13)} "
      f"before {sum(r['shot'] for r in f13 if r['band']!='75-90+分')}"
      f"/{sum(r['band']!='75-90+分' for r in f13)}")


def f_agg(rows):
    n = len(rows); sh = [s for r in rows for s in r["shots"]]
    if not n:
        return dict(n=0)
    return dict(n=n, shot_seqs=sum(r["shot"] for r in rows),
                rate_pct=pct(sum(r["shot"] for r in rows), n), shots=len(sh),
                xg_total=round(sum(s["xg"] for s in sh), 3),
                xg_per=round(sum(s["xg"] for s in sh) / n, 4),
                xg_per_shot=round(sum(s["xg"] for s in sh) / len(sh), 4) if sh else None,
                dur_med=med([r["dur"] for r in rows]),
                start_ay_med=med([r["start_ay_opp"] for r in rows]),
                passes_med=med([r["passes"] for r in rows]))


def f_table(rows, key, order=None):
    g = collections.defaultdict(list)
    for r in rows:
        k = key(r) if callable(key) else r.get(key)
        if k is not None:
            g[str(k)].append(r)
    return {k: f_agg(g[k]) for k in (order or sorted(g)) if k in g}


def since_class(v):
    if v is None:
        return "交代前"
    return ("交代から5分以内" if v <= 5 else "5〜10分" if v <= 10 else
            "10〜20分" if v <= 20 else "20分超")


SINCE_ORDER = ["交代前", "交代から5分以内", "5〜10分", "10〜20分", "20分超"]
late = [r for r in f13 if r["band"] == "75-90+分"]
after45 = [r for r in f13 if r["minute"] >= 45]
after60 = [r for r in f13 if r["minute"] >= 60]

# 相手の形の代理: 相手保持フレームの平均位置（相手攻撃方向基準）
shape = collections.defaultdict(lambda: collections.defaultdict(list))
shape5 = collections.defaultdict(lambda: collections.defaultdict(list))
for date, M in matches.items():
    gk_opp = 18 if M.noj == "home" else 0
    gk_own = 0 if M.noj == "home" else 18
    for f in M.frames:
        if f["poss"] != M.opp:
            continue
        minute = f["dt"] / 240
        opp = [(-lx, -ay) for slot, lx, ay in f[M.opp] if slot != gk_opp]
        own = [(lx, ay) for slot, lx, ay in f[M.noj] if slot != gk_own]
        if len(opp) < 10:
            continue
        ays = sorted(ay for _, ay in opp)
        ball_ay = -f["bay"]
        rec = dict(
            centroid=st.mean(ays), centroid_minus_ball=st.mean(ays) - ball_ay,
            back4=st.mean(ays[:4]), back4_minus_ball=st.mean(ays[:4]) - ball_ay,
            front2=st.mean(ays[-2:]), spread=ays[-1] - ays[0],
            width=max(lx for lx, _ in opp) - min(lx for lx, _ in opp),
            n_final_third=sum(ay > M.halfL / 3 for ay in ays),
            n_own_half=sum(ay > 0 for ay in ays), ball_ay=ball_ay,
            nojima_line_h=sorted(ay for _, ay in own)[3] + M.halfL
            if len(own) >= 4 else None,   # 自軍ゴールラインから4人目に深い選手まで
            nojima_centroid=st.mean([ay for _, ay in own]) if own else None)
        for store, key in ((shape, (band(round(minute, 1)), M.score_state(f)[0])),
                           (shape, (band(round(minute, 1)), "全体")),
                           (shape5, (date, int(minute // 5) * 5))):
            for k, v in rec.items():
                if v is not None:
                    store[key][k].append(v)
            store[key]["frames"].append(1)


def shape_agg(d):
    return {k: (len(v) if k == "frames" else mean(v)) for k, v in d.items()}


# 5分窓の形の変化（重心−ボール、最終ライン−ボール、前線人数）
shifts = []
for date, M in matches.items():
    wins = sorted(k[1] for k in shape5 if k[0] == date)
    prev = None
    for w in wins:
        cur = shape_agg(shape5[(date, w)])
        if prev and cur["frames"] >= 240 and prev[1]["frames"] >= 240:
            shifts.append(dict(
                date=date, window=f"{prev[0]}→{w}分", minute=w,
                d_centroid_minus_ball=round(cur["centroid_minus_ball"]
                                            - prev[1]["centroid_minus_ball"], 2),
                d_back4_minus_ball=round(cur["back4_minus_ball"] - prev[1]["back4_minus_ball"], 2),
                d_n_final_third=round(cur["n_final_third"] - prev[1]["n_final_third"], 2),
                opp_sub_in_window=any(w - 5 <= x["minute"] < w + 5
                                      for x in M.subs[M.opp]["windows"]),
                goal_in_window=any(w - 5 <= g["minute"] < w + 5 for g in M.goals)))
        prev = (w, cur)

out["F-13C"] = dict(
    denominator=dict(open_seqs=len(f13),
                     late=f_agg(late), before75=f_agg([r for r in f13 if r["band"] != "75-90+分"]),
                     by_band=f_table(f13, "band", BANDS)),
    subs={d: dict(opponent=M.m["opponent"], goals=M.goals,
                  nojima_windows=[{k: w[k] for k in ("minute", "n", "period", "score_nojima")}
                                  for w in M.subs[M.noj]["windows"]],
                  opp_windows=[{k: w[k] for k in ("minute", "n", "period", "score_nojima")}
                               for w in M.subs[M.opp]["windows"]],
                  nojima_subs_total=len(M.subs[M.noj]["entries"]),
                  opp_subs_total=len(M.subs[M.opp]["entries"]))
          for d, M in matches.items()},
    sub_times=dict(
        nojima=sorted(w["minute"] for M in matches.values() for w in M.subs[M.noj]["windows"]),
        opp=sorted(w["minute"] for M in matches.values() for w in M.subs[M.opp]["windows"]),
        nojima_players=sorted(e["minute"] for M in matches.values()
                              for e in M.subs[M.noj]["entries"]),
        opp_players=sorted(e["minute"] for M in matches.values()
                           for e in M.subs[M.opp]["entries"]),
        by_band_windows={b: dict(
            nojima=sum(band(w["minute"]) == b for M in matches.values()
                       for w in M.subs[M.noj]["windows"]),
            opp=sum(band(w["minute"]) == b for M in matches.values()
                    for w in M.subs[M.opp]["windows"]),
            nojima_players=sum(band(e["minute"]) == b for M in matches.values()
                               for e in M.subs[M.noj]["entries"]),
            opp_players=sum(band(e["minute"]) == b for M in matches.values()
                            for e in M.subs[M.opp]["entries"])) for b in BANDS}),
    since_opp_sub_all=f_table(f13, lambda r: since_class(r["since_opp_sub"]), SINCE_ORDER),
    since_own_sub_all=f_table(f13, lambda r: since_class(r["since_own_sub"]), SINCE_ORDER),
    since_opp_sub_45plus=f_table(after45, lambda r: since_class(r["since_opp_sub"]), SINCE_ORDER),
    since_own_sub_45plus=f_table(after45, lambda r: since_class(r["since_own_sub"]), SINCE_ORDER),
    since_opp_sub_60plus=f_table(after60, lambda r: since_class(r["since_opp_sub"]), SINCE_ORDER),
    since_own_sub_60plus=f_table(after60, lambda r: since_class(r["since_own_sub"]), SINCE_ORDER),
    opp_subs_made=f_table(f13, lambda r: band_of(r["opp_subs_made"], [0, 2, 3],
                          ["0人", "1〜2人", "3人", "4人以上"]),
                          ["0人", "1〜2人", "3人", "4人以上"]),
    own_subs_made=f_table(f13, lambda r: band_of(r["own_subs_made"], [0, 2, 3],
                          ["0人", "1〜2人", "3人", "4人以上"]),
                          ["0人", "1〜2人", "3人", "4人以上"]),
    fresh_diff=f_table(f13, lambda r: ("相手の交代選手が多い" if r["opp_subs_on"] > r["own_subs_on"]
                       else "同数" if r["opp_subs_on"] == r["own_subs_on"] else "自軍の交代選手が多い"),
                       ["相手の交代選手が多い", "同数", "自軍の交代選手が多い"]),
    fresh_diff_60plus=f_table(after60, lambda r: ("相手の交代選手が多い" if r["opp_subs_on"] > r["own_subs_on"]
                              else "同数" if r["opp_subs_on"] == r["own_subs_on"] else "自軍の交代選手が多い"),
                              ["相手の交代選手が多い", "同数", "自軍の交代選手が多い"]),
    late_detail=dict(
        since_opp_sub=f_table(late, lambda r: since_class(r["since_opp_sub"]), SINCE_ORDER),
        since_own_sub=f_table(late, lambda r: since_class(r["since_own_sub"]), SINCE_ORDER),
        by_match={d: f_agg([r for r in late if r["date"] == d]) for d in matches},
        opp_subs_made_med=med([r["opp_subs_made"] for r in late]),
        own_subs_made_med=med([r["own_subs_made"] for r in late]),
        shot_seqs_since_opp_sub=[r["since_opp_sub"] for r in late if r["shot"]],
        shot_seqs_since_own_sub=[r["since_own_sub"] for r in late if r["shot"]],
        all_since_opp_sub_med=med([r["since_opp_sub"] for r in late]),
        shots_by_sub=dict(
            late_shots=sum(len(r["shots"]) for r in late),
            late_shots_by_sub=sum(s["shooter_is_sub"] for r in late for s in r["shots"]),
            late_xg_by_sub=round(sum(s["xg"] for r in late for s in r["shots"]
                                     if s["shooter_is_sub"]), 3),
            late_xg=round(sum(s["xg"] for r in late for s in r["shots"]), 3),
            before_shots=sum(len(r["shots"]) for r in f13 if r["band"] != "75-90+分"),
            before_shots_by_sub=sum(s["shooter_is_sub"] for r in f13
                                    if r["band"] != "75-90+分" for s in r["shots"]),
            opp_subs_on_late_med=med([r["opp_subs_on"] for r in late])),
    ),
    valley_60_75=dict(
        agg=f_agg([r for r in f13 if r["band"] == "60-75分"]),
        since_own_sub=f_table([r for r in f13 if r["band"] == "60-75分"],
                              lambda r: since_class(r["since_own_sub"]), SINCE_ORDER),
        since_opp_sub=f_table([r for r in f13 if r["band"] == "60-75分"],
                              lambda r: since_class(r["since_opp_sub"]), SINCE_ORDER)),
    band_x_sub_state={b: dict(
        own_subs_made_med=med([r["own_subs_made"] for r in f13 if r["band"] == b]),
        opp_subs_made_med=med([r["opp_subs_made"] for r in f13 if r["band"] == b]),
        own_starters_med=med([r["own_starters_on"] for r in f13 if r["band"] == b]),
        opp_starters_med=med([r["opp_starters_on"] for r in f13 if r["band"] == b]),
        since_own_med=med([r["since_own_sub"] for r in f13 if r["band"] == b]),
        since_opp_med=med([r["since_opp_sub"] for r in f13 if r["band"] == b]))
        for b in BANDS},
    since_goal=f_table(f13, lambda r: ("得点前" if r["since_goal"] is None else
                       "得点から5分以内" if r["since_goal"] <= 5 else
                       "5〜15分" if r["since_goal"] <= 15 else "15分超"),
                       ["得点前", "得点から5分以内", "5〜15分", "15分超"]),
    late_no_beleza=dict(
        agg=f_agg([r for r in late if not r["beleza"]]),
        since_opp_sub=f_table([r for r in after60 if not r["beleza"]],
                              lambda r: since_class(r["since_opp_sub"]), SINCE_ORDER),
        since_own_sub=f_table([r for r in after60 if not r["beleza"]],
                              lambda r: since_class(r["since_own_sub"]), SINCE_ORDER)),
    fisher_checks={},
    shape_by_band={b: {sc: shape_agg(shape[(b, sc)]) for sc in ("全体", "リード", "同点", "ビハインド")
                       if (b, sc) in shape} for b in BANDS},
    shape_shifts=dict(
        n_windows=len(shifts),
        largest_centroid_shifts=sorted(shifts, key=lambda s: -abs(s["d_centroid_minus_ball"]))[:10],
        by_minute={b: dict(n=sum(band(s["minute"]) == b for s in shifts),
                           abs_d_centroid_med=med([abs(s["d_centroid_minus_ball"])
                                                   for s in shifts if band(s["minute"]) == b]),
                           abs_d_back4_med=med([abs(s["d_back4_minus_ball"])
                                                for s in shifts if band(s["minute"]) == b]))
                   for b in BANDS},
        sub_window_vs_not=dict(
            with_opp_sub=dict(n=sum(s["opp_sub_in_window"] for s in shifts),
                              abs_d_centroid_med=med([abs(s["d_centroid_minus_ball"])
                                                      for s in shifts if s["opp_sub_in_window"]])),
            without=dict(n=sum(not s["opp_sub_in_window"] for s in shifts),
                         abs_d_centroid_med=med([abs(s["d_centroid_minus_ball"])
                                                 for s in shifts if not s["opp_sub_in_window"]]))),
        rows=shifts),
    rows=f13,
)

# 主要な2x2の目安
def f_check(rows, fn):
    yes = [r for r in rows if fn(r)]; no = [r for r in rows if not fn(r)]
    a, c = sum(r["shot"] for r in yes), sum(r["shot"] for r in no)
    return dict(yes=f_agg(yes), no=f_agg(no),
                fisher_p=fisher(a, len(yes) - a, c, len(no) - c))


out["F-13C"]["fisher_checks"] = dict(
    late_vs_before=f_check(f13, lambda r: r["band"] == "75-90+分"),
    opp_sub_10min_60plus=f_check(after60, lambda r: r["since_opp_sub"] is not None
                                 and r["since_opp_sub"] <= 10),
    own_sub_10min_60plus=f_check(after60, lambda r: r["since_own_sub"] is not None
                                 and r["since_own_sub"] <= 10),
    opp_sub_5min_45plus=f_check(after45, lambda r: r["since_opp_sub"] is not None
                                and r["since_opp_sub"] <= 5),
    own_sub_5min_45plus=f_check(after45, lambda r: r["since_own_sub"] is not None
                                and r["since_own_sub"] <= 5),
    late_opp_sub_10min=f_check(late, lambda r: r["since_opp_sub"] is not None
                               and r["since_opp_sub"] <= 10),
    fresh_opp_more_60plus=f_check(after60, lambda r: r["opp_subs_on"] > r["own_subs_on"]),
)

# ---- 追加の切り分け（種別の正体・組み合わせ・出し手／5分刻み・露出量）
_names = {r["supplier_pid"]: r["supplier"] for r in _old["records"] if r.get("supplier")}
_M = lambda c: (c["land_margin_m"] or -99) > 0          # noqa: E731
_C = lambda c: c["forward_m"] < 0                       # noqa: E731
_S = lambda c: c["seq_sec"] is not None and c["seq_sec"] <= 15   # noqa: E731
out["T-20D"]["type_detail"] = {
    f"種別{t}": dict(
        n=len(r := [c for c in crosses if c["type"] == t]),
        completed=sum(c["completed"] for c in r),
        end_in_box=sum(c["end_in_box"] for c in r),
        beyond_goalline=sum(c["end_depth_m"] <= 0 for c in r),
        height_med=med([c["height_m"] for c in r]),
        land_own_dist_med=med([c["land_own_dist_m"] for c in r]),
        land_opp_dist_med=med([c["land_opp_dist_m"] for c in r]),
        flight_sec_med=med([c["flight_sec"] for c in r]))
    for t in (12, 13, 15, 16)}
out["T-20D"]["combos"] = {k: c_agg([c for c in crosses if fn(c)]) for k, fn in {
    "味方が着地点に近い＋折り返し向き": lambda c: _M(c) and _C(c),
    "味方が着地点に近いのみ": lambda c: _M(c) and not _C(c),
    "折り返し向きのみ": lambda c: _C(c) and not _M(c),
    "どちらでもない": lambda c: not _M(c) and not _C(c),
    "速い攻撃（保持15秒以内）＋味方が近い": lambda c: _S(c) and _M(c),
    "速い攻撃＋折り返し向き": lambda c: _S(c) and _C(c),
    "遅い保持（15秒超）で前向きのクロス": lambda c: not _S(c) and not _C(c),
    "候補が着地点から4m以内": lambda c: (c["cand_dist_m"] or 99) <= 4,
    "候補が4〜7m": lambda c: 4 < (c["cand_dist_m"] or 99) <= 7,
    "候補が7m超": lambda c: (c["cand_dist_m"] or 0) > 7,
    "ポケットから・速い攻撃": lambda c: c["kick_in_box"] and _S(c),
    "ポケットから・遅い保持": lambda c: c["kick_in_box"] and not _S(c),
    "ポケットから・ローボール": lambda c: c["kick_in_box"] and c["height_class"] == "ローボール",
    "ワイドの浅い位置（16.5m超）から即クロス":
        lambda c: c["kick_lane"] == "ワイド" and c["kick_depth_m"] > 16.5
        and (c["ft_sec"] or 99) <= 5,
}.items()}
out["T-20D"]["by_supplier"] = {
    k: c_agg(v) for k, v in sorted(
        ((k, [c for c in crosses if _names.get(c["supplier_pid"], "未同定") == k])
         for k in {_names.get(c["supplier_pid"], "未同定") for c in crosses}),
        key=lambda kv: -len(kv[1])) if len(v) >= 6}

def _win(lo, hi):
    return [r for r in f13 if lo <= r["minute"] < hi]

out["F-13C"]["five_minute_bands"] = {
    f"{lo}-{lo + 5}分": f_agg(_win(lo, lo + 5)) for lo in range(45, 95, 5)}
out["F-13C"]["late_split"] = dict(
    m60_75=f_agg(_win(60, 75)), m75_84=f_agg(_win(75, 84)),
    m84plus=f_agg(_win(84, 200)), m75_80=f_agg(_win(75, 80)),
    note="84分の境は相手の最後の交代（9試合とも84.3〜89.4分）と、"
         "70.6〜84.3分に相手の交代が1回もないという実測から置いた（事後の切り方）")
out["F-13C"]["exposure"] = {}
for _lab, _lo, _hi in (("0-45分", 0, 45), ("45-60分", 45, 60), ("60-75分", 60, 75),
                       ("75-84分", 75, 84), ("84分以降", 84, 200)):
    _r = _win(_lo, _hi); _tot = sum(r["dur"] for r in _r) / 60
    out["F-13C"]["exposure"][_lab] = dict(
        seqs=len(_r), opp_possession_min=round(_tot, 1),
        shots=sum(len(r["shots"]) for r in _r),
        shots_per_10min_possession=round(10 * sum(len(r["shots"]) for r in _r) / _tot, 2),
        xg_per_10min_possession=round(10 * sum(r["xg"] for r in _r) / _tot, 3))
out["F-13C"]["score_x_late"] = {
    sc: dict(m60_75=f_agg([r for r in _win(60, 75) if r["score"] == sc]),
             m75_84=f_agg([r for r in _win(75, 84) if r["score"] == sc]),
             m84plus=f_agg([r for r in _win(84, 200) if r["score"] == sc]))
    for sc in ("リード", "同点", "ビハインド")}
out["F-13C"]["since_60_84"] = dict(
    opp=f_table(_win(60, 84), lambda r: since_class(r["since_opp_sub"]), SINCE_ORDER),
    own=f_table(_win(60, 84), lambda r: since_class(r["since_own_sub"]), SINCE_ORDER),
    minute_median_by_class={
        k: {c: med([r["minute"] for r in f13 if r["minute"] >= 60
                    and since_class(r[k]) == c]) for c in SINCE_ORDER}
        for k in ("since_own_sub", "since_opp_sub")})

(BASE / "t20-cross-conditions-f13-subs-2026-12-11.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
brief = json.loads(json.dumps(out))
brief["T-20D"].pop("rows"); brief["F-13C"].pop("rows")
brief["F-13C"]["shape_shifts"].pop("rows"); brief.pop("xg_diag")
print(json.dumps(brief, ensure_ascii=False, indent=1))

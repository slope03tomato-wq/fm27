#!/usr/bin/env python3
"""T-20 相手側対照（2026-12-11、ユーザー承認済み課題。決定C維持＝検証集計のみ）。

問い: ノジマで見えた勾配（手前側の線からの進入が側面の約3.9倍、走って前向き、
クロスが通る条件）はサッカー一般（相手でも同じ）か、ノジマ固有か。あわせて
守備側の含意（相手に手前側の線を越えさせている頻度・条件、被xGの集中）。

定義は原典と同一にし、チームを引数化して両チームを同じ関数で抽出する:
  1) エリア進入5W1H: t20-box-entry-method-2026-12-10.py の抽出をそのまま
     チーム引数化（セットプレー除外区間方式、ファイナルサード到達局面のうち
     弾道を除いたエリア到達、1局面の最初の進入、運び=最寄り自軍2.0m以内、
     前向き=ゴール中央への方向と45度以内、走って=4.5m/s超、等）。
     土台は t07-open-play-recount-2026-12-10.py の Match / segment_row
     （segment_row は元から team 引数で攻撃方向を反転する）。
  2) クロス条件: t20-cross-conditions-f13-subs-2026-12-11.py の仮説D抽出と
     条件表・組み合わせをそのままチーム引数化（オープンプレー全クロス
     種別12/13/15/16、通った=受け手記録あり、着地は FM.landing_frame、
     弾道の高さは蹴った次フレームから着地まで、下流xGは同一局面のその後の
     シュートxG＝シュート単位帰属、重複しうる集中場所の指標）。

攻撃方向の反転: フレーム座標（blx/bay）と M.conv はノジマ攻撃方向基準。
攻撃チームが相手のとき s=-1 としてボール・選手・イベント座標・身体の向き
ベクトルをすべて (s*lx, s*ay) に写す（180度回転。左右も攻撃チーム基準に
なる＝相手の「左」は相手から見た左）。着地推定（FM.landing_frame）は
frames["_ball"] がノジマ基準のため、着地点だけノジマ基準で渡す。

再現確認（FORMAT.md 第9節7）: ノジマ側を同じ関数で抽出し、既存JSONと照合する。
進入342局面・xG10.772・シュート66本・手前130/側面194・受け手あり167、
クロス174本・通った31本が一致しなければ停止する（明細の主要フィールドも照合）。

Who（相手）: 名前は同定しない。その試合・そのチームのフィールド選手を
平均縦位置（攻撃方向基準、raw全フレームの10枚に1枚）で並べ、上位3人=
「前線寄り」、次の4人=「中盤寄り」、残り=「後方寄り」とする代理指標
（交代選手も含むため人数は試合で変わる。順位の切り方は固定）。GKは別枠。
ノジマにも同じ代理を付けて対照できるようにする。

物差し: FORMAT.md 第9節＋ fmlens_metrics.py（xGはシュート単位帰属のみ、
種別24の完了tickを着地に使わない、セットプレー除外区間方式、弾道を除いた
到達、クロスは蹴ったレーン別）。p値は並べ替え／Fisher正確検定の目安で、
軸・条件を多く測るため多重性に注意。倍率の区間は局面ブートストラップ
（試合内の固まりを無視するので狭めに出る。目安）。

出力: t20-opponent-contrast-2026-12-11.json ＋ 図2枚PNG
再実行: python3 t20-opponent-contrast-2026-12-11.py（9試合解析に数分）
"""
import collections, json, math, pathlib, random, statistics as st, sys, types
from math import comb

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

# ---------------------------------------------------- speed保持パーサー（原典と同一）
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
_B = types.ModuleType("build_cross_ledger")
_B.__file__ = str(_parser_path)
sys.modules["build_cross_ledger"] = _B
exec(compile(_src, str(_parser_path), "exec"), _B.__dict__)
_cache = {}
_orig_parse = _B.parse
_B.parse = lambda p: _cache.setdefault(p, _orig_parse(p))

import fmlens_metrics as FM  # noqa: E402

# ---------------------------------------------------- T-07再集計の土台を再利用
_recount = (BASE / "t07-open-play-recount-2026-12-10.py").read_text(encoding="utf-8")
_head, _sep, _ = _recount.partition("# ------------------------------------------------------------ 全試合の処理")
assert _sep, "recount marker not found"
G = {"__file__": str(BASE / "t07-open-play-recount-2026-12-10.py"), "__name__": "t07_open_play"}
exec(compile(_head, "t07-open-play-recount(head)", "exec"), G)
B, LP = G["B"], G["LP"]
Match, segment_row = G["Match"], G["segment_row"]
setpiece_exclusion_intervals = G["setpiece_exclusion_intervals"]
apply_setpiece_split = G["apply_setpiece_split"]
in_box, lane_of, lane5_of, pct = G["in_box"], G["lane_of"], G["lane5_of"], G["pct"]
PASS, CROSS, SHOT = G["PASS"], G["CROSS"], G["SHOT"]
assert B is _B, "speed parser was not the one imported"

CARRY_RADIUS_M = 2.0
SPEED_BANDS = ((2.0, "静止〜歩き（2.0m/s未満）"), (4.5, "ジョグ〜走り（2.0〜4.5m/s）"),
               (999, "高速で走行（4.5m/s超）"))


def speed_class(v):
    return None if v is None else next(lbl for hi, lbl in SPEED_BANDS if v < hi or hi == 999)


def facing_class(deg):
    if deg is None:
        return None
    return ("前向き（45度以内）" if deg <= 45 else
            "横向き（45〜135度）" if deg <= 135 else "後ろ向き（135度超）")


def angle_between(u, v):
    if u is None or v is None or math.hypot(*v) < 1e-9:
        return None
    c = (u[0] * v[0] + u[1] * v[1]) / math.hypot(*v)
    return round(math.degrees(math.acos(max(-1.0, min(1.0, c)))), 1)


def med(xs, nd=2):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), nd) if xs else None


def fisher(a, b, c, d):
    n = a + b + c + d
    if n == 0 or a + b == 0 or c + d == 0 or a + c == 0 or b + d == 0:
        return None
    r1, c1 = a + b, a + c
    def p_of(x):
        return comb(c1, x) * comb(n - c1, r1 - x) / comb(n, r1)
    lo, hi = max(0, r1 - (n - c1)), min(r1, c1)
    p0 = p_of(a)
    return round(sum(p_of(x) for x in range(lo, hi + 1) if p_of(x) <= p0 * (1 + 1e-9)), 4)


class View:
    """1試合を攻撃チーム基準で見る薄い層。s=+1 ノジマ / s=-1 相手。"""

    def __init__(self, M, team):
        self.M, self.team = M, team
        self.def_team = "away" if team == "home" else "home"
        self.s = 1 if team == M.noj else -1
        self.gk_own = 0 if team == "home" else 18
        self.gk_def = 18 if team == "home" else 0

    def ball(self, f):
        return self.s * f["blx"], self.s * f["bay"]

    def conv(self, period, x, y):
        lx, ay = self.M.conv(period, x, y)
        return self.s * lx, self.s * ay

    def players_at(self, tick):
        rf = self.M.raw_by_tick.get(tick)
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
        s_orient = B.ORIENT.get(period, -1 if period == 1 else 1)
        th = math.radians(ang)
        u = (self.M.sign * (-s_orient * math.sin(th)),
             self.M.sign * (s_orient * math.cos(th)))   # ノジマ基準（原典どおり）
        return self.s * u[0], self.s * u[1]

    def score_state(self, f):
        own = f["hg"] if self.team == "home" else f["ag"]
        dfn = f["ag"] if self.team == "home" else f["hg"]
        return "リード" if own > dfn else "同点" if own == dfn else "ビハインド"

    def roles(self):
        """平均縦位置による役割の代理（前線寄り3人／中盤寄り4人／後方寄り残り／GK）。"""
        acc = collections.defaultdict(list)
        slots = {}
        for rf in self.M.raw[::10]:
            for p in rf["players"]:
                if p[4] and p[2] == self.team:
                    acc[p[1]].append(self.conv(rf["period"], p[3], p[5])[1])
                    slots[p[1]] = p[0]
        field = sorted((pid for pid in acc if slots[pid] != self.gk_own),
                       key=lambda pid: -st.mean(acc[pid]))
        out = {pid: "GK" for pid in acc if slots[pid] == self.gk_own}
        for i, pid in enumerate(field):
            out[pid] = "前線寄り" if i < 3 else "中盤寄り" if i < 7 else "後方寄り"
        return out


# ============================================================ 1) エリア進入5W1H
def extract_entries(M, m, team, label):
    """t20-box-entry-method の抽出をチーム引数化したもの（定義は不変）。"""
    V = View(M, team)
    frames = M.frames
    tev = M.team_events(team)
    roles = V.roles()
    intervals = setpiece_exclusion_intervals(frames, team, tev)
    records, ft_rows = [], []
    diag = collections.Counter()
    for n, (a, b) in enumerate(LP.seq_indices(frames, team)):
        sp = apply_setpiece_split(a, b, intervals)
        ob = sp["open_b"]
        if ob < a:
            continue
        r = segment_row(M, team, a, ob, f'{m["date"]}-{label}-{n}', sp["kind"])
        if not r["ft"]:
            continue
        halfL = r["halfL"]
        ft_rows.append(dict(date=m["date"], opponent=m["opponent"], lane=r["lane"],
                            lane5=r["lane5"], box_excl_flight=r["box_excl_flight"],
                            shots=r["shots"], xg=r["xg"], beleza=r["beleza"]))
        if not r["box_excl_flight"]:
            continue
        shots = [e for e in tev if a <= e["_i"] <= ob and e["eventType"] in SHOT]
        first_shot_k = shots[0]["_i"] if shots else None
        end_pre = (first_shot_k - 1) if shots else ob
        k = next((k for k in range(a, end_pre + 1)
                  if in_box(*V.ball(frames[k]), halfL)), None)
        shot_frame_only = k is None
        if shot_frame_only:
            k = first_shot_k
            diag["shot_frame_only_entry"] += 1
        bf = frames[k]
        blx, bay = V.ball(bf)
        rf, plist = V.players_at(bf["tick"])
        own = [p for p in plist if p["team"] == team]
        dfn = [p for p in plist if p["team"] == V.def_team]

        active = [e for e in M.events if a <= e["_i"] <= ob
                  and e["tick"] <= bf["tick"] <= e["completionTick"]
                  and e["completionTick"] > e["tick"]]
        own_supply = [e for e in active if e["team"] == team
                      and e["eventType"] in PASS + CROSS]
        e = max(own_supply, key=lambda x: x["tick"]) if own_supply else None
        nearest_own = min(own, key=lambda p: math.hypot(p["lx"] - blx, p["ay"] - bay),
                          default=None)
        nearest_own_d = (round(math.hypot(nearest_own["lx"] - blx,
                                          nearest_own["ay"] - bay), 2)
                         if nearest_own else None)

        rec = dict(
            date=m["date"], opponent=m["opponent"], beleza=r["beleza"], seq_id=r["seq_id"],
            minute=round(bf["dt"] / 240, 1), period=bf["per"], cut_kind=sp["kind"],
            lane=r["lane"], lane5=r["lane5"], shots=r["shots"], xg=r["xg"],
            goals=sum(x["eventType"] == 1 for x in shots),
            shot_frame_only=shot_frame_only,
            entry_at_segment_start=(k == a),
            ball_beyond_goalline=(bay > halfL),
            segment_end_at_entry=(k == ob),
            ball_entry_lx=blx, ball_entry_depth_m=round(halfL - bay, 2),
            ball_height_m=round(rf["ballZ"] / 100, 2) if rf else None,
            nearest_own_dist_m=nearest_own_d,
        )
        supplier_pid = entrant_pid = None
        completion_k = None
        if e is not None:
            throw = bool(e["flags"] & 8)
            kind = "スローイン" if throw else "クロス" if e["eventType"] in CROSS else "パス"
            klx, kay = V.conv(frames[e["_i"]]["per"], e["lat"], e["lon"])
            kick_lane = lane_of(klx)
            has_recv = e["receiverSlot"] != 255
            supplier_pid = e["playerId"]
            entrant_pid = e["receiverId"] if has_recv else None
            completion_k = M.by_tick.get(e["completionTick"])
            if completion_k is None:
                diag["completion_frame_missing"] += 1
            end_lx = end_ay = None
            if e.get("traj"):
                end_lx, end_ay = V.conv(frames[e["_i"]]["per"], e["traj"][-1][0], e["traj"][-1][1])
            heights = [M.raw_by_tick[frames[j]["tick"]]["ballZ"] / 100
                       for j in range(e["_i"], min(completion_k if completion_k is not None else k,
                                                   len(frames) - 1) + 1)
                       if frames[j]["tick"] in M.raw_by_tick]
            rec.update(
                what_choice=kind, event_type=e["eventType"], flags=e["flags"],
                kick_lane=kick_lane, kick_lane5=lane5_of(klx),
                kick_lx=round(klx, 2), kick_depth_m=round(halfL - kay, 2),
                kick_in_box=in_box(klx, kay, halfL), has_receiver=has_recv,
                supply_dist_m=(round(math.hypot(end_lx - klx, end_ay - kay), 1)
                               if end_lx is not None else None),
                supply_forward_m=round(end_ay - kay, 1) if end_ay is not None else None,
                supply_max_height_m=round(max(heights), 2) if heights else None,
                supply_seconds_before_entry=round((bf["dt"] - frames[e["_i"]]["dt"]) / 4, 2),
            )
            lane_grp = "ワイドから" if kick_lane == "ワイド" else "ハーフスペース・中央から"
            rec["what_detail"] = (f"{kind}（{lane_grp}）・" + ("受け手あり" if has_recv else "受け手なし")
                                  if kind == "クロス" else
                                  f"{kind}・" + ("受け手あり" if has_recv else "受け手なし"))
            rec["what_kick"] = f"{kind}（{kick_lane}から）"
        else:
            carry = nearest_own_d is not None and nearest_own_d <= CARRY_RADIUS_M
            rec.update(what_choice="運び" if carry else "こぼれ・その他",
                       event_type=None, flags=None, kick_lane=None, kick_lane5=None,
                       has_receiver=None, supply_dist_m=None, supply_forward_m=None,
                       supply_max_height_m=None)
            rec["what_detail"] = rec["what_kick"] = rec["what_choice"]
            entrant_pid = nearest_own["pid"] if (carry and nearest_own) else None
        rec["controlled"] = ("受け手・保持者あり" if entrant_pid is not None
                             else "受け手なしの供給・こぼれ")
        rec["ball_height_class"] = (
            None if rec["ball_height_m"] is None else
            "ローボール（0.6m未満）" if rec["ball_height_m"] < 0.6 else
            "ミドルボール（0.6〜1.8m）" if rec["ball_height_m"] <= 1.8 else "ハイボール（1.8m超）")
        h = rec["supply_max_height_m"]
        rec["supply_height_class"] = (
            None if h is None else "ローボール（最高点0.6m未満）" if h < 0.6 else
            "ミドルボール（最高点0.6〜1.8m）" if h <= 1.8 else "ハイボール（最高点1.8m超）")

        rec["supplier_pid"], rec["entrant_pid"] = supplier_pid, entrant_pid
        rec["supplier_role"] = roles.get(supplier_pid) if supplier_pid is not None else None
        rec["entrant_role"] = roles.get(entrant_pid) if entrant_pid is not None else None

        def entrant_state(frame_k, plist_hint=None):
            if entrant_pid is None or frame_k is None:
                return {}
            f = frames[max(0, min(frame_k, len(frames) - 1))]
            raw, pl = (rf, plist_hint) if plist_hint is not None else V.players_at(f["tick"])
            p = next((x for x in pl if x["pid"] == entrant_pid), None)
            if p is None:
                return {}
            u = V.body_vector(raw["period"], p["angle"])
            deg_goal = angle_between(u, (0 - p["lx"], halfL - p["ay"]))
            deg_atk = angle_between(u, (0.0, 1.0))
            opps = [x for x in pl if x["team"] == V.def_team]
            fbx, fby = V.ball(f)
            return dict(lx=round(p["lx"], 2), ay=round(p["ay"], 2),
                        depth_m=round(halfL - p["ay"], 2), in_box=in_box(p["lx"], p["ay"], halfL),
                        speed_ms=p["speed_ms"], speed_class=speed_class(p["speed_ms"]),
                        facing_goal_deg=deg_goal, facing_goal=facing_class(deg_goal),
                        facing_attack_deg=deg_atk, facing_attack=facing_class(deg_atk),
                        nearest_opp_m=(round(min(math.hypot(x["lx"] - p["lx"], x["ay"] - p["ay"])
                                                 for x in opps), 2) if opps else None),
                        ball_dist_m=round(math.hypot(p["lx"] - fbx, p["ay"] - fby), 2))

        st_entry = entrant_state(k, plist)
        st_recv = entrant_state(completion_k) if completion_k is not None else st_entry
        for prefix, stt in (("entry", st_entry), ("reception", st_recv)):
            for key, v in stt.items():
                rec[f"{prefix}_{key}"] = v
        rec["how_speed"] = st_entry.get("speed_class")
        rec["how_facing"] = st_entry.get("facing_goal")
        rec["how_speed_reception"] = st_recv.get("speed_class")
        rec["how_facing_reception"] = st_recv.get("facing_goal")
        if st_entry.get("speed_ms") is not None:
            sp_fast = "走って（4.5m/s超）" if st_entry["speed_ms"] > 4.5 else "走らず（4.5m/s以下）"
            fw = "前向き" if (st_entry.get("facing_goal_deg") or 999) <= 45 else "前向きでない"
            rec["how_speed_x_facing"] = f"{sp_fast}・{fw}"
        else:
            rec["how_speed_x_facing"] = None

        rec["where_entry"] = ("左ポケット" if blx > 9.16 else
                              "右ポケット" if blx < -9.16 else "中央エリア")
        rec["where_entry_coarse"] = "中央エリア" if abs(blx) <= 9.16 else "ポケット"
        if k > a:
            plx, pay = V.ball(frames[k - 1])
            was_shallow = pay < halfL - 16.5
            was_wide = abs(plx) > 20.16
            rec["entry_edge"] = ("手前側の線と側面の角から" if was_shallow and was_wide else
                                 "手前側の線から" if was_shallow else
                                 "側面の線から" if was_wide else "直前フレームもエリア内")
        else:
            rec["entry_edge"] = "局面開始時すでにエリア内"
        path_end = (first_shot_k - 1) if shots else ob
        first_pocket = next((j for j in range(a, path_end + 1)
                             if in_box(*V.ball(frames[j]), halfL)
                             and abs(V.ball(frames[j])[0]) > 9.16), None)
        first_central = next((j for j in range(a, path_end + 1)
                              if in_box(*V.ball(frames[j]), halfL)
                              and abs(V.ball(frames[j])[0]) <= 9.16), None)
        if first_pocket is not None and first_central is not None:
            rec["pathway"] = "ポケットから中央へ" if first_pocket < first_central else "中央からポケットへ"
        elif first_pocket is not None:
            rec["pathway"] = "ポケットのみ（中央に入らず）"
        elif first_central is not None:
            rec["pathway"] = "中央のみ"
        else:
            rec["pathway"] = "シュート地点のみエリア内"
        rec["reached_central_box"] = "中央エリアまで入った" if first_central is not None else "中央エリアに入らず"
        pocket_supply = []
        for x in tev:
            if k <= x["_i"] <= path_end and x["eventType"] in PASS + CROSS:
                xlx, xay = V.conv(frames[x["_i"]]["per"], x["lat"], x["lon"])
                if in_box(xlx, xay, halfL) and abs(xlx) > 9.16:
                    pocket_supply.append(x)
        rec["pocket_supply"] = ("ポケットからの供給あり" if pocket_supply
                                else "ポケットからの供給なし")
        rec["pocket_supply_n"] = len(pocket_supply)
        d = st_recv.get("depth_m")
        rec["where_reception_depth"] = (
            None if d is None else "エリア外で受けた" if not st_recv.get("in_box") else
            "ゴールから6m以内" if d <= 6 else "ゴールから6〜11m" if d <= 11 else "ゴールから11〜16.5m")
        rec["where_reception_region"] = (
            None if not st_recv else "エリア外" if not st_recv.get("in_box") else
            "中央エリア" if abs(st_recv["lx"]) <= 9.16 else "ポケット")

        sec_ft = max(0.0, (bf["dt"] - frames[r["entry_k"]]["dt"]) / 4)
        sec_poss = max(0.0, (bf["dt"] - frames[a]["dt"]) / 4)
        start_ay = V.ball(frames[a])[1]
        rec.update(
            seconds_ft_to_box=round(sec_ft, 2), seconds_possession_to_box=round(sec_poss, 2),
            when_ft=("入口から5秒以内" if sec_ft <= 5 else "入口から5〜15秒" if sec_ft <= 15
                     else "入口から15秒超"),
            when_possession=("保持開始から10秒以内" if sec_poss <= 10 else
                             "保持開始から10〜25秒" if sec_poss <= 25 else "保持開始から25秒超"),
            start_third=("ファイナルサード開始" if start_ay > halfL / 3 else
                         "ミドルサード開始" if start_ay >= -halfL / 3 else "自陣サード開始"),
            when_match=("0〜30分" if rec["minute"] < 30 else "30〜60分" if rec["minute"] < 60
                        else "60分以降"),
        )
        rec["when_transition"] = (
            "ファイナルサードで奪って進入" if rec["start_third"] == "ファイナルサード開始" else
            "後方・中盤から15秒以内に進入（速い攻撃）" if sec_poss <= 15 else
            "後方・中盤から15秒超かけて進入（保持）")

        own_box = [p for p in own if p["slot"] != V.gk_own and in_box(p["lx"], p["ay"], halfL)]
        def_box = [p for p in dfn if p["slot"] != V.gk_def and in_box(p["lx"], p["ay"], halfL)]
        def_field = sorted((p["ay"] for p in dfn if p["slot"] != V.gk_def), reverse=True)
        line_h = round(halfL - def_field[3], 2) if len(def_field) >= 4 else None
        rec.update(
            own_in_box=len(own_box), opp_in_box=len(def_box),
            box_diff=len(own_box) - len(def_box), def_line_height_m=line_h,
            why_opp_box=("相手3人以下" if len(def_box) <= 3 else
                         "相手4〜5人" if len(def_box) <= 5 else "相手6人以上"),
            why_own_box=("自軍2人以下" if len(own_box) <= 2 else
                         "自軍3〜4人" if len(own_box) <= 4 else "自軍5人以上"),
            why_diff=("人数差0以上" if len(own_box) - len(def_box) >= 0 else
                      "1〜2人少ない" if len(own_box) - len(def_box) >= -2 else "3人以上少ない"),
            why_line=(None if line_h is None else "ラインが深い（ゴールから10m以内）" if line_h <= 10 else
                      "ラインがエリア内（10〜16.5m）" if line_h <= 16.5 else "ラインがエリアの外（16.5m超）"),
            score_state=V.score_state(bf),
        )
        nd = st_entry.get("nearest_opp_m")
        rec["why_nearest_opp"] = (None if nd is None else "最寄り相手2m未満" if nd < 2 else
                                  "最寄り相手2〜4m" if nd <= 4 else "最寄り相手4m超")
        if shots:
            s0 = shots[0]
            slx, say = V.conv(frames[s0["_i"]]["per"], s0["lat"], s0["lon"])
            rec.update(first_shot_lx=round(slx, 2), first_shot_depth_m=round(halfL - say, 2),
                       first_shot_in_box=in_box(slx, say, halfL),
                       seconds_entry_to_shot=round((frames[s0["_i"]]["dt"] - bf["dt"]) / 4, 2),
                       shooter_pid=s0["playerId"],
                       shooter_role=roles.get(s0["playerId"]))
        records.append(rec)
    return records, ft_rows, dict(diag)


# ============================================================ 2) クロス条件
def extract_crosses(M, m, team):
    """t20-cross-conditions 仮説Dの抽出をチーム引数化したもの（定義は不変）。"""
    V = View(M, team)
    F = M.frames
    halfL = F[-1]["halfL"]
    seqs = LP.seq_indices(F, team)
    intervals = FM.setpiece_exclusion_intervals(
        F, team, [e for e in M.events if e["team"] == team])
    out = []
    for e in M.events:
        if e["team"] != team or e["eventType"] not in FM.CROSS_TYPES:
            continue
        i = e["_i"]
        if e["flags"] & (FM.CORNER_BIT | FM.FK_BIT):
            continue
        if any(lo <= i <= hi for lo, hi, _, _ in intervals):
            continue
        f = F[i]
        klx, kay = V.conv(f["per"], e["lat"], e["lon"])
        if e.get("traj"):
            elx, eay = V.conv(f["per"], e["traj"][-1][0], e["traj"][-1][1])
        else:
            elx, eay = klx, kay
        # 着地推定は frames["_ball"]（ノジマ基準）と比べるためノジマ基準で渡す
        r = dict(frame_idx=i, type=e["eventType"], comp=e["completionTick"],
                 tick=e["tick"], elx=V.s * elx, eay=V.s * eay)
        land_i, land_d, land_how = FM.landing_frame(F, r, M.by_tick)
        height = FM.max_height(F, r, land_i)
        rf, plist = V.players_at(f["tick"])
        own = [p for p in plist if p["team"] == team and p["slot"] != V.gk_own]
        dfn = [p for p in plist if p["team"] == V.def_team and p["slot"] != V.gk_def]
        kicker = next((p for p in own if p["pid"] == e["playerId"]), None)
        cand = [p for p in own if p["pid"] != e["playerId"]]
        own_box = [p for p in cand if FM.in_box(p["lx"], p["ay"], halfL)]
        def_box = [p for p in dfn if FM.in_box(p["lx"], p["ay"], halfL)]

        def facing(p):
            return angle_between(V.body_vector(f["per"], p["angle"]),
                                 (0 - p["lx"], halfL - p["ay"]))
        for p in cand + dfn:
            p["_facing"] = facing(p)
        near_own = min(cand, key=lambda p: math.hypot(p["lx"] - elx, p["ay"] - eay), default=None)
        near_def = min(dfn, key=lambda p: math.hypot(p["lx"] - elx, p["ay"] - eay), default=None)
        d_own = round(math.hypot(near_own["lx"] - elx, near_own["ay"] - eay), 2) if near_own else None
        d_def = round(math.hypot(near_def["lx"] - elx, near_def["ay"] - eay), 2) if near_def else None
        _, lplist = V.players_at(F[land_i]["tick"])
        lown = [p for p in lplist if p["team"] == team and p["slot"] != V.gk_own
                and p["pid"] != e["playerId"]]
        ldef = [p for p in lplist if p["team"] == V.def_team and p["slot"] != V.gk_def]
        ld_own = round(min((math.hypot(p["lx"] - elx, p["ay"] - eay) for p in lown), default=99), 2)
        ld_def = round(min((math.hypot(p["lx"] - elx, p["ay"] - eay) for p in ldef), default=99), 2)
        days = sorted((p["ay"] for p in dfn), reverse=True)
        line_h = round(halfL - days[3], 2) if len(days) >= 4 else None
        seq = next(((a, b) for a, b in seqs if a <= i <= b), None)
        seq_sec = ft_sec = start_third = passes_before = None
        down_shots, down_xg, shot_5s, down_goals = 0, 0.0, 0, 0
        if seq:
            a, b = seq
            split = FM.apply_setpiece_split(a, b, intervals)
            ob = max(i, split["open_b"])
            seq_sec = round((f["dt"] - F[a]["dt"]) / 4, 2)
            start_third = FM.third_of(V.ball(F[a])[1], halfL)
            kft = next((k for k in range(a, i + 1) if V.ball(F[k])[1] > halfL / 3), None)
            ft_sec = round((f["dt"] - F[kft]["dt"]) / 4, 2) if kft is not None else None
            passes_before = sum(1 for x in M.events if x["team"] == team
                                and a <= x["_i"] < i and x["eventType"] in FM.PASS_TYPES)
            sh = [x for x in M.events if x["team"] == team and i < x["_i"] <= ob
                  and x["eventType"] in FM.SHOT_TYPES]
            down_shots, down_xg = len(sh), round(sum(x.get("_xg") or 0 for x in sh), 4)
            down_goals = sum(x["eventType"] == 1 for x in sh)
            shot_5s = sum(1 for x in sh if (F[x["_i"]]["dt"] - F[land_i]["dt"]) / 4 <= 5)
        completed = e["receiverSlot"] != 255
        out.append(dict(
            date=m["date"], opponent=m["opponent"], beleza=M.beleza,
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
            own_box_n=len(own_box), opp_box_n=len(def_box),
            box_diff=len(own_box) - len(def_box),
            own_box_facing_n=sum(1 for p in own_box if (p["_facing"] or 999) <= 45),
            own_box_run_fwd=any((p["speed_ms"] or 0) > 4.5 and (p["_facing"] or 999) <= 45
                                for p in own_box),
            own_box_max_speed=max((p["speed_ms"] or 0 for p in own_box), default=None),
            line_h_m=line_h,
            kicker_pressure_m=(round(min(math.hypot(p["lx"] - klx, p["ay"] - kay)
                                         for p in dfn), 2) if dfn else None),
            kicker_speed=kicker["speed_ms"] if kicker else None,
            cand_dist_m=d_own, opp_land_dist_m=d_def,
            land_margin_m=round(d_def - d_own, 2) if None not in (d_own, d_def) else None,
            cand_speed=near_own["speed_ms"] if near_own else None,
            cand_facing_deg=near_own["_facing"] if near_own else None,
            cand_nearest_opp_m=(round(min(math.hypot(p["lx"] - near_own["lx"],
                                                     p["ay"] - near_own["ay"]) for p in dfn), 2)
                                if near_own and dfn else None),
            land_own_dist_m=ld_own, land_opp_dist_m=ld_def,
            seq_sec=seq_sec, ft_sec=ft_sec, start_third=start_third,
            passes_before=passes_before,
            score=V.score_state(f),
            down_shots=down_shots, down_xg=down_xg, down_goals=down_goals,
            shot_within_5s=bool(shot_5s),
        ))
    return out


# ------------------------------------------------------------ 全試合
DATA = {lab: dict(records=[], ft=[], crosses=[], diag=collections.Counter())
        for lab in ("ノジマ", "相手")}
match_meta = []
for m in B.collect_matches():
    M = Match(m)
    for f in M.frames:   # FM.landing_frame / max_height（B系前提）への別名（クロス原典と同一）
        rf = M.raw_by_tick.get(f["tick"])
        f["period"], f["displayTick"] = f["per"], f["dt"]
        f["ballZ"] = rf["ballZ"] if rf else 0
        f["_ball"] = (f["blx"], f["bay"])
    match_meta.append(dict(date=m["date"], opponent=m["opponent"], nojima=M.noj,
                           beleza=M.beleza,
                           xg_diag={t: {k: v for k, v in d.items() if k != "delay_frames"}
                                    for t, d in M.xg_diag.items()}))
    for lab, team in (("ノジマ", M.noj), ("相手", M.opp)):
        recs, fts, dg = extract_entries(M, m, team, lab)
        DATA[lab]["records"] += recs
        DATA[lab]["ft"] += fts
        DATA[lab]["diag"].update(dg)
        DATA[lab]["crosses"] += extract_crosses(M, m, team)
    print(m["date"], m["opponent"], "nojima=", M.noj, "beleza=", M.beleza,
          {lab: (len(DATA[lab]["records"]), len(DATA[lab]["crosses"])) for lab in DATA},
          flush=True)

# ------------------------------------------------------------ 再現確認（ノジマ）
_old = json.loads((BASE / "t20-box-entry-method-2026-12-10.json").read_text(encoding="utf-8"))
_oldc = json.loads((BASE / "t20-cross-conditions-f13-subs-2026-12-11.json").read_text(encoding="utf-8"))
NR, NC = DATA["ノジマ"]["records"], DATA["ノジマ"]["crosses"]
NR, NC = _base(NR), _base(NC)   # Q-132: 再現確認は既存9試合分だけ（新規分は DATA 側に残る）
repro = dict(
    entries_new=len(NR), entries_old=len(_old["records"]),
    ft_new=len([r for r in DATA["ノジマ"]["ft"] if r["date"] in BASELINE_DATES]),
    xg_new=round(sum(r["xg"] for r in NR), 3),
    xg_old=round(sum(r["xg"] for r in _old["records"]), 3),
    shots_new=sum(r["shots"] for r in NR), goals_new=sum(r["goals"] for r in NR),
    edge_new=dict(collections.Counter(r["entry_edge"] for r in NR)),
    controlled_new=dict(collections.Counter(r["controlled"] for r in NR)),
    crosses_new=len(NC), crosses_old=len(_oldc["T-20D"]["rows"]),
    crosses_completed_new=sum(c["completed"] for c in NC),
    crosses_completed_old=sum(c["completed"] for c in _oldc["T-20D"]["rows"]),
)
# 明細の主要フィールド照合（seq_id / tick で対応付け）
_fields = ("entry_edge", "what_choice", "what_kick", "controlled", "how_speed_x_facing",
           "how_facing", "when_ft", "when_transition", "where_reception_region",
           "xg", "shots", "goals", "lane", "score_state", "why_line", "own_in_box",
           "opp_in_box", "entrant_pid", "supplier_pid")
_old_by = {r["seq_id"]: r for r in _old["records"]}
_mm = collections.Counter()
for r in NR:
    o = _old_by.get(r["seq_id"])
    if o is None:
        _mm["seq_idなし"] += 1
        continue
    for k in _fields:
        if r.get(k) != o.get(k):
            _mm[k] += 1
repro["entry_field_mismatches"] = dict(_mm)
_oldc_by = {(c["date"], c["tick"]): c for c in _oldc["T-20D"]["rows"]}
_cfields = ("completed", "kick_lane", "kick_depth_m", "forward_m", "height_class",
            "land_margin_m", "seq_sec", "down_xg", "own_box_n", "opp_box_n",
            "line_h_m", "score", "cand_dist_m", "type")
_mm2 = collections.Counter()
for c in NC:
    o = _oldc_by.get((c["date"], c["tick"]))
    if o is None:
        _mm2["tickなし"] += 1
        continue
    for k in _cfields:
        if c.get(k) != o.get(k):
            _mm2[k] += 1
repro["cross_field_mismatches"] = dict(_mm2)
print("REPRO", json.dumps(repro, ensure_ascii=False), flush=True)
assert repro["entries_new"] == 342 and repro["crosses_new"] == 174, repro
assert not _mm and not _mm2, (dict(_mm), dict(_mm2))

# ------------------------------------------------------------ 集計の部品
def agg(rs, denom_n=None, denom_xg=None):
    n = len(rs)
    if not n:
        return dict(n=0)
    xg = sum(r["xg"] for r in rs)
    return dict(
        n=n, share_pct=pct(n, denom_n) if denom_n else None,
        shot_phases=sum(r["shots"] > 0 for r in rs), shots=sum(r["shots"] for r in rs),
        shot_pct=pct(sum(r["shots"] > 0 for r in rs), n),
        xg_total=round(xg, 3),
        xg_share_pct=round(100 * xg / denom_xg, 1) if denom_xg else None,
        xg_per=round(xg / n, 4),
        xg_per_shot=(round(xg / sum(r["shots"] for r in rs), 3)
                     if sum(r["shots"] for r in rs) else None),
        goals=sum(r["goals"] for r in rs), small_sample=n < 20)


def table(rs, field, order=None):
    sub = [r for r in rs if r.get(field) is not None]
    cats = [c for c in (order or []) if any(r[field] == c for r in sub)]
    cats += [c for c, _ in collections.Counter(r[field] for r in sub).most_common()
             if c not in cats]
    dn, dx = len(sub), sum(r["xg"] for r in sub)
    return {c: agg([r for r in sub if r[field] == c], dn, dx) for c in cats}


def eta2(labels, y):
    y = np.asarray(y, float)
    ss_t = float(((y - y.mean()) ** 2).sum())
    if ss_t <= 0:
        return 0.0, 0.0, 0
    ss_b, k = 0.0, 0
    for c in set(labels):
        yy = y[[i for i, l in enumerate(labels) if l == c]]
        ss_b += len(yy) * (yy.mean() - y.mean()) ** 2
        k += 1
    ms_w = (ss_t - ss_b) / max(1, len(y) - k)
    omega = (ss_b - (k - 1) * ms_w) / (ss_t + ms_w) if ss_t + ms_w else 0.0
    return ss_b / ss_t, omega, k


def axis_power(rs, field, reps=2000, seed=20261211):
    sub = [r for r in rs if r.get(field) is not None]
    if len({r[field] for r in sub}) < 2:
        return None
    labels, y = [r[field] for r in sub], [r["xg"] for r in sub]
    obs, om, k = eta2(labels, y)
    rng = random.Random(seed)
    lab, hits = list(labels), 0
    for _ in range(reps):
        rng.shuffle(lab)
        hits += eta2(lab, y)[0] >= obs - 1e-12
    return dict(n=len(sub), categories=k, eta2_pct=round(100 * obs, 1),
                omega2_pct=round(100 * om, 1), perm_p=round((hits + 1) / (reps + 1), 4))


def boot_ratio(a, b, reps=4000, seed=20261211):
    """xG/局面の倍率 a/b と差の局面ブートストラップ区間（試合の固まり無視＝狭め）。"""
    if not a or not b:
        return None
    rng = random.Random(seed)
    ya, yb = [r["xg"] for r in a], [r["xg"] for r in b]
    ratios, diffs = [], []
    for _ in range(reps):
        ma = st.mean(rng.choices(ya, k=len(ya)))
        mb = st.mean(rng.choices(yb, k=len(yb)))
        diffs.append(ma - mb)
        if mb > 0:
            ratios.append(ma / mb)
    q = lambda xs, p: round(sorted(xs)[int(p * (len(xs) - 1))], 4)  # noqa: E731
    return dict(n_a=len(a), n_b=len(b),
                xg_per_a=round(st.mean(ya), 4), xg_per_b=round(st.mean(yb), 4),
                ratio=round(st.mean(ya) / st.mean(yb), 2) if st.mean(yb) else None,
                ratio_ci90=[q(ratios, .05), q(ratios, .95)] if ratios else None,
                diff=round(st.mean(ya) - st.mean(yb), 4),
                diff_ci90=[q(diffs, .05), q(diffs, .95)],
                diff_le0_pct=round(100 * sum(d <= 0 for d in diffs) / reps, 1))


EDGE_ORDER = ["手前側の線から", "側面の線から", "手前側の線と側面の角から",
              "局面開始時すでにエリア内", "直前フレームもエリア内"]
HOW_ORDER = ["走って（4.5m/s超）・前向き", "走らず（4.5m/s以下）・前向き",
             "走らず（4.5m/s以下）・前向きでない", "走って（4.5m/s超）・前向きでない"]
AXES = [("崩しの入口レーン（3レーン）", "lane", False),
        ("何で入れたか（選択時点）", "what_choice", False),
        ("何で・どこから蹴ったか", "what_kick", False),
        ("どの線を越えたか", "entry_edge", False),
        ("進入点（ポケット／中央）", "where_entry_coarse", False),
        ("入口から進入までの時間", "when_ft", False),
        ("トランジション寄りか保持か", "when_transition", False),
        ("エリア内の守備側人数", "why_opp_box", False),
        ("守備ラインの高さ", "why_line", False),
        ("スコア状態", "score_state", False),
        ("受け手・保持者がいたか", "controlled", True)]
AXES_ENTRANT = [("身体の向き（進入瞬間）", "how_facing"),
                ("速度（進入瞬間）", "how_speed"),
                ("速度×向き（進入瞬間）", "how_speed_x_facing"),
                ("受けた場所", "where_reception_region"),
                ("進入者の役割（平均縦位置の代理）", "entrant_role")]


def entry_block(rs, fts):
    ent = [r for r in rs if r["entrant_pid"] is not None]
    front = [r for r in rs if r["entry_edge"] == "手前側の線から"]
    side = [r for r in rs if r["entry_edge"] == "側面の線から"]
    xgs = sorted((r["xg"] for r in rs), reverse=True)
    return dict(
        ft_phases=len(fts),
        ft_by_lane={ln: dict(n=len([f for f in fts if f["lane"] == ln]),
                             box=sum(f["box_excl_flight"] for f in fts if f["lane"] == ln),
                             box_pct=pct(sum(f["box_excl_flight"] for f in fts if f["lane"] == ln),
                                         len([f for f in fts if f["lane"] == ln])))
                    for ln in ("中央", "ハーフスペース", "ワイド")},
        box_arrival_pct_of_ft=pct(len(rs), len(fts)),
        front_edge_per_ft_pct=pct(len(front), len(fts)),
        overall=agg(rs, len(rs), sum(r["xg"] for r in rs)),
        xg_zero_phases=sum(r["xg"] == 0 for r in rs),
        top10_xg_share_pct=(round(100 * sum(xgs[:10]) / sum(xgs), 1) if sum(xgs) else None),
        entry_edge=table(rs, "entry_edge", EDGE_ORDER),
        front_vs_side=boot_ratio(front, side),
        lane=table(rs, "lane", ["中央", "ハーフスペース", "ワイド"]),
        lane_x_edge={ln: table([r for r in rs if r["lane"] == ln], "entry_edge", EDGE_ORDER)
                     for ln in ("中央", "ハーフスペース", "ワイド")},
        edge_x_lane={e: table([r for r in rs if r["entry_edge"] == e], "lane",
                              ["中央", "ハーフスペース", "ワイド"])
                     for e in ("手前側の線から", "側面の線から")},
        what_choice=table(rs, "what_choice", ["パス", "クロス", "運び", "こぼれ・その他", "スローイン"]),
        what_kick=table(rs, "what_kick"),
        what_detail=table(rs, "what_detail"),
        method_completion={k: dict(
            n=len(v := [r for r in rs if r["what_choice"] == k]),
            completed=sum(bool(r["has_receiver"]) for r in v),
            completed_pct=pct(sum(bool(r["has_receiver"]) for r in v), len(v)),
            xg_per_completed=(round(st.mean([r["xg"] for r in v if r["has_receiver"]]), 4)
                              if any(r["has_receiver"] for r in v) else None),
            xg_per_not=(round(st.mean([r["xg"] for r in v if not r["has_receiver"]]), 4)
                        if any(not r["has_receiver"] for r in v) else None))
            for k in ("パス", "クロス")},
        edge_x_method={e: table([r for r in rs if r["entry_edge"] == e], "what_choice",
                                ["パス", "クロス", "運び", "こぼれ・その他", "スローイン"])
                       for e in ("手前側の線から", "側面の線から")},
        controlled=table(rs, "controlled"),
        ball_height=table(rs, "ball_height_class"),
        entrant_n=len(ent),
        how_facing=table(ent, "how_facing"),
        how_speed=table(ent, "how_speed"),
        how_speed_x_facing=table(ent, "how_speed_x_facing", HOW_ORDER),
        run_fwd_vs_run_not=boot_ratio(
            [r for r in ent if r["how_speed_x_facing"] == HOW_ORDER[0]],
            [r for r in ent if r["how_speed_x_facing"] == HOW_ORDER[3]]),
        how_by_method={k: table([r for r in ent if r["what_choice"] == k],
                                "how_speed_x_facing", HOW_ORDER)
                       for k in ("パス", "クロス", "運び")},
        how_facing_reception=table(ent, "how_facing_reception"),
        where_entry=table(rs, "where_entry", ["中央エリア", "左ポケット", "右ポケット"]),
        pathway=table(rs, "pathway"),
        reached_central=table(rs, "reached_central_box"),
        pocket_supply=table(rs, "pocket_supply"),
        reception_region=table(ent, "where_reception_region", ["中央エリア", "ポケット", "エリア外"]),
        reception_depth=table(ent, "where_reception_depth"),
        when_ft=table(rs, "when_ft", ["入口から5秒以内", "入口から5〜15秒", "入口から15秒超"]),
        when_possession=table(rs, "when_possession"),
        when_transition=table(rs, "when_transition"),
        when_match=table(rs, "when_match", ["0〜30分", "30〜60分", "60分以降"]),
        why_def_box=table(rs, "why_opp_box", ["相手3人以下", "相手4〜5人", "相手6人以上"]),
        why_own_box=table(rs, "why_own_box"),
        why_diff=table(rs, "why_diff"),
        why_line=table(rs, "why_line"),
        why_nearest_def=table(ent, "why_nearest_opp"),
        score_state=table(rs, "score_state", ["リード", "同点", "ビハインド"]),
        entrant_role=table(ent, "entrant_role", ["前線寄り", "中盤寄り", "後方寄り", "GK"]),
        supplier_role=table(rs, "supplier_role", ["前線寄り", "中盤寄り", "後方寄り", "GK"]),
        medians={k: dict(all=med([r.get(k) for r in rs]),
                         front=med([r.get(k) for r in front]),
                         side=med([r.get(k) for r in side]))
                 for k in ("def_line_height_m", "own_in_box", "opp_in_box", "box_diff",
                           "seconds_ft_to_box", "seconds_possession_to_box", "minute")},
        front_edge_profile=dict(
            n=len(front),
            when_transition=table(front, "when_transition"),
            when_ft=table(front, "when_ft"),
            why_line=table(front, "why_line"),
            why_def_box=table(front, "why_opp_box"),
            score_state=table(front, "score_state", ["リード", "同点", "ビハインド"]),
            what_kick=table(front, "what_kick"),
            controlled=table(front, "controlled"),
            how_speed_x_facing=table([r for r in front if r["entrant_pid"] is not None],
                                     "how_speed_x_facing", HOW_ORDER),
            kick_side5=table(front, "kick_lane5"),
            where_entry=table(front, "where_entry", ["中央エリア", "左ポケット", "右ポケット"])),
        n_matches=len({f["date"] for f in fts} | {r["date"] for r in rs}),
        xg_per_ft=round(sum(r["xg"] for r in rs) / len(fts), 4) if fts else None,
        entries_per_match=round(len(rs) / max(1, len({f["date"] for f in fts} | {r["date"] for r in rs})), 1),
        front_edge_per_match=round(len(front) / max(1, len({f["date"] for f in fts} | {r["date"] for r in rs})), 1),
        # 分解: 線の差は「通る割合」か「通ったときの価値」か（結果込み、選択時点の軸と分けて読む）
        edge_x_controlled={e: table([r for r in rs if r["entry_edge"] == e], "controlled")
                           for e in ("手前側の線から", "側面の線から")},
        front_vs_side_controlled_only=boot_ratio(
            [r for r in front if r["entrant_pid"] is not None],
            [r for r in side if r["entrant_pid"] is not None]),
        kick_completion={k: dict(
            n=len(v := [r for r in rs if r["what_kick"] == k]),
            completed=sum(bool(r["has_receiver"]) for r in v),
            completed_pct=pct(sum(bool(r["has_receiver"]) for r in v), len(v)),
            xg_per_completed=(round(st.mean([r["xg"] for r in v if r["has_receiver"]]), 4)
                              if any(r["has_receiver"] for r in v) else None))
            for k in sorted({r["what_kick"] for r in rs if r["has_receiver"] is not None})},
        axes={name: dict(**(axis_power(rs, fld) or {}), result_included=res)
              for name, fld, res in AXES},
        axes_entrant={name: axis_power(ent, fld) for name, fld in AXES_ENTRANT},
    )


# ---- クロス条件（原典の条件表・組み合わせをそのまま）
def c_agg(rows):
    n = len(rows)
    if not n:
        return dict(n=0)
    k = sum(c["completed"] for c in rows)
    return dict(n=n, completed=k, completed_pct=pct(k, n),
                shot_5s=sum(c["shot_within_5s"] for c in rows),
                shot_5s_pct=pct(sum(c["shot_within_5s"] for c in rows), n),
                down_xg_per=round(sum(c["down_xg"] for c in rows) / n, 4),
                down_xg_total=round(sum(c["down_xg"] for c in rows), 3),
                down_shots=sum(c["down_shots"] for c in rows),
                down_goals=sum(c["down_goals"] for c in rows))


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
_M_ = lambda c: (c["land_margin_m"] or -99) > 0          # noqa: E731
_C_ = lambda c: c["forward_m"] < 0                       # noqa: E731
_S_ = lambda c: c["seq_sec"] is not None and c["seq_sec"] <= 15   # noqa: E731
COMBOS = {
    "味方が着地点に近い＋折り返し向き": lambda c: _M_(c) and _C_(c),
    "味方が着地点に近いのみ": lambda c: _M_(c) and not _C_(c),
    "折り返し向きのみ": lambda c: _C_(c) and not _M_(c),
    "どちらでもない": lambda c: not _M_(c) and not _C_(c),
    "速い攻撃（保持15秒以内）＋味方が近い": lambda c: _S_(c) and _M_(c),
    "速い攻撃＋折り返し向き": lambda c: _S_(c) and _C_(c),
    "遅い保持（15秒超）で前向きのクロス": lambda c: not _S_(c) and not _C_(c),
    "候補が着地点から4m以内": lambda c: (c["cand_dist_m"] or 99) <= 4,
    "候補が4〜7m": lambda c: 4 < (c["cand_dist_m"] or 99) <= 7,
    "候補が7m超": lambda c: (c["cand_dist_m"] or 0) > 7,
    "ポケットから・速い攻撃": lambda c: c["kick_in_box"] and _S_(c),
    "ポケットから・遅い保持": lambda c: c["kick_in_box"] and not _S_(c),
    "ポケットから・ローボール": lambda c: c["kick_in_box"] and c["height_class"] == "ローボール",
    "ワイドの浅い位置（16.5m超）から即クロス":
        lambda c: c["kick_lane"] == "ワイド" and c["kick_depth_m"] > 16.5
        and (c["ft_sec"] or 99) <= 5,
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


def cross_block(cs):
    wide = [c for c in cs if c["kick_lane"] == "ワイド"]
    return dict(
        overall=c_agg(cs),
        by_type=c_table(cs, lambda c: f'種別{c["type"]}'),
        type_completed={str(t): dict(n=len(v := [c for c in cs if c["type"] == t]),
                                     completed=sum(c["completed"] for c in v))
                        for t in (12, 13, 15, 16)},
        by_kick_lane=c_table(cs, "kick_lane", ["中央", "ハーフスペース", "ワイド"]),
        by_kick_lane_inbox=c_table(cs, lambda c: f'{c["kick_lane"]}・'
                                   + ("エリア内から" if c["kick_in_box"] else "エリア外から")),
        by_depth=c_table(cs, lambda c: band_of(
            c["kick_depth_m"], [6, 11, 16.5, 25],
            ["6m以内", "6〜11m", "11〜16.5m", "16.5〜25m", "25m超"]),
            ["6m以内", "6〜11m", "11〜16.5m", "16.5〜25m", "25m超"]),
        by_height=c_table(cs, "height_class", ["ローボール", "ミドルボール", "ハイボール"]),
        by_opp_box=c_table(cs, lambda c: band_of(c["opp_box_n"], [3, 5],
                           ["3人以下", "4〜5人", "6人以上"]), ["3人以下", "4〜5人", "6人以上"]),
        by_line=c_table(cs, lambda c: band_of(c["line_h_m"], [10, 16.5],
                        ["深い（10m以内）", "エリア付近（10〜16.5m）", "エリアの外（16.5m超）"]),
                        ["深い（10m以内）", "エリア付近（10〜16.5m）", "エリアの外（16.5m超）"]),
        by_forward=c_table(cs, lambda c: ("折り返し向き（手前へ）" if c["forward_m"] < 0 else
                           "ほぼ横（0〜5m前）" if c["forward_m"] <= 5 else "前へ（5m超）"),
                           ["折り返し向き（手前へ）", "ほぼ横（0〜5m前）", "前へ（5m超）"]),
        by_end_depth=c_table(cs, lambda c: band_of(c["end_depth_m"], [0, 6, 11, 16.5],
                             ["ゴールライン外", "6m以内", "6〜11m", "11〜16.5m", "エリア手前"]),
                             ["ゴールライン外", "6m以内", "6〜11m", "11〜16.5m", "エリア手前"]),
        by_land_margin=c_table(cs, lambda c: band_of(
            c["land_margin_m"], [-3, 0, 3],
            ["相手が3m超近い", "相手が近い（3m以内）", "味方が近い（3m以内）", "味方が3m超近い"]),
            ["相手が3m超近い", "相手が近い（3m以内）", "味方が近い（3m以内）", "味方が3m超近い"]),
        by_score=c_table(cs, "score", ["リード", "同点", "ビハインド"]),
        conditions_all=condition_rows(cs),
        conditions_wide=condition_rows(wide),
        wide_overall=c_agg(wide),
        combos={k: c_agg([c for c in cs if fn(c)]) for k, fn in COMBOS.items()},
        value_when_completed=dict(
            completed=c_agg([c for c in cs if c["completed"]]),
            not_completed=c_agg([c for c in cs if not c["completed"]]),
            note="down_xg は同一局面のその後のシュートxG合計（シュート単位帰属）。"
                 "1局面に複数クロスがあると重複しうる集中場所の指標で因果ではない"),
        medians_completed_vs_not={
            k: dict(completed=med([c[k] for c in cs if c["completed"]]),
                    not_completed=med([c[k] for c in cs if not c["completed"]]))
            for k in ("kick_depth_m", "height_m", "own_box_n", "opp_box_n", "line_h_m",
                      "seq_sec", "forward_m", "end_depth_m", "land_margin_m",
                      "cand_dist_m", "flight_sec")},
        no_seq=sum(c["seq_sec"] is None for c in cs),
    )


out = dict(
    title="T-20 相手側対照（エリア進入5W1H＋クロス条件、2026-12-11）",
    definition=dict(
        entries="t20-box-entry-method-2026-12-10.py と同一（セットプレー除外区間方式、"
                "ファイナルサード到達局面のうち弾道を除いたエリア到達、1局面の最初の進入、"
                "運び=最寄り自軍2.0m以内、前向き=45度以内、走って=4.5m/s超）。"
                "チームを引数化し、相手は座標・身体の向きを180度回転して攻撃チーム基準に写した",
        crosses="t20-cross-conditions-f13-subs-2026-12-11.py 仮説Dと同一（オープンプレー"
                "全クロス種別12/13/15/16、通った=受け手記録あり、着地=FM.landing_frame、"
                "下流xG=同一局面のその後のシュートxG・重複しうる）",
        role_proxy="Whoの役割は、その試合・そのチームの平均縦位置の順位による代理"
                   "（フィールド上位3人=前線寄り、次の4人=中盤寄り、残り=後方寄り、GK別枠）",
        score="スコア状態は攻撃チーム基準（相手の「リード」＝相手がリード）",
        beleza="ベレーザ戦は2029-09-16・2029-10-20の2試合"),
    reproduction_nojima=repro,
    matches=match_meta,
    teams={},
)
for lab in ("ノジマ", "相手"):
    rs, fts, cs = DATA[lab]["records"], DATA[lab]["ft"], DATA[lab]["crosses"]
    strata = {}
    for sname, fn in (("全9試合", lambda r: True),
                      ("ベレーザ戦2試合", lambda r: r["beleza"]),
                      ("ベレーザ以外7試合", lambda r: not r["beleza"])):
        strata[sname] = dict(
            entries=entry_block([r for r in rs if fn(r)], [f for f in fts if fn(f)]),
            crosses=cross_block([c for c in cs if fn(c)]))
    out["teams"][lab] = dict(
        diag=dict(DATA[lab]["diag"]),
        per_match={mm["date"]: dict(
            opponent=mm["opponent"], beleza=mm["beleza"],
            ft=len([f for f in fts if f["date"] == mm["date"]]),
            entries=agg([r for r in rs if r["date"] == mm["date"]]),
            front_edge=agg([r for r in rs if r["date"] == mm["date"]
                            and r["entry_edge"] == "手前側の線から"]),
            side_edge=agg([r for r in rs if r["date"] == mm["date"]
                           and r["entry_edge"] == "側面の線から"]),
            crosses=c_agg([c for c in cs if c["date"] == mm["date"]]))
            for mm in match_meta},
        strata=strata,
        records=rs, cross_rows=cs, ft_rows=fts)

# 守備側の集中: 相手の被xG上位局面の形
_opp = sorted(DATA["相手"]["records"], key=lambda r: -r["xg"])
out["opponent_top_xg_phases"] = [
    {k: r.get(k) for k in ("date", "opponent", "beleza", "minute", "xg", "shots", "goals",
                           "entry_edge", "what_kick", "controlled", "how_speed_x_facing",
                           "when_transition", "why_line", "opp_in_box", "own_in_box",
                           "where_reception_region", "score_state", "lane")}
    for r in _opp[:15]]
out["opponent_goals_phases"] = [
    {k: r.get(k) for k in ("date", "opponent", "minute", "xg", "shots", "goals",
                           "entry_edge", "what_kick", "controlled", "how_speed_x_facing",
                           "when_transition", "why_line", "where_reception_region", "lane")}
    for r in DATA["相手"]["records"] if r["goals"]]

(BASE / "t20-opponent-contrast-2026-12-11.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

# ------------------------------------------------------------ 図（JSONの数字のみ）
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
    if pathlib.Path(p).exists():
        font_manager.fontManager.addfont(p)
        plt.rcParams["font.family"] = "Noto Sans CJK JP"
        break
NAVY, TEAL, RUST, GREY, GOLD = "#1f3557", "#1b8a7a", "#c1553b", "#8a8f98", "#c49363"
COL = {"ノジマ": TEAL, "相手": RUST}
E = {lab: out["teams"][lab]["strata"]["全9試合"]["entries"] for lab in COL}
C = {lab: out["teams"][lab]["strata"]["全9試合"]["crosses"] for lab in COL}


def paired(ax, labels, getter, fmt="{:.3f}", xlabel=""):
    ys = list(range(len(labels)))[::-1]
    for y, (key, lab) in zip(ys, labels):
        for j, team in enumerate(("ノジマ", "相手")):
            v, n = getter(team, key)
            if v is None:
                continue
            yy = y + (0.19 if j == 0 else -0.19)
            ax.barh(yy, v, height=.36, color=COL[team],
                    label=team if y == ys[0] else None)
            ax.text(v * 1.02 + (ax.get_xlim()[1] * 0.004), yy,
                    f"{fmt.format(v)}（n={n}）", va="center", fontsize=8.5)
    ax.set_yticks(ys)
    ax.set_yticklabels([l for _, l in labels], fontsize=9.5)
    ax.set_xlabel(xlabel, fontsize=9)
    ax.margins(x=.32)


fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.9))
fig.suptitle(
    f"T-20 相手側対照1 エリア進入（弾道を除く到達、ノジマ{E['ノジマ']['overall']['n']}局面／"
    f"相手{E['相手']['overall']['n']}局面、9試合・オープンプレー）",
    fontsize=13, color=NAVY, weight="bold")
paired(axes[0],
       [("手前側の線から", "手前側の線から"), ("側面の線から", "側面の線から"),
        ("手前側の線と側面の角から", "角から"), ("局面開始時すでにエリア内", "開始時すでに内")],
       lambda t, k: (E[t]["entry_edge"].get(k, {}).get("xg_per"),
                     E[t]["entry_edge"].get(k, {}).get("n", 0)),
       xlabel="xG／局面")
axes[0].set_title("どの線を越えたか", fontsize=11)
paired(axes[1],
       [(HOW_ORDER[0], "走って・前向き"), (HOW_ORDER[1], "走らず・前向き"),
        (HOW_ORDER[2], "走らず・前向きでない"), (HOW_ORDER[3], "走って・前向きでない")],
       lambda t, k: (E[t]["how_speed_x_facing"].get(k, {}).get("xg_per"),
                     E[t]["how_speed_x_facing"].get(k, {}).get("n", 0)),
       xlabel="xG／局面（進入者ありのみ）")
axes[1].set_title(f"速度×向き（進入者 ノジマ{E['ノジマ']['entrant_n']}／相手{E['相手']['entrant_n']}局面）",
                  fontsize=11)
paired(axes[2],
       [("パス（中央から）", "パス・中央から"), ("パス（ハーフスペースから）", "パス・ハーフスペースから"),
        ("パス（ワイドから）", "パス・ワイドから"), ("クロス（ワイドから）", "クロス・ワイドから"),
        ("運び", "運び"), ("こぼれ・その他", "こぼれ・その他")],
       lambda t, k: (E[t]["what_kick"].get(k, {}).get("xg_per"),
                     E[t]["what_kick"].get(k, {}).get("n", 0)),
       xlabel="xG／局面")
axes[2].set_title("何で・どこから入れたか", fontsize=11)
axes[0].legend(fontsize=9, loc="lower right", frameon=False)
for ax in axes:
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", alpha=.18)
fig.tight_layout(rect=(0, 0, 1, .92))
fig.savefig(BASE / "t20-opponent-contrast-2026-12-11-fig1.png", dpi=170)
plt.close(fig)

CONDS_FIG = [
    ("着地点に味方のほうが近い（蹴った時点）", "着地点に味方が近い"),
    ("折り返し向き（着地が蹴った場所より手前）", "折り返し向き"),
    ("保持15秒以内（速い攻撃）", "速い攻撃（保持15秒以内）"),
    ("ローボール（最高点0.6m未満）", "ローボール"),
    ("深い位置から（16.5m以内）", "深い位置から"),
    ("エリア内に走って前向きの味方がいる", "エリア内に走って前向き"),
    ("エリア内の味方3人以上", "エリア内の味方3人以上"),
    ("候補が前向き（45度以内）", "候補が前向き"),
]
fig, axes = plt.subplots(1, 3, figsize=(14.5, 5.0))
fig.suptitle(
    f"T-20 相手側対照2 クロスが通る条件（オープンプレー全クロス ノジマ{C['ノジマ']['overall']['n']}本・"
    f"通った{C['ノジマ']['overall']['completed']}本／相手{C['相手']['overall']['n']}本・"
    f"通った{C['相手']['overall']['completed']}本）",
    fontsize=13, color=NAVY, weight="bold")
for ax, team in zip(axes[:2], ("ノジマ", "相手")):
    ys = list(range(len(CONDS_FIG)))[::-1]
    for y, (key, lab) in zip(ys, CONDS_FIG):
        v = C[team]["conditions_all"][key]
        for dy, side, col in ((.19, "yes", COL[team]), (-.19, "no", GREY)):
            if not v[side].get("n"):
                continue
            ax.barh(y + dy, v[side]["completed_pct"], height=.36, color=col)
            ax.text(v[side]["completed_pct"] + .7, y + dy,
                    f"{v[side]['completed']}/{v[side]['n']}", va="center", fontsize=8.5)
    ax.set_yticks(ys)
    ax.set_yticklabels([l for _, l in CONDS_FIG], fontsize=9.5)
    ax.set_xlabel("通った割合%（色＝条件あり／灰＝条件なし）", fontsize=9)
    ax.set_title(f"{team}のクロス（分母{C[team]['overall']['n']}本）", fontsize=11)
    ax.set_xlim(0, 42)   # ノジマ／相手で同じ尺度
paired(axes[2],
       [("速い攻撃（保持15秒以内）＋味方が近い", "速い攻撃＋味方が近い"),
        ("味方が着地点に近い＋折り返し向き", "味方が近い＋折り返し"),
        ("どちらでもない", "近さも折り返しもない"),
        ("遅い保持（15秒超）で前向きのクロス", "遅い保持で前向き"),
        ("ポケットから・速い攻撃", "ポケットから・速い"),
        ("ポケットから・遅い保持", "ポケットから・遅い")],
       lambda t, k: (C[t]["combos"].get(k, {}).get("completed_pct"),
                     C[t]["combos"].get(k, {}).get("n", 0)),
       fmt="{:.1f}%", xlabel="通った割合%")
axes[2].set_title("組み合わせ（緑＝ノジマ／赤＝相手）", fontsize=11)
for ax in axes:
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", alpha=.18)
fig.tight_layout(rect=(0, 0, 1, .92))
fig.savefig(BASE / "t20-opponent-contrast-2026-12-11-fig2.png", dpi=170)
plt.close(fig)

brief = {lab: {s: dict(entries={k: v for k, v in d["entries"].items()},
                       crosses={k: v for k, v in d["crosses"].items()
                                if k != "conditions_wide"})
               for s, d in out["teams"][lab]["strata"].items()} for lab in COL}
print(json.dumps(dict(per_match={lab: out["teams"][lab]["per_match"] for lab in COL},
                      brief=brief,
                      top=out["opponent_top_xg_phases"],
                      goals=out["opponent_goals_phases"]),
                 ensure_ascii=False, indent=1))

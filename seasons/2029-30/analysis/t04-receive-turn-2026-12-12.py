#!/usr/bin/env python3
"""T-04 仮説Cへの反論検証（2026-12-12、ユーザー指摘）。

問い: 候補が蹴った時点で前を向いていなくても、ボールが実際に届けば
ボールコントロールで前を向いて前進できるのではないか。

事前に固定する物差し:
- 身体の向きは FORMAT.md 第9節9の約束どおり、身体ベクトルと
  「その選手の位置から相手ゴール中央への方向」の角度。
  前向き=45度以内／横向き=45度超135度以内／後ろ向き=135度超。
- 受領は完了パス（種別7）の completionTick フレーム。受け手は receiverId。
- 観察窓は受領から2秒以内、ただし受け手本人の次の記録ボール行動
  （パス／クロス／シュート／クリア等）が先に来ればそこで止める。
- 「前を向けた」= 窓内に身体の向きが45度以内へ入ること。
- 「前進」= 窓内に受け手の縦位置が最大で2m以上前へ動くこと、または
  次の行動の行き先が開始点より2m超前であること。両方を分けて出す。
- 下流は受領時点から同じ保持局面の終わりまでで、ファイナルサード到達と
  シュートを見る（受領前に既にファイナルサードにいた分は数えない）。

母数は2層:
A. T-04の候補へ直行した12局面（つながった7／失われた5）。
   失われた5局面は実際に受けていないので、ターンの母数には入れない。
B. F-05と同じ奪回854局面のうち、1本目が完了パス（種別7）だった局面。
   F-05の既存集計（854局面・1本目あり713局面）を再現してから足す。

出力: t04-receive-turn-2026-12-12.json / .md
"""
import collections
import json
import math
import pathlib
import statistics as st
import sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
import build_cross_ledger as B  # noqa: E402

PASS_TYPES = (7, 8, 10, 11)
CROSS_TYPES = (12, 13, 15, 16)
SHOT_TYPES = (1, 2, 3, 4, 5)
BALL_TYPES = PASS_TYPES + CROSS_TYPES + SHOT_TYPES + (24,)
THROW_IN_BIT = 8

GATES = json.loads((BASE / "nightly-gates-t04-t09-2026-12-10.json").read_text(encoding="utf-8"))
DOWN = json.loads((BASE / "downstream-t09-t04-f13-2026-12-11.json").read_text(encoding="utf-8"))


def pct(k, n):
    return round(100 * k / n, 1) if n else None


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), 2) if xs else None


def mean(xs):
    xs = [x for x in xs if x is not None]
    return round(st.mean(xs), 2) if xs else None


def facing_class(deg):
    if deg is None:
        return "不明"
    return "前向き" if deg <= 45 else "横向き" if deg <= 135 else "後ろ向き"


class Match:
    def __init__(self, m):
        self.m = m
        self.date = m["date"]
        self.opponent = m["opponent"]
        self.noj = m["nojima"]
        self.opp = "away" if self.noj == "home" else "home"
        self.sign = 1 if self.noj == "home" else -1
        raw_frames, raw_events = B.parse(m["path"])
        self.frames = [f for f in raw_frames if f["period"] < 3]
        B.ORIENT.clear()
        for period in (1, 2):
            ys = [p[5] for f in self.frames[::200] if f["period"] == period
                  for p in f["players"] if p[0] == 0 and p[4]]
            if ys:
                B.ORIENT[period] = -1 if sum(ys) / len(ys) > 0 else 1
        self.orient = dict(B.ORIENT)
        self.halfL = self.frames[-1]["halfL"] or 50.325
        self.by_tick = {f["tick"]: i for i, f in enumerate(self.frames)}
        # 保持セグメント（F-05と同一: possession=None は直前継続）
        self.segs = []          # [start, end, team]
        self.frame_seg = []
        cur = None
        prev_key = None
        for i, f in enumerate(self.frames):
            if f["possession"] is not None:
                cur = f["possession"]
            key = (cur, f["period"])
            if i == 0 or key != prev_key:
                self.segs.append([i, i, cur])
            else:
                self.segs[-1][1] = i
            self.frame_seg.append(len(self.segs) - 1)
            prev_key = key
        # イベントへ変換座標とフレーム番号を付ける
        self.events = []
        for e in raw_events:
            if e["tick"] not in self.by_tick:
                continue
            i = self.by_tick[e["tick"]]
            f = self.frames[i]
            lx, ay = self.conv(f["period"], e["lat"], e["lon"])
            if e["traj"]:
                elx, eay = self.conv(f["period"], e["traj"][-1][0], e["traj"][-1][1])
            else:
                elx, eay = lx, ay
            ci = self.by_tick.get(e["completionTick"])
            self.events.append(dict(
                idx=e["eventIndex"], type=e["eventType"], flags=e["flags"],
                team=e["team"], tick=e["tick"], comp_tick=e["completionTick"],
                frame=i, comp_frame=ci, pid=e["playerId"], rid=e["receiverId"],
                slot=e["playerSlot"], rslot=e["receiverSlot"],
                lx=lx, ay=ay, elx=elx, eay=eay))
        self.events.sort(key=lambda e: (e["frame"], e["tick"], e["idx"]))

    def conv(self, period, x, y):
        s = self.orient.get(period, -1 if period == 1 else 1)
        lx, ay = (-s * x, s * y)
        return self.sign * lx, self.sign * ay

    def player_at(self, frame_i, pid):
        for p in self.frames[frame_i]["players"]:
            if p[1] == pid and p[4]:
                return p
        return None

    def player_state(self, frame_i, pid):
        f = self.frames[frame_i]
        p = self.player_at(frame_i, pid)
        if p is None:
            return None
        lx, ay = self.conv(f["period"], p[3], p[5])
        ang = p[6] if len(p) > 6 else 361
        facing = None
        if ang is not None and ang < 361:
            s = self.orient.get(f["period"], -1 if f["period"] == 1 else 1)
            th = math.radians(ang)
            bv = (self.sign * (-s * math.sin(th)), self.sign * (s * math.cos(th)))
            gv = (-lx, self.halfL - ay)
            n = math.hypot(*gv)
            if n > 1e-9:
                c = max(-1.0, min(1.0, (bv[0] * gv[0] + bv[1] * gv[1]) / n))
                facing = round(math.degrees(math.acos(c)), 1)
        return dict(lx=round(lx, 2), ay=round(ay, 2), angle_raw=ang, facing_goal_deg=facing)

    def nearest_opp_m(self, frame_i, pid):
        f = self.frames[frame_i]
        me = self.player_state(frame_i, pid)
        if me is None:
            return None
        ds = []
        for p in f["players"]:
            if not p[4] or p[2] != self.opp or p[0] in (0, 18):
                continue
            lx, ay = self.conv(f["period"], p[3], p[5])
            ds.append(math.hypot(lx - me["lx"], ay - me["ay"]))
        return round(min(ds), 2) if ds else None

    def ball_ay(self, frame_i):
        f = self.frames[frame_i]
        return self.conv(f["period"], f["ballX"] / 100, f["ballY"] / 100)[1]


def measure_reception(M, ev):
    """完了パス ev の受領を測る。測れない場合は理由つきで None。"""
    if ev["type"] != 7 or ev["comp_frame"] is None:
        return None, "完了パスでない／完了フレームなし"
    ri = ev["comp_frame"]
    pid = ev["rid"]
    st0 = M.player_state(ri, pid)
    if st0 is None:
        return None, "受領フレームに受け手がいない"
    seg_id = M.frame_seg[ri]
    seg = M.segs[seg_id]
    if seg[2] != M.noj:
        return None, "受領フレームがノジマ保持局面でない"
    seg_start, seg_end, _ = seg
    rec_dt = M.frames[ri]["displayTick"]
    # 受け手本人の次の記録ボール行動（同じ局面内）
    nxt = next((e for e in M.events
                if e["frame"] > ri and e["frame"] <= seg_end
                and e["team"] == M.noj and e["pid"] == pid and e["type"] in BALL_TYPES), None)
    cap_end = ri
    while cap_end + 1 <= seg_end and M.frames[cap_end + 1]["displayTick"] <= rec_dt + 8:
        cap_end += 1
    end = cap_end
    if nxt is not None and nxt["frame"] <= cap_end:
        end = nxt["frame"]
    # 窓内の身体の向きと縦移動
    facings, ays, dts = [], [], []
    for j in range(ri, end + 1):
        s = M.player_state(j, pid)
        if s is None:
            continue
        facings.append(s["facing_goal_deg"])
        ays.append(s["ay"])
        dts.append(M.frames[j]["displayTick"])
    turned = any(x is not None and x <= 45 for x in facings)
    turn_sec = None
    for x, dt in zip(facings, dts):
        if x is not None and x <= 45:
            turn_sec = round((dt - rec_dt) / 4, 2)
            break
    gain_max = round(max(ays) - ays[0], 2) if ays else None
    gain_end = round(ays[-1] - ays[0], 2) if ays else None
    # 0.5秒窓の前方速度成分の最大
    max_fwd_speed = None
    for a in range(len(ays)):
        for b in range(a + 1, len(ays)):
            if dts[b] - dts[a] >= 2:
                v = (ays[b] - ays[a]) / ((dts[b] - dts[a]) / 4)
                max_fwd_speed = v if max_fwd_speed is None else max(max_fwd_speed, v)
                break
    # 移動方向（変位0.5m以上のときだけ）
    heading_deg = None
    if len(ays) >= 2:
        s0 = M.player_state(ri, pid)
        s1 = M.player_state(end, pid)
        if s0 and s1:
            vx, vy = s1["lx"] - s0["lx"], s1["ay"] - s0["ay"]
            if math.hypot(vx, vy) >= 0.5:
                gv = (-s0["lx"], M.halfL - s0["ay"])
                n = math.hypot(*gv)
                c = max(-1.0, min(1.0, (vx * gv[0] + vy * gv[1]) / (math.hypot(vx, vy) * n)))
                heading_deg = round(math.degrees(math.acos(c)), 1)
    # 次の行動
    nxt_info = None
    if nxt is not None:
        gain = round(nxt["eay"] - nxt["ay"], 2)
        nxt_info = dict(
            type=nxt["type"], sec_after=round((M.frames[nxt["frame"]]["displayTick"] - rec_dt) / 4, 2),
            gain_m=gain,
            direction=("前" if gain > 2 else "後ろ" if gain < -2 else "横"),
            completed=(nxt["type"] == 7) if nxt["type"] in PASS_TYPES else None,
            is_shot=nxt["type"] in SHOT_TYPES, is_cross=nxt["type"] in CROSS_TYPES,
            is_clear=nxt["type"] == 24)
    moved_forward = bool(gain_max is not None and gain_max >= 2)
    action_forward = bool(nxt_info and nxt_info["direction"] == "前")
    progressed = bool(moved_forward or action_forward)
    # 下流（受領から局面終了まで）
    reach_final = any(M.ball_ay(j) > M.halfL / 3 for j in range(ri, seg_end + 1))
    shots_after = [e for e in M.events if e["team"] == M.noj and e["type"] in SHOT_TYPES
                   and ri <= e["frame"] <= seg_end]
    seg_remain_sec = round((M.frames[seg_end]["displayTick"] - rec_dt) / 4, 2)
    retained_2s = bool(seg_remain_sec > 2 or (nxt_info and nxt_info["sec_after"] <= 2
                                             and (nxt_info["completed"] or nxt_info["is_shot"])))
    action_failed = bool(nxt_info and nxt_info["completed"] is False)
    row = dict(
        date=M.date, opponent=M.opponent, minute=round(rec_dt / 240, 1),
        receiver_pid=pid, receiver_slot=ev["rslot"],
        pass_type=ev["type"], pass_gain_m=round(ev["eay"] - ev["ay"], 2),
        pass_dist_m=round(math.hypot(ev["elx"] - ev["lx"], ev["eay"] - ev["ay"]), 2),
        reception=dict(lx=st0["lx"], ay=st0["ay"], facing_goal_deg=st0["facing_goal_deg"],
                       facing_class=facing_class(st0["facing_goal_deg"]),
                       nearest_opp_m=M.nearest_opp_m(ri, pid),
                       third=("ファイナルサード" if st0["ay"] > M.halfL / 3 else
                              "自陣サード" if st0["ay"] < -M.halfL / 3 else "ミドルサード")),
        window_sec=round((M.frames[end]["displayTick"] - rec_dt) / 4, 2),
        turned_front=turned, turn_sec=turn_sec,
        min_facing_deg=min((x for x in facings if x is not None), default=None),
        gain_max_m=gain_max, gain_end_m=gain_end,
        heading_goal_deg=heading_deg,
        max_forward_speed_mps=round(max_fwd_speed, 2) if max_fwd_speed is not None else None,
        moved_forward_2m=moved_forward, next_action=nxt_info,
        action_forward=action_forward, progressed=progressed,
        turned_and_progressed=bool(turned and progressed),
        retained_2s=retained_2s, action_failed=action_failed,
        reach_final_after=reached if False else reach_final,
        shots_after=len(shots_after), seg_remain_sec=seg_remain_sec)
    return row, None


def agg(rows):
    n = len(rows)
    if not n:
        return dict(n=0)
    return dict(
        n=n,
        turned_front=sum(r["turned_front"] for r in rows),
        turned_front_pct=pct(sum(r["turned_front"] for r in rows), n),
        moved_forward_2m=sum(r["moved_forward_2m"] for r in rows),
        moved_forward_pct=pct(sum(r["moved_forward_2m"] for r in rows), n),
        action_forward=sum(r["action_forward"] for r in rows),
        progressed=sum(r["progressed"] for r in rows),
        progressed_pct=pct(sum(r["progressed"] for r in rows), n),
        turned_and_progressed=sum(r["turned_and_progressed"] for r in rows),
        turned_and_progressed_pct=pct(sum(r["turned_and_progressed"] for r in rows), n),
        retained_2s=sum(r["retained_2s"] for r in rows),
        retained_2s_pct=pct(sum(r["retained_2s"] for r in rows), n),
        action_failed=sum(r["action_failed"] for r in rows),
        reach_final_after=sum(r["reach_final_after"] for r in rows),
        reach_final_pct=pct(sum(r["reach_final_after"] for r in rows), n),
        shot_seqs=sum(r["shots_after"] > 0 for r in rows),
        shot_pct=pct(sum(r["shots_after"] > 0 for r in rows), n),
        shots=sum(r["shots_after"] for r in rows),
        gain_max_med=med([r["gain_max_m"] for r in rows]),
        turn_sec_med=med([r["turn_sec"] for r in rows if r["turned_front"]]),
        nearest_opp_med=med([r["reception"]["nearest_opp_m"] for r in rows]),
        window_sec_med=med([r["window_sec"] for r in rows]))


def by_class(rows):
    return {c: agg([r for r in rows if r["reception"]["facing_class"] == c])
            for c in ("前向き", "横向き", "後ろ向き", "不明")}


def main():
    matches = {}
    for m in B.collect_matches():
        M = Match(m)
        matches[m["date"]] = M
        print(m["date"], m["opponent"], "frames", len(M.frames), "events", len(M.events), flush=True)

    # ---------- B. F-05 奪回局面の1本目（完了パス）
    f05_rows, f05_scope = [], collections.Counter()
    for date, M in matches.items():
        for si, (a, b, team) in enumerate(M.segs):
            if team != M.noj or si == 0:
                continue
            prev = M.segs[si - 1]
            if prev[2] != M.opp or M.frames[prev[0]]["period"] != M.frames[a]["period"]:
                continue
            f05_scope["regains"] += 1
            seg_evs = [e for e in M.events if a <= e["frame"] <= b and e["team"] == M.noj
                       and e["type"] in PASS_TYPES + CROSS_TYPES and not (e["flags"] & THROW_IN_BIT)]
            if not seg_evs:
                continue
            f05_scope["with_first"] += 1
            first = seg_evs[0]
            if first["type"] != 7:
                f05_scope["first_not_completed_pass"] += 1
                continue
            row, why = measure_reception(M, first)
            if row is None:
                f05_scope[f"unmeasured:{why}"] += 1
                continue
            f05_scope["measured"] += 1
            row["first_pass_gain_m"] = row["pass_gain_m"]
            f05_rows.append(row)
    print("F-05 scope", dict(f05_scope), flush=True)

    # ---------- A. T-04 候補へ直行
    down_rows = {(r["date"], r["minute"], r["group"]): r for r in DOWN["T-04"]["rows"]}
    t04_rows, t04_attempts = [], []
    for s in GATES["detail"]["box_seqs"]:
        fd = s.get("first_distribution")
        if not s.get("exit_candidate") or not fd:
            continue
        if not fd.get("landing_within5m_candidate"):
            continue
        M = matches[s["date"]]
        ev = next((e for e in M.events if e["tick"] == fd["tick"] and e["pid"] == fd["actor_pid"]), None)
        base = dict(date=s["date"], opponent=s["opponent"], minute=s["minute"],
                    actor=fd["actor"], type=fd["type"],
                    receiver_recorded=fd.get("receiver"), receiver_pid=fd.get("receiver_pid"),
                    candidates_at_kick=[c["name"] for c in s.get("candidates_at_kick", [])])
        if fd["type"] != 7 or ev is None or not fd.get("to_candidate_receiver"):
            base["received"] = False
            t04_attempts.append(base)
            continue
        row, why = measure_reception(M, ev)
        if row is None:
            base["received"] = False
            base["unmeasured"] = why
            t04_attempts.append(base)
            continue
        base["received"] = True
        dkey = next((k for k in down_rows if k[0] == s["date"] and abs(k[1] - s["minute"]) < 0.11
                     and down_rows[k].get("receiver") == fd.get("receiver")), None)
        if dkey:
            d = down_rows[dkey]
            row["downstream_existing"] = dict(reach_final=d.get("reach_final"), box=d.get("box"),
                                               shots=d.get("shots"), xg=d.get("xg"))
        row.update(receiver_name=fd.get("receiver"), actor=fd["actor"])
        t04_rows.append(row)
        t04_attempts.append(base)

    out = dict(
        definitions=dict(
            facing="身体ベクトルと相手ゴール中央への方向の角度。前向き45度以内／横向き45度超135度以内／後ろ向き135度超（FORMAT.md第9節9）",
            window="受領（完了パスのcompletionTickフレーム）から2秒以内、受け手本人の次の記録ボール行動が先ならそこまで",
            turned_front="窓内に身体の向きが45度以内へ入る",
            progressed="窓内に受け手の縦位置が最大2m以上前進、または次の行動の行き先が2m超前",
            downstream="受領から同じ保持局面の終了まで。ファイナルサード到達とシュート"),
        f05=dict(scope=dict(f05_scope), all=agg(f05_rows), by_reception_facing=by_class(f05_rows),
                 by_facing_and_third={
                     t: {c: agg([r for r in f05_rows if r["reception"]["third"] == t
                                 and r["reception"]["facing_class"] == c])
                         for c in ("前向き", "横向き", "後ろ向き")}
                     for t in ("自陣サード", "ミドルサード", "ファイナルサード")},
                 rows=f05_rows),
        t04=dict(attempts=t04_attempts, measured=agg(t04_rows),
                 by_reception_facing=by_class(t04_rows), rows=t04_rows))
    (BASE / "t04-receive-turn-2026-12-12.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(dict(f05_scope=dict(f05_scope), f05_all=out["f05"]["all"],
                          f05_by=out["f05"]["by_reception_facing"],
                          t04_attempts=len(t04_attempts), t04_measured=out["t04"]["measured"],
                          t04_by=out["t04"]["by_reception_facing"]), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""新規現象スキャン（2026-12-11）: 局面別（4局面＋セットプレー）×ゾーン別。

全9試合フルスキャン。既存17件（unresolved-items-2026-12-09.md 最新版）・
10項目（phenomenon-10-items-index-2026-12-09.md）・T-20深掘りと重ならない
未カバー寄りの観点だけを、分母つきで機械集計する。クロス偏重は避ける。

事前に固定した観点（結果を見る前に定義）:
 A 守備トランジション: 相手保持局面のうち、直前のノジマ局面が2秒以内に
   終わり、開始3秒以内に再開イベント（スローイン flags8／FK16／
   コーナー64／flags32）が無いもの＝オープンプレーでの喪失。
   喪失ゾーン（ノジマ基準サード×レーン）別に、喪失後15秒以内の
   相手ファイナルサード到達・エリア到達（弾道を除く）・被シュート・xG、
   5秒以内の取り返し（相手局面が5秒以内に終わる）、喪失直前5秒以内の
   自軍シュート有無の層別。鏡像（ノジマの攻撃トランジション）も同条件。
   窓の数字は局面をまたぐ場合も数える集中場所の指標で、因果ではない
   （FORMAT.md第9節7）。ただし15秒窓は喪失局面ごとに1つで、局面同士が
   15秒以内に並ぶ場合は同じシュートを2つの窓が数えうるため、重複数を診断に出す。
 B 非保持ブロックの出口: 相手オープンプレー局面（セットプレー除外区間方式で
   切った残り）のうち自陣サードへ入ったものについて、エリア到達の有無×
   自陣サード入口レーン別に、局面の結末（シュート／コーナー・FKを取られた／
   その他で終了）と継続時間を数える。T-04（エリア内254局面の受け手）・
   F-15（ファイナルサード開始）とは母数が違う（自陣サードへ運び込まれた局面）。
 C スローイン（flags8）: 両チーム、サード別に、投げ入れ後10秒時点で
   同じチームが保持している割合・10秒以内の喪失・30秒以内のシュート。
   投げ入れ方向（前／後ろ、軌跡の縦差2m）は補助。
 D ファウルで止まった局面: FK（flags16）イベントを、蹴る側×ゾーン別に数え、
   FKの直前10秒以内に蹴る側が保持を取り直していたか（トランジションを
   ファウルで止めた形か）と、FK後30秒以内のシュートを数える。
 E 相手セットプレーのこぼれ: 相手コーナー（64）／FK（16）の後、
   10秒以内にノジマのクリア等（種別24）が出たものについて、その後の
   最初のボールイベントのチーム（着地基準の主物差し）と、セットプレー後
   20秒以内の被シュート本数（1本目／2本目以降）を数える。セットプレーを
   含める集計である（対象そのものがセットプレーのため。第9節4の明記）。
 F シュートのこぼれとその直後: 得点でないシュート（種別2〜5）の後10秒以内の
   同チーム再シュート、15秒以内の相手シュートを、両チーム・シュートゾーン
   （エリア内／外）別に数える。
 G 再開フラグの同定診断: flags32／2／1024 のイベントの位置・スロット・種別を
   出し、ゴールキック／キックオフ等と同定できるかだけ確認する（同定できない
   フラグを名前で呼ばない）。
 H キックオフ直後: 各ピリオド開始と得点直後の最初の保持局面（小標本の確認用）。

物差しは FORMAT.md 第9節＋ fmlens_metrics.py: xGはシュート単位帰属のみ、
旧JSONのxGは引用しない。エリア到達は弾道（シュートの飛行）を除いた到達。
セットプレー除外は除外区間方式（B）。種別24の completionTick は使わない
（Eの回収は「蹴った後の最初のボールイベント」）。レーン境界9.16／20.16m、
サードは縦3分割。時間は90分制（分表示のみ）。
保持局面は long-possession-analysis の seq_indices（possession継続、
None 2秒超で切断）で既存集計と同一。
出力: daytime-phenomena-scan-2026-12-11.json と図1点
  （daytime-phenomena-scan-2026-12-11.png）
"""
import bisect, collections, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
import build_cross_ledger as B  # noqa: E402
import fmlens_metrics as FM  # noqa: E402
import importlib.util as _ilu  # noqa: E402
_spec = _ilu.spec_from_file_location("LP", BASE / "long-possession-analysis.py")
LP = _ilu.module_from_spec(_spec); _spec.loader.exec_module(LP)

RESTART = FM.THROW_BIT | FM.FK_BIT | FM.CORNER_BIT | 32
THIRDS = ["自陣サード", "ミドルサード", "ファイナルサード"]
LANES = ["中央", "ハーフスペース", "ワイド"]


def pct(k, n):
    return round(100 * k / n, 1) if n else None


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), 1) if xs else None


class Match:
    def __init__(self, m):
        self.m = m
        self.frames, self.events = LP.prepare_frames(m)  # ノジマ基準座標
        self.orient = dict(B.ORIENT)
        self.noj = m["nojima"]
        self.opp = "away" if self.noj == "home" else "home"
        self.sign = 1 if self.noj == "home" else -1
        self.beleza = m["date"] in FM.BELEZA_DATES
        self.halfL = self.frames[-1]["halfL"]
        by_tick = {f["tick"]: i for i, f in enumerate(self.frames)}
        for e in self.events:
            e["_i"] = by_tick.get(e["tick"])
        self.events = sorted((e for e in self.events if e["_i"] is not None),
                             key=lambda e: (e["_i"], e["tick"]))
        self.ev_i = [e["_i"] for e in self.events]
        self.xg_diag = {t: FM.assign_shot_xg(
            self.frames, self.events, t,
            xg_of_frame=lambda f, tt: f["hxg" if tt == "home" else "axg"],
            idx_key="_i", type_key="eventType") for t in ("home", "away")}
        self.seqs = {t: LP.seq_indices(self.frames, t) for t in ("home", "away")}
        # displayTick はピリオド開始直後に数分戻る試合がある（キックオフ前の
        # 表示時刻の巻き戻し）。秒の差は、負の差を0に潰した単調時計で取る。
        self.clock = [0]
        for k in range(1, len(self.frames)):
            d = self.frames[k]["dt"] - self.frames[k - 1]["dt"]
            self.clock.append(self.clock[-1] + (d if d > 0 else 0))
        self.dts = self.clock

    def conv(self, period, x, y):
        B.ORIENT.clear(); B.ORIENT.update(self.orient)
        lx, ay = B.norm(period, x, y)
        return self.sign * lx, self.sign * ay

    def ev_xy(self, e):
        """イベント地点（ノジマ基準）。"""
        return self.conv(self.frames[e["_i"]]["per"], e["lat"], e["lon"])

    def events_in(self, a, b):
        lo = bisect.bisect_left(self.ev_i, a)
        hi = bisect.bisect_right(self.ev_i, b)
        return self.events[lo:hi]

    def frame_after(self, i, sec):
        """フレーム i から sec 秒後までの最後のフレーム（同一ピリオド内）。"""
        F = self.frames
        j = bisect.bisect_right(self.dts, self.clock[i] + sec * 4) - 1
        j = min(j, len(F) - 1)
        while j > i and F[j]["per"] != F[i]["per"]:
            j -= 1
        return max(i, j)

    def frame_before(self, i, sec):
        F = self.frames
        j = bisect.bisect_left(self.dts, self.clock[i] - sec * 4)
        while j < i and F[j]["per"] != F[i]["per"]:
            j += 1
        return min(i, j)

    def window_outcome(self, team, i, sec):
        """フレーム i から sec 秒以内の team の到達・シュート（team基準座標）。"""
        F, s = self.frames, (1 if team == self.noj else -1)
        j = self.frame_after(i, sec)
        coords = [(s * F[k]["blx"], s * F[k]["bay"]) for k in range(i, j + 1)]
        shots = [e for e in self.events_in(i, j)
                 if e["team"] == team and e["eventType"] in FM.SHOT_TYPES]
        fs_xy = None
        if shots:
            lx, ay = self.ev_xy(shots[0]); fs_xy = (s * lx, s * ay)
        arr = FM.box_arrival_excl_shot_flight(
            coords, (shots[0]["_i"] - i) if shots else None, fs_xy, self.halfL)
        return dict(reach_final=any(y > self.halfL / 3 for _, y in coords),
                    box=arr["box_excl_flight"], shots=len(shots),
                    shot_ids=[e["tick"] for e in shots],
                    goals=sum(e["eventType"] == 1 for e in shots),
                    xg=round(sum(e.get("_xg") or 0 for e in shots), 4))


def agg_window(rows):
    n = len(rows)
    if not n:
        return dict(n=0)
    return dict(n=n,
                reach_final=sum(r["reach_final"] for r in rows),
                reach_final_pct=pct(sum(r["reach_final"] for r in rows), n),
                box=sum(r["box"] for r in rows), box_pct=pct(sum(r["box"] for r in rows), n),
                shot_n=sum(r["shots"] > 0 for r in rows),
                shot_pct=pct(sum(r["shots"] > 0 for r in rows), n),
                shots=sum(r["shots"] for r in rows), goals=sum(r["goals"] for r in rows),
                xg_total=round(sum(r["xg"] for r in rows), 3),
                xg_per=round(sum(r["xg"] for r in rows) / n, 4))


def transitions(M, loser):
    """loser のオープンプレー喪失（相手局面の開始で数える）。"""
    gainer = "away" if loser == "home" else "home"
    F = M.frames
    s_loser = 1 if loser == M.noj else -1  # 喪失ゾーンは失った側の基準
    rows = []
    for a, b in M.seqs[gainer]:
        prev = [(x, y) for x, y in M.seqs[loser]
                if y < a and F[y]["per"] == F[a]["per"]]
        if not prev:
            continue
        gap = (M.clock[a] - M.clock[prev[-1][1]]) / 4
        if gap > 2:
            continue
        if any(e["flags"] & RESTART
               for e in M.events_in(a, M.frame_after(a, 3))):
            continue
        lx, ay = s_loser * F[a]["blx"], s_loser * F[a]["bay"]
        pre = M.frame_before(a, 5)
        own_shot_before = any(e["team"] == loser and e["eventType"] in FM.SHOT_TYPES
                              for e in M.events_in(pre, a))
        r = dict(date=M.m["date"], beleza=M.beleza, minute=round(F[a]["dt"] / 240, 1),
                 third=FM.third_of(ay, M.halfL), lane=FM.lane_of(lx),
                 lx=round(lx, 1), ay=round(ay, 1), gap_sec=round(gap, 2),
                 own_shot_5s_before=own_shot_before,
                 gainer_seq_sec=round(((M.clock[b] - M.clock[a])) / 4, 1),
                 regained_5s=((M.clock[b] - M.clock[a])) / 4 <= 5,
                 prev_seq_sec=round((M.clock[prev[-1][1]] - M.clock[prev[-1][0]]) / 4, 1))
        r.update(M.window_outcome(gainer, a, 15))
        rows.append(r)
    return rows


def main():
    out = dict(matches=[], xg_diag={})
    A_noj_loss, A_opp_loss = [], []       # ノジマ喪失 / 相手喪失（鏡像）
    Brows, Crows, Drows, Erows, Frows, Hrows = [], [], [], [], [], []
    flag_diag = collections.defaultdict(list)

    for m in B.collect_matches():
        M = Match(m)
        F, halfL = M.frames, M.halfL
        out["matches"].append(dict(date=m["date"], opponent=m["opponent"],
                                   nojima=M.noj, beleza=M.beleza,
                                   seqs={t: len(v) for t, v in M.seqs.items()}))
        out["xg_diag"][m["date"]] = {
            t: {k: v for k, v in d.items() if k != "delay_frames"}
            for t, d in M.xg_diag.items()}
        print(m["date"], m["opponent"], flush=True)

        # ---- A 守備トランジション＋鏡像
        A_noj_loss += transitions(M, M.noj)
        A_opp_loss += transitions(M, M.opp)

        # ---- B 非保持ブロックの出口（相手が自陣サードへ入ったオープンプレー局面）
        intervals = FM.setpiece_exclusion_intervals(
            F, M.opp, [e for e in M.events if e["team"] == M.opp])
        for a, b in M.seqs[M.opp]:
            sp = FM.apply_setpiece_split(a, b, intervals)
            ob = sp["open_b"]
            if ob < a:
                continue
            entry = next((k for k in range(a, ob + 1) if F[k]["bay"] < -halfL / 3), None)
            if entry is None:
                continue
            coords = [(-F[k]["blx"], -F[k]["bay"]) for k in range(a, ob + 1)]  # 相手基準
            ev = [e for e in M.events_in(a, ob) if e["team"] == M.opp]
            shots = [e for e in ev if e["eventType"] in FM.SHOT_TYPES]
            fs_xy = None
            if shots:
                lx, ay = M.ev_xy(shots[0]); fs_xy = (-lx, -ay)
            arr = FM.box_arrival_excl_shot_flight(
                coords, (shots[0]["_i"] - a) if shots else None, fs_xy, halfL)
            # 結末: 除外区間で切られた＝コーナー/FKを取られた。切断なしはシュート有無
            ending = (f"セットプレーを取られた（{sp['kind']}）" if sp["setpiece"] is not None
                      else "シュートで終了側" if shots else "シュートなしで終了")
            Brows.append(dict(
                date=m["date"], beleza=M.beleza, minute=round(F[a]["dt"] / 240, 1),
                entry_lane=FM.lane_of(F[entry]["blx"]),
                started_in_def_third=F[a]["bay"] < -halfL / 3,
                box=arr["box_excl_flight"], ending=ending,
                dur_sec=round(((M.clock[ob] - M.clock[a])) / 4, 1),
                sec_in_def_third=round(sum(1 for k in range(a, ob + 1)
                                           if F[k]["bay"] < -halfL / 3) / 4, 1),
                shots=len(shots), goals=sum(e["eventType"] == 1 for e in shots),
                xg=round(sum(e.get("_xg") or 0 for e in shots), 4),
                crosses=sum(e["eventType"] in FM.CROSS_TYPES for e in ev),
                recycle_to_middle=any(F[k]["bay"] >= -halfL / 3
                                      for k in range(entry, ob + 1))))

        # ---- C スローイン / D FK / E 相手セットプレーのこぼれ / F シュート直後 / G 診断
        for e in M.events:
            i, team = e["_i"], e["team"]
            s = 1 if team == M.noj else -1
            lx0, ay0 = M.ev_xy(e)
            lx, ay = s * lx0, s * ay0
            if e["flags"] & FM.THROW_BIT and e["eventType"] in FM.PASS_TYPES:
                j10 = M.frame_after(i, 10)
                poss10 = F[j10]["poss"]
                lost10 = any(F[k]["poss"] not in (None, team) for k in range(i, j10 + 1))
                direction = None
                if e.get("traj") and len(e["traj"]) >= 2:
                    _, ay1 = M.conv(F[i]["per"], *e["traj"][-1])
                    d = s * ay1 - ay
                    direction = "前" if d > 2 else "後ろ" if d < -2 else "横"
                w = M.window_outcome(team, i, 30)
                Crows.append(dict(date=m["date"], beleza=M.beleza,
                                  side="ノジマ" if team == M.noj else "相手",
                                  third=FM.third_of(ay, halfL), direction=direction,
                                  kept_10s=poss10 == team, lost_within_10s=lost10,
                                  reach_final=w["reach_final"], box=w["box"],
                                  shots=w["shots"], goals=w["goals"], xg=w["xg"]))
            if e["flags"] & FM.FK_BIT:
                # 蹴る側が直前10秒以内に保持を取り直していたか
                starts = [a for a, _ in M.seqs[team]
                          if F[a]["per"] == F[i]["per"] and a <= i]
                since = round((M.clock[i] - M.clock[starts[-1]]) / 4, 1) if starts else None
                w = M.window_outcome(team, i, 30)
                w15 = M.window_outcome(team, i, 15)
                shot_secs = [round((M.clock[x["_i"]] - M.clock[i]) / 4, 1)
                             for x in M.events_in(i, M.frame_after(i, 30))
                             if x["team"] == team and x["eventType"] in FM.SHOT_TYPES]
                Drows.append(dict(date=m["date"], beleza=M.beleza,
                                  side="ノジマ" if team == M.noj else "相手",
                                  third=FM.third_of(ay, halfL), lane=FM.lane_of(lx),
                                  type=e["eventType"], minute=round(F[i]["dt"] / 240, 1),
                                  sec_since_seq_start=since,
                                  stopped_transition=since is not None and since <= 10,
                                  reach_final=w["reach_final"], box=w["box"],
                                  shots=w["shots"], goals=w["goals"], xg=w["xg"],
                                  shots_15s=w15["shots"], xg_15s=w15["xg"],
                                  shot_secs=shot_secs, lx=round(lx, 1), ay=round(ay, 1)))
            if team == M.opp and e["flags"] & (FM.CORNER_BIT | FM.FK_BIT):
                j10, j20 = M.frame_after(i, 10), M.frame_after(i, 20)
                clear = next((x for x in M.events_in(i, j10)
                              if x["team"] == M.noj and x["eventType"] == FM.CLEAR_TYPE), None)
                first_after = None
                if clear is not None:
                    nxt = next((x for x in M.events_in(clear["_i"] + 1, M.frame_after(clear["_i"], 30))
                                if x["eventType"] in FM.BALL_TYPES), None)
                    first_after = (None if nxt is None else
                                   "ノジマ" if nxt["team"] == M.noj else "相手")
                shots20 = [x for x in M.events_in(i, j20)
                           if x["team"] == M.opp and x["eventType"] in FM.SHOT_TYPES]
                Erows.append(dict(date=m["date"], beleza=M.beleza,
                                  kind="コーナー" if e["flags"] & FM.CORNER_BIT else "FK",
                                  third=FM.third_of(ay, halfL),
                                  noj_clear_10s=clear is not None,
                                  first_ball_after_clear=first_after,
                                  shots_20s=len(shots20),
                                  second_shot=len(shots20) >= 2,
                                  goals=sum(x["eventType"] == 1 for x in shots20),
                                  xg=round(sum(x.get("_xg") or 0 for x in shots20), 4),
                                  xg_second_plus=round(sum(x.get("_xg") or 0
                                                           for x in shots20[1:]), 4)))
            if e["eventType"] in FM.SHOT_TYPES and e["eventType"] != 1:
                other = M.opp if team == M.noj else M.noj
                j10, j15 = M.frame_after(i, 10), M.frame_after(i, 15)
                again = [x for x in M.events_in(i + 1, j10)
                         if x["team"] == team and x["eventType"] in FM.SHOT_TYPES]
                counter = [x for x in M.events_in(i + 1, j15)
                           if x["team"] == other and x["eventType"] in FM.SHOT_TYPES]
                Frows.append(dict(date=m["date"], beleza=M.beleza,
                                  side="ノジマ" if team == M.noj else "相手",
                                  in_box=FM.in_box(lx, ay, halfL), type=e["eventType"],
                                  xg=e.get("_xg") or 0,
                                  again_10s=len(again),
                                  again_xg=round(sum(x.get("_xg") or 0 for x in again), 4),
                                  counter_shot_15s=len(counter),
                                  counter_xg=round(sum(x.get("_xg") or 0 for x in counter), 4),
                                  counter_goals=sum(x["eventType"] == 1 for x in counter)))
            for bit, name in ((32, "flags32"), (2, "flags2"), (1024, "flags1024")):
                if e["flags"] & bit:
                    flag_diag[name].append(dict(
                        date=m["date"], type=e["eventType"], flags=e["flags"],
                        slot=e["playerSlot"], lx=round(lx, 1), ay=round(ay, 1),
                        third=FM.third_of(ay, halfL), minute=round(F[i]["dt"] / 240, 1)))

        # ---- H キックオフ直後（ピリオド開始＋得点直後の最初の局面）
        marks = []
        seen = set()
        for i, f in enumerate(F):
            if f["per"] not in seen:
                seen.add(f["per"]); marks.append((i, "ピリオド開始"))
            if i and (f["hg"] + f["ag"]) != (F[i - 1]["hg"] + F[i - 1]["ag"]):
                marks.append((i, "得点直後"))
        for i, kind in marks:
            nxt = min(((a, b, t) for t in ("home", "away") for a, b in M.seqs[t]
                       if a >= i and F[a]["per"] == F[i]["per"]),
                      default=None, key=lambda x: x[0])
            if nxt is None:
                continue
            a, b, t = nxt
            w = M.window_outcome(t, a, 30)
            Hrows.append(dict(date=m["date"], kind=kind,
                              side="ノジマ" if t == M.noj else "相手",
                              minute=round(F[a]["dt"] / 240, 1),
                              seq_sec=round(((M.clock[b] - M.clock[a])) / 4, 1),
                              reach_final=w["reach_final"], shots=w["shots"], xg=w["xg"]))

    # ============================================================ 集計
    def by(rows, key, order=None, agg=agg_window):
        keys = order or sorted({str(r[key]) for r in rows})
        return {k: agg([r for r in rows if str(r[key]) == k]) for k in keys
                if any(str(r[key]) == k for r in rows)}

    def trans_summary(rows):
        dup = collections.Counter(t for r in rows for t in r["shot_ids"])
        s = dict(all=agg_window(rows),
                 beleza_excl=agg_window([r for r in rows if not r["beleza"]]),
                 beleza_only=agg_window([r for r in rows if r["beleza"]]),
                 by_third=by(rows, "third", THIRDS),
                 by_third_beleza_excl=by([r for r in rows if not r["beleza"]], "third", THIRDS),
                 by_lane=by(rows, "lane", LANES),
                 by_third_lane={f"{t}×{l}": agg_window(
                     [r for r in rows if r["third"] == t and r["lane"] == l])
                     for t in THIRDS for l in LANES},
                 after_own_shot=agg_window([r for r in rows if r["own_shot_5s_before"]]),
                 no_own_shot=agg_window([r for r in rows if not r["own_shot_5s_before"]]),
                 regained_5s_by_third={t: dict(
                     n=sum(r["third"] == t for r in rows),
                     k=sum(r["third"] == t and r["regained_5s"] for r in rows),
                     pct=pct(sum(r["third"] == t and r["regained_5s"] for r in rows),
                             sum(r["third"] == t for r in rows)),
                     gainer_seq_sec_med=med([r["gainer_seq_sec"] for r in rows
                                             if r["third"] == t])) for t in THIRDS},
                 per_match={d: agg_window([r for r in rows if r["date"] == d])
                            for d in sorted({r["date"] for r in rows})},
                 shot_window_duplicates=sum(v - 1 for v in dup.values() if v > 1),
                 unique_shots_in_windows=len(dup))
        return s

    out["A_nojima_losses"] = trans_summary(A_noj_loss)
    out["A_opponent_losses_mirror"] = trans_summary(A_opp_loss)
    out["A_rows_nojima_loss_with_shot"] = [r for r in A_noj_loss if r["shots"]]

    def agg_b(rows):
        n = len(rows)
        if not n:
            return dict(n=0)
        return dict(n=n, box=sum(r["box"] for r in rows),
                    box_pct=pct(sum(r["box"] for r in rows), n),
                    endings=dict(collections.Counter(r["ending"] for r in rows)),
                    shot_n=sum(r["shots"] > 0 for r in rows),
                    shots=sum(r["shots"] for r in rows), goals=sum(r["goals"] for r in rows),
                    xg_total=round(sum(r["xg"] for r in rows), 3),
                    xg_per=round(sum(r["xg"] for r in rows) / n, 4),
                    dur_med=med([r["dur_sec"] for r in rows]),
                    sec_in_def_third_med=med([r["sec_in_def_third"] for r in rows]),
                    crosses=sum(r["crosses"] for r in rows),
                    recycle=sum(r["recycle_to_middle"] for r in rows))

    out["B_block_exit"] = dict(
        all=agg_b(Brows), beleza_excl=agg_b([r for r in Brows if not r["beleza"]]),
        carried_in=agg_b([r for r in Brows if not r["started_in_def_third"]]),
        started_there=agg_b([r for r in Brows if r["started_in_def_third"]]),
        carried_by_entry_lane={l: agg_b([r for r in Brows if not r["started_in_def_third"]
                                         and r["entry_lane"] == l]) for l in LANES},
        carried_no_box=agg_b([r for r in Brows if not r["started_in_def_third"] and not r["box"]]),
        carried_box=agg_b([r for r in Brows if not r["started_in_def_third"] and r["box"]]),
        carried_no_box_by_lane={l: agg_b([r for r in Brows if not r["started_in_def_third"]
                                          and not r["box"] and r["entry_lane"] == l])
                                for l in LANES})

    def agg_c(rows):
        n = len(rows)
        if not n:
            return dict(n=0)
        return dict(n=n, kept_10s=sum(r["kept_10s"] for r in rows),
                    kept_10s_pct=pct(sum(r["kept_10s"] for r in rows), n),
                    lost_10s=sum(r["lost_within_10s"] for r in rows),
                    lost_10s_pct=pct(sum(r["lost_within_10s"] for r in rows), n),
                    reach_final_pct=pct(sum(r["reach_final"] for r in rows), n),
                    shots_30s=sum(r["shots"] for r in rows),
                    shot_n=sum(r["shots"] > 0 for r in rows),
                    xg_total=round(sum(r["xg"] for r in rows), 3),
                    xg_per=round(sum(r["xg"] for r in rows) / n, 4),
                    directions=dict(collections.Counter(str(r["direction"]) for r in rows)))

    out["C_throw_ins"] = {
        side: dict(all=agg_c([r for r in Crows if r["side"] == side]),
                   beleza_excl=agg_c([r for r in Crows if r["side"] == side and not r["beleza"]]),
                   by_third={t: agg_c([r for r in Crows if r["side"] == side and r["third"] == t])
                             for t in THIRDS},
                   by_third_beleza_excl={t: agg_c([r for r in Crows if r["side"] == side
                                                   and r["third"] == t and not r["beleza"]])
                                         for t in THIRDS},
                   by_direction={d: agg_c([r for r in Crows if r["side"] == side
                                           and r["direction"] == d])
                                 for d in ("前", "横", "後ろ")})
        for side in ("ノジマ", "相手")}

    out["D_free_kicks"] = {
        side: dict(n=sum(r["side"] == side for r in Drows),
                   by_third={t: agg_window([r for r in Drows if r["side"] == side
                                            and r["third"] == t]) for t in THIRDS},
                   stopped_transition=sum(r["side"] == side and r["stopped_transition"]
                                          for r in Drows),
                   rows=[r for r in Drows if r["side"] == side])
        for side in ("ノジマ", "相手")}

    def agg_e(rows):
        n = len(rows)
        cl = [r for r in rows if r["noj_clear_10s"]]
        return dict(n=n, noj_clear_10s=len(cl),
                    first_after_clear=dict(collections.Counter(
                        str(r["first_ball_after_clear"]) for r in cl)),
                    shot_n=sum(r["shots_20s"] > 0 for r in rows),
                    shots=sum(r["shots_20s"] for r in rows),
                    second_shot_n=sum(r["second_shot"] for r in rows),
                    goals=sum(r["goals"] for r in rows),
                    xg_total=round(sum(r["xg"] for r in rows), 3),
                    xg_second_plus=round(sum(r["xg_second_plus"] for r in rows), 3))

    out["E_opp_setpiece_second_ball"] = dict(
        all=agg_e(Erows), beleza_excl=agg_e([r for r in Erows if not r["beleza"]]),
        corner=agg_e([r for r in Erows if r["kind"] == "コーナー"]),
        fk=agg_e([r for r in Erows if r["kind"] == "FK"]), rows=Erows)

    def agg_f(rows):
        n = len(rows)
        if not n:
            return dict(n=0)
        return dict(n=n, again_n=sum(r["again_10s"] > 0 for r in rows),
                    again_pct=pct(sum(r["again_10s"] > 0 for r in rows), n),
                    again_shots=sum(r["again_10s"] for r in rows),
                    again_xg=round(sum(r["again_xg"] for r in rows), 3),
                    counter_n=sum(r["counter_shot_15s"] > 0 for r in rows),
                    counter_pct=pct(sum(r["counter_shot_15s"] > 0 for r in rows), n),
                    counter_shots=sum(r["counter_shot_15s"] for r in rows),
                    counter_xg=round(sum(r["counter_xg"] for r in rows), 3),
                    counter_goals=sum(r["counter_goals"] for r in rows))

    out["F_after_shot"] = {
        side: dict(all=agg_f([r for r in Frows if r["side"] == side]),
                   beleza_excl=agg_f([r for r in Frows if r["side"] == side and not r["beleza"]]),
                   in_box=agg_f([r for r in Frows if r["side"] == side and r["in_box"]]),
                   out_box=agg_f([r for r in Frows if r["side"] == side and not r["in_box"]]))
        for side in ("ノジマ", "相手")}

    out["G_flag_diagnosis"] = {
        k: dict(n=len(v), types=dict(collections.Counter(r["type"] for r in v)),
                thirds=dict(collections.Counter(r["third"] for r in v)),
                slots=dict(collections.Counter(r["slot"] for r in v).most_common(8)),
                ay_med=med([r["ay"] for r in v]), lx_abs_med=med([abs(r["lx"]) for r in v]),
                minute_med=med([r["minute"] for r in v]))
        for k, v in flag_diag.items()}
    out["H_kickoff"] = dict(n=len(Hrows), rows=Hrows)

    # 事後の層別（主集計を見た後に足したもの。レポートで事後と明記する）:
    # 喪失直前の自軍保持の長さ、中央/非中央、スローインのサード×方向、
    # シュート種別別のこぼれ
    for name, rows in (("A_nojima_losses", A_noj_loss),
                       ("A_opponent_losses_mirror", A_opp_loss)):
        out[name]["posthoc"] = dict(
            central=agg_window([r for r in rows if r["lane"] == "中央"]),
            noncentral=agg_window([r for r in rows if r["lane"] != "中央"]),
            central_beleza_excl=agg_window([r for r in rows if r["lane"] == "中央" and not r["beleza"]]),
            noncentral_beleza_excl=agg_window([r for r in rows if r["lane"] != "中央" and not r["beleza"]]),
            middle_central_beleza_excl=agg_window([r for r in rows if r["third"] == "ミドルサード" and r["lane"] == "中央" and not r["beleza"]]),
            middle_noncentral=agg_window([r for r in rows if r["third"] == "ミドルサード" and r["lane"] != "中央"]),
            prev_seq_le10s=agg_window([r for r in rows if r["prev_seq_sec"] <= 10]),
            prev_seq_gt10s=agg_window([r for r in rows if r["prev_seq_sec"] > 10]),
            prev_seq_le10s_by_third={t: agg_window([r for r in rows if r["prev_seq_sec"] <= 10 and r["third"] == t]) for t in THIRDS},
            prev_seq_gt10s_by_third={t: agg_window([r for r in rows if r["prev_seq_sec"] > 10 and r["third"] == t]) for t in THIRDS})
    out["C_throw_ins"]["posthoc_third_direction"] = {
        side: {f"{t}×{d}": agg_c([r for r in Crows if r["side"] == side
                                  and r["third"] == t and r["direction"] == d])
               for t in THIRDS for d in ("前", "横", "後ろ")}
        for side in ("ノジマ", "相手")}
    out["F_after_shot"]["posthoc_by_type"] = {
        side: {str(t): agg_f([r for r in Frows if r["side"] == side and r["type"] == t])
               for t in (2, 3, 4, 5)} for side in ("ノジマ", "相手")}
    out["D_free_kicks"]["note"] = ("FKイベント時刻は蹴った時刻で、保持局面は"
        "デッドボールをまたいで続くため、sec_since_seq_start から"
        "「トランジションをファウルで止めたか」は読めない（定義の産物として不使用）")

    (BASE / "daytime-phenomena-scan-2026-12-11.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for k in ("A_nojima_losses", "A_opponent_losses_mirror", "B_block_exit",
              "C_throw_ins", "E_opp_setpiece_second_ball", "F_after_shot",
              "G_flag_diagnosis"):
        v = {kk: vv for kk, vv in out[k].items() if kk not in ("rows", "per_match")}
        print("\n==", k); print(json.dumps(v, ensure_ascii=False, indent=1))
    print("\n== D counts", {s: (out["D_free_kicks"][s]["n"],
                                out["D_free_kicks"][s]["by_third"],
                                out["D_free_kicks"][s]["stopped_transition"])
                            for s in ("ノジマ", "相手")})
    print("== H", out["H_kickoff"]["n"], Hrows)
    make_figure(out)


def make_figure(out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
        if pathlib.Path(p).exists():
            font_manager.fontManager.addfont(p)
            plt.rcParams["font.family"] = "Noto Sans CJK JP"
            break
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    # 左: 中央/非中央の喪失後15秒被シュート率（ノジマ喪失 vs 相手喪失の鏡像）
    ax = axes[0]
    cats = [("central", "中央で失った"), ("noncentral", "中央以外で失った")]
    for off, key, label, color in ((-0.2, "A_nojima_losses", "ノジマが失った後（被）", "#c0392b"),
                                   (0.2, "A_opponent_losses_mirror", "相手が失った後（自）", "#2471a3")):
        d = out[key]["posthoc"]
        ax.bar([x + off for x in range(2)], [d[c]["shot_pct"] or 0 for c, _ in cats],
               width=0.38, label=label, color=color)
        for x, (c, _) in enumerate(cats):
            ax.text(x + off, (d[c]["shot_pct"] or 0) + 0.12,
                    f"{d[c]['shot_n']}/{d[c]['n']}\nxG/回{d[c]['xg_per']:.4f}",
                    ha="center", fontsize=9)
    ax.set_xticks(range(2)); ax.set_xticklabels([t for _, t in cats])
    ax.set_ylim(0, 5.2); ax.set_ylabel("15秒以内にシュートまで行かれた割合（%）")
    ax.set_title("中央で失うと15秒で打たれるのはノジマ側だけ", fontsize=12)
    ax.legend(fontsize=9); ax.spines[["top", "right"]].set_visible(False)
    # 右: スローイン方向別の10秒以内喪失率（両チーム）
    ax = axes[1]
    dirs = ["前", "横", "後ろ"]
    for off, side, color in ((-0.2, "ノジマ", "#c0392b"), (0.2, "相手", "#2471a3")):
        d = out["C_throw_ins"][side]["by_direction"]
        ax.bar([x + off for x in range(3)], [d[t]["lost_10s_pct"] or 0 for t in dirs],
               width=0.38, label=f"{side}のスローイン", color=color)
        for x, t in enumerate(dirs):
            ax.text(x + off, (d[t]["lost_10s_pct"] or 0) + 1,
                    f"{d[t]['lost_10s']}/{d[t]['n']}", ha="center", fontsize=9)
    ax.set_xticks(range(3)); ax.set_xticklabels([f"{t}へ投げ入れ" for t in dirs])
    ax.set_ylim(0, 60); ax.set_ylabel("10秒以内に保持を失った割合（%）")
    ax.set_title("スローインは前へ入れるほどすぐ失う（両チーム）", fontsize=12)
    ax.legend(fontsize=9); ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle("新規現象スキャン 2026-12-11（9試合、分母は棒の上の分子/分母）", fontsize=13)
    fig.tight_layout()
    fig.savefig(BASE / "daytime-phenomena-scan-2026-12-11.png", dpi=160)


if __name__ == "__main__":
    main()

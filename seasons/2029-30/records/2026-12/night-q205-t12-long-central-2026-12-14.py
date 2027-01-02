#!/usr/bin/env python3
"""T-12続き: なぜ40m以上の中央へのGKロングパスは上手く行かないのか（2026-12-11）。

母数は正本 t12-receivers-by-distance-2026-12-11.json の288本（9試合、保持局面の
最初のイベントがGKパス種別7・8・10・11、ノジマ128・相手160）をそのまま使い、
生フレームへ再接続して「蹴った瞬間 → 滞空 → 最初の接触（完了時刻）→ その後10秒」
を測る。物差しは FORMAT.md 第9節（特に13スロット／16前進成分と宛先レーン／
17軌跡終点／18座標と左右。lx+ = 蹴ったチームの左、ay+ = 攻撃方向）。

固定した定義:
- 中央 = 軌跡終点のレーンが中央（|lx|<=9.16m、第9節6。正本の end_lane）。
  第9節17のとおり種別10の終点は未実現の行き先・投影が混ざるので、完了時刻+2
  フレームの実ボールのレーンも明細に併記し、中央判定の食い違い本数を診断に出す。
  中央以外は混ぜず補助の対照として別に出す。
- 競った味方（受け手代理）: 通った球は記録の受け手。通らなかった球は狙った
  受け手が記録されていないため、完了時刻の実ボールに一番近い味方（正本明細）を
  「実際に競り合いの場にいた味方」の代理とし、その選手を蹴った瞬間まで遡って追う。
  蹴った瞬間に軌跡終点へ一番近かった味方との一致本数も診断に出す（途中で切られた
  球では両者はずれうる）。
- 瞬間: 蹴った瞬間 = イベントのフレーム、接触 = completionTick 以前で最後の
  フレーム（種別7・8・10・11のみで、種別24の落とし穴は無い）。ボールの表示は
  約2フレーム（0.5秒）遅れる（完了時刻のballZ中央値が約5mで、+2フレームで
  1.5m前後へ落ちることを実測）ため、選手のスナップショットは「接触直前」の
  近似であり、実ボール位置だけ正本の完了+2フレーム値を使う。
  滞空時間 = displayTick差/4 秒（4tick=1秒）。
- 人数: 競った味方を中心に半径3m/5m/10m以内の味方（本人とGKを除く）・相手
  （GKを除く）。最寄り相手距離、ゴール側（相手のayが本人より大きい）／ボール側、
  挟まれ = 5m以内にゴール側とボール側の両方に相手がいる。
- 身体の向き: fmlens angle。相手ゴール方向（+ay）との角度と、蹴った場所（ボールが
  来た方向）との角度。45度以内=前向き等は第9節9の境界。速度は speed（cm/s推定）。
- 球質: 弾道最高点（蹴った次フレームから完了まで、第9節2の ballZ）、滞空時間、
  弦の長さ/滞空時間（平均の速さ。終点が未実現の種別10では速さも投影込み）、
  リード = 蹴った瞬間の競った味方から軌跡終点までの距離と前方向成分。
  初速・回転・蹴り方（インサイド等）はfmlensに無く測れない。
- セカンドボール（完了時刻から10秒、同じピリオド）: ボールイベント
  （シュート1-5・パス7/8/10/11・クロス12/13/15/16・クリア等24）のうち
  再開（スローインflags8・FK16・コーナー64）を除いた列で見る。
  「回収」= 蹴ったチームのボールイベントが10秒以内に1本でもある（直接完了した
  球では受け手の次のプレーが通常これに当たるため、直接完了とは分けて出す）。
  「保持確立の代理」= どちらかが先に2本連続でボールイベントを記録したか。
  5秒版も明細に持つ。シュートは完了から15秒／30秒以内を両軍分。
- 能力値: ノジマは今季能力値CSV（player_attributes_fp）。相手の能力値CSVは
  手持ちに無く、昨季同リーグ他チームのスタッツCSV（fmsh_base_*、選手IDで照合）の
  身長・CA・昨季ヘディング勝率・試行数だけが取れる。ジャンプ力・強靭さ等の
  相手側の値は測れないと明記する。

出力: t12-long-central-why-2026-12-11.json / -fig1.png / -fig2.png / -fig3.png
再実行: python3 t12-long-central-why-2026-12-11.py（--figures-only で図だけ）
"""
import bisect, collections, csv, glob, json, math, pathlib, statistics as st, sys, types

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as FM  # noqa: E402
# --- Q-205 乙群読み替え (Q-132/Q-147の前例): 門は既存9試合分の部分集合で旧件数を再現する ---
BASELINE_DATES = {"2029-08-26", "2029-09-01", "2029-09-16", "2029-09-22", "2029-09-26",
                  "2029-10-07", "2029-10-13", "2029-10-20", "2029-10-24"}
SENDAI_DATE = "2029-10-27"
def _base(rows):
    return [r for r in rows if r["date"] in BASELINE_DATES]


OUT = BASE / "night-q205-t12-long-central-2026-12-14.json"
BANDS = ["30m未満", "30〜40m", "40〜50m", "50m以上"]
SIDES = ["ノジマ", "相手"]
RESTART = FM.THROW_BIT | FM.FK_BIT | FM.CORNER_BIT

# speed保持パーサー（t20-box-entry-method-2026-12-10.py と同一のメモリ上置換）
_pp = BASE / "data/2029-30/angle-ledger/build_cross_ledger.py"
_src = _pp.read_text(encoding="utf-8")
for _old, _new in [
    ("x = r.i16() / 100; y = r.i16() / 100; r.varuint(); ang = r.varuint()",
     "x = r.i16() / 100; y = r.i16() / 100; spd = r.varuint(); ang = r.varuint()"),
    ("p = [slot, pid, team, x, False, y, ang]", "p = [slot, pid, team, x, False, y, ang, spd]"),
    ("                pf = r.byte()\n                if pf & 4: r.varint()",
     "                pf = r.byte()\n                spd = prior[7] if len(prior) > 7 else 0\n"
     "                if pf & 4: spd = spd + r.varint()"),
    ("                if len(p) > 6: p[6] = ang\n                else: p.append(ang)",
     "                if len(p) > 6: p[6] = ang\n                else: p.append(ang)\n"
     "                if len(p) > 7: p[7] = spd\n                else: p.append(spd)"),
]:
    assert _src.count(_old) == 1, _old[:60]
    _src = _src.replace(_old, _new)
B = types.ModuleType("build_cross_ledger"); B.__file__ = str(_pp)
sys.modules["build_cross_ledger"] = B
exec(compile(_src, str(_pp), "exec"), B.__dict__)


def med(xs, nd=2):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), nd) if xs else None


def mean(xs, nd=2):
    xs = [x for x in xs if x is not None]
    return round(st.mean(xs), nd) if xs else None


def cnt(xs):
    return dict(collections.Counter(x for x in xs if x is not None).most_common())


def angle_between(u, v):
    if u is None or math.hypot(*v) < 1e-9:
        return None
    c = (u[0] * v[0] + u[1] * v[1]) / (math.hypot(*u) * math.hypot(*v))
    return round(math.degrees(math.acos(max(-1.0, min(1.0, c)))), 1)


def ability_tables():
    attrs = {}
    p = BASE / "data/2029-30/csv/player_attributes_fp_0_t3wh.csv"
    for r in csv.DictReader(p.open(encoding="utf-8-sig")):
        attrs[r["選手名"]] = {k: (int(v) if v.strip().isdigit() else v) for k, v in r.items()}
    fmsh = {}
    for f in sorted(glob.glob(str(BASE / "data/2029-30/csv/fmsh_base_*.csv"))):
        for r in csv.DictReader(open(f, encoding="utf-8-sig")):
            if r.get("Player id"):
                def num(k):
                    v = (r.get(k) or "").replace("%", "").replace(",", "").strip()
                    try: return float(v)
                    except ValueError: return None
                fmsh[int(r["Player id"])] = dict(
                    name=r["Player"], position=r["Position"], club=r["Club"],
                    height_m=num("Height"), ca=num("CA"),
                    headers_won_pct=num("Headers Won %"),
                    headers_attempted=num("Headers Attempted"),
                    aerial_index=num("Aerial Dominance Index"), src=pathlib.Path(f).name)
    return attrs, fmsh


def extract():
    src = json.loads((BASE / "night-q205-t12-receivers-2026-12-14.json").read_text(encoding="utf-8"))
    rows, profiles = src["rows"], src["role_profiles"]
    assert len(_base(rows)) == 288 and len(rows) == 329, len(rows)
    attrs, fmsh = ability_tables()
    by_date = collections.defaultdict(list)
    for r in rows:
        by_date[r["date"]].append(r)
    diag = collections.Counter()
    for m in B.collect_matches():
        frames, events = B.parse(m["path"])
        frames = [f for f in frames if f["period"] < 3]
        B.ORIENT.clear()
        for period in (1, 2):
            ys = [p[5] for f in frames[::200] if f["period"] == period
                  for p in f["players"] if p[0] == 0 and p[4]]
            if ys:
                B.ORIENT[period] = -1 if sum(ys) / len(ys) > 0 else 1
        ticks = [f["tick"] for f in frames]
        by_tick = {f["tick"]: i for i, f in enumerate(frames)}
        evs = []
        for e in events:
            i = by_tick.get(e["tick"])
            if i is None:
                i = bisect.bisect_right(ticks, e["tick"]) - 1
            if 0 <= i < len(frames):
                e = dict(e); e["_i"] = i; e["_dt"] = frames[i]["displayTick"]
                e["_per"] = frames[i]["period"]; evs.append(e)
        evs.sort(key=lambda e: (e["_i"], e["eventIndex"]))

        for r in by_date[m["date"]]:
            team = r["team"]; dfn = "away" if team == "home" else "home"
            sign = 1 if team == "home" else -1
            i = by_tick[r["tick"]]; f0 = frames[i]; per = f0["period"]
            halfL = f0["halfL"] or 50.325
            j = bisect.bisect_right(ticks, r["completion_tick"]) - 1 if r["completion_tick"] else i
            j = max(i, min(j, len(frames) - 1))
            while j > i and frames[j]["period"] != per:
                j -= 1

            def players(k):
                """蹴ったチーム基準。frame通しスロット -> dict"""
                f = frames[k]; out = {}
                s = B.ORIENT.get(f["period"], -1 if f["period"] == 1 else 1)
                for p in f["players"]:
                    if not p[4]:
                        continue
                    lx, ay = B.norm(f["period"], p[3], p[5])
                    ang = p[6] if len(p) > 6 else 361
                    vec = None
                    if ang < 361:
                        th = math.radians(ang)
                        vec = (sign * (-s * math.sin(th)), sign * (s * math.cos(th)))
                    out[p[0]] = dict(slot=p[0], pid=p[1], team=p[2],
                                     lx=round(sign * lx, 2), ay=round(sign * ay, 2),
                                     angle=ang, vec=vec,
                                     speed=round(p[7] / 100, 2) if len(p) > 7 else None)
                return out

            # 競った味方代理
            if r["receiver_recorded"]:
                t_slot_ev, t_who = r["receiver_slot"], r["receiver"]
            else:
                t_who = r["nearest_own_to_ball_at_completion"]; t_slot_ev = t_who["slot"]
            t_slot = FM.event_to_frame_slot(t_slot_ev, team)
            kick_nearest = (r.get("nearest_own_to_endpoint_at_kick") or {}).get("slot")
            r["target"] = dict(slot=t_slot_ev, name=(t_who or {}).get("name"),
                               pid=(t_who or {}).get("pid"), role=(t_who or {}).get("role"),
                               line=(t_who or {}).get("line"),
                               basis="記録の受け手" if r["receiver_recorded"]
                               else "完了時刻の実ボール最寄り味方（代理）",
                               same_as_kick_nearest=(kick_nearest == t_slot_ev))
            diag[f"target_same_as_kick_nearest {r['band']} {r['receiver_recorded']}"] += \
                bool(kick_nearest == t_slot_ev)
            r["central"] = r["end_lane"] == "中央"
            r["ball_central_at_completion"] = abs(r["ball_at_completion"][0]) <= 9.16
            diag["central_endpoint_vs_ball_disagree"] += r["central"] != r["ball_central_at_completion"]

            snapshots = {}
            for label, k in (("kick", i), ("arrival", j)):
                P = players(k)
                t = P.get(t_slot)
                assert t, (r["date"], r["tick"], label, t_slot)
                own = [p for p in P.values() if p["team"] == team
                       and p["slot"] not in (t_slot, FM.frame_gk_slot(team))]
                opp = [p for p in P.values() if p["team"] == dfn
                       and p["slot"] != FM.frame_gk_slot(dfn)]
                for p in own + opp:
                    p["d"] = round(math.hypot(p["lx"] - t["lx"], p["ay"] - t["ay"]), 2)
                own.sort(key=lambda p: p["d"]); opp.sort(key=lambda p: p["d"])
                no = opp[0]
                snap = dict(
                    lx=t["lx"], ay=t["ay"], speed=t["speed"],
                    facing_goal_deg=angle_between(t["vec"], (0, 1)),
                    facing_ball_origin_deg=angle_between(
                        t["vec"], (r["start_lx"] - t["lx"], r["start_ay"] - t["ay"])),
                    nearest_opp=no["d"], nearest_opp_pid=no["pid"],
                    nearest_opp_slot=no["slot"] - (18 if dfn == "away" else 0),
                    nearest_opp_ay_rel=round(no["ay"] - t["ay"], 2),
                    nearest_opp_goal_side=no["ay"] > t["ay"],
                    nearest_opp_speed=no["speed"],
                    second_opp=opp[1]["d"] if len(opp) > 1 else None,
                    nearest_own=own[0]["d"] if own else None,
                    opp_goal_side_total=sum(p["ay"] > t["ay"] for p in opp),
                    sandwiched5=(any(p["d"] <= 5 and p["ay"] > t["ay"] for p in opp)
                                 and any(p["d"] <= 5 and p["ay"] < t["ay"] for p in opp)),
                )
                for rad in (3, 5, 10):
                    snap[f"opp{rad}"] = sum(p["d"] <= rad for p in opp)
                    snap[f"own{rad}"] = sum(p["d"] <= rad for p in own)
                    snap[f"diff{rad}"] = snap[f"own{rad}"] + 1 - snap[f"opp{rad}"]
                snapshots[label] = (snap, P, t)
                r[label] = snap
            k_snap, Pk, tk = snapshots["kick"]; a_snap, Pa, ta = snapshots["arrival"]
            # 接触時の最寄り相手を蹴った瞬間まで遡る（寄った量）
            opp_frame_slot = FM.event_to_frame_slot(a_snap["nearest_opp_slot"], dfn)
            ok0 = Pk.get(opp_frame_slot)
            r["arrival_opp_at_kick_dist"] = (round(math.hypot(ok0["lx"] - tk["lx"],
                                                              ok0["ay"] - tk["ay"]), 2) if ok0 else None)
            r["flight_sec"] = round((frames[j]["displayTick"] - f0["displayTick"]) / 4, 2)
            r["closing_nearest_opp"] = round(k_snap["nearest_opp"] - a_snap["nearest_opp"], 2)
            r["closing_same_opp"] = (round(r["arrival_opp_at_kick_dist"] - a_snap["nearest_opp"], 2)
                                     if r["arrival_opp_at_kick_dist"] is not None else None)
            r["target_moved"] = round(math.hypot(ta["lx"] - tk["lx"], ta["ay"] - tk["ay"]), 2)
            r["target_moved_fwd"] = round(ta["ay"] - tk["ay"], 2)
            r["max_height"] = round(max(frames[k]["ballZ"] / 100
                                        for k in range(min(i + 1, j), j + 1)), 2)
            r["height_class"] = FM.height_class(r["max_height"])
            r["ball_z_at_completion"] = round(frames[j]["ballZ"] / 100, 2)
            r["chord_speed"] = round(r["dist"] / r["flight_sec"], 2) if r["flight_sec"] else None
            r["lead"] = round(math.hypot(r["end_lx"] - tk["lx"], r["end_ay"] - tk["ay"]), 2)
            r["lead_fwd"] = round(r["end_ay"] - tk["ay"], 2)
            r["lead_lat"] = round(abs(r["end_lx"] - tk["lx"]), 2)
            r["target_to_ball_at_arrival"] = round(math.hypot(
                r["ball_at_completion"][0] - ta["lx"], r["ball_at_completion"][1] - ta["ay"]), 2)
            # 実ボールが弦のどこまで進んだか（途中で切られた分の代理）
            ux, uy = r["end_lx"] - r["start_lx"], r["end_ay"] - r["start_ay"]
            r["ball_progress"] = round(((r["ball_at_completion"][0] - r["start_lx"]) * ux
                                        + (r["ball_at_completion"][1] - r["start_ay"]) * uy)
                                       / (ux * ux + uy * uy), 3) if ux or uy else None
            # 蹴った瞬間に短い出口（DF列）が空いていたか
            prof = profiles.get(f"{m['date']} {team}", {})
            df_free = []
            opp_k = [p for p in Pk.values() if p["team"] == dfn and p["slot"] != FM.frame_gk_slot(dfn)]
            for slot_s, pr in prof.items():
                if pr["line"] != "DF列":
                    continue
                p = Pk.get(FM.event_to_frame_slot(int(slot_s), team))
                if p:
                    df_free.append(round(min(math.hypot(q["lx"] - p["lx"], q["ay"] - p["ay"])
                                             for q in opp_k), 2))
            r["df_line_nearest_opp_at_kick"] = sorted(df_free, reverse=True)
            r["df_free5_at_kick"] = sum(d >= 5 for d in df_free)
            r["halfL"] = halfL

            # ---- その後（完了時刻基準）
            dtj = frames[j]["displayTick"]
            after = [e for e in evs if e["_i"] > j and e["_per"] == per
                     and e["eventType"] in FM.BALL_TYPES and e["_dt"] - dtj <= 30 * 4]
            # 完了直前の相手接触イベントも拾うため、蹴った後・完了-1秒以降を列にする
            seq = [e for e in evs if e["tick"] > r["tick"] and e["_per"] == per
                   and e["eventType"] in FM.BALL_TYPES and not (e["flags"] & RESTART)
                   and dtj - 4 <= e["_dt"] <= dtj + 30 * 4]
            r["events_after"] = [dict(sec=round((e["_dt"] - dtj) / 4, 2),
                                      own=e["team"] == team, type=e["eventType"],
                                      flags=e["flags"], slot=e["playerSlot"]) for e in seq]
            for win in (5, 10):
                w = [x for x in r["events_after"] if x["sec"] <= win]
                own_ev = [x for x in w if x["own"]]
                est = None
                for a_, b_ in zip(w, w[1:]):
                    if a_["own"] == b_["own"]:
                        est = "蹴った側" if a_["own"] else "相手側"; break
                r[f"after{win}"] = dict(
                    n_events=len(w), own_event=bool(own_ev),
                    own_event_nonclear=any(x["type"] != FM.CLEAR_TYPE for x in own_ev),
                    own_events=len(own_ev), established=est or "どちらも2本連続なし",
                    first_own_sec=own_ev[0]["sec"] if own_ev else None)
            for win in (15, 30):
                w = [x for x in r["events_after"] if x["sec"] <= win]
                r[f"shot_own_{win}"] = sum(x["own"] and x["type"] in FM.SHOT_TYPES for x in w)
                r[f"shot_opp_{win}"] = sum(not x["own"] and x["type"] in FM.SHOT_TYPES for x in w)
            # ボールがその後どこまで行ったか（10秒、フレームの実ボール）
            k_end = j
            while (k_end + 1 < len(frames) and frames[k_end + 1]["period"] == per
                   and frames[k_end + 1]["displayTick"] - dtj <= 40):
                k_end += 1
            coords = []
            for k in range(j, k_end + 1):
                lx, ay = B.norm(per, frames[k]["ballX"] / 100, frames[k]["ballY"] / 100)
                coords.append((sign * lx, sign * ay))
            r["ball_max_ay_10s"] = round(max(c[1] for c in coords), 2)
            r["ball_min_ay_10s"] = round(min(c[1] for c in coords), 2)
            r["box_ball_10s"] = any(FM.in_box(x, y, halfL) for x, y in coords)
            r["own_box_ball_10s"] = any(FM.in_box(x, -y, halfL) for x, y in coords)
            # 能力・昨季スタッツ
            nm = r["target"]["name"]
            r["target_attrs"] = attrs.get(nm) if nm else None
            r["target_fmsh"] = fmsh.get(r["target"]["pid"])
            r["nearest_opp_fmsh"] = fmsh.get(a_snap["nearest_opp_pid"])
            r["nearest_opp_attrs"] = None
            if r["side"] == "相手":   # 守るのはノジマ。ID→名前→能力値
                id2n = {int(k): v for k, v in src["nojima_id2name"].items()}
                r["nearest_opp_name"] = id2n.get(a_snap["nearest_opp_pid"])
                r["nearest_opp_attrs"] = attrs.get(r["nearest_opp_name"] or "")
            else:
                r["nearest_opp_name"] = (r["nearest_opp_fmsh"] or {}).get("name")
        print(m["date"], len(by_date[m["date"]]), flush=True)
    return rows, dict(diag), attrs, fmsh


def agg(xs):
    if not xs:
        return dict(n=0)
    d = dict(n=len(xs), completed=sum(r["receiver_recorded"] for r in xs),
             fwd_med=med([r["fwd"] for r in xs], 1), lat_med=med([r["lat"] for r in xs], 1),
             dist_med=med([r["dist"] for r in xs], 1),
             end_lane=cnt([r["end_lane"] for r in xs]),
             flight_med=med([r["flight_sec"] for r in xs]),
             flight_range=[min(r["flight_sec"] for r in xs), max(r["flight_sec"] for r in xs)],
             height_med=med([r["max_height"] for r in xs]),
             height_class=cnt([r["height_class"] for r in xs]),
             chord_speed_med=med([r["chord_speed"] for r in xs], 1),
             lead_med=med([r["lead"] for r in xs], 1), lead_fwd_med=med([r["lead_fwd"] for r in xs], 1),
             target_moved_med=med([r["target_moved"] for r in xs], 1),
             closing_nearest_med=med([r["closing_nearest_opp"] for r in xs], 1),
             closing_same_med=med([r["closing_same_opp"] for r in xs], 1),
             ball_progress_med=med([r["ball_progress"] for r in xs], 3),
             opp_to_endpoint_at_kick_med=med(
                 [r["nearest_opp_to_endpoint_at_kick"]["dist"] for r in xs], 1),
             opp_closer_to_endpoint_at_kick=sum(
                 r["nearest_opp_to_endpoint_at_kick"]["dist"] < r["lead"] for r in xs),
             endpoint_margin_med=med(
                 [r["nearest_opp_to_endpoint_at_kick"]["dist"] - r["lead"] for r in xs], 1),
             target_to_ball_arrival_med=med([r["target_to_ball_at_arrival"] for r in xs], 1),
             opp_to_ball_arrival_med=med(
                 [r["nearest_opp_to_ball_at_completion"]["dist"] for r in xs], 1),
             df_freest_nearest_opp_med=med(
                 [r["df_line_nearest_opp_at_kick"][0] for r in xs
                  if r["df_line_nearest_opp_at_kick"]], 1),
             types=cnt([str(r["type"]) for r in xs]),
             df_free5_med=med([r["df_free5_at_kick"] for r in xs], 1),
             df_any_free5=sum(r["df_free5_at_kick"] > 0 for r in xs),
             target_names=cnt([r["target"]["name"].split()[-1] if r["target"]["name"] else None
                               for r in xs]),
             target_lines=cnt([r["target"]["line"] for r in xs]))
    for lab in ("kick", "arrival"):
        d[lab] = dict(
            nearest_opp_med=med([r[lab]["nearest_opp"] for r in xs], 1),
            opp_within3=sum(r[lab]["nearest_opp"] <= 3 for r in xs),
            opp_within5=sum(r[lab]["nearest_opp"] <= 5 for r in xs),
            free5=sum(r[lab]["nearest_opp"] > 5 for r in xs),
            own3=mean([r[lab]["own3"] for r in xs]), opp3=mean([r[lab]["opp3"] for r in xs]),
            own5=mean([r[lab]["own5"] for r in xs]), opp5=mean([r[lab]["opp5"] for r in xs]),
            own10=mean([r[lab]["own10"] for r in xs]), opp10=mean([r[lab]["opp10"] for r in xs]),
            diff5_med=med([r[lab]["diff5"] for r in xs], 1),
            diff10_med=med([r[lab]["diff10"] for r in xs], 1),
            outnumbered5=sum(r[lab]["diff5"] < 0 for r in xs),
            outnumbered10=sum(r[lab]["diff10"] < 0 for r in xs),
            no_teammate10=sum(r[lab]["own10"] == 0 for r in xs),
            nearest_own_med=med([r[lab]["nearest_own"] for r in xs], 1),
            goal_side_nearest=sum(r[lab]["nearest_opp_goal_side"] for r in xs),
            sandwiched5=sum(r[lab]["sandwiched5"] for r in xs),
            speed_med=med([r[lab]["speed"] for r in xs]),
            fast45=sum((r[lab]["speed"] or 0) > 4.5 for r in xs),
            facing_goal_med=med([r[lab]["facing_goal_deg"] for r in xs], 0),
            forward45=sum((r[lab]["facing_goal_deg"] or 999) <= 45 for r in xs),
            back135=sum((r[lab]["facing_goal_deg"] or 0) > 135 for r in xs),
            facing_ball_med=med([r[lab]["facing_ball_origin_deg"] for r in xs], 0))
    d["after10"] = dict(
        own_event=sum(r["after10"]["own_event"] for r in xs),
        own_nonclear=sum(r["after10"]["own_event_nonclear"] for r in xs),
        established=cnt([r["after10"]["established"] for r in xs]),
        shot_own_15=sum(r["shot_own_15"] > 0 for r in xs),
        shot_opp_15=sum(r["shot_opp_15"] > 0 for r in xs),
        shot_own_30=sum(r["shot_own_30"] > 0 for r in xs),
        shot_opp_30=sum(r["shot_opp_30"] > 0 for r in xs),
        box_ball=sum(r["box_ball_10s"] for r in xs),
        own_box_ball=sum(r["own_box_ball_10s"] for r in xs))
    d["after5_own_event"] = sum(r["after5"]["own_event"] for r in xs)
    return d


def summarize(rows):
    out = {}
    for side in SIDES:
        out[side] = {}
        for band in BANDS:
            xs = [r for r in rows if r["side"] == side and r["band"] == band]
            out[side][band] = dict(
                all=agg(xs),
                central=agg([r for r in xs if r["central"]]),
                noncentral=agg([r for r in xs if not r["central"]]),
                central_ok=agg([r for r in xs if r["central"] and r["receiver_recorded"]]),
                central_ng=agg([r for r in xs if r["central"] and not r["receiver_recorded"]]),
                ok=agg([r for r in xs if r["receiver_recorded"]]),
                ng=agg([r for r in xs if not r["receiver_recorded"]]))
    # 40m以上・中央を両軍合算（理由の内訳用。チーム別を置き換えない）
    c40 = [r for r in rows if r["band"] in ("40〜50m", "50m以上") and r["central"]]
    out["両軍40m以上中央"] = dict(all=agg(c40),
                                  ok=agg([r for r in c40 if r["receiver_recorded"]]),
                                  ng=agg([r for r in c40 if not r["receiver_recorded"]]))
    for side in SIDES:
        xs = [r for r in c40 if r["side"] == side]
        out[f"{side}40m以上中央"] = dict(all=agg(xs),
                                         ok=agg([r for r in xs if r["receiver_recorded"]]),
                                         ng=agg([r for r in xs if not r["receiver_recorded"]]))
    return out


def breakdown(rows):
    """理由の内訳: 40m以上・中央で、各条件の有無と完了。条件は事前に素朴な境界のみ。"""
    c40 = [r for r in rows if r["band"] in ("40〜50m", "50m以上") and r["central"]]
    conds = {
        "蹴った瞬間に相手5m以内（マーク付き）": lambda r: r["kick"]["nearest_opp"] <= 5,
        "蹴った瞬間に相手3m以内": lambda r: r["kick"]["nearest_opp"] <= 3,
        "接触時に相手3m以内": lambda r: r["arrival"]["nearest_opp"] <= 3,
        "接触時に5m圏で数的不利（本人込み）": lambda r: r["arrival"]["diff5"] < 0,
        "接触時に10m圏で数的不利": lambda r: r["arrival"]["diff10"] < 0,
        "接触時に挟まれ（5m以内の両側に相手）": lambda r: r["arrival"]["sandwiched5"],
        "最寄り相手がゴール側（接触時）": lambda r: r["arrival"]["nearest_opp_goal_side"],
        "ハイボール（最高点1.8m超）": lambda r: r["max_height"] > 1.8,
        "滞空3秒以上": lambda r: r["flight_sec"] >= 3,
        "リード10m以上（蹴った瞬間の本人→終点）": lambda r: r["lead"] >= 10,
        "接触時に前向きでない（ゴール方向45度超）":
            lambda r: (r["arrival"]["facing_goal_deg"] or 0) > 45,
        "接触時に速度4.5m/s以下": lambda r: (r["arrival"]["speed"] or 0) <= 4.5,
        "50m以上": lambda r: r["band"] == "50m以上",
        "蹴った瞬間に落下点（軌跡終点）へ相手の方が近い":
            lambda r: r["nearest_opp_to_endpoint_at_kick"]["dist"] < r["lead"],
        "実ボールが弦の90%未満で止まった（途中で切られた代理）":
            lambda r: (r["ball_progress"] or 1) < 0.9,
    }
    out = {}
    for name, xs0 in (("両軍", c40), ("ノジマ", [r for r in c40 if r["side"] == "ノジマ"]),
                      ("相手", [r for r in c40 if r["side"] == "相手"])):
        out[name] = dict(n=len(xs0), completed=sum(r["receiver_recorded"] for r in xs0), conds={})
        for cname, fn in conds.items():
            yes = [r for r in xs0 if fn(r)]; no = [r for r in xs0 if not fn(r)]
            out[name]["conds"][cname] = dict(
                yes=[sum(r["receiver_recorded"] for r in yes), len(yes)],
                no=[sum(r["receiver_recorded"] for r in no), len(no)],
                share_of_failures=[sum(not r["receiver_recorded"] for r in yes),
                                   sum(not r["receiver_recorded"] for r in xs0)])
    return out


def main():
    if "--figures-only" in sys.argv:
        data = json.loads(OUT.read_text(encoding="utf-8"))
        data["summary"] = summarize(data["rows"])
        data["breakdown"] = breakdown(data["rows"])
        OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    else:
        rows, diag, attrs, fmsh = extract()
        # 再現照合: 正本の帯別本数・完了
        exp = {"ノジマ": [(55, 55), (15, 15), (16, 11), (42, 6)],
               "相手": [(101, 101), (8, 8), (14, 8), (37, 9)]}
        for s in SIDES:
            for b, e in zip(BANDS, exp[s]):
                xs = [r for r in _base(rows) if r["side"] == s and r["band"] == b]
                assert (len(xs), sum(r["receiver_recorded"] for r in xs)) == e, (s, b)
        keep_drop = ("receiver", "receiver_at_kick", "receiver_at_completion")
        rows = [{k: v for k, v in r.items() if k not in keep_drop} for r in rows]
        data = dict(definitions="スクリプト冒頭のdocstringが正（FORMAT.md第9節13・16・17・18）",
                    diagnostics=diag, summary=summarize(rows), breakdown=breakdown(rows),
                    nojima_attrs=attrs, rows=rows)
        OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    pass  # Q-205 figures disabled
    print(json.dumps(data["diagnostics"], ensure_ascii=False))
    print(json.dumps(data["breakdown"], ensure_ascii=False, indent=1))


# ---------------------------------------------------------------- 図
NAVY, TEAL, RED, GREY = "#14365e", "#0e7c7b", "#c2504a", "#6b7280"


def setup_plt():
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
    plt.rcParams["axes.unicode_minus"] = False
    return plt


def figures(data):
    plt = setup_plt()
    S, rows = data["summary"], data["rows"]
    # 図1: 帯ごとに「受け手はどれだけフリーか」が崩れる（全宛先、中央は印）
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.6), gridspec_kw=dict(wspace=0.22))
    panels = [("kick", "蹴った瞬間: 受け手への最寄り相手（m）"),
              ("arrival", "最初の接触: 受け手への最寄り相手（m）")]
    for ax, (lab, title) in zip(axes[:2], panels):
        for x, b in enumerate(BANDS):
            for k, side in enumerate(SIDES):
                xs = [r for r in rows if r["side"] == side and r["band"] == b]
                xx = x + (k - 0.5) * 0.34
                for n, r in enumerate(xs):
                    jitter = ((n * 37) % 11 - 5) / 55
                    ax.scatter(xx + jitter, min(r[lab]["nearest_opp"], 16), s=30,
                               color=TEAL if r["receiver_recorded"] else RED,
                               marker="o" if r["receiver_recorded"] else "x",
                               alpha=0.75, linewidths=1.2)
                d = S[side][b]["all"]
                ax.plot([xx - 0.13, xx + 0.13], [d[lab]["nearest_opp_med"]] * 2,
                        color=NAVY, lw=2.6)
                ax.text(xx, 17.0, f"{d['completed']}/{d['n']}", ha="center", fontsize=8,
                        color=NAVY, weight="bold")
        ax.axhline(3, color=RED, ls="--", lw=1); ax.axhline(5, color=GREY, ls=":", lw=1)
        ax.text(3.62, 3.2, "3m", fontsize=9, color=RED)
        ax.set_xticks(range(4)); ax.set_xticklabels(
            [f"{b}\nノジマ｜相手" for b in BANDS], fontsize=9.5)
        ax.set_ylim(0, 18); ax.set_title(title, fontsize=11.5, color=NAVY, weight="bold")
        ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", alpha=0.18)
    axes[0].set_ylabel("最寄り相手までの距離（m、16mで打ち切り）")
    ax = axes[2]
    labels, own5, opp5 = [], [], []
    for b in BANDS:
        for side in SIDES:
            d = S[side][b]["all"]
            labels.append(f"{b.replace(chr(12316),chr(45))}\n{side} {d['n']}本")
            own5.append(d["arrival"]["own5"] + 1); opp5.append(d["arrival"]["opp5"])
    x = range(len(labels))
    ax.bar([i - 0.19 for i in x], own5, width=0.38, color=TEAL, label="味方（本人込み）")
    ax.bar([i + 0.19 for i in x], opp5, width=0.38, color=RED, label="相手")
    for i, (a_, b_) in enumerate(zip(own5, opp5)):
        ax.text(i - 0.19, a_ + 0.06, f"{a_:.1f}", ha="center", fontsize=8.5)
        ax.text(i + 0.19, b_ + 0.06, f"{b_:.1f}", ha="center", fontsize=8.5)
    ax.set_xticks(list(x)); ax.set_xticklabels(labels, fontsize=7.5, rotation=28, ha="right")
    ax.set_title("最初の接触: 受け手の5m圏の人数（平均）", fontsize=11.5, color=NAVY, weight="bold")
    ax.legend(frameon=False, fontsize=9); ax.set_ylim(0, max(own5 + opp5) * 1.25)
    ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", alpha=0.18)
    fig.suptitle("40mから先は「フリーな味方」がいなくなる（9試合288本、○=通った ×=通らず、太線=中央値、上段=完了/全体）",
                 fontsize=13.5, color=NAVY, weight="bold")
    fig.text(0.5, -0.02, "受け手=通った球は記録の受け手、通らなかった球は完了時刻の実ボール最寄り味方（代理）。GKは人数から除く。"
                         "距離帯は宛先の切り替わりを含む（FORMAT.md第9節16: 30〜40mは大外SB、40m以上は中央競り合い）。",
             ha="center", fontsize=9, color=GREY)
    fig.savefig(BASE / "t12-long-central-why-2026-12-11-fig1.png", dpi=170, bbox_inches="tight")
    plt.close(fig)

    # 図2: 滞空時間と寄せ（40m以上中央 vs 対照）
    fig, axes = plt.subplots(1, 2, figsize=(14.5, 5.8), gridspec_kw=dict(wspace=0.18))
    ax = axes[0]
    for r in rows:
        c40 = r["band"] in ("40〜50m", "50m以上") and r["central"]
        if not c40 and r["band"] in ("40〜50m", "50m以上"):
            continue
        ax.scatter(min(r["lead"], 26), min(r["nearest_opp_to_endpoint_at_kick"]["dist"], 26),
                   s=58 if c40 else 20,
                   color=(TEAL if r["receiver_recorded"] else RED) if c40 else "#c9ced6",
                   marker="o" if r["receiver_recorded"] else "x",
                   alpha=0.9 if c40 else 0.55, linewidths=1.4, zorder=3 if c40 else 1)
    ax.plot([0, 26], [0, 26], color=NAVY, ls="--", lw=1.2)
    ax.text(1, 24.5, "対角線より上＝受け手の方が落下点に近い", fontsize=9.5, color=NAVY)
    ax.text(25, 1.5, "下＝相手の方が近い", fontsize=9.5, color=RED, ha="right")
    ax.set_xlim(0, 27); ax.set_ylim(0, 27)
    ax.set_xlabel("蹴った瞬間: 受け手から落下点（軌跡終点）まで（m、26mで打ち切り）")
    ax.set_ylabel("一番近い相手から落下点まで（m）")
    ax.set_title("落下点への競争は、蹴った瞬間にほぼ負けている", fontsize=12, color=NAVY, weight="bold")
    from matplotlib.lines import Line2D
    ax.legend(handles=[Line2D([], [], marker="o", ls="", color=TEAL, label="40m以上・中央 通った（21本）", markersize=9),
                       Line2D([], [], marker="x", ls="", color=RED, label="40m以上・中央 通らず（52本）", markersize=9),
                       Line2D([], [], marker="o", ls="", color="#c9ced6", label="40m未満（対照179本）", markersize=8)],
              frameon=False, fontsize=9.5, loc="center right")
    ax.spines[["top", "right"]].set_visible(False); ax.grid(alpha=0.18)
    ax = axes[1]
    groups = [(f"{b}\n{s} "+str((S[s][b]["central"] if b in ("40〜50m", "50m以上") else S[s][b]["all"])["n"])+"本", S[s][b]["central"] if b in ("40〜50m", "50m以上") else S[s][b]["all"])
              for b in BANDS for s in SIDES]
    x = range(len(groups))
    fl = [d["flight_med"] for _, d in groups]; ht = [d["height_med"] for _, d in groups]
    ax.bar([i - 0.19 for i in x], fl, width=0.38, color=NAVY, label="滞空時間の中央値（秒）")
    ax.bar([i + 0.19 for i in x], ht, width=0.38, color="#e8a13a", label="弾道最高点の中央値（m）")
    for i, (_, d) in enumerate(groups):
        ax.text(i - 0.19, d["flight_med"] + 0.12, f"{d['flight_med']:.1f}", ha="center", fontsize=9)
        ax.text(i + 0.19, d["height_med"] + 0.12, f"{d['height_med']:.1f}", ha="center", fontsize=9)
    ax.axhline(1.8, color=RED, ls="--", lw=1)
    ax.text(7.6, 1.9, "ハイボール境界1.8m", fontsize=8.5, color=RED, ha="right")
    ax.set_xticks(list(x)); ax.set_xticklabels([g for g, _ in groups], fontsize=8.5)
    ax.set_title("球質: 40m以上は高く・長く飛ぶ（40m以上は中央のみ、未満は全部）",
                 fontsize=11.5, color=NAVY, weight="bold")
    ax.legend(frameon=False, fontsize=9.5); ax.set_ylim(0, max(fl + ht) * 1.22)
    ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", alpha=0.18)
    fig.suptitle("人は遠く、球は高く長く飛ぶ（9試合、中央=軌跡終点 |lx|≤9.16m）",
                 fontsize=13.5, color=NAVY, weight="bold")
    fig.savefig(BASE / "t12-long-central-why-2026-12-11-fig2.png", dpi=170, bbox_inches="tight")
    plt.close(fig)

    # 図3: 直接完了／セカンドボール回収／相手のまま（10秒）
    fig, ax = plt.subplots(figsize=(13.5, 5.8))
    cats = []
    for b in ("40〜50m", "50m以上"):
        for lane, key in (("中央", True), ("中央以外", False)):
            for side in SIDES:
                xs = [r for r in rows if r["side"] == side and r["band"] == b and r["central"] == key]
                if xs:
                    cats.append((f"{b} {lane}\n{side}（{len(xs)}本）", xs))
    for x, (label, xs) in enumerate(cats):
        direct = sum(r["receiver_recorded"] for r in xs)
        second = sum(not r["receiver_recorded"] and r["after10"]["own_event"] for r in xs)
        none = len(xs) - direct - second
        bottom = 0
        for v, c, name in ((direct, TEAL, "直接通った"), (second, "#8fc1b5", "通らず→10秒以内に自軍イベント"),
                           (none, "#d1d5db", "10秒以内に自軍イベントなし")):
            if v:
                ax.bar(x, v / len(xs) * 100, bottom=bottom, color=c, width=0.62,
                       edgecolor="white", label=name)
                ax.text(x, bottom + v / len(xs) * 50, str(v), ha="center", va="center",
                        fontsize=11, weight="bold", color="white" if c == TEAL else "#374151")
            bottom += v / len(xs) * 100
        est = sum(r["after10"]["established"] == "蹴った側" for r in xs)
        ax.text(x, 103, f"保持確立代理\n{est}/{len(xs)}", ha="center", fontsize=9, color=NAVY, weight="bold")
    h, l = [], []
    for hh, ll in zip(*ax.get_legend_handles_labels()):
        if ll not in l:
            h.append(hh); l.append(ll)
    ax.legend(h, l, frameon=False, fontsize=9.5, loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=3)
    ax.set_xticks(range(len(cats))); ax.set_xticklabels([c for c, _ in cats], fontsize=9.5)
    ax.set_ylabel("割合（%、棒の中は実数）"); ax.set_ylim(0, 118)
    ax.set_title("セカンドボールまで含めても、50m以上・中央で保持を確立できるのは1/3前後（完了時刻から10秒、再開イベント除外）",
                 fontsize=12.5, color=NAVY, weight="bold")
    ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", alpha=0.18)
    fig.text(0.5, -0.06, "保持確立代理=10秒以内のボールイベント列（スローイン・FK・コーナー除外）で先に2本連続を記録した側。"
                         "「自軍イベント」にはクリア等（種別24）も含むため、保持とは限らない。",
             ha="center", fontsize=9, color=GREY)
    fig.savefig(BASE / "t12-long-central-why-2026-12-11-fig3.png", dpi=170, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()

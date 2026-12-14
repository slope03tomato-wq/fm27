#!/usr/bin/env python3
"""F-15（旧U-15）開始経路の内訳と T-18（旧U-18）Otake受領・シュート内訳（2026-12-11、ノエル）。

物差し: FORMAT.md 第9節＋ fmlens_metrics.py。
  - xGはシュート単位帰属のみ（FM.assign_shot_xg）。旧JSONのxGは引用しない
    （T-20明細のxGはシュート単位帰属済みの現行方式なので、進入の形との
    接続にだけ再利用し、出所を明記する）。
  - 種別24（クリア等）の completionTick は着地時刻に使わない。本書では
    種別24は「直前のボールイベントが自軍のクリア等だった」という経路の
    同定にだけ使い、着地・回収時刻の測定はしない。
  - セットプレー除外は除外区間方式（FM.setpiece_exclusion_intervals＋
    apply_setpiece_split）。ただしF-15の主母数は既存87局面の再現のため
    母数の切り方を変えず（第9節7）、除外区間方式は感度として併記する。
    スローイン・GK配球・キックオフは除外しない。
  - レーン境界 |lx|<=9.16 中央／<=20.16 ハーフスペース／それ以外ワイド、
    ポケット＝ハーフスペースかつペナルティエリア内、クロスは蹴ったレーン別。
    時間は90分制（分の数値のみ）。

F-15の母数: long-possession-analysis.py の保持局面（possessionが同一チームで
  続く区間、Noneが2秒超で切る）で、相手局面960局面のうち開始フレームの
  ボールが相手基準ファイナルサードの87局面（nightly-2d-recheck-2026-12-10.py
  と同一手順。シュート率12.6%・xG/局面0.0171・継続中央値29.5秒の再現を
  先に確認し、合わなければ停止する）。
  開始経路の定義（結果を見る前に固定。優先順で排他）:
    1. 再開（スローイン／コーナー／FK）: 局面内の最初のボールイベント
       （シュート・パス・クロス・種別24）が相手のもので、flagsに
       スローイン(8)／コーナー(64)／FK(16)のいずれかがある。
       保持表示は再開の蹴り出しより前に相手へ移るため、開始から
       最初のボールイベントまでの秒数を「待ち時間」として併記する。
    2. 自軍クリア等（種別24）の回収: 局面開始直前のボールイベントが
       ノジマの種別24で、再開を挟まない。
    3. 奪取（保持の直接の入れ替わり）: 開始直前に保持表示があった側が
       ノジマで、上記に当たらない。
    4. こぼれ・競り合いの切れ直し: 開始直前に保持表示があった側も相手で、
       Noneが2秒超続いて局面が切れたもの（同じ攻めの続きでありうる）。
    5. 不明・境界: 直前の保持表示がない等。
  注意: 種別52〜54・31等の非ボールイベントの意味は同定していないため、
  経路の判定には使わない（タックル／インターセプトの区別はしない）。

T-18の母数: 受領は完了パス（種別7、スローインflags 8を除く）の受け手が
  Otake（sasai-hazekawa-load-analysis.json の roster の pid。出場772.2分も
  同出所）の205回のはずで、再現を確認する。受領位置はパスの軌跡終点。
  クロス（種別12/13/15/16）・スローインで受け手記録がOtakeのものは
  母数の外として別掲する。シュートは種別1〜5の15本のはず（種別1＝得点）。
  進入の形（線・速度×向き）は t20-opponent-contrast-2026-12-11.json の
  ノジマ342局面明細（オープンプレー、弾道を除いたエリア到達、1局面の
  最初の進入。速度4.5m/s超・向き45度以内＝FORMAT第9節9）を pid で接続する。
  明細は1局面の最初のシュートしか選手を持たないため、接続できた本数を
  分母として明記する。

出力: daytime-f15-t18-2026-12-11.json ＋ 図2枚PNG
再実行: python3 daytime-f15-t18-2026-12-11.py（9試合解析に数分）
"""
import collections, importlib.util, json, math, os, pathlib, pickle
import statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "data/2029-30/cross-ledger"))
import build_cross_ledger as B  # noqa: E402
import fmlens_metrics as FM  # noqa: E402
_spec = importlib.util.spec_from_file_location("LP", BASE / "long-possession-analysis.py")
LP = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(LP)

ROSTER = json.loads((BASE / "sasai-hazekawa-load-analysis.json").read_text())["roster"]
PID2NAME = {v["pid"]: k for k, v in ROSTER.items()}
OTAKE = ROSTER["Otake"]["pid"]; OTAKE_MIN = ROSTER["Otake"]["minutes"]
LANES = ("中央", "ハーフスペース", "ワイド")
ROUTES = ("スローイン再開", "コーナー再開", "FK再開", "自軍クリア等（種別24）の回収",
          "奪取（保持の直接の入れ替わり）", "こぼれ・競り合いの切れ直し", "不明・境界")


def pct(k, n):
    return round(100 * k / n, 1) if n else None


def med(xs, nd=1):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), nd) if xs else None


def agg(rs):
    n = len(rs)
    if not n:
        return dict(n=0)
    return dict(n=n, shot_seqs=sum(r["shots"] > 0 for r in rs),
                shots=sum(r["shots"] for r in rs),
                shot_rate_pct=pct(sum(r["shots"] > 0 for r in rs), n),
                xg=round(sum(r["xg"] for r in rs), 3),
                xg_per=round(sum(r["xg"] for r in rs) / n, 4),
                goals=sum(r["goals"] for r in rs),
                dur_med=med([r["dur"] for r in rs]),
                wait_n=sum(r["wait_s"] is not None for r in rs),
                wait_med=med([r["wait_s"] for r in rs]),
                active_med=med([r["active_s"] for r in rs]))


def load_matches():
    cache = os.environ.get("FM27_CACHE")
    if cache and pathlib.Path(cache).exists():
        return pickle.loads(pathlib.Path(cache).read_bytes())
    data = []
    for m in B.collect_matches():
        frames, events = LP.prepare_frames(m)
        data.append(dict(m=m, frames=frames, events=events, orient=dict(B.ORIENT)))
        print(m["date"], m["opponent"], flush=True)
    return data


def main():
    f15, opp_third, opp_all, receptions, extra_recv, shots_all, diag = [], [], 0, [], [], [], []
    opp_base = 0
    BASELINE_DATES = {"2029-08-26","2029-09-01","2029-09-16","2029-09-22","2029-09-26","2029-10-07","2029-10-13","2029-10-20","2029-10-24"}  # Q-147当日分: 門は既存9試合分の部分集合で再現（Q-132と同形）
    noj_seqs_by_match = {}
    for d in load_matches():
        m, frames, events = d["m"], d["frames"], d["events"]
        B.ORIENT.clear(); B.ORIENT.update(d["orient"])
        noj = m["nojima"]; opp = "away" if noj == "home" else "home"
        sign = 1 if noj == "home" else -1
        by = {f["tick"]: i for i, f in enumerate(frames)}
        for e in events:
            e["_i"] = by.get(e["tick"])
        ev = sorted((e for e in events if e["_i"] is not None),
                    key=lambda e: (e["tick"], e["eventIndex"]))
        for t in ("home", "away"):
            dg = FM.assign_shot_xg(
                frames, ev, t,
                xg_of_frame=lambda f, tt: f["hxg" if tt == "home" else "axg"],
                idx_key="_i", type_key="eventType")
            diag.append(dict(date=m["date"], team="ノジマ" if t == noj else "相手",
                             shots=dg["shots"], xg_steps=dg["xg_steps"],
                             matched=dg["matched"], unmatched=dg["unmatched_steps"],
                             step_before_shot=dg["step_before_shot"]))

        def conv(per, x, y):   # ノジマ攻撃方向基準
            lx, ay = B.norm(per, x, y)
            return sign * lx, sign * ay

        def epos(e, end=False):
            per = frames[e["_i"]]["per"]
            if end and e["traj"]:
                return conv(per, e["traj"][-1][0], e["traj"][-1][1])
            return conv(per, e["lat"], e["lon"])

        ball_ev = [e for e in ev if e["eventType"] in FM.BALL_TYPES]
        intervals = {t: FM.setpiece_exclusion_intervals(
            frames, t, [e for e in ev if e["team"] == t]) for t in (noj, opp)}

        # ------------------------------------------------ F-15
        seqs = LP.enrich(m, frames, events, opp)
        opp_all += len(seqs)
        if m["date"] in BASELINE_DATES:
            opp_base += len(seqs)
        for (a, b), s in zip(LP.seq_indices(frames, opp), seqs):
            _sh = [e for e in ball_ev if e["team"] == opp
                   and e["eventType"] in FM.SHOT_TYPES
                   and frames[a]["tick"] <= e["tick"] <= frames[b]["tick"]]
            opp_third.append(dict(third=s["third"], dur=s["dur"], wait_s=None,
                                  active_s=None, shots=len(_sh), beleza=s["beleza"],
                                  xg=round(sum(e["_xg"] for e in _sh), 4),
                                  goals=sum(e["eventType"] == 1 for e in _sh)))
            if s["third"] != "ファイナルサード":
                continue
            fa, fb = frames[a], frames[b]
            inside = [e for e in ball_ev if fa["tick"] <= e["tick"] <= fb["tick"]]
            sh = [e for e in inside if e["team"] == opp and e["eventType"] in FM.SHOT_TYPES]
            first = inside[0] if inside else None
            prev = [e for e in ball_ev if e["tick"] < fa["tick"]
                    and frames[e["_i"]]["per"] == fa["per"]]
            prev = prev[-1] if prev else None
            j = a - 1
            while j >= 0 and frames[j]["per"] == fa["per"] and frames[j]["poss"] is None:
                j -= 1
            prevposs = frames[j]["poss"] if j >= 0 and frames[j]["per"] == fa["per"] else None
            route = "不明・境界"
            if first is not None and first["team"] == opp and first["flags"] & (
                    FM.THROW_BIT | FM.CORNER_BIT | FM.FK_BIT):
                route = ("コーナー再開" if first["flags"] & FM.CORNER_BIT else
                         "FK再開" if first["flags"] & FM.FK_BIT else "スローイン再開")
            elif prev is not None and prev["team"] == noj and prev["eventType"] == FM.CLEAR_TYPE:
                route = "自軍クリア等（種別24）の回収"
            elif prevposs == noj:
                route = "奪取（保持の直接の入れ替わり）"
            elif prevposs == opp:
                route = "こぼれ・競り合いの切れ直し"
            wait = (round((frames[first["_i"]]["dt"] - fa["dt"]) / 4, 2)
                    if first is not None else None)
            split = FM.apply_setpiece_split(a, b, intervals[opp])
            ob = split["open_b"]
            osh = ([e for e in sh if e["tick"] <= frames[ob]["tick"]]
                   if ob >= a else [])
            f15.append(dict(
                date=m["date"], opponent=m["opponent"], beleza=s["beleza"],
                minute=s["minute"], lane=s["lane"], dur=s["dur"],
                ball_lx=s["m0"]["ball_lx"], ball_ay=s["m0"]["ball_ay"],
                halfL=fa["halfL"], beyond_goal_line=s["m0"]["ball_ay"] > fa["halfL"],
                score_noj=-s["score"], route=route, wait_s=wait,
                active_s=round(s["dur"] - wait, 2) if wait is not None else None,
                first_ball=None if first is None else dict(
                    team="相手" if first["team"] == opp else "ノジマ",
                    type=first["eventType"], flags=first["flags"]),
                prev_ball=None if prev is None else dict(
                    team="相手" if prev["team"] == opp else "ノジマ",
                    type=prev["eventType"], flags=prev["flags"],
                    before_s=round((fa["dt"] - frames[prev["_i"]]["dt"]) / 4, 2)),
                prev_poss=None if prevposs is None else ("相手" if prevposs == opp else "ノジマ"),
                shots=len(sh), xg=round(sum(e["_xg"] for e in sh), 4),
                goals=sum(e["eventType"] == 1 for e in sh),
                shot_minutes=[round(frames[e["_i"]]["dt"] / 240, 1) for e in sh],
                shot_after_start_s=[round((frames[e["_i"]]["dt"] - fa["dt"]) / 4, 1) for e in sh],
                shot_after_first_ball_s=(
                    [round((frames[e["_i"]]["dt"] - frames[first["_i"]]["dt"]) / 4, 1)
                     for e in sh] if first is not None else []),
                setpiece_cut=split["cut_type"], setpiece_kind=split["kind"],
                open_n=int(ob >= a),
                open_dur=round((frames[ob]["dt"] - fa["dt"]) / 4, 2) if ob >= a else None,
                open_shots=len(osh), open_xg=round(sum(e["_xg"] for e in osh), 4),
                open_goals=sum(e["eventType"] == 1 for e in osh)))

        # ------------------------------------------------ T-18
        nidx = LP.seq_indices(frames, noj)
        noj_seqs_by_match[m["date"]] = nidx

        def seq_of(i):
            for k, (a, b) in enumerate(nidx):
                if a <= i <= b:
                    return k, a, b
            return None, None, None

        halfL = frames[-1]["halfL"]
        for e in ev:
            if e["team"] != noj:
                continue
            f = frames[e["_i"]]
            if e["receiverId"] == OTAKE and e["eventType"] in (
                    (7,) + FM.CROSS_TYPES):
                lx, ay = epos(e, end=True); klx, kay = epos(e)
                ci = by.get(e["completionTick"], e["_i"])
                rslot = e["receiverSlot"] + (18 if noj == "away" else 0)
                me = [p for p in frames[ci][noj] if p[0] == rslot]
                nearest = (round(min(math.hypot(p[1] - me[0][1], p[2] - me[0][2])
                                     for p in frames[ci][opp]), 2)
                           if me and frames[ci][opp] else None)
                row = dict(date=m["date"], opponent=m["opponent"],
                           beleza="ベレーザ" in m["opponent"],
                           minute=round(f["dt"] / 240, 1), type=e["eventType"],
                           flags=e["flags"], from_pid=e["playerId"],
                           from_name=PID2NAME.get(e["playerId"], "不明"),
                           lx=round(lx, 2), ay=round(ay, 2), kick_lx=round(klx, 2),
                           kick_ay=round(kay, 2), lane=FM.lane_of(lx),
                           third=FM.third_of(ay, halfL),
                           in_box=FM.in_box(lx, ay, halfL),
                           pocket=FM.is_pocket(lx, ay, halfL),
                           nearest_opp_m=nearest, tick=e["tick"], _i=e["_i"],
                           seq=seq_of(e["_i"])[0],
                           in_setpiece_interval=any(lo <= e["_i"] <= hi
                                                    for lo, hi, _, _ in intervals[noj]))
                if e["eventType"] == 7 and not e["flags"] & FM.THROW_BIT:
                    receptions.append(row)
                else:
                    row["kind"] = ("スローイン" if e["flags"] & FM.THROW_BIT else
                                   "コーナー" if e["flags"] & FM.CORNER_BIT else
                                   "FK" if e["flags"] & FM.FK_BIT else "オープンプレーのクロス")
                    extra_recv.append(row)
            if e["eventType"] in FM.SHOT_TYPES:
                lx, ay = epos(e)
                k, a, b = seq_of(e["_i"])
                prevs = [x for x in ball_ev if x["tick"] < e["tick"]
                         and frames[x["_i"]]["per"] == f["per"]
                         and (a is None or x["_i"] >= a)]
                p = prevs[-1] if prevs else None
                if p is None:
                    supply = "局面内の直前ボールイベントなし"
                elif p["team"] != noj:
                    supply = "直前は相手のボールイベント"
                elif p["eventType"] in FM.CROSS_TYPES:
                    supply = "クロスの次"
                elif p["eventType"] in FM.SHOT_TYPES:
                    supply = "シュートの次（こぼれ等）"
                elif p["eventType"] == FM.CLEAR_TYPE:
                    supply = "種別24の次"
                elif p["playerId"] == e["playerId"]:
                    supply = "自分のパスの次（運び・持ち直し等）"
                else:
                    supply = "味方のパスの次"
                shots_all.append(dict(
                    date=m["date"], opponent=m["opponent"],
                    beleza="ベレーザ" in m["opponent"],
                    minute=round(f["dt"] / 240, 1), pid=e["playerId"],
                    name=PID2NAME.get(e["playerId"], "不明"), type=e["eventType"],
                    flags=e["flags"], goal=e["eventType"] == 1, xg=e["_xg"],
                    lx=round(lx, 2), ay=round(ay, 2), halfL=halfL,
                    depth_m=round(halfL - ay, 2),
                    goal_dist_m=round(math.hypot(lx, halfL - ay), 2),
                    lane=FM.lane_of(lx), third=FM.third_of(ay, halfL),
                    in_box=FM.in_box(lx, ay, halfL), pocket=FM.is_pocket(lx, ay, halfL),
                    score_noj=(f["hg"] - f["ag"]) if noj == "home" else (f["ag"] - f["hg"]),
                    seq=k, supply=supply,
                    supply_from=None if p is None else PID2NAME.get(p["playerId"], "不明"),
                    supply_kick_lane=None if p is None else FM.lane_of(epos(p)[0]),
                    supply_receiver_is_shooter=bool(p and p["receiverId"] == e["playerId"]),
                    supply_before_s=None if p is None else round(
                        (f["dt"] - frames[p["_i"]]["dt"]) / 4, 2),
                    seq_start_before_s=None if a is None else round(
                        (f["dt"] - frames[a]["dt"]) / 4, 1),
                    seq_start_third=None if a is None else FM.third_of(
                        frames[a]["bay"], halfL),
                    in_setpiece_interval=any(lo <= e["_i"] <= hi
                                             for lo, hi, _, _ in intervals[noj]),
                    tick=e["tick"]))

    # ---------------------------------------------------- 再現確認
    repro = dict(opp_seqs=opp_all, f15=agg(f15),
                 f15_by_lane={ln: agg([r for r in f15 if r["lane"] == ln]) for ln in LANES},
                 otake_receptions=len(receptions),
                 otake_ft_receptions=sum(r["third"] == "ファイナルサード" for r in receptions),
                 otake_shots=sum(r["pid"] == OTAKE for r in shots_all),
                 team_shots=len(shots_all), xg_diag=diag)
    f15_b = [r for r in f15 if r["date"] in BASELINE_DATES]
    assert opp_base == 960 and len(f15_b) == 87, repro
    _fb = agg(f15_b)
    assert _fb["shot_rate_pct"] == 12.6 and _fb["xg_per"] == 0.0171 and _fb["dur_med"] == 29.5, _fb
    assert [(agg([r for r in f15_b if r["lane"] == ln])["n"], agg([r for r in f15_b if r["lane"] == ln])["xg_per"]) for ln in LANES] == [(11, 0.0382), (25, 0.0249), (51, 0.0087)]
    _rb = [r for r in receptions if r["date"] in BASELINE_DATES]
    _sb = [r for r in shots_all if r["date"] in BASELINE_DATES]
    assert len(_rb) == 205 and sum(r["third"] == "ファイナルサード" for r in _rb) == 62 and sum(r["pid"] == OTAKE for r in _sb) == 15, repro
    print("REPRO OK 相手960・F-15 87局面（12.6%・0.0171・29.5秒、レーン別一致）／"
          "Otake受領205・ファイナル62・シュート15")

    # ---------------------------------------------------- F-15 集計
    def open_agg(rs):
        rs = [r for r in rs if r["open_n"]]
        return dict(n=len(rs), shot_seqs=sum(r["open_shots"] > 0 for r in rs),
                    shots=sum(r["open_shots"] for r in rs),
                    shot_rate_pct=pct(sum(r["open_shots"] > 0 for r in rs), len(rs)),
                    xg=round(sum(r["open_xg"] for r in rs), 3),
                    xg_per=round(sum(r["open_xg"] for r in rs) / len(rs), 4) if rs else None,
                    dur_med=med([r["open_dur"] for r in rs]))

    restart = [r for r in f15 if r["route"].endswith("再開")]
    live = [r for r in f15 if not r["route"].endswith("再開")]
    f15_out = dict(
        all=agg(f15),
        opp_by_start_third={t: agg([r for r in opp_third if r["third"] == t])
                            for t in ("自陣サード", "ミドルサード", "ファイナルサード")},
        by_route={rt: agg([r for r in f15 if r["route"] == rt]) for rt in ROUTES},
        lane_x_route={ln: {rt: agg([r for r in f15 if r["lane"] == ln and r["route"] == rt])
                           for rt in ROUTES if any(r["lane"] == ln and r["route"] == rt
                                                   for r in f15)} for ln in LANES},
        restart_vs_live=dict(再開3種=agg(restart), 再開以外=agg(live)),
        beleza=dict(
            ベレーザ2試合=agg([r for r in f15 if r["beleza"]]),
            ベレーザ除外7試合=agg([r for r in f15 if not r["beleza"]]),
            by_route_no_beleza={rt: agg([r for r in f15 if r["route"] == rt and not r["beleza"]])
                                for rt in ROUTES},
            by_route_beleza={rt: agg([r for r in f15 if r["route"] == rt and r["beleza"]])
                             for rt in ROUTES},
            by_lane_no_beleza={ln: agg([r for r in f15 if r["lane"] == ln and not r["beleza"]])
                               for ln in LANES},
            by_match={d0: agg([r for r in f15 if r["date"] == d0])
                      for d0 in sorted({r["date"] for r in f15})}),
        setpiece_exclusion_sensitivity=dict(
            note="除外区間方式。保持表示はコーナー／FKの蹴り出し前に相手へ移るため、"
                 "再開局面は蹴り出し前の待ち時間だけがオープンプレー側に残る",
            cut_counts=dict(collections.Counter(str(r["setpiece_cut"]) for r in f15)),
            open_play=open_agg(f15),
            open_by_lane={ln: open_agg([r for r in f15 if r["lane"] == ln]) for ln in LANES},
            corner_fk_routes_removed=agg([r for r in f15
                                          if r["route"] not in ("コーナー再開", "FK再開")])),
        duration_diagnostics=dict(
            wait_over_10s=sum((r["wait_s"] or 0) > 10 for r in f15),
            wait_over_20s=sum((r["wait_s"] or 0) > 20 for r in f15),
            no_ball_event=sum(r["first_ball"] is None for r in f15),
            negative_dur=[{k: r[k] for k in ("date", "minute", "lane", "dur", "route", "wait_s")}
                          for r in f15 if r["dur"] < 0],
            beyond_goal_line=sum(r["beyond_goal_line"] for r in f15),
            beyond_goal_line_by_route=dict(collections.Counter(
                r["route"] for r in f15 if r["beyond_goal_line"])),
            dur_total_s=round(sum(r["dur"] for r in f15), 1),
            wait_total_s=round(sum(r["wait_s"] or 0 for r in f15 if (r["wait_s"] or 0) > 0), 1)),
        shot_seqs_detail=[r for r in f15 if r["shots"]],
        records=f15)

    # ---------------------------------------------------- T-18 集計
    osh = [r for r in shots_all if r["pid"] == OTAKE]
    rest = [r for r in shots_all if r["pid"] != OTAKE]

    def shot_agg(rs):
        n = len(rs)
        return dict(n=n, goals=sum(r["goal"] for r in rs),
                    xg=round(sum(r["xg"] for r in rs), 3),
                    xg_per_shot=round(sum(r["xg"] for r in rs) / n, 4) if n else None,
                    in_box=sum(r["in_box"] for r in rs),
                    central=sum(r["lane"] == "中央" for r in rs),
                    pocket=sum(r["pocket"] for r in rs),
                    depth_med=med([r["depth_m"] for r in rs], 2),
                    goal_dist_med=med([r["goal_dist_m"] for r in rs], 2))

    # 得点数がxGの並びからどれだけ珍しいか（各シュート独立・確率はそのxG）
    dist = [1.0]
    for r in osh:
        p = min(max(r["xg"], 0.0), 1.0)
        dist = [round((dist[k] * (1 - p) if k < len(dist) else 0)
                      + (dist[k - 1] * p if k else 0), 6) for k in range(len(dist) + 1)]
    goals_n = sum(r["goal"] for r in osh)

    t20 = json.loads((BASE / "t20-opponent-contrast-2026-12-11.json").read_text())
    recs = t20["teams"]["ノジマ"]["records"]
    ent = [r for r in recs if r.get("entrant_pid") == OTAKE]
    first_shooter = [r for r in recs if r.get("shooter_pid") == OTAKE]
    for r in osh:   # 同日・最初のシュートがOtakeで地点が近い明細を接続
        cand = [x for x in first_shooter if x["date"] == r["date"]
                and abs(x.get("first_shot_depth_m", 99) - r["depth_m"]) < 0.6
                and abs(x.get("first_shot_lx", 99) - r["lx"]) < 0.6]
        r["t20"] = None if len(cand) != 1 else {k: cand[0].get(k) for k in (
            "seq_id", "entry_edge", "what_choice", "how_speed_x_facing",
            "where_reception_region", "when_transition", "entrant_pid",
            "seconds_ft_to_box", "seconds_entry_to_shot")}
        if r["t20"]:
            r["t20"]["entrant_is_otake"] = r["t20"]["entrant_pid"] == OTAKE

    def recv_agg(rs, per90=True):
        # per90 は全772.2分に対する密度。試合を絞った層では出場分が別なので出さない
        return dict(n=len(rs),
                    per90=round(len(rs) * 90 / OTAKE_MIN, 2) if per90 else None,
                    nearest_opp_med=med([r["nearest_opp_m"] for r in rs], 2),
                    in_box=sum(r["in_box"] for r in rs), pocket=sum(r["pocket"] for r in rs))

    # 受領の後に同じ局面でOtake自身が打ったか（本数のみ。窓のxGは作らない）
    for r in receptions:
        later = [s for s in osh if s["date"] == r["date"] and s["seq"] == r["seq"]
                 and s["tick"] > r["tick"]]
        r["own_shot_later_same_seq"] = bool(later)

    t18_out = dict(
        minutes=OTAKE_MIN,
        receptions=dict(
            all=recv_agg(receptions),
            third_x_lane={t: {ln: recv_agg([r for r in receptions
                                            if r["third"] == t and r["lane"] == ln])
                              for ln in LANES}
                          for t in ("自陣サード", "ミドルサード", "ファイナルサード")},
            by_supplier=dict(collections.Counter(r["from_name"] for r in receptions).most_common()),
            ft_by_supplier=dict(collections.Counter(
                r["from_name"] for r in receptions if r["third"] == "ファイナルサード").most_common()),
            in_setpiece_interval=sum(r["in_setpiece_interval"] for r in receptions),
            own_shot_later_same_seq=dict(
                all=f"{sum(r['own_shot_later_same_seq'] for r in receptions)}/{len(receptions)}",
                ft={ln: f"{sum(r['own_shot_later_same_seq'] for r in receptions if r['third']=='ファイナルサード' and r['lane']==ln)}"
                        f"/{sum(1 for r in receptions if r['third']=='ファイナルサード' and r['lane']==ln)}"
                    for ln in LANES},
                note="同じ保持局面の中で受領の後に本人が打った受領の数。1つのシュートに複数の"
                     "受領が対応しうる集中場所の指標で、因果ではない"),
            beleza=dict(ベレーザ2試合=recv_agg([r for r in receptions if r["beleza"]], per90=False),
                        ベレーザ除外=recv_agg([r for r in receptions if not r["beleza"]], per90=False),
                        ft_ベレーザ=sum(1 for r in receptions if r["beleza"]
                                        and r["third"] == "ファイナルサード"),
                        ft_ベレーザ除外=sum(1 for r in receptions if not r["beleza"]
                                            and r["third"] == "ファイナルサード"))),
        extra_receptions_outside_denominator=dict(
            counts=dict(collections.Counter(r["kind"] for r in extra_recv)),
            detail=[{k: r[k] for k in ("date", "minute", "kind", "from_name", "lane",
                                       "third", "in_box", "pocket")} for r in extra_recv]),
        shots=dict(
            otake=shot_agg(osh), team_rest=shot_agg(rest), team_all=shot_agg(shots_all),
            by_lane={ln: shot_agg([r for r in osh if r["lane"] == ln]) for ln in LANES},
            by_supply={k: shot_agg([r for r in osh if r["supply"] == k])
                       for k in sorted({r["supply"] for r in osh})},
            setpiece_interval=shot_agg([r for r in osh if r["in_setpiece_interval"]]),
            open_play=shot_agg([r for r in osh if not r["in_setpiece_interval"]]),
            beleza=shot_agg([r for r in osh if r["beleza"]]),
            no_beleza=shot_agg([r for r in osh if not r["beleza"]]),
            by_score={k: shot_agg([r for r in osh if (r["score_noj"] > 0) == (k == "リード")
                                   and (r["score_noj"] == 0) == (k == "同点")])
                      for k in ("リード", "同点", "ビハインド")},
            goals_vs_xg=dict(goals=goals_n, xg=round(sum(r["xg"] for r in osh), 3),
                             excess=round(goals_n - sum(r["xg"] for r in osh), 3),
                             p_at_least_this_many=round(sum(dist[goals_n:]), 4),
                             goal_count_distribution=dist,
                             note="各シュートが独立で得点確率＝そのxGとした場合の目安。"
                                  "xG自体の較正は未検証"),
            detail=osh),
        t20_link=dict(
            note="t20-opponent-contrast-2026-12-11.json ノジマ342局面（オープンプレー・"
                 "弾道を除いたエリア到達・1局面の最初の進入）。速度4.5m/s超・向き45度以内",
            entrant_otake_n=len(ent),
            entrant_of_167=f"{len(ent)}/167",
            entrant_how=dict(collections.Counter(r.get("how_speed_x_facing") for r in ent)),
            entrant_edge=dict(collections.Counter(r["entry_edge"] for r in ent)),
            entrant_reception=dict(collections.Counter(
                r.get("where_reception_region") for r in ent)),
            entrant_phases=dict(xg=round(sum(r["xg"] for r in ent), 3),
                                shots=sum(r["shots"] for r in ent),
                                goals=sum(r["goals"] for r in ent),
                                shot_seqs=sum(r["shots"] > 0 for r in ent)),
            shots_linked=sum(r["t20"] is not None for r in osh),
            shots_total=len(osh)),
        reception_records=[{k: v for k, v in r.items() if k != "_i"} for r in receptions])

    out = dict(title="F-15（旧U-15）開始経路の内訳／T-18（旧U-18）Otake受領・シュート内訳",
               reproduction=repro, f15=f15_out, t18=t18_out)
    (BASE / "daytime-f15-t18-2026-12-11.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    make_figs(f15, receptions, osh, rest)
    print(json.dumps(dict(f15={k: v for k, v in f15_out.items()
                                if k not in ("records", "shot_seqs_detail")},
                          t18={k: v for k, v in t18_out.items()
                               if k != "reception_records"}),
                     ensure_ascii=False, indent=1))


def make_figs(f15, receptions, osh, rest):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",):
        if pathlib.Path(p).exists():
            font_manager.fontManager.addfont(p)
            plt.rcParams["font.family"] = "Noto Sans CJK JP"
    NAVY, TEAL, AMBER, GREY = "#14335C", "#1B7F7A", "#D98E04", "#8A97A5"

    routes = [rt for rt in ROUTES if any(r["route"] == rt for r in f15)]
    short = {"自軍クリア等（種別24）の回収": "クリア等の回収",
             "奪取（保持の直接の入れ替わり）": "奪取",
             "こぼれ・競り合いの切れ直し": "こぼれ・切れ直し"}
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.6))
    fig.suptitle("F-15（旧U-15）相手がファイナルサードで保持を始めた87局面の開始経路"
                 "（9試合・相手960局面中）", fontsize=12.5, color=NAVY, weight="bold")
    for ax, key, title, fmt in (
            (axes[0], "n", "局面数", "{:.0f}"),
            (axes[1], "dur", "継続中央値と待ち時間（秒）", "{:.1f}"),
            (axes[2], "xg_per", "xG／局面（シュート単位帰属）", "{:.4f}")):
        ys = list(range(len(routes)))[::-1]
        for y, rt in zip(ys, routes):
            rs = [r for r in f15 if r["route"] == rt]; a = agg(rs)
            if key == "dur" and rt == "不明・境界":
                ax.text(1, y, "継続が負の境界異常1局面（本文）", va="center", fontsize=8.5)
            elif key == "dur":
                ax.barh(y, a["dur_med"], color=GREY, alpha=.45, height=.58)
                ax.barh(y, a["wait_med"] or 0, color=AMBER, height=.58)
                ax.text(a["dur_med"] * 1.03, y,
                        f"継続{a['dur_med']}秒／待ち{a['wait_med']}秒（n={a['n']}）",
                        va="center", fontsize=8.5)
            else:
                ax.barh(y, a[key], color=TEAL if key == "n" else NAVY, height=.58)
                extra = (f"（シュート{a['shot_seqs']}/{a['n']}局面）" if key == "xg_per" else "")
                ax.text(a[key] * 1.03 + (0.2 if key == "n" else 0.0004), y,
                        fmt.format(a[key]) + extra, va="center", fontsize=8.5)
        ax.set_yticks(ys); ax.set_yticklabels([short.get(r, r) for r in routes], fontsize=9)
        ax.set_title(title, fontsize=10.5); ax.margins(x=.42); ax.spines[["top", "right"]].set_visible(False)
    fig.text(.01, .01, "待ち時間＝保持表示が相手へ移ってから局面内の最初のボールイベントまで。"
             "再開では蹴り出し前の時間が継続に入る。経路は再開→クリア回収→奪取→切れ直しの順で排他。",
             fontsize=8.5, color="#44586B")
    fig.tight_layout(rect=(0, .05, 1, .92))
    fig.savefig(BASE / "daytime-f15-t18-2026-12-11-fig1.png", dpi=180); plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.2),
                             gridspec_kw=dict(width_ratios=[1.15, 1]))
    fig.suptitle("T-18（旧U-18）Otakeの受領205回とシュート15本（9試合・772.2分）",
                 fontsize=12.5, color=NAVY, weight="bold")
    ax = axes[0]
    thirds = ["自陣サード", "ミドルサード", "ファイナルサード"]
    colors = {"中央": NAVY, "ハーフスペース": TEAL, "ワイド": AMBER}
    bottom = [0] * 3
    for ln in LANES:
        vals = [sum(1 for r in receptions if r["third"] == t and r["lane"] == ln) for t in thirds]
        ax.bar(thirds, vals, bottom=bottom, color=colors[ln], label=ln, width=.58)
        for i, (v, b0) in enumerate(zip(vals, bottom)):
            if v:
                ax.text(i, b0 + v / 2, str(v), ha="center", va="center",
                        color="white", fontsize=10)
        bottom = [b0 + v for b0, v in zip(bottom, vals)]
    for i, t in enumerate(thirds):
        ax.text(i, bottom[i] + 3, f"計{bottom[i]}回", ha="center", fontsize=9.5)
    ax.set_title("受領位置（完了パスの受け手、スローイン除く）", fontsize=10.5)
    ax.legend(fontsize=9, frameon=False); ax.margins(y=.14)
    ax.spines[["top", "right"]].set_visible(False)

    ax = axes[1]   # ピッチ図: 横=lx（+が左なので反転）, 縦=ゴールラインからの距離
    ax.add_patch(plt.Rectangle((-20.16, 0), 40.32, 16.5, fill=False, color=GREY))
    ax.add_patch(plt.Rectangle((-9.16, 0), 18.32, 5.5, fill=False, color=GREY, ls="--"))
    for x in (-20.16, -9.16, 9.16, 20.16):
        ax.axvline(x, color=GREY, lw=.6, ls=":")
    ax.axhline(0, color=NAVY, lw=1.4)
    ax.scatter([-r["lx"] for r in rest], [r["depth_m"] for r in rest], s=22,
               color=GREY, alpha=.55, label=f"他の選手 {len(rest)}本")
    for rs, c, lab, mk in (([r for r in osh if not r["goal"]], TEAL, "Otake 得点以外", "o"),
                           ([r for r in osh if r["goal"]], "#C0392B", "Otake 得点", "*")):
        ax.scatter([-r["lx"] for r in rs], [r["depth_m"] for r in rs],
                   s=[55 + 420 * r["xg"] for r in rs], color=c, marker=mk,
                   edgecolor="white", linewidth=.7, label=f"{lab} {len(rs)}本", zorder=5)
    ax.set_xlim(-36, 36); ax.set_ylim(34, -2)
    ax.set_xlabel("横位置（m、左がノジマの左）", fontsize=9)
    ax.set_ylabel("ゴールラインからの距離（m）", fontsize=9)
    ax.set_title("シュート地点（大きさ＝xG、実線＝ペナルティエリア）", fontsize=10.5)
    ax.legend(fontsize=8.5, frameon=False, loc="lower center", markerscale=.65)
    fig.text(.01, .01, "受領は軌跡終点、レーン境界9.16m／20.16m。xGはシュート単位帰属。"
             "シュートはセットプレーを含む全15本（内訳は本文）。", fontsize=8.5, color="#44586B")
    fig.tight_layout(rect=(0, .05, 1, .92))
    fig.savefig(BASE / "daytime-f15-t18-2026-12-11-fig2.png", dpi=180); plt.close(fig)


if __name__ == "__main__":
    main()

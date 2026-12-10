#!/usr/bin/env python3
"""物差し波及監査 2026-12-11（朝報告事項2、ユーザー承認済み推奨案A）。

(a) B群＝シュート後20フレーム方式ほか旧xGの再集計:
    T-01被クロス（主指標は実コードでは15秒窓の累積差分だった点も含め
    シュート単位で数え直す。数字訂正のみ、判定はシーズン終わりのまま）、
    ノジマのクリア154本の15秒xG（T-04局面側は
    nightly-gates-t04-t09-2026-12-10 で訂正済み）、
    F-05奪取局面と項目6入口局面の局面xG（wide-to-central 系）。
(b) 種別24波及: 種別ごとの completionTick 実測、GK配球513件の回収判定
    全件（gates は相手ロング中心）、コーナー・クロスの弾道高さ旧対新。

物差しは fmlens_metrics.py（正本）から import。母数の切り方は各旧
スクリプトと同一にし、旧JSONの件数・旧値との一致を出力で確認する。
出力: metric-definition-audit-2026-12-11.json
"""
import bisect, collections, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "data/2029-30/cross-ledger"))
import build_cross_ledger as B  # noqa: E402
import fmlens_metrics as M  # noqa: E402

SHOT, PASS, CROSS = M.SHOT_TYPES, M.PASS_TYPES, M.CROSS_TYPES


def agg_xg(rows, old="xg_old", new="xg_new"):
    n = len(rows)
    return dict(n=n, old_total=round(sum(r[old] for r in rows), 3),
                new_total=round(sum(r[new] for r in rows), 3),
                old_per=round(st.mean([r[old] for r in rows]), 4) if n else None,
                new_per=round(st.mean([r[new] for r in rows]), 4) if n else None,
                changed=sum(1 for r in rows if abs(r[old] - r[new]) > 0.0005))


def welch(xs, ys):
    try:
        from scipy import stats
        t, p = stats.ttest_ind(xs, ys, equal_var=False)
        # 95% CI for mean diff
        import numpy as np
        xs, ys = np.array(xs, float), np.array(ys, float)
        d = xs.mean() - ys.mean()
        se = math.sqrt(xs.var(ddof=1) / len(xs) + ys.var(ddof=1) / len(ys))
        df = (xs.var(ddof=1) / len(xs) + ys.var(ddof=1) / len(ys)) ** 2 / (
            (xs.var(ddof=1) / len(xs)) ** 2 / (len(xs) - 1)
            + (ys.var(ddof=1) / len(ys)) ** 2 / (len(ys) - 1))
        h = stats.t.ppf(0.975, df) * se
        return dict(diff=round(float(d), 4), p=round(float(p), 3),
                    ci95=[round(float(d - h), 4), round(float(d + h), 4)])
    except Exception as e:  # noqa: BLE001
        return dict(diff=round(st.mean(xs) - st.mean(ys), 4), error=str(e))


def extract(match):
    frames, events = B.parse(match["path"])
    frames = [f for f in frames if f["period"] < 3]
    B.ORIENT.clear()
    for period in (1, 2):
        ys = [p[5] for f in frames[::200] if f["period"] == period
              for p in f["players"] if p[0] == 0 and p[4]]
        if ys:
            B.ORIENT[period] = -1 if sum(ys) / len(ys) > 0 else 1
    halfL = frames[-1]["halfL"] or 50.325
    halfW = frames[-1].get("halfW") or 34.0
    noj = match["nojima"]; opp = "away" if noj == "home" else "home"
    by_tick = {f["tick"]: i for i, f in enumerate(frames)}

    def to_nojima(period, x, y):
        lx, ay = B.norm(period, x, y)
        s = 1 if noj == "home" else -1
        return s * lx, s * ay

    cur = None
    for f in frames:
        f["_ball"] = to_nojima(f["period"], f["ballX"] / 100, f["ballY"] / 100)
        if f["possession"] is not None:
            cur = f["possession"]
        f["_poss"] = cur
    rows = []
    for e in events:
        if e["tick"] not in by_tick:
            continue
        f = frames[by_tick[e["tick"]]]
        lx, ay = to_nojima(f["period"], e["lat"], e["lon"])
        elx, eay = (to_nojima(f["period"], e["traj"][-1][0], e["traj"][-1][1])
                    if e["traj"] else (lx, ay))
        rows.append(dict(date=match["date"], opponent=match["opponent"],
                         beleze=match["date"] in M.BELEZA_DATES, team=e["team"],
                         type=e["eventType"], flags=e["flags"], tick=e["tick"],
                         comp=e["completionTick"], disp=f["displayTick"],
                         period=f["period"], pid=e["playerId"],
                         slot=e["playerSlot"], rslot=e["receiverSlot"],
                         lx=lx, ay=ay, elx=elx, eay=eay,
                         dist=math.hypot(elx - lx, eay - ay),
                         frame_idx=by_tick[e["tick"]]))
    rows.sort(key=lambda r: (r["tick"], r["type"]))
    diag = {t: M.assign_shot_xg(frames, rows, t) for t in ("home", "away")}

    def window_end(i, seconds=15):
        sf = frames[i]; j = i
        while (j + 1 < len(frames) and frames[j + 1]["period"] == sf["period"]
               and frames[j + 1]["displayTick"] - sf["displayTick"] <= seconds * 4):
            j += 1
        return j

    def shots_in(i, team, seconds=15):
        sf = frames[i]
        return [r for r in rows if r["team"] == team and r["type"] in SHOT
                and r["period"] == sf["period"]
                and 0 < r["disp"] - sf["displayTick"] <= seconds * 4]

    def old_shot_xg_20f(shots, team, clip0=False):
        """旧B群: 各シュート後20フレームの累積増分（block-exit版／wide版）。"""
        tot = 0.0
        for r in shots:
            i = r["frame_idx"]; j = min(i + 20, len(frames) - 1)
            if frames[j]["period"] == r["period"]:
                d = frames[j][team]["xg"] - frames[i][team]["xg"]
                tot += max(0.0, d) if clip0 else d
        return round(tot, 3)

    out = dict(diag={("nojima" if t == noj else "opp"):
                     {k: v for k, v in d.items() if k != "delay_frames"}
                     for t, d in diag.items()},
               comp_rows=[], crosses=[], clears=[], gk=[], corners=[],
               regains=[], entries=[])

    # (b) completionTick 実測（全イベント、種別別に後で集計）
    for r in rows:
        out["comp_rows"].append(dict(
            type=r["type"], corner=bool(r["flags"] & M.CORNER_BIT),
            d=r["comp"] - r["tick"], comp_found=r["comp"] in by_tick,
            dist=round(r["dist"], 1)))

    # (a) T-01 被クロス＋鏡像（block-exit と同一の母数・旧値）
    for r in rows:
        if r["type"] not in CROSS or (r["flags"] & M.CORNER_BIT):
            continue
        i = r["frame_idx"]; atk = r["team"]
        sh15 = shots_in(i, atk, 15)
        sh20 = [s for s in sh15 if s["frame_idx"] - i <= 20]
        land_i, _, _ = M.landing_frame(frames, r, by_tick)
        j_old = max(i, min(by_tick.get(r["comp"], i), len(frames) - 1))
        out["crosses"].append(dict(
            date=r["date"], beleze=r["beleze"],
            team="ノジマ" if atk == noj else "相手",
            origin_side=M.side_of(r["lx"]), origin_lane=M.lane_of(r["lx"]),
            completed=r["rslot"] != 255,
            shots15=len(sh15), goal15=frames[window_end(i)][atk]["goals"] - frames[i][atk]["goals"],
            xg_old=round(frames[window_end(i)][atk]["xg"] - frames[i][atk]["xg"], 3),
            xg_new=M.shots_xg(sh15),
            xg20_old=round(frames[min(i + 20, len(frames) - 1)][atk]["xg"] - frames[i][atk]["xg"], 3),
            xg20_new=M.shots_xg(sh20),
            height_old=M.height_class(max(frames[k]["ballZ"] / 100 for k in range(i, j_old + 1))),
            height_new=M.height_class(M.max_height(frames, r, land_i))))

    # (a) クリア（種別24、両チーム。T-04はノジマ154本）
    for r in rows:
        if r["type"] != M.CLEAR_TYPE:
            continue
        i = r["frame_idx"]; mine = r["team"] == noj
        other = opp if mine else noj
        out["clears"].append(dict(
            date=r["date"], beleze=r["beleze"], team="ノジマ" if mine else "相手",
            start_ay=round(r["ay"] if mine else -r["ay"], 1),
            shots15=len(shots_in(i, r["team"])), opp_shots15=len(shots_in(i, other)),
            xg_old=old_shot_xg_20f(shots_in(i, r["team"]), r["team"]),
            xg_new=M.shots_xg(shots_in(i, r["team"])),
            opp_xg_old=old_shot_xg_20f(shots_in(i, other), other),
            opp_xg_new=M.shots_xg(shots_in(i, other))))

    # (b) GK配球全件（press-and-corner と同一母数: slot0・種別7/8/10/11/24・スロー除外）
    for r in rows:
        if r["slot"] != 0 or r["type"] not in PASS + (24,) or r["flags"] & M.THROW_BIT:
            continue
        i = r["frame_idx"]
        comp_i = by_tick.get(r["comp"], i)
        if r["rslot"] != 255:
            recovery_old = "ノジマ" if r["team"] == noj else "相手"
        else:
            j = comp_i; sf = frames[comp_i]
            while (j + 1 < len(frames) and frames[j + 1]["period"] == sf["period"]
                   and frames[j + 1]["displayTick"] - sf["displayTick"] <= 8):
                j += 1
            poss = frames[j]["possession"]
            recovery_old = ("ノジマ" if poss == noj else "相手") if poss else "不明"
        land_i, _, src = M.landing_frame(frames, r, by_tick)
        nxt = M.first_ball_event(rows, r["tick"], r["period"], r["disp"], 30)
        out["gk"].append(dict(
            date=r["date"], beleze=r["beleze"],
            team="ノジマ" if r["team"] == noj else "相手", type=r["type"],
            dist=round(r["dist"], 1), long=r["dist"] > 30,
            completed=r["rslot"] != 255, recovery_old=recovery_old,
            first_event=(("ノジマ" if nxt["team"] == noj else "相手") if nxt else "30秒内なし"),
            land_in_pitch=abs(r["elx"]) <= halfW and abs(r["eay"]) <= halfL,
            flight_sec=round((frames[land_i]["displayTick"] - r["disp"]) / 4, 2),
            landing_source=src))

    # (b) コーナー（flags64全種別、press と同一母数）の弾道高さ
    for r in rows:
        if not r["flags"] & M.CORNER_BIT:
            continue
        i = r["frame_idx"]
        comp_i = by_tick.get(r["comp"], i)
        land_i, _, src = M.landing_frame(frames, r, by_tick)
        out["corners"].append(dict(
            date=r["date"], team="ノジマ" if r["team"] == noj else "相手",
            type=r["type"], comp_minus_tick=r["comp"] - r["tick"],
            height_old=M.height_class(max(frames[j]["ballZ"] / 100
                                          for j in range(i, max(i, comp_i) + 1))),
            height_new=M.height_class(M.max_height(frames, r, land_i)),
            landing_source=src))

    # (a) F-05奪取／項目6入口（wide-to-central と同一の局面切り・分類）
    segs, start = [], 0
    for i in range(1, len(frames) + 1):
        if (i == len(frames) or frames[i]["_poss"] != frames[start]["_poss"]
                or frames[i]["period"] != frames[start]["period"]):
            segs.append((start, i - 1)); start = i
    ev_idx = [r["frame_idx"] for r in rows]
    # rows は tick 順だが frame_idx も単調（tick順=フレーム順）のはず。念のため確認
    assert ev_idx == sorted(ev_idx)
    for si, (s, e_idx) in enumerate(segs):
        if frames[s]["_poss"] != noj:
            continue
        prev = (frames[segs[si - 1][0]]["_poss"] if si > 0 and
                frames[segs[si - 1][0]]["period"] == frames[s]["period"] else None)
        seg_evs = rows[bisect.bisect_left(ev_idx, s):bisect.bisect_right(ev_idx, e_idx)]
        shots = [r for r in seg_evs if r["team"] == noj and r["type"] in SHOT]
        base = dict(date=match["date"], beleze=match["date"] in M.BELEZA_DATES,
                    shots_n=len(shots),
                    xg_old=old_shot_xg_20f(shots, noj, clip0=True),
                    xg_new=M.shots_xg(shots))
        entry_i = next((i for i in range(s, e_idx + 1)
                        if frames[i]["_ball"][1] > halfL / 3), None)
        if entry_i is not None:
            lx, ay = frames[entry_i]["_ball"]
            out["entries"].append(dict(base, entry_lane=M.lane_of(lx),
                                       shot_after=any(r["frame_idx"] >= entry_i for r in shots)))
        if prev != opp:
            continue
        lx, ay = frames[s]["_ball"]
        dist_evs = [r for r in seg_evs if r["team"] == noj
                    and r["type"] in PASS + CROSS and not (r["flags"] & M.THROW_BIT)]
        first = dist_evs[0] if dist_evs else None
        g = (first["eay"] - first["ay"]) if first else None
        out["regains"].append(dict(
            base, regain_third=M.third_of(ay, halfL), regain_lane=M.lane_of(lx),
            first_dir=(None if first is None else
                       "後ろ" if g < -2 else "前" if g > 2 else "横"),
            reached_ft=entry_i is not None,
            shot15=any(r["disp"] - frames[s]["displayTick"] <= 60 for r in shots)))
    return out


def main():
    all_ = collections.defaultdict(list); diags = []
    for m in B.collect_matches():
        o = extract(m); diags.append(dict(date=m["date"], **o.pop("diag")))
        for k, v in o.items():
            all_[k] += v
        print(m["date"], "done", flush=True)
    R = dict(matches_diag=diags)

    # ---- (b) completionTick 種別別
    comp = {}
    for t in sorted({r["type"] for r in all_["comp_rows"]}):
        rs = [r for r in all_["comp_rows"] if r["type"] == t]
        comp[str(t)] = dict(
            n=len(rs), comp_eq_tick=sum(r["d"] == 0 for r in rs),
            comp_le_tick=sum(r["d"] <= 0 for r in rs),
            comp_over_32=sum(r["d"] > 32 for r in rs),
            comp_missing=sum(not r["comp_found"] for r in rs),
            usable=sum(0 < r["d"] <= 32 and r["comp_found"] for r in rs),
            d_median=st.median([r["d"] for r in rs]))
    R["completion_tick_by_type"] = comp

    # ---- (a) T-01
    oc = [r for r in all_["crosses"] if r["team"] == "相手"]
    nc = [r for r in all_["crosses"] if r["team"] == "ノジマ"]
    t01 = dict(n_opp_crosses=len(oc), n_nojima_crosses=len(nc),
               sides={s: agg_xg([r for r in oc if r["origin_side"] == s])
                      for s in ("左", "右", "中央")},
               xg20={s: agg_xg([r for r in oc if r["origin_side"] == s],
                               "xg20_old", "xg20_new") for s in ("左", "右")},
               shots15={s: sum(r["shots15"] for r in oc if r["origin_side"] == s)
                        for s in ("左", "右")},
               shot_crosses15={s: sum(r["shots15"] > 0 for r in oc
                                      if r["origin_side"] == s) for s in ("左", "右")},
               goals15={s: sum(r["goal15"] for r in oc if r["origin_side"] == s)
                        for s in ("左", "右")},
               completed_split={f"{s}/{'完了' if c else '未完了'}":
                                agg_xg([r for r in oc if r["origin_side"] == s
                                        and r["completed"] == c])
                                for s in ("左", "右") for c in (True, False)},
               beleza_excl={s: agg_xg([r for r in oc if r["origin_side"] == s
                                       and not r["beleze"]]) for s in ("左", "右")},
               height_changed=sum(r["height_old"] != r["height_new"] for r in oc),
               height_changed_nojima=sum(r["height_old"] != r["height_new"] for r in nc),
               mirror_nojima={s: agg_xg([r for r in nc if r["origin_side"] == s])
                              for s in ("左", "右", "中央")})
    L = [r for r in oc if r["origin_side"] == "左"]
    Rt = [r for r in oc if r["origin_side"] == "右"]
    t01["welch_old"] = welch([r["xg_old"] for r in L], [r["xg_old"] for r in Rt])
    t01["welch_new"] = welch([r["xg_new"] for r in L], [r["xg_new"] for r in Rt])
    t01["welch_new_beleza_excl"] = welch(
        [r["xg_new"] for r in L if not r["beleze"]],
        [r["xg_new"] for r in Rt if not r["beleze"]])
    t01["loo_new"] = {}
    for d in sorted({r["date"] for r in oc}):
        a = [r["xg_new"] for r in L if r["date"] != d]
        b = [r["xg_new"] for r in Rt if r["date"] != d]
        t01["loo_new"][d] = round(st.mean(a) - st.mean(b), 4)
    t01["changed_detail"] = [r for r in oc if abs(r["xg_old"] - r["xg_new"]) > 0.0005]
    R["T-01"] = t01

    # ---- (a) クリア
    R["clears"] = {team: dict(
        own=agg_xg([r for r in all_["clears"] if r["team"] == team]),
        opp15=agg_xg([r for r in all_["clears"] if r["team"] == team],
                     "opp_xg_old", "opp_xg_new"),
        opp_shots15=sum(r["opp_shots15"] for r in all_["clears"] if r["team"] == team))
        for team in ("ノジマ", "相手")}

    # ---- (a) F-05 / 項目6
    rg, en = all_["regains"], all_["entries"]
    R["F-05_regains"] = dict(
        total=agg_xg(rg),
        by_first_dir={k: agg_xg([r for r in rg if r["first_dir"] == k])
                      for k in ("後ろ", "横", "前", None)},
        by_third_x_dir={f"{t}/{k}": agg_xg([r for r in rg if r["regain_third"] == t
                                            and r["first_dir"] == k])
                        for t in ("自陣サード", "ミドルサード", "ファイナルサード")
                        for k in ("後ろ", "前")},
        shot_seqs=sum(r["shots_n"] > 0 for r in rg))
    R["item6_entries"] = dict(
        total=agg_xg(en),
        by_lane={k: agg_xg([r for r in en if r["entry_lane"] == k])
                 for k in ("中央", "ハーフスペース", "ワイド")})

    # ---- (b) GK配球全件
    gk = all_["gk"]
    def gk_agg(rs):
        return dict(n=len(rs), types=dict(collections.Counter(r["type"] for r in rs)),
                    completed=sum(r["completed"] for r in rs),
                    recovery_old=dict(collections.Counter(r["recovery_old"] for r in rs)),
                    first_event=dict(collections.Counter(r["first_event"] for r in rs)),
                    old_ne_first=sum(r["recovery_old"] != r["first_event"] for r in rs))
    R["gk_distribution"] = dict(
        total=gk_agg(gk),
        by_team={t: gk_agg([r for r in gk if r["team"] == t]) for t in ("ノジマ", "相手")},
        uncompleted={t: gk_agg([r for r in gk if r["team"] == t and not r["completed"]])
                     for t in ("ノジマ", "相手")},
        uncompleted_type24=gk_agg([r for r in gk if not r["completed"] and r["type"] == 24]),
        uncompleted_not24=gk_agg([r for r in gk if not r["completed"] and r["type"] != 24]),
        long_uncompleted_in_pitch={t: gk_agg([r for r in gk if r["team"] == t and r["long"]
                                              and not r["completed"] and r["land_in_pitch"]])
                                   for t in ("ノジマ", "相手")},
        flight_sec_median_type24=round(st.median(
            [r["flight_sec"] for r in gk if r["type"] == 24]), 2) if any(
            r["type"] == 24 for r in gk) else None)
    R["corners"] = dict(
        n=len(all_["corners"]),
        types=dict(collections.Counter(r["type"] for r in all_["corners"])),
        height_old=dict(collections.Counter(r["height_old"] for r in all_["corners"])),
        height_new=dict(collections.Counter(r["height_new"] for r in all_["corners"])),
        height_changed=sum(r["height_old"] != r["height_new"] for r in all_["corners"]),
        changed_detail=[r for r in all_["corners"] if r["height_old"] != r["height_new"]])
    R["detail"] = dict(crosses=all_["crosses"], clears=all_["clears"], gk=gk)
    (BASE / "metric-definition-audit-2026-12-11.json").write_text(
        json.dumps(R, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in R.items() if k != "detail"},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

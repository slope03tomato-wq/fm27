#!/usr/bin/env python3
"""夜間再検証 2026-12-10（ノエル）: enrich方式xG取りこぼしの波及監査と訂正後再集計。

旧方式: long-possession-analysis.py enrich の xg_seq
  = 局面開始フレームから「終了後4秒」までのチーム累積xG差分。
  累積xGへの登録が局面終了後4秒より遅れたシュートを取りこぼし、逆に直前局面の
  シュートの遅れた登録や直後局面の早いシュートを吸い込みうる。
新方式: t07-open-play-recount-2026-12-10.py の assign_shot_xg と同一手順
  （累積xGの段差を時刻順にシュートイベントと1対1で対応付け。ここに写し取り、
  出典を明記する）。局面xG = 局面のtick範囲内の自チームシュートの合計。
  シュート本数・局面の切り方・分類は enrich のまま変えない（xG帰属だけを分離）。
母数: .fmlens 9試合、new-phenomena-scan-2026-12-10.py / 2d-gate-execution-2026-12-10.py
  と同一（ノジマ958局面・相手960局面のはずで、一致を出力で確認する）。
対象項目: T-12（旧U-12）・F-13（旧U-13）・F-14（旧U-14）・F-15（旧U-15）・T-16（旧U-16）。
  あわせて登録遅れの分布（他スクリプトの窓方式の危険度の物差し）と、
  観点ローテーションの小スキャン（同一局面内の2本目以降のシュート）を出す。
出力: nightly-2d-recheck-2026-12-10.json
"""
import bisect, collections, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "data/2029-30/cross-ledger"))
import build_cross_ledger as B  # noqa: E402
import importlib.util as _ilu  # noqa: E402
_spec = _ilu.spec_from_file_location("LP", BASE / "long-possession-analysis.py")
LP = _ilu.module_from_spec(_spec); _spec.loader.exec_module(LP)

SHOT = LP.SHOT_TYPES


def assign_shot_xg(frames, events, team):
    """t07-open-play-recount-2026-12-10.py の assign_shot_xg の写し（診断を少し拡張）。"""
    key = "hxg" if team == "home" else "axg"
    steps = [(i, frames[i][key] - frames[i - 1][key])
             for i in range(1, len(frames)) if abs(frames[i][key] - frames[i - 1][key]) > 1e-9]
    shots = sorted((e for e in events if e["team"] == team and e["eventType"] in SHOT),
                   key=lambda e: e["_i"])
    diag = dict(shots=len(shots), xg_steps=len(steps), matched=0, delays=[],
                step_before_shot=0, unmatched_steps=0)
    for e in shots:
        e["_xg"] = 0.0; e["_delay_f"] = None; e["_delay_s"] = None
    if len(steps) == len(shots):
        pairs = list(zip(shots, steps))
    else:
        pairs, used = [], set()
        for i, v in steps:
            cand = [e for e in shots if e["_i"] <= i and id(e) not in used]
            if cand:
                e = cand[-1]; used.add(id(e)); pairs.append((e, (i, v)))
            else:
                diag["unmatched_steps"] += 1
    for e, (i, v) in pairs:
        e["_xg"] = round(v, 4)
        e["_delay_f"] = i - e["_i"]
        e["_delay_s"] = round((frames[i]["dt"] - frames[e["_i"]]["dt"]) / 4, 2)
        diag["matched"] += 1
        diag["delays"].append((e["_delay_f"], e["_delay_s"], e["_xg"]))
        if i < e["_i"]:
            diag["step_before_shot"] += 1
    return diag


def pct(k, n):
    return round(100 * k / n, 1) if n else None


def rate(seqs):
    n = len(seqs)
    return dict(n=n, shot_seqs=sum(1 for s in seqs if s["shots"] > 0),
                shots=sum(s["shots"] for s in seqs),
                rate_pct=pct(sum(1 for s in seqs if s["shots"] > 0), n),
                xg_per_old=round(st.mean([s["xg_seq"] for s in seqs]), 4) if n else None,
                xg_per_new=round(st.mean([s["xg_new"] for s in seqs]), 4) if n else None,
                xg_total_old=round(sum(s["xg_seq"] for s in seqs), 3),
                xg_total_new=round(sum(s["xg_new"] for s in seqs), 3),
                dur_med=round(st.median([s["dur"] for s in seqs]), 1) if n else None)


def band(minute):
    for lo, hi in [(0, 15), (15, 30), (30, 45), (45, 60), (60, 75), (75, 200)]:
        if lo <= minute < hi:
            return f"{lo}-{hi if hi < 200 else '90+'}分"


BANDS = ["0-15分", "15-30分", "30-45分", "45-60分", "60-75分", "75-90+分"]


def main():
    matches = B.collect_matches()
    noj_seqs, opp_seqs, gk_rows = [], [], []
    delay_rows = {"nojima": [], "opponent": []}
    diag_all = []
    for m in matches:
        frames, events = LP.prepare_frames(m)
        noj = m["nojima"]; opp = "away" if noj == "home" else "home"
        by_tick = {f["tick"]: i for i, f in enumerate(frames)}
        dts = [f["dt"] for f in frames]
        for e in events:
            e["_i"] = by_tick.get(e["tick"])
        ev_ok = [e for e in events if e["_i"] is not None]
        diags = {t: assign_shot_xg(frames, ev_ok, t) for t in ("home", "away")}
        diag_all.append(dict(date=m["date"], opponent=m["opponent"],
                             **{f"{'nojima' if t == noj else 'opp_team'}":
                                {k: v for k, v in d.items() if k != "delays"}
                                for t, d in diags.items()}))
        delay_rows["nojima"] += diags[noj]["delays"]
        delay_rows["opponent"] += diags[opp]["delays"]

        for team, store in ((noj, noj_seqs), (opp, opp_seqs)):
            other = opp if team == noj else noj
            seqs = LP.enrich(m, frames, events, team)
            team_shots = [e for e in ev_ok if e["team"] == team and e["eventType"] in SHOT]
            other_shots = [e for e in ev_ok if e["team"] == other and e["eventType"] in SHOT]
            for (a, b), s in zip(LP.seq_indices(frames, team), seqs):
                fa, fb = frames[a], frames[b]
                inside = [e for e in team_shots if fa["tick"] <= e["tick"] <= fb["tick"]]
                s["xg_new"] = round(sum(e["_xg"] for e in inside), 4)
                s["shots_new_n"] = len(inside)
                s["shot_xgs"] = [e["_xg"] for e in sorted(inside, key=lambda e: e["_i"])]
                j15 = min(bisect.bisect_left(dts, fb["dt"] + 60), len(frames) - 1)
                s["opp_xg_15after_new"] = round(sum(
                    e["_xg"] for e in other_shots
                    if fb["tick"] < e["tick"] <= frames[j15]["tick"]), 4)
                s["score_noj"] = s["score"] if team == noj else -s["score"]
            store += seqs
            if team == noj:
                ns = seqs
        # T-12: GK起点（2d-gate-execution と同一手順）
        gk_slot = 0 if noj == "home" else 18
        for (a, b), seq in zip(LP.seq_indices(frames, noj), ns):
            fa, fb = frames[a], frames[b]
            ev = [e for e in events if e["team"] == noj and fa["tick"] <= e["tick"] <= fb["tick"]]
            if not ev:
                continue
            e0 = min(ev, key=lambda e: e["tick"])
            if e0["playerSlot"] != gk_slot or e0["eventType"] not in (7, 8, 10, 11):
                continue
            if not e0["traj"]:
                continue
            (x1, y1), (x2, y2) = e0["traj"][0], e0["traj"][-1]
            gk_rows.append(dict(dist=math.hypot(x2 - x1, y2 - y1), seq=seq))
        print(m["date"], m["opponent"], flush=True)

    out = {}
    out["denominators"] = dict(noj_seqs=len(noj_seqs), opp_seqs=len(opp_seqs),
                               expected=dict(noj_seqs=958, opp_seqs=960),
                               shots_match_noj=all(s["shots"] == s["shots_new_n"] for s in noj_seqs),
                               shots_match_opp=all(s["shots"] == s["shots_new_n"] for s in opp_seqs),
                               gk_rows=len(gk_rows))
    out["xg_diag_per_match"] = diag_all

    # 登録遅れの分布（窓方式スクリプト全般の危険度の物差し）
    def delay_agg(rows):
        d = dict(shots=len(rows), xg_total=round(sum(x for _, _, x in rows), 3),
                 delay_s_median=round(st.median([s for _, s, _ in rows]), 2) if rows else None,
                 delay_s_max=max((s for _, s, _ in rows), default=None))
        for label, cond in (("over_16_frames", lambda f, s: f > 16),
                            ("over_20_frames", lambda f, s: f > 20),
                            ("over_4s", lambda f, s: s > 4),
                            ("over_15s", lambda f, s: s > 15),
                            ("negative", lambda f, s: f < 0)):
            sub = [(f, s, x) for f, s, x in rows if cond(f, s)]
            d[label] = dict(n=len(sub), xg=round(sum(x for _, _, x in sub), 3))
        return d
    out["registration_delay"] = {k: delay_agg(v) for k, v in delay_rows.items()}

    # 旧方式の取りこぼし・吸い込みの実測（局面単位）
    def leak(seqs):
        miss = [s for s in seqs if s["shots"] > 0 and s["xg_seq"] < s["xg_new"] - 0.001]
        absorb = [s for s in seqs if s["xg_seq"] > s["xg_new"] + 0.001]
        return dict(n=len(seqs), shot_seqs=sum(1 for s in seqs if s["shots"] > 0),
                    xg_total_old=round(sum(s["xg_seq"] for s in seqs), 3),
                    xg_total_new=round(sum(s["xg_new"] for s in seqs), 3),
                    undercounted_seqs=len(miss),
                    undercounted_xg=round(sum(s["xg_new"] - s["xg_seq"] for s in miss), 3),
                    shot_seqs_with_zero_old_xg=sum(1 for s in seqs if s["shots"] > 0 and s["xg_seq"] == 0),
                    overcounted_seqs=len(absorb),
                    overcounted_xg=round(sum(s["xg_seq"] - s["xg_new"] for s in absorb), 3),
                    no_shot_seqs_with_old_xg=sum(1 for s in seqs if s["shots"] == 0 and s["xg_seq"] > 0),
                    opp_xg_15after_total_old=round(sum(s["opp_xg_15after"] for s in seqs), 3),
                    opp_xg_15after_total_new=round(sum(s["opp_xg_15after_new"] for s in seqs), 3),
                    opp_xg_15after_diff_seqs=sum(1 for s in seqs
                        if abs(s["opp_xg_15after"] - s["opp_xg_15after_new"]) > 0.001))
    out["leak"] = dict(nojima=leak(noj_seqs), opponent=leak(opp_seqs))

    # F-13 / T-16 時間帯別
    for key, seqs in (("F-13_opp_by_band", opp_seqs), ("T-16_noj_by_band", noj_seqs)):
        out[key] = dict(
            all={b: rate([s for s in seqs if band(s["minute"]) == b]) for b in BANDS},
            no_beleza={b: rate([s for s in seqs if band(s["minute"]) == b and not s["beleza"]])
                       for b in BANDS})
    # F-14 スコア状態別（相手、ノジマ視点）
    def by_score(seqs):
        return {"リード": rate([s for s in seqs if s["score_noj"] > 0]),
                "同点": rate([s for s in seqs if s["score_noj"] == 0]),
                "ビハインド": rate([s for s in seqs if s["score_noj"] < 0])}
    out["F-14_opp_by_score"] = dict(all=by_score(opp_seqs),
                                    no_beleza=by_score([s for s in opp_seqs if not s["beleza"]]),
                                    beleza_only=by_score([s for s in opp_seqs if s["beleza"]]))
    # F-15 相手ファイナルサード開始
    ft = [s for s in opp_seqs if s["third"] == "ファイナルサード"]
    out["F-15_opp_final_start"] = dict(
        all=rate(ft),
        by_lane={ln: rate([s for s in ft if s["lane"] == ln])
                 for ln in ("中央", "ハーフスペース", "ワイド")},
        by_start_third={t: rate([s for s in opp_seqs if s["third"] == t])
                        for t in ("自陣サード", "ミドルサード", "ファイナルサード")},
        nojima_mirror={t: rate([s for s in noj_seqs if s["third"] == t])
                       for t in ("自陣サード", "ミドルサード", "ファイナルサード")})
    # T-12 GK起点
    def gkr(rows):
        seqs = [g["seq"] for g in rows]; r = rate(seqs)
        r["arrive_ft_n"] = sum(s["arrive_ft"] for s in seqs)
        r["arrive_ft_pct"] = pct(r["arrive_ft_n"], len(seqs))
        arrived = [s for s in seqs if s["arrive_ft"]]
        r["arrived"] = rate(arrived)
        return r
    gl = [g for g in gk_rows if g["dist"] >= 30]; gs = [g for g in gk_rows if g["dist"] < 30]
    out["T-12_gk_start"] = dict(long30m=gkr(gl), short30m=gkr(gs),
                                long_no_beleza=gkr([g for g in gl if not g["seq"]["beleza"]]),
                                short_no_beleza=gkr([g for g in gs if not g["seq"]["beleza"]]))

    # 小スキャン（観点ローテーション）: 同一保持局面内の2本目以降のシュート
    # 既存項目は「局面がシュートに届くか」中心で、届いた後の本数の重なりは未集計。
    def multi(seqs, label):
        sh = [s for s in seqs if s["shots"] > 0]
        multi_s = [s for s in sh if s["shots"] >= 2]
        first_xg = sum(s["shot_xgs"][0] for s in sh if s["shot_xgs"])
        rest_xg = sum(sum(s["shot_xgs"][1:]) for s in sh)
        return dict(label=label, seqs=len(seqs), shot_seqs=len(sh),
                    shots_total=sum(s["shots"] for s in sh),
                    multi_shot_seqs=len(multi_s),
                    multi_pct_of_shot_seqs=pct(len(multi_s), len(sh)),
                    shots_beyond_first=sum(s["shots"] - 1 for s in sh),
                    xg_first=round(first_xg, 3), xg_beyond_first=round(rest_xg, 3),
                    xg_beyond_share_pct=pct(rest_xg, first_xg + rest_xg) if first_xg + rest_xg else None,
                    xg_per_first_shot=round(first_xg / len(sh), 4) if sh else None,
                    xg_per_beyond_shot=round(rest_xg / sum(s["shots"] - 1 for s in sh), 4)
                    if sum(s["shots"] - 1 for s in sh) else None,
                    by_match_multi=dict(collections.Counter(s["date"] for s in multi_s)),
                    by_match_shot_seqs=dict(collections.Counter(s["date"] for s in sh)))
    out["scan_multi_shot_seqs"] = dict(nojima=multi(noj_seqs, "ノジマ"),
                                       opponent=multi(opp_seqs, "相手"),
                                       nojima_no_beleza=multi([s for s in noj_seqs if not s["beleza"]], "ノジマ・ベレーザ除外"),
                                       opponent_no_beleza=multi([s for s in opp_seqs if not s["beleza"]], "相手・ベレーザ除外"))


    # 項目1（長保持）波及確認: 継続時間帯別のxG/局面と終了後15秒被xG（旧→新）
    def dur_bins(seqs):
        rows = {}
        for lo, hi in [(0, 10), (10, 20), (20, 30), (30, 45), (45, 60), (60, 90), (90, 9999)]:
            sub = [x for x in seqs if lo <= x["dur"] < hi]
            r = rate(sub)
            r["opp_xg15after_per_old"] = round(st.mean([x["opp_xg_15after"] for x in sub]), 4) if sub else None
            r["opp_xg15after_per_new"] = round(st.mean([x["opp_xg_15after_new"] for x in sub]), 4) if sub else None
            r["arrive_ft_pct"] = pct(sum(x["arrive_ft"] for x in sub), len(sub))
            rows[f"{lo}-{hi if hi < 9999 else '超'}秒"] = r
        return rows
    out["long_possession_duration_bins"] = dict(nojima=dur_bins(noj_seqs), opponent=dur_bins(opp_seqs))

    (BASE / "nightly-2d-recheck-2026-12-10.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

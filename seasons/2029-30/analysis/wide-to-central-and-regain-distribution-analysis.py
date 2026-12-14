#!/usr/bin/env python3
"""深掘り優先順位5「ワイド→中央変換機構＋奪取後の出し方」(2026-12-09)。

集計前に固定した定義（結果で後付けしない）:
  母数: 取得済み .fmlens 9試合（2029-08-26〜2029-10-24）、ノジマのみ。
    既存数値（入口58%ワイド等）は8試合時点のもの。本書は9試合を主とし、
    ベレーザ2試合（2029-09-16カップ、2029-10-20）を除く7試合を感度とする。
  ゾーン: 5レーン（中央=中央線から9.16m以内、ハーフスペース=20.16m以内、
    ワイド=20.16m超。ペナルティエリア幅40.32m基準）×3サード
    （境界はゴールライン間距離の3等分、halfL/3）。
  保持局面: possession が同一チームで続く区間（Noneは直前継続）。
    局面の開始が相手保持からの切替なら「奪取」、それ以外（試合開始・
    ピリオド開始等）は「再開・その他」とし、奪取分析の母数に入れない。
  ファイナルサード入口: 保持局面内でボールが初めてファイナルサード
    （ay>halfL/3）に入ったフレームのレーン。局面開始時点で既に
    ファイナルサードにある場合は入口=開始位置とし「開始時到達済み」と
    区別する。入口後の最初のシュート（イベント種別1-5）のレーンと
    同一局面で接続する（入口とシュートで分母を分けない）。
  中央化の手段: ワイド／ハーフスペース入口→中央シュートの局面で、
    シュート直前にボールが中央レーン（|lx|<=9.16）へ入った瞬間を特定し、
    その前後2秒のイベントで分類する。優先順位は
    シュートのこぼれ・弾き返し後 > クロス到達 > パス到達 >
    相手イベント直後のこぼれ > 保持者の運搬（ドリブル）> 判定保留。
    パスは距離区分（ショート15m未満／ミドル15-30m／ロング30m超）と
    横移動量10m以上／15m以上を併記する。
  奪取後の出し方: 奪取局面で最初の自チームのパス／クロス試行
    （種別7/8/10/11/12/13/15/16、スローイン flags bit3 は除外して別掲）。
    方向は到達点−開始点の縦差で、後ろ（-2m未満）／横（-2〜2m）／
    前（2m超）。感度として符号のみ（後ろ<0／前>=0）も出す。
  奪取方法: タックル／インターセプトの別はイベント種別から一意に
    判定できないため、奪取直前10秒以内の最後のイベントで代理分類する
    （相手パス未完了／相手クロス／相手シュート／相手その他／
    自チームその他／イベントなし）。方法の断定はしない。
  相手前方人数: 奪取フレームでボールより相手ゴール側（ayが大きい側）に
    いる相手選手数（GK含む）。味方前方人数も併記する。
  結果: 同一保持局面内のシュート有無を主とし、奪取後15秒以内の
    シュートは重複計上があり得る集中場所の指標として感度に置く。
    xGは局面内の増分（フレームの累積xG差）。
出力: 同フォルダ wide-to-central-and-regain-distribution-analysis.json
"""
import bisect, collections, json, math, pathlib, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "data/2029-30/cross-ledger"))
import build_cross_ledger as B  # noqa: E402

PASS_TYPES = (7, 8, 10, 11)
CROSS_TYPES = (12, 13, 15, 16)
SHOT_TYPES = (1, 2, 3, 4, 5)
THROW_IN_BIT = 8
CORNER_BIT = 64
BELEZA_DATES = {"2029-09-16", "2029-10-20"}


def pct(n, d):
    return round(100 * n / d, 1) if d else None


def wilson(n, d):
    if not d:
        return None
    z, p = 1.96, n / d
    den = 1 + z * z / d
    c = (p + z * z / (2 * d)) / den
    h = z * math.sqrt(p * (1 - p) / d + z * z / (4 * d * d)) / den
    return [round(100 * max(0, c - h), 1), round(100 * min(1, c + h), 1)]


def fisher(a, b, c, d):
    """2x2 [[a,b],[c,d]] 両側 Fisher exact p値。"""
    n, r1, c1 = a + b + c + d, a + b, a + c
    def hyp(x):
        return math.comb(c1, x) * math.comb(n - c1, r1 - x) / math.comb(n, r1)
    lo, hi = max(0, r1 - (n - c1)), min(r1, c1)
    p_obs = hyp(a)
    return round(sum(hyp(x) for x in range(lo, hi + 1) if hyp(x) <= p_obs * 1.0000001), 4)


def lane_of(lx):
    return "中央" if abs(lx) <= 9.16 else "ハーフスペース" if abs(lx) <= 20.16 else "ワイド"


def third_of(ay, halfL):
    return "ファイナルサード" if ay > halfL / 3 else "自陣サード" if ay < -halfL / 3 else "ミドルサード"


def rate_row(rows, key="shot"):
    n = sum(1 for r in rows if r[key])
    return dict(n=len(rows), hit=n, rate_pct=pct(n, len(rows)), wilson95=wilson(n, len(rows)),
                xg=round(sum(r.get("xg", 0) for r in rows), 2))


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
    nojima = match["nojima"]
    opp = "away" if nojima == "home" else "home"
    sign_n = 1 if nojima == "home" else -1
    by_tick = {f["tick"]: i for i, f in enumerate(frames)}

    def to_nojima(period, x, y):
        lx, ay = B.norm(period, x, y)
        return sign_n * lx, sign_n * ay

    # フレームごとのボール位置（ノジマ攻撃方向基準、m）と保持チーム（None継続）
    cur = None
    for f in frames:
        if f["possession"] is not None:
            cur = f["possession"]
        f["_poss"] = cur
        f["_ball"] = to_nojima(f["period"], f["ballX"] / 100, f["ballY"] / 100)

    # イベントをノジマ基準座標へ
    evs = []
    for e in events:
        if e["tick"] not in by_tick:
            continue
        f = frames[by_tick[e["tick"]]]
        lx, ay = to_nojima(f["period"], e["lat"], e["lon"])
        if e["traj"]:
            elx, eay = to_nojima(f["period"], e["traj"][-1][0], e["traj"][-1][1])
        else:
            elx, eay = lx, ay
        evs.append(dict(type=e["eventType"], flags=e["flags"], team=e["team"],
                        tick=e["tick"], comp=e["completionTick"], disp=f["displayTick"],
                        period=f["period"], lx=lx, ay=ay, elx=elx, eay=eay,
                        frame_idx=by_tick[e["tick"]], pid=e["playerId"], rid=e["receiverId"]))
    evs.sort(key=lambda r: (r["tick"], r["frame_idx"]))

    # 保持局面（セグメント）
    segs = []
    start = 0
    for i in range(1, len(frames) + 1):
        if i == len(frames) or frames[i]["_poss"] != frames[start]["_poss"] \
                or frames[i]["period"] != frames[start]["period"]:
            segs.append((start, i - 1))
            start = i

    ev_frame_idx = [ev["frame_idx"] for ev in evs]
    entries, regains = [], []
    for si, (s, e_idx) in enumerate(segs):
        if frames[s]["_poss"] != nojima:
            continue
        prev_team = frames[segs[si - 1][0]]["_poss"] if si > 0 and \
            frames[segs[si - 1][0]]["period"] == frames[s]["period"] else None
        seg_evs = evs[bisect.bisect_left(ev_frame_idx, s):bisect.bisect_right(ev_frame_idx, e_idx)]
        shots = [ev for ev in seg_evs if ev["team"] == nojima and ev["type"] in SHOT_TYPES]
        xg_seg = sum(max(0.0, frames[min(sh["frame_idx"] + 20, len(frames) - 1)][nojima]["xg"]
                         - frames[sh["frame_idx"]][nojima]["xg"])
                     for sh in shots
                     if frames[min(sh["frame_idx"] + 20, len(frames) - 1)]["period"] == frames[s]["period"])
        base = dict(date=match["date"], opponent=match["opponent"],
                    beleza=match["date"] in BELEZA_DATES, period=frames[s]["period"],
                    minute=round(frames[s]["displayTick"] / 240, 1),
                    score_diff=frames[s][nojima]["goals"] - frames[s][opp]["goals"],
                    dur_sec=round((frames[e_idx]["displayTick"] - frames[s]["displayTick"]) / 4, 1),
                    xg=round(xg_seg, 3), shot=bool(shots), shots_n=len(shots))

        # ---- ファイナルサード入口 ----
        entry_i = next((i for i in range(s, e_idx + 1)
                        if frames[i]["_ball"][1] > halfL / 3), None)
        if entry_i is not None:
            lx, ay = frames[entry_i]["_ball"]
            after = [sh for sh in shots if sh["frame_idx"] >= entry_i]
            first_shot = after[0] if after else None
            row = dict(base, entry_lane=lane_of(lx), entry_side="左" if lx > 0 else "右",
                       entry_lx=round(lx, 2), entry_ay=round(ay, 2),
                       started_in_ft=(entry_i == s),
                       entry_from_regain=(prev_team == opp),
                       shot_after_entry=bool(after),
                       first_shot_lane=lane_of(first_shot["lx"]) if first_shot else None,
                       first_shot_lx=round(first_shot["lx"], 2) if first_shot else None,
                       first_shot_ay=round(first_shot["ay"], 2) if first_shot else None,
                       sec_entry_to_shot=round((first_shot["disp"] - frames[entry_i]["displayTick"]) / 4, 1)
                       if first_shot else None,
                       passes_entry_to_shot=None, centralize=None)
            if first_shot:
                between = [ev for ev in seg_evs if ev["team"] == nojima
                           and entry_i <= ev["frame_idx"] < first_shot["frame_idx"]]
                row["passes_entry_to_shot"] = sum(1 for ev in between if ev["type"] in PASS_TYPES)
                if lane_of(lx) != "中央" and lane_of(first_shot["lx"]) == "中央":
                    row["centralize"] = classify_centralize(
                        frames, seg_evs, entry_i, first_shot, nojima, opp)
            entries.append(row)

        # ---- 奪取 ----
        if prev_team != opp:
            continue
        lx, ay = frames[s]["_ball"]
        pos = {}
        for p in frames[s]["players"]:
            if p[4]:
                pos[p[1]] = (*to_nojima(frames[s]["period"], p[3], p[5]), p[2])
        opp_ahead = sum(1 for v in pos.values() if v[2] == opp and v[1] > ay)
        mate_ahead = sum(1 for v in pos.values() if v[2] == nojima and v[1] > ay)
        # 直前イベント（10秒以内、パス／クロス／シュートのみで代理分類。
        # タックル／インターセプトの別は種別から一意に判定できない）
        lo = bisect.bisect_left(ev_frame_idx, s - 400)
        prev_evs = [ev for ev in evs[lo:bisect.bisect_left(ev_frame_idx, s)]
                    if frames[s]["displayTick"] - ev["disp"] <= 40
                    and ev["period"] == frames[s]["period"]
                    and ev["type"] in PASS_TYPES + CROSS_TYPES + SHOT_TYPES]
        last = prev_evs[-1] if prev_evs else None
        if last is None:
            method = "直前10秒にパス・クロス・シュートなし"
        elif last["team"] == opp and last["type"] in (8, 10, 11):
            method = "相手パス未完了の直後"
        elif last["team"] == opp and last["type"] == 7:
            method = "相手パス完了の直後（保持者から奪取等）"
        elif last["team"] == opp and last["type"] in CROSS_TYPES:
            method = "相手クロスの直後"
        elif last["team"] == opp and last["type"] in SHOT_TYPES:
            method = "相手シュートの直後"
        else:
            method = "自チームのパス・クロス・シュートの直後（こぼれ回収等）"
        dist_evs = [ev for ev in seg_evs if ev["team"] == nojima
                    and ev["type"] in PASS_TYPES + CROSS_TYPES
                    and not (ev["flags"] & THROW_IN_BIT)]
        first = dist_evs[0] if dist_evs else None
        second = dist_evs[1] if len(dist_evs) > 1 else None
        def direction(ev):
            if ev is None:
                return None
            g = ev["eay"] - ev["ay"]
            return "後ろ" if g < -2 else "前" if g > 2 else "横"
        reached_ft = entry_i is not None
        shot15 = any(sh["disp"] - frames[s]["displayTick"] <= 60 for sh in shots)
        regains.append(dict(
            base, regain_third=third_of(ay, halfL), regain_lane=lane_of(lx),
            regain_lx=round(lx, 2), regain_ay=round(ay, 2), deep_ay_lt_minus42=ay < -42,
            method=method, opp_ahead=opp_ahead, mate_ahead=mate_ahead,
            first_dir=direction(first),
            first_dir_sign=("後ろ" if first and first["eay"] - first["ay"] < 0 else
                            "前" if first else None),
            first_type=("クロス" if first and first["type"] in CROSS_TYPES else
                        "パス" if first else None),
            first_gain_m=round(first["eay"] - first["ay"], 2) if first else None,
            first_dist_m=round(math.hypot(first["elx"] - first["lx"],
                                          first["eay"] - first["ay"]), 2) if first else None,
            first_end_lane=lane_of(first["elx"]) if first else None,
            first_widens=bool(first and abs(first["elx"]) > abs(first["lx"]) + 5),
            first_centralizes=bool(first and abs(first["elx"]) <= 9.16 < abs(first["lx"])),
            first_completed=bool(first and first["type"] == 7),
            sec_to_first=round((first["disp"] - frames[s]["displayTick"]) / 4, 1) if first else None,
            second_dir=direction(second),
            second_end_lane=lane_of(second["elx"]) if second else None,
            reached_ft=reached_ft, shot15=shot15))

    # ファイナルサード発パスの横移動量（大きな横パスの母数接続）
    ft_passes = []
    for ev in evs:
        if ev["team"] == nojima and ev["type"] in PASS_TYPES and not (ev["flags"] & THROW_IN_BIT) \
                and ev["ay"] > halfL / 3:
            ft_passes.append(dict(date=match["date"], beleza=match["date"] in BELEZA_DATES,
                                  completed=ev["type"] == 7,
                                  lateral_m=round(abs(ev["elx"] - ev["lx"]), 2),
                                  dist_m=round(math.hypot(ev["elx"] - ev["lx"],
                                                          ev["eay"] - ev["ay"]), 2),
                                  start_lane=lane_of(ev["lx"]), end_lane=lane_of(ev["elx"])))
    all_shots = [dict(date=match["date"], beleza=match["date"] in BELEZA_DATES,
                      lane=lane_of(ev["lx"]), lx=round(ev["lx"], 2), ay=round(ev["ay"], 2))
                 for ev in evs if ev["team"] == nojima and ev["type"] in SHOT_TYPES]
    return entries, regains, ft_passes, all_shots


def classify_centralize(frames, seg_evs, entry_i, shot, nojima, opp):
    """中央レーンへ入った瞬間と、その手段を分類する。"""
    # シュート直前で最後に中央レーン外にいたフレーム
    cross_i = None
    for i in range(shot["frame_idx"], entry_i - 1, -1):
        if abs(frames[i]["_ball"][0]) > 9.16:
            cross_i = i + 1
            break
    if cross_i is None:
        return dict(means="入口後ずっと中央レーン内（判定保留）", detail=None)
    cross_disp = frames[cross_i]["displayTick"]
    window = [ev for ev in seg_evs if abs(ev["disp"] - cross_disp) <= 8]  # 前後2秒
    prior_shots = [ev for ev in seg_evs if ev["team"] == nojima
                   and ev["type"] in SHOT_TYPES and ev["frame_idx"] < shot["frame_idx"]
                   and ev["disp"] >= cross_disp - 40]
    crosses = [ev for ev in window if ev["team"] == nojima and ev["type"] in CROSS_TYPES
               and abs(ev["elx"]) <= 9.16]
    passes = [ev for ev in window if ev["team"] == nojima and ev["type"] in PASS_TYPES
              and abs(ev["elx"]) <= 9.16]
    opp_evs = [ev for ev in window if ev["team"] == opp]
    if prior_shots and not crosses and not passes:
        return dict(means="シュートのこぼれ・弾き返し後", detail=None)
    if crosses:
        ev = crosses[-1]
        return dict(means="クロスの到達で中央へ",
                    detail=dict(end_lane=lane_of(ev["elx"]),
                                lateral_m=round(abs(ev["elx"] - ev["lx"]), 2)))
    if passes:
        ev = passes[-1]
        d = math.hypot(ev["elx"] - ev["lx"], ev["eay"] - ev["ay"])
        dc = "ショートパス" if d < 15 else "ミドルパス" if d <= 30 else "ロングパス"
        return dict(means=f"パス到達で中央へ（{dc}）",
                    detail=dict(dist_m=round(d, 2), lateral_m=round(abs(ev["elx"] - ev["lx"]), 2),
                                start_lane=lane_of(ev["lx"]), end_lane=lane_of(ev["elx"]),
                                completed=ev["type"] == 7))
    if opp_evs:
        return dict(means="相手イベント直後のこぼれ", detail=None)
    # 保持者の運搬か: 中央化前後の保持スロット
    holders = {frames[i]["holderSlot"] for i in range(max(entry_i, cross_i - 8),
                                                      min(shot["frame_idx"], cross_i + 8) + 1)}
    holders.discard(None)
    if len(holders) <= 1:
        return dict(means="保持者の運搬（ドリブル）で中央へ", detail=None)
    return dict(means="判定保留（こぼれ球等）", detail=None)


def group_rate(rows, keyfn, hit="shot"):
    g = collections.defaultdict(list)
    for r in rows:
        g[keyfn(r)].append(r)
    return {str(k): rate_row(v, hit) for k, v in sorted(g.items(), key=lambda kv: -len(kv[1]))}


def main():
    matches = B.collect_matches()
    entries, regains, ft_passes, all_shots = [], [], [], []
    for m in matches:
        e, r, p, s = extract(m)
        entries += e; regains += r; ft_passes += p; all_shots += s
        print(m["date"], m["opponent"], "entries", len(e), "regains", len(r), "shots", len(s))

    def subsets(rows):
        return {"全9試合": rows, "ベレーザ除外7試合": [r for r in rows if not r["beleza"]]}

    out = dict(matches=[dict(date=m["date"], opponent=m["opponent"]) for m in matches],
               definitions="スクリプト冒頭docstring参照")

    # ---------- 入口→シュート接続 ----------
    conv = {}
    for label, rows in subsets(entries).items():
        matrix = {}
        for lane in ("ワイド", "ハーフスペース", "中央"):
            sub = [r for r in rows if r["entry_lane"] == lane]
            matrix[lane] = dict(
                entries=len(sub), share_pct=pct(len(sub), len(rows)),
                no_shot=sum(1 for r in sub if not r["shot_after_entry"]),
                shot_wide=sum(1 for r in sub if r["first_shot_lane"] == "ワイド"),
                shot_half=sum(1 for r in sub if r["first_shot_lane"] == "ハーフスペース"),
                shot_central=sum(1 for r in sub if r["first_shot_lane"] == "中央"),
                shot_rate_pct=pct(sum(1 for r in sub if r["shot_after_entry"]), len(sub)),
                central_shot_rate_pct=pct(sum(1 for r in sub if r["first_shot_lane"] == "中央"), len(sub)),
                xg=round(sum(r["xg"] for r in sub), 2),
                xg_per_entry=round(sum(r["xg"] for r in sub) / len(sub), 3) if sub else None)
        conv[label] = dict(
            entries_total=len(rows),
            started_in_ft=sum(1 for r in rows if r["started_in_ft"]),
            matrix=matrix,
            by_side={side: group_rate([r for r in rows if r["entry_side"] == side],
                                      lambda r: r["entry_lane"], "shot_after_entry")
                     for side in ("左", "右")},
            wide_entry_central_shot_sec=statistics.median(
                [r["sec_entry_to_shot"] for r in rows
                 if r["entry_lane"] == "ワイド" and r["first_shot_lane"] == "中央"]) if any(
                r["entry_lane"] == "ワイド" and r["first_shot_lane"] == "中央" for r in rows) else None,
            wide_entry_central_shot_passes=statistics.median(
                [r["passes_entry_to_shot"] for r in rows
                 if r["entry_lane"] == "ワイド" and r["first_shot_lane"] == "中央"
                 and r["passes_entry_to_shot"] is not None]) if any(
                r["entry_lane"] == "ワイド" and r["first_shot_lane"] == "中央" for r in rows) else None)
    # 開始時到達済みを除く感度（運んで入った入口のみ）
    carried = [r for r in entries if not r["started_in_ft"]]
    conv["開始時到達済み除外（運んで入った入口）"] = dict(
        entries_total=len(carried),
        entry_lane_share={lane: pct(sum(1 for r in carried if r["entry_lane"] == lane), len(carried))
                          for lane in ("ワイド", "ハーフスペース", "中央")},
        matrix_shot_rate={lane: pct(sum(1 for r in carried
                                        if r["entry_lane"] == lane and r["shot_after_entry"]),
                                    sum(1 for r in carried if r["entry_lane"] == lane))
                          for lane in ("ワイド", "ハーフスペース", "中央")})
    out["conversion"] = conv
    out["all_shots_lane"] = {label: {lane: sum(1 for r in rows if r["lane"] == lane)
                                     for lane in ("ワイド", "ハーフスペース", "中央")}
                             | {"total": len(rows)}
                             for label, rows in subsets(all_shots).items()}

    # 中央化の手段
    cent = [r for r in entries if r["centralize"]]
    out["centralize_means"] = {
        label: dict(n=len(rows),
                    means=dict(collections.Counter(r["centralize"]["means"] for r in rows)),
                    from_wide=dict(collections.Counter(
                        r["centralize"]["means"] for r in rows if r["entry_lane"] == "ワイド")),
                    from_half=dict(collections.Counter(
                        r["centralize"]["means"] for r in rows if r["entry_lane"] == "ハーフスペース")),
                    pass_lateral_ge10=sum(1 for r in rows if r["centralize"]["detail"]
                                          and r["centralize"]["detail"].get("lateral_m", 0) >= 10),
                    pass_lateral_ge15=sum(1 for r in rows if r["centralize"]["detail"]
                                          and r["centralize"]["detail"].get("lateral_m", 0) >= 15),
                    detail_start_lane=dict(collections.Counter(
                        r["centralize"]["detail"]["start_lane"] for r in rows
                        if r["centralize"]["detail"] and "start_lane" in r["centralize"]["detail"])),
                    detail_median_lateral_m=statistics.median(
                        [r["centralize"]["detail"]["lateral_m"] for r in rows
                         if r["centralize"]["detail"]]) if any(
                        r["centralize"]["detail"] for r in rows) else None,
                    detail_median_dist_m=statistics.median(
                        [r["centralize"]["detail"]["dist_m"] for r in rows
                         if r["centralize"]["detail"] and "dist_m" in r["centralize"]["detail"]]) if any(
                        r["centralize"]["detail"] and "dist_m" in r["centralize"]["detail"]
                        for r in rows) else None)
        for label, rows in subsets(cent).items()}

    # 大きな横パス（ファイナルサード発）
    out["ft_lateral_passes"] = {
        label: dict(passes=len(rows),
                    lateral_ge10=sum(1 for r in rows if r["lateral_m"] >= 10),
                    lateral_ge10_pct=pct(sum(1 for r in rows if r["lateral_m"] >= 10), len(rows)),
                    lateral_ge15=sum(1 for r in rows if r["lateral_m"] >= 15),
                    lateral_ge15_pct=pct(sum(1 for r in rows if r["lateral_m"] >= 15), len(rows)),
                    wide_to_central=sum(1 for r in rows if r["start_lane"] == "ワイド"
                                        and r["end_lane"] == "中央"),
                    wide_to_half_or_central=sum(1 for r in rows if r["start_lane"] == "ワイド"
                                                and r["end_lane"] in ("ハーフスペース", "中央")))
        for label, rows in subsets(ft_passes).items()}

    # ---------- 奪取後の出し方 ----------
    reg = {}
    for label, rows in subsets(regains).items():
        with_first = [r for r in rows if r["first_dir"]]
        back = [r for r in with_first if r["first_dir"] == "後ろ"]
        fwd = [r for r in with_first if r["first_dir"] == "前"]
        reg[label] = dict(
            regains_total=len(rows), with_first_pass=len(with_first),
            no_first_pass=len(rows) - len(with_first),
            by_direction=group_rate(with_first, lambda r: r["first_dir"]),
            by_direction_sign=group_rate(with_first, lambda r: r["first_dir_sign"]),
            fisher_back_vs_fwd=fisher(sum(r["shot"] for r in back), sum(not r["shot"] for r in back),
                                      sum(r["shot"] for r in fwd), sum(not r["shot"] for r in fwd)),
            by_third=group_rate(rows, lambda r: r["regain_third"]),
            by_third_x_direction={
                t: group_rate([r for r in with_first if r["regain_third"] == t],
                              lambda r: r["first_dir"])
                for t in ("自陣サード", "ミドルサード", "ファイナルサード")},
            deep_ay_lt_minus42=rate_row([r for r in rows if r["deep_ay_lt_minus42"]]),
            by_lane=group_rate(rows, lambda r: r["regain_lane"]),
            by_method=group_rate(rows, lambda r: r["method"]),
            by_method_x_direction={
                m: group_rate([r for r in with_first if r["method"] == m], lambda r: r["first_dir"])
                for m in sorted({r["method"] for r in rows})},
            by_opp_ahead=group_rate(rows, lambda r: "0-3人" if r["opp_ahead"] <= 3 else
                                    "4-6人" if r["opp_ahead"] <= 6 else "7人以上"),
            by_opp_ahead_x_direction={
                k: group_rate([r for r in with_first
                               if ("0-3人" if r["opp_ahead"] <= 3 else
                                   "4-6人" if r["opp_ahead"] <= 6 else "7人以上") == k],
                              lambda r: r["first_dir"])
                for k in ("0-3人", "4-6人", "7人以上")},
            by_score=group_rate(rows, lambda r: "リード" if r["score_diff"] > 0 else
                                "同点" if r["score_diff"] == 0 else "ビハインド"),
            first_widens_rate={d: pct(sum(1 for r in with_first
                                          if r["first_dir"] == d and r["first_widens"]),
                                      sum(1 for r in with_first if r["first_dir"] == d))
                               for d in ("後ろ", "横", "前")},
            second_dir_after_first={
                d: dict(collections.Counter(r["second_dir"] for r in with_first
                                            if r["first_dir"] == d and r["second_dir"]))
                for d in ("後ろ", "横", "前")},
            reached_ft_by_direction={
                d: pct(sum(1 for r in with_first if r["first_dir"] == d and r["reached_ft"]),
                       sum(1 for r in with_first if r["first_dir"] == d))
                for d in ("後ろ", "横", "前")},
            shot15_by_direction=group_rate(with_first, lambda r: r["first_dir"], "shot15"),
            median_sec_to_first={d: statistics.median(
                [r["sec_to_first"] for r in with_first if r["first_dir"] == d])
                for d in ("後ろ", "横", "前") if any(r["first_dir"] == d for r in with_first)},
            median_opp_ahead_by_direction={d: statistics.median(
                [r["opp_ahead"] for r in with_first if r["first_dir"] == d])
                for d in ("後ろ", "横", "前") if any(r["first_dir"] == d for r in with_first)},
            median_regain_ay_by_direction={d: round(statistics.median(
                [r["regain_ay"] for r in with_first if r["first_dir"] == d]), 1)
                for d in ("後ろ", "横", "前") if any(r["first_dir"] == d for r in with_first)})
    out["regain"] = reg

    # 代表場面（中央化の手段ごと・奪取後ろ→シュート）
    out["examples_centralize"] = [
        dict(date=r["date"], opponent=r["opponent"], minute=r["minute"],
             entry_lane=r["entry_lane"], means=r["centralize"]["means"],
             sec_entry_to_shot=r["sec_entry_to_shot"])
        for r in cent[:40]]
    out["examples_regain_back_shot"] = [
        dict(date=r["date"], opponent=r["opponent"], minute=r["minute"],
             regain_third=r["regain_third"], regain_lane=r["regain_lane"],
             method=r["method"], opp_ahead=r["opp_ahead"], xg=r["xg"])
        for r in regains if r["first_dir"] == "後ろ" and r["shot"]]
    # 図版用生データ（入口・シュート位置、奪取位置）
    out["plot_entries"] = [dict(lx=r["entry_lx"], ay=r["entry_ay"], lane=r["entry_lane"],
                                shot=r["shot_after_entry"], shot_lane=r["first_shot_lane"],
                                slx=r["first_shot_lx"], say=r["first_shot_ay"],
                                beleza=r["beleza"]) for r in entries]
    out["plot_regains"] = [dict(lx=r["regain_lx"], ay=r["regain_ay"], dir=r["first_dir"],
                                shot=r["shot"], opp_ahead=r["opp_ahead"], beleza=r["beleza"])
                           for r in regains]

    dest = BASE / "wide-to-central-and-regain-distribution-analysis.json"
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print("wrote", dest)
    print(json.dumps({k: out[k] for k in ("conversion", "centralize_means", "ft_lateral_passes",
                                          "all_shots_lane")}, ensure_ascii=False, indent=1))
    print(json.dumps(out["regain"], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

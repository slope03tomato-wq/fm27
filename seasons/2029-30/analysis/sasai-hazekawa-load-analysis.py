#!/usr/bin/env python3
"""Sasai／Hazekawaの負荷と代替（深掘り優先順位2、2026-12-09）。

集計前に固定した定義:
  対象: .fmlens 9試合（2029-08-26〜2029-10-24）、ノジマ。ベレーザ2試合
    （2029-09-16カップ、2029-10-20リーグ）除外を感度として併記。
  出場分: フレームの isOnPitch 区間を試合時計（displayTick 4tick=1秒）で積算。
    ピリオド境界では区間を切る。交代時刻は出場区間の終端。
  走行距離: 1秒間隔に間引いた座標の移動距離の合計（座標ジッタ回避）。
    高速移動は1秒区間の速度5.5m/s以上（19.8km/h以上）の距離。
  受け手: 完了パス（種別7、スローイン flags bit3 除外）の receiverId。
  パス試行: 種別7/8/10/11（スローイン除外）。クロス: 種別12/13/15/16、
    コーナーは flags bit6。シュート: 種別1〜5。
  前進パス: 完了パスで到達縦位置−開始縦位置が10m以上（本書の数値条件）。
  受領ゾーン: 5レーン（中央=中央線から9.16m以内、ハーフスペース=20.16m以内、
    ワイド=20.16m超。ペナルティエリア幅40.32m基準）×3サード。
    左右はノジマ攻撃方向基準（lx+ = 左）。
  受領後15秒: 試合時計60tick以内・同一ピリオド、保持が相手へ移れば打ち切り。
    シュート／xG増分は重複計上があり得るため因果でなく集中場所の指標。
    窓感度として10秒・30秒も併記。
  チーム出力の層別: 1分単位の区間に、Sasai／Hazekawaの出場有無、
    スコア状態（リード／同点／ビハインド、区間開始時）、時間帯
    （0-30／30-60／60-75／75分以降）を付け、シュート・xG・被シュート・被xG・
    完了パス・保持率を積算する。交代前後は交代時刻の前後15分でも見る。
  代替者: 対象選手の出場終了から2分以内に出場開始した選手（交代で入った選手の推定）。
出力: 同フォルダ sasai-hazekawa-load-analysis.json と標準出力の要約。
"""
import collections, json, math, pathlib, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "data/2029-30/cross-ledger"))
import build_cross_ledger as B  # noqa: E402

PASS_ATTEMPT = (7, 8, 10, 11)
CROSS = (12, 13, 15, 16)
SHOT = (1, 2, 3, 4, 5)
THROW_BIT, CORNER_BIT = 8, 64
BELEZA = {"2029-09-16", "2029-10-20"}
TARGETS = ["Sasai", "Hazekawa"]


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 2) if xs else None


def rate(n, minutes):
    return round(n * 90 / minutes, 2) if minutes else None


def third_of(ay, halfL):
    return "ファイナルサード" if ay > halfL / 3 else "自陣サード" if ay < -halfL / 3 else "ミドルサード"


def lane_of(lx):
    d = abs(lx)
    if d <= 9.16:
        return "中央"
    side = "左" if lx > 0 else "右"
    return side + ("ハーフスペース" if d <= 20.16 else "ワイド")


def band_of(minute):
    return "0-30分" if minute < 30 else "30-60分" if minute < 60 else "60-75分" if minute < 75 else "75分以降"


def extract(match, id2name):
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
    slot_names = B.player_names() if match["date"] == "2029-10-24" else {}

    def to_nojima(period, x, y):
        lx, ay = B.norm(period, x, y)
        sign = 1 if nojima == "home" else -1
        return sign * lx, sign * ay

    event_ticks = {e["tick"] for e in events} | {e["completionTick"] for e in events}
    for f in frames:
        pos = {}
        for p in f["players"]:
            if p[4]:
                pos[p[1]] = (*to_nojima(f["period"], p[3], p[5]), p[2])
            if slot_names and p[0] in slot_names and p[1]:
                id2name[p[1]] = slot_names[p[0]]
        f["_pos"] = pos if f["tick"] in event_ticks else {
            pid: v for pid, v in pos.items() if v[2] == nojima}
        f["_minute"] = f["displayTick"] / 240
        f["_score"] = f[nojima]["goals"] - f[opp]["goals"]
    by_tick = {f["tick"]: i for i, f in enumerate(frames)}

    # 出場区間と走行距離（1秒間引き）
    players = {}
    prev_sample = {}
    for i, f in enumerate(frames):
        on = {pid for pid, v in f["_pos"].items() if v[2] == nojima}
        for pid in on:
            pl = players.setdefault(pid, dict(minutes=0.0, dist_m=0.0, fast_m=0.0,
                                              dist_opp_poss_m=0.0, segments=[],
                                              band_minutes=collections.Counter(),
                                              band_dist=collections.Counter()))
            if i + 1 < len(frames) and frames[i + 1]["period"] == f["period"]:
                dt = (frames[i + 1]["displayTick"] - f["displayTick"]) / 240
                if 0 <= dt < 0.1:
                    pl["minutes"] += dt
                    pl["band_minutes"][band_of(f["_minute"])] += dt
            seg = pl["segments"]
            if not seg or seg[-1]["period"] != f["period"] or seg[-1]["end_idx"] < i - 1:
                seg.append(dict(period=f["period"], start_min=f["_minute"],
                                end_min=f["_minute"], start_idx=i, end_idx=i,
                                score_start=f["_score"]))
            else:
                seg[-1]["end_min"] = f["_minute"]
                seg[-1]["end_idx"] = i
            # 1秒サンプル（displayTickが4の倍数に最も近いフレームで代用: 前回から4tick以上）
            last = prev_sample.get(pid)
            if last is None or f["period"] != last[0]:
                prev_sample[pid] = (f["period"], f["displayTick"], f["_pos"][pid][:2],
                                    f["possession"])
            elif f["displayTick"] - last[1] >= 4:
                d = math.hypot(f["_pos"][pid][0] - last[2][0],
                               f["_pos"][pid][1] - last[2][1])
                secs = (f["displayTick"] - last[1]) / 4
                if secs <= 3:  # 交代・中断をまたがない
                    pl["dist_m"] += d
                    pl["band_dist"][band_of(f["_minute"])] += d
                    if d / secs >= 5.5:
                        pl["fast_m"] += d
                    if last[3] == opp:
                        pl["dist_opp_poss_m"] += d
                prev_sample[pid] = (f["period"], f["displayTick"], f["_pos"][pid][:2],
                                    f["possession"])
        for pid in list(prev_sample):
            if pid not in on:
                del prev_sample[pid]

    # イベント（両チーム、シュートは被シュート用に相手も）
    rows = []
    for e in events:
        if e["tick"] not in by_tick:
            continue
        f = frames[by_tick[e["tick"]]]
        sign = 1 if e["team"] == nojima else -1
        lx, ay = to_nojima(f["period"], e["lat"], e["lon"])
        if sign < 0:
            lx, ay = -lx, -ay  # 相手基準（相手の攻撃方向）
        if e["traj"]:
            elx, eay = to_nojima(f["period"], e["traj"][-1][0], e["traj"][-1][1])
            if sign < 0:
                elx, eay = -elx, -eay
        else:
            elx, eay = lx, ay
        rows.append(dict(date=match["date"], opponent=match["opponent"],
                         team="nojima" if e["team"] == nojima else "opp",
                         type=e["eventType"], flags=e["flags"], tick=e["tick"],
                         comp=e["completionTick"], minute=f["_minute"],
                         period=f["period"], score=f["_score"],
                         pid=e["playerId"], rid=e["receiverId"],
                         lx=lx, ay=ay, elx=elx, eay=eay, halfL=halfL,
                         frame_idx=by_tick[e["tick"]]))
    rows.sort(key=lambda r: r["tick"])

    # 受領後の窓（10/15/30秒）と受領時の最寄り相手
    shots_nojima = [r for r in rows if r["team"] == "nojima" and r["type"] in SHOT]
    for r in rows:
        if r["team"] != "nojima":
            continue
        r["gain"] = round(r["eay"] - r["ay"], 2)
        r["start_zone"] = third_of(r["ay"], halfL) + lane_of(r["lx"])
        r["end_zone"] = third_of(r["eay"], halfL) + lane_of(r["elx"])
        r["end_third"] = third_of(r["eay"], halfL)
        r["end_lane"] = lane_of(r["elx"])
        if r["type"] == 7 and not (r["flags"] & THROW_BIT):
            ci = by_tick.get(r["comp"], r["frame_idx"])
            cf = frames[ci]
            recv = cf["_pos"].get(r["rid"])
            if recv:
                opps = [v for v in cf["_pos"].values() if v[2] == opp]
                r["recv_nearest_opp"] = min(
                    (math.hypot(v[0] - recv[0], v[1] - recv[1]) for v in opps),
                    default=None)
            for w in (10, 15, 30):
                j, loss = ci, False
                while (j + 1 < len(frames) and frames[j + 1]["period"] == cf["period"]
                       and frames[j + 1]["displayTick"] - cf["displayTick"] <= w * 4):
                    j += 1
                    if frames[j]["possession"] == opp:
                        loss = True
                        break
                ef = frames[j]
                r[f"shot{w}"] = any(r["tick"] < s["tick"] <= ef["tick"]
                                    for s in shots_nojima)
                r[f"xg{w}"] = round(max(0.0, ef[nojima]["xg"] - cf[nojima]["xg"]), 4)
                r[f"loss{w}"] = loss
    return dict(match=match, frames=frames, rows=rows, players=players,
                nojima=nojima, opp=opp, halfL=halfL)


def team_bins(data, name2pid):
    """1分単位の区間にメンバーシップ・スコア・時間帯を付けてチーム出力を積算。"""
    frames, rows = data["frames"], data["rows"]
    nojima, opp = data["nojima"], data["opp"]
    bins = {}
    for i, f in enumerate(frames):
        m = int(f["_minute"])
        b = bins.setdefault(m, dict(minute=m, frames=0, poss_frames=0,
                                    score=f["_score"], period=f["period"],
                                    on={t: name2pid[t] in f["_pos"] for t in TARGETS},
                                    xg_start=f[nojima]["xg"], xg_end=f[nojima]["xg"],
                                    opp_xg_start=f[opp]["xg"], opp_xg_end=f[opp]["xg"],
                                    shots=0, opp_shots=0, passes_completed=0,
                                    final_third_receptions=0))
        b["frames"] += 1
        if f["possession"] == nojima:
            b["poss_frames"] += 1
        b["xg_end"] = f[nojima]["xg"]
        b["opp_xg_end"] = f[opp]["xg"]
        # 出場有無は区間の過半で決める
        for t in TARGETS:
            b.setdefault(f"on_frames_{t}", 0)
            if name2pid[t] in f["_pos"]:
                b[f"on_frames_{t}"] += 1
    for b in bins.values():
        for t in TARGETS:
            b["on"][t] = b[f"on_frames_{t}"] * 2 >= b["frames"]
        b["xg"] = round(max(0.0, b["xg_end"] - b["xg_start"]), 4)
        b["opp_xg"] = round(max(0.0, b["opp_xg_end"] - b["opp_xg_start"]), 4)
        b["date"] = data["match"]["date"]
        b["opponent"] = data["match"]["opponent"]
        b["band"] = band_of(b["minute"])
        b["score_state"] = "リード" if b["score"] > 0 else "ビハインド" if b["score"] < 0 else "同点"
    for r in rows:
        b = bins.get(int(r["minute"]))
        if not b:
            continue
        if r["type"] in SHOT:
            b["shots" if r["team"] == "nojima" else "opp_shots"] += 1
        if r["team"] == "nojima" and r["type"] == 7 and not (r["flags"] & THROW_BIT):
            b["passes_completed"] += 1
            if r["end_third"] == "ファイナルサード":
                b["final_third_receptions"] += 1
    return list(bins.values())


def agg_bins(bins):
    minutes = len(bins)
    if not minutes:
        return dict(minutes=0)
    return dict(
        minutes=minutes,
        shots_per90=rate(sum(b["shots"] for b in bins), minutes),
        xg_per90=rate(round(sum(b["xg"] for b in bins), 3), minutes),
        opp_shots_per90=rate(sum(b["opp_shots"] for b in bins), minutes),
        opp_xg_per90=rate(round(sum(b["opp_xg"] for b in bins), 3), minutes),
        passes_completed_per90=rate(sum(b["passes_completed"] for b in bins), minutes),
        final_third_receptions_per90=rate(
            sum(b["final_third_receptions"] for b in bins), minutes),
        possession_pct=round(100 * sum(b["poss_frames"] for b in bins)
                             / max(1, sum(b["frames"] for b in bins)), 1),
        shots_n=sum(b["shots"] for b in bins),
        xg_sum=round(sum(b["xg"] for b in bins), 3),
    )


def player_functions(all_data, pid, dates=None):
    """機能ごとの回数（分母は出場分、別途返す）。"""
    fn = collections.Counter()
    recv_zones = collections.Counter()
    recv_nearest = []
    recv_by_band = collections.Counter()
    pass_by_band = collections.Counter()
    pass_completed_by_band = collections.Counter()
    for data in all_data:
        if dates and data["match"]["date"] not in dates:
            continue
        for r in data["rows"]:
            if r["team"] != "nojima":
                continue
            if r["type"] == 7 and not (r["flags"] & THROW_BIT) and r["rid"] == pid:
                fn["receptions"] += 1
                recv_zones[r["end_zone"]] += 1
                recv_by_band[band_of(r["minute"])] += 1
                if r.get("recv_nearest_opp") is not None:
                    recv_nearest.append(r["recv_nearest_opp"])
                if r["end_third"] == "ファイナルサード":
                    fn["final_third_receptions"] += 1
                if r["end_lane"] in ("中央", "左ハーフスペース", "右ハーフスペース"):
                    fn["central_or_halfspace_receptions"] += 1
                for w in (10, 15, 30):
                    if r.get(f"shot{w}"):
                        fn[f"reception_shot{w}_n"] += 1
                    fn[f"reception_xg{w}"] += r.get(f"xg{w}", 0)
                    if r.get(f"loss{w}"):
                        fn[f"reception_loss{w}_n"] += 1
            if r["pid"] != pid:
                continue
            if r["type"] in PASS_ATTEMPT and not (r["flags"] & THROW_BIT):
                fn["pass_attempts"] += 1
                pass_by_band[band_of(r["minute"])] += 1
                if r["type"] == 7:
                    fn["passes_completed"] += 1
                    pass_completed_by_band[band_of(r["minute"])] += 1
                    if r["gain"] >= 10:
                        fn["progressive_passes_gain10"] += 1
                    if r["end_third"] == "ファイナルサード" and r["ay"] <= r["halfL"] / 3:
                        fn["passes_into_final_third"] += 1
                    for w in (10, 15, 30):
                        if r.get(f"shot{w}"):
                            fn[f"pass_shot{w}_n"] += 1
                        fn[f"pass_xg{w}"] += r.get(f"xg{w}", 0)
            elif r["type"] in CROSS:
                if r["flags"] & CORNER_BIT:
                    fn["corner_crosses"] += 1
                else:
                    fn["open_crosses"] += 1
            elif r["type"] in SHOT:
                fn["shots"] += 1
    return fn, recv_zones, recv_nearest, recv_by_band, pass_by_band, pass_completed_by_band


def main():
    matches = B.collect_matches()
    id2name = {}
    ordered = sorted(matches, key=lambda m: m["date"] != "2029-10-24")
    all_data = []
    bins = []
    name2pid = {}
    for m in ordered:
        data = extract(m, id2name)
        for pid, name in id2name.items():
            name2pid.setdefault(name.split()[-1], pid)
        data["n_frames"] = len(data["frames"])
        print(m["date"], m["opponent"], "frames", data["n_frames"],
              "max_min", round(data["frames"][-1]["_minute"], 1), flush=True)
        bins += team_bins(data, name2pid)
        data["frames"] = []  # メモリ節約: 以後は rows / players のみ使う
        all_data.append(data)
    all_data.sort(key=lambda d: d["match"]["date"])
    bins.sort(key=lambda b: (b["date"], b["minute"]))
    print("players known:", sorted(name2pid))

    dates_all = [d["match"]["date"] for d in all_data]
    dates_no_beleza = [d for d in dates_all if d not in BELEZA]

    # 全選手の出場分・距離・機能（シェア計算用）
    roster = {}
    for name, pid in name2pid.items():
        minutes = sum(d["players"].get(pid, {}).get("minutes", 0) for d in all_data)
        if minutes < 30:
            continue
        dist = sum(d["players"].get(pid, {}).get("dist_m", 0) for d in all_data)
        fast = sum(d["players"].get(pid, {}).get("fast_m", 0) for d in all_data)
        fn, zones, nearest, rbb, pbb, pcbb = player_functions(all_data, pid)
        roster[name] = dict(pid=pid, minutes=round(minutes, 1),
                            dist_km_per90=round(dist / 1000 * 90 / minutes, 2),
                            fast_m_per90=round(fast * 90 / minutes),
                            functions=dict(fn),
                            functions_per90={k: rate(v, minutes)
                                             for k, v in fn.items()
                                             if not k.endswith(("xg10", "xg15", "xg30"))},
                            reception_zones=dict(zones.most_common()),
                            recv_nearest_opp_median_m=med(nearest))
    team_fn = collections.Counter()
    for v in roster.values():
        team_fn.update(v["functions"])
    # チーム総数は名簿外選手も含めて直接数える
    team_total = collections.Counter()
    for data in all_data:
        for r in data["rows"]:
            if r["team"] != "nojima":
                continue
            if r["type"] == 7 and not (r["flags"] & THROW_BIT):
                team_total["receptions"] += 1
                if r["end_third"] == "ファイナルサード":
                    team_total["final_third_receptions"] += 1
            if r["type"] in PASS_ATTEMPT and not (r["flags"] & THROW_BIT):
                team_total["pass_attempts"] += 1
                if r["type"] == 7:
                    team_total["passes_completed"] += 1
                    if r["gain"] >= 10:
                        team_total["progressive_passes_gain10"] += 1
            elif r["type"] in CROSS:
                team_total["corner_crosses" if r["flags"] & CORNER_BIT
                           else "open_crosses"] += 1
            elif r["type"] in SHOT:
                team_total["shots"] += 1

    # 対象2人の試合別・時間帯別
    targets = {}
    for name in TARGETS:
        pid = name2pid[name]
        per_match = []
        band_minutes = collections.Counter()
        band_dist = collections.Counter()
        for data in all_data:
            pl = data["players"].get(pid)
            if not pl:
                per_match.append(dict(date=data["match"]["date"],
                                      opponent=data["match"]["opponent"], minutes=0))
                continue
            band_minutes.update(pl["band_minutes"])
            band_dist.update(pl["band_dist"])
            fn_m, _, _, _, _, _ = player_functions([data], pid)
            per_match.append(dict(
                date=data["match"]["date"], opponent=data["match"]["opponent"],
                score=data["match"].get("score", ""),
                minutes=round(pl["minutes"], 1),
                segments=[dict(start_min=round(s["start_min"], 1),
                               end_min=round(s["end_min"], 1),
                               score_start=s["score_start"]) for s in pl["segments"]],
                dist_km=round(pl["dist_m"] / 1000, 2),
                receptions=fn_m["receptions"], shots=fn_m["shots"],
                corner_crosses=fn_m["corner_crosses"]))
        fn, zones, nearest, rbb, pbb, pcbb = player_functions(all_data, pid)
        fn_nb, _, _, _, _, _ = player_functions(all_data, pid, set(dates_no_beleza))
        minutes_nb = sum(d["players"].get(pid, {}).get("minutes", 0)
                         for d in all_data if d["match"]["date"] in dates_no_beleza)
        bands = {}
        for band in ("0-30分", "30-60分", "60-75分", "75分以降"):
            bm = band_minutes[band]
            bands[band] = dict(
                minutes=round(bm, 1),
                dist_km_per90=round(band_dist[band] / 1000 * 90 / bm, 2) if bm else None,
                receptions_per90=rate(rbb[band], bm),
                pass_attempts_per90=rate(pbb[band], bm),
                pass_completion_pct=(round(100 * pcbb[band] / pbb[band], 1)
                                     if pbb[band] else None),
                receptions_n=rbb[band], pass_attempts_n=pbb[band])
        targets[name] = dict(
            per_match=per_match, bands=bands,
            minutes_no_beleza=round(minutes_nb, 1),
            functions_no_beleza_per90={k: rate(v, minutes_nb) for k, v in fn_nb.items()
                                       if not k.endswith(("xg10", "xg15", "xg30"))},
            reception_zones=dict(zones.most_common()),
            recv_nearest_opp_median_m=med(nearest),
            recv_nearest_opp_lt3_pct=round(
                100 * sum(1 for x in nearest if x < 3) / len(nearest), 1) if nearest else None,
        )

    # チーム出力の層別（1分単位、binsは抽出時に計算済み）
    bins_nb = [b for b in bins if b["date"] not in BELEZA]

    def presence(bins_, key):
        return agg_bins([b for b in bins_ if b["on"][key]]), agg_bins(
            [b for b in bins_ if not b["on"][key]])

    stratified = {}
    for name in TARGETS:
        on, off = presence(bins, name)
        on_nb, off_nb = presence(bins_nb, name)
        by_score, by_band = {}, {}
        for state in ("リード", "同点", "ビハインド"):
            sub = [b for b in bins if b["score_state"] == state]
            by_score[state] = dict(on=agg_bins([b for b in sub if b["on"][name]]),
                                   off=agg_bins([b for b in sub if not b["on"][name]]))
        for band in ("0-30分", "30-60分", "60-75分", "75分以降"):
            sub = [b for b in bins if b["band"] == band]
            by_band[band] = dict(on=agg_bins([b for b in sub if b["on"][name]]),
                                 off=agg_bins([b for b in sub if not b["on"][name]]))
        # スコア×60分以降（交代が集中する条件）
        late = [b for b in bins if b["minute"] >= 60]
        late_by_score = {}
        for state in ("リード", "同点", "ビハインド"):
            sub = [b for b in late if b["score_state"] == state]
            late_by_score[state] = dict(
                on=agg_bins([b for b in sub if b["on"][name]]),
                off=agg_bins([b for b in sub if not b["on"][name]]))
        cross = {}
        for state in ("リード", "同点", "ビハインド"):
            for band in ("60-75分", "75分以降"):
                sub = [b for b in bins if b["score_state"] == state and b["band"] == band]
                cross[f"{state}×{band}"] = dict(
                    on=agg_bins([b for b in sub if b["on"][name]]),
                    off=agg_bins([b for b in sub if not b["on"][name]]))
        stratified[name] = dict(on=on, off=off, on_no_beleza=on_nb, off_no_beleza=off_nb,
                                late_cross=cross,
                                by_score=by_score, by_band=by_band,
                                late60_by_score=late_by_score)
    both = {}
    for label, cond in (("両方出場", lambda b: b["on"]["Sasai"] and b["on"]["Hazekawa"]),
                        ("Sasaiのみ", lambda b: b["on"]["Sasai"] and not b["on"]["Hazekawa"]),
                        ("Hazekawaのみ", lambda b: not b["on"]["Sasai"] and b["on"]["Hazekawa"]),
                        ("両方不在", lambda b: not b["on"]["Sasai"] and not b["on"]["Hazekawa"])):
        both[label] = agg_bins([b for b in bins if cond(b)])
        both[label + "_no_beleza"] = agg_bins([b for b in bins_nb if cond(b)])

    # 交代前後15分（対象選手が退いた試合）と代替者
    sub_windows = {name: [] for name in TARGETS}
    replacements = {name: [] for name in TARGETS}
    for data in all_data:
        date_bins = {b["minute"]: b for b in bins if b["date"] == data["match"]["date"]}
        for name in TARGETS:
            pid = name2pid[name]
            pl = data["players"].get(pid)
            if not pl:
                continue
            for seg_i, seg in enumerate(pl["segments"]):
                # 試合終了まで出ていた区間は交代ではない（最終フレーム近傍）
                if seg["end_idx"] >= data["n_frames"] - 5:
                    continue
                # 後半も出場する区間（ハーフタイムをまたぐ）は交代ではない
                if seg_i < len(pl["segments"]) - 1:
                    continue
                if seg["end_min"] < 30:  # 前半途中の離脱等は別扱いとして記録のみ
                    pass
                off_min = seg["end_min"]
                before = [b for m, b in date_bins.items()
                          if off_min - 15 <= m < off_min]
                after = [b for m, b in date_bins.items()
                         if off_min <= m < off_min + 15]
                # 代替者: 終了後2分以内に出場開始した選手
                repl = []
                for pid2, pl2 in data["players"].items():
                    if pid2 == pid:
                        continue
                    for s2 in pl2["segments"][:1]:  # 初出場の区間だけ（後半再開を除く）
                        if off_min - 0.5 <= s2["start_min"] <= off_min + 2 and s2["start_min"] > 1:
                            repl.append(id2name.get(pid2, str(pid2)))
                sub_windows[name].append(dict(
                    date=data["match"]["date"], opponent=data["match"]["opponent"],
                    off_minute=round(off_min, 1),
                    score_at_off=[b["score"] for m, b in sorted(date_bins.items())
                                  if m == int(off_min)][:1],
                    replacements=repl,
                    before15=agg_bins(before), after15=agg_bins(after)))
                replacements[name].extend(repl)

    # 代替者の機能（対象不在の分数での受け手等は roster 全体で代替比較）
    out = dict(
        scope=dict(matches=len(all_data), dates=dates_all,
                   beleza_dates=sorted(BELEZA),
                   total_minutes_bins=len(bins),
                   note="1分単位区間の合計。試合時計はアディショナルタイム込み"),
        team_totals=dict(team_total),
        roster=roster,
        targets=targets,
        stratified=stratified,
        both_presence=both,
        substitution_windows=sub_windows,
        replacements_seen={k: dict(collections.Counter(v)) for k, v in replacements.items()},
    )
    (BASE / "sasai-hazekawa-load-analysis.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    for name in TARGETS:
        r = roster[name]
        print(f"\n{name}: {r['minutes']}分 {r['dist_km_per90']}km/90 高速{r['fast_m_per90']}m/90")
        print("  per90:", {k: r["functions_per90"][k] for k in
                           ("receptions", "final_third_receptions", "pass_attempts",
                            "progressive_passes_gain10", "shots", "corner_crosses",
                            "open_crosses") if k in r["functions_per90"]})
        print("  shares%:", {k: round(100 * r["functions"].get(k, 0) / team_total[k], 1)
                             for k in ("receptions", "final_third_receptions", "shots",
                                       "corner_crosses", "progressive_passes_gain10")})
        s = stratified[name]
        print("  on :", s["on"])
        print("  off:", s["off"])
        print("  off_no_beleza:", s["off_no_beleza"])
        for state, v in s["by_score"].items():
            print(f"   {state}: on {v['on'].get('minutes')}分 shots/90={v['on'].get('shots_per90')} xG/90={v['on'].get('xg_per90')} | off {v['off'].get('minutes')}分 shots/90={v['off'].get('shots_per90')} xG/90={v['off'].get('xg_per90')}")
        for band, v in s["by_band"].items():
            print(f"   {band}: on {v['on'].get('minutes')}分 shots/90={v['on'].get('shots_per90')} | off {v['off'].get('minutes')}分 shots/90={v['off'].get('shots_per90')}")
        print("  bands(個人):", targets[name]["bands"])
        print("  sub windows:", [(w["date"], w["off_minute"], w["score_at_off"],
                                  w["replacements"],
                                  w["before15"].get("shots_per90"),
                                  w["after15"].get("shots_per90"))
                                 for w in sub_windows[name]])
    print("\nboth:", {k: (v["minutes"], v.get("shots_per90"), v.get("xg_per90"))
                      for k, v in both.items()})
    print("\nroster by minutes:")
    for name, r in sorted(roster.items(), key=lambda kv: -kv[1]["minutes"]):
        print(f" {name}: {r['minutes']}分 recv/90={r['functions_per90'].get('receptions')} "
              f"prog/90={r['functions_per90'].get('progressive_passes_gain10')} "
              f"shots/90={r['functions_per90'].get('shots')} dist={r['dist_km_per90']}")


if __name__ == "__main__":
    main()

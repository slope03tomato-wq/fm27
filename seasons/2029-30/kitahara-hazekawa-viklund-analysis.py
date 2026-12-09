#!/usr/bin/env python3
"""Kitahara→Hazekawaの少なさと、Viklund左ワイド受領後のクロス状況の検証
（戦術担当ノエル、2026-12-09）。

ユーザー仮説:
  (a) KitaharaからHazekawaへのパスが少なすぎて、ほぼViklundのゴール結果に依存している
  (b) ペースがないため、オープンに左ワイドを取ってもクリーンにクロスできていない

対象: 取得済み .fmlens 9試合、ノジマのみ。既存パーサ build_cross_ledger.py を再利用。
定義は既存分析 kitahara-progressive-pass-analysis.py と同一にそろえる:
  完了パス=種別7かつスローイン(flags bit3)なし。パス試行=種別7/8/10/11、スローイン除外。
  クロス=種別12/13/15/16（コーナーはflags bit6で別集計）。シュート=種別1〜5。
  プログレッシブパス主定義（Wyscout式）: 前進量が自陣ハーフ内30m以上／
    ハーフ跨ぎ15m以上／相手ハーフ内10m以上。
  ゾーン: 5レーン（中央 d<=9.16m、ハーフスペース d<=20.16m、ワイド d>20.16m、lx+が左）
    ×3サード。弾道: ローボール最高点0.6m未満／ミドルボール0.6〜1.8m／ハイボール1.8m超。
  受領後15秒: displayTick 60tick以内（4tick=1秒）、同一ピリオド、喪失で打ち切り。

追加の判定条件（集計前に固定）:
  「Hazekawaが受けられる位置」（主判定）: Kitaharaの完了パスを蹴ったフレームで
    Hazekawaが出場中、Kitaharaとの距離30m以内、前進量（Hazekawaのay−Kitaharaのay）-2m以上、
    Hazekawaの最寄り相手3m以上、Kitahara→Hazekawaの線分の内側（両端から2mを除く）から
    1.5m以内に相手がいない。感度: 距離20m／最寄り相手2m・5m／前進量0m以上・-5m以上。
    右側の対照はShimabukuro→Sasaiで同じ条件。
  「オープンな受領」: 受領フレームで受け手の最寄り相手5m以上（感度3m以上／3m以内）。
  「クリーンなクロス」（主判定）: クロスを蹴ったフレームで蹴り手の最寄り相手3m超。
    感度として5m超も数える。弾道・完了・直後xG（20フレーム／15秒）は別に併記し、
    クリーンの判定には混ぜない。
  「前に出られた」: 受領から次行動（または喪失／15秒）までの間に、受け手のayが
    受領時点の最寄り相手のayを上回った（感度: 2m以上上回った）場合。
  受け手の移動量: 受領フレームから次行動フレーム（なければ喪失／15秒／ピリオド終了）までの
    ayの最大増加と、次行動時点のay・lxの変化。
出力: 同フォルダ kitahara-hazekawa-viklund-analysis.json と標準出力。
"""
import collections, csv, json, math, pathlib, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "data/2029-30/cross-ledger"))
import build_cross_ledger as B  # noqa: E402

PASS_ATTEMPT_TYPES = (7, 8, 10, 11)
CROSS_TYPES = (12, 13, 15, 16)
SHOT_TYPES = (1, 2, 3, 4, 5)
THROW_IN_BIT = 8
CORNER_BIT = 64


def gain(r):
    return r["eay"] - r["ay"]


def is_completed(r):
    return r["type"] == 7 and not (r["flags"] & THROW_IN_BIT)


def is_attempt(r):
    return r["type"] in PASS_ATTEMPT_TYPES and not (r["flags"] & THROW_IN_BIT)


def is_prog(r):
    return gain(r) >= (30 if r["eay"] <= 0 else 15 if r["ay"] < 0 else 10)


def third_of(ay, halfL):
    return "ファイナルサード" if ay > halfL / 3 else "自陣サード" if ay < -halfL / 3 else "ミドルサード"


def pct(n, d):
    return round(100 * n / d, 1) if d else None


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 2) if xs else None


def extract_match(match, id2name):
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
    by_tick = {f["tick"]: i for i, f in enumerate(frames)}
    slot_names = B.player_names() if match["date"] == "2029-10-24" else {}

    def to_nojima(period, x, y):
        lx, ay = B.norm(period, x, y)
        sign = 1 if nojima == "home" else -1
        return sign * lx, sign * ay

    minutes_frames = collections.Counter()
    for f in frames:
        f["_ball"] = to_nojima(f["period"], f["ballX"] / 100, f["ballY"] / 100)
        # pid -> (lx, ay, team) ノジマ基準
        pos = {}
        for p in f["players"]:
            if p[4]:
                minutes_frames[p[1]] += 1
                pos[p[1]] = (*to_nojima(f["period"], p[3], p[5]), p[2])
            if slot_names and p[0] in slot_names and p[1]:
                id2name[p[1]] = slot_names[p[0]]
        f["_pos"] = pos

    rows = []
    for e in events:
        if e["tick"] not in by_tick:
            continue
        f = frames[by_tick[e["tick"]]]
        sign = 1 if e["team"] == "home" else -1
        lx, ay = B.norm(f["period"], e["lat"], e["lon"])
        lx, ay = sign * lx, sign * ay
        if e["traj"]:
            elx, eay = B.norm(f["period"], e["traj"][-1][0], e["traj"][-1][1])
            elx, eay = sign * elx, sign * eay
        else:
            elx, eay = lx, ay
        # ノジマ基準へ（相手イベントは符号反転）
        if e["team"] != nojima:
            lx, ay, elx, eay = -lx, -ay, -elx, -eay
        rows.append(dict(
            date=match["date"], team=e["team"], type=e["eventType"], flags=e["flags"],
            tick=e["tick"], comp=e["completionTick"], disp=f["displayTick"],
            period=f["period"], pid=e["playerId"], rid=e["receiverId"],
            receiver_slot=e["receiverSlot"],
            lx=lx, ay=ay, elx=elx, eay=eay, halfL=halfL,
            frame_idx=by_tick[e["tick"]],
        ))
    rows.sort(key=lambda r: (r["tick"], r["type"]))
    nojima_rows = [r for r in rows if r["team"] == nojima]
    events_by_pid = collections.defaultdict(list)
    for r in nojima_rows:
        events_by_pid[r["pid"]].append(r)
    nojima_shots = [r for r in nojima_rows if r["type"] in SHOT_TYPES]

    def window_end(start_i):
        sf = frames[start_i]
        j, loss_i = start_i, None
        while j + 1 < len(frames) and frames[j + 1]["period"] == sf["period"] \
                and frames[j + 1]["displayTick"] - sf["displayTick"] <= 60:
            j += 1
            if frames[j]["possession"] == opp:
                loss_i = j
                break
        return (loss_i if loss_i is not None else j), loss_i

    def nearest(frame, base, team, exclude_pid=None):
        ds = [(math.hypot(v[0] - base[0], v[1] - base[1]), pid, v)
              for pid, v in frame["_pos"].items()
              if v[2] == team and pid != exclude_pid]
        return min(ds) if ds else (None, None, None)

    # クロス詳細（ノジマ・オープンプレー／コーナー共通）
    for r in nojima_rows:
        if r["type"] not in CROSS_TYPES:
            continue
        i = r["frame_idx"]
        f = frames[i]
        comp_i = by_tick.get(r["comp"], i)
        max_h = max(frames[j]["ballZ"] / 100 for j in range(i, max(i, comp_i) + 1))
        r["cross_height"] = B.height_class(max_h)
        r["cross_max_h"] = round(max_h, 2)
        r["cross_corner"] = bool(r["flags"] & CORNER_BIT)
        r["cross_completed"] = r["receiver_slot"] != 255
        kicker = f["_pos"].get(r["pid"], (r["lx"], r["ay"], nojima))
        r["cross_nearest_opp_m"] = nearest(f, kicker, opp)[0]
        r["cross_box_mates"] = sum(1 for v in f["_pos"].values()
                                   if v[2] == nojima and abs(v[0]) <= 20.16 and v[1] >= halfL - 16.5)
        r["cross_end_in_box"] = abs(r["elx"]) <= 20.16 and r["eay"] >= halfL - 16.5
        j20 = min(i + 20, len(frames) - 1)
        r["cross_xg20"] = max(0.0, frames[j20][nojima]["xg"] - f[nojima]["xg"]) \
            if frames[j20]["period"] == f["period"] else 0.0
        end_i, _ = window_end(i)
        r["cross_xg15"] = max(0.0, frames[end_i][nojima]["xg"] - f[nojima]["xg"])

    # 完了パスへ受領後15秒の結末・受領条件・受け手の移動を付与
    for r in nojima_rows:
        if not is_completed(r):
            continue
        start_i = by_tick.get(r["comp"], r["frame_idx"])
        sf = frames[start_i]
        end_i, loss_i = window_end(start_i)
        ef = frames[end_i]
        r["loss15"] = loss_i is not None
        r["xg15"] = max(0.0, ef[nojima]["xg"] - sf[nojima]["xg"])
        r["shot15"] = any(r["comp"] < s["tick"] <= ef["tick"] for s in nojima_shots)
        r["shot15_shooters"] = [s["pid"] for s in nojima_shots if r["comp"] < s["tick"] <= ef["tick"]]
        recv = sf["_pos"].get(r["rid"])
        base = (recv[0], recv[1]) if recv else (r["elx"], r["eay"])
        r["recv_pos"] = base
        d_opp, opp_pid, opp_pos = nearest(sf, base, opp)
        r["nearest_opp_m"] = d_opp
        r["nearest_opp_pid"] = opp_pid
        r["nearest_opp_ay"] = opp_pos[1] if opp_pos else None
        r["nearest_mate_m"] = nearest(sf, base, nojima, exclude_pid=r["rid"])[0]
        r["nearest_mate_excl_sender_m"] = min(
            (math.hypot(v[0] - base[0], v[1] - base[1])
             for pid, v in sf["_pos"].items()
             if v[2] == nojima and pid not in (r["rid"], r["pid"])), default=None)
        # 受け手の次行動
        nxt = None
        for s in events_by_pid.get(r["rid"], []):
            if s["tick"] <= r["comp"]:
                continue
            if s["tick"] > ef["tick"]:
                break
            if s["type"] in PASS_ATTEMPT_TYPES + CROSS_TYPES + SHOT_TYPES \
                    and not (s["flags"] & THROW_IN_BIT):
                nxt = s
                break
        r["next_event"] = nxt
        if nxt is None:
            r["next_action"] = "喪失（受け手の次行動なし）" if r["loss15"] else "保持継続（15秒以内に次行動なし）"
            move_end_i = end_i
        elif nxt["type"] in CROSS_TYPES:
            r["next_action"] = "クロス"
            move_end_i = nxt["frame_idx"]
        elif nxt["type"] in SHOT_TYPES:
            r["next_action"] = "シュート"
            move_end_i = nxt["frame_idx"]
        else:
            g = gain(nxt)
            r["next_action"] = "前向きパス" if g > 2 else "後ろ向きパス" if g < -2 else "横向きパス"
            move_end_i = nxt["frame_idx"]
        # 受け手の移動（受領→次行動／喪失／15秒）
        ays, lxs = [], []
        for k in range(start_i, move_end_i + 1):
            p = frames[k]["_pos"].get(r["rid"])
            if p:
                lxs.append(p[0]); ays.append(p[1])
        if ays:
            r["move_ay_max_gain"] = round(max(ays) - ays[0], 2)
            r["move_ay_end_change"] = round(ays[-1] - ays[0], 2)
            r["move_lx_end_change"] = round(lxs[-1] - lxs[0], 2)
            r["move_sec"] = round((frames[move_end_i]["displayTick"] - sf["displayTick"]) / 4, 2)
            r["passed_nearest_opp"] = bool(r["nearest_opp_ay"] is not None
                                           and max(ays) > r["nearest_opp_ay"])
            r["passed_nearest_opp_by2"] = bool(r["nearest_opp_ay"] is not None
                                               and max(ays) > r["nearest_opp_ay"] + 2)
        # 蹴った時点の候補受け手の位置（Hazekawa/Sasai可用性判定用に全味方位置を保持）
        kf = frames[r["frame_idx"]]
        r["kick_pos"] = dict(kf["_pos"])
        r["kick_sender_pos"] = kf["_pos"].get(r["pid"], (r["lx"], r["ay"], nojima))

    # ゴール: チームgoalsカウンタの増加フレームと直前のシュート
    goals = []
    prev_g = 0
    for i, f in enumerate(frames):
        g = f[nojima]["goals"]
        if g > prev_g:
            shots_before = [s for s in nojima_shots if s["tick"] <= f["tick"]
                            and s["period"] == f["period"]]
            last = shots_before[-1] if shots_before else None
            goals.append(dict(date=match["date"], tick=f["tick"],
                              scorer_pid=last["pid"] if last else None,
                              shot_tick=last["tick"] if last else None,
                              shot_lx=last["lx"] if last else None,
                              shot_ay=last["ay"] if last else None))
            prev_g = g
    # シュートのxG増分（シュート後20フレーム、帰属は近似）
    for s in nojima_shots:
        i = s["frame_idx"]
        j20 = min(i + 20, len(frames) - 1)
        s["shot_xg20"] = max(0.0, frames[j20][nojima]["xg"] - frames[i][nojima]["xg"]) \
            if frames[j20]["period"] == frames[i]["period"] else 0.0

    stat = {team: dict(frames[-1][team]) for team in ("home", "away")}
    return nojima_rows, stat, minutes_frames, nojima, goals, frames


def availability(r, cand_pid, max_dist=30, min_gain=-2, min_opp=3.0, lane_clear_m=1.5):
    """蹴った時点で候補受け手が受けられる位置にいたか（条件はモジュール冒頭）。"""
    cand = r["kick_pos"].get(cand_pid)
    if not cand:
        return None  # 出場していない
    sx, sy = r["kick_sender_pos"][0], r["kick_sender_pos"][1]
    dist = math.hypot(cand[0] - sx, cand[1] - sy)
    fwd = cand[1] - sy
    opps = [v for v in r["kick_pos"].values() if v[2] != r["kick_sender_pos"][2]]
    nearest_opp = min((math.hypot(v[0] - cand[0], v[1] - cand[1]) for v in opps), default=None)
    # 線分の内側（両端2m除く）への相手の最接近
    vx, vy = cand[0] - sx, cand[1] - sy
    L2 = vx * vx + vy * vy
    lane_min = None
    if L2 > 0:
        L = math.sqrt(L2)
        for v in opps:
            t = ((v[0] - sx) * vx + (v[1] - sy) * vy) / L2
            if 2 / L <= t <= 1 - 2 / L:
                d = abs((v[0] - sx) * vy - (v[1] - sy) * vx) / L
                lane_min = d if lane_min is None else min(lane_min, d)
    ok = (dist <= max_dist and fwd >= min_gain
          and (nearest_opp is None or nearest_opp >= min_opp)
          and (lane_min is None or lane_min >= lane_clear_m))
    return dict(ok=ok, dist=round(dist, 2), fwd=round(fwd, 2),
                cand_lx=round(cand[0], 2), cand_ay=round(cand[1], 2),
                nearest_opp_m=round(nearest_opp, 2) if nearest_opp is not None else None,
                lane_min_m=round(lane_min, 2) if lane_min is not None else None)


def reception_summary(rs, label):
    n = len(rs)
    if not n:
        return dict(label=label, n=0)
    crosses = [r["next_event"] for r in rs if r["next_action"] == "クロス" and r["next_event"]]
    return dict(
        label=label, n=n,
        senders=dict(collections.Counter(r["player"] or "未同定" for r in rs).most_common()),
        end_lane=dict(collections.Counter(B.lane_of(abs(r["elx"])) for r in rs)),
        end_third=dict(collections.Counter(third_of(r["eay"], r["halfL"]) for r in rs)),
        nearest_opp_median_m=med([r["nearest_opp_m"] for r in rs]),
        nearest_opp_ge5_pct=pct(sum(r["nearest_opp_m"] is not None and r["nearest_opp_m"] >= 5 for r in rs), n),
        nearest_opp_le3_pct=pct(sum(r["nearest_opp_m"] is not None and r["nearest_opp_m"] <= 3 for r in rs), n),
        nearest_mate_median_m=med([r["nearest_mate_m"] for r in rs]),
        nearest_mate_excl_sender_median_m=med([r["nearest_mate_excl_sender_m"] for r in rs]),
        next_action=dict(collections.Counter(r["next_action"] for r in rs).most_common()),
        next_back_or_loss_pct=pct(sum(r["next_action"].startswith(("後ろ向き", "喪失")) for r in rs), n),
        next_forward_or_cross_or_shot_pct=pct(
            sum(r["next_action"] in ("前向きパス", "クロス", "シュート") for r in rs), n),
        move_ay_max_gain_median_m=med([r.get("move_ay_max_gain") for r in rs]),
        move_ay_end_change_median_m=med([r.get("move_ay_end_change") for r in rs]),
        move_lx_end_change_median_m=med([r.get("move_lx_end_change") for r in rs]),
        move_sec_median=med([r.get("move_sec") for r in rs]),
        move_ay_max_gain_ge5_pct=pct(sum((r.get("move_ay_max_gain") or -99) >= 5 for r in rs), n),
        passed_nearest_opp_pct=pct(sum(bool(r.get("passed_nearest_opp")) for r in rs), n),
        passed_nearest_opp_by2_pct=pct(sum(bool(r.get("passed_nearest_opp_by2")) for r in rs), n),
        shot15_n=sum(r["shot15"] for r in rs), shot15_pct=pct(sum(r["shot15"] for r in rs), n),
        xg15_sum=round(sum(r["xg15"] for r in rs), 3),
        xg15_per=round(sum(r["xg15"] for r in rs) / n, 4),
        loss15_pct=pct(sum(r["loss15"] for r in rs), n),
        cross_next_n=len(crosses),
        cross_next=cross_summary(crosses, label + " 次行動クロス"),
    )


def cross_summary(cs, label):
    n = len(cs)
    if not n:
        return dict(label=label, n=0)
    return dict(
        label=label, n=n,
        nearest_opp_median_m=med([c.get("cross_nearest_opp_m") for c in cs]),
        clean_gt3_n=sum((c.get("cross_nearest_opp_m") or 0) > 3 for c in cs),
        clean_gt3_pct=pct(sum((c.get("cross_nearest_opp_m") or 0) > 3 for c in cs), n),
        clean_gt5_n=sum((c.get("cross_nearest_opp_m") or 0) > 5 for c in cs),
        clean_gt5_pct=pct(sum((c.get("cross_nearest_opp_m") or 0) > 5 for c in cs), n),
        nearest_opp_le2_pct=pct(sum((c.get("cross_nearest_opp_m") or 99) <= 2 for c in cs), n),
        height=dict(collections.Counter(c["cross_height"] for c in cs)),
        completed_n=sum(c["cross_completed"] for c in cs),
        completed_pct=pct(sum(c["cross_completed"] for c in cs), n),
        end_in_box_pct=pct(sum(c["cross_end_in_box"] for c in cs), n),
        box_mates_median=med([c["cross_box_mates"] for c in cs]),
        box_mates_ge3_pct=pct(sum(c["cross_box_mates"] >= 3 for c in cs), n),
        xg20_sum=round(sum(c["cross_xg20"] for c in cs), 3),
        xg20_per=round(sum(c["cross_xg20"] for c in cs) / n, 4),
        xg15_sum=round(sum(c["cross_xg15"] for c in cs), 3),
        zone=dict(collections.Counter(B.zone_of(c["lx"], c["ay"], c["halfL"]) for c in cs).most_common()),
    )


def main():
    matches = B.collect_matches()
    id2name = {}
    ordered = sorted(matches, key=lambda m: m["date"] != "2029-10-24")
    all_rows, match_stats, all_goals = [], [], []
    minutes_frames = collections.Counter()
    for m in ordered:
        rows, stat, mf, nojima, goals, _frames = extract_match(m, id2name)
        all_rows += rows
        all_goals += goals
        minutes_frames.update(mf)
        match_stats.append(dict(date=m["date"], opponent=m["opponent"], nojima=nojima,
                                home=stat["home"], away=stat["away"]))
        print(m["date"], m["opponent"], "nojima events", len(rows), "goals", len(goals))
    for r in all_rows:
        r["player"] = id2name.get(r["pid"], "")
        r["receiver"] = id2name.get(r["rid"], "")
    name2pid = {}
    for pid, name in id2name.items():
        name2pid.setdefault(name.split()[-1], pid)
    minutes = {id2name.get(pid, str(pid)): round(fr / 240, 1)
               for pid, fr in minutes_frames.items() if pid in id2name}

    completed = [r for r in all_rows if is_completed(r)]
    attempts = [r for r in all_rows if is_attempt(r)]
    crosses_open = [r for r in all_rows if r["type"] in CROSS_TYPES and not r.get("cross_corner")]
    shots = [r for r in all_rows if r["type"] in SHOT_TYPES]

    def sender(name, pool=completed):
        return [r for r in pool if r["player"].endswith(name)]

    def receiver(name, pool=completed):
        return [r for r in pool if r["receiver"].endswith(name)]

    def matrix(rs):
        return dict(n=len(rs),
                    receivers=dict(collections.Counter(r["receiver"] or "未同定" for r in rs).most_common()))

    # ---- 1. Kitahara→Hazekawa ----
    kit = sender("Kitahara")
    kit_prog = [r for r in kit if is_prog(r)]
    kit_left = [r for r in kit if r["lx"] > 9.16]                     # 左ハーフスペース／ワイド発
    kit_left_wide = [r for r in kit if r["lx"] > 20.16]               # 左ワイド発
    kit_mid_final = [r for r in kit if r["ay"] > -r["halfL"] / 3]     # ミドル／ファイナル発
    shim = sender("Shimabukuro")
    shim_prog = [r for r in shim if is_prog(r)]
    haz_recv = receiver("Hazekawa")
    sas_recv = receiver("Sasai")

    pass_section = dict(
        kitahara_all_completed=matrix(kit),
        kitahara_attempts=dict(n=len(sender("Kitahara", attempts)),
                               receivers=dict(collections.Counter(
                                   r["receiver"] or "未同定"
                                   for r in sender("Kitahara", attempts)).most_common())),
        kitahara_progressive=matrix(kit_prog),
        kitahara_left_start=matrix(kit_left),
        kitahara_left_wide_start=matrix(kit_left_wide),
        kitahara_middle_final_start=matrix(kit_mid_final),
        shimabukuro_all_completed=matrix(shim),
        shimabukuro_progressive=matrix(shim_prog),
        shimabukuro_right_start=matrix([r for r in shim if r["lx"] < -9.16]),
        hazekawa_receipts=dict(n=len(haz_recv),
                               senders=dict(collections.Counter(
                                   r["player"] or "未同定" for r in haz_recv).most_common()),
                               end_zone=dict(collections.Counter(
                                   B.zone_of(r["elx"], r["eay"], r["halfL"]) for r in haz_recv).most_common()),
                               summary=reception_summary(haz_recv, "Hazekawa全受領")),
        sasai_receipts=dict(n=len(sas_recv),
                            senders=dict(collections.Counter(
                                r["player"] or "未同定" for r in sas_recv).most_common()),
                            end_zone=dict(collections.Counter(
                                B.zone_of(r["elx"], r["eay"], r["halfL"]) for r in sas_recv).most_common()),
                            summary=reception_summary(sas_recv, "Sasai全受領")),
        hazekawa_from_kitahara=reception_summary(
            [r for r in kit if r["receiver"].endswith("Hazekawa")], "Kitahara→Hazekawa"),
        hazekawa_from_others=reception_summary(
            [r for r in haz_recv if not r["player"].endswith("Kitahara")], "他者→Hazekawa"),
        sasai_from_shimabukuro=reception_summary(
            [r for r in shim if r["receiver"].endswith("Sasai")], "Shimabukuro→Sasai"),
        viklund_from_kitahara=reception_summary(
            [r for r in kit if r["receiver"].endswith("Viklund")], "Kitahara→Viklund"),
        tomoe_from_shimabukuro=reception_summary(
            [r for r in shim if r["receiver"].endswith("Tomoe")], "Shimabukuro→Tomoe"),
    )

    # Hazekawa可用性（Kitaharaの完了パス時点）と右側対照（Shimabukuro→Sasai）
    def availability_section(rs, cand_name, chosen_name):
        cand_pid = name2pid.get(cand_name)
        variants = {
            "主判定 距離30m以内/前進-2m以上/最寄り相手3m以上/コース空き": dict(),
            "感度 距離20m以内": dict(max_dist=20),
            "感度 最寄り相手2m以上": dict(min_opp=2.0),
            "感度 最寄り相手5m以上": dict(min_opp=5.0),
            "感度 前進0m以上": dict(min_gain=0),
            "感度 前進-5m以上": dict(min_gain=-5),
        }
        out = {}
        base_rows = []
        for vname, kw in variants.items():
            avail, not_chosen = [], []
            for r in rs:
                a = availability(r, cand_pid, **kw)
                if a is None:
                    continue
                if vname.startswith("主判定"):
                    base_rows.append((r, a))
                if a["ok"]:
                    avail.append(r)
                    if not r["receiver"].endswith(chosen_name):
                        not_chosen.append(r)
            out[vname] = dict(
                denominator=len(rs),
                available_n=len(avail),
                available_pct=pct(len(avail), len(rs)),
                chosen_when_available_n=len(avail) - len(not_chosen),
                not_chosen_n=len(not_chosen),
                not_chosen_receivers=dict(collections.Counter(
                    r["receiver"] or "未同定" for r in not_chosen).most_common()),
            )
        # 候補の位置分布（全パス時点）
        out["candidate_position_at_kick"] = dict(
            n=len(base_rows),
            dist_median_m=med([a["dist"] for _, a in base_rows]),
            dist_le20_pct=pct(sum(a["dist"] <= 20 for _, a in base_rows), len(base_rows)),
            dist_le30_pct=pct(sum(a["dist"] <= 30 for _, a in base_rows), len(base_rows)),
            fwd_median_m=med([a["fwd"] for _, a in base_rows]),
            fwd_ge0_pct=pct(sum(a["fwd"] >= 0 for _, a in base_rows), len(base_rows)),
            fwd_ge5_pct=pct(sum(a["fwd"] >= 5 for _, a in base_rows), len(base_rows)),
            fwd_ge10_pct=pct(sum(a["fwd"] >= 10 for _, a in base_rows), len(base_rows)),
            fwd_ge15_pct=pct(sum(a["fwd"] >= 15 for _, a in base_rows), len(base_rows)),
            cand_lx_median_m=med([a["cand_lx"] for _, a in base_rows]),
            cand_lane=dict(collections.Counter(
                B.lane_of(abs(a["cand_lx"])) for _, a in base_rows)),
            cand_side_left_pct=pct(sum(a["cand_lx"] > 9.16 for _, a in base_rows), len(base_rows)),
            nearest_opp_median_m=med([a["nearest_opp_m"] for _, a in base_rows]),
            nearest_opp_ge3_pct=pct(sum((a["nearest_opp_m"] or 0) >= 3 for _, a in base_rows), len(base_rows)),
            lane_clear_pct=pct(sum(a["lane_min_m"] is None or a["lane_min_m"] >= 1.5
                                   for _, a in base_rows), len(base_rows)),
        )
        # 選ばれた場合 vs 選ばれなかった場合（主判定で受けられる位置）の候補条件
        main_avail = [(r, a) for r, a in base_rows if a["ok"]]
        for key, sel in (("available_and_chosen", True), ("available_not_chosen", False)):
            sub = [(r, a) for r, a in main_avail
                   if r["receiver"].endswith(chosen_name) == sel]
            out[key] = dict(
                n=len(sub),
                dist_median_m=med([a["dist"] for _, a in sub]),
                fwd_median_m=med([a["fwd"] for _, a in sub]),
                cand_lx_median_m=med([a["cand_lx"] for _, a in sub]),
                nearest_opp_median_m=med([a["nearest_opp_m"] for _, a in sub]),
                receivers=dict(collections.Counter(
                    r["receiver"] or "未同定" for r, _ in sub).most_common()),
                sender_zone=dict(collections.Counter(
                    B.zone_of(r["lx"], r["ay"], r["halfL"]) for r, _ in sub).most_common(6)),
            )
        return out

    avail_section = dict(
        kitahara_to_hazekawa_all=availability_section(kit, "Hazekawa", "Hazekawa"),
        kitahara_to_hazekawa_progressive_only_note="プログレッシブは結果の分類のため可用性は全完了パスで判定",
        shimabukuro_to_sasai_all=availability_section(shim, "Sasai", "Sasai"),
    )
    # Kitaharaが左側（左ハーフスペース/ワイド）で持った完了パスだけの可用性
    avail_section["kitahara_left_start_to_hazekawa"] = availability_section(
        kit_left, "Hazekawa", "Hazekawa")
    avail_section["shimabukuro_right_start_to_sasai"] = availability_section(
        [r for r in shim if r["lx"] < -9.16], "Sasai", "Sasai")

    # ---- 2. Viklund左ワイド受領後 ----
    vik_recv = receiver("Viklund")
    vik_left_wide = [r for r in vik_recv if r["elx"] > 20.16]
    vik_left_wide_kit = [r for r in vik_left_wide if r["player"].endswith("Kitahara")]
    vik_left_wide_other = [r for r in vik_left_wide if not r["player"].endswith("Kitahara")]
    vik_not_left_wide = [r for r in vik_recv if r["elx"] <= 20.16]
    tom_recv = receiver("Tomoe")
    tom_right_wide = [r for r in tom_recv if r["elx"] < -20.16]
    ham_recv = receiver("Hamada")
    ham_left_wide = [r for r in ham_recv if r["elx"] > 20.16]
    ham_right_wide = [r for r in ham_recv if r["elx"] < -20.16]

    def open_split(rs, label):
        return dict(
            all=reception_summary(rs, label),
            open_ge5=reception_summary(
                [r for r in rs if (r["nearest_opp_m"] or 0) >= 5], label + " オープン(最寄り相手5m以上)"),
            mid_3to5=reception_summary(
                [r for r in rs if 3 < (r["nearest_opp_m"] or 0) < 5], label + " 最寄り相手3〜5m"),
            close_le3=reception_summary(
                [r for r in rs if (r["nearest_opp_m"] or 99) <= 3], label + " 最寄り相手3m以内"),
            final_third=reception_summary(
                [r for r in rs if r["eay"] > r["halfL"] / 3], label + " ファイナルサード受領"),
            middle_third=reception_summary(
                [r for r in rs if -r["halfL"] / 3 <= r["eay"] <= r["halfL"] / 3],
                label + " ミドルサード受領"),
        )

    wide_section = dict(
        viklund_left_wide=open_split(vik_left_wide, "Viklund左ワイド受領"),
        viklund_left_wide_from_kitahara=open_split(vik_left_wide_kit, "Viklund左ワイド受領(Kitaharaから)"),
        viklund_left_wide_from_others=reception_summary(vik_left_wide_other, "Viklund左ワイド受領(他者から)"),
        viklund_not_left_wide=reception_summary(vik_not_left_wide, "Viklund左ワイド以外受領"),
        viklund_all_receipts=reception_summary(vik_recv, "Viklund全受領"),
        tomoe_right_wide=open_split(tom_right_wide, "Tomoe右ワイド受領"),
        hamada_all_receipts=reception_summary(ham_recv, "Hamada全受領"),
        hamada_left_wide=reception_summary(ham_left_wide, "Hamada左ワイド受領"),
        hamada_right_wide=reception_summary(ham_right_wide, "Hamada右ワイド受領"),
    )

    # 各選手のオープンプレークロス全体（台帳と同母数）
    cross_section = {}
    for name in ("Viklund", "Tomoe", "Hamada", "Kitahara", "Sasai", "Hazekawa"):
        cs = [c for c in crosses_open if c["player"].endswith(name)]
        cross_section[name] = cross_summary(cs, name + " オープンプレークロス")
        cross_section[name + "_left_wide"] = cross_summary(
            [c for c in cs if c["lx"] > 20.16], name + " 左ワイドからのクロス")
        cross_section[name + "_right_wide"] = cross_summary(
            [c for c in cs if c["lx"] < -20.16], name + " 右ワイドからのクロス")
    cross_section["team_open"] = cross_summary(crosses_open, "チーム オープンプレークロス")

    # Viklundのクロスの直前経路: 15秒以内に受けた完了パス（間に他選手のイベントなし）
    def cross_route(cs):
        routes = []
        for c in cs:
            prior = [r for r in completed
                     if r["date"] == c["date"] and r["period"] == c["period"]
                     and r["receiver"].endswith("Viklund")
                     and r["comp"] < c["tick"]
                     and c["disp"] - r["disp"] <= 60]
            last = max(prior, key=lambda r: r["comp"]) if prior else None
            if last is None:
                routes.append(("15秒以内の受領なし", c))
            else:
                between = [r for r in all_rows
                           if r["date"] == c["date"] and last["comp"] < r["tick"] < c["tick"]
                           and not r["player"].endswith("Viklund")
                           and r["type"] in PASS_ATTEMPT_TYPES + CROSS_TYPES + SHOT_TYPES]
                routes.append(("間に他選手の関与あり" if between else
                               f"{last['player']}から受領", c))
        return dict(collections.Counter(k for k, _ in routes).most_common())

    vik_crosses = [c for c in crosses_open if c["player"].endswith("Viklund")]
    cross_section["viklund_cross_route"] = cross_route(vik_crosses)

    # ---- 3. ゴール／シュート依存 ----
    for g in all_goals:
        g["scorer"] = id2name.get(g["scorer_pid"], "")
    shot_by_player = {}
    for name in sorted(set(s["player"] for s in shots if s["player"])):
        ss = [s for s in shots if s["player"] == name]
        shot_by_player[name] = dict(
            shots=len(ss), xg20_sum=round(sum(s["shot_xg20"] for s in ss), 3),
            goals=sum(1 for g in all_goals if g["scorer"] == name),
            shot_zone=dict(collections.Counter(
                B.zone_of(s["lx"], s["ay"], s["halfL"]) for s in ss).most_common()))
    team_goals_fm = sum(ms[ms["nojima"]]["goals"] for ms in match_stats)
    team_xg_fm = round(sum(ms[ms["nojima"]]["xg"] for ms in match_stats), 3)
    team_shots_fm = sum(ms[ms["nojima"]]["shots"] for ms in match_stats)

    # ファイナルサード左ワイド／右ワイド到達（完了パス）からの結末
    ft_left_wide = [r for r in completed if r["elx"] > 20.16 and r["eay"] > r["halfL"] / 3]
    ft_right_wide = [r for r in completed if r["elx"] < -20.16 and r["eay"] > r["halfL"] / 3]

    def arrival_section(rs, label):
        shooters = collections.Counter()
        for r in rs:
            for pid in r["shot15_shooters"]:
                shooters[id2name.get(pid, "未同定")] += 1
        return dict(
            summary=reception_summary(rs, label),
            receivers=dict(collections.Counter(r["receiver"] or "未同定" for r in rs).most_common()),
            shot15_shooters=dict(shooters.most_common()),
            by_receiver={name: reception_summary(
                [r for r in rs if (r["receiver"] or "未同定") == name], name)
                for name in sorted(set(r["receiver"] or "未同定" for r in rs))},
        )

    # Kitaharaプログレッシブ→15秒シュートのシューター
    kit_prog_shooters = collections.Counter()
    for r in kit_prog:
        for pid in r["shot15_shooters"]:
            kit_prog_shooters[id2name.get(pid, "未同定")] += 1

    goal_section = dict(
        team=dict(goals_fm=team_goals_fm, goals_detected=len(all_goals),
                  xg_fm=team_xg_fm, shots_fm=team_shots_fm, shot_events=len(shots)),
        goals=all_goals,
        shot_by_player=shot_by_player,
        final_third_left_wide_arrival=arrival_section(ft_left_wide, "ファイナルサード左ワイド到達"),
        final_third_right_wide_arrival=arrival_section(ft_right_wide, "ファイナルサード右ワイド到達"),
        kitahara_progressive_shot15_shooters=dict(kit_prog_shooters.most_common()),
        viklund_shots_from_left_wide_receipt15=sum(
            1 for r in vik_left_wide for pid in r["shot15_shooters"]
            if id2name.get(pid, "").endswith("Viklund")),
    )


    # ---- 追加: ペア別のパス性質／プログレッシブ時に候補がどこにいたか ----
    def pair_profile(rs, label):
        return dict(label=label, n=len(rs),
                    progressive_n=sum(is_prog(r) for r in rs),
                    progressive_pct=pct(sum(is_prog(r) for r in rs), len(rs)),
                    gain_median_m=med([gain(r) for r in rs]),
                    dist_median_m=med([math.hypot(r["elx"] - r["lx"], r["eay"] - r["ay"]) for r in rs]),
                    start_zone=dict(collections.Counter(
                        B.zone_of(r["lx"], r["ay"], r["halfL"]) for r in rs).most_common(5)),
                    end_zone=dict(collections.Counter(
                        B.zone_of(r["elx"], r["eay"], r["halfL"]) for r in rs).most_common(6)),
                    end_third=dict(collections.Counter(
                        third_of(r["eay"], r["halfL"]) for r in rs)))
    pair_section = {
        "kitahara_hazekawa": pair_profile([r for r in kit if r["receiver"].endswith("Hazekawa")], "Kitahara→Hazekawa"),
        "kitahara_viklund": pair_profile([r for r in kit if r["receiver"].endswith("Viklund")], "Kitahara→Viklund"),
        "shimabukuro_sasai": pair_profile([r for r in shim if r["receiver"].endswith("Sasai")], "Shimabukuro→Sasai"),
        "shimabukuro_tomoe": pair_profile([r for r in shim if r["receiver"].endswith("Tomoe")], "Shimabukuro→Tomoe"),
        "viklund_hazekawa": pair_profile(
            [r for r in completed if r["player"].endswith("Viklund") and r["receiver"].endswith("Hazekawa")],
            "Viklund→Hazekawa"),
        "tomoe_sasai": pair_profile(
            [r for r in completed if r["player"].endswith("Tomoe") and r["receiver"].endswith("Sasai")],
            "Tomoe→Sasai"),
    }

    def candidate_at(rs, cand_name):
        pid = name2pid.get(cand_name)
        rows = [(r, availability(r, pid)) for r in rs]
        rows = [(r, a) for r, a in rows if a]
        return dict(n=len(rs), candidate_on_pitch_n=len(rows),
                    available_main_n=sum(a["ok"] for _, a in rows),
                    available_main_pct=pct(sum(a["ok"] for _, a in rows), len(rows)),
                    dist_median_m=med([a["dist"] for _, a in rows]),
                    fwd_median_m=med([a["fwd"] for _, a in rows]),
                    fwd_ge10_pct=pct(sum(a["fwd"] >= 10 for _, a in rows), len(rows)),
                    cand_lx_median_m=med([a["cand_lx"] for _, a in rows]),
                    nearest_opp_median_m=med([a["nearest_opp_m"] for _, a in rows]),
                    nearest_opp_ge3_pct=pct(sum((a["nearest_opp_m"] or 0) >= 3 for _, a in rows), len(rows)),
                    lane_clear_pct=pct(sum(a["lane_min_m"] is None or a["lane_min_m"] >= 1.5
                                           for _, a in rows), len(rows)))
    bypass_section = dict(
        kitahara_progressive_to_viklund_hazekawa_position=candidate_at(
            [r for r in kit_prog if r["receiver"].endswith("Viklund")], "Hazekawa"),
        kitahara_all_to_viklund_hazekawa_position=candidate_at(
            [r for r in kit if r["receiver"].endswith("Viklund")], "Hazekawa"),
        shimabukuro_progressive_to_tomoe_sasai_position=candidate_at(
            [r for r in shim_prog if r["receiver"].endswith("Tomoe")], "Sasai"),
        shimabukuro_all_to_tomoe_sasai_position=candidate_at(
            [r for r in shim if r["receiver"].endswith("Tomoe")], "Sasai"),
    )

    # クロスのクリーン度別・弾道別の結末
    def cross_strata(cs, label):
        return dict(
            label=label, n=len(cs),
            clean_gt3=cross_summary([c for c in cs if (c.get("cross_nearest_opp_m") or 0) > 3], label + " 最寄り相手3m超"),
            close_le3=cross_summary([c for c in cs if (c.get("cross_nearest_opp_m") or 99) <= 3], label + " 最寄り相手3m以内"),
            by_height={h: cross_summary([c for c in cs if c["cross_height"] == h], label + " " + h)
                       for h in ("ローボール", "ミドルボール", "ハイボール")},
        )
    cross_strata_section = dict(
        viklund_left_wide=cross_strata([c for c in vik_crosses if c["lx"] > 20.16], "Viklund左ワイドクロス"),
        tomoe_right_wide=cross_strata(
            [c for c in crosses_open if c["player"].endswith("Tomoe") and c["lx"] < -20.16], "Tomoe右ワイドクロス"),
        team=cross_strata(crosses_open, "チーム"),
    )

    # ゴールの直前15秒のイベント（経路の確認）
    goal_routes = []
    for g in all_goals:
        shot = next((s for s in shots if s["date"] == g["date"]
                     and s["tick"] == g["shot_tick"]), None)
        prior = [r for r in all_rows if shot and r["date"] == g["date"]
                 and r["period"] == shot["period"]
                 and 0 <= shot["disp"] - r["disp"] <= 60
                 and r["tick"] < g["shot_tick"]
                 and r["type"] in PASS_ATTEMPT_TYPES + CROSS_TYPES]
        prior = sorted(prior, key=lambda r: r["tick"])[-6:]
        goal_routes.append(dict(date=g["date"], scorer=g["scorer"],
                                prior_events=[dict(player=r["player"], receiver=r["receiver"],
                                                   type=r["type"],
                                                   zone=B.zone_of(r["lx"], r["ay"], r["halfL"]),
                                                   end_zone=B.zone_of(r["elx"], r["eay"], r["halfL"]))
                                              for r in prior]))

    # ---- 能力値CSV（ノジマのみ。相手SBの能力値は手元にない） ----
    attr_path = pathlib.Path.home() / "workspace/user/files/player_attributes_fp_0_t3wh.csv"
    attributes = {}
    if attr_path.exists():
        with attr_path.open(encoding="utf-8-sig") as fh:
            for row in csv.DictReader(fh):
                attributes[row["選手名"]] = {k: row[k] for k in
                    ("年齢", "ポジション", "利き足", "加速力", "スピード", "クロス",
                     "ドリブル", "テクニック", "ファーストタッチ", "パス", "決定力",
                     "オフザボール", "運動量", "スタミナ", "強靭さ") if k in row}

    out = dict(
        scope=dict(matches=len(match_stats),
                   dates=[ms["date"] for ms in match_stats],
                   opponents=[ms["opponent"] for ms in match_stats],
                   nojima_completed_passes=len(completed),
                   nojima_pass_attempts=len(attempts),
                   nojima_open_crosses=len(crosses_open),
                   minutes=minutes),
        pass_matrix=pass_section,
        availability=avail_section,
        wide_reception=wide_section,
        crosses=cross_section,
        goals=goal_section,
        pair_profile=pair_section,
        bypass=bypass_section,
        cross_strata=cross_strata_section,
        goal_routes=goal_routes,
        attributes_nojima_only=attributes,
    )
    (BASE / "kitahara-hazekawa-viklund-analysis.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()

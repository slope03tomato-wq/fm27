#!/usr/bin/env python3
"""T-06 angle再検証（2026-12-10）: 受け手の身体の向きを加えた再集計。元分析（2026-12-09）の複製に、angle保持パーサーと facing_deg（候補受け手の向き）を追加したもの。

集計前に固定した判定条件（結果で後付けしない）:
  対象の決定点: 出し手（左=Kitahara／右=Shimabukuro）のパス試行
    （イベント種別7/8/10/11、スローイン flags bit3 除外）。クロス・シュート・
    ドリブル継続は決定点に含めない（母数の外として明記する）。
    感度として完了パス（種別7）のみの母数も併記し、直前分析と接続する。
  候補受け手: 左はHazekawa（内側）とViklund（外側寄り）、右はSasai（内側）とTomoe（外側）。
  「幾何的に受けられる位置」（直前分析の主判定と同一）:
    候補が出場中、出し手との距離30m以内、前方距離（候補の縦位置−出し手の縦位置）−2m以上、
    候補の最寄り相手3m以上、出し手→候補の線分の内側（両端2m除く）から1.5m以内に相手がいない。
  「H-1第1段の座標条件を満たす位置」（本分析の主判定、安全条件の連言の座標代理）:
    上記に加え、すべて満たすこと。
    (1) 距離15m未満（ショートパス。サッカー言語の距離区分）
    (2) 前方距離5m以上（横・戻しの受け渡しではなく前へ出すパスになる高さ）
    (3) パスコースが空いている（線分内側1.5m以内に相手なし）
    (4) 候補の最寄り相手3m以上（前を向いて受ける余地の代理。向き自体は座標では判定保留）
    (5) 孤立していない: 出し手と候補を除く最寄り味方が15m以内
        （候補が中央レーンの場合は12m以内。中央喪失回避の禁止条件への代理）
    (6) 受けた後の選択肢が見える代理: 候補から20m以内に、候補より2m以上後ろではなく、
        候補からのコース（線分内側1.5m以内に相手なし）が空いた味方がいる
    受け手の身体の向き、相手の寄せの方向、利き足は座標で判定できないため判定保留とし、
    「座標条件を満たす」と「安全条件をすべて満たす」を同一視しない。
  実際の選択の段の代理分類（ビルドアップ＝出し手が自陣／ミドルサード）:
    第1段の形: 前進量5m以上かつ距離15m未満のパス
    第2段の形: 前進量5m未満（横・戻し・小さい前進）のパス
    長い前進: 前進量5m以上かつ距離15m以上（H-1第3〜5段のいずれかは
      受け手の動きなしでは判定保留とする）
    崩し（出し手がファイナルサード）ではH-1の段分類を使わず、実際の受け手と
    到達ゾーンで記録する。
  ゾーン: 5レーン（中央は中央線から9.16m以内、ハーフスペースは20.16m以内、
    ワイドは20.16m超、左が正）×3サード。時刻は90分表記（displayTick 4tick=1秒）。
  結果分岐: 実際のパスについて、完了／未完了、前進量、到達ゾーン、
    受領後15秒以内のシュート有無とxG増分、15秒以内の喪失（保持が相手へ移る）。
出力: 同フォルダ available-but-not-chosen-analysis.json と標準出力の要約。
"""
import collections, json, math, pathlib, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent / "data/2029-30/angle-ledger"))
import build_cross_ledger as B  # noqa: E402

PASS_ATTEMPT_TYPES = (7, 8, 10, 11)
CROSS_TYPES = (12, 13, 15, 16)
SHOT_TYPES = (1, 2, 3, 4, 5)
THROW_IN_BIT = 8


def pct(n, d):
    return round(100 * n / d, 1) if d else None


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 2) if xs else None


def third_of(ay, halfL):
    return "ファイナルサード" if ay > halfL / 3 else "自陣サード" if ay < -halfL / 3 else "ミドルサード"


def lane_min_to(pos, a, b, opp_team):
    """線分a->bの内側（両端2m除く）への相手の最接近距離。相手がいなければNone。"""
    vx, vy = b[0] - a[0], b[1] - a[1]
    L2 = vx * vx + vy * vy
    if L2 == 0:
        return None
    L = math.sqrt(L2)
    best = None
    for v in pos.values():
        if v[2] != opp_team:
            continue
        t = ((v[0] - a[0]) * vx + (v[1] - a[1]) * vy) / L2
        if 2 / L <= t <= 1 - 2 / L:
            d = abs((v[0] - a[0]) * vy - (v[1] - a[1]) * vx) / L
            best = d if best is None else min(best, d)
    return best


def candidate_eval(pos, sender_pid, cand_pid, nojima, opp, halfL):
    """候補受け手の状態。候補が出場していなければNone。"""
    cand = pos.get(cand_pid)
    sender = pos.get(sender_pid)
    if not cand or not sender:
        return None
    dist = math.hypot(cand[0] - sender[0], cand[1] - sender[1])
    fwd = cand[1] - sender[1]
    opps = [v for v in pos.values() if v[2] == opp]
    nearest_opp = min((math.hypot(v[0] - cand[0], v[1] - cand[1]) for v in opps), default=None)
    lane = lane_min_to(pos, sender, cand, opp)
    mates = {pid: v for pid, v in pos.items()
             if v[2] == nojima and pid not in (sender_pid, cand_pid)}
    support = min((math.hypot(v[0] - cand[0], v[1] - cand[1]) for v in mates.values()),
                  default=None)
    next_opts = []
    for pid, v in mates.items():
        d = math.hypot(v[0] - cand[0], v[1] - cand[1])
        if d <= 20 and v[1] >= cand[1] - 2:
            lm = lane_min_to(pos, cand, v, opp)
            if lm is None or lm >= 1.5:
                next_opts.append((d, pid, v))
    next_opts.sort()
    central = abs(cand[0]) <= 9.16
    support_limit = 12 if central else 15
    fails = []
    if dist >= 15:
        fails.append("距離15m以上（ショートパスでない）")
    if fwd < 5:
        fails.append("前方距離5m未満（前へ出す高さでない）")
    if lane is not None and lane < 1.5:
        fails.append("パスコースに相手が近い")
    if nearest_opp is not None and nearest_opp < 3:
        fails.append("最寄り相手3m未満")
    if support is None or support > support_limit:
        fails.append("周囲の味方が遠い（孤立）")
    if not next_opts:
        fails.append("受けた後の選択肢の代理が見えない")
    geometric = (dist <= 30 and fwd >= -2
                 and (nearest_opp is None or nearest_opp >= 3)
                 and (lane is None or lane >= 1.5))
    return dict(
        dist=round(dist, 2), fwd=round(fwd, 2),
        cand_lx=round(cand[0], 2), cand_ay=round(cand[1], 2),
        cand_zone=B.zone_of(cand[0], cand[1], halfL),
        nearest_opp_m=round(nearest_opp, 2) if nearest_opp is not None else None,
        lane_min_m=round(lane, 2) if lane is not None else None,
        support_m=round(support, 2) if support is not None else None,
        next_option_n=len(next_opts),
        facing_deg=cand[3] if len(cand) > 3 else None,
        geometric_ok=geometric,
        stage1_coord_ok=not fails,
        fail_reasons=fails,
    )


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

    def facing_deg(period, ang):
        """身体の向き angle（ファイル座標: 0度=+y・時計回り）を、
        ノジマ攻撃方向（+ay）から測った角度へ変換する。0=真っ直ぐ前、180=真後ろ。
        変換は B.norm と同じ線形変換（-s*x, s*y）とチーム符号の合成。"""
        if ang is None or ang >= 361:
            return None
        s = B.ORIENT.get(period, -1 if period == 1 else 1)
        vy = s * math.cos(math.radians(ang))
        if nojima != "home":
            vy = -vy
        return round(math.degrees(math.acos(max(-1.0, min(1.0, vy)))), 1)

    for f in frames:
        pos = {}
        for p in f["players"]:
            if p[4]:
                pos[p[1]] = (*to_nojima(f["period"], p[3], p[5]), p[2],
                             facing_deg(f["period"], p[6] if len(p) > 6 else 361))
            if slot_names and p[0] in slot_names and p[1]:
                id2name[p[1]] = slot_names[p[0]]
        f["_pos"] = pos

    rows = []
    for e in events:
        if e["tick"] not in by_tick or e["team"] != nojima:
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
        rows.append(dict(
            date=match["date"], opponent=match["opponent"], type=e["eventType"],
            flags=e["flags"], tick=e["tick"], comp=e["completionTick"],
            disp=f["displayTick"], period=f["period"], pid=e["playerId"],
            rid=e["receiverId"], lx=lx, ay=ay, elx=elx, eay=eay, halfL=halfL,
            frame_idx=by_tick[e["tick"]],
        ))
    rows.sort(key=lambda r: r["tick"])
    shots = [r for r in rows if r["type"] in SHOT_TYPES]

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

    for r in rows:
        if r["type"] not in PASS_ATTEMPT_TYPES or (r["flags"] & THROW_IN_BIT):
            continue
        i = r["frame_idx"]
        f = frames[i]
        r["kick_pos"] = dict(f["_pos"])
        r["completed"] = r["type"] == 7
        r["gain"] = round(r["eay"] - r["ay"], 2)
        r["pass_dist"] = round(math.hypot(r["elx"] - r["lx"], r["eay"] - r["ay"]), 2)
        r["start_zone"] = B.zone_of(r["lx"], r["ay"], halfL)
        r["end_zone"] = B.zone_of(r["elx"], r["eay"], halfL)
        r["third"] = third_of(r["ay"], halfL)
        r["minute"] = round(r["disp"] / 240, 1)
        # レストディフェンスの代理: ボールより自陣ゴール側の味方人数と相手人数
        r["mates_behind"] = sum(1 for v in f["_pos"].values()
                                if v[2] == nojima and v[1] < r["ay"])
        r["opps_behind"] = sum(1 for v in f["_pos"].values()
                               if v[2] == opp and v[1] < r["ay"])
        # 結果分岐（受領後／蹴った後15秒）
        start_i = by_tick.get(r["comp"], i) if r["completed"] else i
        sf = frames[start_i]
        end_i, loss_i = window_end(start_i)
        ef = frames[end_i]
        r["loss15"] = loss_i is not None
        r["xg15"] = round(max(0.0, ef[nojima]["xg"] - sf[nojima]["xg"]), 4)
        r["shot15"] = any(r["tick"] < s["tick"] <= ef["tick"] for s in shots)
    return rows, nojima, opp


def stage_like(r):
    if r["third"] == "ファイナルサード":
        return "崩し（H-1の段分類は使わない）"
    if r["gain"] >= 5 and r["pass_dist"] < 15:
        return "第1段の形（前進5m以上・ショートパス）"
    if r["gain"] >= 5:
        return "長い前進（第3〜5段のいずれか、判定保留）"
    return "第2段の形（横・戻し・小さい前進）"


def scene(r, cand_name, ev, other_name=None, other_ev=None):
    return dict(
        date=r["date"], opponent=r["opponent"], minute=r["minute"],
        sender=r["player"], sender_zone=r["start_zone"],
        candidate=cand_name, candidate_zone=ev["cand_zone"],
        candidate_fwd_m=ev["fwd"], candidate_dist_m=ev["dist"],
        candidate_nearest_opp_m=ev["nearest_opp_m"],
        candidate_support_m=ev["support_m"],
        candidate_next_options=ev["next_option_n"],
        candidate_fail_reasons=ev["fail_reasons"],
        other_candidate=other_name,
        other_stage1_coord_ok=(other_ev["stage1_coord_ok"] if other_ev else None),
        other_fwd_m=(other_ev["fwd"] if other_ev else None),
        actual_receiver=r["receiver"] or "未同定／未完了",
        actual_end_zone=r["end_zone"], actual_gain_m=r["gain"],
        actual_dist_m=r["pass_dist"], actual_stage_like=stage_like(r),
        actual_completed=r["completed"], shot15=r["shot15"],
        xg15=r["xg15"], loss15=r["loss15"],
        mates_behind=r["mates_behind"], opps_behind=r["opps_behind"],
    )


def summarize_pair(rows, sender_name, cand_name, other_name, name2pid, nojima_of):
    """出し手のパス試行について、候補が受けられたのに選ばれなかった場面を分ける。"""
    cand_pid = name2pid[cand_name]
    other_pid = name2pid[other_name]
    recs = []
    for r in rows:
        if not r["player"].endswith(sender_name):
            continue
        nojima, opp = nojima_of[r["date"]]
        ev = candidate_eval(r["kick_pos"], r["pid"], cand_pid, nojima, opp, r["halfL"])
        if ev is None:
            continue  # 候補が出場していない決定点は母数に入れない
        oev = candidate_eval(r["kick_pos"], r["pid"], other_pid, nojima, opp, r["halfL"])
        chosen = r["receiver"].endswith(cand_name)
        recs.append(dict(r=r, ev=ev, oev=oev, chosen=chosen))

    def block(sub, label):
        n = len(sub)
        return dict(
            label=label, n=n,
            actual_receivers=dict(collections.Counter(
                x["r"]["receiver"] or "未同定／未完了" for x in sub).most_common()),
            actual_end_zones=dict(collections.Counter(
                x["r"]["end_zone"] for x in sub).most_common(6)),
            actual_stage_like=dict(collections.Counter(
                stage_like(x["r"]) for x in sub).most_common()),
            actual_gain_median_m=med([x["r"]["gain"] for x in sub]),
            completed_n=sum(x["r"]["completed"] for x in sub),
            completed_pct=pct(sum(x["r"]["completed"] for x in sub), n),
            shot15_n=sum(x["r"]["shot15"] for x in sub),
            shot15_pct=pct(sum(x["r"]["shot15"] for x in sub), n),
            xg15_sum=round(sum(x["r"]["xg15"] for x in sub), 3),
            xg15_per=round(sum(x["r"]["xg15"] for x in sub) / n, 4) if n else None,
            loss15_n=sum(x["r"]["loss15"] for x in sub),
            loss15_pct=pct(sum(x["r"]["loss15"] for x in sub), n),
            candidate_fwd_median_m=med([x["ev"]["fwd"] for x in sub]),
            candidate_dist_median_m=med([x["ev"]["dist"] for x in sub]),
            candidate_nearest_opp_median_m=med([x["ev"]["nearest_opp_m"] for x in sub]),
            candidate_zones=dict(collections.Counter(
                x["ev"]["cand_zone"] for x in sub).most_common(6)),
            sender_thirds=dict(collections.Counter(
                x["r"]["third"] for x in sub).most_common()),
            rest_defense_below_n=sum(x["r"]["mates_behind"] < x["r"]["opps_behind"] for x in sub),
        )

    geo = [x for x in recs if x["ev"]["geometric_ok"]]
    geo_not = [x for x in geo if not x["chosen"]]
    s1 = [x for x in recs if x["ev"]["stage1_coord_ok"]]
    s1_not = [x for x in s1 if not x["chosen"]]
    s1_not_buildup = [x for x in s1_not if x["r"]["third"] != "ファイナルサード"]
    # 選ばれなかった場面のうち、実際の選択が同段（第1段の形）だったもの／下位だったもの
    s1_not_same = [x for x in s1_not_buildup if stage_like(x["r"]).startswith("第1段")]
    s1_not_lower = [x for x in s1_not_buildup if not stage_like(x["r"]).startswith("第1段")]
    both_s1_not = [x for x in s1_not if x["oev"] and x["oev"]["stage1_coord_ok"]
                   and x["r"]["receiver"].endswith(other_name)]
    geo_not_fail = collections.Counter()
    for x in geo_not:
        for fr in x["ev"]["fail_reasons"]:
            geo_not_fail[fr] += 1
    # 幾何的に受けられたが第1段の座標条件を満たさなかった場面（選ばないのが正しかった側）
    geo_not_not_s1 = [x for x in geo_not if not x["ev"]["stage1_coord_ok"]]

    out = dict(
        sender=sender_name, candidate=cand_name, other_candidate=other_name,
        denominator_pass_attempts_candidate_on_pitch=len(recs),
        denominator_completed_candidate_on_pitch=sum(x["r"]["completed"] for x in recs),
        chosen_n=sum(x["chosen"] for x in recs),
        geometric=block(geo, "幾何的に受けられる位置だった"),
        geometric_not_chosen=block(geo_not, "幾何的に受けられる位置だったのに選ばれなかった"),
        geometric_not_chosen_not_stage1=block(
            geo_not_not_s1, "うち第1段の座標条件を満たさなかった（選ばない側）"),
        geometric_not_chosen_fail_reasons=dict(geo_not_fail.most_common()),
        stage1_coord=block(s1, "H-1第1段の座標条件を満たしていた"),
        stage1_coord_chosen=block([x for x in s1 if x["chosen"]],
                                  "第1段の座標条件を満たし、選ばれた"),
        stage1_coord_not_chosen=block(s1_not, "第1段の座標条件を満たしたのに選ばれなかった"),
        stage1_coord_not_chosen_buildup=block(
            s1_not_buildup, "うちビルドアップ（自陣／ミドルサード発）"),
        stage1_coord_not_chosen_final=block(
            [x for x in s1_not if x["r"]["third"] == "ファイナルサード"],
            "うち崩し（ファイナルサード発）"),
        stage1_not_chosen_actual_same_stage=block(
            s1_not_same, "ビルドアップで実際の選択も第1段の形だった"),
        stage1_not_chosen_actual_lower=block(
            s1_not_lower, "ビルドアップで実際の選択が第2段の形／長い前進だった"),
        both_stage1_other_chosen=block(
            both_s1_not, "候補ともう一方の両方が第1段の座標条件を満たし、もう一方が選ばれた"),
        candidate_position_all=dict(
            n=len(recs),
            fwd_median_m=med([x["ev"]["fwd"] for x in recs]),
            fwd_ge5_pct=pct(sum(x["ev"]["fwd"] >= 5 for x in recs), len(recs)),
            fwd_ge10_pct=pct(sum(x["ev"]["fwd"] >= 10 for x in recs), len(recs)),
            dist_median_m=med([x["ev"]["dist"] for x in recs]),
            nearest_opp_median_m=med([x["ev"]["nearest_opp_m"] for x in recs]),
        ),
        # 第1段座標条件の各項目を満たした割合（母数は候補出場時の全決定点）。
        # どの項目が連言の律速かを見る。項目同士で相殺しない。
        stage1_component_pass=dict(
            denominator=len(recs),
            dist_lt15_n=sum(x["ev"]["dist"] < 15 for x in recs),
            fwd_ge5_n=sum(x["ev"]["fwd"] >= 5 for x in recs),
            lane_clear_n=sum(x["ev"]["lane_min_m"] is None or x["ev"]["lane_min_m"] >= 1.5
                             for x in recs),
            nearest_opp_ge3_n=sum(x["ev"]["nearest_opp_m"] is None
                                  or x["ev"]["nearest_opp_m"] >= 3 for x in recs),
            support_ok_n=sum(not [f for f in x["ev"]["fail_reasons"] if "孤立" in f]
                             for x in recs),
            next_option_ok_n=sum(x["ev"]["next_option_n"] > 0 for x in recs),
            all_n=len(s1),
        ),
        # 下位選択の内訳（長い前進と第2段の形は現象が違うので分ける）
        stage1_not_chosen_lower_long=block(
            [x for x in s1_not_lower if stage_like(x["r"]).startswith("長い前進")],
            "ビルドアップで実際の選択が長い前進だった"),
        stage1_not_chosen_lower_recycle=block(
            [x for x in s1_not_lower if stage_like(x["r"]).startswith("第2段")],
            "ビルドアップで実際の選択が第2段の形（横・戻し）だった"),
    )
    def facing_block(sub):
        vals = [x["ev"]["facing_deg"] for x in sub if x["ev"].get("facing_deg") is not None]
        cls = collections.Counter(
            "前向き(45度以内)" if v <= 45 else "横向き(45-135度)" if v <= 135 else "後ろ向き(135度超)"
            for v in vals)
        return dict(n=len(sub), n_with_angle=len(vals),
                    median_deg=med(vals), classes=dict(cls))
    out["facing"] = dict(
        stage1_chosen=facing_block([x for x in s1 if x["chosen"]]),
        stage1_not_chosen=facing_block(s1_not),
        stage1_not_chosen_buildup=facing_block(s1_not_buildup),
        stage1_not_chosen_lower=facing_block(s1_not_lower),
        all_decisions=facing_block(recs),
    )
    # 代表場面（条件の余裕が大きい順に機械的に選ぶ。結果の良し悪しでは選ばない）
    def margin(x):
        return (x["ev"]["fwd"] + (x["ev"]["nearest_opp_m"] or 0)
                - x["ev"]["dist"] / 3)
    out["examples"] = dict(
        stage1_not_chosen_lower=[
            scene(x["r"], cand_name, x["ev"], other_name, x["oev"])
            for x in sorted(s1_not_lower, key=margin, reverse=True)[:4]],
        stage1_not_chosen_same=[
            scene(x["r"], cand_name, x["ev"], other_name, x["oev"])
            for x in sorted(s1_not_same, key=margin, reverse=True)[:3]],
        geometric_not_stage1_actual_forward=[
            scene(x["r"], cand_name, x["ev"], other_name, x["oev"])
            for x in sorted([y for y in geo_not_not_s1 if y["r"]["gain"] >= 5],
                            key=lambda y: y["r"]["gain"], reverse=True)[:4]],
        stage1_chosen=[
            scene(x["r"], cand_name, x["ev"], other_name, x["oev"])
            for x in sorted([y for y in s1 if y["chosen"]], key=margin, reverse=True)[:3]],
        stage1_not_chosen_final=[
            scene(x["r"], cand_name, x["ev"], other_name, x["oev"])
            for x in sorted([y for y in s1_not if y["r"]["third"] == "ファイナルサード"],
                            key=margin, reverse=True)[:3]],
    )
    return out


def main():
    matches = B.collect_matches()
    id2name = {}
    ordered = sorted(matches, key=lambda m: m["date"] != "2029-10-24")
    all_rows, nojima_of = [], {}
    for m in ordered:
        rows, nojima, opp = extract_match(m, id2name)
        all_rows += rows
        nojima_of[m["date"]] = (nojima, opp)
        print(m["date"], m["opponent"], "nojima events", len(rows))
    for r in all_rows:
        r["player"] = id2name.get(r["pid"], "")
        r["receiver"] = id2name.get(r["rid"], "")
    name2pid = {}
    for pid, name in id2name.items():
        name2pid.setdefault(name.split()[-1], pid)

    attempts = [r for r in all_rows if r["type"] in PASS_ATTEMPT_TYPES
                and not (r["flags"] & THROW_IN_BIT)]
    out = dict(
        scope=dict(
            matches=len(matches),
            dates=sorted(m["date"] for m in matches),
            nojima_pass_attempts=len(attempts),
            nojima_completed_passes=sum(r["completed"] for r in attempts),
        ),
        pairs=dict(
            kitahara_hazekawa=summarize_pair(attempts, "Kitahara", "Hazekawa", "Viklund",
                                             name2pid, nojima_of),
            kitahara_viklund=summarize_pair(attempts, "Kitahara", "Viklund", "Hazekawa",
                                            name2pid, nojima_of),
            shimabukuro_sasai=summarize_pair(attempts, "Shimabukuro", "Sasai", "Tomoe",
                                             name2pid, nojima_of),
            shimabukuro_tomoe=summarize_pair(attempts, "Shimabukuro", "Tomoe", "Sasai",
                                             name2pid, nojima_of),
        ),
    )
    # 完了パスのみの感度（直前分析の母数399本／424本との接続）
    completed = [r for r in attempts if r["completed"]]
    out["completed_only"] = dict(
        kitahara_hazekawa=summarize_pair(completed, "Kitahara", "Hazekawa", "Viklund",
                                         name2pid, nojima_of),
        shimabukuro_sasai=summarize_pair(completed, "Shimabukuro", "Sasai", "Tomoe",
                                         name2pid, nojima_of),
    )
    # 感度: 前方距離の閾値を変えた場合の第1段座標条件（距離・コース・相手・支援・次選択肢は同じ）
    sens = {}
    for sender_name, cand_name in (("Kitahara", "Hazekawa"), ("Shimabukuro", "Sasai")):
        cand_pid = name2pid[cand_name]
        recs = []
        for r in attempts:
            if not r["player"].endswith(sender_name):
                continue
            nojima, opp = nojima_of[r["date"]]
            ev = candidate_eval(r["kick_pos"], r["pid"], cand_pid, nojima, opp, r["halfL"])
            if ev:
                recs.append((r, ev))
        sens[f"{sender_name}->{cand_name}"] = {}
        for fwd_min in (2, 5, 8):
            ok = [(r, ev) for r, ev in recs
                  if ev["dist"] < 15 and ev["fwd"] >= fwd_min
                  and (ev["lane_min_m"] is None or ev["lane_min_m"] >= 1.5)
                  and (ev["nearest_opp_m"] is None or ev["nearest_opp_m"] >= 3)
                  and not [f for f in ev["fail_reasons"]
                           if "孤立" in f or "選択肢" in f]]
            sens[f"{sender_name}->{cand_name}"][f"前方距離{fwd_min}m以上"] = dict(
                denominator=len(recs), stage1_coord_n=len(ok),
                chosen_n=sum(r["receiver"].endswith(cand_name) for r, _ in ok),
                not_chosen_n=sum(not r["receiver"].endswith(cand_name) for r, _ in ok))
        for dist_max in (15, 20):
            ok = [(r, ev) for r, ev in recs
                  if ev["dist"] < dist_max and ev["fwd"] >= 5
                  and (ev["lane_min_m"] is None or ev["lane_min_m"] >= 1.5)
                  and (ev["nearest_opp_m"] is None or ev["nearest_opp_m"] >= 3)
                  and not [f for f in ev["fail_reasons"]
                           if "孤立" in f or "選択肢" in f]]
            sens[f"{sender_name}->{cand_name}"][f"距離{dist_max}m未満"] = dict(
                denominator=len(recs), stage1_coord_n=len(ok),
                chosen_n=sum(r["receiver"].endswith(cand_name) for r, _ in ok),
                not_chosen_n=sum(not r["receiver"].endswith(cand_name) for r, _ in ok))
    out["sensitivity"] = sens

    (BASE / "t06-angle-analysis.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for key, p in out["pairs"].items():
        print(key, "母数", p["denominator_pass_attempts_candidate_on_pitch"],
              "幾何的", p["geometric"]["n"], "幾何的で未選択", p["geometric_not_chosen"]["n"],
              "第1段座標", p["stage1_coord"]["n"],
              "第1段座標で未選択", p["stage1_coord_not_chosen"]["n"],
              "うち下位選択", p["stage1_not_chosen_actual_lower"]["n"],
              "同段選択", p["stage1_not_chosen_actual_same_stage"]["n"])
    print(json.dumps(out["sensitivity"], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""T-20 仮説Cの分母検証（2026-12-10夜間 第2巡、ノエル＋ルチル検死条件）。

問い: T-20本体は「弾道を除いてエリアへ到達した342局面」に条件付けると
手前側の線からの進入（130局面、xG/局面0.0574）が側面の線から
（194局面、0.0147）の約3.9倍だった。しかし到達後だけでは「内側へ戻す
途中で失った／戻したが入れ直せなかった／時間をかけて守備が整った」
局面が分母から消える（nightly-scrutiny-2026-12-10.md 設計条件）。
本集計は分母を選択の時点（ファイナルサードのワイドでボールを保持した
最初時点）へ戻し、競合する終わり方を全部数える。

集計前に固定した定義:
  土台: .fmlens 9試合（2029-08-26〜2029-10-24）。オープンプレー局面は
    t07-open-play-recount-2026-12-10.py と同一（除外区間方式。コーナー
    flags bit6／FK bit4 で切り、次の保持交代まで除外。スローイン・GK配球・
    キックオフは除外しない）。ノジマのファイナルサード到達616局面が照合先。
    相手側対照も同一定義（相手の攻撃方向基準）。
  レーン: 中央 |lx|<=9.16m、ハーフスペース <=20.16m、ワイド >20.16m。
    サードは縦3等分。ペナルティエリア ay>=halfL-16.5 かつ |lx|<=20.16
    （T-07/T-20と同一にゴールライン外のボールも含む。感度として進入瞬間
    ゴールライン外の局面数を診断に残す）。ポケット=ハーフスペースかつエリア内。
  「保持した」フレーム: possession が自チームで、自軍の最寄り選手が
    ボールから2.0m以内で、パス／クロス／シュートの供給イベントの飛行中
    （イベント開始tick < フレームtick < 完了tick）でないこと。
    飛行中のボールを「大外で持った」と数えないための条件である。
  起点（1局面1起点）: 局面内で、最初のエリア進入（弾道を除く）と最初の
    シュートのどちらよりも前に、ファイナルサードのワイドで上記の意味で
    保持した最初のフレーム。受けた場合も運び込んだ場合も含む。
    エリアへ入った後・シュートの後で初めて大外で持った局面は、選択の
    分母としては遅いので起点を持たない（照合表に内訳を残す）。
  内側への移行: 起点の後、最初のエリア進入／最初のシュートより前に、
    エリア外の中央またはハーフスペースで再び「保持した」フレームが
    現れること。パスで戻した場合と運んで内側へ入った場合の両方を含み、
    内訳（移行時点の保持者が起点と同一選手か、直前に完了した自軍パスが
    あったか）を併記する。飛行中のボールが内側を素通りしただけでは
    移行と数えない。サードは問わない（ミドルサードまで下げて内側で
    持ち直した場合も移行とし、移行先サードを残す）。
  内側へのパス試行の失敗（感度用）: 内側への移行が起きなかった局面で、
    起点から進入／シュート／局面終了までの間に、ワイドから蹴られ軌道の
    終点がエリア外の中央／ハーフスペースだった自軍パス（クロス除く）が
    あった場合。通っていれば移行になったはずの試行の近似であり、
    軌道終点は遮断地点でありうるため近似と明記する。
  エリア進入と線: T-20と同一。最初のシュートより前のフレームでボールが
    初めてエリア内になったフレーム。直前フレームが浅ければ手前側の線、
    ワイドなら側面の線、両方なら角。シュート地点のみエリア内は別扱い。
  競合カテゴリ（排他、全起点をどれかに入れる）:
    1 そのまま側面の線から入れた
    2 そのまま手前側の線から入れた（大外からの斜めの供給等）
    3 そのまま角から／シュート地点のみエリア内
    4 内側へ移して手前側の線から入れた
    5 内側へ移したが結局側面の線から入れた
    6 内側へ移して角から／シュート地点のみエリア内
    7 内側へ移したがエリアへ入れ直せずシュート（エリア外）
    8 内側へ移したがエリアへ入れ直せず終了
    9 内側へ移さずエリアへ入れずシュート（エリア外）
    10 内側へ移さずエリアへ入れず終了（喪失・ボールアウト等）
    セットプレー獲得（局面がコーナー／FKで切られた）は排他カテゴリに
    混ぜず別欄で数える。獲得の価値（その先のxG）は本集計の外である。
  主指標: 起点1回あたりxG（シュート1本ごとに累積xGの段差を帰属させた
    局面合計。起点は最初のシュートより前なので局面xGは全て起点の先）。
    副: エリア到達率、起点から進入までの秒数、シュート率、
    保持終了後15秒以内の被シュート／被xG（同じ期間内の相手シュート。
    局面が近接すれば同じ被シュートが複数起点に付きうる）。
    「喪失後」はシュートもセットプレー獲得もなく保持が終わった局面に
    絞った値も併記する。
  起点時点の層別（選択より前に決まっている量だけ）:
    内側の受け手 = ファイナルサードの中央／ハーフスペース、エリア外に
    いる味方（GKと保持者を除く）。身体の向きはangleで、ゴール中央への
    方向と45度以内なら前向き。層は「前向きの受け手あり／受け手はいるが
    前向きなし／受け手なし」。あわせて最寄り相手3m以上の受け手の有無、
    相手守備ラインの高さ（GK除く4人目に深い相手のゴールラインからの距離）、
    エリア内の相手人数、スコア状態、起点サイド・深さを残す。
    相手の守備形そのもの（3CBか4バックか等）は分離していない。

留保（結果の読み方。レポートにも明記する）:
  「内側へ移行した局面」は移行に成功した局面であり、移行を試みて失敗した
  局面の一部（運びの失敗、軌道で捉えられないパス）は移行しなかった側に
  残る。したがって群間差は「戻す指示を入れたときの見返り」そのものでは
  なく、上振れ方向の選択を含みうる。相手が内側を閉じていた局面ほど
  そのまま入れる／失う側に寄るという相手目線の選択も未分離である。
  決定C: 設定変更の試行はユーザー再決定までしない。本集計は検証のみ。

出力: t20-hypothesis-c-denominator-2026-12-10.json
再実行: python3 t20-hypothesis-c-denominator-2026-12-10.py
"""
import collections, json, math, pathlib, random, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
_recount = (BASE / "t07-open-play-recount-2026-12-10.py").read_text(encoding="utf-8")
_head, _sep, _ = _recount.partition("# ------------------------------------------------------------ 全試合の処理")
assert _sep
G = {"__file__": str(BASE / "t07-open-play-recount-2026-12-10.py"), "__name__": "t07_open_play"}
exec(compile(_head, "t07-open-play-recount(head)", "exec"), G)
B, LP = G["B"], G["LP"]
Match, segment_row = G["Match"], G["segment_row"]
setpiece_exclusion_intervals = G["setpiece_exclusion_intervals"]
apply_setpiece_split = G["apply_setpiece_split"]
in_box, lane_of, lane5_of, pct = G["in_box"], G["lane_of"], G["lane5_of"], G["pct"]
PASS, CROSS, SHOT = G["PASS"], G["CROSS"], G["SHOT"]

CONTROL_RADIUS_M = 2.0
CATEGORIES = [
    "そのまま側面の線から入れた",
    "そのまま手前側の線から入れた",
    "そのまま角から／シュート地点のみエリア内",
    "内側へ移して手前側の線から入れた",
    "内側へ移したが結局側面の線から入れた",
    "内側へ移して角から／シュート地点のみエリア内",
    "内側へ移したが入れ直せずエリア外シュート",
    "内側へ移したが入れ直せず終了",
    "内側へ移さず入れずエリア外シュート",
    "内側へ移さず入れず終了",
]


def med(xs, nd=2):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), nd) if xs else None


def players_at(M, tick, sgn):
    """生フレームの全選手を攻撃チーム基準（sgn=+1ノジマ/-1相手）で返す。"""
    rf = M.raw_by_tick.get(tick)
    if rf is None:
        return None, []
    out = []
    for p in rf["players"]:
        if not p[4]:
            continue
        lx, ay = M.conv(rf["period"], p[3], p[5])
        out.append(dict(slot=p[0], pid=p[1], team=p[2],
                        lx=sgn * lx, ay=sgn * ay,
                        angle=p[6] if len(p) > 6 else 361))
    return rf, out


def body_vector_atk(M, period, ang, sgn):
    if ang is None or ang >= 361:
        return None
    s = B.ORIENT.get(period, -1 if period == 1 else 1)
    th = math.radians(ang)
    # ノジマ基準（t20-box-entry-method と同一）→ 攻撃チーム基準
    return (sgn * M.sign * (-s * math.sin(th)), sgn * M.sign * (s * math.cos(th)))


def angle_between(u, v):
    if u is None or math.hypot(*v) < 1e-9:
        return None
    c = (u[0] * v[0] + u[1] * v[1]) / math.hypot(*v)
    return round(math.degrees(math.acos(max(-1.0, min(1.0, c)))), 1)


def third_of(ay, halfL):
    return ("ファイナルサード" if ay > halfL / 3 else
            "ミドルサード" if ay >= -halfL / 3 else "ディフェンシブサード")


records = {"ノジマ": [], "相手": []}
reconcile = {}
diagnostics = collections.Counter()

for m in B.collect_matches():
    M = Match(m)
    frames = M.frames
    for label, team in (("ノジマ", M.noj), ("相手", M.opp)):
        sgn = 1 if team == M.noj else -1
        opp = "away" if team == "home" else "home"
        gk_own = 0 if team == "home" else 18
        gk_opp = 18 if team == "home" else 0
        tev = M.team_events(team)
        opp_shots = [e for e in M.events if e["team"] == opp and e["eventType"] in SHOT]
        intervals = setpiece_exclusion_intervals(frames, team, tev)
        R = reconcile.setdefault(label, collections.Counter())

        def ball(k):
            return sgn * frames[k]["blx"], sgn * frames[k]["bay"]

        def controlled(k, seg_events):
            f = frames[k]
            if f["poss"] != team:
                return False
            if any(e["tick"] < f["tick"] < e["completionTick"] for e in seg_events):
                return False
            lx, ay = ball(k)
            return any(math.hypot(sgn * x - lx, sgn * y - ay) <= CONTROL_RADIUS_M
                       for _, x, y in f[team])

        for n, (a, b) in enumerate(LP.seq_indices(frames, team)):
            sp = apply_setpiece_split(a, b, intervals)
            ob = sp["open_b"]
            if ob < a:
                continue
            r = segment_row(M, team, a, ob, f'{m["date"]}-{label}-{n}', sp["kind"], seq_b=b)
            if not r["ft"]:
                continue
            halfL = r["halfL"]
            R["ft_phases"] += 1
            R[f'entry_lane_{r["lane"]}'] += 1
            shots = [e for e in tev if a <= e["_i"] <= ob and e["eventType"] in SHOT]
            first_shot_k = shots[0]["_i"] if shots else None
            end_pre = (first_shot_k - 1) if shots else ob
            box_k = next((k for k in range(a, end_pre + 1)
                          if in_box(*ball(k), halfL)), None)
            shot_in_box_only = False
            if box_k is None and shots:
                slx, say = M.atk(team, frames[shots[0]["_i"]]["per"],
                                 shots[0]["lat"], shots[0]["lon"])
                shot_in_box_only = in_box(slx, say, halfL)
            box_reached = box_k is not None or shot_in_box_only
            if box_reached:
                R["box_excl_flight"] += 1
                R["box_xg_milli"] += round(r["xg"] * 1000)
                R["box_shots"] += r["shots"]
            assert box_reached == r["box_excl_flight"], (label, r["seq_id"])

            # 飛行中判定に使う供給イベント（両チーム、局面に重なるもの）
            seg_events = [e for e in M.events
                          if e["eventType"] in PASS + CROSS + SHOT
                          and e["completionTick"] > frames[a]["tick"]
                          and e["tick"] < frames[ob]["tick"]]
            limit = min([k for k in (box_k, first_shot_k) if k is not None] or [ob + 1])
            origin_k = next((k for k in range(a, min(limit, ob + 1))
                             if ball(k)[1] > halfL / 3 and abs(ball(k)[0]) > 20.16
                             and controlled(k, seg_events)), None)
            if origin_k is None:
                # 理由の内訳（照合用）
                any_wide_ctrl = any(ball(k)[1] > halfL / 3 and abs(ball(k)[0]) > 20.16
                                    and controlled(k, seg_events) for k in range(a, ob + 1))
                if any_wide_ctrl and box_k is not None:
                    why = "エリア進入の後で初めて大外で保持"
                elif any_wide_ctrl and first_shot_k is not None:
                    why = "シュートの後で初めて大外で保持"
                elif any(ball(k)[1] > halfL / 3 and abs(ball(k)[0]) > 20.16
                         for k in range(a, ob + 1)):
                    why = "大外へボールは出たが保持したフレームなし（飛行・こぼれ等）"
                else:
                    why = "ファイナルサードのワイドへボールが出なかった"
                R[f"no_origin:{why}"] += 1
                if box_reached:
                    R["box_without_origin"] += 1
                continue
            R["origins"] += 1
            if box_reached:
                R["box_with_origin"] += 1

            of = frames[origin_k]
            olx, oay = ball(origin_k)
            rf, plist = players_at(M, of["tick"], sgn)
            own = [p for p in plist if p["team"] == team]
            opps = [p for p in plist if p["team"] == opp]
            carrier = min(own, key=lambda p: math.hypot(p["lx"] - olx, p["ay"] - oay),
                          default=None)
            receivers = []
            for p in own:
                if p["slot"] == gk_own or (carrier and p["pid"] == carrier["pid"]):
                    continue
                if (abs(p["lx"]) <= 20.16 and p["ay"] > halfL / 3
                        and not in_box(p["lx"], p["ay"], halfL)):
                    u = body_vector_atk(M, rf["period"], p["angle"], sgn) if rf else None
                    deg = angle_between(u, (-p["lx"], halfL - p["ay"]))
                    nd = min((math.hypot(q["lx"] - p["lx"], q["ay"] - p["ay"]) for q in opps),
                             default=None)
                    receivers.append(dict(pid=p["pid"], lx=round(p["lx"], 2),
                                          ay=round(p["ay"], 2), facing_goal_deg=deg,
                                          fwd=(deg is not None and deg <= 45),
                                          nearest_opp_m=round(nd, 2) if nd is not None else None,
                                          same_side=(p["lx"] * olx > 0)))
            if any(x["fwd"] for x in receivers):
                recv_stratum = "前向きの内側受け手あり"
            elif receivers:
                recv_stratum = "内側受け手はいるが前向きなし"
            else:
                recv_stratum = "内側受け手なし"
            opp_field = sorted((p["ay"] for p in opps if p["slot"] != gk_opp), reverse=True)
            line_h = round(halfL - opp_field[3], 2) if len(opp_field) >= 4 else None
            opp_box_n = sum(1 for p in opps if p["slot"] != gk_opp
                            and in_box(p["lx"], p["ay"], halfL))
            score = ((of["hg"] - of["ag"]) if team == "home" else (of["ag"] - of["hg"]))

            # 内側への移行（起点の後、進入／シュートの前）
            trans_limit = min([k for k in (box_k, first_shot_k) if k is not None] or [ob + 1])
            trans_k = next((k for k in range(origin_k + 1, min(trans_limit, ob + 1))
                            if abs(ball(k)[0]) <= 20.16
                            and not in_box(*ball(k), halfL)
                            and controlled(k, seg_events)), None)
            trans_how = trans_third = None
            if trans_k is not None:
                tlx, tay = ball(trans_k)
                trans_third = third_of(tay, halfL)
                _, tplist = players_at(M, frames[trans_k]["tick"], sgn)
                town = [p for p in tplist if p["team"] == team]
                tcarrier = min(town, key=lambda p: math.hypot(p["lx"] - tlx, p["ay"] - tay),
                               default=None)
                recent_pass = any(
                    e["team"] == team and e["eventType"] in PASS + CROSS
                    and e["receiverSlot"] != 255
                    and frames[origin_k]["tick"] <= e["completionTick"] <= frames[trans_k]["tick"]
                    for e in seg_events)
                same = bool(carrier and tcarrier and carrier["pid"] == tcarrier["pid"])
                trans_how = ("パスで内側へ" if recent_pass and not same else
                             "運びで内側へ（保持者同一）" if same else
                             "その他（こぼれの回収等）")
            # 内側へのパス試行の失敗（移行なし局面の感度用）
            failed_inward = False
            if trans_k is None:
                for e in tev:
                    if not (origin_k <= e["_i"] < min(trans_limit, ob + 1)
                            and e["eventType"] in PASS and e.get("traj")):
                        continue
                    klx, kay = M.atk(team, frames[e["_i"]]["per"], e["lat"], e["lon"])
                    elx, eay = M.atk(team, frames[e["_i"]]["per"],
                                     e["traj"][-1][0], e["traj"][-1][1])
                    if (abs(klx) > 20.16 and abs(elx) <= 20.16
                            and not in_box(elx, eay, halfL)):
                        failed_inward = True
                        break

            edge = None
            if box_k is not None:
                if box_k > a:
                    plx, pay = ball(box_k - 1)
                    shallow, wide = pay < halfL - 16.5, abs(plx) > 20.16
                    edge = ("角" if shallow and wide else "手前側の線" if shallow else
                            "側面の線" if wide else "直前フレームもエリア内")
                else:
                    edge = "局面開始時すでにエリア内"
                if ball(box_k)[1] > halfL:
                    diagnostics[f"{label}_entry_beyond_goalline"] += 1
            inward = trans_k is not None
            if box_reached:
                e = edge if box_k is not None else "シュート地点のみ"
                if e == "側面の線":
                    cat = CATEGORIES[4] if inward else CATEGORIES[0]
                elif e == "手前側の線":
                    cat = CATEGORIES[3] if inward else CATEGORIES[1]
                else:
                    cat = CATEGORIES[5] if inward else CATEGORIES[2]
            elif shots:
                cat = CATEGORIES[6] if inward else CATEGORIES[8]
            else:
                cat = CATEGORIES[7] if inward else CATEGORIES[9]

            # 保持終了後15秒の被シュート（同じ期間内）
            end_f = frames[ob]
            conceded = [e for e in opp_shots
                        if frames[e["_i"]]["per"] == end_f["per"]
                        and 0 < (frames[e["_i"]]["dt"] - end_f["dt"]) / 4 <= 15]
            records[label].append(dict(
                date=m["date"], opponent=m["opponent"], beleza=r["beleza"],
                seq_id=r["seq_id"], minute=round(of["dt"] / 240, 1),
                entry_lane=r["lane"], entry_lane5=r["lane5"],
                origin_side="左" if olx > 0 else "右",
                origin_lane5=lane5_of(olx),
                origin_depth_m=round(halfL - oay, 2), origin_lx=round(olx, 2),
                origin_in_box_depth=bool(oay >= halfL - 16.5),
                seconds_entry_to_origin=round((of["dt"] - frames[r["entry_k"]]["dt"]) / 4, 2),
                receiver_stratum=recv_stratum, receivers_n=len(receivers),
                receiver_open_3m=any((x["nearest_opp_m"] or 0) >= 3 for x in receivers),
                receiver_fwd_open=any(x["fwd"] and (x["nearest_opp_m"] or 0) >= 3
                                      for x in receivers),
                def_line_height_m=line_h,
                line_class=(None if line_h is None else
                            "ラインが深い（ゴールから10m以内）" if line_h <= 10 else
                            "ラインがエリア内（10〜16.5m）" if line_h <= 16.5 else
                            "ラインがエリアの外（16.5m超）"),
                opp_in_box=opp_box_n,
                opp_box_class=("相手3人以下" if opp_box_n <= 3 else
                               "相手4〜5人" if opp_box_n <= 5 else "相手6人以上"),
                score_state="リード" if score > 0 else "同点" if score == 0 else "ビハインド",
                inward=inward, transition_how=trans_how, transition_third=trans_third,
                seconds_to_transition=(round((frames[trans_k]["dt"] - of["dt"]) / 4, 2)
                                       if trans_k is not None else None),
                failed_inward_pass=failed_inward,
                category=cat, edge=edge, box_reached=box_reached,
                seconds_origin_to_box=(round((frames[box_k]["dt"] - of["dt"]) / 4, 2)
                                       if box_k is not None else None),
                seconds_origin_to_end=round((end_f["dt"] - of["dt"]) / 4, 2),
                shots=r["shots"], xg=r["xg"],
                goals=sum(e["eventType"] == 1 for e in shots),
                setpiece_won=sp["kind"],
                loss_without_shot_or_sp=bool(not shots and not sp["kind"]),
                conceded_shots_15s=len(conceded),
                conceded_xg_15s=round(sum(e.get("_xg", 0.0) for e in conceded), 4),
            ))

# ---------------------------------------------------------------- 集計
def agg(rs, denom=None):
    n = len(rs)
    if not n:
        return dict(n=0)
    xg = sum(x["xg"] for x in rs)
    loss = [x for x in rs if x["loss_without_shot_or_sp"]]
    return dict(
        n=n, share_pct=pct(n, denom) if denom else None,
        xg_total=round(xg, 3), xg_per_origin=round(xg / n, 4),
        shot_phases=sum(x["shots"] > 0 for x in rs),
        shot_pct=pct(sum(x["shots"] > 0 for x in rs), n),
        shots=sum(x["shots"] for x in rs), goals=sum(x["goals"] for x in rs),
        box_n=sum(x["box_reached"] for x in rs),
        box_pct=pct(sum(x["box_reached"] for x in rs), n),
        median_seconds_to_box=med([x["seconds_origin_to_box"] for x in rs], 1),
        median_seconds_to_end=med([x["seconds_origin_to_end"] for x in rs], 1),
        setpiece_won_n=sum(bool(x["setpiece_won"]) for x in rs),
        setpiece_won_pct=pct(sum(bool(x["setpiece_won"]) for x in rs), n),
        setpiece_kinds=dict(collections.Counter(
            x["setpiece_won"] for x in rs if x["setpiece_won"])),
        conceded_xg_15s_total=round(sum(x["conceded_xg_15s"] for x in rs), 3),
        conceded_xg_15s_per_origin=round(sum(x["conceded_xg_15s"] for x in rs) / n, 4),
        conceded_shot_phases_15s=sum(x["conceded_shots_15s"] > 0 for x in rs),
        loss_n=len(loss),
        conceded_xg_15s_per_loss=(round(sum(x["conceded_xg_15s"] for x in loss) / len(loss), 4)
                                  if loss else None),
        net_xg_per_origin=round((xg - sum(x["conceded_xg_15s"] for x in rs)) / n, 4),
    )


def bootstrap_diff(a_rs, b_rs, key="xg", reps=4000, seed=20261210):
    """a平均-b平均。局面再抽出と試合クラスター再抽出の95%区間。"""
    if not a_rs or not b_rs:
        return None
    rng = random.Random(seed)
    obs = statistics.mean(x[key] for x in a_rs) - statistics.mean(x[key] for x in b_rs)
    diffs = []
    for _ in range(reps):
        diffs.append(statistics.mean(rng.choice(a_rs)[key] for _ in a_rs)
                     - statistics.mean(rng.choice(b_rs)[key] for _ in b_rs))
    diffs.sort()
    dates = sorted({x["date"] for x in a_rs + b_rs})
    cdiffs = []
    for _ in range(reps):
        pick = [rng.choice(dates) for _ in dates]
        A = [x for d in pick for x in a_rs if x["date"] == d]
        Bb = [x for d in pick for x in b_rs if x["date"] == d]
        if A and Bb:
            cdiffs.append(statistics.mean(x[key] for x in A)
                          - statistics.mean(x[key] for x in Bb))
    cdiffs.sort()
    q = lambda v, p: round(v[min(len(v) - 1, int(p * len(v)))], 4)
    return dict(observed_diff=round(obs, 4),
                phase_bootstrap_95=[q(diffs, .025), q(diffs, .975)],
                match_cluster_95=[q(cdiffs, .025), q(cdiffs, .975)] if cdiffs else None,
                reps=reps)


def team_report(rs):
    inw = [x for x in rs if x["inward"]]
    direct = [x for x in rs if not x["inward"]]
    attempt = [x for x in rs if x["inward"] or x["failed_inward_pass"]]
    no_attempt = [x for x in rs if not (x["inward"] or x["failed_inward_pass"])]
    out = dict(
        origins=len(rs), overall=agg(rs),
        categories={c: agg([x for x in rs if x["category"] == c], len(rs))
                    for c in CATEGORIES},
        inward_all=agg(inw, len(rs)), not_inward_all=agg(direct, len(rs)),
        inward_vs_not_xg=bootstrap_diff(inw, direct),
        inward_vs_not_conceded=bootstrap_diff(inw, direct, "conceded_xg_15s"),
        attempt_sensitivity=dict(
            note="内側へのパス試行の失敗（軌道終点で近似）を移行側へ寄せた感度。"
                 "運びの失敗等は捉えられないため選択は残る",
            failed_inward_pass_n=sum(x["failed_inward_pass"] for x in rs),
            attempt_or_inward=agg(attempt, len(rs)),
            neither=agg(no_attempt, len(rs)),
            diff_xg=bootstrap_diff(attempt, no_attempt)),
        transition_how={k: agg([x for x in inw if x["transition_how"] == k], len(inw))
                        for k in sorted({x["transition_how"] for x in inw if x["transition_how"]})},
        transition_third={k: agg([x for x in inw if x["transition_third"] == k], len(inw))
                          for k in ("ファイナルサード", "ミドルサード", "ディフェンシブサード")
                          if any(x["transition_third"] == k for x in inw)},
        by_receiver_stratum={},
        by_line={}, by_opp_box={}, by_score={}, by_origin_side={},
        by_origin_depth={},
        leave_one_match_out={},
        per_match={},
    )
    for field, dest in (("receiver_stratum", "by_receiver_stratum"),
                        ("line_class", "by_line"), ("opp_box_class", "by_opp_box"),
                        ("score_state", "by_score"), ("origin_side", "by_origin_side")):
        for k in sorted({x[field] for x in rs if x[field]}):
            sub = [x for x in rs if x[field] == k]
            out[dest][k] = dict(
                all=agg(sub, len(rs)),
                inward_rate_pct=pct(sum(x["inward"] for x in sub), len(sub)),
                inward=agg([x for x in sub if x["inward"]]),
                not_inward=agg([x for x in sub if not x["inward"]]))
    for k, sub in (("エリアの深さまで進んで大外（ゴールから16.5m以内）",
                    [x for x in rs if x["origin_in_box_depth"]]),
                   ("まだ浅い大外（16.5mより手前）",
                    [x for x in rs if not x["origin_in_box_depth"]])):
        out["by_origin_depth"][k] = dict(
            all=agg(sub, len(rs)),
            inward_rate_pct=pct(sum(x["inward"] for x in sub), len(sub)) if sub else None,
            inward=agg([x for x in sub if x["inward"]]),
            not_inward=agg([x for x in sub if not x["inward"]]))
    for d in sorted({x["date"] for x in rs}):
        sub = [x for x in rs if x["date"] == d]
        rest = [x for x in rs if x["date"] != d]
        out["per_match"][f'{d} {sub[0]["opponent"]}'] = dict(
            all=agg(sub), inward=agg([x for x in sub if x["inward"]]),
            not_inward=agg([x for x in sub if not x["inward"]]))
        ri = [x for x in rest if x["inward"]]; rd = [x for x in rest if not x["inward"]]
        out["leave_one_match_out"][d] = dict(
            inward_n=len(ri), not_inward_n=len(rd),
            inward_xg_per=round(sum(x["xg"] for x in ri) / len(ri), 4) if ri else None,
            not_inward_xg_per=round(sum(x["xg"] for x in rd) / len(rd), 4) if rd else None)
    # 到達後だけの見え方（T-20本体との接続。起点を持つ局面の中）
    box = [x for x in rs if x["box_reached"]]
    out["box_only_view"] = dict(
        n=len(box),
        front=agg([x for x in box if x["edge"] == "手前側の線"]),
        side=agg([x for x in box if x["edge"] == "側面の線"]),
        other=agg([x for x in box if x["edge"] not in ("手前側の線", "側面の線")]))
    # 生存バイアス感度: 移行には生き残る時間が必要なため、起点から
    # T秒の時点でまだ進入も終了もしていない起点だけでも比べる。
    # ただしT秒までに移行済みの局面も含むため、選択が消えるわけではない。
    out["landmark_unresolved"] = {}
    for T in (3, 5, 8):
        sub = [x for x in rs if x["seconds_origin_to_end"] >= T
               and (x["seconds_origin_to_box"] is None
                    or x["seconds_origin_to_box"] >= T)]
        out["landmark_unresolved"][f"{T}秒時点で未決着"] = dict(
            all=agg(sub), inward=agg([x for x in sub if x["inward"]]),
            not_inward=agg([x for x in sub if not x["inward"]]))
    out["transition_timing"] = {}
    for k, sub in (("起点から5秒以内に移行",
                    [x for x in inw if x["seconds_to_transition"] <= 5]),
                   ("5〜15秒で移行",
                    [x for x in inw if 5 < x["seconds_to_transition"] <= 15]),
                   ("15秒超で移行",
                    [x for x in inw if x["seconds_to_transition"] > 15])):
        out["transition_timing"][k] = dict(
            agg=agg(sub, len(inw)),
            categories=dict(collections.Counter(x["category"] for x in sub)))
    out["median_seconds_to_transition"] = med(
        [x["seconds_to_transition"] for x in inw], 2)
    out["failed_inward_categories"] = dict(collections.Counter(
        x["category"] for x in rs if x["failed_inward_pass"]))
    top = sorted(rs, key=lambda x: -x["xg"])[:10]
    out["xg_concentration"] = dict(
        xg_zero_origins=sum(x["xg"] == 0 for x in rs),
        top10_xg=round(sum(x["xg"] for x in top), 3),
        top10_share_pct=(round(100 * sum(x["xg"] for x in top) / sum(x["xg"] for x in rs), 1)
                         if sum(x["xg"] for x in rs) else None))
    return out


result = dict(
    title="T-20 仮説Cの分母検証（2026-12-10夜間 第2巡）",
    definition="起点=オープンプレーのファイナルサード到達局面で、最初のエリア進入（弾道を除く）と"
               "最初のシュートより前に、ファイナルサードのワイドで保持した最初のフレーム"
               "（possession自チーム・最寄り自軍2.0m以内・供給飛行中でない）。1局面1起点。"
               "内側への移行=進入／シュート前にエリア外の中央／ハーフスペースで再び保持。"
               "詳細はスクリプト冒頭の定義を正とする。",
    reconciliation={k: dict(v) for k, v in reconcile.items()},
    diagnostics=dict(diagnostics),
    nojima=team_report(records["ノジマ"]),
    opponent=team_report(records["相手"]),
    records=records,
)
(BASE / "t20-hypothesis-c-denominator-2026-12-10.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
for label, key in (("ノジマ", "nojima"), ("相手", "opponent")):
    t = result[key]
    print(label, "照合", result["reconciliation"][label])
    print(label, "起点", t["origins"], "全体", t["overall"])
    for c, v in t["categories"].items():
        print(" ", c, v)
    print(" 移行", t["inward_all"], "\n 非移行", t["not_inward_all"],
          "\n 差", t["inward_vs_not_xg"], t["inward_vs_not_conceded"])
    print(" 感度", t["attempt_sensitivity"])
    print(" 受け手層", json.dumps(t["by_receiver_stratum"], ensure_ascii=False))
    print(" 到達後", t["box_only_view"], "集中", t["xg_concentration"])

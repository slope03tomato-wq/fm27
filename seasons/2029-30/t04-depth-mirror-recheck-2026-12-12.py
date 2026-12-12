#!/usr/bin/env python3
"""【2026-12-12 複製＋追加測定】T-04深さ揃え再確認用。原典は深掘り優先順位1「出口のない沈み込み＋左からファーポスト」の検証（2026-12-09）。

型8段（2d-deepening-applied-to-other-items-2026-12-09.md）に沿い、集計前に定義を固定する。
プレーモデル自体は検証せず、戦略がモデルを実現できているかを見る。
参照: 第0章アイデンティティ「賢い規律で、個人はさらに輝く」／第1章目的階層
（ブロック主目的=失点防止、副目的=奪った後に前進できる形を残す）／
第3章 N-1（高い第一の寄せ＋後方の並びを低く）・N-2（内側を守り外側は条件付きで譲る、
義務6「安全な方向へ逃がし、前へ運ぶ受け手／配球先を残す」）／
第4章 A-1（自陣サード奪回はまず保持安定）／第9章確認6・7・8（未決）。

座標: ノジマ基準 ay+ = ノジマ攻撃方向、lx+ = ノジマ左。ピッチ halfL=50.325m。
5レーン: 中央 |lx|<=9.16、ハーフスペース 9.16<|lx|<=20.16、ワイド |lx|>20.16。
弾道: ロー最高点<0.6m／ミドル0.6-1.8m／ハイ>1.8m。サード境界 ay=+-halfL/3。
ペナルティエリア: ay<=-halfL+16.5 かつ |lx|<=20.16（自陣側）。

母数（集計前固定）:
 A1 ボックス守備局面 = 相手保持局面（possession連続区間、Noneは継続）のうち
    ボールが自陣ペナルティエリア内に入った局面。局面が母数（フレームではない）。
    最前線選手 = その局面でボールが最も自陣ゴールに近づいたフレームの、
    ノジマGKを除く選手の ay 最大値。「出口の受け手候補」= 同フレームで
    ay>=-halfL/3（ミドルサード以上）にいるノジマ選手（GK除く）。
    安全条件付き候補 = 候補のうち最寄り相手3m以上。感度: ay>=0、ay>=-23.4m。
    対照 = ノジマ保持局面が相手ペナルティエリア内に入った局面（鏡像）。
 A2 クリア = イベント種別24のノジマ分（自陣深部発・前方への長い軌道・GK/DF中心で
    クリアと推定。同定の根拠と限界は本文に明記）。着地点は軌道終点。
 B  被クロス = 相手オープンプレークロス試行全体（種別12/13/15/16、コーナーflags bit6除外）。
    起点側はノジマ基準: 左 lx>9.16／右 lx<-9.16／中央 |lx|<=9.16。
    ファーポスト側到達 = 到達点が起点と反対側のハーフスペース/ワイド
    （左起点なら end_lx<-9.16）かつペナルティエリア内。
    完了 = 受け手スロットが記録されたクロス。
 空中戦 = 種別28（勝利）/29（敗北）。チームスタッツ aerials/aerialsWon と
    9試合で照合し、一致を同定根拠とする（JSONに照合結果を出す）。
 次行動・15秒窓: displayTick 60tick以内（4tick=1秒）、同一ピリオド。
    シュート種別1は得点シュート（9試合合計18件＝両チーム総得点18と一致）。
    局面・奪回後・クリア後のxGはシュート帰属（各シュート後20フレーム増分）で数え、
    保持切替直後に直前シュートのxG計上が遅れて入る分を除く。被クロスの15秒xGは
    既存クロス台帳とそろえチームxG差分で数える。
    15秒窓は重複計上があり得るため、シュートの重複なし帰属（直近の先行イベントへ
    帰属）も併記する。因果ではなく集中場所の指標。
 ベレーザ除外感度: 2029-09-16（カップ0-0）と2029-10-20（1-3）の2試合を除く。
 選手同定: 浦和戦名簿のスロット→選手ID→名前を他試合へ適用（既存分析と同一）。
    同定の妥当性は出場分と平均位置の左右で確認し、JSONに出す。
出力: 同名 .json（集計＋明細行）。図は -visuals/make_visuals.py、HTMLは同 make_html.py。
"""
import collections, json, math, pathlib, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "data/2029-30/cross-ledger"))
import build_cross_ledger as B  # noqa: E402

CROSS_TYPES = (12, 13, 15, 16)
SHOT_TYPES = (1, 2, 3, 4, 5)
PASS_TYPES = (7, 8, 10, 11)
CLEAR_TYPE = 24
AERIAL_WON, AERIAL_LOST = 28, 29
BELEZA_DATES = {"2029-09-16", "2029-10-20"}


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 2) if xs else None


def mean(xs):
    xs = [x for x in xs if x is not None]
    return round(sum(xs) / len(xs), 3) if xs else None


def pct(n, d):
    return round(100 * n / d, 1) if d else None


def lane(lx):
    a = abs(lx)
    return "中央" if a <= 9.16 else "ハーフスペース" if a <= 20.16 else "ワイド"


def side_of(lx):
    return "左" if lx > 9.16 else "右" if lx < -9.16 else "中央"


def third(ay, halfL):
    return "ファイナルサード" if ay > halfL / 3 else "自陣サード" if ay < -halfL / 3 else "ミドルサード"


def height_class(h):
    return "ローボール" if h < 0.6 else "ミドルボール" if h <= 1.8 else "ハイボール"


def summarize(rows, keys=("n",)):
    return dict(n=len(rows))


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
    by_tick = {f["tick"]: i for i, f in enumerate(frames)}
    slot_names = B.player_names() if match["date"] == "2029-10-24" else {}

    def to_nojima(period, x, y):
        lx, ay = B.norm(period, x, y)
        s = 1 if nojima == "home" else -1
        return s * lx, s * ay

    # フレーム前処理
    minutes = collections.Counter()
    pos_sum = collections.defaultdict(lambda: [0.0, 0.0, 0])
    for f in frames:
        f["_ball"] = to_nojima(f["period"], f["ballX"] / 100, f["ballY"] / 100)
        pos = {}
        for p in f["players"]:
            if p[4]:
                lx, ay = to_nojima(f["period"], p[3], p[5])
                pos[p[1]] = (lx, ay, p[2], p[0])
                if p[2] == nojima:
                    minutes[p[1]] += 1
                    ps = pos_sum[p[1]]; ps[0] += lx; ps[1] += ay; ps[2] += 1
            if slot_names and p[0] in slot_names and p[1]:
                id2name[p[1]] = slot_names[p[0]]
        f["_pos"] = pos
        f["_score_diff"] = f[nojima]["goals"] - f[opp]["goals"]

    def name_of(pid):
        return id2name.get(pid, "")

    def gk_pid(f, team):
        for pid, (lx, ay, tm, slot) in f["_pos"].items():
            if tm == team and slot in (0, 18):
                return pid
        return None

    def team_players(f, team, excl_gk=True):
        g = gk_pid(f, team)
        return [(pid, lx, ay) for pid, (lx, ay, tm, slot) in f["_pos"].items()
                if tm == team and not (excl_gk and pid == g)]

    def nearest_opp_dist(f, lx, ay, team):
        ds = [math.hypot(px - lx, py - ay) for pid, (px, py, tm, slot) in f["_pos"].items()
              if tm != team]
        return min(ds) if ds else None

    # イベント行（ノジマ基準座標）
    rows = []
    for e in events:
        if e["tick"] not in by_tick:
            continue
        f = frames[by_tick[e["tick"]]]
        lx, ay = to_nojima(f["period"], e["lat"], e["lon"])
        if e["traj"]:
            elx, eay = to_nojima(f["period"], e["traj"][-1][0], e["traj"][-1][1])
        else:
            elx, eay = lx, ay
        rows.append(dict(date=match["date"], team=e["team"], type=e["eventType"],
                         flags=e["flags"], tick=e["tick"], comp=e["completionTick"],
                         disp=f["displayTick"], period=f["period"], pid=e["playerId"],
                         rid=e["receiverId"], rslot=e["receiverSlot"],
                         lx=lx, ay=ay, elx=elx, eay=eay,
                         frame_idx=by_tick[e["tick"]], halfL=halfL))
    rows.sort(key=lambda r: (r["tick"], r["type"]))

    def max_height(r):
        i = r["frame_idx"]
        j = by_tick.get(r["comp"], i)
        j = max(i, min(j, len(frames) - 1))
        return max(frames[k]["ballZ"] / 100 for k in range(i, j + 1))

    def window_frames(i, seconds=15):
        sf = frames[i]
        j = i
        while j + 1 < len(frames) and frames[j + 1]["period"] == sf["period"] \
                and frames[j + 1]["displayTick"] - sf["displayTick"] <= seconds * 4:
            j += 1
        return j

    def xg_delta(i, team, seconds=15):
        j = window_frames(i, seconds)
        return frames[j][team]["xg"] - frames[i][team]["xg"]

    def goals_delta(i, team, seconds=15):
        j = window_frames(i, seconds)
        return frames[j][team]["goals"] - frames[i][team]["goals"]

    def shots_in(i, team, seconds=15):
        sf = frames[i]
        return [r for r in rows if r["team"] == team and r["type"] in SHOT_TYPES
                and r["period"] == sf["period"]
                and 0 < r["disp"] - sf["displayTick"] <= seconds * 4]

    def shot_xg(shots, team):
        """シュートイベント帰属のxG近似（各シュート後20フレームのチームxG増分）。
        保持切替直後の窓では、直前シュートのxG計上が遅れて入るためこちらを使う。"""
        tot = 0.0
        for r in shots:
            i = r["frame_idx"]
            j = min(i + 20, len(frames) - 1)
            if frames[j]["period"] == r["period"]:
                tot += frames[j][team]["xg"] - frames[i][team]["xg"]
        return round(tot, 3)

    # 保持局面
    seqs = []
    cur = None
    for i, f in enumerate(frames):
        poss = f["possession"]
        if poss is None:
            if cur is not None and f["period"] == cur["period"]:
                cur["end"] = i
            continue
        if cur is None or poss != cur["team"] or f["period"] != cur["period"]:
            if cur is not None:
                seqs.append(cur)
            cur = dict(team=poss, period=f["period"], start=i, end=i)
        else:
            cur["end"] = i
    if cur is not None:
        seqs.append(cur)
    for k, s in enumerate(seqs):
        s["next_team"] = seqs[k + 1]["team"] if k + 1 < len(seqs) and seqs[k + 1]["period"] == s["period"] else None
        s["next_start"] = seqs[k + 1]["start"] if k + 1 < len(seqs) and seqs[k + 1]["period"] == s["period"] else None

    def clock(i):
        s = frames[i]["displayTick"] / 4
        return f"{int(s // 60)}:{int(s % 60):02d}"

    def time_band(i):
        m = frames[i]["displayTick"] / 240
        return "0-30分" if m < 30 else "30-60分" if m < 60 else "60分以降"

    def score_state(i):
        d = frames[i]["_score_diff"]
        return "リード" if d > 0 else "ビハインド" if d < 0 else "同点"

    # ---- A1 ボックス守備局面と対照 ----
    def box_seq_record(s, defending_nojima=True):
        """defending_nojima=True: 相手保持が自陣ボックスへ。False: 鏡像（ノジマ保持が相手ボックスへ）。"""
        sign = -1 if defending_nojima else 1  # ボックスのある側の ay 符号
        box_ay = sign * (halfL - 16.5)
        idxs = range(s["start"], s["end"] + 1)
        in_box = [i for i in idxs
                  if (frames[i]["_ball"][1] <= box_ay if defending_nojima
                      else frames[i]["_ball"][1] >= box_ay)
                  and abs(frames[i]["_ball"][0]) <= 20.16]
        if not in_box:
            return None
        # 最もゴールに近づいたフレーム（原典定義。そのまま再現する）
        deep_i = (min if defending_nojima else max)(idxs, key=lambda i: frames[i]["_ball"][1])
        def_team = nojima if defending_nojima else opp
        atk_team = opp if defending_nojima else nojima

        def measure(i):
            f = frames[i]
            defs = team_players(f, def_team)
            # 最前線 = 守る側で最も攻撃方向（相手ゴール側）にいる選手
            front_pid, front_lx, front_ay = (max if defending_nojima else min)(defs, key=lambda t: t[2])
            front_from_center = front_ay if defending_nojima else -front_ay
            cand = [t for t in defs if (t[2] >= -halfL / 3 if defending_nojima else t[2] <= halfL / 3)]
            cand_safe = [t for t in cand
                         if (nearest_opp_dist(f, t[1], t[2], def_team) or 0) >= 3]
            cand_half = [t for t in defs if (t[2] >= 0 if defending_nojima else t[2] <= 0)]
            cand_234 = [t for t in defs if (t[2] >= -23.4 if defending_nojima else t[2] <= 23.4)]
            box_def = sum(1 for pid, lx, ay in defs
                          if abs(lx) <= 20.16 and (ay <= box_ay if defending_nojima else ay >= box_ay))
            box_atk = sum(1 for pid, lx, ay in team_players(f, atk_team)
                          if abs(lx) <= 20.16 and (ay <= box_ay if defending_nojima else ay >= box_ay))
            return dict(front_pid=front_pid, front_from_center=front_from_center,
                        cand=cand, cand_safe=cand_safe, cand_half=cand_half, cand_234=cand_234,
                        box_def=box_def, box_atk=box_atk,
                        team_length=(max(t[2] for t in defs) - min(t[2] for t in defs)))

        _m = measure(deep_i)
        f = frames[deep_i]
        front_pid = _m["front_pid"]; front_from_center = _m["front_from_center"]
        cand = _m["cand"]; cand_safe = _m["cand_safe"]; cand_half = _m["cand_half"]; cand_234 = _m["cand_234"]
        box_def = _m["box_def"]; box_atk = _m["box_atk"]
        # 追加測定（2026-12-12）: ボールがゴールラインを越えていないフレームだけで
        # 取り直した最深フレーム。原典の deep_i は、シュート後にボールがゴール裏で
        # 静止するデッドボールフレームを拾いうるため、深さの物差しとして分ける。
        in_pitch = [i for i in idxs if abs(frames[i]["_ball"][1]) <= halfL]
        if in_pitch:
            deep_ip_i = (min if defending_nojima else max)(in_pitch, key=lambda i: frames[i]["_ball"][1])
            _mip = measure(deep_ip_i)
            ip_fallback = False
        else:
            deep_ip_i = deep_i; _mip = _m; ip_fallback = True
        dur = (frames[s["end"]]["displayTick"] - frames[s["start"]]["displayTick"]) / 4
        # 局面中の被シュート・xG（攻撃側）
        sf, ef = frames[s["start"]], frames[s["end"]]
        seq_shots = [r for r in rows if r["team"] == atk_team and r["type"] in SHOT_TYPES
                     and s["start"] <= r["frame_idx"] <= s["end"]]
        rec = dict(
            date=match["date"], opponent=match["opponent"],
            belezza=match["date"] in BELEZA_DATES,
            time=clock(s["start"]), minute=round(sf["displayTick"] / 240, 1),
            time_band=time_band(s["start"]), score_state=score_state(s["start"]),
            duration_sec=round(dur, 1),
            start_ball_ay=round(sf["_ball"][1], 1),
            deepest_ball_ay=round(frames[deep_i]["_ball"][1], 1),
            front_ay_from_center=round(front_from_center, 2),
            front_player=name_of(front_pid) if defending_nojima else "",
            exit_candidate=len(cand) > 0, exit_candidate_n=len(cand),
            exit_candidate_safe=len(cand_safe) > 0,
            exit_candidate_half=len(cand_half) > 0,
            exit_candidate_234=len(cand_234) > 0,
            box_def_n=box_def, box_atk_n=box_atk,
            team_length_m=round(_m["team_length"], 1),
            seq_shots=len(seq_shots),
            seq_xg=shot_xg(seq_shots, atk_team),
            seq_goal=sum(1 for r in seq_shots if r["type"] == 1),
            regain=(s["next_team"] == def_team),
        )
        rec["deepest_ball_ay_ip"] = round(frames[deep_ip_i]["_ball"][1], 1)
        rec["depth_from_goalline_ip"] = round(halfL - abs(frames[deep_ip_i]["_ball"][1]), 2)
        rec["depth_from_goalline_orig"] = round(halfL - abs(frames[deep_i]["_ball"][1]), 2)
        rec["over_line_orig"] = abs(frames[deep_i]["_ball"][1]) > halfL
        rec["ip_fallback"] = ip_fallback
        rec["front_ay_from_center_ip"] = round(_mip["front_from_center"], 2)
        rec["exit_candidate_ip"] = len(_mip["cand"]) > 0
        rec["exit_candidate_n_ip"] = len(_mip["cand"])
        rec["exit_candidate_safe_ip"] = len(_mip["cand_safe"]) > 0
        rec["halfL"] = halfL
        # 奪回後の次行動と15秒
        if s["next_start"] is not None and s["next_team"] == def_team:
            ri = s["next_start"]
            rec["regain_ball_ay"] = round(frames[ri]["_ball"][1], 1)
            rec["regain_third"] = third(frames[ri]["_ball"][1] if defending_nojima
                                        else -frames[ri]["_ball"][1], halfL)
            j15 = window_frames(ri, 15)
            ball_ays = [frames[k]["_ball"][1] for k in range(ri, j15 + 1)]
            rec["reach_middle_15"] = (max(ball_ays) >= -halfL / 3 if defending_nojima
                                      else min(ball_ays) <= halfL / 3)
            rec["reach_final_15"] = (max(ball_ays) >= halfL / 3 if defending_nojima
                                     else min(ball_ays) <= -halfL / 3)
            rec["shot_15"] = len(shots_in(ri, def_team, 15)) > 0
            rec["xg_15"] = shot_xg(shots_in(ri, def_team, 15), def_team)
            rec["opp_shot_15"] = len(shots_in(ri, atk_team, 15)) > 0
            rec["opp_xg_15"] = shot_xg(shots_in(ri, atk_team, 15), atk_team)
            nxt = [r for r in rows if r["team"] == def_team and r["frame_idx"] >= ri
                   and r["period"] == frames[ri]["period"]
                   and r["disp"] - frames[ri]["displayTick"] <= 60]
            if nxt:
                r0 = nxt[0]
                rec["first_event_type"] = r0["type"]
                gain = (r0["eay"] - r0["ay"]) if defending_nojima else (r0["ay"] - r0["eay"])
                rec["first_event_gain_m"] = round(gain, 1)
                rec["first_event_end_third"] = third(
                    r0["eay"] if defending_nojima else -r0["eay"], halfL)
                rec["first_player"] = name_of(r0["pid"]) if defending_nojima else ""
        return rec

    box_seqs = [r for s in seqs if s["team"] == opp
                for r in [box_seq_record(s, True)] if r]
    box_seqs_mirror = [r for s in seqs if s["team"] == nojima
                       for r in [box_seq_record(s, False)] if r]
    # 相手保持局面全体（分母の文脈）と自陣サード到達局面
    opp_seqs = [s for s in seqs if s["team"] == opp]
    opp_dt_seqs = [s for s in opp_seqs
                   if any(frames[i]["_ball"][1] < -halfL / 3
                          for i in range(s["start"], s["end"] + 1))]

    # 相手が自陣サード左/右（HS+ワイド）へ入った局面と、その局面での同側クロス
    side_entries = []
    for s in opp_seqs:
        for sd, cond in (("左", lambda lx: lx > 9.16), ("右", lambda lx: lx < -9.16)):
            entered = any(frames[i]["_ball"][1] < -halfL / 3 and cond(frames[i]["_ball"][0])
                          for i in range(s["start"], s["end"] + 1))
            if not entered:
                continue
            crosses = [r for r in rows if r["team"] == opp and r["type"] in CROSS_TYPES
                       and not (r["flags"] & 64) and side_of(r["lx"]) == sd
                       and s["start"] <= r["frame_idx"] <= s["end"]]
            side_entries.append(dict(date=match["date"], side=sd,
                                     belezza=match["date"] in BELEZA_DATES,
                                     cross_in_seq=len(crosses) > 0, crosses=len(crosses)))

    # ---- A2 クリア（種別24） ----
    clears = []
    for r in rows:
        if r["type"] != CLEAR_TYPE:
            continue
        f = frames[r["frame_idx"]]
        mine = r["team"] == nojima
        # 守る側基準の縦位置（自陣ゴール方向が負）
        say = r["ay"] if mine else -r["ay"]
        eay = r["eay"] if mine else -r["eay"]
        elx = r["elx"] if mine else -r["elx"]
        defs = team_players(f, r["team"])
        front = (max(t[2] for t in defs) if mine else -min(t[2] for t in defs))
        cand = any((t[2] >= -halfL / 3 if mine else t[2] <= halfL / 3) for t in defs)
        # 着地後の保持（完了フレーム以降で最初に possession が確定したチーム）
        ci = by_tick.get(r["comp"], r["frame_idx"])
        next_poss = None
        for k in range(max(ci, r["frame_idx"]), min(len(frames), r["frame_idx"] + 80)):
            if frames[k]["period"] != r["period"]:
                break
            if frames[k]["possession"] is not None:
                next_poss = frames[k]["possession"]
                break
        rec = dict(
            date=match["date"], opponent=match["opponent"],
            belezza=match["date"] in BELEZA_DATES,
            team="ノジマ" if mine else "相手",
            time=clock(r["frame_idx"]), minute=round(r["disp"] / 240, 1),
            time_band=time_band(r["frame_idx"]), score_state=score_state(r["frame_idx"]),
            player=name_of(r["pid"]) if mine else "",
            start_ay=round(say, 1), start_third=third(say, halfL),
            start_lane=lane(r["lx"] if mine else -r["lx"]),
            end_ay=round(eay, 1), end_third=third(eay, halfL), end_lane=lane(elx),
            end_side=side_of(elx), gain_m=round(eay - say, 1),
            distance_m=round(math.hypot(r["elx"] - r["lx"], r["eay"] - r["ay"]), 1),
            height=height_class(max_height(r)), max_height_m=round(max_height(r), 2),
            front_ay_from_center=round(front, 2), exit_candidate=cand,
            next_possession=("ノジマ" if next_poss == nojima else "相手" if next_poss == opp else "不明"),
            kept_by_clearing_team=(next_poss == r["team"]),
            start_in_box=(abs(r["lx"]) <= 20.16 and say <= -halfL + 16.5),
            shot_15=len(shots_in(r["frame_idx"], r["team"], 15)) > 0,
            xg_15=shot_xg(shots_in(r["frame_idx"], r["team"], 15), r["team"]),
            opp_shot_15=len(shots_in(r["frame_idx"], opp if mine else nojima, 15)) > 0,
            opp_xg_15=shot_xg(shots_in(r["frame_idx"], opp if mine else nojima, 15),
                              opp if mine else nojima),
            reach_middle_15=None,
        )
        j15 = window_frames(r["frame_idx"], 15)
        ball_ays = [frames[k]["_ball"][1] for k in range(r["frame_idx"], j15 + 1)]
        rec["reach_middle_15"] = (max(ball_ays) >= -halfL / 3 if mine
                                  else min(ball_ays) <= halfL / 3)
        clears.append(rec)

    # ---- B 被クロス（相手オープンプレー）と対照（ノジマ） ----
    aerial_rows = [r for r in rows if r["type"] in (AERIAL_WON, AERIAL_LOST)]
    crosses = []
    for r in rows:
        if r["type"] not in CROSS_TYPES or (r["flags"] & 64):
            continue
        f = frames[r["frame_idx"]]
        atk = r["team"]; dfn = opp if atk == nojima else nojima
        mine_atk = atk == nojima
        # 攻撃側基準（起点側の左右は守る側=ノジマ基準で統一するため別に持つ）
        origin_side_nojima = side_of(r["lx"])          # ノジマから見た起点側
        end_side_nojima = side_of(r["elx"])
        # 守る側ボックス: ノジマ守備なら ay<=-halfL+16.5、相手守備なら ay>=halfL-16.5
        in_box_end = abs(r["elx"]) <= 20.16 and (
            r["eay"] <= -halfL + 16.5 if not mine_atk else r["eay"] >= halfL - 16.5)
        far_end = in_box_end and origin_side_nojima in ("左", "右") and \
            end_side_nojima == ("右" if origin_side_nojima == "左" else "左")
        central_end = in_box_end and end_side_nojima == "中央"
        defs = team_players(f, dfn)
        atks = team_players(f, atk)
        def box_count(players):
            return sum(1 for pid, lx, ay in players if abs(lx) <= 20.16 and (
                ay <= -halfL + 16.5 if not mine_atk else ay >= halfL - 16.5))
        # 蹴り手への最寄り守備者
        near_kick = min(((math.hypot(lx - r["lx"], ay - r["ay"]), pid)
                         for pid, lx, ay in defs), default=(None, None))
        near_end = min(((math.hypot(lx - r["elx"], ay - r["eay"]), pid)
                        for pid, lx, ay in defs), default=(None, None))
        g = gk_pid(f, dfn)
        gk_pos = f["_pos"].get(g) if g else None
        gk_dist_end = math.hypot(gk_pos[0] - r["elx"], gk_pos[1] - r["eay"]) if gk_pos else None
        gk_depth = (gk_pos[1] + halfL) if (gk_pos and not mine_atk) else \
            (halfL - gk_pos[1]) if gk_pos else None
        # 守る側の最前線と出口候補（蹴った時点）
        front = (max(t[2] for t in defs) if not mine_atk else -min(t[2] for t in defs))
        cand = any((t[2] >= -halfL / 3 if not mine_atk else t[2] <= halfL / 3) for t in defs)
        # 到達点近くの空中戦（クロス後20フレーム以内、到達点7.5m以内）
        aerial_near = []
        for a in aerial_rows:
            if a["period"] != r["period"]:
                continue
            if 0 <= a["frame_idx"] - r["frame_idx"] <= 20 and \
                    math.hypot(a["lx"] - r["elx"], a["ay"] - r["eay"]) <= 7.5:
                aerial_near.append(a)
        def_aerial_lost = [a for a in aerial_near
                           if a["team"] == dfn and a["type"] == AERIAL_LOST]
        def_aerial_won = [a for a in aerial_near
                          if a["team"] == dfn and a["type"] == AERIAL_WON]
        gk_aerial = [a for a in aerial_near if a["pid"] == g]
        rec = dict(
            date=match["date"], opponent=match["opponent"],
            belezza=match["date"] in BELEZA_DATES,
            team="ノジマ" if mine_atk else "相手",
            time=clock(r["frame_idx"]), minute=round(r["disp"] / 240, 1),
            time_band=time_band(r["frame_idx"]), score_state=score_state(r["frame_idx"]),
            origin_side=origin_side_nojima, origin_lane=lane(r["lx"]),
            origin_lx=round(r["lx"], 1), origin_ay=round(r["ay"], 1),
            end_side=end_side_nojima, end_lane=lane(r["elx"]),
            end_lx=round(r["elx"], 1), end_ay=round(r["eay"], 1),
            end_in_box=in_box_end, far_end=far_end, central_end=central_end,
            completed=r["rslot"] != 255,
            height=height_class(max_height(r)), max_height_m=round(max_height(r), 2),
            nearest_def_kicker_m=round(near_kick[0], 2) if near_kick[0] is not None else None,
            nearest_def_kicker=name_of(near_kick[1]) if not mine_atk else "",
            nearest_def_end_m=round(near_end[0], 2) if near_end[0] is not None else None,
            nearest_def_end=name_of(near_end[1]) if not mine_atk else "",
            box_atk_n=box_count(atks), box_def_n=box_count(defs),
            gk_dist_end_m=round(gk_dist_end, 2) if gk_dist_end is not None else None,
            gk_depth_from_goalline_m=round(gk_depth, 2) if gk_depth is not None else None,
            gk_name=name_of(g) if not mine_atk else "",
            front_ay_from_center=round(front, 2), exit_candidate=cand,
            def_aerial_lost_n=len(def_aerial_lost),
            def_aerial_lost_players=[name_of(a["pid"]) if not mine_atk else "" for a in def_aerial_lost],
            def_aerial_won_n=len(def_aerial_won),
            gk_aerial_n=len(gk_aerial),
            shot_20f=len([s for s in shots_in(r["frame_idx"], atk, 15)
                          if s["frame_idx"] - r["frame_idx"] <= 20]) > 0,
            xg_20f=round(frames[min(r["frame_idx"] + 20, len(frames) - 1)][atk]["xg"]
                         - f[atk]["xg"], 3),
            shot_15=len(shots_in(r["frame_idx"], atk, 15)) > 0,
            xg_15=round(xg_delta(r["frame_idx"], atk, 15), 3),
            goal_15=goals_delta(r["frame_idx"], atk, 15),
            _disp=r["disp"], _period=r["period"], _frame=r["frame_idx"],
        )
        crosses.append(rec)

    # シュートの重複なし帰属（直近の先行クロス／クリアへ）
    shot_rows = [r for r in rows if r["type"] in SHOT_TYPES]
    for c in crosses:
        c["shot_15_dedup"] = 0
    opp_cross_sorted = sorted([c for c in crosses if c["team"] == "相手"],
                              key=lambda c: (c["date"], c["_disp"]))
    for s in shot_rows:
        if s["team"] != opp:
            continue
        prior = [c for c in opp_cross_sorted if c["_period"] == s["period"]
                 and 0 < s["disp"] - c["_disp"] <= 60]
        if prior:
            prior[-1]["shot_15_dedup"] += 1
    for c in crosses:
        for k in ("_disp", "_period", "_frame"):
            c.pop(k, None)

    # 空中戦の同定照合（チームスタッツ）
    last = frames[-1]
    aerial_check = dict(
        date=match["date"],
        nojima_aerials_stat=last[nojima]["aerials"],
        nojima_won_stat=last[nojima]["aerialsWon"],
        nojima_won_events=sum(1 for a in aerial_rows if a["team"] == nojima and a["type"] == AERIAL_WON),
        nojima_lost_events=sum(1 for a in aerial_rows if a["team"] == nojima and a["type"] == AERIAL_LOST),
        opp_aerials_stat=last[opp]["aerials"],
        opp_won_stat=last[opp]["aerialsWon"],
        opp_won_events=sum(1 for a in aerial_rows if a["team"] == opp and a["type"] == AERIAL_WON),
        opp_lost_events=sum(1 for a in aerial_rows if a["team"] == opp and a["type"] == AERIAL_LOST),
    )
    # ボックス内空中戦（ノジマ守備、オープンプレー/コーナー区別なし・別集計用）
    box_aerials = []
    for a in aerial_rows:
        if a["team"] != nojima:
            continue
        if abs(a["lx"]) <= 20.16 and a["ay"] <= -halfL + 16.5:
            box_aerials.append(dict(date=match["date"], time=clock(a["frame_idx"]),
                                    player=name_of(a["pid"]), won=a["type"] == AERIAL_WON,
                                    lx=round(a["lx"], 1), ay=round(a["ay"], 1),
                                    side=side_of(a["lx"]), belezza=match["date"] in BELEZA_DATES))

    player_pos = {name_of(pid): dict(minutes=round(minutes[pid] / 240, 1),
                                     mean_lx=round(pos_sum[pid][0] / pos_sum[pid][2], 1),
                                     mean_ay=round(pos_sum[pid][1] / pos_sum[pid][2], 1))
                  for pid in minutes if name_of(pid)}
    stat = dict(date=match["date"], opponent=match["opponent"], score=match.get("score", ""),
                nojima=nojima, opp_seqs=len(opp_seqs), opp_dt_seqs=len(opp_dt_seqs),
                box_seqs=len(box_seqs), box_seqs_mirror=len(box_seqs_mirror),
                goals_for=last[nojima]["goals"], goals_against=last[opp]["goals"],
                xg_for=round(last[nojima]["xg"], 2), xg_against=round(last[opp]["xg"], 2))
    return dict(stat=stat, box_seqs=box_seqs, box_seqs_mirror=box_seqs_mirror,
                clears=clears, crosses=crosses, side_entries=side_entries,
                aerial_check=aerial_check, box_aerials=box_aerials,
                player_pos=player_pos)


def agg_box(rows):
    if not rows:
        return dict(n=0)
    reg = [r for r in rows if r.get("regain")]
    return dict(
        n=len(rows),
        front_ay_median=med([r["front_ay_from_center"] for r in rows]),
        front_ay_mean=mean([r["front_ay_from_center"] for r in rows]),
        exit_candidate_pct=pct(sum(r["exit_candidate"] for r in rows), len(rows)),
        exit_candidate_safe_pct=pct(sum(r["exit_candidate_safe"] for r in rows), len(rows)),
        exit_candidate_half_pct=pct(sum(r["exit_candidate_half"] for r in rows), len(rows)),
        exit_candidate_234_pct=pct(sum(r["exit_candidate_234"] for r in rows), len(rows)),
        box_def_median=med([r["box_def_n"] for r in rows]),
        box_atk_median=med([r["box_atk_n"] for r in rows]),
        duration_median_sec=med([r["duration_sec"] for r in rows]),
        seq_shot_pct=pct(sum(r["seq_shots"] > 0 for r in rows), len(rows)),
        seq_shots=sum(r["seq_shots"] for r in rows),
        seq_xg=round(sum(r["seq_xg"] for r in rows), 3),
        seq_xg_per=round(sum(r["seq_xg"] for r in rows) / len(rows), 4),
        seq_goals=sum(r["seq_goal"] for r in rows),
        regain_pct=pct(len(reg), len(rows)),
        regain_n=len(reg),
        reach_middle_15_pct=pct(sum(bool(r.get("reach_middle_15")) for r in reg), len(reg)),
        reach_final_15_pct=pct(sum(bool(r.get("reach_final_15")) for r in reg), len(reg)),
        shot_15_pct=pct(sum(bool(r.get("shot_15")) for r in reg), len(reg)),
        opp_shot_15_pct=pct(sum(bool(r.get("opp_shot_15")) for r in reg), len(reg)),
        opp_xg_15=round(sum(r.get("opp_xg_15") or 0 for r in reg), 3),
    )


def agg_cross(rows):
    if not rows:
        return dict(n=0)
    return dict(
        n=len(rows),
        completed=sum(r["completed"] for r in rows),
        completed_pct=pct(sum(r["completed"] for r in rows), len(rows)),
        end_in_box=sum(r["end_in_box"] for r in rows),
        far_end=sum(r["far_end"] for r in rows),
        central_end=sum(r["central_end"] for r in rows),
        far_or_central_end=sum(r["far_end"] or r["central_end"] for r in rows),
        shot_15=sum(r["shot_15"] for r in rows),
        shot_15_dedup=sum(r.get("shot_15_dedup", 0) for r in rows),
        xg_15=round(sum(r["xg_15"] for r in rows), 3),
        xg_15_per=round(sum(r["xg_15"] for r in rows) / len(rows), 4),
        xg_20f=round(sum(r["xg_20f"] for r in rows), 3),
        goals_15=sum(r["goal_15"] for r in rows),
        height=dict(collections.Counter(r["height"] for r in rows)),
        nearest_def_kicker_median=med([r["nearest_def_kicker_m"] for r in rows]),
        nearest_def_end_median=med([r["nearest_def_end_m"] for r in rows]),
        box_atk_median=med([r["box_atk_n"] for r in rows]),
        box_def_median=med([r["box_def_n"] for r in rows]),
        gk_dist_end_median=med([r["gk_dist_end_m"] for r in rows]),
        gk_depth_median=med([r["gk_depth_from_goalline_m"] for r in rows]),
        front_ay_median=med([r["front_ay_from_center"] for r in rows]),
        end_lx_median=med([r["end_lx"] for r in rows]),
        origin_ay_median=med([r["origin_ay"] for r in rows]),
        exit_candidate_pct=pct(sum(r["exit_candidate"] for r in rows), len(rows)),
        def_aerial_lost=sum(r["def_aerial_lost_n"] for r in rows),
        def_aerial_won=sum(r["def_aerial_won_n"] for r in rows),
        gk_aerial=sum(r["gk_aerial_n"] for r in rows),
    )


def agg_clear(rows):
    if not rows:
        return dict(n=0)
    return dict(
        n=len(rows),
        end_third=dict(collections.Counter(r["end_third"] for r in rows)),
        end_lane=dict(collections.Counter(r["end_lane"] for r in rows)),
        height=dict(collections.Counter(r["height"] for r in rows)),
        gain_median=med([r["gain_m"] for r in rows]),
        distance_median=med([r["distance_m"] for r in rows]),
        kept_pct=pct(sum(r["kept_by_clearing_team"] for r in rows), len(rows)),
        reach_middle_15_pct=pct(sum(bool(r["reach_middle_15"]) for r in rows), len(rows)),
        shot_15_pct=pct(sum(r["shot_15"] for r in rows), len(rows)),
        opp_shot_15_pct=pct(sum(r["opp_shot_15"] for r in rows), len(rows)),
        opp_xg_15=round(sum(r["opp_xg_15"] for r in rows), 3),
        exit_candidate_pct=pct(sum(r["exit_candidate"] for r in rows), len(rows)),
        front_ay_median=med([r["front_ay_from_center"] for r in rows]),
        start_in_box=sum(r.get("start_in_box", False) for r in rows),
    )


def group(rows, keyfn, aggfn):
    g = collections.defaultdict(list)
    for r in rows:
        g[keyfn(r)].append(r)
    return {k: aggfn(v) for k, v in sorted(g.items(), key=lambda kv: str(kv[0]))}


def _rate(rows, key="exit_candidate_ip"):
    return round(100.0 * sum(1 for r in rows if r[key]) / len(rows), 1) if rows else None


def _med(vals):
    vals = sorted(vals)
    if not vals:
        return None
    n = len(vals)
    return vals[n // 2] if n % 2 else round((vals[n // 2 - 1] + vals[n // 2]) / 2, 2)


BANDS = [(0.0, 4.0, "0-4m"), (4.0, 8.0, "4-8m"), (8.0, 12.0, "8-12m"), (12.0, 99.0, "12m以上")]


def band_of(d):
    for lo, hi, name in BANDS:
        if lo <= d < hi:
            return name
    return None


def band_table(box, box_m, label):
    out = {}
    for _, _, name in BANDS:
        a = [r for r in box if band_of(r["depth_from_goalline_ip"]) == name]
        b = [r for r in box_m if band_of(r["depth_from_goalline_ip"]) == name]
        out[name] = dict(
            nojima_n=len(a), nojima_cand_pct=_rate(a),
            nojima_front_median=_med([r["front_ay_from_center_ip"] for r in a]),
            mirror_n=len(b), mirror_cand_pct=_rate(b),
            mirror_front_median=_med([r["front_ay_from_center_ip"] for r in b]),
        )
    pool = box + box_m
    w = {name: sum(1 for r in pool if band_of(r["depth_from_goalline_ip"]) == name) / len(pool)
         for _, _, name in BANDS}

    def std(rows):
        tot = 0.0
        for _, _, name in BANDS:
            sub = [r for r in rows if band_of(r["depth_from_goalline_ip"]) == name]
            if sub:
                tot += w[name] * (sum(1 for r in sub if r["exit_candidate_ip"]) / len(sub))
        return round(100.0 * tot, 1)

    out["_standardized"] = dict(nojima_cand_pct_std=std(box), mirror_cand_pct_std=std(box_m),
                                weights={k: round(v, 3) for k, v in w.items()})
    out["_label"] = label
    return out


def slim(r):
    keys = ["date", "opponent", "belezza", "time", "minute", "score_state", "duration_sec",
            "deepest_ball_ay", "depth_from_goalline_orig", "over_line_orig",
            "deepest_ball_ay_ip", "depth_from_goalline_ip", "ip_fallback",
            "front_ay_from_center", "exit_candidate", "exit_candidate_n",
            "front_ay_from_center_ip", "exit_candidate_ip", "exit_candidate_n_ip",
            "exit_candidate_safe_ip", "seq_shots", "seq_goal", "halfL"]
    return {k: r.get(k) for k in keys}


def main():
    matches = B.collect_matches()
    ordered = sorted(matches, key=lambda m: m["date"] != "2029-10-24")
    id2name = {}
    parts = []
    for m in ordered:
        print("parse", m["date"], m["opponent"], flush=True)
        parts.append(extract(m, id2name))
    parts.sort(key=lambda p: p["stat"]["date"])
    box = [r for p in parts for r in p["box_seqs"]]
    box_m = [r for p in parts for r in p["box_seqs_mirror"]]

    def nb(rows):
        return [r for r in rows if not r["belezza"]]

    validation = dict(
        nojima_n=len(box), nojima_cand=sum(1 for r in box if r["exit_candidate"]),
        nojima_cand_pct=round(100.0 * sum(1 for r in box if r["exit_candidate"]) / len(box), 1),
        nojima_front_median=_med([r["front_ay_from_center"] for r in box]),
        mirror_n=len(box_m), mirror_cand=sum(1 for r in box_m if r["exit_candidate"]),
        mirror_cand_pct=round(100.0 * sum(1 for r in box_m if r["exit_candidate"]) / len(box_m), 1),
        mirror_front_median=_med([r["front_ay_from_center"] for r in box_m]),
        expected="n=254/336, cand 19.3%/58.9%, front median -22.72 / -15.4(自陣側距離換算)",
    )
    over = dict(
        nojima_over_n=sum(1 for r in box if r["over_line_orig"]),
        mirror_over_n=sum(1 for r in box_m if r["over_line_orig"]),
        nojima_cand_pct_at_over_frame=_rate([r for r in box if r["over_line_orig"]], "exit_candidate"),
        mirror_cand_pct_at_over_frame=_rate([r for r in box_m if r["over_line_orig"]], "exit_candidate"),
        nojima_cand_pct_ip_within_over=_rate([r for r in box if r["over_line_orig"]]),
        mirror_cand_pct_ip_within_over=_rate([r for r in box_m if r["over_line_orig"]]),
        ip_fallback_n=sum(1 for r in box + box_m if r["ip_fallback"]),
    )
    overall_ip = dict(
        nojima_cand_pct=_rate(box), mirror_cand_pct=_rate(box_m),
        nojima_front_median=_med([r["front_ay_from_center_ip"] for r in box]),
        mirror_front_median=_med([r["front_ay_from_center_ip"] for r in box_m]),
        nojima_depth_median=_med([r["depth_from_goalline_ip"] for r in box]),
        mirror_depth_median=_med([r["depth_from_goalline_ip"] for r in box_m]),
    )
    dur_cells = {}
    for dname, dcond in (("深い(0-8m)", lambda r: r["depth_from_goalline_ip"] < 8),
                         ("浅い(8m以上)", lambda r: r["depth_from_goalline_ip"] >= 8)):
        for tname, tcond in (("30秒以下", lambda r: r["duration_sec"] <= 30),
                             ("30秒超", lambda r: r["duration_sec"] > 30)):
            a = [r for r in box if dcond(r) and tcond(r)]
            b = [r for r in box_m if dcond(r) and tcond(r)]
            dur_cells[dname + "/" + tname] = dict(nojima_n=len(a), nojima_cand_pct=_rate(a),
                                                  mirror_n=len(b), mirror_cand_pct=_rate(b))
    out = dict(
        meta=dict(source="block-exit-and-left-cross-far-post-analysis-2026-12-09.py の複製+追加測定",
                  definition_note="候補の定義は原典のまま（測定フレームでミドルサード以上にいる守備側フィールド選手、GK除く）。"
                                  "追加測定 ip は、測定フレームを『ボールがゴールラインを越えていないフレームの中での最深』に取り直したもの。",
                  date="2026-12-12"),
        validation=validation,
        over_line=over,
        overall_ip=overall_ip,
        bands_all=band_table(box, box_m, "全9試合"),
        bands_no_belezza=band_table(nb(box), nb(box_m), "ベレーザ2試合を除く7試合"),
        duration_cells=dur_cells,
        detail_nojima=[slim(r) for r in box],
        detail_mirror=[slim(r) for r in box_m],
    )
    pathlib.Path(__file__).with_name("t04-depth-mirror-recheck-2026-12-12.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1))
    print(json.dumps({k: out[k] for k in ("validation", "over_line", "overall_ip")}, ensure_ascii=False, indent=1))
    print(json.dumps(out["bands_all"], ensure_ascii=False, indent=1))
    print(json.dumps(out["bands_no_belezza"], ensure_ascii=False, indent=1))
    print(json.dumps(out["duration_cells"], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

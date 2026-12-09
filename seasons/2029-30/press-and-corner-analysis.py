#!/usr/bin/env python3
"""深掘り優先順位6「プレス評価＋コーナー」（2026-12-09）。

型8段（2d-deepening-applied-to-other-items-2026-12-09.md）に沿い、
既存の分子だけの数値（相手GKロング35 vs 自GK6、自コーナー46本→シュート4、
相手コーナー40本→5本・xG1.09）に母数を付け、定義を統一して再集計する。

プレーモデル参照（templates/game-model.md 第1章・N-1）:
  プレスの主目的はゴールを決めること。高い位置で奪う、または相手に
  ロングボールを選ばせてセカンドボールから攻める。モデル自体は検証せず、
  戦略がモデルを実現できているか（蹴らせた先の回収→15秒シュート/xG）を見る。
  セットプレーはアシスタント委任中（同・確認10）のため、コーナーは
  委任の前提が崩れていないかの確認として扱い、指示変更は候補止まり。

定義（集計前に固定）:
  対象: .fmlens 9試合（2029-08-26〜2029-10-24）。感度: ベレーザ2試合除外（7試合）。
  座標: ノジマ基準 ay+ = ノジマ攻撃方向、lx+ = ノジマ左。
  5レーン（ペナルティエリア幅基準）: 中央 |lx|<=9.16m、ハーフスペース
    9.16<|lx|<=20.16m、ワイド |lx|>20.16m。3サード: |ay|<=halfL/3 がミドル。
  パス試行: 種別7/8/10/11、スローイン(flags bit3)除外。完了: 種別7。
    配球には種別24（クリア等とみられる長い配球）も含め、内訳を併記する。
  距離: 軌跡始点-終点。ショート<15m／ミドル15-30m／ロング>30m（言語シート境界）。
  GK配球: playerSlot=0 の配球イベント。母数は配球総数。
    回収: 完了なら受け手チーム、未完了なら完了時刻から2秒後（表示時計8tick）
    の保持チーム。回収後15秒は配球時刻からの15秒窓で代用し重複計上を明記。
  後方開始局面: 保持局面の開始時点でボールが自陣サードにある局面。
    最初の配球（自陣サード内から）の距離・着地レーン、局面の到達サード、
    次の相手局面開始ゾーン（奪回ゾーン）、奪回後15秒シュート/xGを追う。
  奪回: 保持が相手→ノジマへ移る遷移（同一ピリオド）。ゾーンは遷移時ボール位置。
    15秒窓は次の喪失で打ち切る。タックル／インターセプトのイベント種別は
    パーサ出力から同定できないため、既存の「相手陣タックル成功1・
    インターセプト4」は再現せず、奪回ゾーンで代替する（未集計は記載しない原則）。
  ワイド逃げ: 相手の完了パス受領位置がワイドレーンかつミドル／自陣サード
    （ノジマ基準 ay<=halfL/3）。受領後15秒以内の相手オープンプレークロス
    （種別12/13/15/16、コーナー除外）・シュート・xGを追う。対照は中央／
    ハーフスペース受領。窓の重複計上があり得るため因果でなく集中場所の指標。
  コーナー: flags bit6 のイベント全種別で統一（直接=クロス種別12/13/15/16、
    ショート等=パス種別）。FMチームスタッツのコーナー数と照合する。
    着地=軌跡終点、エリア内=|lx|<=20.16 かつゴールラインから16.5m以内
    （攻撃側基準）。15秒内シュート（種別1-5）・xG増分・得点増分は同一ピリオド。
  弾道: 最高点 ロー<0.6m／ミドル0.6-1.8m／ハイ>1.8m。
出力: press-and-corner-analysis.json、press-and-corner-visuals/*.png、標準出力。
"""
import collections, json, math, pathlib, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "data/2029-30/cross-ledger"))
import build_cross_ledger as B  # noqa: E402

PASS_TYPES = (7, 8, 10, 11)
DIST_TYPES = (7, 8, 10, 11, 24)
CROSS_TYPES = (12, 13, 15, 16)
SHOT_TYPES = (1, 2, 3, 4, 5)
THROW_BIT, CORNER_BIT = 8, 64
BELEZA = {"2029-09-16", "2029-10-20"}


def lane(lx):
    d = abs(lx)
    return "中央" if d <= 9.16 else "ハーフスペース" if d <= 20.16 else "ワイド"


def third(ay, halfL):
    return "ファイナルサード" if ay > halfL / 3 else "自陣サード" if ay < -halfL / 3 else "ミドルサード"


def dist_class(d):
    return "ショート" if d < 15 else "ミドル" if d <= 30 else "ロング"


def pct(n, d):
    return round(100 * n / d, 1) if d else None


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 2) if xs else None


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

    for f in frames:
        f["_ball"] = to_nojima(f["period"], f["ballX"] / 100, f["ballY"] / 100)
    # 保持局面
    seqs, cur = [], None
    for i, f in enumerate(frames):
        team = f["possession"] or (cur["team"] if cur else None)
        if cur is None or team != cur["team"] or f["period"] != cur["period"]:
            cur = dict(team=team, period=f["period"], start=i, end=i)
            seqs.append(cur)
        else:
            cur["end"] = i
        f["_seq_idx"] = len(seqs) - 1
    for j, s in enumerate(seqs):
        s["next"] = seqs[j + 1] if j + 1 < len(seqs) and seqs[j + 1]["period"] == s["period"] else None
        s["start_ball"] = frames[s["start"]]["_ball"]
        s["min_ay"] = min(frames[k]["_ball"][1] for k in range(s["start"], s["end"] + 1))
        s["max_ay"] = max(frames[k]["_ball"][1] for k in range(s["start"], s["end"] + 1))

    rows = []
    for e in events:
        if e["tick"] not in by_tick:
            continue
        f = frames[by_tick[e["tick"]]]
        sign = 1 if e["team"] == "home" else -1
        lx, ay = B.norm(f["period"], e["lat"], e["lon"]); lx, ay = sign * lx, sign * ay
        if e["traj"]:
            elx, eay = B.norm(f["period"], e["traj"][-1][0], e["traj"][-1][1])
            elx, eay = sign * elx, sign * eay
        else:
            elx, eay = lx, ay
        if e["team"] != nojima:
            lx, ay, elx, eay = -lx, -ay, -elx, -eay
        gslot = e["playerSlot"] + (18 if e["team"] == "away" else 0)
        name = slot_names.get(gslot) or id2name.get(e["playerId"]) or ""
        if match["date"] == "2029-10-24" and name and e["team"] == nojima:
            id2name[e["playerId"]] = name
        rows.append(dict(date=match["date"], opponent=match["opponent"],
                         beleze=match["date"] in BELEZA,
                         team="ノジマ" if e["team"] == nojima else "相手",
                         raw_team=e["team"], type=e["eventType"], flags=e["flags"],
                         tick=e["tick"], comp=e["completionTick"], disp=f["displayTick"],
                         period=f["period"], pid=e["playerId"], slot=e["playerSlot"],
                         receiver_slot=e["receiverSlot"], name=name,
                         lx=lx, ay=ay, elx=elx, eay=eay,
                         dist=math.hypot(elx - lx, eay - ay),
                         frame_idx=by_tick[e["tick"]], halfL=halfL))
    rows.sort(key=lambda r: (r["tick"], r["type"]))

    shot_rows = [r for r in rows if r["type"] in SHOT_TYPES]
    dist_rows = [r for r in rows if r["type"] in DIST_TYPES and not r["flags"] & THROW_BIT]

    def frame_at_disp(start_i, delta_ticks):
        """同一ピリオドで表示時計 delta 以内の最後のフレーム index。"""
        sf = frames[start_i]; j = start_i
        while (j + 1 < len(frames) and frames[j + 1]["period"] == sf["period"]
               and frames[j + 1]["displayTick"] - sf["displayTick"] <= delta_ticks):
            j += 1
        return j

    def window_stats(start_i, team_raw, delta=60, cut_loss=False):
        """開始フレームから delta tick(15秒=60)以内のシュート数・xG増分・得点増分。"""
        sf = frames[start_i]
        end_i = frame_at_disp(start_i, delta)
        if cut_loss:
            other = "away" if team_raw == "home" else "home"
            for k in range(start_i + 1, end_i + 1):
                if frames[k]["possession"] == other:
                    end_i = k; break
        ef = frames[end_i]
        shots = sum(1 for r in shot_rows if r["raw_team"] == team_raw
                    and r["period"] == sf["period"] and sf["displayTick"] < r["disp"] <= ef["displayTick"])
        return dict(shots=shots,
                    xg=round(max(0.0, ef[team_raw]["xg"] - sf[team_raw]["xg"]), 3),
                    goals=ef[team_raw]["goals"] - sf[team_raw]["goals"])

    def nearest_opp_m(frame, base, team_raw):
        ds = []
        for p in frame["players"]:
            if not p[4] or p[2] == team_raw:
                continue
            px, py = to_nojima(frame["period"], p[3], p[5])
            ds.append(math.hypot(px - base[0], py - base[1]))
        return min(ds) if ds else None

    def box_counts(frame, attacking_raw):
        """攻撃側基準エリア内人数（味方／相手、相手はGK含む・除く）。"""
        atk = defn = defn_ex = 0
        for p in frame["players"]:
            if not p[4]:
                continue
            px, py = to_nojima(frame["period"], p[3], p[5])
            if attacking_raw != nojima:
                px, py = -px, -py
            if abs(px) <= 20.16 and py >= halfL - 16.5:
                if p[2] == attacking_raw:
                    atk += 1
                else:
                    defn += 1
                    if p[0] not in (0, 18):
                        defn_ex += 1
        return atk, defn, defn_ex

    # --- GK配球 ---
    gk = []
    for r in rows:
        if r["slot"] != 0 or r["type"] not in DIST_TYPES or r["flags"] & THROW_BIT:
            continue
        i = r["frame_idx"]; f = frames[i]
        comp_i = by_tick.get(r["comp"], i)
        # 回収チーム: 完了なら配球チーム、未完了なら完了+2秒時点の保持
        if r["receiver_slot"] != 255:
            recovery = r["team"]
        else:
            j = frame_at_disp(comp_i, 8)
            poss = frames[j]["possession"]
            recovery = ("ノジマ" if poss == nojima else "相手") if poss else "不明"
        w_noj = window_stats(i, nojima)
        w_opp = window_stats(i, opp)
        gk.append(dict(date=r["date"], opponent=r["opponent"], beleze=r["beleze"],
                       team=r["team"], type=r["type"], dist=round(r["dist"], 1),
                       dist_class=dist_class(r["dist"]),
                       land_lane=lane(r["elx"]), land_third=third(r["eay"], halfL),
                       land_lx=round(r["elx"], 1), land_ay=round(r["eay"], 1),
                       completed=r["receiver_slot"] != 255, recovery=recovery,
                       press_m=round(nearest_opp_m(f, (r["lx"], r["ay"]), r["raw_team"]), 1)
                       if nearest_opp_m(f, (r["lx"], r["ay"]), r["raw_team"]) is not None else None,
                       nojima_shot15=w_noj["shots"], nojima_xg15=w_noj["xg"],
                       opp_shot15=w_opp["shots"], opp_xg15=w_opp["xg"]))

    # --- 後方開始局面（両チーム、対照付き） ---
    back = []
    for s in seqs:
        if s["team"] is None:
            continue
        is_noj = s["team"] == nojima
        # 自陣サード開始: ノジマ ay<-halfL/3、相手 ay>+halfL/3
        if is_noj and not s["start_ball"][1] < -halfL / 3:
            continue
        if not is_noj and not s["start_ball"][1] > halfL / 3:
            continue
        first = None
        for r in dist_rows:
            if r["raw_team"] != s["team"]:
                continue
            if not (frames[s["start"]]["tick"] <= r["tick"] <= frames[s["end"]]["tick"]):
                continue
            if is_noj and not r["ay"] < -halfL / 3:
                continue
            if not is_noj and not r["ay"] > halfL / 3:
                continue
            first = r; break
        reached_mid = (s["max_ay"] > -halfL / 3) if is_noj else (s["min_ay"] < halfL / 3)
        reached_final = (s["max_ay"] > halfL / 3) if is_noj else (s["min_ay"] < -halfL / 3)
        nxt = s["next"]
        regain_zone = regain_third = None; w = dict(shots=0, xg=0.0, goals=0)
        if nxt and nxt["team"] and nxt["team"] != s["team"]:
            bx, by = nxt["start_ball"]
            regain_zone = f"{third(by, halfL)}{lane(bx)}"
            regain_third = third(by, halfL)
            w = window_stats(nxt["start"], nxt["team"], cut_loss=True)
        back.append(dict(date=match["date"], opponent=match["opponent"],
                         beleze=match["date"] in BELEZA,
                         team="ノジマ" if is_noj else "相手",
                         first_dist_class=dist_class(first["dist"]) if first else "配球なし",
                         first_dist=round(first["dist"], 1) if first else None,
                         first_type=first["type"] if first else None,
                         first_slot=first["slot"] if first else None,
                         land_lane=lane(first["elx"]) if first else None,
                         land_third=third(first["eay"], halfL) if first else None,
                         reached_middle=reached_mid, reached_final=reached_final,
                         regain_zone=regain_zone, regain_third=regain_third,
                         regain_shot15=w["shots"], regain_xg15=w["xg"]))

    # --- 奪回（相手→ノジマ） ---
    regains = []
    for s in seqs:
        if s["team"] != opp or not s["next"] or s["next"]["team"] != nojima:
            continue
        nxt = s["next"]; bx, by = nxt["start_ball"]
        w = window_stats(nxt["start"], nojima, cut_loss=True)
        regains.append(dict(date=match["date"], opponent=match["opponent"],
                            beleze=match["date"] in BELEZA,
                            lx=round(bx, 1), ay=round(by, 1),
                            lane=lane(bx), third=third(by, halfL),
                            opp_half=by > 0, shot15=w["shots"], xg15=w["xg"]))

    # --- ワイド逃げ（相手完了パス受領→15秒被クロス） ---
    escapes = []
    opp_crosses = [r for r in rows if r["team"] == "相手" and r["type"] in CROSS_TYPES
                   and not r["flags"] & CORNER_BIT]
    for r in rows:
        if r["team"] != "相手" or r["type"] != 7 or r["flags"] & THROW_BIT:
            continue
        if r["eay"] > halfL / 3:   # 相手自陣サード内受領は除外（ミドル／自陣サードのみ）
            continue
        i = by_tick.get(r["comp"], r["frame_idx"])
        end_i = frame_at_disp(i, 60)
        ef = frames[end_i]; sf = frames[i]
        cross15 = sum(1 for c in opp_crosses if c["period"] == r["period"]
                      and sf["displayTick"] < c["disp"] <= ef["displayTick"])
        w = window_stats(i, opp)
        escapes.append(dict(date=r["date"], opponent=r["opponent"], beleze=r["beleze"],
                            recv_lane=lane(r["elx"]), recv_third=third(r["eay"], halfL),
                            side="lx+側" if r["elx"] > 0 else "lx-側",
                            cross15=cross15, shot15=w["shots"], xg15=w["xg"]))

    # --- コーナー（flags bit6 全種別で統一） ---
    corners = []
    for r in rows:
        if not r["flags"] & CORNER_BIT:
            continue
        i = r["frame_idx"]; f = frames[i]
        comp_i = by_tick.get(r["comp"], i)
        max_h = max(frames[j]["ballZ"] / 100 for j in range(i, max(i, comp_i) + 1))
        # 攻撃側基準の着地
        elx, eay = (r["elx"], r["eay"]) if r["team"] == "ノジマ" else (-r["elx"], -r["eay"])
        atk_box, def_box, def_box_ex = box_counts(f, r["raw_team"])
        w = window_stats(i, r["raw_team"])
        w30 = window_stats(i, r["raw_team"], delta=120)
        corners.append(dict(date=r["date"], opponent=r["opponent"], beleze=r["beleze"],
                            team=r["team"], type=r["type"],
                            kind="直接" if r["type"] in CROSS_TYPES else "ショート等",
                            kicker=r["name"] or None, dist=round(r["dist"], 1),
                            height=B.height_class(max_h), max_h=round(max_h, 2),
                            land_in_box=abs(elx) <= 20.16 and eay >= halfL - 16.5,
                            land_lx=round(elx, 1), land_ay=round(eay, 1),
                            land_lane=lane(elx), completed=r["receiver_slot"] != 255,
                            box_atk=atk_box, box_def=def_box, box_def_ex_gk=def_box_ex,
                            shot15=w["shots"], xg15=w["xg"], goal15=w["goals"],
                            shot30=w30["shots"], xg30=w30["xg"]))
    last = frames[-1]
    stat = dict(date=match["date"], opponent=match["opponent"], nojima=nojima,
                goals=[last[nojima]["goals"], last[opp]["goals"]],
                xg=[round(last[nojima]["xg"], 2), round(last[opp]["xg"], 2)],
                fm_corners=[last[nojima]["corners"], last[opp]["corners"]],
                fm_tackles_won=[last[nojima]["tacklesWon"], last[opp]["tacklesWon"]],
                fm_tackles_att=[last[nojima]["tacklesAttempted"], last[opp]["tacklesAttempted"]])
    return dict(gk=gk, back=back, regains=regains, escapes=escapes,
                corners=corners, stat=stat)


def agg_gk(rows):
    out = {}
    for team in ("相手", "ノジマ"):
        v = [r for r in rows if r["team"] == team]
        d = dict(n=len(v))
        for c in ("ショート", "ミドル", "ロング"):
            d[c] = sum(r["dist_class"] == c for r in v)
            d[c + "_pct"] = pct(d[c], len(v))
        d["type24"] = sum(r["type"] == 24 for r in v)
        d["completed"] = sum(r["completed"] for r in v)
        d["press_m_median"] = med([r["press_m"] for r in v])
        for c in ("ショート", "ミドル", "ロング"):
            w = [r for r in v if r["dist_class"] == c]
            d[c + "_detail"] = dict(
                n=len(w), completed=sum(r["completed"] for r in w),
                recovery_nojima=sum(r["recovery"] == "ノジマ" for r in w),
                recovery_opp=sum(r["recovery"] == "相手" for r in w),
                recovery_unknown=sum(r["recovery"] == "不明" for r in w),
                land_lane=dict(collections.Counter(r["land_lane"] for r in w)),
                land_third=dict(collections.Counter(r["land_third"] for r in w)),
                nojima_shot15=sum(r["nojima_shot15"] for r in w),
                nojima_xg15=round(sum(r["nojima_xg15"] for r in w), 3),
                opp_shot15=sum(r["opp_shot15"] for r in w),
                opp_xg15=round(sum(r["opp_xg15"] for r in w), 3),
                press_m_median=med([r["press_m"] for r in w]))
        # プレス距離層別（相手GKのみ意味を持つが両方出す）
        for label, cond in (("press_le10", lambda r: r["press_m"] is not None and r["press_m"] <= 10),
                            ("press_gt10", lambda r: r["press_m"] is not None and r["press_m"] > 10)):
            w = [r for r in v if cond(r)]
            d[label] = dict(n=len(w), long=sum(r["dist_class"] == "ロング" for r in w),
                            long_pct=pct(sum(r["dist_class"] == "ロング" for r in w), len(w)),
                            recovery_nojima=sum(r["recovery"] == "ノジマ" for r in w))
        out[team] = d
    return out


def agg_back(rows):
    out = {}
    for team in ("相手", "ノジマ"):
        v = [r for r in rows if r["team"] == team]
        d = dict(n=len(v),
                 first_dist=dict(collections.Counter(r["first_dist_class"] for r in v)),
                 reached_middle=sum(r["reached_middle"] for r in v),
                 reached_final=sum(r["reached_final"] for r in v),
                 regain_third=dict(collections.Counter(r["regain_third"] for r in v if r["regain_third"])),
                 regain_shot15=sum(r["regain_shot15"] for r in v),
                 regain_xg15=round(sum(r["regain_xg15"] for r in v), 3))
        for c in ("ショート", "ミドル", "ロング", "配球なし"):
            w = [r for r in v if r["first_dist_class"] == c]
            if w:
                d["by_" + c] = dict(
                    n=len(w), reached_middle=sum(r["reached_middle"] for r in w),
                    reached_final=sum(r["reached_final"] for r in w),
                    land_lane=dict(collections.Counter(r["land_lane"] for r in w if r["land_lane"])),
                    regain_shot15=sum(r["regain_shot15"] for r in w),
                    regain_xg15=round(sum(r["regain_xg15"] for r in w), 3))
        out[team] = d
    return out


def agg_regains(rows):
    def one(v):
        return dict(n=len(v), shot15=sum(r["shot15"] for r in v),
                    xg15=round(sum(r["xg15"] for r in v), 3),
                    shot_rate_pct=pct(sum(r["shot15"] > 0 for r in v), len(v)))
    return dict(all=one(rows),
                opp_half=one([r for r in rows if r["opp_half"]]),
                final_third=one([r for r in rows if r["third"] == "ファイナルサード"]),
                middle=one([r for r in rows if r["third"] == "ミドルサード"]),
                own_third=one([r for r in rows if r["third"] == "自陣サード"]),
                by_lane={ln: one([r for r in rows if r["lane"] == ln])
                         for ln in ("中央", "ハーフスペース", "ワイド")})


def agg_escapes(rows):
    def one(v):
        return dict(n=len(v), cross15=sum(r["cross15"] for r in v),
                    cross_any=sum(r["cross15"] > 0 for r in v),
                    cross_any_pct=pct(sum(r["cross15"] > 0 for r in v), len(v)),
                    shot15=sum(r["shot15"] for r in v),
                    xg15=round(sum(r["xg15"] for r in v), 3),
                    xg_per100=round(100 * sum(r["xg15"] for r in v) / len(v), 2) if v else None)
    return dict(by_lane={ln: one([r for r in rows if r["recv_lane"] == ln])
                         for ln in ("中央", "ハーフスペース", "ワイド")},
                wide_by_third={t: one([r for r in rows if r["recv_lane"] == "ワイド"
                                       and r["recv_third"] == t])
                               for t in ("ミドルサード", "自陣サード")},
                wide_by_side={s: one([r for r in rows if r["recv_lane"] == "ワイド"
                                      and r["side"] == s]) for s in ("lx+側", "lx-側")})


def agg_corners(rows):
    def one(v):
        return dict(n=len(v), land_in_box=sum(r["land_in_box"] for r in v),
                    completed=sum(r["completed"] for r in v),
                    shot15=sum(r["shot15"] for r in v),
                    shot_any15=sum(r["shot15"] > 0 for r in v),
                    xg15=round(sum(r["xg15"] for r in v), 3),
                    xg_per=round(sum(r["xg15"] for r in v) / len(v), 3) if v else None,
                    goal15=sum(r["goal15"] for r in v),
                    shot30=sum(r["shot30"] for r in v),
                    xg30=round(sum(r["xg30"] for r in v), 3),
                    box_atk_median=med([r["box_atk"] for r in v]),
                    box_def_ex_gk_median=med([r["box_def_ex_gk"] for r in v]),
                    height=dict(collections.Counter(r["height"] for r in v)),
                    land_lane=dict(collections.Counter(r["land_lane"] for r in v)))
    out = {}
    for team in ("ノジマ", "相手"):
        v = [r for r in rows if r["team"] == team]
        out[team] = dict(all=one(v),
                         direct=one([r for r in v if r["kind"] == "直接"]),
                         short=one([r for r in v if r["kind"] == "ショート等"]),
                         by_height={h: one([r for r in v if r["height"] == h])
                                    for h in ("ローボール", "ミドルボール", "ハイボール")},
                         kickers=dict(collections.Counter(r["kicker"] for r in v if r["kicker"])))
    return out


def main():
    matches = B.collect_matches()
    id2name = {}
    ordered = sorted(matches, key=lambda m: m["date"] != "2029-10-24")
    data = dict(gk=[], back=[], regains=[], escapes=[], corners=[], stats=[])
    for m in ordered:
        r = extract(m, id2name)
        for k in ("gk", "back", "regains", "escapes", "corners"):
            data[k] += r[k]
        data["stats"].append(r["stat"])
        print(m["date"], m["opponent"], "gk", len(r["gk"]), "back", len(r["back"]),
              "regains", len(r["regains"]), "esc", len(r["escapes"]), "corners", len(r["corners"]),
              flush=True)
    data["stats"].sort(key=lambda s: s["date"])

    def subset(rows, mode):
        if mode == "all9":
            return rows
        if mode == "excl_beleza":
            return [r for r in rows if not r["beleze"]]
        return [r for r in rows if r["beleze"]]

    result = dict(
        definitions="press-and-corner-analysis.py docstring参照",
        matches=data["stats"],
        fm_corners_total=dict(nojima=sum(s["fm_corners"][0] for s in data["stats"]),
                              opp=sum(s["fm_corners"][1] for s in data["stats"])),
        fm_tackles_total=dict(nojima_won=sum(s["fm_tackles_won"][0] for s in data["stats"]),
                              nojima_att=sum(s["fm_tackles_att"][0] for s in data["stats"])),
    )
    for mode in ("all9", "excl_beleza", "beleza_only"):
        result[mode] = dict(
            gk=agg_gk(subset(data["gk"], mode)),
            back=agg_back(subset(data["back"], mode)),
            regains=agg_regains(subset(data["regains"], mode)),
            escapes=agg_escapes(subset(data["escapes"], mode)),
            corners=agg_corners(subset(data["corners"], mode)),
        )
    result["detail"] = {k: data[k] for k in ("gk", "back", "regains", "escapes", "corners")}
    (BASE / "press-and-corner-analysis.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("fm_corners_total", "fm_tackles_total")},
                     ensure_ascii=False))
    for mode in ("all9", "excl_beleza"):
        print("==", mode)
        print("GK", json.dumps(result[mode]["gk"], ensure_ascii=False))
        print("BACK", json.dumps(result[mode]["back"], ensure_ascii=False))
        print("REGAINS", json.dumps(result[mode]["regains"], ensure_ascii=False))
        print("ESCAPES", json.dumps(result[mode]["escapes"], ensure_ascii=False))
        print("CORNERS", json.dumps(result[mode]["corners"], ensure_ascii=False))


if __name__ == "__main__":
    main()

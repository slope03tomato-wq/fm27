#!/usr/bin/env python3
"""T-11（旧U-11）回収後の変換の基準線測定（2026-12-11夜 Q-004、測定バックログ2番、ノエル）

問い: コーナーのこぼれを保持し直した後にシュートへ変える変換は、コーナー
固有に細いのか、ファイナルサードで保持し直した局面一般と同じなのか。

設計の正本は unresolved-reports-2026-12-10/U-11.md §1（2026-12-11ユーザー
確定、参謀推奨案）。以下は結果を見る前に固定した操作化であり、結果を見てから
境界・分母・窓を動かさない。感度は感度と明記したものだけを添える。

FORMAT.md 第9節＋ fmlens_metrics.py。xGはシュート単位帰属のみ
（第9節1、assign_shot_xg は daytime-t10-t11 の extract 内）。ボールイベント
＝シュート1〜5／パス7,8,10,11／クロス12,13,15,16／種別24。座標は第9節18:
当該チーム基準 lx+＝左・ay+＝攻撃方向（相手基準は両軸反転の180度回転）。
レーン境界 |lx|<=9.16 中央／<=20.16 ハーフスペース／それ以外ワイド、
サードは縦3分割（ファイナルサード ay > halfL/3）。スロットは第9節13の
2系統（イベント playerSlot はチーム内番号・GKは両軍0＝M.event_gk_slot、
フレーム通し番号のGKは M.frame_gk_slot）。秒数は displayTick 差/4、90分制。

9試合、flags64 のコーナー
自軍49本（全て直接）／相手42本（直接30・ショート等12。鏡像は直接のみを主）。
E1＝蹴った後の最初のボールイベント（同一ピリオド・30秒以内。空中戦等の
接触イベントは含まない）。E1が守備側のパス／クロス／種別24の本をこぼれ発生、
E2＝E1の後の最初のボールイベント（E1から30秒以内）。回収＝E2が攻撃側の本
（自軍27/39本・相手直接10/23本を assert で再現してから先へ進む）。
起点はE2の時刻と地点。E2自体がシュートの本は0秒のシュートとして窓に含める
（基準線側の「最初のボールイベントがシュート」と同じ取り方）。E2が再開
（スローイン／コーナー／FK）の本は母数に残してフラグを付け、感度で外す。
コーナー自体が対象のため回収側はセットプレー除外の例外である。

保持局面は保持表示の連続区間（F-05と
同じ切り方。保持表示の欠け（None）は直前値で埋める。生のまま切ると区間が
欠けのたびに割れて「直前が相手保持」が大半外れることを自己点検で確認した。
ピリオドをまたがない）。直前の区間が相手保持で当該チームが
保持し直した局面のうち、次を全て満たすもの:
(a) 起点＝局面内の当該チームの最初のボールイベント（回収側のE2が攻撃側
の記録イベントであることと物差しを揃える。局面内でそれより前に相手の
ボールイベントがあった局面は件数を診断に残す）があり、その地点が
ファイナルサード内。
(b) 起点フレームがセットプレー除外区間（第9節4、当該チームのコーナー／
FKから次の保持交代まで、こぼれの継続局面込み）の外。コーナーの
こぼれ回収そのものは除外区間の中にあるため基準線へ混ざらない
（接続の明示: 回収側は除外区間の中、基準線側は外。両者は重ならない）。
(c) 起点がスローイン（flags8）でなく、GK配球（イベント playerSlot＝
M.event_gk_slot）でない。キックオフは flags で同定できないが、
キックオフの蹴り出し地点は中央線付近であり「起点がファイナルサード」
の条件で実質入らない（直前区間が相手保持の条件でもピリオド冒頭は
外れる）。この留保は考察に明記する。
一般全体（揃えない基準線）は文脈の併記のみで判定に使わない。

主指標は起点から30秒以内・保持交代の前までの当該チームの
シュートの有無（1本／1局面あたり）とxG（シュート単位帰属）、あわせて
シュート本数／起点。保持交代は保持表示で取る（第9節4の除外区間と同じ
「相手の保持表示が1フレームでも現れる」）。起点時点で保持表示が相手の
場合は、まず当該チームの保持表示が現れるのを待ち、その後に相手表示が
現れたフレームを交代とする（当該チーム表示が窓内に一度も現れなければ
交代なしとして30秒窓のまま数え、件数を明記する）。保持交代を挟んで
30秒以内に出たシュートは件数を分けて併記する。窓の中で新たに得た
コーナー／FK以降のシュートは§1の文面どおり主値に含め、フラグを付けて
感度で除く。旧の「回収27本中6本」（コーナーを蹴った時点から30秒）は
経緯として並べ、主値の代わりに引用しない。

起点のゴールラインからの距離帯3（16.5m以内／
16.5m超26.5m以内／26.5m超でファイナルサード内）×レーン3（中央／
ハーフスペース／ワイド）の最大9層。回収側の層分布を重みに基準線の
変換率を加重する。基準線の局面が無い層の回収は主判定から外して件数を
明記し、E2地点がファイナルサード外の回収は別掲する（主判定の覆う範囲を
必ず書く）。起点でボールよりゴール側にいる相手人数は層に入れず連続量の
併記（GK込みを主、GK除く列も持つ）。相手対照は相手の直接コーナー回収と
相手の基準線で同じ手順を繰り返す（重みは相手回収の層分布）。

回収側の率は Wilson 95%、標準化した
差（回収−基準線）は両側ブートストラップ4000回（seed固定。回収側は主判定の
回収を復元抽出して層の重みも作り直し、基準線側は層ごとに復元抽出。層の
集合は固定。試合内相関は未調整の留保つき）。「コーナー固有に細い」と
言えるのは、点推定が細い向きで、差の95%区間が0を含まず、感度でも向きが
保たれる場合だけ。点推定が並ぶ／上回る場合は「細さは支持されない」と書き、
区間が0を大きくまたぐ場合は「基準線はできた、判定は母数待ち」と正直に
書く。1本で何ポイント動くかと、判定に要る母数の見込み（発生率つき）を添える。
判定・支持度の更新は提案として書き、確定と書かない。決定C維持
（セットプレー委任継続、設定変更を結論にしない）。

(1) 15秒窓、(2) 保持交代を「相手の最初の
ボールイベント」で切る版（第9節3の主物差し側）、(3) 窓内の新規コーナー／FK
以降のシュートを除く版、(4) 再開E2の回収を外す版（該当が無ければその旨）、
(5) ベレーザ2試合除外（自軍）、(6) 距離帯3だけで標準化する版（9層の細りの
確認）、(7) ファイナルサード外の回収も含めた素の変換率（基準線なしの記述）。

回収側・基準線側とも同じ形の行明細を残す: 試合・分・起点の
種類と地点（lx/ay/距離帯/レーン/ゾーン）・ボールよりゴール側の相手人数・
エリア内の両軍人数・最寄り相手距離・窓の結末（保持交代までの秒数・
シュート本数とxG・最初のシュートまでの秒数と地点・エリア到達・交代を
挟んだシュート・窓内セットプレーの有無）。進入の形（T-20の物差し）へ
後から接続できるよう、エリア到達とシュート地点のレーン／距離を持たせる。

出力: t11-baseline-2026-12-11.json（行明細つき）/ -fig1.png / -fig2.png
"""
import bisect, collections, importlib.util, json, math, pathlib, random, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as M  # noqa: E402

def _load_mod(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

D = _load_mod("daytime_t10_t11", BASE / "daytime-t10-t11-2026-12-11.py")
B = D.B
SEED = 20261211
BANDS = ("16.5m以内", "16.5m超26.5m以内", "26.5m超（ファイナルサード内）")

def pct(k, n):
    return round(100 * k / n, 1) if n else None

def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 2) if xs else None

def wilson(k, n, z=1.96):
    if not n:
        return [None, None]
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(100 * max(0, c - h), 1), round(100 * min(1, c + h), 1)]

def rate(k, n):
    return dict(k=k, n=n, pct=pct(k, n), wilson95_pct=wilson(k, n))

def band_of(depth, ay, halfL):
    if ay <= halfL / 3:
        return None
    return BANDS[0] if depth <= 16.5 else BANDS[1] if depth <= 26.5 else BANDS[2]

def type_class(t):
    return ("シュート" if t in M.SHOT_TYPES else "パス" if t in M.PASS_TYPES
            else "クロス" if t in M.CROSS_TYPES else "クリア等（種別24）")

# ------------------------------------------------------------ 窓の結末（両側共通）
def window_outcome(ctx, team, origin, sgn):
    frames, rows, halfL = ctx["frames"], ctx["rows"], ctx["halfL"]
    opp = "away" if team == "home" else "home"
    oi = origin["frame_idx"]; of = frames[oi]
    seen_own = of["_poss"] == team
    origin_poss = of["_poss"]
    change_i, j = None, oi
    while (j + 1 < len(frames) and frames[j + 1]["period"] == of["period"]
           and frames[j + 1]["displayTick"] - of["displayTick"] <= 120):
        j += 1
        if frames[j]["_poss"] == team:
            seen_own = True
        elif frames[j]["_poss"] == opp and seen_own:
            change_i = j; break
    end_i = j
    change_disp = frames[change_i]["displayTick"] if change_i is not None else None
    ball = [r for r in rows if r["type"] in M.BALL_TYPES and r["period"] == origin["period"]
            and 0 <= r["disp"] - origin["disp"] <= 120 and r["tick"] >= origin["tick"]]
    opp_ev = next((r for r in ball if r["team"] == opp and r["tick"] > origin["tick"]), None)
    sp_ev = next((r for r in ball if r["team"] == team and r["tick"] > origin["tick"]
                  and r["flags"] & (M.CORNER_BIT | M.FK_BIT)), None)
    shots = [r for r in ball if r["team"] == team and r["type"] in M.SHOT_TYPES]

    def pick(sec=30, cut_disp=change_disp, cut_tick=None, before_sp=False):
        out = []
        for s in shots:
            if s["disp"] - origin["disp"] > sec * 4:
                continue
            if cut_disp is not None and s["disp"] >= cut_disp:
                continue
            if cut_tick is not None and s["tick"] >= cut_tick:
                continue
            if before_sp and sp_ev is not None and s["tick"] >= sp_ev["tick"]:
                continue
            out.append(s)
        return out

    def summ(ss):
        return dict(shot_any=bool(ss), shots=len(ss),
                    xg=round(sum(s.get("_xg") or 0.0 for s in ss), 4))

    main = pick()
    after_change = [s for s in shots if change_disp is not None and s["disp"] >= change_disp]
    first = main[0] if main else None
    scan_end = first["frame_idx"] if first else (change_i - 1 if change_i else end_i)
    box_arr = any(M.in_box(sgn * frames[k]["_ball"][0], sgn * frames[k]["_ball"][1], halfL)
                  for k in range(oi, max(oi, scan_end) + 1))
    if first and M.in_box(sgn * first["lx"], sgn * first["ay"], halfL):
        box_arr = True
    return dict(
        origin_possession_display=("当該チーム" if origin_poss == team else
                                   "相手" if origin_poss == opp else str(origin_poss)),
        own_display_seen=bool(seen_own),
        possession_change_sec=(round((change_disp - origin["disp"]) / 4, 2)
                               if change_disp is not None else None),
        opp_first_ball_event_sec=(round((opp_ev["disp"] - origin["disp"]) / 4, 2)
                                  if opp_ev else None),
        new_setpiece_in_window=bool(sp_ev),
        main30=summ(main),
        main15=summ(pick(sec=15)),
        event_cut30=summ(pick(cut_disp=None, cut_tick=opp_ev["tick"] if opp_ev else None)),
        before_setpiece30=summ(pick(before_sp=True)),
        no_cut30=summ(pick(cut_disp=None)),
        shots_after_change30=len(after_change),
        xg_after_change30=round(sum(s.get("_xg") or 0.0 for s in after_change), 4),
        first_shot_sec=round((first["disp"] - origin["disp"]) / 4, 2) if first else None,
        first_shot_lx=round(sgn * first["lx"], 1) if first else None,
        first_shot_depth_m=round(halfL - sgn * first["ay"], 1) if first else None,
        first_shot_lane=M.lane_of(sgn * first["lx"]) if first else None,
        first_shot_in_box=(bool(M.in_box(sgn * first["lx"], sgn * first["ay"], halfL))
                           if first else None),
        first_shot_xg=(first.get("_xg") if first else None),
        box_arrival_in_window=bool(box_arr),
        shots_detail=[dict(sec=round((s["disp"] - origin["disp"]) / 4, 2),
                           xg=s.get("_xg"), lx=round(sgn * s["lx"], 1),
                           depth_m=round(halfL - sgn * s["ay"], 1), flags=s["flags"],
                           after_change=bool(change_disp is not None and s["disp"] >= change_disp),
                           at_or_after_new_setpiece=bool(sp_ev and s["tick"] >= sp_ev["tick"]))
                      for s in shots])

def origin_context(ctx, team, origin, sgn):
    frames, halfL, halfW = ctx["frames"], ctx["halfL"], ctx["halfW"]
    opp = "away" if team == "home" else "home"
    lx, ay = sgn * origin["lx"], sgn * origin["ay"]
    depth = halfL - ay
    f = frames[origin["frame_idx"]]
    goal_side = goal_side_ex = box_atk = box_def = 0
    nearest = None
    for v in f["_pos"].values():
        px, py = sgn * v[0], sgn * v[1]
        if v[2] == opp:
            if py > ay:
                goal_side += 1
                if v[4] != M.frame_gk_slot(opp):
                    goal_side_ex += 1
            d = math.hypot(px - lx, py - ay)
            nearest = d if nearest is None else min(nearest, d)
            if M.in_box(px, py, halfL):
                box_def += 1
        elif v[2] == team and M.in_box(px, py, halfL):
            box_atk += 1
    band = band_of(depth, ay, halfL)
    return dict(
        origin_lx=round(lx, 1), origin_ay=round(ay, 1), origin_depth_m=round(depth, 1),
        origin_lane=M.lane_of(lx), origin_side=M.side_of(lx),
        origin_third=M.third_of(ay, halfL),
        origin_zone=D.zone_atk(lx, ay, halfL, halfW),
        distance_band=band,
        layer=(f"{band}×{M.lane_of(lx)}" if band else None),
        origin_type=origin["type"], origin_type_class=type_class(origin["type"]),
        origin_flags=origin["flags"], origin_player=origin["player"] or None,
        opponents_goal_side=goal_side, opponents_goal_side_ex_gk=goal_side_ex,
        box_atk_at_origin=box_atk, box_def_at_origin=box_def,
        nearest_opp_m=round(nearest, 2) if nearest is not None else None)

# ------------------------------------------------------------ 回収側
def recoveries(ctx):
    rows = ctx["rows"]
    ball = [r for r in rows if r["type"] in M.BALL_TYPES]
    out, diag = [], collections.Counter()
    for c in rows:
        if not (c["flags"] & M.CORNER_BIT):
            continue
        team = c["team"]; sgn = 1 if team == ctx["nojima"] else -1
        kind = "直接" if c["type"] in M.CROSS_TYPES else "ショート等"
        side = "ノジマ" if team == ctx["nojima"] else "相手"
        diag[f"{side}_{kind}"] += 1
        after = [r for r in ball if r["tick"] > c["tick"] and r["period"] == c["period"]
                 and 0 < r["disp"] - c["disp"] <= 120]
        if not after:
            continue
        e1 = after[0]
        if e1["team"] == team or e1["type"] in M.SHOT_TYPES:
            continue
        diag[f"{side}_{kind}_こぼれ"] += 1
        e2 = M.first_ball_event(ball, e1["tick"], e1["period"], e1["disp"], within_sec=30)
        if e2 is None:
            continue
        diag[f"{side}_{kind}_E2あり"] += 1
        if e2["team"] != team:
            continue
        diag[f"{side}_{kind}_回収"] += 1
        old30 = [r for r in after if r["team"] == team and r["type"] in M.SHOT_TYPES]
        row = dict(kind_row="コーナーのこぼれ回収", team=side, corner_kind=kind,
                   date=c["date"], opponent=c["opponent"], beleza=c["beleza"],
                   minute=round(e2["disp"] / 240, 1), period=c["period"],
                   corner_minute=round(c["disp"] / 240, 1),
                   e1_type_class=type_class(e1["type"]),
                   e1_sec_from_corner=round((e1["disp"] - c["disp"]) / 4, 2),
                   e2_sec_from_e1=round((e2["disp"] - e1["disp"]) / 4, 2),
                   e2_sec_from_corner=round((e2["disp"] - c["disp"]) / 4, 2),
                   e2_restart=bool(e2["flags"] & (M.THROW_BIT | M.CORNER_BIT | M.FK_BIT)),
                   spill_land_zone=D.zone_atk(sgn * e1["elx"], sgn * e1["eay"],
                                              ctx["halfL"], ctx["halfW"]),
                   old_corner_origin_shot30=bool(old30),
                   old_corner_origin_shots30=len(old30),
                   old_corner_origin_xg30=round(sum(s.get("_xg") or 0 for s in old30), 4))
        row.update(origin_context(ctx, team, e2, sgn))
        row.update(window_outcome(ctx, team, e2, sgn))
        out.append(row)
    return out, diag

# ------------------------------------------------------------ 基準線側
def baseline(ctx, team, side):
    frames, rows, halfL = ctx["frames"], ctx["rows"], ctx["halfL"]
    opp = "away" if team == "home" else "home"
    sgn = 1 if team == ctx["nojima"] else -1
    segs, start = [], 0
    for i in range(1, len(frames) + 1):
        if (i == len(frames) or frames[i]["_poss"] != frames[start]["_poss"]
                or frames[i]["period"] != frames[start]["period"]):
            segs.append((start, i - 1)); start = i
    idx = [r["frame_idx"] for r in rows]
    intervals = M.setpiece_exclusion_intervals(
        frames, team, [r for r in rows if r["team"] == team],
        per_key="period", poss_key="_poss", idx_key="frame_idx")
    out, diag = [], collections.Counter()
    for si, (s, e) in enumerate(segs):
        if frames[s]["_poss"] != team:
            continue
        diag["当該チーム保持局面"] += 1
        prev = (frames[segs[si - 1][0]]["_poss"]
                if si > 0 and frames[segs[si - 1][0]]["period"] == frames[s]["period"] else None)
        if prev != opp:
            diag["除外_直前が相手保持でない"] += 1; continue
        seg = rows[bisect.bisect_left(idx, s):bisect.bisect_right(idx, e)]
        ball = [r for r in seg if r["type"] in M.BALL_TYPES]
        own = [r for r in ball if r["team"] == team]
        if not own:
            diag["除外_局面内に当該チームのボールイベントなし"] += 1; continue
        o = own[0]
        if sgn * o["ay"] <= halfL / 3:
            diag["除外_起点がファイナルサード外"] += 1; continue
        diag["起点ファイナルサード"] += 1
        if any(lo <= o["frame_idx"] <= hi for lo, hi, _, _ in intervals):
            diag["除外_セットプレー除外区間の中"] += 1; continue
        if o["flags"] & M.THROW_BIT:
            diag["除外_スローイン起点"] += 1; continue
        if o["slot"] == M.event_gk_slot:
            diag["除外_GK配球起点"] += 1; continue
        diag["基準線に採用"] += 1
        row = dict(kind_row="基準線（ファイナルサードで保持し直した局面）", team=side,
                   date=ctx["date"], opponent=ctx["opponent"],
                   beleza=ctx["date"] in M.BELEZA_DATES,
                   minute=round(o["disp"] / 240, 1), period=o["period"],
                   segment_start_minute=round(frames[s]["displayTick"] / 240, 1),
                   segment_duration_display_sec=round(
                       (frames[e]["displayTick"] - frames[s]["displayTick"]) / 4, 2),
                   wait_to_first_ball_event_sec=round(
                       (o["disp"] - frames[s]["displayTick"]) / 4, 2),
                   opp_ball_event_before_origin=bool(ball and ball[0]["tick"] < o["tick"]),
                   score_diff=frames[s][team]["goals"] - frames[s][opp]["goals"])
        row.update(origin_context(ctx, team, o, sgn))
        row.update(window_outcome(ctx, team, o, sgn))
        out.append(row)
    return out, diag

# ------------------------------------------------------------ 集計・標準化
def block(rs, key="main30"):
    n = len(rs)
    if not n:
        return dict(n=0)
    return dict(
        n=n, shot_any=rate(sum(r[key]["shot_any"] for r in rs), n),
        shots_total=sum(r[key]["shots"] for r in rs),
        shots_per=round(sum(r[key]["shots"] for r in rs) / n, 3),
        xg_total=round(sum(r[key]["xg"] for r in rs), 4),
        xg_per=round(sum(r[key]["xg"] for r in rs) / n, 4),
        box_arrival=rate(sum(r["box_arrival_in_window"] for r in rs), n),
        opponents_goal_side_median=med([r["opponents_goal_side"] for r in rs]),
        opponents_goal_side_mean=round(statistics.mean(r["opponents_goal_side"] for r in rs), 2),
        box_def_median=med([r["box_def_at_origin"] for r in rs]),
        box_atk_median=med([r["box_atk_at_origin"] for r in rs]),
        nearest_opp_median_m=med([r["nearest_opp_m"] for r in rs]),
        origin_depth_median_m=med([r["origin_depth_m"] for r in rs]),
        possession_change_median_sec=med([r["possession_change_sec"] for r in rs]),
        no_change_n=sum(r["possession_change_sec"] is None for r in rs),
        shots_after_change30=sum(r["shots_after_change30"] for r in rs),
        new_setpiece_in_window_n=sum(r["new_setpiece_in_window"] for r in rs),
        first_shot_sec_median=med([r["first_shot_sec"] for r in rs]),
        origin_type_class=dict(collections.Counter(r["origin_type_class"] for r in rs)))

def standardized(rec, base, key="main30", layer_key="layer", boot=4000):
    bl = collections.defaultdict(list)
    for r in base:
        if r[layer_key]:
            bl[r[layer_key]].append(r)
    inside = [r for r in rec if r[layer_key] and bl.get(r[layer_key])]
    outside_ft = [r for r in rec if not r[layer_key]]
    no_base = [r for r in rec if r[layer_key] and not bl.get(r[layer_key])]
    layers = sorted({r[layer_key] for r in inside})

    def est(rec_s, base_by_layer):
        if not rec_s:
            return None
        w = collections.Counter(r[layer_key] for r in rec_s)
        vals = {}
        for metric, f in (("shot_any", lambda r: 1.0 if r[key]["shot_any"] else 0.0),
                          ("shots", lambda r: float(r[key]["shots"])),
                          ("xg", lambda r: r[key]["xg"])):
            r_own = statistics.mean(f(r) for r in rec_s)
            r_base = sum(w[l] / len(rec_s) * statistics.mean(f(x) for x in base_by_layer[l])
                         for l in w if base_by_layer.get(l))
            vals[metric] = (r_own, r_base, r_own - r_base)
        return vals

    point = est(inside, bl)
    rng = random.Random(SEED)
    diffs = collections.defaultdict(list); base_vals = collections.defaultdict(list)
    if boot and inside:
        for _ in range(boot):
            rec_s = [rng.choice(inside) for _ in inside]
            bl_s = {l: [rng.choice(bl[l]) for _ in bl[l]] for l in layers}
            for m, (_, b, d) in est(rec_s, bl_s).items():
                diffs[m].append(d); base_vals[m].append(b)

    def ci(xs, scale=1, nd=3):
        if not xs:
            return None
        xs = sorted(xs)
        return [round(scale * xs[int(0.025 * len(xs))], nd),
                round(scale * xs[min(len(xs) - 1, int(0.975 * len(xs)))], nd)]

    out = dict(
        window=key, layer_key=layer_key,
        recovery_total=len(rec), recovery_in_main=len(inside),
        recovery_outside_final_third=len(outside_ft),
        recovery_layer_without_baseline=len(no_base),
        baseline_total=len(base),
        baseline_in_used_layers=sum(len(bl[l]) for l in layers),
        layers={l: dict(recovery_n=sum(r[layer_key] == l for r in inside),
                        baseline_n=len(bl[l]),
                        recovery=block([r for r in inside if r[layer_key] == l], key),
                        baseline=block(bl[l], key)) for l in layers},
        all_layers_baseline_n={l: len(bl[l]) for l in sorted(bl)},
        recovery_main=block(inside, key),
        recovery_outside_final_third_block=block(outside_ft, key) if outside_ft else None,
        baseline_general_unadjusted=block(base, key))
    if point:
        out["standardized"] = dict(
            shot_any_pct=dict(
                recovery=round(100 * point["shot_any"][0], 1),
                baseline=round(100 * point["shot_any"][1], 1),
                diff_pt=round(100 * point["shot_any"][2], 1),
                baseline_ci95_pct=ci(base_vals["shot_any"], 100, 1),
                diff_ci95_pt=ci(diffs["shot_any"], 100, 1),
                diff_le_zero_share=(round(sum(d <= 0 for d in diffs["shot_any"])
                                          / len(diffs["shot_any"]), 3)
                                    if diffs["shot_any"] else None)),
            shots_per=dict(recovery=round(point["shots"][0], 3),
                           baseline=round(point["shots"][1], 3),
                           diff=round(point["shots"][2], 3),
                           diff_ci95=ci(diffs["shots"])),
            xg_per=dict(recovery=round(point["xg"][0], 4),
                        baseline=round(point["xg"][1], 4),
                        diff=round(point["xg"][2], 4),
                        baseline_ci95=ci(base_vals["xg"], 1, 4),
                        diff_ci95=ci(diffs["xg"], 1, 4)),
            expected_shot_corners_under_baseline=round(point["shot_any"][1] * len(inside), 2),
            expected_xg_under_baseline=round(point["xg"][1] * len(inside), 4),
            one_corner_pt=round(100 / len(inside), 1) if inside else None,
            bootstrap_n=boot, seed=SEED)
    return out

def main():
    matches = B.collect_matches()
    ordered = sorted(matches, key=lambda m: m["date"] != "2029-10-24")
    id2name, rec, base_own, base_opp = {}, [], [], []
    diag_c = collections.Counter(); diag_base = collections.Counter(); diag_b_own = collections.Counter()
    BASELINE_DATES = {"2029-08-26","2029-09-01","2029-09-16","2029-09-22","2029-09-26","2029-10-07","2029-10-13","2029-10-20","2029-10-24"}  # Q-147当日分
    diag_b_opp = collections.Counter(); diags = []
    for m in ordered:
        ctx = D.extract(m, id2name)
        cur = None
        for f in ctx["frames"]:  # F-05と同じ: 保持表示の欠けは直前値で埋める
            if f["possession"] is not None:
                cur = f["possession"]
            f["_poss"] = cur
        r, dc = recoveries(ctx); rec += r; diag_c += dc
        if ctx["date"] in BASELINE_DATES:
            diag_base += dc
        b, db = baseline(ctx, ctx["nojima"], "ノジマ"); base_own += b; diag_b_own += db
        b2, db2 = baseline(ctx, ctx["opp"], "相手"); base_opp += b2; diag_b_opp += db2
        diags.append(dict(date=ctx["date"], opponent=ctx["opponent"], xg_diag=ctx["xg_diag"]))
        print(ctx["date"], "rec", len(rec), "base_own", len(base_own),
              "base_opp", len(base_opp), flush=True)
        del ctx
    own = [r for r in rec if r["team"] == "ノジマ"]
    opp = [r for r in rec if r["team"] == "相手" and r["corner_kind"] == "直接"]
    assert diag_base["ノジマ_直接"] == 49 and diag_base["相手_直接"] == 30 and diag_base["相手_ショート等"] == 12, diag_base
    assert diag_base["ノジマ_直接_こぼれ"] == 43 and diag_base["ノジマ_直接_E2あり"] == 39 and len([r for r in own if r["date"] in BASELINE_DATES]) == 27, diag_base
    assert diag_base["相手_直接_こぼれ"] == 26 and diag_base["相手_直接_E2あり"] == 23 and len([r for r in opp if r["date"] in BASELINE_DATES]) == 10, diag_base
    assert sum(r["old_corner_origin_shot30"] for r in own if r["date"] in BASELINE_DATES) == 6
    assert not any(r["layer"] is None for r in base_own + base_opp)

    main_own = standardized(own, base_own)
    main_opp = standardized(opp, base_opp)
    sens = dict(
        window15=standardized(own, base_own, key="main15", boot=2000),
        event_cut30=standardized(own, base_own, key="event_cut30", boot=2000),
        before_new_setpiece30=standardized(own, base_own, key="before_setpiece30", boot=2000),
        no_cut30=standardized(own, base_own, key="no_cut30", boot=2000),
        distance_band_only=standardized(own, base_own, layer_key="distance_band", boot=2000),
        excl_beleza=standardized([r for r in own if not r["beleza"]],
                                 [r for r in base_own if not r["beleza"]], boot=2000),
        restart_e2_n=sum(r["e2_restart"] for r in own),
        restart_e2_note="再開E2が0本なら感度(4)は主値と同一",
        recovery_all_27_raw=block(own),
        recovery_all_27_by_third={t: block([r for r in own if r["origin_third"] == t])
                                  for t in sorted({r["origin_third"] for r in own})})
    n_main = main_own["recovery_in_main"]
    w = main_own["recovery_main"]["shot_any"]["wilson95_pct"]
    power = dict(
        recovery_per_match=round(len(own) / 9, 2),
        main_recovery_per_match=round(n_main / 9, 2),
        one_corner_pt_main=round(100 / n_main, 1) if n_main else None,
        wilson_width_pt_now=(round(w[1] - w[0], 1) if w[0] is not None else None),
        note="同じ発生率で約9試合で主判定の母数が2倍になるが、区間幅は約1/√2にしか縮まない")
    out = dict(
        scope=dict(matches=9, dates=sorted(m["date"] for m in matches),
                   beleza_dates=sorted(M.BELEZA_DATES), xg_diagnostics=diags,
                   definition="本スクリプト冒頭（結果を見る前に固定）。正本はU-11.md §1"
                              "（2026-12-11ユーザー確定）＋FORMAT.md第9節"),
        reproduction=dict(corner_chain=dict(diag_c),
                          own_recovery_n=len(own), opp_direct_recovery_n=len(opp),
                          old_corner_origin_shot30_of_27=sum(
                              r["old_corner_origin_shot30"] for r in own),
                          expected="自軍49（直接）こぼれ43・E2あり39・回収27、"
                                   "相手直接30 こぼれ26・E2あり23・回収10、相手ショート等12、"
                                   "旧窓（コーナー起点30秒）で回収27本中6本"),
        baseline_diagnostics=dict(own=dict(diag_b_own), opp=dict(diag_b_opp)),
        own_main=main_own, opp_contrast=main_opp,
        own_sensitivities=sens, power=power,
        own_recovery_detail=own, opp_direct_recovery_detail=opp,
        own_baseline_detail=base_own, opp_baseline_detail=base_opp)
    (BASE / "t11-baseline-2026-12-11.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1))
    figures(out)
    for label, x in (("OWN", main_own), ("OPP", main_opp)):
        print(label, json.dumps({k: x[k] for k in
              ("recovery_total", "recovery_in_main", "recovery_outside_final_third",
               "recovery_layer_without_baseline", "baseline_total",
               "baseline_in_used_layers", "standardized")}, ensure_ascii=False))
        print(label, "recovery_main", json.dumps(x["recovery_main"], ensure_ascii=False))
        print(label, "baseline_general",
              json.dumps(x["baseline_general_unadjusted"], ensure_ascii=False))
        print(label, "outside",
              json.dumps(x["recovery_outside_final_third_block"], ensure_ascii=False))
        print(label, "layers", json.dumps(
            {l: (v["recovery_n"], v["baseline_n"], v["recovery"]["shot_any"],
                 v["baseline"]["shot_any"], v["recovery"]["xg_per"], v["baseline"]["xg_per"])
             for l, v in x["layers"].items()}, ensure_ascii=False))
    print("diag own", dict(diag_b_own)); print("diag opp", dict(diag_b_opp))
    print("power", power)
    for k, v in sens.items():
        if isinstance(v, dict) and "standardized" in v:
            print("SENS", k, v["recovery_in_main"], v["baseline_total"],
                  json.dumps(v["standardized"]["shot_any_pct"], ensure_ascii=False),
                  json.dumps(v["standardized"]["xg_per"], ensure_ascii=False))

# ------------------------------------------------------------ 図
def figures(out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
        if pathlib.Path(p).exists():
            font_manager.fontManager.addfont(p)
            plt.rcParams["font.family"] = font_manager.FontProperties(fname=p).get_name()
            break
    plt.rcParams["axes.unicode_minus"] = False
    o, q = out["own_main"], out["opp_contrast"]
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.4))
    for ax, x, title in ((axes[0], o, "ノジマ"), (axes[1], q, "相手（直接コーナーのみ）")):
        s = x["standardized"]["shot_any_pct"]; g = x["baseline_general_unadjusted"]
        rm = x["recovery_main"]["shot_any"]
        labels = [f"コーナーのこぼれ回収\n（主判定 {rm['k']}/{rm['n']}本）",
                  f"基準線・位置を揃えて標準化\n（{x['baseline_in_used_layers']}局面）",
                  f"基準線・一般全体（併記のみ）\n（{g['shot_any']['k']}/{g['n']}局面）"]
        vals = [s["recovery"], s["baseline"], g["shot_any"]["pct"]]
        errs = [[vals[0] - rm["wilson95_pct"][0], vals[1] - s["baseline_ci95_pct"][0],
                 vals[2] - g["shot_any"]["wilson95_pct"][0]],
                [rm["wilson95_pct"][1] - vals[0], s["baseline_ci95_pct"][1] - vals[1],
                 g["shot_any"]["wilson95_pct"][1] - vals[2]]]
        ax.bar(range(3), vals, color=["#c0392b", "#2471a3", "#aab7b8"], width=0.62)
        ax.errorbar(range(3), vals, yerr=errs, fmt="none", ecolor="#2c3e50", capsize=5, lw=1.4)
        for i, v in enumerate(vals):
            ax.text(i, v + 1.5, f"{v}%", ha="center", fontsize=12, fontweight="bold")
        ax.set_xticks(range(3)); ax.set_xticklabels(labels, fontsize=9.5)
        ax.set_ylim(0, max(75, max(vals) * 1.6)); ax.grid(axis="y", alpha=0.3)
        ax.set_title(f"{title}\n差（回収−基準線）{s['diff_pt']:+}ポイント"
                     f"  95%区間 {s['diff_ci95_pt']}", fontsize=11.5)
        ax.set_ylabel("起点から30秒以内・保持交代前にシュートのあった割合（%）", fontsize=10)
        thin = [(l, v) for l, v in x["layers"].items() if v["baseline_n"] <= 1]
        if thin:
            ax.text(0.02, 0.96, "注意: " + "／".join(
                        f"{l}は基準線{v['baseline_n']}局面（回収{v['recovery_n']}本分の重み）"
                        for l, v in thin),
                    transform=ax.transAxes, fontsize=8.5, va="top", color="#922b21")
    fig.suptitle("T-11 回収後の変換: こぼれ回収 対 ファイナルサードで保持し直した局面の基準線\n"
                 "距離帯3×レーン3で開始位置を揃えた標準化（U-11.md §1確定）。"
                 "誤差棒は回収・一般全体がWilson 95%、標準化した基準線がブートストラップ95%",
                 fontsize=11.5)
    fig.tight_layout(rect=(0, 0, 1, 0.90))
    fig.savefig(BASE / "t11-baseline-2026-12-11-fig1.png", dpi=160); plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 6.6), sharey=True)
    halfL, halfW = 50.325, 34.3125
    for ax, rs, bs, title in (
            (axes[0], out["own_recovery_detail"], out["own_baseline_detail"], "ノジマ"),
            (axes[1], out["opp_direct_recovery_detail"], out["opp_baseline_detail"], "相手")):
        ax.set_facecolor("#eaf4ea")
        for y in (halfL / 3, halfL - 26.5, halfL - 16.5, halfL):
            ax.axhline(y, color="#7f8c8d", lw=1, ls="--" if y < halfL else "-")
        for xv in (-20.16, -9.16, 9.16, 20.16):
            ax.axvline(xv, color="#bdc3c7", lw=0.8, ls=":")
        ax.add_patch(plt.Rectangle((-20.16, halfL - 16.5), 40.32, 16.5,
                                   fill=False, ec="#2c3e50", lw=1.4))
        ax.scatter([-r["origin_lx"] for r in bs], [r["origin_ay"] for r in bs],
                   s=22, c="#2471a3", alpha=0.45, label=f"基準線の起点（{len(bs)}局面）")
        hit = [r for r in rs if r["main30"]["shot_any"]]
        miss = [r for r in rs if not r["main30"]["shot_any"]]
        ax.scatter([-r["origin_lx"] for r in miss], [r["origin_ay"] for r in miss],
                   s=95, marker="x", c="#c0392b", lw=1.8,
                   label=f"こぼれ回収・シュートなし（{len(miss)}本）")
        ax.scatter([-r["origin_lx"] for r in hit], [r["origin_ay"] for r in hit],
                   s=130, marker="o", facecolors="none", edgecolors="#c0392b", lw=2.2,
                   label=f"こぼれ回収・30秒内シュートあり（{len(hit)}本）")
        ax.set_xlim(-halfW - 2, halfW + 2); ax.set_ylim(0, halfL + 4)
        ax.set_xlabel("左 ←  横位置（m）  → 右", fontsize=10)
        ax.set_title(f"{title}（攻撃↑）", fontsize=12)
        ax.legend(fontsize=9, loc="lower left"); ax.grid(alpha=0.2)
        ax.text(0, halfL + 1.2, "ゴール", ha="center", fontsize=10)
        ax.text(-halfW, halfL / 3 + 0.6, "ファイナルサードの線", fontsize=8.5, color="#555555")
    axes[0].set_ylabel("縦位置 ay（m、攻撃方向が上）", fontsize=10)
    fig.suptitle("起点の地点: こぼれ回収はE2（最初の記録イベント）、基準線は局面内の最初のボールイベント\n"
                 "破線はゴールラインから26.5m・16.5mとファイナルサードの線、点線はレーン境界9.16m・20.16m"
                 "（主判定はファイナルサード内の回収だけ）", fontsize=11.5)
    fig.tight_layout(rect=(0, 0, 1, 0.91))
    fig.savefig(BASE / "t11-baseline-2026-12-11-fig2.png", dpi=160); plt.close(fig)

if __name__ == "__main__":
    main()

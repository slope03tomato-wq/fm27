#!/usr/bin/env python3
"""T-20（新規、2026-12-10）: ペナルティエリアへ「どのように入れたか」が
xGを決めている要素として大きいのか。5W1Hで集計する。

問い: T-07で「崩しの入口（ファイナルサードへ入ったレーン）が違っても
エリア到達率はほぼ変わらない」ことが分かり、ユーザーは入口をあまり
気にする必要がないと結論した。その代わり、エリアへどのように入れたか
（誰が・何で・どこへ・いつ・なぜ・どういう体勢で）が、その先のxGを
決めている要素として大きいのかを検証する。

母数と定義（集計前に固定。T-07オープンプレー数え直しと同一の土台）:
  .fmlens 9試合（2029-08-26〜2029-10-24）、ノジマ保持局面。
  セットプレー除外は t07-open-play-recount-2026-12-10.py の定義を
  そのまま再利用する（同ファイルの集計部より前を読み込み、Match /
  split_open_play / segment_row を使う。同ファイル自体は編集しない）:
  保持局面の中に自チームのコーナー（flags bit6=64）またはFK
  （flags bit4=16、直接シュート含む）が現れた時点で局面を切り、
  セットプレーより前の部分だけをオープンプレー局面として残す。
  スローイン・GK配球・キックオフは除外しない。
  主母数: オープンプレー局面のうちファイナルサード到達局面で、
  さらに「弾道を除いたエリア到達」＝最初のシュートより前のフレームで
  ボールがエリア内（bay >= halfL-16.5 かつ |blx| <= 20.16）に入ったか、
  最初のシュート自体がエリア内だった局面。1局面=1行で、局面の
  「最初の」エリア進入について5W1Hを測る。
  xG: シュート1本ごとに累積xGの段差を帰属させた局面合計（再集計と同一）。
  進入が最初のシュートより前にあるため、局面xGは進入の「先」の結果である。
  レーン: 中央 |lx|<=9.16m、ハーフスペース <=20.16m、ワイド >20.16m。
  ポケット: ハーフスペースかつペナルティエリア内。

5W1Hの測り方:
  What（何で）: 進入フレームで進行中だった自軍の供給イベント。
    パス（種別7/8/10/11）／クロス（種別12/13/15/16、蹴ったレーン別）／
    スローイン（flags bit3）／供給イベントなし。供給なしは、進入瞬間に
    最も近い自軍選手がボールから2.0m以内なら「運び（ドリブル）」、
    2.0m超なら「こぼれ・その他（保持者不明）」。
    「受け手あり／なし」は供給イベントの受け手記録の有無。これは
    選択の時点では決まっていない「供給が通ったかどうか」を含むため、
    選択時点の方法（パス／クロス／運び／こぼれ）と、結果込みの細分を
    常に分けて出す。
  Who（誰が）: 出し手（供給イベントの選手）と進入者（受け手。運びは
    保持者＝ボールに最も近い自軍選手）。受け手なしの供給とこぼれには
    進入者がいない。名前は浦和戦メンバー表＋クロス台帳の選手IDで同定。
  How（どういう体勢で）: 進入者について、ボールがエリアの線を越えた
    瞬間（進入フレーム）の速度と身体の向き。速度はfmlensのspeed
    フィールド（cm/s推定をm/sへ換算。単位の公式明記は未確認）で、
    2.0m/s未満=静止〜歩き、2.0〜4.5=ジョグ〜走り、4.5超=高速で走行。
    向きはangle（身体の向き）と、進入者からゴール中央への方向との
    角度で、45度以内=前向き、45〜135度=横向き、135度超=後ろ向き。
    感度として「受けた瞬間（供給完了フレーム）」の速度・向きも出す。
    angle保持パーサーはspeedを捨てているため、本スクリプトは
    パーサー本文の2か所（フルスナップショットと差分フレーム）を
    メモリ上で置換してspeedを p[7] に保持させる（元ファイルは不変。
    置換が1か所ずつでなければ停止する）。
  Where（どこへ）: 進入点（左ポケット／中央エリア／右ポケット、
    手前側の線からか側面の線からか）、最初のシュートまでの経路
    （ポケットのみ／ポケットから中央へ／中央のみ／中央からポケットへ）、
    受けた場所の深さ（ゴールラインから6m以内／6〜11m／11〜16.5m／
    エリア外）。進入点そのものは定義上エリアの線のすぐ内側なので、
    深さは受けた場所で測る。
  When（いつ）: ファイナルサード入口から進入までの秒数（5秒以内／
    5〜15秒／15秒超）、保持開始からの秒数（10秒以内／10〜25秒／25秒超）、
    局面の開始サードと速さによるトランジション寄り／保持の別、試合時間。
  Why（なぜその形か）: 進入瞬間のエリア内人数（自軍・相手ともGK除く）、
    人数差、相手守備ラインの高さ（GK除く4人目に深い相手のゴールライン
    からの距離）、進入者への最寄り相手距離、スコア状態。

核心の検証:
  軸ごとに「xGのばらつきの何%をその軸の分類で説明できるか」
  （eta2＝分類ごとの平均の違いが占める割合。分類が多いほど見かけが
  大きくなるため、分類数で割り引いたomega2と、ラベルを無作為に
  入れ替えた並べ替え検定のp値も併記）を出し、入口レーンと進入方法を
  同じ物差しで比べる。あわせて (1) 入口×方法のクロス表、
  (2) 方法の構成を全体にそろえた入口別の標準化xG（とその逆）、
  (3) 入口だけ／方法だけ／両方の回帰（R2と増分。増分のp値は
  もう一方の層の中でラベルを並べ替える条件付き並べ替え検定）。
  xGは大半が0の偏った量で、局面は試合内に固まっているため、p値は
  目安であり、断定の強さは母数に見合わせる。

出力: t20-box-entry-method-2026-12-10.json（表＋明細）
再実行: python3 t20-box-entry-method-2026-12-10.py（9試合解析に数分）
"""
import collections, csv, itertools, json, math, pathlib, random, statistics, sys, types

import numpy as np

BASE = pathlib.Path(__file__).resolve().parent

# ---------------------------------------------------- speed保持パーサー（メモリ上のみ）
_parser_path = BASE / "data/2029-30/angle-ledger/build_cross_ledger.py"
_src = _parser_path.read_text(encoding="utf-8")
_patches = [
    ("x = r.i16() / 100; y = r.i16() / 100; r.varuint(); ang = r.varuint()",
     "x = r.i16() / 100; y = r.i16() / 100; spd = r.varuint(); ang = r.varuint()"),
    ("p = [slot, pid, team, x, False, y, ang]",
     "p = [slot, pid, team, x, False, y, ang, spd]"),
    ("                pf = r.byte()\n                if pf & 4: r.varint()",
     "                pf = r.byte()\n"
     "                spd = prior[7] if len(prior) > 7 else 0\n"
     "                if pf & 4: spd = spd + r.varint()"),
    ("                if len(p) > 6: p[6] = ang\n                else: p.append(ang)",
     "                if len(p) > 6: p[6] = ang\n                else: p.append(ang)\n"
     "                if len(p) > 7: p[7] = spd\n                else: p.append(spd)"),
]
for _old, _new in _patches:
    assert _src.count(_old) == 1, f"parser patch target not unique: {_old[:60]}"
    _src = _src.replace(_old, _new)
_B = types.ModuleType("build_cross_ledger")
_B.__file__ = str(_parser_path)
sys.modules["build_cross_ledger"] = _B
exec(compile(_src, str(_parser_path), "exec"), _B.__dict__)

# ---------------------------------------------------- T-07再集計の土台を再利用
_recount = (BASE / "t07-open-play-recount-2026-12-10.py").read_text(encoding="utf-8")
_head, _sep, _ = _recount.partition("# ------------------------------------------------------------ 全試合の処理")
assert _sep, "recount marker not found"
G = {"__file__": str(BASE / "t07-open-play-recount-2026-12-10.py"), "__name__": "t07_open_play"}
exec(compile(_head, "t07-open-play-recount(head)", "exec"), G)
B, LP = G["B"], G["LP"]
Match, segment_row = G["Match"], G["segment_row"]
# 2026-12-10訂正: 当初は split_open_play（局面内のセットプレーで切るだけ）を
# 使っており、セットプレー後の継続局面（保持交代なし）が母数へ漏れ戻って
# T-07再集計（616局面）と食い違っていた（642局面）。再集計本体と同じ
# 除外区間方式（setpiece_exclusion_intervals＋apply_setpiece_split）へ直した。
setpiece_exclusion_intervals = G["setpiece_exclusion_intervals"]
apply_setpiece_split = G["apply_setpiece_split"]
in_box, lane_of, lane5_of, pct = G["in_box"], G["lane_of"], G["lane5_of"], G["pct"]
PASS, CROSS, SHOT = G["PASS"], G["CROSS"], G["SHOT"]
assert B is _B, "speed parser was not the one imported"

CARRY_RADIUS_M = 2.0
SPEED_BANDS = ((2.0, "静止〜歩き（2.0m/s未満）"), (4.5, "ジョグ〜走り（2.0〜4.5m/s）"),
               (999, "高速で走行（4.5m/s超）"))
LANES = ("中央", "ハーフスペース", "ワイド")


def speed_class(v):
    return None if v is None else next(lbl for hi, lbl in SPEED_BANDS if v < hi or hi == 999)


def facing_class(deg):
    if deg is None:
        return None
    return ("前向き（45度以内）" if deg <= 45 else
            "横向き（45〜135度）" if deg <= 135 else "後ろ向き（135度超）")


def players_at(M, tick):
    """生フレームの全選手をノジマ攻撃方向基準で返す。"""
    rf = M.raw_by_tick.get(tick)
    if rf is None:
        return None, []
    out = []
    for p in rf["players"]:
        if not p[4]:
            continue
        lx, ay = M.conv(rf["period"], p[3], p[5])
        out.append(dict(slot=p[0], pid=p[1], team=p[2], lx=lx, ay=ay,
                        angle=p[6] if len(p) > 6 else 361,
                        speed_ms=round(p[7] / 100, 2) if len(p) > 7 else None))
    return rf, out


def body_vector(M, period, ang):
    """angle -> ノジマ攻撃方向基準の身体の向きベクトル。"""
    if ang is None or ang >= 361:
        return None
    s = B.ORIENT.get(period, -1 if period == 1 else 1)
    th = math.radians(ang)
    return (M.sign * (-s * math.sin(th)), M.sign * (s * math.cos(th)))


def angle_between(u, v):
    if u is None or v is None or math.hypot(*v) < 1e-9:
        return None
    c = (u[0] * v[0] + u[1] * v[1]) / math.hypot(*v)
    return round(math.degrees(math.acos(max(-1.0, min(1.0, c)))), 1)


# ---------------------------------------------------- 全試合の抽出
ledger_rows = list(csv.DictReader(
    (BASE / "data/2029-30/cross-ledger/cross-ledger.csv").open(encoding="utf-8")))
id2name_ledger = {int(r["player_id"]): r["player"] for r in ledger_rows if r["player"]}
id2name = {}
records, ft_rows, diagnostics = [], [], collections.Counter()
loose_detail, speed_samples = [], []

for m in B.collect_matches():
    M = Match(m)
    frames = M.frames
    if m["date"] == "2029-10-24":
        slot_names = B.player_names()
        for f in M.raw:
            for p in f["players"]:
                if p[2] == M.noj and p[0] in slot_names:
                    id2name[p[1]] = slot_names[p[0]]
    tev = M.team_events(M.noj)
    gk_own = 0 if M.noj == "home" else 18
    gk_opp = 18 if M.noj == "home" else 0
    intervals = setpiece_exclusion_intervals(frames, M.noj, tev)
    for n, (a, b) in enumerate(LP.seq_indices(frames, M.noj)):
        sp = apply_setpiece_split(a, b, intervals)
        ob = sp["open_b"]
        if ob < a:
            continue
        r = segment_row(M, M.noj, a, ob, f'{m["date"]}-ノジマ-{n}', sp["kind"])
        if not r["ft"]:
            continue
        halfL = r["halfL"]
        ft_rows.append(dict(date=m["date"], opponent=m["opponent"], lane=r["lane"],
                            lane5=r["lane5"], box_excl_flight=r["box_excl_flight"],
                            shots=r["shots"], xg=r["xg"], beleza=r["beleza"]))
        if not r["box_excl_flight"]:
            continue
        shots = [e for e in tev if a <= e["_i"] <= ob and e["eventType"] in SHOT]
        first_shot_k = shots[0]["_i"] if shots else None
        end_pre = (first_shot_k - 1) if shots else ob
        k = next((k for k in range(a, end_pre + 1)
                  if in_box(frames[k]["blx"], frames[k]["bay"], halfL)), None)
        shot_frame_only = k is None
        if shot_frame_only:
            k = first_shot_k
            diagnostics["shot_frame_only_entry"] += 1
        bf = frames[k]
        rf, plist = players_at(M, bf["tick"])
        own = [p for p in plist if p["team"] == M.noj]
        opp = [p for p in plist if p["team"] == M.opp]

        active = [e for e in M.events if a <= e["_i"] <= ob
                  and e["tick"] <= bf["tick"] <= e["completionTick"]
                  and e["completionTick"] > e["tick"]]
        own_supply = [e for e in active if e["team"] == M.noj
                      and e["eventType"] in PASS + CROSS]
        e = max(own_supply, key=lambda x: x["tick"]) if own_supply else None
        nearest_own = min(own, key=lambda p: math.hypot(p["lx"] - bf["blx"], p["ay"] - bf["bay"]),
                          default=None)
        nearest_own_d = (round(math.hypot(nearest_own["lx"] - bf["blx"],
                                          nearest_own["ay"] - bf["bay"]), 2)
                         if nearest_own else None)

        rec = dict(
            date=m["date"], opponent=m["opponent"], beleza=r["beleza"], seq_id=r["seq_id"],
            minute=round(bf["dt"] / 240, 1), period=bf["per"], cut_kind=sp["kind"],
            lane=r["lane"], lane5=r["lane5"], shots=r["shots"], xg=r["xg"],
            goals=sum(x["eventType"] == 1 for x in shots),
            shot_frame_only=shot_frame_only,
            entry_at_segment_start=(k == a),
            ball_beyond_goalline=(bf["bay"] > halfL),
            segment_end_at_entry=(k == ob),
            ball_entry_lx=bf["blx"], ball_entry_depth_m=round(halfL - bf["bay"], 2),
            # entry_lx / entry_depth_m は後段で入る進入者自身の位置（ボールではない）
            ball_height_m=round(rf["ballZ"] / 100, 2) if rf else None,
            nearest_own_dist_m=nearest_own_d,
            active_opponent_types=sorted({x["eventType"] for x in active if x["team"] == M.opp}),
            active_own_other_types=sorted({x["eventType"] for x in active
                                           if x["team"] == M.noj and x["eventType"] not in PASS + CROSS}),
        )
        # ---- What
        supplier_pid = entrant_pid = None
        completion_k = None
        if e is not None:
            throw = bool(e["flags"] & 8)
            kind = "スローイン" if throw else "クロス" if e["eventType"] in CROSS else "パス"
            klx, kay = M.conv(frames[e["_i"]]["per"], e["lat"], e["lon"])
            kick_lane = lane_of(klx)
            has_recv = e["receiverSlot"] != 255
            supplier_pid = e["playerId"]
            entrant_pid = e["receiverId"] if has_recv else None
            completion_k = M.by_tick.get(e["completionTick"])
            if completion_k is None:
                diagnostics["completion_frame_missing"] += 1
            end_lx = end_ay = None
            if e.get("traj"):
                end_lx, end_ay = M.conv(frames[e["_i"]]["per"], e["traj"][-1][0], e["traj"][-1][1])
            heights = [M.raw_by_tick[frames[j]["tick"]]["ballZ"] / 100
                       for j in range(e["_i"], min(completion_k if completion_k is not None else k,
                                                   len(frames) - 1) + 1)
                       if frames[j]["tick"] in M.raw_by_tick]
            rec.update(
                what_choice=kind, event_type=e["eventType"], flags=e["flags"],
                kick_lane=kick_lane, kick_lane5=lane5_of(klx),
                kick_lx=round(klx, 2), kick_depth_m=round(halfL - kay, 2),
                kick_in_box=in_box(klx, kay, halfL), has_receiver=has_recv,
                supply_dist_m=(round(math.hypot(end_lx - klx, end_ay - kay), 1)
                               if end_lx is not None else None),
                supply_forward_m=round(end_ay - kay, 1) if end_ay is not None else None,
                supply_max_height_m=round(max(heights), 2) if heights else None,
                supply_seconds_before_entry=round((bf["dt"] - frames[e["_i"]]["dt"]) / 4, 2),
            )
            lane_grp = "ワイドから" if kick_lane == "ワイド" else "ハーフスペース・中央から"
            rec["what_detail"] = (f"{kind}（{lane_grp}）・" + ("受け手あり" if has_recv else "受け手なし")
                                  if kind == "クロス" else
                                  f"{kind}・" + ("受け手あり" if has_recv else "受け手なし"))
            rec["what_kick"] = f"{kind}（{kick_lane}から）"
        else:
            carry = nearest_own_d is not None and nearest_own_d <= CARRY_RADIUS_M
            rec.update(what_choice="運び" if carry else "こぼれ・その他",
                       event_type=None, flags=None, kick_lane=None, kick_lane5=None,
                       has_receiver=None, supply_dist_m=None, supply_forward_m=None,
                       supply_max_height_m=None)
            rec["what_detail"] = rec["what_kick"] = rec["what_choice"]
            entrant_pid = nearest_own["pid"] if (carry and nearest_own) else None
            if not carry:
                prev = [x for x in M.events if a <= x["_i"] <= k]
                loose_detail.append(dict(
                    date=m["date"], minute=rec["minute"], lane=r["lane"], xg=r["xg"],
                    nearest_own_dist_m=nearest_own_d,
                    nearest_opp_dist_m=(round(min(math.hypot(p["lx"] - bf["blx"], p["ay"] - bf["bay"])
                                                  for p in opp), 2) if opp else None),
                    active_opponent_types=rec["active_opponent_types"],
                    prev_event=(dict(own=prev[-1]["team"] == M.noj, type=prev[-1]["eventType"],
                                     frames_ago=k - prev[-1]["_i"]) if prev else None),
                    possession=bf["poss"]))
        rec["controlled"] = ("受け手・保持者あり" if entrant_pid is not None
                             else "受け手なしの供給・こぼれ")
        rec["ball_height_class"] = (
            None if rec["ball_height_m"] is None else
            "ローボール（0.6m未満）" if rec["ball_height_m"] < 0.6 else
            "ミドルボール（0.6〜1.8m）" if rec["ball_height_m"] <= 1.8 else "ハイボール（1.8m超）")
        h = rec["supply_max_height_m"]
        rec["supply_height_class"] = (
            None if h is None else "ローボール（最高点0.6m未満）" if h < 0.6 else
            "ミドルボール（最高点0.6〜1.8m）" if h <= 1.8 else "ハイボール（最高点1.8m超）")

        # ---- Who / How（進入瞬間と受けた瞬間）
        rec["supplier_pid"], rec["entrant_pid"] = supplier_pid, entrant_pid

        def entrant_state(frame_k, plist_hint=None):
            if entrant_pid is None or frame_k is None:
                return {}
            f = frames[max(0, min(frame_k, len(frames) - 1))]
            raw, pl = (rf, plist_hint) if plist_hint is not None else players_at(M, f["tick"])
            p = next((x for x in pl if x["pid"] == entrant_pid), None)
            if p is None:
                return {}
            u = body_vector(M, raw["period"], p["angle"])
            deg_goal = angle_between(u, (0 - p["lx"], halfL - p["ay"]))
            deg_atk = angle_between(u, (0.0, 1.0))
            opps = [x for x in pl if x["team"] == M.opp]
            return dict(lx=round(p["lx"], 2), ay=round(p["ay"], 2),
                        depth_m=round(halfL - p["ay"], 2), in_box=in_box(p["lx"], p["ay"], halfL),
                        speed_ms=p["speed_ms"], speed_class=speed_class(p["speed_ms"]),
                        facing_goal_deg=deg_goal, facing_goal=facing_class(deg_goal),
                        facing_attack_deg=deg_atk, facing_attack=facing_class(deg_atk),
                        nearest_opp_m=(round(min(math.hypot(x["lx"] - p["lx"], x["ay"] - p["ay"])
                                                 for x in opps), 2) if opps else None),
                        ball_dist_m=round(math.hypot(p["lx"] - f["blx"], p["ay"] - f["bay"]), 2))

        st_entry = entrant_state(k, plist)
        st_recv = entrant_state(completion_k) if completion_k is not None else st_entry
        for prefix, st in (("entry", st_entry), ("reception", st_recv)):
            for key, v in st.items():
                rec[f"{prefix}_{key}"] = v
        rec["how_speed"] = st_entry.get("speed_class")
        rec["how_facing"] = st_entry.get("facing_goal")
        rec["how_speed_reception"] = st_recv.get("speed_class")
        rec["how_facing_reception"] = st_recv.get("facing_goal")
        if st_entry.get("speed_ms") is not None:
            speed_samples.append(st_entry["speed_ms"])
            sp_fast = "走って（4.5m/s超）" if st_entry["speed_ms"] > 4.5 else "走らず（4.5m/s以下）"
            fw = "前向き" if (st_entry.get("facing_goal_deg") or 999) <= 45 else "前向きでない"
            rec["how_speed_x_facing"] = f"{sp_fast}・{fw}"
        else:
            rec["how_speed_x_facing"] = None

        # ---- Where
        rec["where_entry"] = ("左ポケット" if bf["blx"] > 9.16 else
                              "右ポケット" if bf["blx"] < -9.16 else "中央エリア")
        rec["where_entry_coarse"] = "中央エリア" if abs(bf["blx"]) <= 9.16 else "ポケット"
        if k > a:
            pf = frames[k - 1]
            was_shallow = pf["bay"] < halfL - 16.5
            was_wide = abs(pf["blx"]) > 20.16
            rec["entry_edge"] = ("手前側の線と側面の角から" if was_shallow and was_wide else
                                 "手前側の線から" if was_shallow else
                                 "側面の線から" if was_wide else "直前フレームもエリア内")
        else:
            rec["entry_edge"] = "局面開始時すでにエリア内"
        path_end = (first_shot_k - 1) if shots else ob
        first_pocket = next((j for j in range(a, path_end + 1)
                             if in_box(frames[j]["blx"], frames[j]["bay"], halfL)
                             and abs(frames[j]["blx"]) > 9.16), None)
        first_central = next((j for j in range(a, path_end + 1)
                              if in_box(frames[j]["blx"], frames[j]["bay"], halfL)
                              and abs(frames[j]["blx"]) <= 9.16), None)
        if first_pocket is not None and first_central is not None:
            rec["pathway"] = "ポケットから中央へ" if first_pocket < first_central else "中央からポケットへ"
        elif first_pocket is not None:
            rec["pathway"] = "ポケットのみ（中央に入らず）"
        elif first_central is not None:
            rec["pathway"] = "中央のみ"
        else:
            rec["pathway"] = "シュート地点のみエリア内"
        rec["reached_central_box"] = "中央エリアまで入った" if first_central is not None else "中央エリアに入らず"
        # ポケットからの供給（折り返し等）が最初のシュートまでにあったか
        pocket_supply = []
        for x in tev:
            if k <= x["_i"] <= path_end and x["eventType"] in PASS + CROSS:
                xlx, xay = M.conv(frames[x["_i"]]["per"], x["lat"], x["lon"])
                if in_box(xlx, xay, halfL) and abs(xlx) > 9.16:
                    pocket_supply.append(x)
        rec["pocket_supply"] = ("ポケットからの供給あり" if pocket_supply
                                else "ポケットからの供給なし")
        rec["pocket_supply_n"] = len(pocket_supply)
        d = st_recv.get("depth_m")
        rec["where_reception_depth"] = (
            None if d is None else "エリア外で受けた" if not st_recv.get("in_box") else
            "ゴールから6m以内" if d <= 6 else "ゴールから6〜11m" if d <= 11 else "ゴールから11〜16.5m")
        rec["where_reception_region"] = (
            None if not st_recv else "エリア外" if not st_recv.get("in_box") else
            "中央エリア" if abs(st_recv["lx"]) <= 9.16 else "ポケット")

        # ---- When
        sec_ft = max(0.0, (bf["dt"] - frames[r["entry_k"]]["dt"]) / 4)
        sec_poss = max(0.0, (bf["dt"] - frames[a]["dt"]) / 4)
        start_ay = frames[a]["bay"]
        rec.update(
            seconds_ft_to_box=round(sec_ft, 2), seconds_possession_to_box=round(sec_poss, 2),
            when_ft=("入口から5秒以内" if sec_ft <= 5 else "入口から5〜15秒" if sec_ft <= 15
                     else "入口から15秒超"),
            when_possession=("保持開始から10秒以内" if sec_poss <= 10 else
                             "保持開始から10〜25秒" if sec_poss <= 25 else "保持開始から25秒超"),
            start_third=("ファイナルサード開始" if start_ay > halfL / 3 else
                         "ミドルサード開始" if start_ay >= -halfL / 3 else "自陣サード開始"),
            when_match=("0〜30分" if rec["minute"] < 30 else "30〜60分" if rec["minute"] < 60
                        else "60分以降"),
        )
        rec["when_transition"] = (
            "ファイナルサードで奪って進入" if rec["start_third"] == "ファイナルサード開始" else
            "後方・中盤から15秒以内に進入（速い攻撃）" if sec_poss <= 15 else
            "後方・中盤から15秒超かけて進入（保持）")

        # ---- Why
        own_box = [p for p in own if p["slot"] != gk_own and in_box(p["lx"], p["ay"], halfL)]
        opp_box = [p for p in opp if p["slot"] != gk_opp and in_box(p["lx"], p["ay"], halfL)]
        opp_field = sorted((p["ay"] for p in opp if p["slot"] != gk_opp), reverse=True)
        line_h = round(halfL - opp_field[3], 2) if len(opp_field) >= 4 else None
        score = (bf["hg"] - bf["ag"]) if M.noj == "home" else (bf["ag"] - bf["hg"])
        rec.update(
            own_in_box=len(own_box), opp_in_box=len(opp_box),
            box_diff=len(own_box) - len(opp_box), def_line_height_m=line_h,
            why_opp_box=("相手3人以下" if len(opp_box) <= 3 else
                         "相手4〜5人" if len(opp_box) <= 5 else "相手6人以上"),
            why_own_box=("自軍2人以下" if len(own_box) <= 2 else
                         "自軍3〜4人" if len(own_box) <= 4 else "自軍5人以上"),
            why_diff=("人数差0以上" if len(own_box) - len(opp_box) >= 0 else
                      "1〜2人少ない" if len(own_box) - len(opp_box) >= -2 else "3人以上少ない"),
            why_line=(None if line_h is None else "ラインが深い（ゴールから10m以内）" if line_h <= 10 else
                      "ラインがエリア内（10〜16.5m）" if line_h <= 16.5 else "ラインがエリアの外（16.5m超）"),
            score_state="リード" if score > 0 else "同点" if score == 0 else "ビハインド",
        )
        nd = st_entry.get("nearest_opp_m")
        rec["why_nearest_opp"] = (None if nd is None else "最寄り相手2m未満" if nd < 2 else
                                  "最寄り相手2〜4m" if nd <= 4 else "最寄り相手4m超")
        if shots:
            s0 = shots[0]
            slx, say = M.conv(frames[s0["_i"]]["per"], s0["lat"], s0["lon"])
            rec.update(first_shot_lx=round(slx, 2), first_shot_depth_m=round(halfL - say, 2),
                       first_shot_in_box=in_box(slx, say, halfL),
                       seconds_entry_to_shot=round((frames[s0["_i"]]["dt"] - bf["dt"]) / 4, 2),
                       shooter_pid=s0["playerId"])
        records.append(rec)

# 名前の解決
def name_of(pid):
    if pid is None:
        return None
    return id2name.get(pid) or id2name_ledger.get(pid) or "未同定"

for r in records:
    r["supplier"] = name_of(r["supplier_pid"])
    r["entrant"] = name_of(r["entrant_pid"])
    r["shooter"] = name_of(r.get("shooter_pid"))
    r["who_entrant"] = r["entrant"] or "進入者なし（受け手なし・こぼれ）"
    r["who_supplier"] = r["supplier"] or "供給なし（運び・こぼれ）"

N, XG = len(records), sum(r["xg"] for r in records)
entrant_rows = [r for r in records if r["entrant_pid"] is not None]


# ---------------------------------------------------- 集計の部品
def agg(rs, denom_n=None, denom_xg=None):
    n = len(rs)
    xg = sum(r["xg"] for r in rs)
    return dict(
        n=n, share_pct=pct(n, denom_n or N),
        shot_phases=sum(r["shots"] > 0 for r in rs), shots=sum(r["shots"] for r in rs),
        shot_pct=pct(sum(r["shots"] > 0 for r in rs), n),
        xg_total=round(xg, 3), xg_share_pct=(round(100 * xg / (denom_xg or XG), 1)
                                              if (denom_xg or XG) else None),
        xg_per=round(xg / n, 4) if n else None,
        xg_per_shot=(round(xg / sum(r["shots"] for r in rs), 3)
                     if sum(r["shots"] for r in rs) else None),
        goals=sum(r["goals"] for r in rs),
        small_sample=n < 20)


def table(rs, field, order=None):
    cats = list(order) if order else []
    seen = [r[field] for r in rs if r.get(field) is not None]
    for c in collections.Counter(seen).most_common():
        if c[0] not in cats:
            cats.append(c[0])
    dn, dx = len([r for r in rs if r.get(field) is not None]), sum(
        r["xg"] for r in rs if r.get(field) is not None)
    return {c: agg([r for r in rs if r.get(field) == c], dn, dx) for c in cats
            if any(r.get(field) == c for r in rs)}


def eta2(labels, y):
    y = np.asarray(y, float)
    ss_t = float(((y - y.mean()) ** 2).sum())
    if ss_t <= 0:
        return 0.0, 0.0, 0
    ss_b, k = 0.0, 0
    for c in set(labels):
        yy = y[[i for i, l in enumerate(labels) if l == c]]
        ss_b += len(yy) * (yy.mean() - y.mean()) ** 2
        k += 1
    ms_w = (ss_t - ss_b) / max(1, len(y) - k)
    omega = (ss_b - (k - 1) * ms_w) / (ss_t + ms_w) if ss_t + ms_w else 0.0
    return ss_b / ss_t, omega, k


def perm_p_eta2(labels, y, reps=2000, seed=20261210):
    obs, _, _ = eta2(labels, y)
    rng = random.Random(seed)
    lab = list(labels)
    hits = 0
    for _ in range(reps):
        rng.shuffle(lab)
        hits += eta2(lab, y)[0] >= obs - 1e-12
    return round((hits + 1) / (reps + 1), 4)


AXES = [
    # (軸名, 5W1H, フィールド, 母数ラベル, 行, 結果込みか)
    ("崩しの入口レーン（3レーン）", "比較対象", "lane", "全進入", records, False),
    ("崩しの入口レーン（左右5レーン）", "比較対象", "lane5", "全進入", records, False),
    ("何で入れたか（選択時点）", "What", "what_choice", "全進入", records, False),
    ("何で・どこから蹴ったか", "What", "what_kick", "全進入", records, False),
    ("ボールの高さ（進入瞬間）", "What", "ball_height_class", "全進入", records, False),
    ("何で入れたか（受け手の有無込み）", "What", "what_detail", "全進入", records, True),
    ("受け手・保持者がいたか", "What", "controlled", "全進入", records, True),
    ("進入点（ポケット／中央）", "Where", "where_entry_coarse", "全進入", records, False),
    ("進入点（左右ポケット／中央）", "Where", "where_entry", "全進入", records, False),
    ("どの線を越えたか", "Where", "entry_edge", "全進入", records, False),
    ("エリア内の経路（シュートまで）", "Where", "pathway", "全進入", records, True),
    ("中央エリアまで入ったか", "Where", "reached_central_box", "全進入", records, True),
    ("ポケットからの供給があったか", "Where", "pocket_supply", "全進入", records, True),
    ("入口から進入までの時間", "When", "when_ft", "全進入", records, False),
    ("保持開始から進入までの時間", "When", "when_possession", "全進入", records, False),
    ("トランジション寄りか保持か", "When", "when_transition", "全進入", records, False),
    ("試合時間", "When", "when_match", "全進入", records, False),
    ("エリア内の相手人数", "Why", "why_opp_box", "全進入", records, False),
    ("エリア内の自軍人数", "Why", "why_own_box", "全進入", records, False),
    ("エリア内の人数差", "Why", "why_diff", "全進入", records, False),
    ("相手守備ラインの高さ", "Why", "why_line", "全進入", records, False),
    ("スコア状態", "Why", "score_state", "全進入", records, False),
    ("進入者（誰が入ったか）", "Who", "who_entrant", "全進入", records, True),
    ("出し手（誰が入れたか）", "Who", "who_supplier", "全進入", records, False),
    ("進入者の速度（進入瞬間）", "How", "how_speed", "進入者あり", entrant_rows, False),
    ("進入者の身体の向き（進入瞬間）", "How", "how_facing", "進入者あり", entrant_rows, False),
    ("速度×向き（進入瞬間）", "How", "how_speed_x_facing", "進入者あり", entrant_rows, False),
    ("進入者の速度（受けた瞬間）", "How", "how_speed_reception", "進入者あり", entrant_rows, True),
    ("進入者の身体の向き（受けた瞬間）", "How", "how_facing_reception", "進入者あり", entrant_rows, True),
    ("受けた場所の深さ", "Where", "where_reception_depth", "進入者あり", entrant_rows, True),
    ("受けた場所（中央／ポケット／外）", "Where", "where_reception_region", "進入者あり", entrant_rows, True),
    ("進入者への最寄り相手距離", "Why", "why_nearest_opp", "進入者あり", entrant_rows, False),
    ("入口レーン（進入者ありの中だけ）", "比較対象", "lane", "進入者あり", entrant_rows, False),
    ("何で入れたか（進入者ありの中だけ）", "What", "what_choice", "進入者あり", entrant_rows, False),
]

axes_out = {}
for label, w, field, pop, rs, post in AXES:
    sub = [r for r in rs if r.get(field) is not None]
    labels, y = [r[field] for r in sub], [r["xg"] for r in sub]
    e2, om, k = eta2(labels, y)
    e2_shot, _, _ = eta2(labels, [1.0 if r["shots"] > 0 else 0.0 for r in sub])
    axes_out[label] = dict(
        w=w, field=field, population=pop, n=len(sub), categories=k,
        includes_outcome=post,
        xg_variance_explained_pct=round(100 * e2, 1),
        omega2_pct=round(100 * om, 1),
        shot_variance_explained_pct=round(100 * e2_shot, 1),
        permutation_p=perm_p_eta2(labels, y),
        table=table(sub, field))

# ---------------------------------------------------- クロス表・標準化・回帰
def crosstab(rs, f1, f2, order1=None, order2=None):
    c1 = list(order1 or []) + [c for c, _ in collections.Counter(
        r[f1] for r in rs if r.get(f1)).most_common() if c not in (order1 or [])]
    c2 = list(order2 or []) + [c for c, _ in collections.Counter(
        r[f2] for r in rs if r.get(f2)).most_common() if c not in (order2 or [])]
    return {a: {b: agg([r for r in rs if r.get(f1) == a and r.get(f2) == b])
                for b in c2} for a in c1}


CHOICES = [c for c in ("パス", "クロス", "運び", "こぼれ・その他", "スローイン")
           if any(r["what_choice"] == c for r in records)]


def standardized(group_field, strata_field, groups, strata):
    """strataの構成を全体にそろえたときの group 別 xG/局面。"""
    weights = {s: sum(r[strata_field] == s for r in records) / N for s in strata}
    out = {}
    for g in groups:
        rs = [r for r in records if r[group_field] == g]
        cells, missing = {}, []
        val = 0.0
        for s in strata:
            cell = [r for r in rs if r[strata_field] == s]
            cells[s] = dict(n=len(cell), xg_per=(round(sum(r["xg"] for r in cell) / len(cell), 4)
                                                 if cell else None),
                            overall_weight_pct=round(100 * weights[s], 1))
            if cell:
                val += weights[s] * sum(r["xg"] for r in cell) / len(cell)
            else:
                missing.append(s)
        out[g] = dict(n=len(rs), raw_xg_per=round(sum(r["xg"] for r in rs) / len(rs), 4),
                      standardized_xg_per=None if missing else round(val, 4),
                      missing_cells=missing, cells=cells,
                      min_cell_n=min(c["n"] for c in cells.values()))
    return out


def design(rs, fields, labels_override=None):
    cols, names = [np.ones(len(rs))], ["const"]
    for fi, f in enumerate(fields):
        if isinstance(f, tuple):          # 交互作用
            labels = (labels_override or {}).get(f) or ["×".join(str(r[x]) for x in f) for r in rs]
        else:
            labels = (labels_override or {}).get(f) or [r[f] for r in rs]
        cats = sorted(set(labels))
        for c in cats[1:]:
            cols.append(np.array([1.0 if l == c else 0.0 for l in labels]))
            names.append(f"{f}={c}")
    return np.column_stack(cols), names


def r2_of(rs, fields, labels_override=None):
    y = np.array([r["xg"] for r in rs], float)
    X, names = design(rs, fields, labels_override)
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    ss_t = float(((y - y.mean()) ** 2).sum())
    r2 = 1 - float((resid ** 2).sum()) / ss_t
    p = X.shape[1] - 1
    adj = 1 - (1 - r2) * (len(y) - 1) / max(1, len(y) - p - 1)
    return dict(r2_pct=round(100 * r2, 1), adj_r2_pct=round(100 * adj, 1),
                params=X.shape[1], n=len(y)), r2


def conditional_perm_p(rs, base_fields, add_field, strata_field, reps=1000, seed=7):
    """strataの中で add_field のラベルを並べ替え、R2増分のp値を出す。"""
    _, r2_base = r2_of(rs, base_fields)
    _, r2_full = r2_of(rs, base_fields + [add_field])
    obs = r2_full - r2_base
    rng = random.Random(seed)
    idx_by = collections.defaultdict(list)
    for i, r in enumerate(rs):
        idx_by[r[strata_field]].append(i)
    hits = 0
    for _ in range(reps):
        labels = [None] * len(rs)
        for idx in idx_by.values():
            vals = [rs[i][add_field] for i in idx]
            rng.shuffle(vals)
            for i, v in zip(idx, vals):
                labels[i] = v
        _, rp = r2_of(rs, base_fields + [add_field], {add_field: labels})
        hits += (rp - r2_base) >= obs - 1e-12
    return dict(r2_gain_pct=round(100 * obs, 1), permutation_p=round((hits + 1) / (reps + 1), 4),
                reps=reps, strata=strata_field)


MODELS = {
    "入口レーンだけ": (records, ["lane"]),
    "入口5レーンだけ": (records, ["lane5"]),
    "方法（選択時点）だけ": (records, ["what_choice"]),
    "方法×蹴ったレーンだけ": (records, ["what_kick"]),
    "方法（受け手の有無込み）だけ": (records, ["what_detail"]),
    "受け手・保持者の有無だけ": (records, ["controlled"]),
    "入口＋方法（選択時点）": (records, ["lane", "what_choice"]),
    "入口×方法の全セル": (records, [("lane", "what_choice")]),
    "入口＋方法（受け手込み）": (records, ["lane", "what_detail"]),
    "方法＋進入点＋時間＋相手人数": (records, ["what_choice", "where_entry_coarse",
                                              "when_ft", "why_opp_box"]),
    "方法＋進入点＋時間＋相手人数＋入口": (records, ["what_choice", "where_entry_coarse",
                                                    "when_ft", "why_opp_box", "lane"]),
    "方法（受け手込み）＋経路": (records, ["what_detail", "pathway"]),
    "進入者あり: 入口だけ": (entrant_rows, ["lane"]),
    "進入者あり: 方法だけ": (entrant_rows, ["what_choice"]),
    "進入者あり: 速度＋向き": (entrant_rows, ["how_speed", "how_facing"]),
    "進入者あり: 方法＋速度＋向き": (entrant_rows, ["what_choice", "how_speed", "how_facing"]),
    "進入者あり: 方法＋速度＋向き＋受けた深さ": (
        entrant_rows, ["what_choice", "how_speed", "how_facing", "where_reception_depth"]),
    "進入者あり: 方法＋速度＋向き＋受けた深さ＋入口": (
        entrant_rows, ["what_choice", "how_speed", "how_facing", "where_reception_depth", "lane"]),
}
models = {}
for label, (rs, fields) in MODELS.items():
    flat = [x for f in fields for x in (f if isinstance(f, tuple) else (f,))]
    sub = [r for r in rs if all(r.get(f) is not None for f in flat)]
    models[label] = dict(fields=[str(f) for f in fields], **r2_of(sub, fields)[0])

increments = dict(
    lane_after_choice=conditional_perm_p(records, ["what_choice"], "lane", "what_choice"),
    choice_after_lane=conditional_perm_p(records, ["lane"], "what_choice", "lane"),
    lane_after_detail=conditional_perm_p(records, ["what_detail"], "lane", "what_detail"),
    detail_after_lane=conditional_perm_p(records, ["lane"], "what_detail", "lane"),
    lane_after_controlled=conditional_perm_p(records, ["controlled"], "lane", "controlled"),
)

# ---------------------------------------------------- Who の内訳
def who_tables():
    out = {}
    for role, field in (("entrant", "entrant"), ("supplier", "supplier")):
        rows = []
        for name, n in collections.Counter(r[field] for r in records if r[field]).most_common():
            rs = [r for r in records if r[field] == name]
            rows.append(dict(player=name, **agg(rs),
                             by_what={c: sum(r["what_choice"] == c for r in rs) for c in CHOICES
                                      if sum(r["what_choice"] == c for r in rs)},
                             by_lane={c: sum(r["lane"] == c for r in rs) for c in LANES},
                             by_entry={c: sum(r["where_entry"] == c for r in rs)
                                       for c in ("左ポケット", "中央エリア", "右ポケット")},
                             median_speed_ms=(round(statistics.median(
                                 [r["entry_speed_ms"] for r in rs if r.get("entry_speed_ms") is not None]), 2)
                                 if any(r.get("entry_speed_ms") is not None for r in rs) else None),
                             forward_pct=(pct(sum((r.get("entry_facing_goal_deg") or 999) <= 45
                                                  for r in rs if r.get("entry_facing_goal_deg") is not None),
                                              sum(r.get("entry_facing_goal_deg") is not None for r in rs))
                                          if role == "entrant" else None)))
        out[role] = rows
    pairs = collections.Counter((r["supplier"], r["entrant"]) for r in records
                                if r["supplier"] and r["entrant"])
    out["pairs"] = [dict(supplier=s, entrant=t, n=n,
                         xg_total=round(sum(r["xg"] for r in records
                                            if r["supplier"] == s and r["entrant"] == t), 3),
                         shots=sum(r["shots"] for r in records
                                   if r["supplier"] == s and r["entrant"] == t))
                    for (s, t), n in pairs.most_common() if n >= 3]
    return out


# 感度: 到達定義（T-07と同一）はゴールラインの外のボールも「エリア内」に
# 数えるため、その進入と、局面開始時にすでにエリア内だった進入を除いて
# 核心の比較が変わらないかを見る。
def key_comparison(rs):
    out = dict(n=len(rs), xg_total=round(sum(r["xg"] for r in rs), 3))
    for f in ("lane", "what_choice", "what_detail", "controlled", "where_entry_coarse",
              "when_ft", "why_opp_box"):
        e2, om, k = eta2([r[f] for r in rs], [r["xg"] for r in rs])
        out[f] = dict(eta2_pct=round(100 * e2, 1), omega2_pct=round(100 * om, 1),
                      categories=k, table=table(rs, f))
    return out


sensitivity = dict(
    all=key_comparison(records),
    excl_beyond_goalline=key_comparison([r for r in records if not r["ball_beyond_goalline"]]),
    excl_beyond_and_segment_start=key_comparison(
        [r for r in records if not r["ball_beyond_goalline"] and not r["entry_at_segment_start"]]),
    excl_beleza=key_comparison([r for r in records if not r["beleza"]]),
)

recount_json = BASE / "t07-open-play-recount-2026-12-10.json"
expected = None
if recount_json.exists():
    d = json.loads(recount_json.read_text(encoding="utf-8"))
    expected = dict(ft=d["denominator"]["nojima_open_play_ft_phases"],
                    lanes=d["denominator"]["nojima_lanes"],
                    box_excl_flight=d["nojima"]["main_indicators"]["all"]["box_excl_flight_phases"],
                    box_excl_xg=d["nojima"]["pocket"]["box_excl_flight"]["xg_total"],
                    box_excl_shots=d["nojima"]["pocket"]["box_excl_flight"]["shots"])

out = dict(
    title="T-20 ペナルティエリアへどのように入れたかがxGを決めているのか（5W1H、2026-12-10）",
    definition=G["DEFINITION"],
    definitions=dict(
        population="オープンプレーのファイナルサード到達局面のうち、弾道を除いてエリアへ到達した局面。1局面の最初の進入を1行とする",
        box="bay >= halfL-16.5 かつ |blx| <= 20.16。弾道を除く＝最初のシュートより前のフレーム、または最初のシュート自体がエリア内",
        what="進入フレームで進行中の自軍供給（パス種別7/8/10/11、クロス12/13/15/16、スローインflags bit3）。供給なしは最寄り自軍2.0m以内=運び、2.0m超=こぼれ・その他",
        receiver="供給イベントに受け手が記録されているか。選択時点では決まっていない結果を含むため、選択時点の方法と分けて出す",
        speed="fmlensのspeedフィールド（cm/s推定）をm/sへ換算。2.0未満=静止〜歩き、2.0〜4.5=ジョグ〜走り、4.5超=高速で走行",
        facing="angle（身体の向き）と進入者からゴール中央への方向の角度。45度以内=前向き、45〜135度=横向き、135度超=後ろ向き",
        how_timing="主指標はボールがエリアの線を越えた瞬間。感度として受けた瞬間（供給完了フレーム。運びは進入瞬間と同じ）",
        numbers_in_box="進入瞬間のエリア内人数。自軍・相手ともGKを除く",
        transition="ファイナルサード開始／後方・中盤開始で保持開始から15秒以内に進入（速い攻撃）／15秒超（保持）",
        variance_explained="eta2＝その軸の分類ごとの平均の違いが、局面xGのばらつき全体に占める割合。omega2は分類の多さで割り引いた値。p値はラベル並べ替え2000回",
        xg="シュート1本ごとに累積xGの段差を帰属させた局面合計。進入は最初のシュートより前"),
    denominator=dict(matches=9, open_play_ft_phases=len(ft_rows), box_entries=N,
                     box_rate_pct=pct(N, len(ft_rows)),
                     entrant_rows=len(entrant_rows), no_entrant_rows=N - len(entrant_rows),
                     shots=sum(r["shots"] for r in records), goals=sum(r["goals"] for r in records),
                     xg_total=round(XG, 3), xg_per=round(XG / N, 4),
                     ft_xg_total=round(sum(r["xg"] for r in ft_rows), 3),
                     lanes_ft=dict(collections.Counter(r["lane"] for r in ft_rows)),
                     lanes_box=dict(collections.Counter(r["lane"] for r in records))),
    reproduction_vs_t07_recount=expected,
    ft_context_by_lane={l: dict(
        ft=sum(r["lane"] == l for r in ft_rows),
        box=sum(r["lane"] == l for r in records),
        box_rate_pct=pct(sum(r["lane"] == l for r in records), sum(r["lane"] == l for r in ft_rows)),
        ft_xg_per=round(sum(r["xg"] for r in ft_rows if r["lane"] == l)
                        / sum(r["lane"] == l for r in ft_rows), 4),
        box_xg_per=round(sum(r["xg"] for r in records if r["lane"] == l)
                         / sum(r["lane"] == l for r in records), 4),
        no_box_xg=round(sum(r["xg"] for r in ft_rows
                            if r["lane"] == l and not r["box_excl_flight"]), 3)) for l in LANES},
    axes=axes_out,
    crosstabs=dict(
        lane_x_choice=crosstab(records, "lane", "what_choice", LANES, CHOICES),
        lane_x_detail=crosstab(records, "lane", "what_detail", LANES),
        lane_x_controlled=crosstab(records, "lane", "controlled", LANES),
        choice_x_entry=crosstab(records, "what_choice", "where_entry_coarse", CHOICES),
        choice_x_pathway=crosstab(records, "what_choice", "pathway", CHOICES),
        choice_x_when=crosstab(records, "what_choice", "when_ft", CHOICES),
        choice_x_opp=crosstab(records, "what_choice", "why_opp_box", CHOICES),
        cross_kick_lane=table([r for r in records if r["what_choice"] == "クロス"], "kick_lane"),
        pass_kick_lane=table([r for r in records if r["what_choice"] == "パス"], "kick_lane"),
        cross_kick_x_receiver=crosstab([r for r in records if r["what_choice"] == "クロス"],
                                       "kick_lane", "controlled"),
        speed_x_facing=crosstab(entrant_rows, "how_speed", "how_facing"),
        what_x_speed=crosstab(entrant_rows, "what_choice", "how_speed"),
        what_x_facing=crosstab(entrant_rows, "what_choice", "how_facing"),
        facing_x_depth=crosstab(entrant_rows, "how_facing", "where_reception_depth"),
        lane_x_speed=crosstab(entrant_rows, "lane", "how_speed", LANES),
        per_match=table(records, "date"),
        no_beleza_choice=table([r for r in records if not r["beleza"]], "what_choice"),
        no_beleza_lane=table([r for r in records if not r["beleza"]], "lane"),
        no_beleza_detail=table([r for r in records if not r["beleza"]], "what_detail"),
    ),
    standardized=dict(
        lane_with_overall_choice_mix=standardized("lane", "what_choice", LANES, CHOICES),
        choice_with_overall_lane_mix=standardized("what_choice", "lane", CHOICES, LANES),
        lane_with_overall_detail_mix=standardized(
            "lane", "what_detail", LANES,
            [c for c, _ in collections.Counter(r["what_detail"] for r in records).most_common()]),
        lane_with_overall_controlled_mix=standardized(
            "lane", "controlled", LANES, ["受け手・保持者あり", "受け手なしの供給・こぼれ"]),
    ),
    models=models, model_increments=increments, sensitivity=sensitivity,
    who=who_tables(),
    diagnostics=dict(
        counters=dict(diagnostics),
        carry_radius_sensitivity={str(rad): sum(
            1 for r in records if r["event_type"] is None and (r["nearest_own_dist_m"] or 99) <= rad)
            for rad in (1.0, 1.5, 2.0, 3.0)},
        no_supply_n=sum(r["event_type"] is None for r in records),
        no_supply_nearest_own_m=sorted(r["nearest_own_dist_m"] for r in records
                                       if r["event_type"] is None),
        loose_detail=loose_detail,
        throw_in_n=sum(r["what_choice"] == "スローイン" for r in records),
        kick_in_box_n=sum(bool(r.get("kick_in_box")) for r in records),
        entrant_speed_ms=dict(n=len(speed_samples), min=min(speed_samples, default=None),
                              median=round(statistics.median(speed_samples), 2) if speed_samples else None,
                              max=max(speed_samples, default=None)),
        angle_missing=sum(r.get("entry_facing_goal_deg") is None for r in entrant_rows),
        xg_zero_phases=sum(r["xg"] == 0 for r in records),
        max_phase_xg=max(r["xg"] for r in records),
        top5_xg_share_pct=round(100 * sum(sorted((r["xg"] for r in records), reverse=True)[:5]) / XG, 1),
        top10_xg_share_pct=round(100 * sum(sorted((r["xg"] for r in records), reverse=True)[:10]) / XG, 1),
        unidentified_entrants=sum(r["entrant"] == "未同定" for r in records),
        unidentified_suppliers=sum(r["supplier"] == "未同定" for r in records),
        cut_kind=dict(collections.Counter(str(r["cut_kind"]) for r in records)),
        ball_beyond_goalline_n=sum(r["ball_beyond_goalline"] for r in records),
        entry_at_segment_start_n=sum(r["entry_at_segment_start"] for r in records),
        segment_end_at_entry_n=sum(r["segment_end_at_entry"] for r in records),
        no_receiver_segment_continuation=dict(
            note="受け手なしの供給で進入した局面に、その後シュートがあったか。保持局面の定義上、通らなかった供給では局面がほぼ終わるため、受け手の有無の説明力は機械的に大きくなる",
            n=sum(r["controlled"] != "受け手・保持者あり" for r in records),
            shot_phases=sum(r["shots"] > 0 for r in records if r["controlled"] != "受け手・保持者あり"),
            supply_no_receiver_n=sum(r["has_receiver"] is False for r in records),
            supply_no_receiver_shot_phases=sum(r["shots"] > 0 for r in records if r["has_receiver"] is False)),
    ),
    records=records,
)
(BASE / "t20-box-entry-method-2026-12-10.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: out[k] for k in ("denominator", "reproduction_vs_t07_recount",
                                      "ft_context_by_lane", "models", "model_increments")},
                 ensure_ascii=False, indent=1))
for label, a in axes_out.items():
    print(f'{a["w"]:5} {label}: n={a["n"]} k={a["categories"]} '
          f'eta2={a["xg_variance_explained_pct"]}% omega2={a["omega2_pct"]}% '
          f'shot={a["shot_variance_explained_pct"]}% p={a["permutation_p"]} '
          f'{"[結果込み]" if a["includes_outcome"] else ""}')
    for c, v in a["table"].items():
        print(f'    {c}: n={v["n"]} shot={v["shot_pct"]}% xG/局面={v["xg_per"]} '
              f'xG計={v["xg_total"]} ({v["xg_share_pct"]}%) 得点{v["goals"]}')

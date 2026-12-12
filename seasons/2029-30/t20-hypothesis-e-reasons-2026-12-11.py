#!/usr/bin/env python3
"""T-20 仮説E 理由の未分離分の測定（両チーム合算261局面、2026-12-11。決定C維持）。

前段 t20-hypothesis-e-pooled-2026-12-11: 「走って前向き」58局面 対「走って前向きでない」
83局面の xG/局面差 +0.0831 は、交絡10軸（チーム・線・場所・供給の種類・守備の配置・時間等）
を全部揃えても +0.0650（78%）残った。理由（体勢自体か、測っていない守備者の向き・速度・
前方のスペース・供給の質か）は未分離だった。本脚本はユーザー承認（2026-12-11）により、
同じ261局面の明細に理由候補を足して測る。戦術設定の変更・試行はしない（決定C）。

データ: t20-opponent-contrast-2026-12-11.py の extract_entries（FORMAT.md第9節・
fmlens_metrics.py 準拠: セットプレー除外区間方式、弾道を除いたエリア到達、1局面の
最初の進入、xGはシュート単位帰属のみ、クロスは蹴ったレーン別、ポケット＝ハーフ
スペースかつペナルティエリア内）をそのまま再実行し、進入フレーム等の内部参照だけを
明細に足すパッチを当てる（定義は不変）。angle・speed は同脚本の speed保持パーサー
（data/2029-30/angle-ledger/build_cross_ledger.py 由来）。既存JSON（相手側対照）の
261局面と seq_id で照合し、主要フィールド不一致があれば停止する。
境界は速度4.5m/s超・向き45度以内（ユーザー確定済み）。

理由候補の定義（結果を見る前に固定。進入瞬間＝ボールがエリアの線を越えたフレーム、
進入者の位置を基準。守備者はGKを除くフィールド選手。ゴール＝ゴール中央）:
 (1) 守備者側の速度×向き
   - 最寄り守備者がゴール側（守備者の縦位置が進入者よりゴール寄り）か
   - 最寄り守備者の身体の向きが進入者へ45度以内か／自ゴールへ45度以内か、速度（連続量＋4.5m/s超）
   - 「整った最寄り守備者」＝ゴール側 かつ 進入者へ45度以内
   - ゴール側の守備者のうち「戻り中」（4.5m/s超 かつ 自ゴールへ45度以内）が1人以上いるか、
     ゴール側守備者の平均速度
 (2) 前方のスペース
   - ゴール側の守備者の人数（進入者よりゴール寄りのフィールド守備者。0／1〜2／3人以上、連続量も）
   - シュートコースの遮断: 進入者→ゴール中央の線分から垂直距離1.0m以内（射影が線分内）に
     守備者がいるか（感度1.5m）。空き距離＝最初の遮断者までの線分上の距離、無ければゴールまで
   - ゴール方向±45度・8m以内の守備者の人数、最寄りのゴール側守備者までの距離
 (3) 供給が足元か前方か（パス・クロスのみ。運びは別区分で、足元に混ぜない）
   - 前方リードm ＝ 供給の終点（軌跡末端）の縦位置 − 蹴った瞬間の受け手の縦位置。
     前方へ（+3m超）／足元付近（-3〜+3m）／後方へ（-3m未満）／運び。感度は境界0m・5m。
     終点は通った供給の実現値であり、母数の条件付け（通った261局面）は前段と同じ。
   - 進入瞬間のボールと進入者の縦の差（ボールが何m前方か）、供給の速さ（距離/飛行秒）、弾道
 (補助) GKの位置（ゴールラインからの深さ、シュートコースからの垂直距離、進入者までの距離）、
   進入者の役割（平均縦位置の代理）と顔ぶれの集中。

時間順序の区別（本測定の要）:
 - 進入時点で決まっている軸: 上記(1)(2)(3)・GK・役割、および前段のチーム・線・時間・守備の配置。
   理由の判定はここまでで行う。
 - 結果を含む下流の軸: 受けた場所（前段M3以降）、中央エリアまで入ったか、ポケットからの供給、
   進入者本人が最初のシュートを打ったか、進入からシュートまでの秒数、受けた瞬間の速度維持。
   これらを揃えると差が縮んでも「理由が分かった」ことにはならず、経路の記述として別に置く。

方法: 主対照は前段と同じ「走って前向き58 対 走って前向きでない83」。
 - 理由候補1軸ずつの層別（分母つき）と標準化した差（速い141局面）。
 - 簡潔な段階回帰（261局面、4群。文脈＝チーム・線・入口からの時間 → ＋守備者の向き・速度
   → ＋前方のスペース → ＋供給の前方/足元 → 全部入り）。ブロックの入れる順序で寄与が
   変わるため、全部入りから1ブロックずつ抜く寄与も出す。
 - 前段M4（21パラメータ）の再現と、それに理由候補を足した感度（パラメータ過多のため参考）。
 - 下流軸を足した段は「経路まで揃えた上限」として分けて出す。
 - 区間は試合×チーム18組のクラスターブートストラップ90%区間（4000回、目安）。
 - 頑健性: ベレーザ戦除外、1試合ずつ抜く（生の差と簡潔全部入りの差）、遮断1.5m・リード境界の感度。
介入の見返り（指示で増やしたらどうなるか）は本測定では出ない。母数は通った供給への条件付け。

出力: t20-hypothesis-e-reasons-2026-12-11.json ＋ 図PNG
再実行: python3 t20-hypothesis-e-reasons-2026-12-11.py
"""
import collections, json, math, pathlib, statistics as st, sys

import numpy as np

BASE = pathlib.Path(__file__).resolve().parent

# --- Q-132（2026-12-12、承認A-6(1)）: 凍結assertの部分集合化 ---
# 既存9試合（発見標本）の日付。門（件数・照合・値のassert）は全行でなく
# この部分集合に対して旧件数を再現する形へ書き換えた。新規試合の行は
# 門の対象から外れるだけで、抽出・集計の流れからは落とさない。
# 定義・母数・境界は不変（postmatch-fixed-observation-2026-12-11.md §7-1）。
BASELINE_DATES = frozenset((
    "2029-08-26", "2029-09-01", "2029-09-16", "2029-09-22", "2029-09-26",
    "2029-10-07", "2029-10-13", "2029-10-20", "2029-10-24"))


def _base(rows):
    """既存9試合分の部分集合（発見標本）だけを返す。"""
    return [r for r in rows if r.get("date") in BASELINE_DATES]

sys.path.insert(0, str(BASE))
SEED, REPS = 20261211, 4000

# ------------------------------------------------------------ 抽出の再実行（定義不変、内部参照のみ追加）
_src = (BASE / "t20-opponent-contrast-2026-12-11.py").read_text(encoding="utf-8")
_head, _sep, _ = _src.partition("\n# ------------------------------------------------------------ 全試合\n")
assert _sep
_old = "        records.append(rec)\n    return records, ft_rows, dict(diag)"
_new = ('        rec.update(_k=k, _tick=bf["tick"], _halfL=halfL, _a=a, _ob=ob,\n'
        '                   _supply_i=(e["_i"] if e is not None else None),\n'
        '                   _supply_tick=(e["tick"] if e is not None else None),\n'
        '                   _completion_k=completion_k,\n'
        '                   _supply_traj=(e.get("traj") if e is not None else None),\n'
        '                   _supply_lat=(e["lat"] if e is not None else None),\n'
        '                   _supply_lon=(e["lon"] if e is not None else None))\n'
        "        records.append(rec)\n    return records, ft_rows, dict(diag)")
assert _head.count(_old) == 1
_head = _head.replace(_old, _new)
G = {"__file__": str(BASE / "t20-opponent-contrast-2026-12-11.py"), "__name__": "t20_opp_head"}
exec(compile(_head, "t20-opponent-contrast(head+refs)", "exec"), G)
B, Match, View = G["B"], G["Match"], G["View"]
extract_entries, angle_between, in_box = G["extract_entries"], G["angle_between"], G["in_box"]


def seg_dist(px, py, ax, ay, bx, by):
    """点Pと線分ABの垂直距離、Aからの射影距離。射影が線分外なら (None, t)。"""
    dx, dy = bx - ax, by - ay
    L = math.hypot(dx, dy)
    if L < 1e-9:
        return None, 0.0
    t = ((px - ax) * dx + (py - ay) * dy) / L
    if t < 0 or t > L:
        return None, t
    return abs((px - ax) * dy - (py - ay) * dx) / L, t


def enrich(M, team, r):
    """理由候補を進入瞬間の全選手位置から足す。"""
    V = View(M, team)
    halfL, k = r["_halfL"], r["_k"]
    bf = M.frames[k]
    rf, plist = V.players_at(bf["tick"])
    ent = next((p for p in plist if p["pid"] == r["entrant_pid"]), None)
    assert ent is not None, r["seq_id"]
    ex, ey = ent["lx"], ent["ay"]
    dfn = [p for p in plist if p["team"] == V.def_team]
    field = [p for p in dfn if p["slot"] != V.gk_def]
    gk = next((p for p in dfn if p["slot"] == V.gk_def), None)
    goal = (0.0, halfL)
    for p in field + ([gk] if gk else []):
        u = V.body_vector(rf["period"], p["angle"])
        p["_to_entrant"] = angle_between(u, (ex - p["lx"], ey - p["ay"]))
        p["_to_goal"] = angle_between(u, (goal[0] - p["lx"], goal[1] - p["ay"]))
        p["_d"] = math.hypot(p["lx"] - ex, p["ay"] - ey)
        p["_goal_side"] = p["ay"] > ey
    near = min(field, key=lambda p: p["_d"])
    gs = [p for p in field if p["_goal_side"]]
    goal_dist = math.hypot(goal[0] - ex, goal[1] - ey)

    def blockers(radius):
        out = []
        for p in field:
            d, t = seg_dist(p["lx"], p["ay"], ex, ey, *goal)
            if d is not None and d <= radius and t > 0.3:  # 進入者自身の位置は除く
                out.append((t, p))
        return sorted(out, key=lambda x: x[0])

    b10, b15 = blockers(1.0), blockers(1.5)
    cone = [p for p in field if p["_d"] <= 8 and
            (angle_between(( (goal[0]-ex)/goal_dist, (goal[1]-ey)/goal_dist),
                           (p["lx"] - ex, p["ay"] - ey)) or 999) <= 45]
    returning = [p for p in gs if (p["speed_ms"] or 0) > 4.5 and (p["_to_goal"] or 999) <= 45]
    r.update(
        near_def_dist_m=round(near["_d"], 2),
        near_def_goal_side=bool(near["_goal_side"]),
        near_def_speed_ms=near["speed_ms"],
        near_def_fast=bool((near["speed_ms"] or 0) > 4.5),
        near_def_facing_entrant_deg=near["_to_entrant"],
        near_def_facing_entrant=bool((near["_to_entrant"] or 999) <= 45),
        near_def_facing_goal_deg=near["_to_goal"],
        near_def_facing_goal=bool((near["_to_goal"] or 999) <= 45),
        near_def_set=bool(near["_goal_side"] and (near["_to_entrant"] or 999) <= 45),
        goal_side_n=len(gs),
        goal_side_band=("ゴール側0人" if not gs else "ゴール側1〜2人" if len(gs) <= 2 else "ゴール側3人以上"),
        goal_side_mean_speed=(round(st.mean([p["speed_ms"] or 0 for p in gs]), 2) if gs else None),
        returning_n=len(returning),
        returning_any=bool(returning),
        lane_blocked_10=bool(b10), lane_blocked_15=bool(b15),
        lane_blockers_10=len(b10),
        clear_dist_m=round(b10[0][0] if b10 else goal_dist, 2),
        entrant_goal_dist_m=round(goal_dist, 2),
        cone8_n=len(cone),
        nearest_goal_side_m=(round(min(p["_d"] for p in gs), 2) if gs else None),
        gk_depth_m=(round(halfL - gk["ay"], 2) if gk else None),
        gk_lx=(round(gk["lx"], 2) if gk else None),
        gk_dist_m=(round(gk["_d"], 2) if gk else None),
        gk_lane_dist_m=(lambda d: round(d, 2) if d is not None else None)(
            seg_dist(gk["lx"], gk["ay"], ex, ey, *goal)[0]) if gk else None,
        ball_ahead_m=round((halfL - r["ball_entry_depth_m"]) - ey, 2),
    )
    # (3) 供給が足元か前方か
    r.update(supply_lead_m=None, supply_speed_ms=None, entrant_travel_flight_m=None,
             supply_lead4="運び" if r["what_choice"] == "運び" else None)
    if r["_supply_i"] is not None and r["what_choice"] in ("パス", "クロス", "スローイン"):
        kf = M.frames[r["_supply_i"]]
        _, kplist = V.players_at(kf["tick"])
        recv_kick = next((p for p in kplist if p["pid"] == r["entrant_pid"]), None)
        end = None
        if r["_supply_traj"]:
            end = V.conv(kf["per"], r["_supply_traj"][-1][0], r["_supply_traj"][-1][1])
        if recv_kick is not None and end is not None:
            lead = end[1] - recv_kick["ay"]
            r["supply_lead_m"] = round(lead, 2)
            r["supply_lead4"] = ("前方へ出された（+3m超）" if lead > 3 else
                                 "後方へ・戻って受ける（-3m未満）" if lead < -3 else "足元付近（±3m）")
            r["entrant_travel_flight_m"] = round(math.hypot(ex - recv_kick["lx"], ey - recv_kick["ay"]), 2)
            r["entrant_speed_at_kick_ms"] = recv_kick["speed_ms"]
        ck = r["_completion_k"]
        if ck is not None and r.get("supply_dist_m"):
            secs = (M.frames[ck]["dt"] - kf["dt"]) / 4
            r["supply_flight_s"] = round(secs, 2)
            r["supply_speed_ms"] = round(r["supply_dist_m"] / secs, 2) if secs > 0 else None
    # 下流（結果を含む。理由の判定には使わない）
    r["down_entrant_shoots"] = bool(r.get("shooter_pid") is not None
                                    and r["shooter_pid"] == r["entrant_pid"])
    r["down_central"] = r["reached_central_box"] == "中央エリアまで入った"
    r["down_speed_retained"] = (round(r["reception_speed_ms"] - r["entry_speed_ms"], 2)
                                if r.get("reception_speed_ms") is not None else None)
    return r


rows = []
for m in B.collect_matches():
    M = Match(m)
    for f in M.frames:
        rf = M.raw_by_tick.get(f["tick"])
        f["period"], f["displayTick"] = f["per"], f["dt"]
        f["ballZ"] = rf["ballZ"] if rf else 0
        f["_ball"] = (f["blx"], f["bay"])
    for lab, team in (("ノジマ", M.noj), ("相手", M.opp)):
        recs, _, _ = extract_entries(M, m, team, lab)
        for r in recs:
            r["team"] = lab
            if r.get("how_speed_x_facing"):
                enrich(M, team, r)
            rows.append(r)
    print(m["date"], m["opponent"], len(rows), flush=True)

ent = [r for r in rows if r.get("how_speed_x_facing")]
# 既存JSONとの照合（母数が同じ261局面であること）
_old = json.loads((BASE / "t20-opponent-contrast-2026-12-11.json").read_text(encoding="utf-8"))
_old_by = {r["seq_id"]: r for t in ("ノジマ", "相手") for r in _old["teams"][t]["records"]}
assert len(_base(rows)) == 585 and len(_base(ent)) == 261, (len(_base(rows)), len(_base(ent)))  # Q-132
_mm = collections.Counter()
for r in _base(rows):
    o = _old_by.get(r["seq_id"])
    if o is None:
        _mm["seq_idなし"] += 1; continue
    for f in ("how_speed_x_facing", "xg", "shots", "goals", "entry_edge", "what_choice",
              "entrant_pid", "entry_speed_ms", "entry_facing_goal_deg", "where_reception_region"):
        if r.get(f) != o.get(f):
            _mm[f] += 1
assert not _mm, dict(_mm)
print("REPRO OK 585局面・進入者261、既存明細と主要フィールド一致")

FF, FNF = "走って（4.5m/s超）・前向き", "走って（4.5m/s超）・前向きでない"
SF, SNF = "走らず（4.5m/s以下）・前向き", "走らず（4.5m/s以下）・前向きでない"
GROUPS = [FF, FNF, SF, SNF]
SHORT = {FF: "走って・前向き", FNF: "走って・前向きでない", SF: "走らず・前向き", SNF: "走らず・前向きでない"}
for r in ent:
    r["group"] = r["how_speed_x_facing"]
    r["shot_phase"] = 1.0 if r["shots"] > 0 else 0.0
    r["edge3"] = (r["entry_edge"] if r["entry_edge"] in ("手前側の線から", "側面の線から")
                  else "その他（角・開始時すでにエリア内）")
    r["supply4"] = ("運び" if r["what_choice"] == "運び" else "クロス" if r["what_choice"] == "クロス"
                    else "パス（ワイドから）" if r["kick_lane"] == "ワイド"
                    else "パス（中央・ハーフスペースから）")
    r["transition3"] = {"ファイナルサードで奪って進入": "ファイナルサードで奪って",
                        "後方・中盤から15秒以内に進入（速い攻撃）": "後方・中盤から15秒以内",
                        "後方・中盤から15秒超かけて進入（保持）": "後方・中盤から15秒超"}[r["when_transition"]]
    r["cluster"] = f'{r["date"]}-{r["team"]}'
    r["is_cross"] = 1.0 if r["what_choice"] == "クロス" else 0.0
    # 欠損の扱い（明記）: ゴール側0人の平均速度・最寄り距離は中央値で埋めず、回帰には入れない
    assert r["supply_lead4"] is not None, (r["seq_id"], r["what_choice"])
assert sum(r["group"] == FF for r in _base(ent)) == 58 and sum(r["group"] == FNF for r in _base(ent)) == 83  # Q-132


def agg(rs):
    n = len(rs)
    if not n:
        return dict(n=0)
    return dict(n=n, xg=round(sum(r["xg"] for r in rs), 3),
                xg_per=round(sum(r["xg"] for r in rs) / n, 4),
                shots=sum(r["shots"] for r in rs), shot_phases=sum(r["shots"] > 0 for r in rs),
                shot_rate=round(sum(r["shots"] > 0 for r in rs) / n, 4),
                goals=sum(r["goals"] for r in rs))


def med(rs, k, nd=2):
    xs = [r[k] for r in rs if r.get(k) is not None]
    return round(st.median(xs), nd) if xs else None


out = dict(title="T-20 仮説E 理由の未分離分の測定（両チーム合算261局面）",
           population=dict(overall=agg(ent), groups={SHORT[g]: agg([r for r in ent if r["group"] == g]) for g in GROUPS},
                           clusters=len(set(r["cluster"] for r in ent))),
           missing={k: sum(r.get(k) is None for r in ent) for k in
                    ("supply_lead_m", "supply_speed_ms", "goal_side_mean_speed", "nearest_goal_side_m",
                     "gk_lane_dist_m", "near_def_facing_entrant_deg")})

# ------------------------------------------------------------ 理由候補の偏り（4群）
CONT = [("near_def_dist_m", "最寄り守備者までの距離m"), ("near_def_speed_ms", "最寄り守備者の速度m/s"),
        ("near_def_facing_entrant_deg", "最寄り守備者の向きと進入者への方向の角度"),
        ("near_def_facing_goal_deg", "最寄り守備者の向きと自ゴールへの方向の角度"),
        ("goal_side_n", "ゴール側の守備者の人数"), ("goal_side_mean_speed", "ゴール側守備者の平均速度m/s"),
        ("returning_n", "戻り中のゴール側守備者の人数"), ("clear_dist_m", "シュートコースの空き距離m"),
        ("cone8_n", "ゴール方向±45度・8m以内の守備者"), ("nearest_goal_side_m", "最寄りのゴール側守備者m"),
        ("entrant_goal_dist_m", "進入者からゴール中央m"), ("ball_ahead_m", "進入瞬間にボールが進入者より前方m"),
        ("supply_lead_m", "供給の前方リードm（パス・クロスのみ）"), ("supply_speed_ms", "供給の速さm/s"),
        ("gk_depth_m", "GKのゴールラインからの深さm"), ("gk_lane_dist_m", "GKとシュートコースの垂直距離m"),
        ("gk_dist_m", "GKまでの距離m"), ("entry_speed_ms", "進入者の速度m/s")]
BOOLS = [("near_def_goal_side", "最寄り守備者がゴール側"), ("near_def_fast", "最寄り守備者が4.5m/s超"),
         ("near_def_facing_entrant", "最寄り守備者が進入者へ45度以内"),
         ("near_def_facing_goal", "最寄り守備者が自ゴールへ45度以内"),
         ("near_def_set", "整った最寄り守備者（ゴール側＋進入者へ向き）"),
         ("returning_any", "戻り中のゴール側守備者が1人以上"),
         ("lane_blocked_10", "シュートコース1.0m以内に守備者"), ("lane_blocked_15", "シュートコース1.5m以内に守備者")]
out["reasons_by_group"] = {}
for g in GROUPS:
    rs = [r for r in ent if r["group"] == g]
    out["reasons_by_group"][SHORT[g]] = dict(
        n=len(rs), medians={lab: med(rs, k) for k, lab in CONT},
        means={lab: (round(st.mean([r[k] for r in rs if r.get(k) is not None]), 2)
                     if any(r.get(k) is not None for r in rs) else None) for k, lab in CONT},
        shares={lab: dict(n=sum(bool(r[k]) for r in rs), denom=len(rs),
                          rate=round(sum(bool(r[k]) for r in rs) / len(rs), 4)) for k, lab in BOOLS},
        supply_lead4=dict(collections.Counter(r["supply_lead4"] for r in rs)),
        goal_side_band=dict(collections.Counter(r["goal_side_band"] for r in rs)),
        entrant_role=dict(collections.Counter(str(r["entrant_role"]) for r in rs)),
        downstream=dict(entrant_shoots=sum(r["down_entrant_shoots"] for r in rs),
                        central=sum(r["down_central"] for r in rs),
                        seconds_entry_to_shot_med=med(rs, "seconds_entry_to_shot"),
                        speed_retained_med=med(rs, "down_speed_retained")))

# ------------------------------------------------------------ 1軸ずつの層別・標準化（速い141局面）
for r in ent:  # 層別用のラベル
    r["ax_near_set"] = "整った最寄り守備者あり" if r["near_def_set"] else "整った最寄り守備者なし"
    r["ax_near_side"] = "最寄り守備者がゴール側" if r["near_def_goal_side"] else "最寄り守備者がゴール側でない"
    r["ax_near_face"] = "最寄り守備者が進入者へ向き" if r["near_def_facing_entrant"] else "最寄り守備者が進入者へ向いていない"
    r["ax_near_fast"] = "最寄り守備者が走っている" if r["near_def_fast"] else "最寄り守備者が走っていない"
    r["ax_returning"] = "戻り中の守備者あり" if r["returning_any"] else "戻り中の守備者なし"
    r["ax_blocked"] = "シュートコースに守備者あり" if r["lane_blocked_10"] else "シュートコースが空いている"
    r["ax_blocked15"] = "シュートコース1.5mに守備者あり" if r["lane_blocked_15"] else "シュートコース1.5mが空いている"
    r["ax_near_goalface"] = "最寄り守備者が自ゴールへ向き（戻る向き）" if r["near_def_facing_goal"] else "最寄り守備者が自ゴールへ向いていない"
    r["ax_cone"] = "前方8m・±45度に0人" if r["cone8_n"] == 0 else "前方8m・±45度に1人" if r["cone8_n"] == 1 else "前方8m・±45度に2人以上"
    r["ax_gk"] = "GKがゴールラインから3m以内" if (r["gk_depth_m"] or 99) <= 3 else "GKが3mより前"
    r["ax_role"] = r["entrant_role"] or "不明"
    lead = r["supply_lead_m"]
    r["ax_lead0"] = ("運び" if r["what_choice"] == "運び" else "前方へ（0m超）" if (lead or 0) > 0 else "足元・後方（0m以下）")
    r["ax_lead5"] = ("運び" if r["what_choice"] == "運び" else "大きく前方へ（+5m超）" if (lead or 0) > 5
                     else "後方へ（-5m未満）" if (lead or 0) < -5 else "足元付近（±5m）")
    r["ax_central_down"] = "中央エリアまで入った" if r["down_central"] else "中央エリアに入らず"

AXES = [("ax_near_side", "最寄り守備者がゴール側か", ["最寄り守備者がゴール側", "最寄り守備者がゴール側でない"]),
        ("ax_near_face", "最寄り守備者の向き（進入者へ）", ["最寄り守備者が進入者へ向き", "最寄り守備者が進入者へ向いていない"]),
        ("ax_near_fast", "最寄り守備者の速度", ["最寄り守備者が走っている", "最寄り守備者が走っていない"]),
        ("ax_near_set", "整った最寄り守備者（ゴール側＋向き）", ["整った最寄り守備者あり", "整った最寄り守備者なし"]),
        ("ax_near_goalface", "最寄り守備者の向き（自ゴールへ）", ["最寄り守備者が自ゴールへ向き（戻る向き）", "最寄り守備者が自ゴールへ向いていない"]),
        ("ax_returning", "戻り中のゴール側守備者", ["戻り中の守備者あり", "戻り中の守備者なし"]),
        ("goal_side_band", "ゴール側の守備者の人数", ["ゴール側0人", "ゴール側1〜2人", "ゴール側3人以上"]),
        ("ax_blocked", "シュートコースの遮断（1.0m）", ["シュートコースに守備者あり", "シュートコースが空いている"]),
        ("ax_cone", "前方の守備者（8m・±45度）", ["前方8m・±45度に0人", "前方8m・±45度に1人", "前方8m・±45度に2人以上"]),
        ("supply_lead4", "供給が足元か前方か（±3m、運び別）",
         ["前方へ出された（+3m超）", "足元付近（±3m）", "後方へ・戻って受ける（-3m未満）", "運び"]),
        ("ax_gk", "GKの位置（補助）", ["GKがゴールラインから3m以内", "GKが3mより前"]),
        ("ax_role", "進入者の役割（補助）", sorted(set(r["ax_role"] for r in ent)))]
DOWN_AXES = [("where_reception_region", "受けた場所（下流）", ["中央エリア", "ポケット", "エリア外"]),
             ("ax_central_down", "中央エリアまで入ったか（下流・結果を含む）", ["中央エリアまで入った", "中央エリアに入らず"])]
SENS_AXES = [("ax_blocked15", "シュートコースの遮断（1.5m感度）", ["シュートコース1.5mに守備者あり", "シュートコース1.5mが空いている"]),
             ("ax_lead0", "供給のリード境界0m（感度）", ["前方へ（0m超）", "足元・後方（0m以下）", "運び"]),
             ("ax_lead5", "供給のリード境界5m（感度）", ["大きく前方へ（+5m超）", "足元付近（±5m）", "後方へ（-5m未満）", "運び"])]


def standardized(rs, key, order):
    layers, wsum = [], 0
    for v in order:
        a = [r for r in rs if r.get(key) == v and r["group"] == FF]
        b = [r for r in rs if r.get(key) == v and r["group"] == FNF]
        if a and b:
            layers.append((v, len(a) + len(b), a, b)); wsum += len(a) + len(b)
    if not wsum:
        return None
    res = dict(n_used=wsum, layers_used=[v for v, *_ in layers],
               layers_dropped=[v for v in order if v not in [x[0] for x in layers]])
    for ok, f in (("xg", lambda r: r["xg"]), ("shot_rate", lambda r: r["shot_phase"])):
        m1 = sum(w * st.mean([f(r) for r in a]) for _, w, a, b in layers) / wsum
        m0 = sum(w * st.mean([f(r) for r in b]) for _, w, a, b in layers) / wsum
        res[ok] = dict(ff=round(m1, 4), ref=round(m0, 4), diff=round(m1 - m0, 4))
    return res


fast = [r for r in ent if r["group"] in (FF, FNF)]
out["raw_main"] = dict(n1=58, n0=83, ff=agg([r for r in ent if r["group"] == FF]),
                       fnf=agg([r for r in ent if r["group"] == FNF]),
                       xg_diff=round(st.mean([r["xg"] for r in ent if r["group"] == FF])
                                     - st.mean([r["xg"] for r in ent if r["group"] == FNF]), 4),
                       shot_diff=round(st.mean([r["shot_phase"] for r in ent if r["group"] == FF])
                                       - st.mean([r["shot_phase"] for r in ent if r["group"] == FNF]), 4))
for name, axes in (("strata_entry_time", AXES), ("strata_downstream", DOWN_AXES), ("strata_sensitivity", SENS_AXES)):
    out[name] = {lab: dict(field=key,
                           table={v: dict(fast_all=agg([r for r in fast if r.get(key) == v]),
                                          ff=agg([r for r in fast if r.get(key) == v and r["group"] == FF]),
                                          fnf=agg([r for r in fast if r.get(key) == v and r["group"] == FNF]),
                                          all261=agg([r for r in ent if r.get(key) == v])) for v in order},
                           standardized=standardized(fast, key, order))
                 for key, lab, order in axes}

# 顔ぶれの集中（補助）
out["faces"] = {}
for t in ("ノジマ", "相手"):
    rs = [r for r in ent if r["team"] == t]
    c = collections.Counter(r["entrant_pid"] for r in rs)
    out["faces"][t] = dict(n=len(rs), distinct=len(c), top_counts=sorted(c.values(), reverse=True)[:6],
                           ff_distinct=len(set(r["entrant_pid"] for r in rs if r["group"] == FF)),
                           ff_n=sum(r["group"] == FF for r in rs),
                           fnf_distinct=len(set(r["entrant_pid"] for r in rs if r["group"] == FNF)),
                           fnf_n=sum(r["group"] == FNF for r in rs),
                           both_groups_pids=len(set(r["entrant_pid"] for r in rs if r["group"] == FF)
                                                & set(r["entrant_pid"] for r in rs if r["group"] == FNF)))

# ------------------------------------------------------------ 段階回帰
CATS = {"team": (["ノジマ", "相手"], "ノジマ"),
        "edge3": (["手前側の線から", "側面の線から", "その他（角・開始時すでにエリア内）"], "側面の線から"),
        "when_ft": (["入口から5秒以内", "入口から5〜15秒", "入口から15秒超"], "入口から15秒超"),
        "transition3": (["ファイナルサードで奪って", "後方・中盤から15秒以内", "後方・中盤から15秒超"], "後方・中盤から15秒超"),
        "why_line": (["ラインがエリアの外（16.5m超）", "ラインがエリア内（10〜16.5m）", "ラインが深い（ゴールから10m以内）"],
                     "ラインが深い（ゴールから10m以内）"),
        "why_nearest_opp": (["最寄り相手2m未満", "最寄り相手2〜4m", "最寄り相手4m超"], "最寄り相手2m未満"),
        "supply4": (["パス（中央・ハーフスペースから）", "パス（ワイドから）", "クロス", "運び"], "運び"),
        "where_reception_region": (["中央エリア", "ポケット", "エリア外"], "エリア外"),
        "supply_lead4": (["前方へ出された（+3m超）", "足元付近（±3m）", "後方へ・戻って受ける（-3m未満）", "運び"], "運び"),
        "goal_side_band": (["ゴール側0人", "ゴール側1〜2人", "ゴール側3人以上"], "ゴール側3人以上"),
        "ax_role": (sorted(set(r["ax_role"] for r in ent)), "後方寄り" if "後方寄り" in set(r["ax_role"] for r in ent)
                    else sorted(set(r["ax_role"] for r in ent))[0])}
for r in ent:  # 回帰用の0/1・連続量
    r["b_near_goal_side"] = float(r["near_def_goal_side"])
    r["b_near_facing"] = float(r["near_def_facing_entrant"])
    r["b_returning"] = float(r["returning_any"])
    r["b_blocked"] = float(r["lane_blocked_10"])
    r["b_central_down"] = float(r["down_central"])
    r["b_near_facing_goal"] = float(r["near_def_facing_goal"])
    r["lead_m_carry0"] = r["supply_lead_m"] or 0.0  # 感度用（運びは0、区分はsupply_lead4が保持）
CTX = ["team", "edge3", "when_ft"]
DEF = ["b_near_goal_side", "b_near_facing", "near_def_speed_ms", "b_returning"]
SPACE = ["goal_side_n", "b_blocked", "entrant_goal_dist_m"]
SUPPLY = ["supply_lead4", "is_cross"]
AUX = ["gk_depth_m", "ax_role"]
PREV_M4 = ["team", "transition3", "why_line", "why_nearest_opp", "opp_in_box", "edge3",
           "supply4", "where_reception_region", "when_ft"]
MODELS = {
    "M0 群のみ": [],
    "C1 文脈（チーム・線・入口からの時間）": CTX,
    "C2 C1＋守備者の向き・速度": CTX + DEF,
    "C3 C2＋前方のスペース": CTX + DEF + SPACE,
    "C4 C3＋供給が足元か前方か（進入時点で全部入り）": CTX + DEF + SPACE + SUPPLY,
    "C5 C4＋GK・役割（補助）": CTX + DEF + SPACE + SUPPLY + AUX,
    "D1 C4＋受けた場所（下流）": CTX + DEF + SPACE + SUPPLY + ["where_reception_region"],
    "D2 D1＋中央まで入ったか（下流・結果を含む上限）": CTX + DEF + SPACE + SUPPLY + ["where_reception_region", "b_central_down"],
    "P1 前段M4の再現": PREV_M4,
    "P2 前段M4＋理由候補（参考・パラメータ過多）": PREV_M4 + DEF + ["goal_side_n", "b_blocked"] + ["supply_lead4"],
    "X1 理由候補のみ（文脈なし）": DEF + SPACE + SUPPLY,
    "X2 C4から守備者の向き・速度を抜く": CTX + SPACE + SUPPLY,
    "X3 C4から前方のスペースを抜く": CTX + DEF + SUPPLY,
    "X4 C4から供給の前方/足元を抜く": CTX + DEF + SPACE,
    # 分解（スペース段の縮小が距離か守備者の配置か／自ゴールへ向く守備者／リード連続量）
    "S1 C2＋スペースのみ（ゴール側人数・遮断、距離なし）": CTX + DEF + ["goal_side_n", "b_blocked"],
    "S2 C2＋進入者からゴールまでの距離のみ": CTX + DEF + ["entrant_goal_dist_m"],
    "S3 C2＋最寄り守備者が自ゴールへ向き": CTX + DEF + ["b_near_facing_goal"],
    "C4b C4＋最寄り守備者が自ゴールへ向き": CTX + DEF + SPACE + SUPPLY + ["b_near_facing_goal"],
    "C4c C4からゴールまでの距離を抜く": CTX + DEF + ["goal_side_n", "b_blocked"] + SUPPLY,
    "C4d C4＋前方リード連続量（運び0）": CTX + DEF + SPACE + SUPPLY + ["lead_m_carry0"],
    "C4e C4b＋前方リード連続量（進入時点の最大形）": CTX + DEF + SPACE + SUPPLY + ["b_near_facing_goal", "lead_m_carry0"],
}


def columns(spec):
    cols = ["定数", SHORT[FF], SHORT[SF], SHORT[SNF]]
    for k in spec:
        if k in CATS:
            order, ref = CATS[k]
            cols += [f"{k}={v}" for v in order if v != ref]
        else:
            cols.append(k)
    return cols


def design(rs, spec):
    cols = columns(spec)
    X = np.zeros((len(rs), len(cols)))
    for i, r in enumerate(rs):
        X[i, 0] = 1
        for j, g in enumerate((FF, SF, SNF), start=1):
            X[i, j] = 1.0 if r["group"] == g else 0.0
        j = 4
        for k in spec:
            if k in CATS:
                order, ref = CATS[k]
                for v in order:
                    if v == ref:
                        continue
                    X[i, j] = 1.0 if r.get(k) == v else 0.0; j += 1
            else:
                X[i, j] = float(r[k] or 0.0); j += 1
    return X, cols


def ols(X, y):
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    return beta


clusters = sorted(set(r["cluster"] for r in ent))
idx_by_cluster = {c: [i for i, r in enumerate(ent) if r["cluster"] == c] for c in clusters}
rng = np.random.default_rng(SEED)
boot_idx = [[i for c in rng.choice(clusters, size=len(clusters), replace=True)
             for i in idx_by_cluster[c]] for _ in range(REPS)]
out["models"] = {}
for mname, spec in MODELS.items():
    X, cols = design(ent, spec)
    entry = dict(n=len(ent), parameters=len(cols), covariates=spec, columns=cols)
    for ykey, ylab in (("xg", "xg_per_phase"), ("shot_phase", "shot_rate")):
        y = np.array([float(r[ykey]) for r in ent])
        beta = ols(X, y)
        resid = y - X @ beta
        boots = np.array([ols(X[ix], y[ix]) for ix in boot_idx])
        def ci(v):
            return [round(float(np.percentile(v, 5)), 4), round(float(np.percentile(v, 95)), 4)]
        j = cols.index(SHORT[FF])
        entry[ylab] = dict(
            r2=round(1 - float(resid @ resid) / float(((y - y.mean()) ** 2).sum()), 4),
            main_diff=round(float(beta[j]), 4), ci90_cluster=ci(boots[:, j]),
            boot_share_positive=round(float(np.mean(boots[:, j] > 0)), 3),
            slow_facing_diff=round(float(beta[2] - beta[3]), 4),
            coefficients={c: dict(coef=round(float(beta[i]), 4), ci90_cluster=ci(boots[:, i]))
                          for i, c in enumerate(cols)})
    out["models"][mname] = entry
    print(mname, "p=", entry["parameters"], "xG", entry["xg_per_phase"]["main_diff"],
          entry["xg_per_phase"]["ci90_cluster"], "shot", entry["shot_rate"]["main_diff"],
          entry["shot_rate"]["ci90_cluster"], flush=True)

raw = out["raw_main"]["xg_diff"]
out["explained"] = {m: dict(xg_diff=out["models"][m]["xg_per_phase"]["main_diff"],
                            remaining_share=round(out["models"][m]["xg_per_phase"]["main_diff"] / raw, 3),
                            shot_diff=out["models"][m]["shot_rate"]["main_diff"],
                            shot_remaining_share=round(out["models"][m]["shot_rate"]["main_diff"]
                                                       / out["raw_main"]["shot_diff"], 3))
                    for m in MODELS}

# ------------------------------------------------------------ 頑健性
def main_diff(rs, spec):
    if sum(r["group"] == FF for r in rs) < 3 or sum(r["group"] == FNF for r in rs) < 3:
        return None
    X, cols = design(rs, spec)
    return {y: round(float(ols(X, np.array([float(r[y]) for r in rs]))[cols.index(SHORT[FF])]), 4)
            for y in ("xg", "shot_phase")}


C4 = MODELS["C4 C3＋供給が足元か前方か（進入時点で全部入り）"]
nonb = [r for r in ent if not r["beleza"]]
out["robustness"] = dict(
    exclude_beleza=dict(n=len(nonb), ff=sum(r["group"] == FF for r in nonb),
                        fnf=sum(r["group"] == FNF for r in nonb),
                        raw=main_diff(nonb, []), context=main_diff(nonb, CTX), c4=main_diff(nonb, C4),
                        groups={SHORT[g]: agg([r for r in nonb if r["group"] == g]) for g in GROUPS}),
    leave_one_match_out={}, by_team={})
for d in sorted(set(r["date"] for r in ent)):
    rs = [r for r in ent if r["date"] != d]
    out["robustness"]["leave_one_match_out"][d] = dict(
        n=len(rs), opponent=next(r["opponent"] for r in ent if r["date"] == d),
        raw=main_diff(rs, []), c4=main_diff(rs, C4))
for t in ("ノジマ", "相手"):
    rs = [r for r in ent if r["team"] == t]
    spec = [k for k in C4 if k != "team"]
    out["robustness"]["by_team"][t] = dict(
        n=len(rs), ff=sum(r["group"] == FF for r in rs), fnf=sum(r["group"] == FNF for r in rs),
        raw=main_diff(rs, []), c4_no_team=main_diff(rs, spec),
        reasons_ff={lab: med([r for r in rs if r["group"] == FF], k) for k, lab in CONT[:13]},
        reasons_fnf={lab: med([r for r in rs if r["group"] == FNF], k) for k, lab in CONT[:13]},
        supply_ff=dict(collections.Counter(r["supply_lead4"] for r in rs if r["group"] == FF)),
        supply_fnf=dict(collections.Counter(r["supply_lead4"] for r in rs if r["group"] == FNF)))
# xG上位局面の影響
top3 = sorted(ent, key=lambda r: -r["xg"])[:3]
rs = [r for r in ent if r not in top3]
out["robustness"]["exclude_top3_xg"] = dict(n=len(rs), raw=main_diff(rs, []), c4=main_diff(rs, C4),
                                            top3=[dict(seq_id=r["seq_id"], group=SHORT[r["group"]], xg=r["xg"],
                                                       supply_lead4=r["supply_lead4"], goal_side_n=r["goal_side_n"],
                                                       lane_blocked_10=r["lane_blocked_10"]) for r in top3])
# 機械的な重なり: 供給リードと進入者の向き・速度（パス・クロスのみ）
pc = [r for r in ent if r["supply_lead_m"] is not None]
out["overlap"] = dict(
    pass_cross_n=len(pc),
    corr_lead_facing_deg=round(float(np.corrcoef([r["supply_lead_m"] for r in pc],
                                                 [r["entry_facing_goal_deg"] for r in pc])[0, 1]), 3),
    corr_lead_speed=round(float(np.corrcoef([r["supply_lead_m"] for r in pc],
                                            [r["entry_speed_ms"] for r in pc])[0, 1]), 3),
    corr_goalside_facing_deg=round(float(np.corrcoef([r["goal_side_n"] for r in ent],
                                                     [r["entry_facing_goal_deg"] for r in ent])[0, 1]), 3),
    carry_only=dict(n=sum(r["what_choice"] == "運び" for r in ent),
                    ff=agg([r for r in ent if r["what_choice"] == "運び" and r["group"] == FF]),
                    fnf=agg([r for r in ent if r["what_choice"] == "運び" and r["group"] == FNF])))

# 探索的診断（事後。リード連続量が効いたため帯で中身を見る。帯の境界は分布を見てから置いたので
# 確認的な数字ではなく、次に母数を重ねて確かめる仮説の材料としてのみ読む）
out["lead_bands_exploratory"] = {}
for lo, hi, lab in ((-999, 3, "足元・後方（3m以下）"), (3, 8, "前方3〜8m"), (8, 14, "前方8〜14m"),
                    (14, 20, "前方14〜20m"), (20, 999, "前方20m超")):
    rs = [r for r in ent if r["supply_lead_m"] is not None and lo < r["supply_lead_m"] <= hi]
    out["lead_bands_exploratory"][lab] = dict(
        all=agg(rs), **{SHORT[g]: agg([r for r in rs if r["group"] == g]) for g in GROUPS},
        edges=dict(collections.Counter(r["edge3"] for r in rs)),
        supply=dict(collections.Counter(r["supply4"] for r in rs)),
        entrant_goal_dist_med=med(rs, "entrant_goal_dist_m"))
out["lead_bands_exploratory"]["運び（参考）"] = dict(
    all=agg([r for r in ent if r["what_choice"] == "運び"]),
    **{SHORT[g]: agg([r for r in ent if r["what_choice"] == "運び" and r["group"] == g]) for g in GROUPS})

KEEP = ["date", "opponent", "team", "seq_id", "beleza", "group", "xg", "shots", "goals",
        "entry_edge", "what_choice", "supply4", "supply_lead4", "supply_lead_m", "supply_speed_ms",
        "near_def_dist_m", "near_def_goal_side", "near_def_speed_ms", "near_def_facing_entrant_deg",
        "near_def_facing_goal_deg", "near_def_set", "goal_side_n", "goal_side_band", "returning_n",
        "lane_blocked_10", "lane_blocked_15", "clear_dist_m", "cone8_n", "entrant_goal_dist_m",
        "ball_ahead_m", "gk_depth_m", "gk_lane_dist_m", "entrant_role", "entrant_pid",
        "entry_speed_ms", "entry_facing_goal_deg", "where_reception_region", "when_ft",
        "down_entrant_shoots", "down_central", "seconds_entry_to_shot"]
out["records"] = [{k: r.get(k) for k in KEEP} for r in ent]
(BASE / "t20-hypothesis-e-reasons-2026-12-11.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: out[k] for k in ("raw_main", "explained", "missing", "overlap")},
                 ensure_ascii=False, indent=1))

# ------------------------------------------------------------ 図
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
    if pathlib.Path(p).exists():
        font_manager.fontManager.addfont(p)
        plt.rcParams["font.family"] = "Noto Sans CJK JP"
NAVY, TEAL, GRAY, RUST = "#1b2a4a", "#0e7c7b", "#8a8f98", "#b5541e"
fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.6), gridspec_kw=dict(width_ratios=[1.15, 1]))
fig.suptitle("T-20 仮説E 理由の測定：「走って前向き」58局面 対「走って前向きでない」83局面の差はどこまで縮むか\n"
             "（両チーム合算261局面・9試合オープンプレー。区間は試合×チーム18組の90%区間）",
             fontsize=12, color=NAVY, weight="bold")
stages = [("M0 群のみ", "生の差"), ("C1 文脈（チーム・線・入口からの時間）", "＋文脈（チーム・線・時間）"),
          ("C2 C1＋守備者の向き・速度", "＋守備者の向き・速度"), ("C3 C2＋前方のスペース", "＋前方のスペース\n＋ゴールまでの距離"),
          ("C4 C3＋供給が足元か前方か（進入時点で全部入り）", "＋供給が足元か前方か\n（進入時点で全部入り）"),
          ("C5 C4＋GK・役割（補助）", "＋GK・役割（補助）"),
          ("C4e C4b＋前方リード連続量（進入時点の最大形）", "＋守備者が自ゴールへ向き\n＋前方リード連続量（最大形）"),
          ("D2 D1＋中央まで入ったか（下流・結果を含む上限）", "＋下流（受けた場所・中央到達）\n※結果を含む上限")]
ax = axes[0]
ys = list(range(len(stages)))[::-1]
for y, (m, _) in zip(ys, stages):
    e = out["models"][m]["xg_per_phase"]
    col = RUST if m.startswith("D") else TEAL if m.startswith("C4") else NAVY
    ax.errorbar(e["main_diff"], y, xerr=[[e["main_diff"] - e["ci90_cluster"][0]],
                                         [e["ci90_cluster"][1] - e["main_diff"]]],
                fmt="o", color=col, ecolor=col, capsize=3, ms=6)
    ax.text(e["ci90_cluster"][1] + .004, y, f"{e['main_diff']:+.4f}", va="center", fontsize=9)
ax.axvline(0, color=GRAY, lw=1)
ax.set_yticks(ys); ax.set_yticklabels([s[1] for s in stages], fontsize=9)
ax.set_title("段階調整：xG／局面の差（分母261局面）", fontsize=11)
ax.set_xlabel("xG／局面の差", fontsize=9); ax.margins(x=.25); ax.grid(axis="x", alpha=.25)
ax = axes[1]
labs = list(out["strata_entry_time"]) + list(out["strata_downstream"])
vals = [out["raw_main"]["xg_diff"]] + [(out["strata_entry_time"] | out["strata_downstream"])[l]["standardized"]["xg"]["diff"]
                                       for l in labs]
ns = [141] + [(out["strata_entry_time"] | out["strata_downstream"])[l]["standardized"]["n_used"] for l in labs]
ys = list(range(len(vals)))[::-1]
cols = [NAVY] + [TEAL] * len(out["strata_entry_time"]) + [RUST] * len(out["strata_downstream"])
ax.barh(ys, vals, color=cols, height=.62)
for y, v, n in zip(ys, vals, ns):
    ax.text(v + .002, y, f"{v:+.4f}（n={n}）", va="center", fontsize=8.5)
ax.set_yticks(ys); ax.set_yticklabels(["揃えない（生の差）"] + labs, fontsize=8.5)
ax.set_title("1軸ずつ層の構成をそろえた差（赤＝下流）", fontsize=11)
ax.set_xlabel("xG／局面の差（速い141局面）", fontsize=9); ax.margins(x=.34); ax.grid(axis="x", alpha=.25)
fig.tight_layout(rect=(0, 0, 1, .92))
fig.savefig(BASE / "t20-hypothesis-e-reasons-2026-12-11.png", dpi=180)
print("WROTE json + png")

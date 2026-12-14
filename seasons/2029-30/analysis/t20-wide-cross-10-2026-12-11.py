#!/usr/bin/env python3
"""T-20 Q-008 ワイドで受けてクロスが実った10局面と実らなかった局面の違い（2026-12-11夜）。

決定C維持（記録と検証のみ。設定変更の試行・試行提案なし）。T-07は卒業済みのまま
開き直さず、本測定はT-20の内訳である（2026-12-11承認束18）。

定義（数字を出す前にここで固定する。ただし盲検ではない: 10局面の存在と
クロス時点の角度中央値4.4度等は t20-cross-escape-positions-2026-12-11.md で
既知であり、本測定は結果で条件付けた事後の記述である）:

  - 「10局面」の正確な定義は原典どおり: 両チーム合算の進入者あり261局面
    （9試合、オープンプレー・セットプレー除外区間方式・弾道を除いたエリア到達・
    1局面の最初の進入・観測窓は局面終了まで。FORMAT.md第9節4・5・9・10項）のうち、
    「進入者の最初のボールイベント」（進入フレームより後・窓の中で、パス／クロス／
    シュート／種別24の自軍イベントのうち進入者本人の最初）がクロスで、局面の
    最初のシュートが味方のシュートだった10局面。体勢4群全部を含む。
    「ワイド受領」は通称であり、受領レーンで絞った定義ではない（受領 |lx| は
    ハーフスペースとワイドにまたがる。本脚本で実測して明記する）。
  - 分母・対照: 同じ261局面で進入者の最初の行動がクロスだった全局面（主分母）。
    実った＝味方が最初のシュート、実らなかった＝シュートなし。進入者本人
    シュートで終わるクロス開始局面があれば別区分にして主対照に混ぜない。
    同じ入口レーン（ファイナルサードへ入った瞬間の5レーンを中央／ハーフスペース／
    ワイドに畳んだ lane）・同じ受領レーン（受領 |lx| のレーン）での層別を併記する。
    層は結果を見てからの層切りではなく既存の標準レーン（第9節6項）だが、
    どの層で差が残るかを読むこと自体は事後（探索的）である。
  - クロスは蹴ったレーン別（第9節6項）。位置はゴール角度＋|lx|＋ゴール中央までの
    距離（第9節14項、距離を落とさない）。弾道の高さは蹴った次フレームから着地まで
    （第9節3項、fmlens_metrics.landing_frame / max_height）。接触点は完了
    フレーム+1の実ボール（第9節19項。完了時刻が正常でない分は実軌跡の着地
    フレームそのままとし、本数を診断に残す）。軌跡終点は狙い・着地点として
    使わない（第9節17項。終点由来の量は説明変数に入れない）。
  - 量を3つの時点に分けて混ぜない: (A) クロスを蹴る前に決まっている量
    （入口・進入・受領・クロス時点の位置と体勢、エリア内人数と配置、蹴るまでの
    時間と運んだ距離。タッチ数はイベントに無いので時間と距離が代理）、
    (B) 蹴り方と飛行（弾道の高さ、飛行時間、接触までの距離、接触点が蹴った場所より
    手前か奥か。選んだ球と実行の混ざった量）、(C) 接触の競り合い（接触点への
    味方・相手の近さ。結果に近い量で、「通ったこと」の言い換えを含みうる）。
    受け手のリード長は、受け手が記録されたクロスだけの量であり実らなかった側と
    比べられないため、主対照には入れず記録分のみ記述する。
  - 小母数（実った10局面）なので判定はしない。分離の物差しは AUC（実った1局面と
    実らなかった1局面を取り出したとき、その量が実った側を高く置く割合。0.5が
    無分離）と中央値・四分位のみで、p値・区間は付けない。量を多く並べれば偶然でも
    AUCの高い量が出るため、主成果は「次の母数で何で分けるか」の候補と1局面ずつの
    記述であり、候補は事後の材料として境界を動かさず新規分で確認する形に置く。
  - 仮説D（クロスが通る条件）は2026-12-11に全174本で不利寄りとして閉じており
    （事前に選べる条件はほぼ分けなかった）、本測定はその条件探しの再開ではない。
    母数が違う（進入者あり261局面の中のクロス開始局面のみ）ことと、閉じた判定を
    動かさないことを明記する。相手側は同じ定義の合算母数の中に既に入っており、
    チーム別を併記する（相手の実った局面は小母数の内訳としてのみ読む）。
  - 介入の見返り（設定を変えたら得か）は未解決のまま。座標と左右は第9節18項
    （lx+＝攻撃側の左。図はゴールを上に置きx軸を反転して左を画面左へ。生成時に
    対象点の符号で機械検算する）。90分制（minute は試合開始からの分）。

抽出は t20-cross-escape-positions-2026-12-11.py の再現照合済み部分（原典
t20-post-entry-dynamics と不一致0件のassert込み）をそのまま再実行し、明細は
t20-261-entries-canonical-2026-12-11.json と seq_id で照合する。
出力: t20-wide-cross-10-2026-12-11.json ＋ 図PNG 2点
再実行: python3 t20-wide-cross-10-2026-12-11.py
"""
import collections, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as FM  # noqa: E402

# ------------------------------------------------------------ 抽出の再実行（原典と同一＋参照保持）
_src = (BASE / "t20-cross-escape-positions-2026-12-11.py").read_text(encoding="utf-8")
_head, _sep, _ = _src.partition("\n# ------------------------------------------------------------ 部品\n")
assert _sep
_patches = [
    ('    r["entrant_first_action_s"] = (round((F[ent_ev[0]["_i"]]["dt"] - dt0) / 4, 2)\n'
     '                                   if ent_ev else None)\n',
     '    r["entrant_first_action_s"] = (round((F[ent_ev[0]["_i"]]["dt"] - dt0) / 4, 2)\n'
     '                                   if ent_ev else None)\n'
     '    r["_first_ev"] = ent_ev[0] if ent_ev else None\n'
     '    r["_shot_ev"], r["_team_code"], r["_end_k"] = s0, team, end_k\n'),
    ("rows = []\nfor m in B.collect_matches():\n    M = Match(m)\n",
     "rows, MATCHES = [], {}\nfor m in B.collect_matches():\n    M = Match(m)\n    MATCHES[m[\"date\"]] = (M, m, dict(B.ORIENT))\n"),
]
for _old, _new in _patches:
    assert _head.count(_old) == 1, _old[:60]
    _head = _head.replace(_old, _new)
G = {"__file__": str(BASE / "t20-cross-escape-positions-2026-12-11.py"),
     "__name__": "t20_cross_escape_head"}
exec(compile(_head, "t20-cross-escape(head+refs)", "exec"), G)
ent, MATCHES, View, B = G["ent"], G["MATCHES"], G["View"], G["B"]
angle_between, in_box, region = G["angle_between"], G["in_box"], G["region"]
SELF, MATE, NONE = G["SELF"], G["MATE"], G["NONE"]

# canonical 261 と照合
_canon = {r["seq_id"]: r for r in json.loads(
    (BASE / "t20-261-entries-canonical-2026-12-11.json").read_text(encoding="utf-8"))["records"]}
assert len(ent) == 261 and len(_canon) == 261
_mm = collections.Counter()
for r in ent:
    c = _canon[r["seq_id"]]
    for f in ("team", "group", "outcome3", "entrant_first_action", "entrant_first_action_s",
              "xg", "lane", "reception_lx", "reception_depth_m", "entry_edge"):
        if r.get(f) != c.get(f):
            _mm[f] += 1
    r["_canon"] = c
assert not _mm, dict(_mm)

cross = [r for r in ent if r["entrant_first_action"] == "クロス"]
hit = [r for r in cross if r["outcome3"] == MATE]
miss = [r for r in cross if r["outcome3"] == NONE]
self_cross = [r for r in cross if r["outcome3"] == SELF]
assert len(hit) == 10, len(hit)
print(f"母数: 261局面中クロス開始{len(cross)}局面 = 実った{len(hit)} + シュートなし{len(miss)}"
      f" + 本人シュート{len(self_cross)}")

# ------------------------------------------------------------ クロス自体の測定
def cross_detail(r):
    M, m, orient = MATCHES[r["date"]]
    B.ORIENT.clear(); B.ORIENT.update(orient)   # ORIENTは試合ごとの全体設定。保持した試合へ戻す
    team, halfL, e = r["_team_code"], r["_halfL"], r["_first_ev"]
    V, F = View(M, team), M.frames
    if "_ball" not in F[0]:   # FM.landing_frame / max_height への別名（クロス原典と同一）
        for fr in F:
            rf = M.raw_by_tick.get(fr["tick"])
            fr["period"], fr["displayTick"] = fr["per"], fr["dt"]
            fr["ballZ"] = rf["ballZ"] if rf else 0
            fr["_ball"] = (fr["blx"], fr["bay"])
    i = e["_i"]; f = F[i]
    klx, kay = V.conv(f["per"], e["lat"], e["lon"])
    kdepth = halfL - kay
    elx, eay = (V.conv(f["per"], e["traj"][-1][0], e["traj"][-1][1])
                if e.get("traj") else (klx, kay))
    rr = dict(frame_idx=i, type=e["eventType"], comp=e["completionTick"], tick=e["tick"],
              elx=V.s * elx, eay=V.s * eay)
    land_i, _d, land_how = FM.landing_frame(F, rr, M.by_tick)
    height = FM.max_height(F, rr, land_i)
    # 接触フレーム: 完了+1（第9節19項）。完了時刻が正常でない分は着地フレームのまま
    ci = min(land_i + 1, len(F) - 1) if land_how == "completionTick" else land_i
    clx, cay = V.ball(F[ci]); cdepth = halfL - cay
    _, plist = V.players_at(f["tick"])
    _, cplist = V.players_at(F[ci]["tick"])
    own = [p for p in plist if p["team"] == team and p["slot"] != V.gk_own
           and p["pid"] != r["entrant_pid"]]
    dfn = [p for p in plist if p["team"] == V.def_team and p["slot"] != V.gk_def]
    gk = next((p for p in plist if p["team"] == V.def_team and p["slot"] == V.gk_def), None)
    cown = [p for p in cplist if p["team"] == team and p["slot"] != V.gk_own
            and p["pid"] != r["entrant_pid"]]
    cdfn = [p for p in cplist if p["team"] == V.def_team and p["slot"] != V.gk_def]
    cgk = next((p for p in cplist if p["team"] == V.def_team and p["slot"] == V.gk_def), None)
    def facing(p, per=f["per"]):
        return angle_between(V.body_vector(per, p["angle"]), (0 - p["lx"], halfL - p["ay"]))
    def nd(ps, x, y):
        return round(min((math.hypot(p["lx"] - x, p["ay"] - y) for p in ps), default=99), 2)
    own_box = [p for p in own if in_box(p["lx"], p["ay"], halfL)]
    central = [p for p in own_box if abs(p["lx"]) <= 9.16]
    far = [p for p in own_box if (p["lx"] > 0) != (klx > 0)]      # 蹴った側と逆の半分
    days = sorted((p["ay"] for p in dfn), reverse=True)
    recv = e["receiverSlot"] != 255
    lead = None
    if recv:  # 記録分のみ: 接触点の縦位置 − 蹴った瞬間の受け手の縦位置
        rp = next((p for p in plist if p["pid"] == e.get("receiverId")), None)
        lead = round(cay - rp["ay"], 2) if rp else None
    d = dict(
        cross_type=e["eventType"], cross_lx=round(klx, 2), cross_depth_m=round(kdepth, 2),
        cross_lane=FM.lane_of(klx), cross_side="左" if klx > 0 else "右",
        cross_in_box=bool(0 <= kdepth <= 16.5 and abs(klx) <= 20.16),
        cross_region=region(klx, kdepth),
        cross_angle_deg=round(FM.goal_angle_deg(klx, kdepth), 1),
        cross_goal_dist_m=round(math.hypot(klx, kdepth), 2),
        height_m=round(height, 2), height_class=FM.height_class(height),
        land_how=land_how, flight_s=round((F[land_i]["dt"] - f["dt"]) / 4, 2),
        contact_lx=round(clx, 2), contact_depth_m=round(cdepth, 2),
        contact_lane=FM.lane_of(clx), contact_region=region(clx, cdepth),
        contact_angle_deg=round(FM.goal_angle_deg(clx, cdepth), 1),
        contact_goal_dist_m=round(math.hypot(clx, cdepth), 2),
        contact_in_box=bool(0 <= cdepth <= 16.5 and abs(clx) <= 20.16),
        cross_dist_m=round(math.hypot(clx - klx, cay - kay), 2),
        depth_change_m=round(cdepth - kdepth, 2),   # +＝接触点が蹴った場所より手前（折り返し方向）
        inward_m=round(abs(klx) - abs(clx), 2),
        receiver_recorded=recv, receiver_lead_m=lead,
        mates_in_box=len(own_box), mates_central_box=len(central),
        mates_far_half_box=len(far),
        mates_box_run_fwd_n=sum((p["speed_ms"] or 0) > 4.5 and (facing(p) or 999) <= 45
                                for p in own_box),
        mates_box_max_speed=max((p["speed_ms"] or 0 for p in own_box), default=None),
        mates_central_nearest_def_m=(round(st.median([nd(dfn, p["lx"], p["ay"])
                                                      for p in central]), 2) if central else None),
        def_in_box=sum(in_box(p["lx"], p["ay"], halfL) for p in dfn),
        box_diff=len(own_box) - sum(in_box(p["lx"], p["ay"], halfL) for p in dfn),
        def_line_depth_m=round(halfL - days[3], 2) if len(days) >= 4 else None,
        gk_depth_m=round(halfL - gk["ay"], 2) if gk else None,
        gk_lx=round(gk["lx"], 2) if gk else None,
        contact_own_dist_m=nd(cown, clx, cay), contact_def_dist_m=nd(cdfn, clx, cay),
        contact_gk_dist_m=round(math.hypot(cgk["lx"] - clx, cgk["ay"] - cay), 2) if cgk else None,
        contact_own_within3=sum(math.hypot(p["lx"] - clx, p["ay"] - cay) <= 3.0 for p in cown),
        contact_def_within3=sum(math.hypot(p["lx"] - clx, p["ay"] - cay) <= 3.0 for p in cdfn),
        scene=dict(  # クロス時点の配置（図用。GK込み、進入者は別）
            own=[[round(p["lx"], 2), round(halfL - p["ay"], 2)] for p in own],
            def_=[[round(p["lx"], 2), round(halfL - p["ay"], 2)] for p in dfn],
            gk=[round(gk["lx"], 2), round(halfL - gk["ay"], 2)] if gk else None))
    d["contact_margin_m"] = round(d["contact_def_dist_m"] - d["contact_own_dist_m"], 2)
    return d

for r in cross:
    r["_x"] = cross_detail(r)
    assert -6 <= r["_x"]["cross_depth_m"] <= 40, (r["seq_id"], r["_x"]["cross_depth_m"])
    assert r["_x"]["gk_depth_m"] is None or -6 <= r["_x"]["gk_depth_m"] <= 25, r["seq_id"]

# ------------------------------------------------------------ 明細（1局面1行）
def row(r):
    c, x, s = r["_canon"], r["_x"], r["at_first_action"]
    rec_s = c.get("seconds_entry_to_reception") or 0.0
    out = dict(
        seq_id=r["seq_id"], date=r["date"], opponent=r["opponent"], team=r["team"],
        beleza=bool(r.get("beleza")), minute=c["minute"], score_state=c["score_state"],
        outcome="実った（味方が最初のシュート）" if r["outcome3"] == MATE else
                "シュートなし" if r["outcome3"] == NONE else "進入者本人が最初のシュート",
        group=r["group"], entrant_pid=r["entrant_pid"], entrant_role=c.get("entrant_role"),
        entry_lane_ft=c["lane"], entry_lane5_ft=c["lane5"], entry_edge=c["entry_edge"],
        supply4=c["supply4"], transition3=c.get("transition3"),
        seconds_ft_to_box=c.get("seconds_ft_to_box"),
        entry_lx=c["entry_lx"], entry_depth_m=c["entry_depth_m"],
        entry_angle_deg=c["entry_angle_deg"], entry_abs_lx=c["entry_abs_lx"],
        entry_goal_dist_m=c.get("entrant_goal_dist_m"),
        entry_speed_ms=c["entry_speed_ms"], entry_facing_goal_deg=c["entry_facing_goal_deg"],
        entry_nearest_opp_m=c["entry_nearest_opp_m"],
        supply_lead_m=c.get("supply_lead_m"), supply_max_height_m=c.get("supply_max_height_m"),
        reception_lx=c["reception_lx"], reception_depth_m=c["reception_depth_m"],
        reception_lane=FM.lane_of(c["reception_lx"]),
        reception_region=c["where_reception_region"],
        reception_angle_deg=c["reception_angle_deg"],
        reception_goal_dist_m=round(math.hypot(c["reception_lx"], c["reception_depth_m"]), 2),
        reception_speed_ms=c["reception_speed_ms"],
        reception_facing_goal_deg=c["reception_facing_goal_deg"],
        reception_nearest_opp_m=c["reception_nearest_opp_m"],
        entry_to_cross_s=r["entrant_first_action_s"],
        reception_to_cross_s=round(r["entrant_first_action_s"] - rec_s, 2),
        carried_m=round(math.hypot(x["cross_lx"] - c["reception_lx"],
                                   x["cross_depth_m"] - c["reception_depth_m"]), 2),
        depth_lost_m=round(c["reception_depth_m"] - x["cross_depth_m"], 2),
        inward_before_cross_m=round(abs(c["reception_lx"]) - abs(x["cross_lx"]), 2),
        cross_speed_ms=s["speed_ms"] if s else None,
        cross_facing_goal_deg=s["facing_goal_deg"] if s else None,
        cross_near_def_m=s["near_def_m"] if s else None,
        cross_def_within2=s["def_within2"] if s else None,
        ball_height_at_cross_m=s["ball_height_m"] if s else None,
        xg=r["xg"], shots=c["shots"], goals=c["goals"], cut_kind=c.get("cut_kind"),
        ending=c.get("ending"), horizon_s=c.get("horizon_s"),
        entrant_supplied_shot=c.get("entrant_supplied_shot"),
        own_crosses_after_entry=c.get("own_crosses_after_entry"),
        seconds_entry_to_shot=c.get("seconds_entry_to_shot"),
        first_shot_lx=c.get("first_shot_lx"), first_shot_depth_m=c.get("first_shot_depth_m"),
        first_shot_xg=c.get("first_shot_xg"), shooter_role=c.get("shooter_role"),
        **x)
    if out["first_shot_lx"] is not None:
        out["first_shot_angle_deg"] = round(FM.goal_angle_deg(
            out["first_shot_lx"], out["first_shot_depth_m"]), 1)
        out["cross_to_shot_s"] = round((out["seconds_entry_to_shot"] or 0)
                                       - r["entrant_first_action_s"], 2)
    return out

rows = [row(r) for r in cross]
H = [r for r in rows if r["outcome"].startswith("実った")]
Ms = [r for r in rows if r["outcome"] == "シュートなし"]
assert len(H) == 10 and len(H) + len(Ms) + len(self_cross) == len(rows)

# ------------------------------------------------------------ 比較の部品
def vals(rs, k):
    return [r[k] for r in rs if isinstance(r.get(k), (int, float)) and not isinstance(r.get(k), bool)]

def dist(xs):
    if not xs:
        return dict(n=0)
    q = st.quantiles(xs, n=4, method="inclusive") if len(xs) > 1 else [xs[0]] * 3
    return dict(n=len(xs), median=round(st.median(xs), 2), p25=round(q[0], 2),
                p75=round(q[2], 2), min=round(min(xs), 2), max=round(max(xs), 2),
                mean=round(st.mean(xs), 2))

def auc(a, b):
    """実った側 a を高く置く割合（同値は0.5）。"""
    if not a or not b:
        return None
    return round(sum((x > y) + 0.5 * (x == y) for x in a for y in b) / (len(a) * len(b)), 3)

VARS = [  # (時点, キー, 日本語)
    ("A 蹴る前", "seconds_ft_to_box", "ファイナルサード入口から進入までの秒数"),
    ("A 蹴る前", "entry_angle_deg", "進入時点のゴール角度（度）"),
    ("A 蹴る前", "entry_abs_lx", "進入時点の|lx|（m）"),
    ("A 蹴る前", "entry_depth_m", "進入時点の深さ（m）"),
    ("A 蹴る前", "entry_speed_ms", "進入時点の速度（m/s）"),
    ("A 蹴る前", "entry_facing_goal_deg", "進入時点の向き（ゴール中央と、度）"),
    ("A 蹴る前", "entry_nearest_opp_m", "進入時点の最寄り相手（m）"),
    ("A 蹴る前", "supply_lead_m", "進入供給の前方リード（m、パス・クロスのみ）"),
    ("A 蹴る前", "reception_angle_deg", "受領時点のゴール角度（度）"),
    ("A 蹴る前", "reception_depth_m", "受領時点の深さ（m）"),
    ("A 蹴る前", "reception_goal_dist_m", "受領時点のゴール中央までの距離（m）"),
    ("A 蹴る前", "reception_speed_ms", "受領時点の速度（m/s）"),
    ("A 蹴る前", "reception_facing_goal_deg", "受領時点の向き（度）"),
    ("A 蹴る前", "reception_nearest_opp_m", "受領時点の最寄り相手（m）"),
    ("A 蹴る前", "entry_to_cross_s", "進入からクロスまでの秒数"),
    ("A 蹴る前", "reception_to_cross_s", "受領からクロスまでの秒数（タッチ数の代理）"),
    ("A 蹴る前", "carried_m", "受領からクロスまで運んだ直線距離（m）"),
    ("A 蹴る前", "depth_lost_m", "受領からクロスで縮んだ深さ（m、+＝ゴールラインへ）"),
    ("A 蹴る前", "inward_before_cross_m", "受領からクロスで内側へ寄った分（m）"),
    ("A 蹴る前", "cross_depth_m", "クロスを蹴った深さ（m）"),
    ("A 蹴る前", "cross_angle_deg", "クロス時点のゴール角度（度）"),
    ("A 蹴る前", "cross_goal_dist_m", "クロス時点のゴール中央までの距離（m）"),
    ("A 蹴る前", "cross_speed_ms", "クロス時点の進入者の速度（m/s）"),
    ("A 蹴る前", "cross_facing_goal_deg", "クロス時点の向き（度）"),
    ("A 蹴る前", "cross_near_def_m", "クロス時点の最寄り守備者（m）"),
    ("A 蹴る前", "mates_in_box", "クロス時点のエリア内味方（進入者除く、人）"),
    ("A 蹴る前", "mates_central_box", "うち中央エリア内（人）"),
    ("A 蹴る前", "mates_far_half_box", "うち蹴った側と逆の半分（人）"),
    ("A 蹴る前", "mates_box_run_fwd_n", "エリア内で走って前向きの味方（人）"),
    ("A 蹴る前", "mates_box_max_speed", "エリア内味方の最大速度（m/s）"),
    ("A 蹴る前", "mates_central_nearest_def_m", "中央エリア内味方の最寄り守備者（中央値、m）"),
    ("A 蹴る前", "def_in_box", "クロス時点のエリア内守備側（GK除く、人）"),
    ("A 蹴る前", "box_diff", "エリア内の人数差（味方−守備側）"),
    ("A 蹴る前", "def_line_depth_m", "守備ラインの深さ（4人目に深い守備者、m）"),
    ("A 蹴る前", "gk_depth_m", "相手GKの深さ（m）"),
    ("B 蹴り方と飛行", "height_m", "弾道の最高点（m）"),
    ("B 蹴り方と飛行", "flight_s", "飛行時間（秒）"),
    ("B 蹴り方と飛行", "cross_dist_m", "蹴った場所から接触点までの距離（m）"),
    ("B 蹴り方と飛行", "depth_change_m", "接触点の深さ−蹴った深さ（m、+＝手前へ折り返し）"),
    ("B 蹴り方と飛行", "inward_m", "接触点が内側へ入った分（m）"),
    ("B 蹴り方と飛行", "contact_depth_m", "接触点の深さ（m）"),
    ("B 蹴り方と飛行", "contact_angle_deg", "接触点のゴール角度（度）"),
    ("B 蹴り方と飛行", "contact_goal_dist_m", "接触点のゴール中央までの距離（m）"),
    ("C 接触の競り合い", "contact_own_dist_m", "接触点への最寄り味方（m）"),
    ("C 接触の競り合い", "contact_def_dist_m", "接触点への最寄り守備者（m）"),
    ("C 接触の競り合い", "contact_margin_m", "接触点の近さの差（守備者−味方、m）"),
    ("C 接触の競り合い", "contact_gk_dist_m", "接触点への相手GK（m）"),
    ("C 接触の競り合い", "contact_own_within3", "接触点3m以内の味方（人）"),
    ("C 接触の競り合い", "contact_def_within3", "接触点3m以内の守備者（人）"),
]
comparison = []
for phase, k, lab in VARS:
    a, b = vals(H, k), vals(Ms, k)
    comparison.append(dict(phase=phase, key=k, label=lab, hit=dist(a), miss=dist(b),
                           auc_hit_higher=auc(a, b),
                           separation=round(abs((auc(a, b) or .5) - .5), 3)))

def cat(rs, k):
    return dict(collections.Counter(str(r.get(k)) for r in rs))

def strata(keys):
    out = {}
    for key in sorted({tuple(str(r[k]) for k in keys) for r in H + Ms}):
        sel = [r for r in H + Ms if tuple(str(r[k]) for k in keys) == key]
        h = sum(r in H for r in sel)
        out[" × ".join(key)] = dict(n=len(sel), hit=h, miss=len(sel) - h,
                                    rate=round(h / len(sel), 3) if sel else None)
    return out

# 1試合ずつ抜いたときの向きの安定（AUCが0.5のどちら側に残るか）
dates = sorted({r["date"] for r in H + Ms})
stability = {}
for phase, k, lab in VARS:
    base = auc(vals(H, k), vals(Ms, k))
    loos = [auc(vals([r for r in H if r["date"] != d], k),
                vals([r for r in Ms if r["date"] != d], k)) for d in dates]
    loos = [x for x in loos if x is not None]
    stability[k] = dict(auc=base, loo_min=min(loos), loo_max=max(loos),
                        same_side=sum((x - .5) * (base - .5) > 0 for x in loos), n_loo=len(loos))

out = dict(
    title="T-20 Q-008 ワイドで受けてクロスが実った10局面と実らなかった局面の違い",
    definition=dict(
        population="進入者あり261局面（9試合・両チーム）のうち進入者の最初のボールイベントがクロス",
        hit="局面の最初のシュートが味方（10局面）", miss="シュートなし",
        note="結果で条件付けた事後の記述。判定ではなく次の母数で分ける候補と1局面記述が主成果。"
             "仮説D（全174本、事前条件はほぼ分けず不利寄りで閉じた）の再開ではない。"
             "介入の見返りは未解決、決定C維持"),
    checks=dict(entries261=len(ent), cross_start=len(rows), hit=len(H), miss=len(Ms),
                self_shot_cross_start=len(self_cross),
                canonical_mismatches=dict(_mm),
                land_how=cat(rows, "land_how"),
                hit_xg_total=round(sum(r["xg"] for r in H), 4),
                hit_xg_per=round(st.mean(r["xg"] for r in H), 4),
                hit_goals=sum(r["goals"] for r in H),
                hit_entrant_supplied=sum(bool(r["entrant_supplied_shot"]) for r in H),
                cross_start_rate=dict(hit=len(H), denom=len(H) + len(Ms),
                                      rate=round(len(H) / (len(H) + len(Ms)), 3)),
                reception_abs_lx_hit=dist([abs(r["reception_lx"]) for r in H]),
                reception_abs_lx_miss=dist([abs(r["reception_lx"]) for r in Ms])),
    categories={k: dict(hit=cat(H, k), miss=cat(Ms, k)) for k in
                ("team", "group", "entry_lane_ft", "reception_lane", "reception_region",
                 "entry_edge", "supply4", "transition3", "score_state", "cross_lane",
                 "cross_side", "cross_region", "height_class", "contact_lane",
                 "contact_region", "cross_type", "receiver_recorded", "contact_in_box",
                 "cross_in_box", "cut_kind", "ending", "beleza")},
    strata=dict(entry_lane=strata(["entry_lane_ft"]), reception_lane=strata(["reception_lane"]),
                entry_x_reception=strata(["entry_lane_ft", "reception_lane"]),
                team=strata(["team"]), cross_lane=strata(["cross_lane"]),
                height=strata(["height_class"]), group=strata(["group"])),
    comparison=comparison, stability=stability,
    receiver_lead_recorded_only=dict(
        hit=dist(vals(H, "receiver_lead_m")), miss=dist(vals(Ms, "receiver_lead_m")),
        note="受け手が記録されたクロスだけの量。主対照に入れない"),
    records=rows)
def band_tab(rs, f):
    o = {}
    for k in sorted({f(x) for x in rs}):
        sel = [x for x in rs if f(x) == k]
        h = sum(x["outcome"].startswith("実った") for x in sel)
        o[k] = dict(hit=h, n=len(sel), rate=round(h / len(sel), 3))
    return o

_nb = [r for r in H + Ms if not r["beleza"]]
out["posthoc_bands"] = dict(
    note="結果を見てからの層切り（事後）。境界は標準の帯か符号のみで、確認は新規分",
    reception_angle=band_tab(H + Ms, lambda x: "10度以上" if x["reception_angle_deg"] >= 10
                             else "5〜10度" if x["reception_angle_deg"] >= 5 else "5度未満"),
    reception_depth=band_tab(H + Ms, lambda x: "深さ8m以上" if x["reception_depth_m"] >= 8 else "深さ8m未満"),
    cross_depth=band_tab(H + Ms, lambda x: "ライン外（座標上）" if x["cross_depth_m"] < 0
                         else "深さ0〜2m" if x["cross_depth_m"] <= 2 else "深さ2m超"),
    supply4=band_tab(H + Ms, lambda x: x["supply4"]),
    depth_change=band_tab(H + Ms, lambda x: "接触点が手前（+）" if x["depth_change_m"] > 0 else "接触点が奥・同じ"),
    beleza=band_tab(H + Ms, lambda x: "ベレーザ戦" if x["beleza"] else "ベレーザ戦以外"),
    receiver_recorded=band_tab(H + Ms, lambda x: "受け手記録あり" if x["receiver_recorded"] else "受け手記録なし"))
out["non_beleza"] = dict(
    n=len(_nb), hit=sum(x["outcome"].startswith("実った") for x in _nb),
    comparison={k: dict(hit_median=round(st.median(vals([x for x in _nb if x in H], k)), 2),
                        miss_median=round(st.median(vals([x for x in _nb if x in Ms], k)), 2),
                        auc=auc(vals([x for x in _nb if x in H], k),
                                vals([x for x in _nb if x in Ms], k)))
                for k in ("reception_depth_m", "reception_angle_deg", "depth_lost_m", "carried_m",
                          "cross_depth_m", "height_m", "mates_in_box", "contact_depth_m",
                          "depth_change_m")},
    reception_lane=band_tab(_nb, lambda x: x["reception_lane"]),
    height=band_tab(_nb, lambda x: x["height_class"]))
out["diagnostics"] = dict(
    reception_to_cross_negative=sum(r["reception_to_cross_s"] < 0 for r in rows),
    note="受領（供給の完了）よりクロスのイベントフレームが先に記録された分。生値のまま残す")
(BASE / "t20-wide-cross-10-2026-12-11.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(out["checks"], ensure_ascii=False, indent=1))
print(json.dumps(out["strata"], ensure_ascii=False, indent=1))
for c in sorted(comparison, key=lambda c: -c["separation"]):
    print(f'{c["phase"]} AUC={c["auc_hit_higher"]} {c["label"]}: 実った中央値{c["hit"].get("median")}'
          f'（n={c["hit"]["n"]}、{c["hit"].get("p25")}〜{c["hit"].get("p75")}） 対 '
          f'なし{c["miss"].get("median")}（n={c["miss"]["n"]}、{c["miss"].get("p25")}〜{c["miss"].get("p75")}）'
          f' LOO {stability[c["key"]]["loo_min"]}〜{stability[c["key"]]["loo_max"]}')
print(json.dumps(out["categories"], ensure_ascii=False, indent=1))
for r in H:
    print("HIT", r["seq_id"], r["minute"], r["team"], r["group"][:12], "入口", r["entry_lane_ft"],
          "受領", r["reception_lx"], r["reception_depth_m"], "クロス", r["cross_lx"],
          r["cross_depth_m"], r["height_class"], r["height_m"], "接触", r["contact_lx"],
          r["contact_depth_m"], "シュート", r["first_shot_lx"], r["first_shot_depth_m"],
          "xG", r["xg"], "味方箱", r["mates_in_box"], r["mates_central_box"], "守", r["def_in_box"],
          "秒", r["reception_to_cross_s"], r["flight_s"], r.get("cross_to_shot_s"),
          "型", r["cross_type"], "受け手", r["receiver_recorded"], "得点", r["goals"])

# ------------------------------------------------------------ 図1: 10局面の小パネル
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager, patches  # noqa: E402
for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
    if pathlib.Path(p).exists():
        font_manager.fontManager.addfont(p)
        plt.rcParams["font.family"] = "Noto Sans CJK JP"
NAVY, RED, GRAY, TEAL, GOLD = "#1B3556", "#C0392B", "#7A8794", "#1E7A6B", "#C08A00"

def pitch(ax, ymax=24):
    ax.add_patch(patches.Rectangle((-20.16, 0), 40.32, 16.5, fill=False, ec=NAVY, lw=1.2))
    ax.add_patch(patches.Rectangle((-9.16, 0), 18.32, 5.5, fill=False, ec=GRAY, lw=.9))
    for x in (-9.16, 9.16, -20.16, 20.16):
        ax.plot([x, x], [0, ymax], color=GRAY, lw=.7, ls=":")
    ax.plot([-3.66, 3.66], [0, 0], color=RED, lw=4)
    ax.set_xlim(34, -34); ax.set_ylim(ymax, -3); ax.set_aspect("equal")
    ax.set_xticks([-20, 0, 20]); ax.set_yticks([0, 8, 16, 24]); ax.tick_params(labelsize=7)
    ax.grid(alpha=.15)

# 左右検算（第9節18項）: lx>0 は攻撃側の左。xlim反転で画面左に来ること
assert all((r["cross_side"] == "左") == (r["cross_lx"] > 0) for r in rows)
fig, axes = plt.subplots(2, 5, figsize=(16.5, 6.4))
fig.suptitle("T-20 Q-008 クロスが味方シュートに実った10局面（攻撃↑・ゴールを上、"
             "画面左＝攻撃側の左／点はクロス時点の配置）", fontsize=13, color=NAVY, weight="bold")
for ax, r in zip(axes.flat, H):
    pitch(ax)
    sc = r["scene"]
    ax.scatter([p[0] for p in sc["def_"]], [p[1] for p in sc["def_"]], s=22, color=GRAY, alpha=.8)
    ax.scatter([p[0] for p in sc["own"]], [p[1] for p in sc["own"]], s=22, color=TEAL, alpha=.85)
    if sc["gk"]:
        ax.scatter([sc["gk"][0]], [sc["gk"][1]], s=55, marker="s", color=GOLD)
    ax.plot([r["reception_lx"], r["cross_lx"]], [r["reception_depth_m"], r["cross_depth_m"]],
            color=NAVY, lw=1.4)
    ax.annotate("", xy=(r["contact_lx"], r["contact_depth_m"]),
                xytext=(r["cross_lx"], r["cross_depth_m"]),
                arrowprops=dict(arrowstyle="->", color=RED, lw=1.6))
    ax.scatter([r["reception_lx"]], [r["reception_depth_m"]], s=45, color=NAVY)
    ax.scatter([r["cross_lx"]], [r["cross_depth_m"]], s=70, marker="X", color=RED,
               edgecolor="white", lw=.6)
    ax.scatter([r["first_shot_lx"]], [r["first_shot_depth_m"]], s=130, marker="*",
               color=GOLD, edgecolor=NAVY, lw=.7)
    ax.set_title(f'{r["date"][5:]} {r["minute"]:.0f}分 {r["team"]} xG{r["xg"]:.2f}'
                 f'{" 得点" if r["goals"] else ""}\n{r["cross_side"]}から{r["height_class"]}'
                 f'（{r["height_m"]}m）味方{r["mates_in_box"]}人/守備{r["def_in_box"]}人',
                 fontsize=8.5)
fig.text(.5, .015, "紺丸＝受領、赤×＝クロスを蹴った場所、赤矢印＝接触点（完了+1フレーム）、"
                   "金星＝味方シュート、緑＝味方・灰＝守備側・金四角＝相手GK（いずれもクロス時点）。"
                   "横軸は lx（+が攻撃側の左＝画面左）、縦軸はゴールラインからの深さ（m）",
         ha="center", fontsize=9)
fig.tight_layout(rect=(0, .04, 1, .95))
fig.savefig(BASE / "t20-wide-cross-10-2026-12-11.png", dpi=170)
plt.close(fig)

# ------------------------------------------------------------ 図2: 実った10 対 シュートなし
fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.6), gridspec_kw=dict(width_ratios=[1, 1, 1.15]))
fig.suptitle(f'T-20 Q-008 クロス開始{len(H) + len(Ms)}局面: 実った10局面 対 シュートなし{len(Ms)}局面'
             "（攻撃↑・画面左＝攻撃側の左）", fontsize=12.5, color=NAVY, weight="bold")
ax = axes[0]; pitch(ax)
for rs, col, mk, lab in ((Ms, GRAY, "o", f"シュートなし{len(Ms)}（クロス地点）"),
                        (H, RED, "X", "実った10（クロス地点）")):
    ax.scatter([r["cross_lx"] for r in rs], [r["cross_depth_m"] for r in rs], s=55,
               marker=mk, color=col, alpha=.75, label=lab, edgecolor="white", lw=.5)
ax.set_title("クロスを蹴った場所", fontsize=10.5); ax.legend(fontsize=8.5, loc="lower center")
ax.set_xlabel("lx（m、+＝攻撃側の左）"); ax.set_ylabel("ゴールラインからの深さ（m）")
ax = axes[1]; pitch(ax)
for rs, col in ((Ms, GRAY), (H, RED)):
    for r in rs:
        ax.annotate("", xy=(r["contact_lx"], r["contact_depth_m"]),
                    xytext=(r["cross_lx"], r["cross_depth_m"]),
                    arrowprops=dict(arrowstyle="->", color=col, lw=.9,
                                    alpha=.35 if col == GRAY else .9))
ax.scatter([r["first_shot_lx"] for r in H], [r["first_shot_depth_m"] for r in H], s=130,
           marker="*", color=GOLD, edgecolor=NAVY, lw=.7, label="味方シュート10本")
ax.set_title("クロス→接触点（赤＝実った10、灰＝シュートなし）", fontsize=10.5)
ax.legend(fontsize=8.5, loc="lower center"); ax.set_xlabel("lx（m、+＝攻撃側の左）")
ax = axes[2]
top = sorted(comparison, key=lambda c: -c["separation"])[:14][::-1]
cols = {p: c for p, c in zip(("A 蹴る前", "B 蹴り方と飛行", "C 接触の競り合い"),
                             (TEAL, GOLD, RED))}
ax.barh(range(len(top)), [c["auc_hit_higher"] - .5 for c in top], left=.5,
        color=[cols[c["phase"]] for c in top], alpha=.85)
ax.axvline(.5, color=NAVY, lw=1.2)
ax.set_yticks(range(len(top)))
ax.set_yticklabels([c["label"] for c in top], fontsize=8)
ax.set_xlim(0, 1); ax.grid(axis="x", alpha=.2)
ax.set_xlabel(f"AUC（0.5＝無分離、10 対 {len(Ms)}局面・事後）", fontsize=8.5)
ax.set_title("分離の大きい順（緑＝前、金＝飛行、赤＝接触）", fontsize=10.5)
fig.tight_layout(rect=(0, 0, 1, .93))
fig.savefig(BASE / "t20-wide-cross-10-2026-12-11-fig2.png", dpi=170)
print("図2点とJSONを書いた")

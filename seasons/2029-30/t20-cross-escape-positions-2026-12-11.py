#!/usr/bin/env python3
"""T-20 クロスに逃げた34局面は打てたはずの位置だったか（2026-12-11。決定C維持）。

問い（ユーザー承認済み）: 走って前向きでない・シュートなし68局面のうち、進入者の
最初のボールイベントがクロスだった34局面（t20-post-entry-dynamics-2026-12-11 の定義
そのまま。コーナーでも取り返していないことは t20-setpiece-total-value-2026-12-11 で
確認済み: 切断3局面・区間実測xG0）は、(a) 位置だけなら打てたはずで体勢・守備が
止めたのか、(b) そもそも打つ位置でなかったのか。

定義の再現: t20-post-entry-dynamics と同じ抽出（t20-opponent-contrast の
extract_entries を内部参照つきで再実行。FORMAT.md第9節: xGシュート単位帰属、
セットプレー除外区間方式、弾道を除いた到達、速度4.5m/s超・向き45度以内固定、
観測窓は進入から最初のシュート／局面終了まで、クロスは蹴ったレーン別、
ポケット＝ハーフスペースかつペナルティエリア内、レーン境界 |lx|<=9.16 中央／
<=20.16 ハーフスペース）。結末3区分と「進入者の最初のボールイベント」
（進入フレームより後・窓の中で、パス／クロス／シュート／種別24の自軍イベントのうち
進入者本人の最初）も原典脚本と同一コードで再現し、原典JSON明細と seq_id で照合、
不一致があれば停止する。34局面＝走って前向きでない83局面のうちシュートなし68局面、
そのうち最初の行動がクロス。

物差し（位置の数字を見る前にここで固定。ただし件数・進入の線・供給の内訳は
原典JSONで既知であり盲検ではない）:
  - 位置の主指標はゴール角度（両ポスト ±3.66m が張る角度。距離と横位置を1つに
    束ねる幾何で、重み付けを恣意的に作らない）。併せてゴール中央までの距離、
    深さ（ゴールラインから）、|lx|、中央／ポケット／ワイド（エリア内は中央か
    ポケットのみ。ワイドは |lx|>20.16＝エリアの外）。
  - 「打つ位置か」の物差しは手で置いたメートル数ではなく、同じ261局面で実際に
    打たれた進入者本人シュート53局面（走って前向き19＋走って前向きでない4＋
    走らず前向き16＋走らず前向きでない14）のシュート時点の角度分布である。
    切り分けの境界はその四分位に固定する: 角度が本人シュートの第1四分位以上＝
    「実シュート並みの位置」、第1四分位未満で下位10%点以上＝「境界（実シュートの
    下位圏）」、下位10%点未満＝「実シュートがほぼ無い位置」。境界の置き方自体は
    本測定で決めたもので、その意味で事後的である。連続量（各局面の角度が本人
    シュート分布の何パーセンタイルか）を主に読み、3区分は要約として扱う。
  - 位置だけの期待値の目安として、261局面の最初のシュート88本（本人53＋味方35、
    xGはシュート単位帰属）に対する k近傍（k=8。座標は |lx| と深さ、88本の標準偏差で
    規格化）の平均xGを出す。k=5／12 を感度に置き、88本自体の leave-one-out の
    当たり具合（相関・平均絶対誤差）も併記する。これは「その位置で実際に打たれた
    シュートの平均」であり、打たなかった局面で打たせた場合の反実仮想ではない
    （打つ局面は体勢・守備の条件で選ばれている）。FMのxG自体が位置以外
    （部位・状況）も含む。
  - 測る時点: 進入時点（ボールが線を越えたフレーム、進入者の位置）、クロス時点
    （クロスのイベント座標。体勢・守備者はそのフレームの進入者基準）、および
    進入からクロスまでの経路でボールが進入者の2.0m以内にあったフレームのうち
    角度が最大だった時点（「途中で打てたはずの位置を通ったか」）。対照の本人
    シュートはシュート時点（イベント座標）と進入時点。
  - 体勢・守備: 向き（ゴール中央との角度、45度以内か）、速度、最寄りフィールド
    守備者（GK除く）距離と2.0m以内か、ゴール側（進入者よりゴール寄り）の
    フィールド守備者数、シュートコース遮断＝進入者と両ポストの三角形の中にいる
    フィールド守備者数（GKは別に数える）、味方（エリア内人数、中央エリア内人数、
    進入者を除く）。
  - 対照: 本人シュート53局面（内訳つき）、走って前向きの本人19局面、走って
    前向きでないの本人4局面、クロスから始まって味方シュートに至った局面
    （クロスが実った形）、走って前向きでクロスから始まった局面。
  - 区間は試合×チーム18組クラスターブートストラップ90%区間（4000回、目安）。
    頑健性: ベレーザ戦2試合除外、チーム別、供給別（運び／パス）、進入の線別。
    小母数の内訳は探索的として明記する。

留保（最初から）: 母数は供給が通って進入者がいた261局面への条件付け。クロスを
選んだ理由（味方の位置・守備の寄せ・ボールの跳ね方・利き足）は全部は測れない。
位置・体勢・守備の記述であり因果ではない。「打たせる指示」の見返りは未解決。
決定Cにより設定変更の試行はせず、指示変更の根拠にしない。T-08最低300分は保留のまま。

出力: t20-cross-escape-positions-2026-12-11.json ＋ 図PNG
再実行: python3 t20-cross-escape-positions-2026-12-11.py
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
SEED, REPS, KNN_K = 20261211, 4000, 8
POST = 3.66

# ------------------------------------------------------------ 抽出の再実行（原典と同一）
_src = (BASE / "t20-opponent-contrast-2026-12-11.py").read_text(encoding="utf-8")
_head, _sep, _ = _src.partition("\n# ------------------------------------------------------------ 全試合\n")
assert _sep
_old = "        records.append(rec)\n    return records, ft_rows, dict(diag)"
_new = ('        rec.update(_k=k, _a=a, _ob=ob, _halfL=halfL, _completion_k=completion_k,\n'
        '                   _supply_i=(e["_i"] if e is not None else None),\n'
        '                   _first_shot_k=first_shot_k)\n'
        "        records.append(rec)\n    return records, ft_rows, dict(diag)")
assert _head.count(_old) == 1
G = {"__file__": str(BASE / "t20-opponent-contrast-2026-12-11.py"), "__name__": "t20_opp_head"}
exec(compile(_head.replace(_old, _new), "t20-opponent-contrast(head+refs)", "exec"), G)
B, Match, View = G["B"], G["Match"], G["View"]
extract_entries, angle_between, in_box = G["extract_entries"], G["angle_between"], G["in_box"]
PASS, CROSS, SHOT = G["PASS"], G["CROSS"], G["SHOT"]
BALL_EV = tuple(PASS) + tuple(CROSS) + tuple(SHOT) + (24,)


def goal_angle(lx, depth):
    """両ポストが張る角度（度）。depth=ゴールラインからの距離（手前が正）。"""
    a = math.atan2(POST - lx, depth) if depth != 0 else math.pi / 2
    b = math.atan2(-POST - lx, depth) if depth != 0 else -math.pi / 2
    return round(abs(math.degrees(a - b)), 1)


def region(lx, depth):
    if depth < 0:
        return "ゴールラインの外（座標上）"
    if depth > 16.5 or abs(lx) > 20.16:
        return "エリア外・ワイド" if abs(lx) > 20.16 else "エリア外（手前）"
    return "中央エリア" if abs(lx) <= 9.16 else "ポケット"


def in_triangle(px, py, ax, ay, bx, by, cx, cy):
    def s(x1, y1, x2, y2, x3, y3):
        return (x1 - x3) * (y2 - y3) - (x2 - x3) * (y1 - y3)
    d1, d2, d3 = s(px, py, ax, ay, bx, by), s(px, py, bx, by, cx, cy), s(px, py, cx, cy, ax, ay)
    return not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0))


def snapshot(M, V, team, r, j, ev_lx=None, ev_depth=None):
    """フレーム j の進入者・守備・味方の状態。ev_* があれば位置はイベント座標。"""
    F, halfL = M.frames, r["_halfL"]
    f = F[j]
    rf, plist = V.players_at(f["tick"])
    if rf is None:
        return None
    ent = next((p for p in plist if p["pid"] == r["entrant_pid"]), None)
    if ent is None:
        return None
    lx = ev_lx if ev_lx is not None else round(ent["lx"], 2)
    depth = ev_depth if ev_depth is not None else round(halfL - ent["ay"], 2)
    field = [p for p in plist if p["team"] == V.def_team and p["slot"] != V.gk_def]
    gk = next((p for p in plist if p["team"] == V.def_team and p["slot"] == V.gk_def), None)
    mates = [p for p in plist if p["team"] == team and p["slot"] != V.gk_own
             and p["pid"] != r["entrant_pid"]]
    u = V.body_vector(rf["period"], ent["angle"])
    blx, bay = V.ball(f)
    ay = halfL - depth
    def blockers(ps):
        return sum(in_triangle(p["lx"], p["ay"], lx, ay, -POST, halfL, POST, halfL)
                   for p in ps)
    return dict(
        lx=lx, abs_lx=round(abs(lx), 2), depth_m=depth,
        goal_dist_m=round(math.hypot(lx, depth), 2), goal_angle_deg=goal_angle(lx, depth),
        region=region(lx, depth), in_box=bool(0 <= depth <= 16.5 and abs(lx) <= 20.16),
        player_lx=round(ent["lx"], 2), player_depth_m=round(halfL - ent["ay"], 2),
        speed_ms=ent["speed_ms"],
        facing_goal_deg=angle_between(u, (0 - ent["lx"], halfL - ent["ay"])),
        near_def_m=round(min(math.hypot(p["lx"] - ent["lx"], p["ay"] - ent["ay"])
                             for p in field), 2) if field else None,
        def_within2=sum(math.hypot(p["lx"] - ent["lx"], p["ay"] - ent["ay"]) <= 2.0
                        for p in field),
        goal_side_n=sum(p["ay"] > ent["ay"] for p in field),
        blockers_n=blockers(field), gk_in_triangle=bool(gk and blockers([gk])),
        def_in_box=sum(in_box(p["lx"], p["ay"], halfL) for p in field),
        mates_in_box=sum(in_box(p["lx"], p["ay"], halfL) for p in mates),
        mates_central_box=sum(in_box(p["lx"], p["ay"], halfL) and abs(p["lx"]) <= 9.16
                              for p in mates),
        ball_dist_m=round(math.hypot(ent["lx"] - blx, ent["ay"] - bay), 2),
        ball_height_m=round(rf["ballZ"] / 100, 2) if rf.get("ballZ") is not None else None)


def measure(M, team, r):
    """原典 dynamics と同じ結末・最初の行動を再現し、位置のスナップショットを足す。"""
    V = View(M, team)
    F = M.frames
    k, a, ob, halfL = r["_k"], r["_a"], r["_ob"], r["_halfL"]
    shots = [e for e in M.events if e["team"] == team and a <= e["_i"] <= ob
             and e["eventType"] in SHOT]
    s0 = shots[0] if shots else None
    end_k = s0["_i"] if s0 else ob
    dt0 = F[k]["dt"]
    r["horizon_s"] = round((F[end_k]["dt"] - dt0) / 4, 2)
    r["outcome3"] = ("シュートなし" if s0 is None else
                     "進入者本人が最初のシュート" if s0["playerId"] == r["entrant_pid"]
                     else "味方が最初のシュート")
    r["first_shot_xg"] = round(s0.get("_xg", 0.0), 4) if s0 else 0.0
    ev_after = [e for e in M.events if k < e["_i"] <= end_k and e["eventType"] in BALL_EV]
    ent_ev = [e for e in ev_after if e["team"] == team and e["playerId"] == r["entrant_pid"]]
    def ev_kind(e):
        return ("シュート" if e["eventType"] in SHOT else "クロス" if e["eventType"] in CROSS
                else "パス" if e["eventType"] in PASS else "種別24（クリア等）")
    r["entrant_first_action"] = ev_kind(ent_ev[0]) if ent_ev else "なし（窓の中で蹴っていない）"
    r["entrant_first_action_s"] = (round((F[ent_ev[0]["_i"]]["dt"] - dt0) / 4, 2)
                                   if ent_ev else None)
    r["at_entry"] = snapshot(M, V, team, r, k)
    # 最初の行動（クロス等）の時点: イベント座標＋そのフレームの体勢・守備
    r["at_first_action"] = None
    if ent_ev:
        e = ent_ev[0]
        elx, eay = V.conv(F[e["_i"]]["per"], e["lat"], e["lon"])
        r["at_first_action"] = snapshot(M, V, team, r, e["_i"], round(elx, 2),
                                        round(halfL - eay, 2))
        r["first_action_type"] = e["eventType"]
        # 進入→最初の行動の経路で、ボールが2.0m以内のフレームの最大角度
        best = None
        for j in range(k, e["_i"] + 1):
            s = snapshot(M, V, team, r, j)
            if s and s["ball_dist_m"] <= 2.0 and (best is None
                                                  or s["goal_angle_deg"] > best[1]["goal_angle_deg"]):
                best = (round((F[j]["dt"] - dt0) / 4, 2), s)
        r["best_on_path"] = (dict(t_s=best[0], **best[1]) if best else None)
    else:
        r["best_on_path"] = None
    # 最初のシュート（本人・味方とも）の位置: 原典の first_shot 座標を使う
    if s0 and r.get("first_shot_lx") is not None:
        r["shot_pos"] = dict(lx=r["first_shot_lx"], abs_lx=round(abs(r["first_shot_lx"]), 2),
                             depth_m=r["first_shot_depth_m"],
                             goal_dist_m=round(math.hypot(r["first_shot_lx"],
                                                          r["first_shot_depth_m"]), 2),
                             goal_angle_deg=goal_angle(r["first_shot_lx"],
                                                       r["first_shot_depth_m"]),
                             region=region(r["first_shot_lx"], r["first_shot_depth_m"]),
                             xg=r["first_shot_xg"])
        # 本人シュートはシュート時点の体勢・守備も
        r["at_shot"] = (snapshot(M, V, team, r, s0["_i"], r["first_shot_lx"],
                                 r["first_shot_depth_m"])
                        if r["outcome3"] == "進入者本人が最初のシュート" else None)
    else:
        r["shot_pos"], r["at_shot"] = None, None
    return r


rows = []
for m in B.collect_matches():
    M = Match(m)
    for lab, team in (("ノジマ", M.noj), ("相手", M.opp)):
        recs, _, _ = extract_entries(M, m, team, lab)
        for r in recs:
            r["team"] = lab
            if r.get("how_speed_x_facing"):
                measure(M, team, r)
            rows.append(r)
    print(m["date"], m["opponent"], len(rows), flush=True)

ent = [r for r in rows if r.get("how_speed_x_facing")]
FF, FNF = "走って（4.5m/s超）・前向き", "走って（4.5m/s超）・前向きでない"
SF, SNF = "走らず（4.5m/s以下）・前向き", "走らず（4.5m/s以下）・前向きでない"
SELF, MATE, NONE = "進入者本人が最初のシュート", "味方が最初のシュート", "シュートなし"
for r in ent:
    r["group"] = r["how_speed_x_facing"]
    r["cluster"] = f'{r["date"]}-{r["team"]}'

# ------------------------------------------------------------ 再現照合（原典JSON）
_orig = json.loads((BASE / "t20-post-entry-dynamics-2026-12-11.json").read_text(encoding="utf-8"))
_by = {r["seq_id"]: r for r in _orig["records"]}
_mm = collections.Counter()
for r in _base(ent):   # Q-132: 原典明細との照合は既存9試合分だけ
    o = _by.get(r["seq_id"])
    if o is None:
        _mm["seq_idなし"] += 1; continue
    for f in ("group", "outcome3", "entrant_first_action", "entrant_first_action_s",
              "horizon_s", "xg", "first_shot_xg", "what_choice", "entry_edge", "cut_kind",
              "entrant_pid", "entry_speed_ms", "entry_facing_goal_deg", "team", "beleza"):
        if r.get(f) != o.get(f):
            _mm[f] += 1
assert len(_base(rows)) == 585 and len(_base(ent)) == 261 and not _mm, (len(_base(rows)), len(_base(ent)), dict(_mm))  # Q-132: 件数・照合とも既存9試合分（照合ループも上で _base(ent) に限定済み）
grp = lambda rs, g: [r for r in rs if r["group"] == g]
target = [r for r in grp(ent, FNF) if r["outcome3"] == NONE
          and r["entrant_first_action"] == "クロス"]
self_all = [r for r in ent if r["outcome3"] == SELF]
# Q-132: checks（再現確認の束）は既存9試合分で作る。target/self_all 等の本分析は全行のまま
_ent_b, _rows_b = _base(ent), _base(rows)
_target_b = [r for r in grp(_ent_b, FNF) if r["outcome3"] == NONE
             and r["entrant_first_action"] == "クロス"]
checks = dict(
    全局面=len(_rows_b), 進入者あり=len(_ent_b),
    群別={g: len(grp(_ent_b, g)) for g in (FF, FNF, SF, SNF)},
    主対照xG=[round(st.mean(r["xg"] for r in grp(_ent_b, FF)), 4),
              round(st.mean(r["xg"] for r in grp(_ent_b, FNF)), 4)],
    本人シュート=[sum(r["outcome3"] == SELF for r in grp(_ent_b, g)) for g in (FF, FNF, SF, SNF)],
    FNFシュートなし=sum(r["outcome3"] == NONE for r in grp(_ent_b, FNF)),
    FNF最初の行動クロス=sum(r["entrant_first_action"] == "クロス" for r in grp(_ent_b, FNF)),
    対象34=len(_target_b), 対象の切断=sum(bool(r["cut_kind"]) for r in _target_b),
    原典明細との不一致=dict(_mm))
assert checks["群別"] == {FF: 58, FNF: 83, SF: 56, SNF: 64}
assert checks["主対照xG"] == [0.1039, 0.0208] and checks["本人シュート"] == [19, 4, 16, 14]
assert checks["FNFシュートなし"] == 68 and checks["FNF最初の行動クロス"] == 38
assert checks["対象34"] == 34 and checks["対象の切断"] == 3, checks
print("REPRO OK", json.dumps(checks, ensure_ascii=False))

# ------------------------------------------------------------ 部品
def q(xs, p):
    xs = [x for x in xs if x is not None]
    return round(float(np.percentile(xs, p)), 2) if xs else None

def dist(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return dict(n=0)
    return dict(n=len(xs), median=round(st.median(xs), 2), mean=round(st.mean(xs), 2),
                p10=q(xs, 10), p25=q(xs, 25), p75=q(xs, 75), p90=q(xs, 90),
                min=round(min(xs), 2), max=round(max(xs), 2))

def share(rs, pred):
    rs = list(rs)
    return dict(n=sum(1 for r in rs if pred(r)), denom=len(rs),
                rate=round(sum(1 for r in rs if pred(r)) / len(rs), 4) if rs else None)

SNAP_FIELDS = ("goal_angle_deg", "goal_dist_m", "depth_m", "abs_lx", "facing_goal_deg",
               "speed_ms", "near_def_m", "def_within2", "goal_side_n", "blockers_n",
               "def_in_box", "mates_in_box", "mates_central_box", "ball_dist_m",
               "ball_height_m")

def snap_block(snaps):
    snaps = [s for s in snaps if s]
    if not snaps:
        return dict(n=0)
    b = dict(n=len(snaps), regions=dict(collections.Counter(s["region"] for s in snaps)),
             in_box=share(snaps, lambda s: s["in_box"]),
             facing_within45=share(snaps, lambda s: (s["facing_goal_deg"]
                                                     if s["facing_goal_deg"] is not None
                                                     else 999) <= 45),
             near_def_within2=share(snaps, lambda s: (s["near_def_m"] or 99) <= 2.0),
             blockers_0=share(snaps, lambda s: s["blockers_n"] == 0),
             blockers_2plus=share(snaps, lambda s: s["blockers_n"] >= 2),
             gk_in_triangle=share(snaps, lambda s: s["gk_in_triangle"]),
             mates_central_0=share(snaps, lambda s: s["mates_central_box"] == 0))
    for f in SNAP_FIELDS:
        b[f] = dist([s.get(f) for s in snaps])
    return b

# 位置だけの目安: 最初のシュート88本への k近傍平均xG
shots88 = [r for r in ent if r["shot_pos"]]
assert len([r for r in _base(ent) if r["shot_pos"]]) == 88, len([r for r in _base(ent) if r["shot_pos"]])  # Q-132
_X = np.array([[r["shot_pos"]["abs_lx"], r["shot_pos"]["depth_m"]] for r in shots88], float)
_SD = _X.std(axis=0)
_Y = np.array([r["shot_pos"]["xg"] for r in shots88], float)

def knn_xg(abs_lx, depth, k=KNN_K, exclude=None):
    d = np.sqrt((((_X - [abs_lx, depth]) / _SD) ** 2).sum(axis=1))
    idx = [i for i in np.argsort(d) if i != exclude][:k]
    return round(float(_Y[idx].mean()), 4), round(float(d[idx].max()), 2)

_loo = [knn_xg(_X[i][0], _X[i][1], exclude=i)[0] for i in range(len(shots88))]
knn_diag = dict(
    reference_shots=len(shots88), k=KNN_K, coords="|lx|と深さ（88本の標準偏差で規格化）",
    sd_abs_lx=round(float(_SD[0]), 2), sd_depth=round(float(_SD[1]), 2),
    loo_corr=round(float(np.corrcoef(_loo, _Y)[0, 1]), 3),
    loo_mae=round(float(np.mean(np.abs(np.array(_loo) - _Y))), 4),
    reference_xg_mean=round(float(_Y.mean()), 4),
    reference_xg_median=round(float(np.median(_Y)), 4),
    caveat="その位置で実際に打たれたシュートの平均であり、打たせた場合の反実仮想ではない")
for r in ent:
    for key in ("at_entry", "at_first_action", "best_on_path", "at_shot"):
        s = r.get(key)
        if s:
            s["knn_xg_k8"], s["knn_max_dist_sd"] = knn_xg(s["abs_lx"], s["depth_m"])
            s["knn_xg_k5"] = knn_xg(s["abs_lx"], s["depth_m"], k=5)[0]
            s["knn_xg_k12"] = knn_xg(s["abs_lx"], s["depth_m"], k=12)[0]

# 境界: 本人シュート53局面のシュート時点の角度分布
_self_angles = sorted(r["shot_pos"]["goal_angle_deg"] for r in self_all)
P25, P10 = q(_self_angles, 25), q(_self_angles, 10)

def pctile_in_self(angle):
    return round(100 * sum(a <= angle for a in _self_angles) / len(_self_angles), 1)

def position_class(angle):
    return ("実シュート並みの位置（本人シュート角度の第1四分位以上）" if angle >= P25 else
            "境界（実シュートの下位圏）" if angle >= P10 else
            "実シュートがほぼ無い位置（下位10%点未満）")

for r in ent:
    for key in ("at_entry", "at_first_action", "best_on_path", "at_shot"):
        s = r.get(key)
        if s:
            s["angle_pctile_in_self_shots"] = pctile_in_self(s["goal_angle_deg"])
            s["position_class"] = position_class(s["goal_angle_deg"])

CLASSES = [position_class(P25), position_class((P10 + P25) / 2), position_class(P10 - 0.1)]

def class_counts(snaps):
    snaps = [s for s in snaps if s]
    return {c: dict(n=sum(s["position_class"] == c for s in snaps), denom=len(snaps),
                    rate=round(sum(s["position_class"] == c for s in snaps) / len(snaps), 4)
                    if snaps else None) for c in CLASSES}

# 対照群
GROUPS_DEF = {
    "対象: 走って前向きでない・シュートなし・クロスから開始34": target,
    "本人シュート全53": self_all,
    "走って前向き・本人19": [r for r in grp(ent, FF) if r["outcome3"] == SELF],
    "走って前向きでない・本人4": [r for r in grp(ent, FNF) if r["outcome3"] == SELF],
    "クロスから開始して味方シュート（全群）": [r for r in ent if r["outcome3"] == MATE
                                              and r["entrant_first_action"] == "クロス"],
    "走って前向きでない・クロスから開始して味方シュート": [
        r for r in grp(ent, FNF) if r["outcome3"] == MATE
        and r["entrant_first_action"] == "クロス"],
    "走って前向き・クロスから開始": [r for r in grp(ent, FF)
                                  if r["entrant_first_action"] == "クロス"],
    "走って前向きでない・シュートなし・クロス以外34": [
        r for r in grp(ent, FNF) if r["outcome3"] == NONE
        and r["entrant_first_action"] != "クロス"],
}

out = dict(
    title="T-20 クロスに逃げた34局面は打てたはずの位置だったか",
    reproduction=checks,
    definition=dict(
        target="走って前向きでない83局面のうちシュートなし68局面、そのうち進入者の最初の"
               "ボールイベント（進入より後・窓の中、パス/クロス/シュート/種別24）がクロス。"
               "t20-post-entry-dynamics-2026-12-11 と同一コードで再現し原典明細と照合、不一致0",
        ruler="FORMAT.md第9節（xGシュート単位帰属、セットプレー除外区間方式、速度4.5m/s超・"
              "向き45度以内固定、窓は局面終了まで）。位置の主指標はゴール角度（両ポスト±3.66m）",
        thresholds=dict(self_shot_angle_p25=P25, self_shot_angle_p10=P10,
                        self_shot_angle=dist(_self_angles),
                        note="境界は本人シュート53局面の角度の四分位に、位置の数字を見る前に固定。"
                             "境界の置き方自体は本測定で決めた事後的な要約で、連続量を主に読む"),
        knn=knn_diag,
        caveat="記述であり因果ではない。打たせる指示の見返りは未解決。決定C維持、T-08保留"),
    groups={})

for lab, rs in GROUPS_DEF.items():
    is_shot = all(r["outcome3"] == SELF for r in rs) and rs
    act = "at_shot" if is_shot else "at_first_action"
    out["groups"][lab] = dict(
        n=len(rs), teams=dict(collections.Counter(r["team"] for r in rs)),
        supply=dict(collections.Counter(r["what_choice"] for r in rs)),
        entry_edge=dict(collections.Counter(r["entry_edge"] for r in rs)),
        beleza=sum(r["beleza"] for r in rs),
        first_action_s=dist([r["entrant_first_action_s"] for r in rs]),
        horizon_s=dist([r["horizon_s"] for r in rs]),
        xg_per=round(st.mean(r["xg"] for r in rs), 4) if rs else None,
        at_entry=snap_block([r["at_entry"] for r in rs]),
        at_action_label="シュート時点" if is_shot else "最初の行動（クロス等）時点",
        at_action=snap_block([r[act] for r in rs]),
        at_action_classes=class_counts([r[act] for r in rs]),
        at_entry_classes=class_counts([r["at_entry"] for r in rs]),
        best_on_path=snap_block([r["best_on_path"] for r in rs]),
        best_on_path_classes=class_counts([r["best_on_path"] for r in rs]),
        knn_at_action={k: dist([r[act][k] for r in rs if r[act]])
                       for k in ("knn_xg_k5", "knn_xg_k8", "knn_xg_k12", "knn_max_dist_sd",
                                 "angle_pctile_in_self_shots")},
        knn_best_on_path=dist([r["best_on_path"]["knn_xg_k8"] for r in rs if r["best_on_path"]]))

# ------------------------------------------------------------ 切り分け（対象34）
def stopper_block(rs, key="at_first_action"):
    """位置の3区分ごとに、体勢・守備・味方を数える。"""
    b = {}
    for c in CLASSES + ["全数"]:
        sub = [r for r in rs if r[key] and (c == "全数" or r[key]["position_class"] == c)]
        ss = [r[key] for r in sub]
        b[c] = dict(
            n=len(sub), denom=len(rs),
            facing_over45=share(ss, lambda s: (s["facing_goal_deg"] or 0) > 45),
            facing_over90=share(ss, lambda s: (s["facing_goal_deg"] or 0) > 90),
            near_def_within2=share(ss, lambda s: (s["near_def_m"] or 99) <= 2.0),
            blockers_1plus=share(ss, lambda s: s["blockers_n"] >= 1),
            blockers_2plus=share(ss, lambda s: s["blockers_n"] >= 2),
            mates_central_1plus=share(ss, lambda s: s["mates_central_box"] >= 1),
            angle=dist([s["goal_angle_deg"] for s in ss]),
            depth=dist([s["depth_m"] for s in ss]), abs_lx=dist([s["abs_lx"] for s in ss]),
            facing=dist([s["facing_goal_deg"] for s in ss]),
            near_def=dist([s["near_def_m"] for s in ss]),
            blockers=dist([s["blockers_n"] for s in ss]),
            goal_side=dist([s["goal_side_n"] for s in ss]),
            mates_central=dist([s["mates_central_box"] for s in ss]),
            mates_in_box=dist([s["mates_in_box"] for s in ss]),
            knn_xg_k8=dist([s["knn_xg_k8"] for s in ss]),
            regions=dict(collections.Counter(s["region"] for s in ss)),
            seq_ids=[r["seq_id"] for r in sub])
    return b

out["target_decomposition"] = dict(
    at_cross=stopper_block(target),
    best_on_path=stopper_block([r for r in target if r["best_on_path"]], "best_on_path"),
    at_entry=stopper_block(target, "at_entry"),
    note="3区分は本人シュート53局面の角度の四分位による要約。体勢・守備の有無は重なるので"
         "足し合わせは100%にならない")

# 位置並み／境界だった局面の明細（目視候補）
out["target_records"] = [dict(
    seq_id=r["seq_id"], date=r["date"], opponent=r["opponent"], team=r["team"],
    beleza=r["beleza"], supply=r["what_choice"], entry_edge=r["entry_edge"],
    cut_kind=r["cut_kind"], cross_s=r["entrant_first_action_s"], horizon_s=r["horizon_s"],
    at_entry=r["at_entry"], at_cross=r["at_first_action"], best_on_path=r["best_on_path"])
    for r in sorted(target, key=lambda r: -r["at_first_action"]["goal_angle_deg"])]
out["self_shot_records"] = [dict(
    seq_id=r["seq_id"], date=r["date"], team=r["team"], group=r["group"], xg=r["xg"],
    goals=r["goals"], at_entry=r["at_entry"], at_shot=r["at_shot"])
    for r in self_all]

# 経路: 進入→クロスで位置は良くなったか悪くなったか
out["target_path"] = dict(
    angle_entry_to_cross=dist([r["at_first_action"]["goal_angle_deg"]
                               - r["at_entry"]["goal_angle_deg"] for r in target]),
    angle_improved=share(target, lambda r: r["at_first_action"]["goal_angle_deg"]
                         > r["at_entry"]["goal_angle_deg"]),
    depth_entry_to_cross=dist([r["at_first_action"]["depth_m"] - r["at_entry"]["depth_m"]
                               for r in target]),
    abs_lx_entry_to_cross=dist([r["at_first_action"]["abs_lx"] - r["at_entry"]["abs_lx"]
                                for r in target]),
    cross_s=dist([r["entrant_first_action_s"] for r in target]),
    best_angle_minus_cross=dist([r["best_on_path"]["goal_angle_deg"]
                                 - r["at_first_action"]["goal_angle_deg"]
                                 for r in target if r["best_on_path"]]),
    self_shot_angle_entry_to_shot=dist([r["at_shot"]["goal_angle_deg"]
                                        - r["at_entry"]["goal_angle_deg"]
                                        for r in self_all if r["at_shot"]]))

# ------------------------------------------------------------ 区間・頑健性
clusters = sorted(set(r["cluster"] for r in ent))
by_cl = {c: [r for r in ent if r["cluster"] == c] for c in clusters}
rng = np.random.default_rng(SEED)
boot_sets = [[r for c in rng.choice(clusters, size=len(clusters), replace=True)
              for r in by_cl[c]] for _ in range(REPS)]

def boot_ci(fn):
    vals = [v for v in (fn(bs) for bs in boot_sets) if v is not None]
    return ([round(float(np.percentile(vals, 5)), 3), round(float(np.percentile(vals, 95)), 3)]
            if len(vals) >= REPS * 0.5 else None)

def _t(rs):
    return [r for r in rs if r["group"] == FNF and r["outcome3"] == NONE
            and r["entrant_first_action"] == "クロス"]

def _s(rs):
    return [r for r in rs if r["outcome3"] == SELF and r["at_shot"]]

KEY = {
    "角度 中央値の差（対象34クロス時点 − 本人53シュート時点、度）":
        lambda rs: (st.median(r["at_first_action"]["goal_angle_deg"] for r in _t(rs))
                    - st.median(r["at_shot"]["goal_angle_deg"] for r in _s(rs)))
        if _t(rs) and _s(rs) else None,
    "角度 中央値の差（対象34 − 走って前向き本人19、度）":
        lambda rs: (st.median(r["at_first_action"]["goal_angle_deg"] for r in _t(rs))
                    - st.median(r["at_shot"]["goal_angle_deg"] for r in _s(rs)
                                if r["group"] == FF))
        if _t(rs) and [r for r in _s(rs) if r["group"] == FF] else None,
    "位置だけのk近傍xG 平均の差（対象34 − 本人53）":
        lambda rs: (st.mean(r["at_first_action"]["knn_xg_k8"] for r in _t(rs))
                    - st.mean(r["at_shot"]["knn_xg_k8"] for r in _s(rs)))
        if _t(rs) and _s(rs) else None,
    "実シュート並みの位置の割合（対象34）":
        lambda rs: st.mean(r["at_first_action"]["position_class"] == CLASSES[0]
                           for r in _t(rs)) if _t(rs) else None,
    "経路の最良時点で実シュート並みの割合（対象34）":
        lambda rs: (st.mean(r["best_on_path"]["position_class"] == CLASSES[0]
                            for r in _t(rs) if r["best_on_path"])
                    if [r for r in _t(rs) if r["best_on_path"]] else None),
    "最寄り守備者 中央値の差（対象34 − 本人53、m）":
        lambda rs: (st.median(r["at_first_action"]["near_def_m"] for r in _t(rs))
                    - st.median(r["at_shot"]["near_def_m"] for r in _s(rs)))
        if _t(rs) and _s(rs) else None,
    "遮断守備者数 平均の差（対象34 − 本人53）":
        lambda rs: (st.mean(r["at_first_action"]["blockers_n"] for r in _t(rs))
                    - st.mean(r["at_shot"]["blockers_n"] for r in _s(rs)))
        if _t(rs) and _s(rs) else None,
}
out["key_estimates"] = {lab: dict(value=round(fn(ent), 4), ci90_cluster=boot_ci(fn))
                        for lab, fn in KEY.items()}

def slim(rs, key="at_first_action"):
    rs = [r for r in rs if r[key]]
    if not rs:
        return dict(n=0)
    ss = [r[key] for r in rs]
    return dict(n=len(rs), angle_median=round(st.median(s["goal_angle_deg"] for s in ss), 1),
                depth_median=round(st.median(s["depth_m"] for s in ss), 2),
                abs_lx_median=round(st.median(s["abs_lx"] for s in ss), 2),
                classes={c: sum(s["position_class"] == c for s in ss) for c in CLASSES},
                knn_xg_mean=round(st.mean(s["knn_xg_k8"] for s in ss), 4),
                facing_median=round(st.median(s["facing_goal_deg"] for s in ss
                                              if s["facing_goal_deg"] is not None), 1),
                near_def_median=round(st.median(s["near_def_m"] for s in ss), 2))

out["robustness"] = dict(
    target_all=slim(target),
    target_beleza_excluded=slim([r for r in target if not r["beleza"]]),
    self_beleza_excluded=slim([r for r in self_all if not r["beleza"]], "at_shot"),
    target_by_team={t: slim([r for r in target if r["team"] == t]) for t in ("ノジマ", "相手")},
    target_by_supply={s: slim([r for r in target if r["what_choice"] == s])
                      for s in sorted(set(r["what_choice"] for r in target))},
    target_by_edge={s: slim([r for r in target if r["entry_edge"] == s])
                    for s in sorted(set(r["entry_edge"] for r in target))},
    leave_one_match_out={d: slim([r for r in target if r["date"] != d])
                         for d in sorted(set(r["date"] for r in target))},
    note="小母数の内訳は探索的。境界（本人53の四分位）は全数で固定したまま")

# 事後の座標感度（クロスのイベント座標がゴールラインの外に少し出る局面を見てから足した）:
# イベント座標ではなく、そのフレームの進入者本人の位置で角度を測り直す。
out["posthoc_coordinate_sensitivity"] = {}
for lab, rs, key in (("対象34クロス時点", target, "at_first_action"),
                     ("本人53シュート時点", self_all, "at_shot")):
    ss = [r[key] for r in rs if r[key]]
    pa = [goal_angle(s["player_lx"], s["player_depth_m"]) for s in ss]
    out["posthoc_coordinate_sensitivity"][lab] = dict(
        n=len(ss), event_depth_negative=sum(s["depth_m"] < 0 for s in ss),
        player_depth_negative=sum(s["player_depth_m"] < 0 for s in ss),
        event_player_dist_m=dist([math.hypot(s["lx"] - s["player_lx"],
                                             s["depth_m"] - s["player_depth_m"]) for s in ss]),
        player_position_angle=dist(pa),
        player_classes={c: sum(position_class(a) == c for a in pa) for c in CLASSES})

(BASE / "t20-cross-escape-positions-2026-12-11.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("JSON written")
print(json.dumps(dict(thresholds=out["definition"]["thresholds"], knn=knn_diag,
                      key=out["key_estimates"]), ensure_ascii=False, indent=1))
for lab, b in out["groups"].items():
    a = b["at_action"]
    print(lab, "n=", b["n"], "| 角度med", a["goal_angle_deg"].get("median"),
          "p25-75", a["goal_angle_deg"].get("p25"), a["goal_angle_deg"].get("p75"),
          "| 深さ", a["depth_m"].get("median"), "|lx|", a["abs_lx"].get("median"),
          "距離", a["goal_dist_m"].get("median"), "| 向き", a["facing_goal_deg"].get("median"),
          "45度以内", a["facing_within45"], "| 最寄り", a["near_def_m"].get("median"),
          "遮断med", a["blockers_n"].get("median"), "ゴール側", a["goal_side_n"].get("median"),
          "| 味方中央", a["mates_central_box"].get("median"),
          "| knn", b["knn_at_action"]["knn_xg_k8"].get("mean"),
          "| 区分", {k[:6]: v["n"] for k, v in b["at_action_classes"].items()},
          "| 領域", a["regions"])
print(json.dumps(out["target_decomposition"], ensure_ascii=False, indent=1)[:6000])
print(json.dumps(out["robustness"], ensure_ascii=False, indent=1)[:4000])
print(json.dumps(out["target_path"], ensure_ascii=False, indent=1))

# ------------------------------------------------------------ 図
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
fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.4))
fig.suptitle("T-20 クロスから始まった34局面は打てたはずの位置だったか"
             "（走って前向きでない・シュートなし・クロスから開始）",
             fontsize=13, color=NAVY, weight="bold")

def pitch(ax):
    ax.add_patch(patches.Rectangle((-20.16, 0), 40.32, 16.5, fill=False, ec=NAVY, lw=1.4))
    ax.add_patch(patches.Rectangle((-9.16, 0), 18.32, 5.5, fill=False, ec=GRAY, lw=1.0))
    for x in (-9.16, 9.16):
        ax.plot([x, x], [0, 22], color=GRAY, lw=.8, ls=":")
    ax.plot([-POST, POST], [0, 0], color=RED, lw=4)
    ax.set_xlim(37, -37); ax.set_ylim(24, -3); ax.set_aspect("equal")  # lx+=左、ゴール上では左を画面左へ（2026-12-11訂正）
    ax.set_xlabel("横位置 lx（m、+が攻撃側の左＝画面左。点線=中央レーン境界±9.16）"); ax.set_ylabel("ゴールラインからの深さ（m）")

ax = axes[0][0]; pitch(ax)
ax.scatter([r["at_shot"]["lx"] for r in self_all], [r["at_shot"]["depth_m"] for r in self_all],
           s=42, color=TEAL, alpha=.55, label="進入者本人シュート53局面（シュート時点）")
ax.scatter([r["at_first_action"]["lx"] for r in target],
           [r["at_first_action"]["depth_m"] for r in target],
           s=72, marker="X", color=RED, edgecolor="white", lw=.6,
           label="対象34局面（クロス時点）")
ax.set_title("位置：クロスを上げた場所 対 実際に打たれた場所", fontsize=10.5)
ax.legend(fontsize=8.5, loc="lower center"); ax.grid(alpha=.2)

ax = axes[0][1]; pitch(ax)
for r in target:
    e, c = r["at_entry"], r["at_first_action"]
    ax.annotate("", xy=(c["lx"], c["depth_m"]), xytext=(e["lx"], e["depth_m"]),
                arrowprops=dict(arrowstyle="->", color=RED, lw=1.0, alpha=.55))
ax.scatter([r["at_entry"]["lx"] for r in target], [r["at_entry"]["depth_m"] for r in target],
           s=26, color=NAVY, label="進入時点（進入者）")
ax.set_title("対象34局面の進入→クロス（矢印の先がクロス時点）", fontsize=10.5)
ax.legend(fontsize=8.5, loc="lower center"); ax.grid(alpha=.2)

ax = axes[1][0]
bins = np.arange(0, 95, 5)
ax.hist(_self_angles, bins=bins, color=TEAL, alpha=.55, label="本人シュート53局面（シュート時点）")
ax.hist([r["at_first_action"]["goal_angle_deg"] for r in target], bins=bins, color=RED,
        alpha=.75, label="対象34局面（クロス時点）")
for x, lab in ((P10, f"本人シュート下位10%点 {P10}度"), (P25, f"第1四分位 {P25}度")):
    ax.axvline(x, color=NAVY, lw=1.4, ls="--"); ax.text(x + .6, 13, lab,
                                                        fontsize=8.5, color=NAVY, rotation=90)
ax.set_xlabel("ゴール角度（両ポストが張る角度、度。大きいほど打つ位置）"); ax.set_ylabel("局面数")
ax.set_title("位置の物差しは実シュートの分布そのもの", fontsize=10.5)
ax.legend(fontsize=8.5); ax.grid(axis="y", alpha=.25)

ax = axes[1][1]
ax.scatter([r["at_shot"]["goal_angle_deg"] for r in self_all],
           [r["at_shot"]["facing_goal_deg"] for r in self_all], s=44, color=TEAL, alpha=.6,
           label="本人シュート53局面")
ax.scatter([r["at_first_action"]["goal_angle_deg"] for r in target],
           [r["at_first_action"]["facing_goal_deg"] for r in target], s=74, marker="X",
           color=RED, edgecolor="white", lw=.6, label="対象34局面（クロス時点）")
ax.axhline(45, color=NAVY, lw=1.2, ls="--"); ax.axvline(P25, color=NAVY, lw=1.2, ls="--")
ax.text(2, 48, "向き45度（前向きの境界）", fontsize=8.5, color=NAVY)
ax.text(P25 + 1, 128, f"本人シュート角度の第1四分位 {P25}度", fontsize=8.5, color=NAVY)
ax.set_xlabel("ゴール角度（度）"); ax.set_ylabel("身体の向きとゴール中央の角度（度。小さいほど前向き）")
ax.set_title("位置（横）×体勢（縦）：右下が「打てる位置で前向き」", fontsize=10.5)
ax.legend(fontsize=8.5); ax.grid(alpha=.25)

fig.text(.01, .005, "定義: FORMAT.md第9節（速度4.5m/s超・向き45度以内、セットプレー除外区間方式、"
                    "xGはシュート単位帰属、窓は局面終了まで）。対象は t20-post-entry-dynamics の"
                    "34局面を同一コードで再現（照合不一致0）。記述であり、打たせる指示の見返りは未解決。",
         fontsize=8.5, color="#44586B")
fig.tight_layout(rect=(0, .025, 1, .96))
fig.savefig(BASE / "t20-cross-escape-positions-2026-12-11.png", dpi=170)
print("PNG written")

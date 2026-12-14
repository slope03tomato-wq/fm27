#!/usr/bin/env python3
"""T-20 コーナー/FK込みの総価値（両チーム合算261局面、2026-12-11。決定C維持）。

ユーザー承認済み「次の測定はコーナー/FK期待値込みの総価値を先に実行」。
直前測定 t20-post-entry-dynamics-2026-12-11 の留保（シュートなし局面の
コーナー/FK切断が走って前向き1/58 対 走って前向きでない8/83局面あり、
セットプレーの価値が未測定）を埋める。戦術設定の変更・試行の決定はしない。

集計前に固定した設計上の要点（結果を見てから動かさない）:
  * 総価値の主指標は「切断の全数」で数える。1対8はシュートなし局面だけの
    数であり、シュートの後にコーナーで切れた局面（セーブ・ブロック等で
    ゴールラインを割った形を含む）を外すと、シュートに至りやすい群ほど
    セットプレー分を取りこぼす結果条件付けになる。したがって主指標は
    261局面中 cut_kind のある全局面にセットプレー分を足し、シュートなし
    限定（1対8）は直前測定の留保そのものへの答えとして併記する感度に置く。
  * 主は期待値版、実測版は感度確認。問いは「切断された時点でその進入が
    持っていた価値」であり、切断は全局面でも数十局面・主対照では十数局面
    ずつしかないため、実際に起きたシュート1本で総価値が大きく動く。
    期待値は同じ9試合・両チームのコーナー／場所別FKの全数から作る
    （標本内の平滑化であり、外部の期待値ではない旨を明記する）。
  * セットプレー区間は FORMAT.md 第9節4の除外区間とちょうど対になる形:
    セットプレーイベント（コーナー flags 64／FK flags 16、直接シュート含む）
    のフレームから、相手の保持が1フレームでも現れる直前まで（試合の区切り
    でも終わる）。こぼれ球の継続と、区間の中で再度得たコーナー/FKも含む。
    区間の中に現れた2回目以降のセットプレーは分母に別に数えず、区間の
    開始1回として数える（二重計上の回避。生のイベント数も診断に出す）。
  * xGはシュート単位帰属のみ（第9節1。累積差分は使わない）。得点は
    シュート種別1。境界は速度4.5m/s超・向き45度以内で固定（第9節9）。
    観測窓は局面終了まで（現行のまま）。FKの場所は縦3分割
    （ファイナルサード／ミドルサード／自陣サード）で分け、期待値の区分は
    コーナー、ファイナルサードFK、それ以外のFKとする。
  * 区間は試合×チーム18組のクラスターブートストラップ90%区間（4000回）。
    期待値版では、取り直した組の中のセットプレー全数から期待値も作り直す
    （進入側と期待値側の両方の不確実性を入れる）。区分が空になった回は
    種類全体（コーナー全体／FK全体）の平均で代用する。
  * 頑健性: ベレーザ戦2試合除外（期待値も除外後の全数で作り直す）、
    1試合ずつ抜く範囲、チーム別（共通の期待値を当てた版を主とし、
    チーム別の期待値版もJSONに置く）、1局面の重み。

再現照合: t20-opponent-contrast-2026-12-11.py の extract_entries を
定義不変で再実行し（内部参照とセットプレー区間だけ追加）、直前測定の
JSONと261局面の群・xG・シュート・切断種別・結末を照合する。
母数261・58/83/56/64・シュートなし切断1/8・xG/局面0.1039対0.0208が
一致しなければ停止する。

留保（脚本の側でも明記）: セットプレー区間は相手の保持が現れるまでで
あるため、コーナーのこぼれを拾って長く保持し続けた先のシュートも
セットプレー分に入る（除外区間方式と対にするための定義であり、
「コーナーそのものの価値」より広い）。区間の長さとシュートまでの時間を
診断に出す。切断の時刻はセットプレーを蹴ったフレームであり、進入から
切断までの秒数にはボールを置き直す停止時間が含まれる。介入の見返り
（指示で進入の形を増やしたときに切断率や供給が通る割合が保たれるか）は
本測定でも出ない。

出力: t20-setpiece-total-value-2026-12-11.json ＋ 図PNG
再実行: python3 t20-setpiece-total-value-2026-12-11.py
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
import fmlens_metrics as FM  # noqa: E402

# ------------------------------------------------------------ 抽出の再実行（定義不変、内部参照のみ追加）
_src = (BASE / "t20-opponent-contrast-2026-12-11.py").read_text(encoding="utf-8")
_head, _sep, _ = _src.partition("\n# ------------------------------------------------------------ 全試合\n")
assert _sep
_old = "        records.append(rec)\n    return records, ft_rows, dict(diag)"
_new = ('        rec.update(_k=k, _a=a, _ob=ob, _halfL=halfL, _sp_interval=sp["interval"],\n'
        '                   _sp_i=(sp["setpiece"]["_i"] if sp["setpiece"] else None))\n'
        "        records.append(rec)\n    return records, ft_rows, dict(diag)")
assert _head.count(_old) == 1
G = {"__file__": str(BASE / "t20-opponent-contrast-2026-12-11.py"), "__name__": "t20_opp_head"}
exec(compile(_head.replace(_old, _new), "t20-opponent-contrast(head+refs)", "exec"), G)
B, Match, View = G["B"], G["Match"], G["View"]
extract_entries = G["extract_entries"]
PASS, CROSS, SHOT = G["PASS"], G["CROSS"], G["SHOT"]
BALL_EV = tuple(PASS) + tuple(CROSS) + tuple(SHOT) + (24,)

FF, FNF = "走って（4.5m/s超）・前向き", "走って（4.5m/s超）・前向きでない"
SF, SNF = "走らず（4.5m/s以下）・前向き", "走らず（4.5m/s以下）・前向きでない"
GROUPS = [FF, FNF, SF, SNF]
SHORT = {FF: "走って・前向き", FNF: "走って・前向きでない",
         SF: "走らず・前向き", SNF: "走らず・前向きでない"}
CATS = ["コーナー", "ファイナルサードFK", "それ以外のFK（ミドルサード・自陣サード）"]


def ev_kind(e):
    return ("シュート" if e["eventType"] in SHOT else "クロス" if e["eventType"] in CROSS
            else "パス" if e["eventType"] in PASS else "種別24（クリア等）")


def sp_unit(M, V, team, label, lo, hi, kind, e, nested):
    """セットプレー区間1回分（除外区間と対になる形）の実測。"""
    F = M.frames
    halfL = F[lo]["halfL"]
    lx, ay = V.conv(F[lo]["per"], e["lat"], e["lon"])
    third = FM.third_of(ay, halfL)
    shots = [x for x in M.events if x["team"] == team and lo <= x["_i"] <= hi
             and x["eventType"] in SHOT]
    return dict(
        date=M.m["date"], opponent=M.m["opponent"], beleza=M.beleza, team=label,
        cluster=f'{M.m["date"]}-{label}', kind=kind,
        category=("コーナー" if kind == "コーナー" else
                  "ファイナルサードFK" if third == "ファイナルサード" else CATS[2]),
        third=third, lane=FM.lane_of(lx), kick_lx=round(lx, 2),
        kick_depth_m=round(halfL - ay, 2),      # ゴールラインからの距離
        kick_goal_dist_m=round(math.hypot(lx, halfL - ay), 2),
        minute=round(F[lo]["dt"] / 240, 1),
        event_type=e["eventType"], event_kind=ev_kind(e) if e["eventType"] in BALL_EV
        else f'種別{e["eventType"]}',
        direct_shot=e["eventType"] in SHOT, taker_pid=e["playerId"],
        duration_s=round((F[hi]["dt"] - F[lo]["dt"]) / 4, 2),
        nested_setpieces=nested, lo=lo, hi=hi,
        shots=len(shots), xg=round(sum(x.get("_xg", 0.0) for x in shots), 4),
        goals=sum(x["eventType"] == 1 for x in shots),
        first_shot_s=(round((F[shots[0]["_i"]]["dt"] - F[lo]["dt"]) / 4, 2)
                      if shots else None),
        shot_list=[dict(s=round((F[x["_i"]]["dt"] - F[lo]["dt"]) / 4, 2),
                        xg=round(x.get("_xg", 0.0), 4), type=x["eventType"],
                        pid=x["playerId"]) for x in shots])


rows, units, diag_sp = [], [], collections.Counter()
for m in B.collect_matches():
    M = Match(m)
    for lab, team in (("ノジマ", M.noj), ("相手", M.opp)):
        V = View(M, team)
        intervals = FM.setpiece_exclusion_intervals(M.frames, team, M.team_events(team))
        # 区間の中の2回目以降は開始1回に畳む
        kept = []
        for lo, hi, kind, e in intervals:
            diag_sp[f"生イベント-{kind}"] += 1
            if kept and lo <= kept[-1][1]:
                kept[-1][4].append(kind)
                diag_sp[f"区間の中の2回目以降-{kind}"] += 1
                continue
            kept.append([lo, hi, kind, e, []])
        by_lo = {}
        for lo, hi, kind, e, nested in kept:
            u = sp_unit(M, V, team, lab, lo, hi, kind, e, nested)
            units.append(u)
            by_lo[lo] = u
        recs, _, _ = extract_entries(M, m, team, lab)
        for r in recs:
            r["team"] = lab
            if r.get("how_speed_x_facing") and r.get("cut_kind"):
                lo, hi = r["_sp_interval"]
                u = by_lo.get(lo)
                assert u is not None, (r["seq_id"], lo)   # 切断点は区間の開始のはず
                r["_unit"] = u
                u.setdefault("credited_to", []).append(r["seq_id"])
                F = M.frames
                k, a, ob = r["_k"], r["_a"], r["_ob"]
                # 切断の手前で何が起きたか（ボールイベントのみ。停止時間を含むため
                # 「進入から最後のボールイベントまで」と「そこから蹴るまで」を分ける）
                before = [x for x in M.events if a <= x["_i"] <= ob
                          and x["eventType"] in BALL_EV]
                own_before = [x for x in before if x["team"] == team]
                after_entry = [x for x in before if x["_i"] > k]
                last = before[-1] if before else None
                last_own = own_before[-1] if own_before else None
                r["cut_detail"] = dict(
                    seconds_entry_to_setpiece_kick=round((F[lo]["dt"] - F[k]["dt"]) / 4, 2),
                    seconds_entry_to_last_ball_event=(
                        round((F[last["_i"]]["dt"] - F[k]["dt"]) / 4, 2) if last else None),
                    seconds_last_ball_event_to_kick=(
                        round((F[lo]["dt"] - F[last["_i"]]["dt"]) / 4, 2) if last else None),
                    last_ball_event=(("自軍" if last["team"] == team else "守備側")
                                     + "の" + ev_kind(last)) if last else None,
                    last_ball_event_pid=last["playerId"] if last else None,
                    last_own_event=ev_kind(last_own) if last_own else None,
                    last_own_event_pid=last_own["playerId"] if last_own else None,
                    last_own_by_entrant=bool(last_own
                                             and last_own["playerId"] == r["entrant_pid"]),
                    own_shots_after_entry=sum(x["team"] == team and x["eventType"] in SHOT
                                              for x in after_entry),
                    own_crosses_after_entry_all=sum(x["team"] == team
                                                    and x["eventType"] in CROSS
                                                    for x in after_entry),
                    def_clear_after_entry=sum(x["team"] != team and x["eventType"] == 24
                                              for x in after_entry),
                    ball_events_after_entry=len(after_entry))
            rows.append(r)
    print(m["date"], m["opponent"], "局面", len(rows), "セットプレー区間", len(units), flush=True)

ent = [r for r in rows if r.get("how_speed_x_facing")]
_prev = json.loads((BASE / "t20-post-entry-dynamics-2026-12-11.json").read_text(encoding="utf-8"))
_prev_by = {r["seq_id"]: r for r in _prev["records"]}
assert len(_base(rows)) == 585 and len(_base(ent)) == 261, (len(_base(rows)), len(_base(ent)))  # Q-132
_mm = collections.Counter()
for r in _base(ent):
    p = _prev_by[r["seq_id"]]
    for f in ("xg", "shots", "goals", "cut_kind", "team", "entrant_pid"):
        if r.get(f) != p.get(f):
            _mm[f] += 1
    if r["how_speed_x_facing"] != p["group"]:
        _mm["group"] += 1
    for f in ("outcome3", "outcome5", "horizon_s", "entrant_first_action",
              "own_crosses_after_entry", "own_passes_after_entry", "ending"):
        r[f] = p[f]                      # 直前測定の明細をそのまま引き継ぐ
    r["group"] = r["how_speed_x_facing"]
    r["cluster"] = f'{r["date"]}-{r["team"]}'
    u = r.get("_unit")
    r["sp_category"] = u["category"] if u else None
    r["sp_xg_realized"] = u["xg"] if u else 0.0
    r["sp_shots_realized"] = u["shots"] if u else 0
    r["sp_goals_realized"] = u["goals"] if u else 0
assert not _mm, dict(_mm)


def grp(rs, g):
    return [r for r in rs if r["group"] == g]

assert [len(grp(_base(ent), g)) for g in GROUPS] == [58, 83, 56, 64]  # Q-132: 値の門は既存9試合分
assert round(st.mean(r["xg"] for r in grp(_base(ent), FF)), 4) == 0.1039
assert round(st.mean(r["xg"] for r in grp(_base(ent), FNF)), 4) == 0.0208
_noshot_cut = {g: sum(bool(r["cut_kind"]) and r["outcome3"] == "シュートなし"
                      for r in grp(_base(ent), g)) for g in GROUPS}
assert (_noshot_cut[FF], _noshot_cut[FNF]) == (1, 8), _noshot_cut
assert all(len(u.get("credited_to", [])) <= 1 for u in units)   # 1区間を2局面に付けない
print("REPRO OK 585局面・進入者261・58/83/56/64・0.1039対0.0208・シュートなし切断1対8")
print("切断の全数", {SHORT[g]: sum(bool(r["cut_kind"]) for r in grp(ent, g)) for g in GROUPS},
      "シュートなしのみ", {SHORT[g]: _noshot_cut[g] for g in GROUPS})
print("セットプレー区間", len(units), collections.Counter(u["category"] for u in units), dict(diag_sp))


# ------------------------------------------------------------ 部品
def dist(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return dict(n=0)
    return dict(n=len(xs), median=round(st.median(xs), 2), mean=round(st.mean(xs), 2),
                p25=round(float(np.percentile(xs, 25)), 2),
                p75=round(float(np.percentile(xs, 75)), 2),
                min=round(min(xs), 2), max=round(max(xs), 2))


def expectation(us):
    """区分ごとの1回あたり平均xG（分母は区間の開始回数）。"""
    out = {}
    for c in CATS:
        sub = [u for u in us if u["category"] == c]
        out[c] = st.mean(u["xg"] for u in sub) if sub else None
    for c in CATS:                       # 空の区分は種類全体で代用（ブートストラップ用）
        if out[c] is None:
            kind = "コーナー" if c == "コーナー" else "FK"
            sub = [u for u in us if u["kind"] == kind] or us
            out[c] = st.mean(u["xg"] for u in sub) if sub else 0.0
    return out


def sp_value(r, exp, scope="全切断"):
    if not r["cut_kind"]:
        return 0.0, 0.0
    if scope == "シュートなし限定" and r["outcome3"] != "シュートなし":
        return 0.0, 0.0
    return exp[r["sp_category"]], r["sp_xg_realized"]


def total_block(rs, exp, scope="全切断"):
    n = len(rs)
    if not n:
        return dict(n=0)
    ev = [sp_value(r, exp, scope) for r in rs]
    return dict(
        n=n, open_xg_per=round(st.mean(r["xg"] for r in rs), 4),
        cuts=sum(bool(r["cut_kind"]) for r in rs),
        cuts_no_shot=sum(bool(r["cut_kind"]) and r["outcome3"] == "シュートなし" for r in rs),
        cuts_after_shot=sum(bool(r["cut_kind"]) and r["outcome3"] != "シュートなし" for r in rs),
        cut_rate=round(sum(bool(r["cut_kind"]) for r in rs) / n, 4),
        sp_expected_per=round(st.mean(x[0] for x in ev), 4),
        sp_realized_per=round(st.mean(x[1] for x in ev), 4),
        total_expected_per=round(st.mean(r["xg"] + x[0] for r, x in zip(rs, ev)), 4),
        total_realized_per=round(st.mean(r["xg"] + x[1] for r, x in zip(rs, ev)), 4),
        sp_shots_realized=sum(r["sp_shots_realized"] for r in rs
                              if scope == "全切断" or r["outcome3"] == "シュートなし"),
        sp_goals_realized=sum(r["sp_goals_realized"] for r in rs
                              if scope == "全切断" or r["outcome3"] == "シュートなし"),
        open_goals=sum(r["goals"] for r in rs))


def contrast(rs, us, scope="全切断"):
    exp = expectation(us)
    a, b = total_block(grp(rs, FF), exp, scope), total_block(grp(rs, FNF), exp, scope)
    if not a.get("n") or not b.get("n"):
        return None
    d = dict(scope=scope, ff=a, fnf=b,
             expectation={c: round(exp[c], 4) for c in CATS},
             expectation_denom={c: sum(u["category"] == c for u in us) for c in CATS})
    # 差は丸める前の平均同士で取る（表示値同士の引き算と0.0001ずれることがある）
    def exact(x):
        ev = [sp_value(r, exp, scope) for r in x]
        return dict(open_xg_per=st.mean(r["xg"] for r in x),
                    sp_expected_per=st.mean(v[0] for v in ev),
                    sp_realized_per=st.mean(v[1] for v in ev),
                    total_expected_per=st.mean(r["xg"] + v[0] for r, v in zip(x, ev)),
                    total_realized_per=st.mean(r["xg"] + v[1] for r, v in zip(x, ev)),
                    cut_rate=st.mean(bool(r["cut_kind"]) for r in x))
    ea, eb = exact(grp(rs, FF)), exact(grp(rs, FNF))
    for key in ea:
        d[f"diff_{key}"] = round(ea[key] - eb[key], 4)
    for key in ("total_expected_per", "total_realized_per"):
        d[f"shrink_{key}"] = round(d["diff_open_xg_per"] - d[f"diff_{key}"], 4)
        d[f"remaining_share_{key}"] = (round(d[f"diff_{key}"] / d["diff_open_xg_per"], 4)
                                       if d["diff_open_xg_per"] else None)
    return d


clusters = sorted(set(r["cluster"] for r in ent) | set(u["cluster"] for u in units))
ent_by_c = {c: [r for r in ent if r["cluster"] == c] for c in clusters}
unit_by_c = {c: [u for u in units if u["cluster"] == c] for c in clusters}
rng = np.random.default_rng(SEED)
boot = []
for _ in range(REPS):
    cs = list(rng.choice(clusters, size=len(clusters), replace=True))
    boot.append(([r for c in cs for r in ent_by_c[c]], [u for c in cs for u in unit_by_c[c]]))


def boot_ci(fn, nd=4):
    vals = [fn(rs, us) for rs, us in boot]
    vals = [v for v in vals if v is not None and not (isinstance(v, float) and math.isnan(v))]
    if len(vals) < REPS * 0.5:
        return None
    return [round(float(np.percentile(vals, 5)), nd), round(float(np.percentile(vals, 95)), nd)]


def diff_of(scope, key):
    def f(rs, us):
        c = contrast(rs, us, scope)
        return None if c is None else c[key]
    return f


out = dict(
    title="T-20 コーナー/FK込みの総価値（両チーム合算・進入者あり261局面）",
    definition=dict(
        source="t20-opponent-contrast-2026-12-11.py extract_entries 再実行（FORMAT.md第9節）。"
               "直前測定 t20-post-entry-dynamics-2026-12-11.json の261局面と照合し不一致0、"
               "母数261・58/83/56/64・シュートなし切断1対8・xG/局面0.1039対0.0208を再現",
        setpiece_interval="セットプレーイベント（コーナー flags 64／FK flags 16、直接シュート含む）"
                          "のフレームから、相手の保持が1フレームでも現れる直前まで"
                          "（第9節4の除外区間と対になる形。こぼれ球の継続と区間の中で"
                          "再度得たコーナー/FKを含む。2回目以降は分母に別に数えない）",
        primary="主指標は切断の全数（シュートの後のコーナーを含む）×期待値版。"
                "1対8はシュートなし局面だけの数で、それだけを足すとシュートに至りやすい群ほど"
                "セットプレー分を取りこぼすため、シュートなし限定は感度に置く。"
                "実測版も感度確認（切断は十数局面ずつで、シュート1本で大きく動く）",
        expectation="同じ9試合・両チームのコーナー／ファイナルサードFK／それ以外のFKの"
                    "区間開始回数を分母にした1回あたり平均xG。標本内の平滑化であり外部の期待値ではない",
        xg="シュート単位帰属のみ（第9節1）。得点はシュート種別1。境界は速度4.5m/s超・向き45度以内",
        interval="試合×チーム18組クラスターブートストラップ90%区間（4000回、目安）。"
                 "期待値も取り直した組から作り直す",
        caveat="区間は相手の保持が現れるまでのため、こぼれを拾って長く保持した先のシュートも"
               "セットプレー分に入る（コーナーそのものの価値より広い）。切断の時刻は蹴ったフレームで、"
               "進入からの秒数には停止時間が含まれる。下流の記述であり因果ではない。"
               "介入の見返りは未解決"),
    diagnostics=dict(raw_setpiece_events=dict(diag_sp), intervals=len(units),
                     clusters=len(clusters), matches=9,
                     cuts_all={SHORT[g]: sum(bool(r["cut_kind"]) for r in grp(ent, g))
                               for g in GROUPS},
                     cuts_no_shot={SHORT[g]: _noshot_cut[g] for g in GROUPS}))

# ------------------------------------------------------------ 1) セットプレー1回の価値（9試合の全数）
def unit_block(us):
    n = len(us)
    if not n:
        return dict(n=0)
    return dict(n=n, xg_total=round(sum(u["xg"] for u in us), 3),
                xg_per=round(st.mean(u["xg"] for u in us), 4),
                shots=sum(u["shots"] for u in us),
                shots_per=round(st.mean(u["shots"] for u in us), 3),
                with_shot=sum(u["shots"] > 0 for u in us),
                with_shot_rate=round(sum(u["shots"] > 0 for u in us) / n, 4),
                goals=sum(u["goals"] for u in us),
                direct_shot=sum(u["direct_shot"] for u in us),
                nested=sum(len(u["nested_setpieces"]) for u in us),
                duration_s=dist([u["duration_s"] for u in us]),
                first_shot_s=dist([u["first_shot_s"] for u in us]),
                kick_depth_m=dist([u["kick_depth_m"] for u in us]),
                kick_goal_dist_m=dist([u["kick_goal_dist_m"] for u in us]),
                lanes=dict(collections.Counter(u["lane"] for u in us)),
                max_xg_one=round(max(u["xg"] for u in us), 4),
                top3_share=round(sum(sorted((u["xg"] for u in us), reverse=True)[:3])
                                 / sum(u["xg"] for u in us), 4) if sum(u["xg"] for u in us) else None)

out["setpiece_value_all_matches"] = dict(
    by_category={c: unit_block([u for u in units if u["category"] == c]) for c in CATS},
    by_kind={k: unit_block([u for u in units if u["kind"] == k]) for k in ("コーナー", "FK")},
    fk_by_third={t: unit_block([u for u in units if u["kind"] == "FK" and u["third"] == t])
                 for t in ("ファイナルサード", "ミドルサード", "自陣サード")},
    fk_final_by_lane={ln: unit_block([u for u in units if u["category"] == "ファイナルサードFK"
                                      and u["lane"] == ln])
                      for ln in ("中央", "ハーフスペース", "ワイド")},
    by_team={t: {c: unit_block([u for u in units if u["team"] == t and u["category"] == c])
                 for c in CATS} for t in ("ノジマ", "相手")},
    beleza_excluded={c: unit_block([u for u in units if not u["beleza"] and u["category"] == c])
                     for c in CATS},
    ci90_xg_per={c: boot_ci(lambda rs, us, c=c: (st.mean(u["xg"] for u in us
                                                         if u["category"] == c)
                                                 if any(u["category"] == c for u in us) else None))
                 for c in CATS},
    # 区間の広さの診断: シュートが蹴ってから何秒後か
    shot_timing={c: {b: sum(1 for u in units if u["category"] == c for s in u["shot_list"]
                            if lo < s["s"] <= hi)
                     for b, lo, hi in (("5秒以内", -1, 5), ("5〜15秒", 5, 15),
                                       ("15秒超", 15, 10 ** 9))}
                 for c in CATS},
    xg_by_shot_timing={c: {b: round(sum(s["xg"] for u in units if u["category"] == c
                                        for s in u["shot_list"] if lo < s["s"] <= hi), 3)
                           for b, lo, hi in (("5秒以内", -1, 5), ("5〜15秒", 5, 15),
                                             ("15秒超", 15, 10 ** 9))}
                       for c in CATS})

# ------------------------------------------------------------ 2) 総価値（主対照・4群・チーム別）
EXP = expectation(units)
out["total_value"] = dict(
    expectation_used={c: round(EXP[c], 4) for c in CATS},
    main_all_cuts=contrast(ent, units, "全切断"),
    sensitivity_no_shot_only=contrast(ent, units, "シュートなし限定"),
    four_groups_all_cuts={SHORT[g]: total_block(grp(ent, g), EXP) for g in GROUPS},
    four_groups_no_shot_only={SHORT[g]: total_block(grp(ent, g), EXP, "シュートなし限定")
                              for g in GROUPS},
    by_team={t: dict(
        common_expectation=contrast([r for r in ent if r["team"] == t], units),
        common_expectation_no_shot_only=contrast([r for r in ent if r["team"] == t], units,
                                                 "シュートなし限定"),
        team_expectation=contrast([r for r in ent if r["team"] == t],
                                  [u for u in units if u["team"] == t]),
        four_groups={SHORT[g]: total_block([r for r in grp(ent, g) if r["team"] == t], EXP)
                     for g in GROUPS}) for t in ("ノジマ", "相手")})
for scope, key in (("全切断", "main_all_cuts"), ("シュートなし限定", "sensitivity_no_shot_only")):
    out["total_value"][key]["ci90"] = {
        k: boot_ci(diff_of(scope, k))
        for k in ("diff_open_xg_per", "diff_sp_expected_per", "diff_sp_realized_per",
                  "diff_total_expected_per", "diff_total_realized_per", "diff_cut_rate")}
    print(scope, json.dumps(out["total_value"][key], ensure_ascii=False), flush=True)

# 差を消すのに必要なセットプレー1回の価値（損益分岐の目安）
def breakeven(rs, scope):
    a, b = grp(rs, FF), grp(rs, FNF)
    def rate(x):
        return sum(bool(r["cut_kind"]) and (scope == "全切断"
                                            or r["outcome3"] == "シュートなし")
                   for r in x) / len(x)
    d_open = st.mean(r["xg"] for r in a) - st.mean(r["xg"] for r in b)
    d_rate = rate(a) - rate(b)
    return dict(scope=scope, open_diff=round(d_open, 4),
                cut_rate_ff=round(rate(a), 4), cut_rate_fnf=round(rate(b), 4),
                cut_rate_diff=round(d_rate, 4),
                value_per_setpiece_to_erase_diff=(round(-d_open / d_rate, 4)
                                                  if d_rate < 0 else None),
                note=("切断率が走って前向きのほうが高いため、種類を混ぜた単一の値なら"
                      "1回の価値をいくら大きくしても差は縮まず、むしろ広がる" if d_rate >= 0 else
                      "1回あたりこの値まで大きくなって初めて差が消える（種類を混ぜた単一の値での目安）"))

out["breakeven"] = {s: breakeven(ent, s) for s in ("全切断", "シュートなし限定")}

# ------------------------------------------------------------ 3) 切断の内訳と、クロスとの関係
def cut_block(rs):
    cuts = [r for r in rs if r["cut_kind"]]
    return dict(
        n_group=len(rs), n_cuts=len(cuts),
        by_category=dict(collections.Counter(r["sp_category"] for r in cuts)),
        by_outcome=dict(collections.Counter(r["outcome3"] for r in cuts)),
        by_team=dict(collections.Counter(r["team"] for r in cuts)),
        last_ball_event=dict(collections.Counter(r["cut_detail"]["last_ball_event"]
                                                 for r in cuts)),
        last_own_event=dict(collections.Counter(r["cut_detail"]["last_own_event"]
                                                for r in cuts)),
        last_own_by_entrant=sum(r["cut_detail"]["last_own_by_entrant"] for r in cuts),
        entrant_first_action=dict(collections.Counter(r["entrant_first_action"] for r in cuts)),
        supply=dict(collections.Counter(r["what_choice"] for r in cuts)),
        entry_edge=dict(collections.Counter(str(r.get("entry_edge")) for r in cuts)),
        seconds_entry_to_last_ball_event=dist(
            [r["cut_detail"]["seconds_entry_to_last_ball_event"] for r in cuts]),
        seconds_last_ball_event_to_kick=dist(
            [r["cut_detail"]["seconds_last_ball_event_to_kick"] for r in cuts]),
        seconds_entry_to_setpiece_kick=dist(
            [r["cut_detail"]["seconds_entry_to_setpiece_kick"] for r in cuts]),
        realized=dict(shots=sum(r["sp_shots_realized"] for r in cuts),
                      xg=round(sum(r["sp_xg_realized"] for r in cuts), 3),
                      goals=sum(r["sp_goals_realized"] for r in cuts),
                      with_shot=sum(r["sp_shots_realized"] > 0 for r in cuts)),
        fk_locations=[dict(seq_id=r["seq_id"], team=r["team"], third=r["_unit"]["third"],
                           lane=r["_unit"]["lane"], kick_depth_m=r["_unit"]["kick_depth_m"],
                           kick_lx=r["_unit"]["kick_lx"],
                           kick_goal_dist_m=r["_unit"]["kick_goal_dist_m"],
                           direct_shot=r["_unit"]["direct_shot"])
                      for r in cuts if r["cut_kind"] == "FK"])

out["cut_breakdown"] = {SHORT[g]: cut_block(grp(ent, g)) for g in GROUPS}
out["cut_breakdown"]["全261局面"] = cut_block(ent)
# シュートなし切断だけの時間内訳（直前測定の「窓の中央値30秒超」の中身）
out["cut_breakdown_no_shot_only"] = {
    SHORT[g]: cut_block([r for r in grp(ent, g) if r["outcome3"] == "シュートなし"])
    for g in GROUPS}
out["cut_breakdown_no_shot_only"]["全261局面"] = cut_block(
    [r for r in ent if r["outcome3"] == "シュートなし"])

# クロスに逃げた局面との関係（直前測定: 走って前向きでない・シュートなし68局面中34局面）
def cross_relation(rs):
    sub = [r for r in rs if r["outcome3"] == "シュートなし"]
    cross = [r for r in sub if r["entrant_first_action"] == "クロス"]
    other = [r for r in sub if r["entrant_first_action"] != "クロス"]
    def blk(x):
        return dict(n=len(x), cuts=sum(bool(r["cut_kind"]) for r in x),
                    cut_rate=round(sum(bool(r["cut_kind"]) for r in x) / len(x), 4) if x else None,
                    sp_xg_realized=round(sum(r["sp_xg_realized"] for r in x), 3))
    return dict(no_shot=blk(sub), no_shot_cross_first=blk(cross),
                no_shot_other_first=blk(other),
                all=blk(rs),
                cross_first_all=blk([r for r in rs if r["entrant_first_action"] == "クロス"]),
                shot_first_all=blk([r for r in rs if r["entrant_first_action"] == "シュート"]),
                horizon_no_shot_median=round(st.median(r["horizon_s"] for r in sub), 2) if sub else None)

out["cross_relation"] = {SHORT[g]: cross_relation(grp(ent, g)) for g in GROUPS}
out["cross_relation"]["全261局面"] = cross_relation(ent)
# 切断率の分母を「シュートに至ったか」で分けた形（1対8がどこから来たか）
out["cut_rate_by_outcome"] = {
    SHORT[g]: {o: dict(n=len([r for r in grp(ent, g) if r["outcome3"] == o]),
                       cuts=sum(bool(r["cut_kind"]) for r in grp(ent, g)
                                if r["outcome3"] == o))
               for o in ("進入者本人が最初のシュート", "味方が最初のシュート", "シュートなし")}
    for g in GROUPS}

# ------------------------------------------------------------ 4) 頑健性
dates = sorted(set(r["date"] for r in ent))
def slim(rs, us):
    c, c2 = contrast(rs, us), contrast(rs, us, "シュートなし限定")
    if c is None:
        return dict(n_ff=len(grp(rs, FF)), n_fnf=len(grp(rs, FNF)))
    return dict(n_ff=c["ff"]["n"], n_fnf=c["fnf"]["n"], cuts_ff=c["ff"]["cuts"],
                cuts_fnf=c["fnf"]["cuts"], open_diff=c["diff_open_xg_per"],
                total_expected_diff=c["diff_total_expected_per"],
                total_realized_diff=c["diff_total_realized_per"],
                no_shot_only_expected_diff=c2["diff_total_expected_per"],
                no_shot_only_realized_diff=c2["diff_total_realized_per"],
                expectation=c["expectation"], expectation_denom=c["expectation_denom"])

out["robustness"] = dict(
    all=slim(ent, units),
    beleza_excluded=slim([r for r in ent if not r["beleza"]],
                         [u for u in units if not u["beleza"]]),
    leave_one_match_out={d: slim([r for r in ent if r["date"] != d],
                                 [u for u in units if u["date"] != d]) for d in dates},
    by_team_common_expectation={t: slim([r for r in ent if r["team"] == t], units)
                                for t in ("ノジマ", "相手")},
    one_phase_weight=dict(
        note="セットプレー区間でxG0.30のシュートが1本増減したときに動く量（分母は群の全局面）",
        ff_58=round(0.30 / 58, 4), fnf_83=round(0.30 / 83, 4),
        corner_expectation_one_shot=round(0.30 / max(1, sum(u["category"] == "コーナー"
                                                             for u in units)), 4)))
_lomo = out["robustness"]["leave_one_match_out"]
out["robustness"]["lomo_range"] = {
    k: [min(v[k] for v in _lomo.values()), max(v[k] for v in _lomo.values())]
    for k in ("open_diff", "total_expected_diff", "total_realized_diff",
              "no_shot_only_expected_diff", "no_shot_only_realized_diff")}

out["cut_records"] = [dict(
    seq_id=r["seq_id"], date=r["date"], opponent=r["opponent"], beleza=r["beleza"],
    team=r["team"], group=SHORT[r["group"]], outcome3=r["outcome3"],
    open_xg=r["xg"], open_shots=r["shots"], open_goals=r["goals"],
    entrant_pid=r["entrant_pid"], entrant_role=r.get("entrant_role"),
    supply=r["what_choice"], entrant_first_action=r["entrant_first_action"],
    cut_kind=r["cut_kind"], sp_category=r["sp_category"],
    sp_expected_xg=round(EXP[r["sp_category"]], 4),
    sp_realized_xg=r["sp_xg_realized"], sp_shots=r["sp_shots_realized"],
    sp_goals=r["sp_goals_realized"],
    setpiece={k: r["_unit"][k] for k in ("third", "lane", "kick_lx", "kick_depth_m",
                                         "kick_goal_dist_m", "minute", "event_kind",
                                         "direct_shot", "taker_pid", "duration_s",
                                         "nested_setpieces", "first_shot_s", "shot_list")},
    cut_detail=r["cut_detail"]) for r in ent if r["cut_kind"]]
out["setpiece_units"] = [{k: v for k, v in u.items() if k not in ("lo", "hi")} for u in units]

(BASE / "t20-setpiece-total-value-2026-12-11.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("JSON written")
for k in ("setpiece_value_all_matches", "breakeven", "cut_rate_by_outcome",
          "cross_relation", "robustness"):
    print(k, json.dumps(out[k], ensure_ascii=False, indent=1)[:6000])
print("4群", json.dumps(out["total_value"]["four_groups_all_cuts"], ensure_ascii=False, indent=1))
print("4群シュートなし限定",
      json.dumps(out["total_value"]["four_groups_no_shot_only"], ensure_ascii=False, indent=1))
print("内訳", json.dumps(out["cut_breakdown"], ensure_ascii=False, indent=1)[:7000])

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
NAVY, STEEL, GOLD = "#0B2535", "#8597B2", "#C49363"
fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2))
fig.suptitle("T-20 コーナー/FK込みの総価値（両チーム合算261局面・9試合）",
             fontsize=13.5, color=NAVY, weight="bold")
fg = out["total_value"]["four_groups_all_cuts"]
labs = [f"{SHORT[g]}\n{fg[SHORT[g]]['n']}局面・切断{fg[SHORT[g]]['cuts']}" for g in GROUPS]
x = np.arange(4)

ax = axes[0][0]
ax.bar(x, [fg[SHORT[g]]["open_xg_per"] for g in GROUPS], .58, color=NAVY,
       label="オープンプレーxG／局面")
ax.bar(x, [fg[SHORT[g]]["sp_expected_per"] for g in GROUPS], .58,
       bottom=[fg[SHORT[g]]["open_xg_per"] for g in GROUPS], color=GOLD,
       label="セットプレー分（期待値版・主指標）")
ax.scatter(x, [fg[SHORT[g]]["total_realized_per"] for g in GROUPS], s=90,
           marker="_", linewidths=3, color=STEEL, label="総価値（実測版・感度）", zorder=5)
for i, g in enumerate(GROUPS):
    ax.text(i, fg[SHORT[g]]["total_expected_per"] + .004,
            f"{fg[SHORT[g]]['total_expected_per']:.4f}", ha="center", fontsize=10, color=NAVY)
ax.set_xticks(x); ax.set_xticklabels(labs, fontsize=9.5)
ax.set_ylabel("xG／局面（分母は各群の全局面）")
ax.set_title("4群の総価値：切断の全数（シュートの後のコーナーを含む）", fontsize=10.5)
ax.legend(fontsize=8.5); ax.grid(axis="y", alpha=.25); ax.set_ylim(0, .155)

ax = axes[0][1]
main, sens = out["total_value"]["main_all_cuts"], out["total_value"]["sensitivity_no_shot_only"]
items = [("オープンプレーのみ", main["diff_open_xg_per"], main["ci90"]["diff_open_xg_per"], NAVY),
         (f"総価値・期待値版（主）\n切断{main['ff']['cuts']}/58 対 {main['fnf']['cuts']}/83",
          main["diff_total_expected_per"], main["ci90"]["diff_total_expected_per"], GOLD),
         ("総価値・実測版", main["diff_total_realized_per"],
          main["ci90"]["diff_total_realized_per"], STEEL),
         (f"シュートなし限定・期待値\n切断{sens['ff']['cuts_no_shot']}/58 対 {sens['fnf']['cuts_no_shot']}/83",
          sens["diff_total_expected_per"], sens["ci90"]["diff_total_expected_per"], GOLD),
         ("シュートなし限定・実測", sens["diff_total_realized_per"],
          sens["ci90"]["diff_total_realized_per"], STEEL)]
y = np.arange(len(items))[::-1]
for yi, (lab, v, ci, c) in zip(y, items):
    ax.barh(yi, v, .55, color=c)
    if ci:
        ax.plot(ci, [yi, yi], color=NAVY, lw=1.6)
        ax.plot([ci[0], ci[0]], [yi - .14, yi + .14], color=NAVY, lw=1.6)
        ax.plot([ci[1], ci[1]], [yi - .14, yi + .14], color=NAVY, lw=1.6)
    ax.text(v + .003, yi + .28, f"+{v:.4f}", fontsize=10, color=NAVY)
ax.axvline(0, color=NAVY, lw=1)
ax.set_yticks(y); ax.set_yticklabels([i[0] for i in items], fontsize=9)
ax.set_xlabel("走って前向き58局面 − 走って前向きでない83局面（xG／局面。線は90%区間）")
ax.set_title("差+0.0831はセットプレー分を足すとどうなるか", fontsize=10.5)
ax.grid(axis="x", alpha=.25)

ax = axes[1][0]
ax.bar(x, [100 * fg[SHORT[g]]["cuts_after_shot"] / fg[SHORT[g]]["n"] for g in GROUPS],
       .58, color=NAVY, label="シュートの後に切断")
ax.bar(x, [100 * fg[SHORT[g]]["cuts_no_shot"] / fg[SHORT[g]]["n"] for g in GROUPS], .58,
       bottom=[100 * fg[SHORT[g]]["cuts_after_shot"] / fg[SHORT[g]]["n"] for g in GROUPS],
       color=GOLD, label="シュートなしで切断（直前測定の1対8はここだけ）")
for i, g in enumerate(GROUPS):
    b = fg[SHORT[g]]
    ax.text(i, 100 * b["cuts"] / b["n"] + .8,
            f"{b['cuts']}/{b['n']}局面\n（後{b['cuts_after_shot']}＋なし{b['cuts_no_shot']}）",
            ha="center", fontsize=9, color=NAVY)
ax.set_xticks(x); ax.set_xticklabels([SHORT[g] for g in GROUPS], fontsize=9.5)
ax.set_ylabel("コーナー/FKで切断された割合（%・分母は各群の全局面）")
ax.set_title("切断の全数：シュートに至る群ほど、その後のコーナーが多い", fontsize=10.5)
ax.legend(fontsize=8.5); ax.grid(axis="y", alpha=.25); ax.set_ylim(0, 34)

ax = axes[1][1]
sv = out["setpiece_value_all_matches"]
cats = CATS
x3 = np.arange(len(cats))
for i, c in enumerate(cats):
    b = sv["by_category"][c]
    ax.bar(i, b["xg_per"], .55, color=[NAVY, GOLD, STEEL][i])
    ci = sv["ci90_xg_per"][c]
    if ci:
        ax.plot([i, i], ci, color=NAVY, lw=1.6)
        ax.plot([i - .12, i + .12], [ci[0], ci[0]], color=NAVY, lw=1.6)
        ax.plot([i - .12, i + .12], [ci[1], ci[1]], color=NAVY, lw=1.6)
    ax.text(i, b["xg_per"] + .008, f"{b['xg_per']:.4f}\n{b['n']}回・シュート{b['shots']}本・{b['goals']}得点",
            ha="center", fontsize=9.5, color=NAVY)
ax.set_xticks(x3)
ax.set_xticklabels(["コーナー", "ファイナルサードFK", "それ以外のFK\n（ミドル・自陣サード）"], fontsize=9.5)
ax.set_ylabel("1回あたりxG（区間の開始回数が分母。線は90%区間）")
ax.set_title("期待値の土台：同じ9試合・両チームのセットプレー全数\n"
             "（区間は相手の保持が現れるまで。こぼれの継続を含む）", fontsize=10)
ax.grid(axis="y", alpha=.25)
ax.set_ylim(0, 1.18 * max(sv["ci90_xg_per"][c][1] for c in cats))

fig.text(.01, .005, "定義: FORMAT.md第9節（速度4.5m/s超・向き45度以内、xGはシュート単位帰属、"
                    "セットプレー区間は除外区間と対になる形）。主指標は切断の全数×期待値版で、"
                    "シュートなし限定と実測版は感度。下流の記述であり、見返りは未解決。",
         fontsize=8.5, color=NAVY)
fig.tight_layout(rect=(0, .025, 1, .96))
fig.savefig(BASE / "t20-setpiece-total-value-2026-12-11.png", dpi=170)
print("PNG written")

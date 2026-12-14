#!/usr/bin/env python3
"""T-20 進入後の時間発展（両チーム合算261局面、2026-12-11。決定C維持＝検証集計のみ）。

前段まで（t20-hypothesis-e-pooled / -reasons-2026-12-11）:
  仮説E「走って前向きの進入は線・場所・供給・守備配置・時間を揃えても高価値、
  速さは向きが伴うときだけ価値」は支持寄りで確定。走って前向き58局面
  xG/局面0.1039・シュート到達48.3% 対 走って前向きでない83局面0.0208・18.1%。
  理由測定では守備者の向き・速度・スペースはほぼ説明にならず、距離と供給リードで
  生差の26%、残74%は体勢側。本脚本はその「体勢側」の中身を、進入の瞬間から
  最初のシュート／局面終了までの時間発展として測る。戦術設定の変更・試行の
  決定はしない（決定C）。介入の見返りは本測定でも出ない。

事前に分かっていた材料（盲検ではない旨の明記）:
  進入者本人が最初のシュートを打ったのが19/58局面 対 4/83局面、進入から
  シュートまでの中央値1.38秒 対 2.5秒（理由測定の下流記述）。本脚本の分解・
  境界（寄せ到達2.0m、時間帯1/2/4秒、観測時点0/0.5/1/1.5/2/3/4秒、終わり方の
  分類順序）は、時間発展の数字を見る前にここで固定した。2.0mは既存の
  「最寄り相手2m未満」帯と運び判定2.0mに合わせた。終わり方の分類だけは
  データで分けられる範囲の記述（探索的）として扱い、分類に使った生の特徴も
  JSONに残す。

データ・定義（FORMAT.md第9節・fmlens_metrics.py準拠、定義は不変）:
  t20-opponent-contrast-2026-12-11.py の extract_entries（セットプレー除外
  区間方式、弾道を除いたエリア到達、1局面の最初の進入、xGはシュート単位帰属
  のみ、クロスは蹴ったレーン別、ポケット＝ハーフスペースかつペナルティエリア内、
  運び＝進入瞬間に最寄り自軍2.0m以内）をそのまま再実行し、内部参照
  （進入フレームk・局面[a,ob]・供給完了フレーム）だけを明細に足す。
  既存JSONの585局面とseq_idで照合し、主要フィールド不一致があれば停止する。
  境界固定: 速度4.5m/s超・向き45度以内（FORMAT.md第9節9）。
  フレームは4Hz（displayTick 1 = 0.25秒）。守備者はGKを除くフィールド選手
  （理由測定と同じ。進入瞬間の entry_nearest_opp_m はGK込みなので数字は
  わずかに違う）。ゴール＝ゴール中央。

時間発展の定義:
  - 観測窓: 進入フレーム（ボールがエリアの線を越えた瞬間）から、最初の
    シュートのフレーム、または局面終了（保持局面の終わり。コーナー/FKで
    切れた局面は切断点）まで。シュート後のこぼれは追わない（複数シュートは
    261局面中1局面のみ。局面xGは最初のシュートの区分に付ける。最初の
    シュート自体のxGでも感度を出す）。
  - 結末3区分: 進入者本人が最初のシュート／味方が最初のシュート／
    シュートなし。時間帯は進入から1秒以内／1〜2秒／2〜4秒／4秒超。
  - 守備者の寄せ: 最寄り守備者（入れ替わり可）と当初の最寄り守備者本人への
    距離の推移。ただし「t秒時点でまだ続いている局面」だけの平均は、速く
    シュートに至った局面が抜ける選択の偏りを含む。そこで主指標は競合リスクの
    形にする: 寄せ到達（最寄り守備者が2.0m以内に入る）がシュート／局面終了
    より先に起きたか、その累積割合（0.5/1/2/4秒）、フリーでいられた時間
    （寄せ到達・シュート・終了のうち最初のものまで）。推移表には必ず
    その時点で残っている局面数を併記する。
  - 進入者の持続: 速度・向き（ゴール中央と45度以内か）・ゴールまでの距離・
    ボールとの距離の推移、本人が打った瞬間の体勢、進入後の本人の最初の
    ボールイベント（パス／クロス／シュート等）までの時間と種類、進入後の
    自軍パス本数。タッチ数そのものはイベントに無い（保持者表示 holderSlot は
    全フレームの約3割しか立たないため補助にのみ使う）。
  - シュートなし局面の終わり方（この順で1つに分ける。探索的）:
    (1) コーナー/FKで切断（セットプレー獲得） (2) 守備側クリア（種別24が
    局面終了4秒前〜2秒後） (3) ボールがピッチ外で終了 (4) エリア外へ
    戻って終了 (5) エリア内で保持交代・終了（奪取／こぼれ／GK処理の内訳は
    イベント種別から一意に分けられない） (6) 前後半の終了。
    種別24のcompletionTickは使わない（第9節2。蹴ったフレームだけ使う）。

過程分解（主対照58 対 83、xG/局面差）:
  結末区分ごとの寄与（区分の割合×区分内のxG/局面）の差が全体の差に一致する
  恒等式で分け、本人シュート分はさらに「至る割合の差」と「至ったときの
  大きさの差」に北川分解する。時間帯入りの5区分（本人2秒以内／本人2秒超／
  味方2秒以内／味方2秒超／なし）でも同じことをする。これは結果を含む
  下流の恒等式分解であり、因果の媒介分析ではない（時間を短くすれば価値が
  上がる、とは読めない）。
  区間は試合×チーム18組のクラスターブートストラップ90%区間（4000回、目安）。
  頑健性: ベレーザ戦2試合除外、1試合ずつ抜く範囲、チーム別、運び／
  パス・クロス別、受領時点を起点にしたシュートまでの時間。

出力: t20-post-entry-dynamics-2026-12-11.json ＋ 図PNG
再実行: python3 t20-post-entry-dynamics-2026-12-11.py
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
TIMES = [0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0]
CLOSE_M = 2.0

# ------------------------------------------------------------ 抽出の再実行（定義不変、内部参照のみ追加）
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


def dynamics(M, team, r):
    """進入から最初のシュート／局面終了までのフレーム系列と結末を足す。"""
    V = View(M, team)
    F = M.frames
    k, a, ob, halfL = r["_k"], r["_a"], r["_ob"], r["_halfL"]
    shots = [e for e in M.events if e["team"] == team and a <= e["_i"] <= ob
             and e["eventType"] in SHOT]
    s0 = shots[0] if shots else None
    end_k = s0["_i"] if s0 else ob
    dt0 = F[k]["dt"]
    halfW = None
    series, init_def_pid, ent_slot = [], None, None
    for j in range(k, end_k + 1):
        f = F[j]
        rf, plist = V.players_at(f["tick"])
        if rf is None:
            continue
        halfW = rf.get("halfW", halfW)
        ent = next((p for p in plist if p["pid"] == r["entrant_pid"]), None)
        if ent is None:
            continue
        ent_slot = ent["slot"]
        field = [p for p in plist if p["team"] == V.def_team and p["slot"] != V.gk_def]
        for p in field:
            p["_d"] = math.hypot(p["lx"] - ent["lx"], p["ay"] - ent["ay"])
        near = min(field, key=lambda p: p["_d"]) if field else None
        if init_def_pid is None and near is not None:
            init_def_pid = near["pid"]
        init = next((p for p in field if p["pid"] == init_def_pid), None)
        u = V.body_vector(rf["period"], ent["angle"])
        blx, bay = V.ball(f)
        series.append(dict(
            t=round((f["dt"] - dt0) / 4, 2),
            near_def_m=round(near["_d"], 2) if near else None,
            near_def_pid=near["pid"] if near else None,
            init_def_m=round(init["_d"], 2) if init else None,
            def_within2=sum(p["_d"] <= 2.0 for p in field),
            def_within4=sum(p["_d"] <= 4.0 for p in field),
            goal_side_n=sum(p["ay"] > ent["ay"] for p in field),
            speed_ms=ent["speed_ms"],
            facing_goal_deg=angle_between(u, (0 - ent["lx"], halfL - ent["ay"])),
            goal_dist_m=round(math.hypot(ent["lx"], halfL - ent["ay"]), 2),
            depth_m=round(halfL - ent["ay"], 2), lx=round(ent["lx"], 2),
            in_box=in_box(ent["lx"], ent["ay"], halfL),
            ball_dist_m=round(math.hypot(ent["lx"] - blx, ent["ay"] - bay), 2),
            ball_in_box=in_box(blx, bay, halfL),
            ball_depth_m=round(halfL - bay, 2), ball_lx=round(blx, 2),
            holder_is_entrant=(rf.get("holderSlot") == ent["slot"]),
            holder_any=rf.get("holderSlot") is not None))
    assert series, r["seq_id"]
    dur = round((F[end_k]["dt"] - dt0) / 4, 2)
    r["series"] = series
    r["horizon_s"] = dur
    r["halfW"] = halfW
    # 結末
    if s0 is None:
        r["outcome3"] = "シュートなし"
    elif s0["playerId"] == r["entrant_pid"]:
        r["outcome3"] = "進入者本人が最初のシュート"
    else:
        r["outcome3"] = "味方が最初のシュート"
    r["first_shot_xg"] = round(s0.get("_xg", 0.0), 4) if s0 else 0.0
    r["first_shot_type"] = s0["eventType"] if s0 else None
    r["seconds_to_first_shot"] = dur if s0 else None
    tb = None if not s0 else ("1秒以内" if dur <= 1 else "1〜2秒" if dur <= 2
                              else "2〜4秒" if dur <= 4 else "4秒超")
    r["shot_time_band"] = tb
    r["outcome5"] = ("シュートなし" if not s0 else
                     ("本人・2秒以内" if r["outcome3"].startswith("進入者") and dur <= 2 else
                      "本人・2秒超" if r["outcome3"].startswith("進入者") else
                      "味方・2秒以内" if dur <= 2 else "味方・2秒超"))
    # 寄せ到達（競合リスク）
    closed = next((s["t"] for s in series if s["near_def_m"] is not None
                   and s["near_def_m"] <= CLOSE_M), None)
    r["close_time_s"] = closed          # 窓の中で寄せ到達した時刻（無ければ None）
    r["closed_before_end"] = closed is not None and closed < dur
    r["free_time_s"] = round(min(x for x in (closed, dur) if x is not None), 2)
    r["near_def_entry_m"] = series[0]["near_def_m"]
    r["near_def_end_m"] = series[-1]["near_def_m"]
    r["near_def_min_m"] = min(s["near_def_m"] for s in series if s["near_def_m"] is not None)
    # 進入後のイベント
    ev_after = [e for e in M.events if k < e["_i"] <= end_k and e["eventType"] in BALL_EV]
    own_ev = [e for e in ev_after if e["team"] == team]
    ent_ev = [e for e in own_ev if e["playerId"] == r["entrant_pid"]]
    def ev_kind(e):
        return ("シュート" if e["eventType"] in SHOT else "クロス" if e["eventType"] in CROSS
                else "パス" if e["eventType"] in PASS else "種別24（クリア等）")
    r["entrant_first_action"] = ev_kind(ent_ev[0]) if ent_ev else "なし（窓の中で蹴っていない）"
    r["entrant_first_action_s"] = (round((F[ent_ev[0]["_i"]]["dt"] - dt0) / 4, 2)
                                   if ent_ev else None)
    r["own_passes_after_entry"] = sum(e["eventType"] in PASS for e in own_ev)
    r["own_crosses_after_entry"] = sum(e["eventType"] in CROSS for e in own_ev)
    r["entrant_passes_after_entry"] = sum(e["eventType"] in PASS + CROSS for e in ent_ev)
    # 味方シュートの直前供給者が進入者か
    r["entrant_supplied_shot"] = None
    if s0 and r["outcome3"] == "味方が最初のシュート":
        sup = [e for e in M.events if e["team"] == team and a <= e["_i"] < s0["_i"]
               and e["eventType"] in tuple(PASS) + tuple(CROSS)]
        r["entrant_supplied_shot"] = bool(sup and sup[-1]["playerId"] == r["entrant_pid"])
    # ボールが手前へエリアを出たか（戻した形）
    back = next((s["t"] for s in series[1:] if s["ball_depth_m"] > 16.5), None)
    r["ball_back_out_s"] = back
    r["holder_entrant_frames"] = sum(s["holder_is_entrant"] for s in series)
    r["series_frames"] = len(series)
    # 受領起点（感度）。運びは進入＝受領とみなす
    ck = r["_completion_k"] if r["_completion_k"] is not None else k
    r["seconds_entry_to_reception"] = round((F[ck]["dt"] - dt0) / 4, 2)
    r["seconds_reception_to_shot"] = (round((F[s0["_i"]]["dt"] - F[ck]["dt"]) / 4, 2)
                                      if s0 else None)
    # 終わり方の生の特徴（シュートなしのみ分類する）
    last = series[-1]
    clears = [e for e in M.events if e["team"] == V.def_team and e["eventType"] == 24
              and k <= e["_i"] <= min(ob + 8, len(F) - 1)]
    r["def_clear_in_window"] = [round((F[e["_i"]]["dt"] - F[ob]["dt"]) / 4, 2) for e in clears]
    r["end_ball_out"] = bool(last["ball_depth_m"] < 0 or
                             (halfW and abs(last["ball_lx"]) > halfW))
    r["end_ball_in_box"] = last["ball_in_box"]
    r["end_period"] = bool(ob + 1 >= len(F) or F[ob + 1]["per"] != F[ob]["per"])
    r["next_poss"] = F[ob + 1]["poss"] if ob + 1 < len(F) else None
    r["def_team"] = V.def_team
    if s0:
        r["ending"] = None
    elif r["cut_kind"]:
        r["ending"] = f"セットプレー獲得で切断（{r['cut_kind']}）"
    elif r["end_period"]:
        r["ending"] = "前後半の終了"
    elif any(-4.0 <= t <= 2.0 for t in r["def_clear_in_window"]):
        r["ending"] = "守備側クリア（種別24、終了4秒前〜2秒後）"
    elif r["end_ball_out"]:
        r["ending"] = "ボールがピッチ外で終了"
    elif not r["end_ball_in_box"]:
        r["ending"] = "エリア外へ戻って終了"
    else:
        r["ending"] = "エリア内で保持交代・終了（奪取／こぼれ／GK処理の内訳不明）"
    return r


rows = []
for m in B.collect_matches():
    M = Match(m)
    for lab, team in (("ノジマ", M.noj), ("相手", M.opp)):
        recs, _, _ = extract_entries(M, m, team, lab)
        for r in recs:
            r["team"] = lab
            if r.get("how_speed_x_facing"):
                dynamics(M, team, r)
            rows.append(r)
    print(m["date"], m["opponent"], len(rows), flush=True)

ent = [r for r in rows if r.get("how_speed_x_facing")]
_old = json.loads((BASE / "t20-opponent-contrast-2026-12-11.json").read_text(encoding="utf-8"))
_old_by = {r["seq_id"]: r for t in ("ノジマ", "相手") for r in _old["teams"][t]["records"]}
assert len(_base(rows)) == 585 and len(_base(ent)) == 261, (len(_base(rows)), len(_base(ent)))  # Q-132
_mm = collections.Counter()
for r in _base(rows):
    o = _old_by.get(r["seq_id"])
    if o is None:
        _mm["seq_idなし"] += 1; continue
    for f in ("how_speed_x_facing", "xg", "shots", "goals", "entry_edge", "what_choice",
              "entrant_pid", "entry_speed_ms", "entry_facing_goal_deg", "where_reception_region",
              "cut_kind", "seconds_entry_to_shot", "shooter_pid"):
        if r.get(f) != o.get(f):
            _mm[f] += 1
assert not _mm, dict(_mm)
print("REPRO OK 585局面・進入者261（ノジマ167+相手94）、既存明細と主要フィールド一致")

FF, FNF = "走って（4.5m/s超）・前向き", "走って（4.5m/s超）・前向きでない"
SF, SNF = "走らず（4.5m/s以下）・前向き", "走らず（4.5m/s以下）・前向きでない"
GROUPS = [FF, FNF, SF, SNF]
SHORT = {FF: "走って・前向き", FNF: "走って・前向きでない",
         SF: "走らず・前向き", SNF: "走らず・前向きでない"}
SELF, MATE, NONE = "進入者本人が最初のシュート", "味方が最初のシュート", "シュートなし"
for r in ent:
    r["group"] = r["how_speed_x_facing"]
    r["cluster"] = f'{r["date"]}-{r["team"]}'
    r["supply2"] = "運び" if r["what_choice"] == "運び" else "パス・クロス"
assert [sum(r["group"] == g for r in _base(ent)) for g in GROUPS] == [58, 83, 56, 64]  # Q-132
# 前段の主要数字の再現（既存9試合分で照合）
_chk = {g: [r for r in _base(ent) if r["group"] == g] for g in GROUPS}
assert round(st.mean(r["xg"] for r in _chk[FF]), 4) == 0.1039
assert round(st.mean(r["xg"] for r in _chk[FNF]), 4) == 0.0208
assert sum(r["outcome3"] == SELF for r in _chk[FF]) == 19
assert sum(r["outcome3"] == SELF for r in _chk[FNF]) == 4
print("REPRO OK 主対照 58局面0.1039 対 83局面0.0208、本人シュート19対4")


# ------------------------------------------------------------ 部品
def q(xs, p):
    xs = sorted(x for x in xs if x is not None)
    return round(float(np.percentile(xs, p)), 2) if xs else None

def dist(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return dict(n=0)
    return dict(n=len(xs), median=round(st.median(xs), 2), mean=round(st.mean(xs), 2),
                p25=q(xs, 25), p75=q(xs, 75), min=round(min(xs), 2), max=round(max(xs), 2))

def agg(rs):
    n = len(rs)
    if not n:
        return dict(n=0)
    return dict(n=n, xg=round(sum(r["xg"] for r in rs), 3),
                xg_per=round(st.mean(r["xg"] for r in rs), 4),
                first_shot_xg_per=round(st.mean(r["first_shot_xg"] for r in rs), 4),
                shot_phases=sum(r["shots"] > 0 for r in rs),
                shot_rate=round(sum(r["shots"] > 0 for r in rs) / n, 4),
                goals=sum(r["goals"] for r in rs))

def share(rs, pred):
    return dict(n=sum(1 for r in rs if pred(r)), denom=len(rs),
                rate=round(sum(1 for r in rs if pred(r)) / len(rs), 4) if rs else None)

def at_time(r, t):
    """t秒時点でまだ続いている局面の、その時点のフレーム（0.25秒以内）。"""
    if r["horizon_s"] < t:
        return None
    c = [s for s in r["series"] if abs(s["t"] - t) <= 0.13]
    return c[0] if c else None

clusters = sorted(set(r["cluster"] for r in ent))
idx_by_cluster = {c: [i for i, r in enumerate(ent) if r["cluster"] == c] for c in clusters}
rng = np.random.default_rng(SEED)
boot_sets = [[ent[i] for c in rng.choice(clusters, size=len(clusters), replace=True)
              for i in idx_by_cluster[c]] for _ in range(REPS)]

def boot_ci(fn, nd=4):
    vals = []
    for bs in boot_sets:
        v = fn(bs)
        if v is not None and not (isinstance(v, float) and math.isnan(v)):
            vals.append(v)
    if len(vals) < REPS * 0.5:
        return None
    return [round(float(np.percentile(vals, 5)), nd), round(float(np.percentile(vals, 95)), nd)]

def grp(rs, g):
    return [r for r in rs if r["group"] == g]

def diff_fn(stat):
    def f(rs):
        a, b = grp(rs, FF), grp(rs, FNF)
        if not a or not b:
            return None
        va, vb = stat(a), stat(b)
        return None if va is None or vb is None else va - vb
    return f

out = dict(
    title="T-20 進入後の時間発展（両チーム合算・進入者あり261局面）",
    definition=dict(
        source="t20-opponent-contrast-2026-12-11.py extract_entries 再実行（FORMAT.md第9節、"
               "セットプレー除外区間方式・弾道を除いたエリア到達・1局面の最初の進入・"
               "xGシュート単位帰属）。既存585局面とseq_id照合、不一致0",
        window="進入フレームから最初のシュート／局面終了（コーナー・FK切断点を含む）まで。4Hz",
        boundary="速度4.5m/s超・向き45度以内（固定）。寄せ到達＝最寄りフィールド守備者2.0m以内",
        prespecified="結末3区分・時間帯1/2/4秒・観測時点0/0.5/1/1.5/2/3/4秒・寄せ2.0m・"
                     "競合リスクの累積割合・恒等式分解は数字を見る前に固定。本人19/58対4/83と"
                     "シュートまで中央値1.38対2.5秒は前段で既知。終わり方の分類は探索的",
        interval="試合×チーム18組クラスターブートストラップ90%区間（4000回、目安）",
        caveat="結果を含む下流の記述と恒等式分解であり因果の媒介分析ではない。"
               "介入の見返りは未解決。t秒時点で残っている局面だけの推移は選択の偏りを含む"),
    population=dict(n=261, groups={SHORT[g]: agg(grp(ent, g)) for g in GROUPS},
                    multi_shot_phases=sum(r["shots"] > 1 for r in ent),
                    cut_kind=dict(collections.Counter(str(r["cut_kind"]) for r in ent)),
                    matches=9, clusters=len(clusters)))

# ------------------------------------------------------------ 1) 時間と結末
def outcome_block(rs):
    n = len(rs)
    blk = dict(overall=agg(rs), horizon_s=dist([r["horizon_s"] for r in rs]), outcomes={})
    for o in (SELF, MATE, NONE):
        sub = [r for r in rs if r["outcome3"] == o]
        blk["outcomes"][o] = dict(
            **agg(sub), share_of_group=round(len(sub) / n, 4) if n else None,
            contribution_xg_per=round(sum(r["xg"] for r in sub) / n, 4) if n else None,
            horizon_s=dist([r["horizon_s"] for r in sub]),
            time_bands={b: sum(r["shot_time_band"] == b for r in sub)
                        for b in ("1秒以内", "1〜2秒", "2〜4秒", "4秒超")} if o != NONE else None,
            first_shot_depth_m=dist([r.get("first_shot_depth_m") for r in sub]),
            first_shot_abs_lx=dist([abs(r["first_shot_lx"]) for r in sub
                                    if r.get("first_shot_lx") is not None]))
    blk["outcome5"] = {o: dict(**agg([r for r in rs if r["outcome5"] == o]),
                               share=round(sum(r["outcome5"] == o for r in rs) / n, 4),
                               contribution=round(sum(r["xg"] for r in rs
                                                      if r["outcome5"] == o) / n, 4))
                       for o in ("本人・2秒以内", "本人・2秒超", "味方・2秒以内",
                                 "味方・2秒超", "シュートなし")}
    # 累積: t秒までにシュート（本人／味方）・シュートなしで終了・継続中
    blk["cumulative"] = {}
    for t in (0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 10.0):
        blk["cumulative"][f"{t}秒"] = dict(
            self_shot=sum(r["outcome3"] == SELF and r["horizon_s"] <= t for r in rs),
            mate_shot=sum(r["outcome3"] == MATE and r["horizon_s"] <= t for r in rs),
            ended_no_shot=sum(r["outcome3"] == NONE and r["horizon_s"] <= t for r in rs),
            still_going=sum(r["horizon_s"] > t for r in rs), denom=n)
    blk["reception"] = dict(
        entry_to_reception_s=dist([r["seconds_entry_to_reception"] for r in rs]),
        reception_to_shot_s=dist([r["seconds_reception_to_shot"] for r in rs]),
        reception_to_self_shot_s=dist([r["seconds_reception_to_shot"] for r in rs
                                       if r["outcome3"] == SELF]))
    blk["entrant_supplied_mate_shot"] = share(
        [r for r in rs if r["outcome3"] == MATE], lambda r: r["entrant_supplied_shot"])
    return blk

out["time_and_outcome"] = {SHORT[g]: outcome_block(grp(ent, g)) for g in GROUPS}
out["time_and_outcome"]["全261局面"] = outcome_block(ent)

# シュート局面の時間帯と価値（合算・群別）
out["shot_value_by_time"] = {}
for lab, rs in [("全261局面", ent)] + [(SHORT[g], grp(ent, g)) for g in GROUPS]:
    out["shot_value_by_time"][lab] = {
        b: agg([r for r in rs if r["shot_time_band"] == b])
        for b in ("1秒以内", "1〜2秒", "2〜4秒", "4秒超")}

# ------------------------------------------------------------ 2) 守備者の寄せ（競合リスク＋推移）
def closing_block(rs):
    n = len(rs)
    blk = dict(
        n=n,
        near_def_entry_m=dist([r["near_def_entry_m"] for r in rs]),
        already_within2_at_entry=share(rs, lambda r: (r["near_def_entry_m"] or 99) <= 2.0),
        closed_before_shot_or_end=share(rs, lambda r: r["closed_before_end"]),
        never_closed=share(rs, lambda r: r["close_time_s"] is None),
        free_time_s=dist([r["free_time_s"] for r in rs]),
        close_time_s_among_closed=dist([r["close_time_s"] for r in rs
                                        if r["close_time_s"] is not None]),
        near_def_min_m=dist([r["near_def_min_m"] for r in rs]),
        near_def_at_end_m=dist([r["near_def_end_m"] for r in rs]),
        cumulative_closed={f"{t}秒": dict(
            closed=sum(r["close_time_s"] is not None and r["close_time_s"] <= t for r in rs),
            shot_before_close=sum(r["outcome3"] != NONE and r["horizon_s"] <= t
                                  and (r["close_time_s"] is None
                                       or r["close_time_s"] >= r["horizon_s"]) for r in rs),
            ended_before_close=sum(r["outcome3"] == NONE and r["horizon_s"] <= t
                                   and (r["close_time_s"] is None
                                        or r["close_time_s"] >= r["horizon_s"]) for r in rs),
            denom=n) for t in (0.5, 1.0, 2.0, 4.0)},
        by_outcome={o: dict(
            n=len([r for r in rs if r["outcome3"] == o]),
            closed_before_end=share([r for r in rs if r["outcome3"] == o],
                                    lambda r: r["closed_before_end"]),
            free_time_s=dist([r["free_time_s"] for r in rs if r["outcome3"] == o]),
            near_def_at_end_m=dist([r["near_def_end_m"] for r in rs if r["outcome3"] == o]),
            def_within2_at_end=dist([r["series"][-1]["def_within2"] for r in rs
                                     if r["outcome3"] == o]))
            for o in (SELF, MATE, NONE)})
    # 寄せ速度: 1秒時点まで続いた局面の (進入時距離-1秒時距離)/1秒 と、当初守備者版
    for t in (0.5, 1.0, 2.0):
        pairs = [(r["series"][0], at_time(r, t)) for r in rs]
        pairs = [(x, y) for x, y in pairs if y is not None]
        blk[f"closing_speed_{t}s"] = dict(
            n_alive=len(pairs),
            nearest_m_per_s=dist([(x["near_def_m"] - y["near_def_m"]) / t for x, y in pairs
                                  if x["near_def_m"] is not None and y["near_def_m"] is not None]),
            initial_defender_m_per_s=dist([(x["init_def_m"] - y["init_def_m"]) / t
                                           for x, y in pairs if x["init_def_m"] is not None
                                           and y["init_def_m"] is not None]))
    return blk

out["defender_closing"] = {SHORT[g]: closing_block(grp(ent, g)) for g in GROUPS}

# 推移表（残っている局面のみ。分母併記が必須）
def trajectory(rs):
    tab = {}
    for t in TIMES:
        fr = [(r, at_time(r, t)) for r in rs]
        fr = [(r, s) for r, s in fr if s is not None]
        if not fr:
            tab[f"{t}秒"] = dict(n_alive=0)
            continue
        ss = [s for _, s in fr]
        tab[f"{t}秒"] = dict(
            n_alive=len(fr), denom=len(rs),
            near_def_m=dist([s["near_def_m"] for s in ss]),
            init_def_m=dist([s["init_def_m"] for s in ss]),
            def_within2_mean=round(st.mean(s["def_within2"] for s in ss), 2),
            def_within4_mean=round(st.mean(s["def_within4"] for s in ss), 2),
            goal_side_n_mean=round(st.mean(s["goal_side_n"] for s in ss), 2),
            speed_ms=dist([s["speed_ms"] for s in ss]),
            speed_change_ms=dist([s["speed_ms"] - r["series"][0]["speed_ms"] for r, s in fr
                                  if s["speed_ms"] is not None
                                  and r["series"][0]["speed_ms"] is not None]),
            still_fast=share(ss, lambda s: (s["speed_ms"] or 0) > 4.5),
            facing_goal_deg=dist([s["facing_goal_deg"] for s in ss]),
            facing_within45=share(ss, lambda s: (s["facing_goal_deg"]
                                                 if s["facing_goal_deg"] is not None else 999) <= 45),
            fast_and_facing=share(ss, lambda s: (s["speed_ms"] or 0) > 4.5 and
                                  (s["facing_goal_deg"] if s["facing_goal_deg"] is not None
                                   else 999) <= 45),
            goal_dist_m=dist([s["goal_dist_m"] for s in ss]),
            goal_approach_m=dist([r["series"][0]["goal_dist_m"] - s["goal_dist_m"]
                                  for r, s in fr]),
            ball_dist_m=dist([s["ball_dist_m"] for s in ss]),
            ball_within2=share(ss, lambda s: s["ball_dist_m"] <= 2.0),
            entrant_in_box=share(ss, lambda s: s["in_box"]),
            ball_in_box=share(ss, lambda s: s["ball_in_box"]))
    return tab

out["trajectories_alive_only"] = {SHORT[g]: trajectory(grp(ent, g)) for g in GROUPS}

# ------------------------------------------------------------ 3) 進入者の持続・ボールとの関係
def entrant_block(rs):
    self_rs = [r for r in rs if r["outcome3"] == SELF]
    return dict(
        n=len(rs),
        first_action=dict(collections.Counter(r["entrant_first_action"] for r in rs)),
        first_action_s=dist([r["entrant_first_action_s"] for r in rs]),
        first_action_by_outcome={o: dict(collections.Counter(
            r["entrant_first_action"] for r in rs if r["outcome3"] == o))
            for o in (SELF, MATE, NONE)},
        own_passes_after_entry=dist([r["own_passes_after_entry"] for r in rs]),
        own_crosses_after_entry=dist([r["own_crosses_after_entry"] for r in rs]),
        entrant_passes_after_entry=dist([r["entrant_passes_after_entry"] for r in rs]),
        ball_back_out=share(rs, lambda r: r["ball_back_out_s"] is not None),
        ball_back_out_s=dist([r["ball_back_out_s"] for r in rs]),
        holder_entrant_any=share(rs, lambda r: r["holder_entrant_frames"] > 0),
        at_self_shot=dict(
            n=len(self_rs),
            speed_entry=dist([r["series"][0]["speed_ms"] for r in self_rs]),
            speed_shot=dist([r["series"][-1]["speed_ms"] for r in self_rs]),
            speed_change=dist([r["series"][-1]["speed_ms"] - r["series"][0]["speed_ms"]
                               for r in self_rs if r["series"][-1]["speed_ms"] is not None
                               and r["series"][0]["speed_ms"] is not None]),
            facing_shot_deg=dist([r["series"][-1]["facing_goal_deg"] for r in self_rs]),
            facing_within45_at_shot=share(self_rs, lambda r: (
                r["series"][-1]["facing_goal_deg"]
                if r["series"][-1]["facing_goal_deg"] is not None else 999) <= 45),
            near_def_shot_m=dist([r["near_def_end_m"] for r in self_rs]),
            goal_dist_entry_m=dist([r["series"][0]["goal_dist_m"] for r in self_rs]),
            goal_dist_shot_m=dist([r["series"][-1]["goal_dist_m"] for r in self_rs]),
            seconds=dist([r["horizon_s"] for r in self_rs])),
        speed_at_end=dist([r["series"][-1]["speed_ms"] for r in rs]),
        facing_at_end_within45=share(rs, lambda r: (
            r["series"][-1]["facing_goal_deg"]
            if r["series"][-1]["facing_goal_deg"] is not None else 999) <= 45))

out["entrant_persistence"] = {SHORT[g]: entrant_block(grp(ent, g)) for g in GROUPS}

# ------------------------------------------------------------ 4) シュートなしの終わり方
ENDINGS = ["セットプレー獲得で切断（コーナー）", "セットプレー獲得で切断（FK）",
           "守備側クリア（種別24、終了4秒前〜2秒後）", "ボールがピッチ外で終了",
           "エリア外へ戻って終了",
           "エリア内で保持交代・終了（奪取／こぼれ／GK処理の内訳不明）", "前後半の終了"]
def ending_block(rs):
    sub = [r for r in rs if r["outcome3"] == NONE]
    return dict(
        n_no_shot=len(sub), denom_group=len(rs),
        endings={e: dict(n=sum(r["ending"] == e for r in sub),
                         share_of_no_shot=round(sum(r["ending"] == e for r in sub) / len(sub), 4)
                         if sub else None,
                         share_of_group=round(sum(r["ending"] == e for r in sub) / len(rs), 4),
                         horizon_s=dist([r["horizon_s"] for r in sub if r["ending"] == e]),
                         near_def_end_m=dist([r["near_def_end_m"] for r in sub
                                              if r["ending"] == e]))
                 for e in ENDINGS},
        raw_features=dict(
            def_clear_any_in_window=share(sub, lambda r: bool(r["def_clear_in_window"])),
            end_ball_out=share(sub, lambda r: r["end_ball_out"]),
            end_ball_in_box=share(sub, lambda r: r["end_ball_in_box"]),
            ball_back_out_ever=share(sub, lambda r: r["ball_back_out_s"] is not None),
            entrant_never_kicked=share(sub, lambda r: r["entrant_first_action_s"] is None),
            next_poss_is_defence=share(sub, lambda r: r["next_poss"] == r["def_team"])))

out["no_shot_endings"] = {SHORT[g]: ending_block(grp(ent, g)) for g in GROUPS}
out["no_shot_endings"]["全261局面"] = ending_block(ent)

# ------------------------------------------------------------ 5) 過程分解（恒等式）
def decompose(rs, cats, key, val="xg"):
    a, b = grp(rs, FF), grp(rs, FNF)
    if not a or not b:
        return None
    total = st.mean(r[val] for r in a) - st.mean(r[val] for r in b)
    parts = {}
    for c in cats:
        sa = [r for r in a if r[key] == c]; sb = [r for r in b if r[key] == c]
        pa, pb = len(sa) / len(a), len(sb) / len(b)
        va = st.mean(r[val] for r in sa) if sa else 0.0
        vb = st.mean(r[val] for r in sb) if sb else 0.0
        parts[c] = dict(
            n_ff=len(sa), n_fnf=len(sb), rate_ff=round(pa, 4), rate_fnf=round(pb, 4),
            value_ff=round(va, 4), value_fnf=round(vb, 4),
            contribution_ff=round(pa * va, 4), contribution_fnf=round(pb * vb, 4),
            contribution_diff=round(pa * va - pb * vb, 4),
            share_of_total_diff=round((pa * va - pb * vb) / total, 4) if total else None,
            # 北川分解: 割合の差 × 価値の平均 ＋ 割合の平均 × 価値の差
            rate_part=round((pa - pb) * (va + vb) / 2, 4),
            value_part=round((pa + pb) / 2 * (va - vb), 4))
    return dict(n_ff=len(a), n_fnf=len(b), total_diff=round(total, 4),
                xg_per_ff=round(st.mean(r[val] for r in a), 4),
                xg_per_fnf=round(st.mean(r[val] for r in b), 4), parts=parts,
                check_sum=round(sum(p["contribution_diff"] for p in parts.values()), 4))

out["decomposition"] = dict(
    outcome3=decompose(ent, [SELF, MATE, NONE], "outcome3"),
    outcome5_time=decompose(ent, ["本人・2秒以内", "本人・2秒超", "味方・2秒以内",
                                  "味方・2秒超", "シュートなし"], "outcome5"),
    outcome3_first_shot_xg=decompose(ent, [SELF, MATE, NONE], "outcome3",
                                     val="first_shot_xg"),
    note="恒等式分解。区分は結果そのものを含むので、因果の媒介割合ではない。"
         "「本人シュートに至る割合を指示で上げれば同じだけ増える」とは読めない")

# 主要な差と区間
KEY_STATS = {
    "xG/局面": lambda rs: st.mean(r["xg"] for r in rs),
    "シュート到達率": lambda rs: st.mean(r["shots"] > 0 for r in rs),
    "本人シュート率": lambda rs: st.mean(r["outcome3"] == SELF for r in rs),
    "味方シュート率": lambda rs: st.mean(r["outcome3"] == MATE for r in rs),
    "本人・2秒以内シュート率": lambda rs: st.mean(r["outcome5"] == "本人・2秒以内" for r in rs),
    "本人シュート分の寄与（xG/局面）": lambda rs: sum(r["xg"] for r in rs
                                                      if r["outcome3"] == SELF) / len(rs),
    "味方シュート分の寄与（xG/局面）": lambda rs: sum(r["xg"] for r in rs
                                                      if r["outcome3"] == MATE) / len(rs),
    "窓の長さ 中央値秒": lambda rs: st.median(r["horizon_s"] for r in rs),
    "フリーでいられた時間 中央値秒": lambda rs: st.median(r["free_time_s"] for r in rs),
    "1秒までに寄せ到達した割合": lambda rs: st.mean(
        r["close_time_s"] is not None and r["close_time_s"] <= 1.0 for r in rs),
    "2秒までに寄せ到達した割合": lambda rs: st.mean(
        r["close_time_s"] is not None and r["close_time_s"] <= 2.0 for r in rs),
    "寄せ到達前に終わった割合（シュート/終了）": lambda rs: st.mean(
        not r["closed_before_end"] for r in rs),
    "ボールが手前へエリアを出た割合": lambda rs: st.mean(
        r["ball_back_out_s"] is not None for r in rs),
    "進入後の自軍パス本数 平均": lambda rs: st.mean(r["own_passes_after_entry"] for r in rs),
    "コーナー/FK切断で終わった割合（全局面）": lambda rs: st.mean(
        bool(r["ending"]) and r["ending"].startswith("セットプレー") for r in rs),
}
out["key_diffs_ff_minus_fnf"] = {}
for lab, stat in KEY_STATS.items():
    f = diff_fn(stat)
    out["key_diffs_ff_minus_fnf"][lab] = dict(
        ff=round(stat(grp(ent, FF)), 4), fnf=round(stat(grp(ent, FNF)), 4),
        diff=round(f(ent), 4), ci90_cluster=boot_ci(f), n_ff=58, n_fnf=83)
    print(lab, out["key_diffs_ff_minus_fnf"][lab], flush=True)

# ------------------------------------------------------------ 頑健性
def slim(rs):
    a, b = grp(rs, FF), grp(rs, FNF)
    if not a or not b:
        return dict(n_ff=len(a), n_fnf=len(b))
    d = decompose(rs, [SELF, MATE, NONE], "outcome3")
    return dict(n_ff=len(a), n_fnf=len(b), xg_diff=d["total_diff"],
                xg_ff=d["xg_per_ff"], xg_fnf=d["xg_per_fnf"],
                self_rate_ff=round(st.mean(r["outcome3"] == SELF for r in a), 4),
                self_rate_fnf=round(st.mean(r["outcome3"] == SELF for r in b), 4),
                mate_rate_ff=round(st.mean(r["outcome3"] == MATE for r in a), 4),
                mate_rate_fnf=round(st.mean(r["outcome3"] == MATE for r in b), 4),
                self_contribution_diff=d["parts"][SELF]["contribution_diff"],
                self_share_of_diff=d["parts"][SELF]["share_of_total_diff"],
                median_horizon_ff=round(st.median(r["horizon_s"] for r in a), 2),
                median_horizon_fnf=round(st.median(r["horizon_s"] for r in b), 2),
                closed_by_1s_ff=round(st.mean(r["close_time_s"] is not None
                                              and r["close_time_s"] <= 1.0 for r in a), 4),
                closed_by_1s_fnf=round(st.mean(r["close_time_s"] is not None
                                               and r["close_time_s"] <= 1.0 for r in b), 4))

dates = sorted(set(r["date"] for r in ent))
out["robustness"] = dict(
    all=slim(ent),
    beleza_excluded=slim([r for r in ent if not r["beleza"]]),
    leave_one_match_out={d: slim([r for r in ent if r["date"] != d]) for d in dates},
    by_team={t: slim([r for r in ent if r["team"] == t]) for t in ("ノジマ", "相手")},
    by_supply={s: slim([r for r in ent if r["supply2"] == s])
               for s in ("運び", "パス・クロス")},
    by_supply_detail={s: slim([r for r in ent if r["what_choice"] == s])
                      for s in ("運び", "パス", "クロス")})
_lomo = out["robustness"]["leave_one_match_out"]
out["robustness"]["lomo_range"] = {
    k: [min(v[k] for v in _lomo.values()), max(v[k] for v in _lomo.values())]
    for k in ("xg_diff", "self_rate_ff", "self_rate_fnf", "self_share_of_diff",
              "self_contribution_diff")}

# 遅い群との対照（速さ×向きの4群を同じ物差しで）
out["four_group_summary"] = {SHORT[g]: dict(
    **agg(grp(ent, g)),
    self_rate=share(grp(ent, g), lambda r: r["outcome3"] == SELF),
    mate_rate=share(grp(ent, g), lambda r: r["outcome3"] == MATE),
    horizon_median_s=round(st.median(r["horizon_s"] for r in grp(ent, g)), 2),
    free_median_s=round(st.median(r["free_time_s"] for r in grp(ent, g)), 2),
    closed_by_1s=share(grp(ent, g), lambda r: r["close_time_s"] is not None
                       and r["close_time_s"] <= 1.0),
    self_value=agg([r for r in grp(ent, g) if r["outcome3"] == SELF]),
    mate_value=agg([r for r in grp(ent, g) if r["outcome3"] == MATE])) for g in GROUPS}

# 事後の感度（長い尾を見てから足した。主結果ではない）:
# 窓の最大は41.5秒で、コーナー切断の中央値は30秒超＝進入後の再保持・二次攻撃を
# 含む。進入から6秒／10秒で打ち切っても分解が変わらないかだけを見る。
out["posthoc_capped_window"] = {}
for cap in (6.0, 10.0):
    for r in ent:
        r[f"_out{cap}"] = r["outcome3"] if r["horizon_s"] <= cap else NONE
        r[f"_xg{cap}"] = r["xg"] if (r["outcome3"] != NONE and r["horizon_s"] <= cap) else 0.0
    out["posthoc_capped_window"][f"{cap}秒で打ち切り"] = decompose(
        ent, [SELF, MATE, NONE], f"_out{cap}", val=f"_xg{cap}")
EXPLORATORY = {
    "進入者の最初の行動がクロスの割合": lambda rs: st.mean(
        r["entrant_first_action"] == "クロス" for r in rs),
    "2秒までに寄せ到達より先にシュートした割合": lambda rs: st.mean(
        r["outcome3"] != NONE and r["horizon_s"] <= 2.0
        and (r["close_time_s"] is None or r["close_time_s"] >= r["horizon_s"]) for r in rs),
    "1秒時点までのゴール接近 中央値m（継続中のみ）": lambda rs: (
        st.median([r["series"][0]["goal_dist_m"] - at_time(r, 1.0)["goal_dist_m"]
                   for r in rs if at_time(r, 1.0)]) if any(at_time(r, 1.0) for r in rs) else None),
    "最初の1秒の寄せ速度 中央値m/s（継続中のみ）": lambda rs: (
        st.median([r["series"][0]["near_def_m"] - at_time(r, 1.0)["near_def_m"]
                   for r in rs if at_time(r, 1.0)
                   and at_time(r, 1.0)["near_def_m"] is not None])
        if any(at_time(r, 1.0) for r in rs) else None),
}
out["posthoc_exploratory_diffs"] = {}
for lab, stat in EXPLORATORY.items():
    f = diff_fn(stat)
    out["posthoc_exploratory_diffs"][lab] = dict(
        ff=round(stat(grp(ent, FF)), 4), fnf=round(stat(grp(ent, FNF)), 4),
        diff=round(f(ent), 4), ci90_cluster=boot_ci(f), n_ff=58, n_fnf=83)
    print("事後", lab, out["posthoc_exploratory_diffs"][lab], flush=True)

# 明細（系列は圧縮して残す）
out["records"] = [dict(
    {k: r.get(k) for k in ("seq_id", "date", "opponent", "beleza", "team", "group",
                           "what_choice", "entry_edge", "cut_kind", "xg", "shots", "goals",
                           "entrant_pid", "entry_speed_ms", "entry_facing_goal_deg",
                           "horizon_s", "outcome3", "outcome5", "shot_time_band",
                           "first_shot_xg", "close_time_s", "closed_before_end",
                           "free_time_s", "near_def_entry_m", "near_def_end_m",
                           "near_def_min_m", "entrant_first_action",
                           "entrant_first_action_s", "own_passes_after_entry",
                           "own_crosses_after_entry", "entrant_passes_after_entry",
                           "entrant_supplied_shot", "ball_back_out_s", "ending",
                           "seconds_entry_to_reception", "seconds_reception_to_shot",
                           "def_clear_in_window", "end_ball_out", "end_ball_in_box")},
    series=[[s["t"], s["near_def_m"], s["init_def_m"], s["speed_ms"],
             s["facing_goal_deg"], s["goal_dist_m"], s["ball_dist_m"],
             s["def_within2"], s["goal_side_n"]] for s in r["series"]])
    for r in ent]
out["series_columns"] = ["t秒", "最寄り守備者m", "当初の最寄り守備者m", "進入者速度m/s",
                         "向きとゴール中央の角度", "ゴール中央までm", "ボールまでm",
                         "2m以内の守備者数", "ゴール側の守備者数"]

(BASE / "t20-post-entry-dynamics-2026-12-11.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("JSON written")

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
NAVY, RED, GRAY, TEAL, GOLD = "#1B3556", "#C0392B", "#7A8794", "#1E7A6B", "#C08A00"
COL = {FF: RED, FNF: NAVY, SF: TEAL, SNF: GRAY}
fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2))
fig.suptitle("T-20 進入後の時間発展（両チーム合算261局面。進入＝ボールがエリアの線を越えた瞬間）",
             fontsize=13, color=NAVY, weight="bold")

ax = axes[0][0]   # 累積シュート到達
ts = [i / 4 for i in range(0, 41)]
for g in GROUPS:
    rs = grp(ent, g)
    ax.plot(ts, [100 * sum(r["outcome3"] == SELF and r["horizon_s"] <= t for r in rs) / len(rs)
                 for t in ts], color=COL[g], lw=2.4 if g in (FF, FNF) else 1.4,
            label=f"{SHORT[g]}（{len(rs)}局面）本人")
    ax.plot(ts, [100 * sum(r["outcome3"] != NONE and r["horizon_s"] <= t for r in rs) / len(rs)
                 for t in ts], color=COL[g], lw=1.2, ls="--")
ax.set_xlabel("進入からの秒数"); ax.set_ylabel("累積割合（%・分母は各群の全局面）")
ax.set_title("実線＝進入者本人のシュート、破線＝味方込みのシュート", fontsize=10.5)
ax.legend(fontsize=8.5, loc="lower right"); ax.grid(alpha=.25)

ax = axes[0][1]   # 寄せの累積（競合リスク）
for g in GROUPS:
    rs = grp(ent, g)
    ax.plot(ts, [100 * sum(r["close_time_s"] is not None and r["close_time_s"] <= t
                           for r in rs) / len(rs) for t in ts],
            color=COL[g], lw=2.4 if g in (FF, FNF) else 1.4,
            label=f"{SHORT[g]}（{len(rs)}局面）")
ax.set_xlabel("進入からの秒数"); ax.set_ylabel("寄せ到達（最寄り守備者2.0m以内）の累積%")
ax.set_title("守備者の寄せ：シュート／局面終了より先に2.0mへ入った割合\n"
             "（分母は各群の全局面。先にシュートした局面は寄せに数えない）", fontsize=10)
ax.legend(fontsize=8.5, loc="lower right"); ax.grid(alpha=.25)

ax = axes[1][0]   # 恒等式分解
d5 = out["decomposition"]["outcome5_time"]["parts"]
cats = ["本人・2秒以内", "本人・2秒超", "味方・2秒以内", "味方・2秒超"]
x = np.arange(len(cats))
ax.bar(x - .2, [d5[c]["contribution_ff"] for c in cats], .4, color=RED,
       label="走って・前向き 58局面（xG/局面0.1039）")
ax.bar(x + .2, [d5[c]["contribution_fnf"] for c in cats], .4, color=NAVY,
       label="走って・前向きでない 83局面（0.0208）")
for i, c in enumerate(cats):
    ax.text(i - .2, d5[c]["contribution_ff"] + .002,
            f'{d5[c]["n_ff"]}局面', ha="center", fontsize=8.5, color=RED)
    ax.text(i + .2, d5[c]["contribution_fnf"] + .002,
            f'{d5[c]["n_fnf"]}局面', ha="center", fontsize=8.5, color=NAVY)
ax.set_xticks(x); ax.set_xticklabels(cats, fontsize=9.5)
ax.set_ylabel("xG/局面への寄与（割合×区分内の価値）")
ax.set_title("過程分解：差+0.0831のうち、どこで生まれているか（恒等式。因果ではない）",
             fontsize=10.5)
ax.legend(fontsize=8.5); ax.grid(axis="y", alpha=.25)

ax = axes[1][1]   # シュートなしの終わり方
labs = ["コーナー/FK\n獲得で切断", "守備側\nクリア", "ピッチ外", "エリア外へ\n戻って終了",
        "エリア内で\n保持交代等"]
def end_counts(g):
    e = out["no_shot_endings"][SHORT[g]]["endings"]
    return [e["セットプレー獲得で切断（コーナー）"]["n"] + e["セットプレー獲得で切断（FK）"]["n"],
            e["守備側クリア（種別24、終了4秒前〜2秒後）"]["n"], e["ボールがピッチ外で終了"]["n"],
            e["エリア外へ戻って終了"]["n"],
            e["エリア内で保持交代・終了（奪取／こぼれ／GK処理の内訳不明）"]["n"]
            + e["前後半の終了"]["n"]]
x = np.arange(len(labs))
for off, g in ((-.2, FF), (.2, FNF)):
    rs = grp(ent, g); cs = end_counts(g)
    ax.bar(x + off, [100 * c / len(rs) for c in cs], .4, color=COL[g],
           label=f"{SHORT[g]}（分母{len(rs)}局面、シュートなし"
                 f"{out['no_shot_endings'][SHORT[g]]['n_no_shot']}）")
    for i, c in enumerate(cs):
        ax.text(i + off, 100 * c / len(rs) + .7, str(c), ha="center", fontsize=9, color=COL[g])
ax.set_xticks(x); ax.set_xticklabels(labs, fontsize=9)
ax.set_ylabel("群の全局面に対する%（数字は局面数）")
ax.set_title("シュートに至らなかった局面の終わり方（探索的な分類）", fontsize=10.5)
ax.legend(fontsize=8.5); ax.grid(axis="y", alpha=.25)

fig.text(.01, .005, "定義: FORMAT.md第9節（速度4.5m/s超・向き45度以内、セットプレー除外区間方式、"
                    "xGはシュート単位帰属）。窓は進入から最初のシュート／局面終了まで。"
                    "下流の記述であり、指示で増やしたときの見返りは未解決。",
         fontsize=8.5, color="#44586B")
fig.tight_layout(rect=(0, .025, 1, .96))
fig.savefig(BASE / "t20-post-entry-dynamics-2026-12-11.png", dpi=170)
print("PNG written")
print(json.dumps(out["decomposition"], ensure_ascii=False, indent=1))
print(json.dumps(out["robustness"], ensure_ascii=False, indent=1)[:4000])

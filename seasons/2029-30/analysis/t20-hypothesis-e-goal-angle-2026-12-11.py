#!/usr/bin/env python3
"""T-20 仮説E 進入・受領時点のゴール角度を調整に足す測定（両チーム合算261局面、2026-12-11）。

ユーザー承認A2（2026-12-11、決定C維持＝検証集計のみ・戦術設定変更の試行なし）。
前段: 「走って前向き」58局面 対「走って前向きでない」83局面のxG/局面差は生+0.0831、
進入時点軸の最大形（t20-hypothesis-e-reasons の C4e: 文脈＋守備者の向き・速度＋
前方のスペース＋ゴールまでの距離＋供給の前方/足元＋前方リード連続量）でも
+0.0613（生の74%）が残った。続く34局面測定（t20-cross-escape-positions）で、
クロスから始まってシュートの無かった34局面はゴール角度（両ポストが張る角度）が
中央値2.4度・最大8.3度と本人シュート53局面（中央値24.3度・最小13.3度）と重ならず、
場所の粗い3区分（中央エリア/ポケット/エリア外）とゴールまでの距離では
「ポケットの中の角度2度と25度」が区別できないことが分かった。
本測定の問いは1つ: 進入時点のゴール角度（連続量）をC4eに足すと、残差+0.0613は
どれだけ縮むか。

正直な位置づけ（結果を見る前に明記）:
- この問いは同じ9試合・同じ261局面の中の34局面を見て立った事後の問いであり、
  本測定は確認ではなく、同じ母数での再判定（探索の続き）である。
- ゴール角度は進入時点で決まっている量であると同時に、供給・走路の産物でもある。
  走って前向きでいられること自体が「内側へ走り込める供給・走路だった」ことと
  結び付いているなら、角度で調整して差が縮んでも「体勢は無関係だった」とは読めない。
  縮小分は「体勢の差のうち、進入時点の位置の良さと重なっていた分」であって、
  位置が原因・体勢が結果という因果の向きはこの測定では決まらない（逆も同じ）。
  介入（走路を内側へ寄せる等）の見返りも出ない。母数は供給が通って進入者がいた
  261局面への条件付けである。
- 受領時点の角度は進入の後の量（運びでは進入と同一）なので下流の感度に置き、
  主判定は進入時点の角度で行う。

データ: 新規抽出なし。理由測定の明細（261局面、調整軸全部）に、相手側対照の明細から
進入者・受領時点の座標（entry_lx/entry_depth_m、reception_lx/reception_depth_m）と
前段M4の軸を seq_id で結合する。物差しはFORMAT.md第9節（xGシュート単位帰属、
速度4.5m/s超・向き45度以内固定、観測窓は局面終了まで、ポケット＝ハーフスペースかつ
ペナルティエリア内）。再現照合: 261局面・4群58/83/56/64・生差+0.0831・
C4e+0.0613・前段M4+0.0650・34局面測定の進入時点角度（対象34＋本人53）が
本脚本の角度と丸め誤差内で一致すること。不一致なら停止する。

ゴール角度の定義: 選手位置から両ポスト（ゴールライン上、中央線から±3.66m）への
2ベクトルのなす角度（度、0〜180）。34局面測定の atan2 差と、ゴールライン手前では
同一値になる（ゴールラインの外・中央付近でも破綻しない形に一般化しただけ）。

方法（結果を見る前に固定）:
- 主: C4e 対 C4e＋進入角度（連続量、線形）。xG/局面を主、シュート到達率と
  進入者本人シュート率を従。区間は試合×チーム18組クラスターブートストラップ
  90%区間（4000回、理由測定と同一の種・取り直し）。縮小量そのものの区間は
  同じ取り直しでの対応のある差で出す。
- 分解・感度: 角度のみ／文脈＋角度／C4eの距離を角度へ置換／C4e＋|lx|
  （角度が横位置の言い換えにすぎないか）／角度帯（10度未満・10〜20度・20度以上、
  丸い境界）／角度＋角度の2乗（非線形）／受領角度（下流）／進入＋受領／
  前段M4＋角度／C4e＋角度＋受けた場所（下流上限）。
- 回帰の外挿の点検: 2群の角度分布の重なり、角度帯ごとの層別・標準化
  （速い141局面）、重なる範囲だけに限った生差と調整差。
- 頑健性: ベレーザ戦除外、1試合ずつ抜く、チーム別、xG上位3局面除外、
  運びのみ／パス・クロスのみ（小母数・探索的）。
- 探索的: 群×角度の交互作用（角度15度を中心）。

出力: t20-hypothesis-e-goal-angle-2026-12-11.json ＋ 図PNG
再実行: python3 t20-hypothesis-e-goal-angle-2026-12-11.py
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
SEED, REPS, POST = 20261211, 4000, 3.66


def goal_angle(lx, depth):
    """位置(lx, depth=ゴールラインからの距離・手前が正)から両ポスト±3.66mへの
    2ベクトルのなす角度（度）。"""
    v1 = (POST - lx, -depth)
    v2 = (-POST - lx, -depth)
    n1, n2 = math.hypot(*v1), math.hypot(*v2)
    if n1 < 1e-9 or n2 < 1e-9:
        return 180.0
    c = max(-1.0, min(1.0, (v1[0] * v2[0] + v1[1] * v2[1]) / (n1 * n2)))
    return math.degrees(math.acos(c))


# ------------------------------------------------------------ 明細の結合と再現照合
reasons = json.loads((BASE / "t20-hypothesis-e-reasons-2026-12-11.json").read_text(encoding="utf-8"))
opp = json.loads((BASE / "t20-opponent-contrast-2026-12-11.json").read_text(encoding="utf-8"))
opp_by = {r["seq_id"]: r for t in ("ノジマ", "相手") for r in opp["teams"][t]["records"]}
ent = []
for r in reasons["records"]:          # 理由測定の明細の並びのまま（取り直しも同一になる）
    o = opp_by[r["seq_id"]]
    for f in ("xg", "shots", "goals", "entry_edge", "what_choice", "entrant_pid",
              "entry_speed_ms", "entry_facing_goal_deg", "where_reception_region", "when_ft"):
        assert r.get(f) == o.get(f), (r["seq_id"], f, r.get(f), o.get(f))
    r = dict(r)
    for f in ("entry_lx", "entry_depth_m", "entry_ball_dist_m", "reception_lx",
              "reception_depth_m", "when_transition", "why_line", "why_nearest_opp",
              "opp_in_box", "ball_entry_lx", "ball_entry_depth_m", "kick_lane"):
        r[f] = o.get(f)
    ent.append(r)
ent = _base(ent)   # Q-132: 本脚本は発見標本261の再判定専用。新規分は混ぜない
assert len(ent) == 261

FF, FNF = "走って（4.5m/s超）・前向き", "走って（4.5m/s超）・前向きでない"
SF, SNF = "走らず（4.5m/s以下）・前向き", "走らず（4.5m/s以下）・前向きでない"
GROUPS = [FF, FNF, SF, SNF]
SHORT = {FF: "走って・前向き", FNF: "走って・前向きでない",
         SF: "走らず・前向き", SNF: "走らず・前向きでない"}
assert [sum(r["group"] == g for r in ent) for g in GROUPS] == [58, 83, 56, 64]

for r in ent:
    r["shot_phase"] = 1.0 if r["shots"] > 0 else 0.0
    r["entrant_shoots"] = float(bool(r["down_entrant_shoots"]))
    r["edge3"] = (r["entry_edge"] if r["entry_edge"] in ("手前側の線から", "側面の線から")
                  else "その他（角・開始時すでにエリア内）")
    r["transition3"] = {"ファイナルサードで奪って進入": "ファイナルサードで奪って",
                        "後方・中盤から15秒以内に進入（速い攻撃）": "後方・中盤から15秒以内",
                        "後方・中盤から15秒超かけて進入（保持）": "後方・中盤から15秒超"}[r["when_transition"]]
    r["cluster"] = f'{r["date"]}-{r["team"]}'
    r["is_cross"] = 1.0 if r["what_choice"] == "クロス" else 0.0
    r["b_near_goal_side"] = float(r["near_def_goal_side"])
    r["b_near_facing"] = float((r["near_def_facing_entrant_deg"] or 999) <= 45)
    r["b_near_facing_goal"] = float((r["near_def_facing_goal_deg"] or 999) <= 45)
    r["b_returning"] = float(r["returning_n"] > 0)
    r["b_blocked"] = float(r["lane_blocked_10"])
    r["lead_m_carry0"] = r["supply_lead_m"] or 0.0
    # 本測定の角度（丸めずに保持し、表示で丸める）
    r["entry_angle_deg"] = goal_angle(r["entry_lx"], r["entry_depth_m"])
    r["reception_angle_deg"] = goal_angle(r["reception_lx"], r["reception_depth_m"])
    r["entry_abs_lx"] = abs(r["entry_lx"])
    r["reception_abs_lx"] = abs(r["reception_lx"])
    a = r["entry_angle_deg"]
    r["angle_band3"] = "角度10度未満" if a < 10 else "角度10〜20度" if a < 20 else "角度20度以上"
    r["angle_band5"] = ("5度未満" if a < 5 else "5〜10度" if a < 10 else "10〜15度" if a < 15
                        else "15〜20度" if a < 20 else "20〜30度" if a < 30 else "30度以上")
    r["angle_sq100"] = a * a / 100.0
    r["ff_x_angle15"] = (a - 15.0) if r["group"] == FF else 0.0
    r["fnf_x_angle15"] = (a - 15.0) if r["group"] == FNF else 0.0
    r["angle_c15"] = a - 15.0

# 34局面測定との角度の照合（進入時点、対象34＋本人53。あちらは0.1度丸め）
cross = json.loads((BASE / "t20-cross-escape-positions-2026-12-11.json").read_text(encoding="utf-8"))
by_id = {r["seq_id"]: r for r in ent}
angle_mismatch = []
for rec in cross["target_records"] + cross["self_shot_records"]:
    mine = by_id[rec["seq_id"]]["entry_angle_deg"]
    theirs = rec["at_entry"]["goal_angle_deg"]
    if abs(round(mine, 1) - theirs) > 0.15:
        angle_mismatch.append((rec["seq_id"], round(mine, 2), theirs))
assert not angle_mismatch, angle_mismatch[:5]
print("REPRO OK 261局面・4群58/83/56/64・34局面測定の進入角度87件と一致")


def agg(rs):
    n = len(rs)
    if not n:
        return dict(n=0)
    return dict(n=n, xg=round(sum(r["xg"] for r in rs), 3),
                xg_per=round(sum(r["xg"] for r in rs) / n, 4),
                shots=sum(r["shots"] for r in rs),
                shot_phases=sum(r["shots"] > 0 for r in rs),
                shot_rate=round(sum(r["shots"] > 0 for r in rs) / n, 4),
                entrant_shoots=int(sum(r["entrant_shoots"] for r in rs)),
                entrant_shoot_rate=round(sum(r["entrant_shoots"] for r in rs) / n, 4),
                goals=sum(r["goals"] for r in rs))


def dist(xs, nd=1):
    xs = sorted(xs)
    if not xs:
        return dict(n=0)
    q = lambda p: round(float(np.percentile(xs, p)), nd)
    return dict(n=len(xs), mean=round(st.mean(xs), nd), median=q(50), p10=q(10), p25=q(25),
                p75=q(75), p90=q(90), min=round(xs[0], nd), max=round(xs[-1], nd))


out = dict(title="T-20 仮説E 進入・受領時点のゴール角度を調整に足す測定（両チーム合算261局面）",
           definition=("ゴール角度＝選手位置から両ポスト（ゴールライン上±3.66m）への2ベクトルの"
                       "なす角度（度）。進入時点＝ボールがエリアの線を越えたフレームの進入者位置、"
                       "受領時点＝受けた瞬間（運びは進入と同一）。主判定は進入時点。"
                       "角度は進入時点で決まっている量であると同時に供給・走路の産物でもあり、"
                       "縮小分は因果の配分ではない。同じ9試合の中で立った事後の問いであり確認ではない。"),
           reproduction=dict(n=261, groups=[58, 83, 56, 64],
                             angle_check_vs_cross_escape="対象34＋本人53の進入角度が丸め誤差内で一致",
                             entry_depth_negative=sum(r["entry_depth_m"] < 0 for r in ent),
                             reception_depth_negative=sum(r["reception_depth_m"] < 0 for r in ent),
                             carry_entry_equals_reception=sum(
                                 r["what_choice"] == "運び" and abs(r["entry_angle_deg"]
                                                                    - r["reception_angle_deg"]) < 1e-9
                                 for r in ent),
                             carry_n=sum(r["what_choice"] == "運び" for r in ent)),
           population=dict(overall=agg(ent),
                           groups={SHORT[g]: agg([r for r in ent if r["group"] == g]) for g in GROUPS},
                           clusters=len(set(r["cluster"] for r in ent))))

# ------------------------------------------------------------ 角度の分布と重なり
out["angle_by_group"] = {}
for g in GROUPS:
    rs = [r for r in ent if r["group"] == g]
    out["angle_by_group"][SHORT[g]] = dict(
        n=len(rs),
        entry_angle=dist([r["entry_angle_deg"] for r in rs]),
        reception_angle=dist([r["reception_angle_deg"] for r in rs]),
        entry_abs_lx=dist([r["entry_abs_lx"] for r in rs], 2),
        entry_depth=dist([r["entry_depth_m"] for r in rs], 2),
        goal_dist=dist([r["entrant_goal_dist_m"] for r in rs], 2),
        entry_ball_dist=dist([r["entry_ball_dist_m"] for r in rs if r["entry_ball_dist_m"] is not None], 2),
        bands3=dict(collections.Counter(r["angle_band3"] for r in rs)),
        bands5=dict(collections.Counter(r["angle_band5"] for r in rs)),
        reception_region=dict(collections.Counter(r["where_reception_region"] for r in rs)))
ff = [r for r in ent if r["group"] == FF]
fnf = [r for r in ent if r["group"] == FNF]
lo = max(min(r["entry_angle_deg"] for r in ff), min(r["entry_angle_deg"] for r in fnf))
hi = min(max(r["entry_angle_deg"] for r in ff), max(r["entry_angle_deg"] for r in fnf))
out["overlap_main"] = dict(
    ff_angle=dist([r["entry_angle_deg"] for r in ff]),
    fnf_angle=dist([r["entry_angle_deg"] for r in fnf]),
    mean_diff_deg=round(st.mean([r["entry_angle_deg"] for r in ff])
                        - st.mean([r["entry_angle_deg"] for r in fnf]), 1),
    median_diff_deg=round(st.median([r["entry_angle_deg"] for r in ff])
                          - st.median([r["entry_angle_deg"] for r in fnf]), 1),
    common_range_deg=[round(lo, 1), round(hi, 1)],
    ff_in_common=sum(lo <= r["entry_angle_deg"] <= hi for r in ff),
    fnf_in_common=sum(lo <= r["entry_angle_deg"] <= hi for r in fnf),
    corr_angle_goal_dist=round(float(np.corrcoef([r["entry_angle_deg"] for r in ent],
                                                  [r["entrant_goal_dist_m"] for r in ent])[0, 1]), 3),
    corr_angle_abs_lx=round(float(np.corrcoef([r["entry_angle_deg"] for r in ent],
                                               [r["entry_abs_lx"] for r in ent])[0, 1]), 3),
    corr_angle_reception=round(float(np.corrcoef([r["entry_angle_deg"] for r in ent],
                                                   [r["reception_angle_deg"] for r in ent])[0, 1]), 3),
    corr_angle_lead_passcross=round(float(np.corrcoef(
        [r["entry_angle_deg"] for r in ent if r["supply_lead_m"] is not None],
        [r["supply_lead_m"] for r in ent if r["supply_lead_m"] is not None])[0, 1]), 3),
    corr_angle_facing_deg=round(float(np.corrcoef([r["entry_angle_deg"] for r in ent],
                                                   [r["entry_facing_goal_deg"] for r in ent])[0, 1]), 3))

# 角度帯ごとの層別・標準化（速い141局面。回帰の外挿に頼らない読み）
fast = [r for r in ent if r["group"] in (FF, FNF)]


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
    for ok in ("xg", "shot_phase", "entrant_shoots"):
        m1 = sum(w * st.mean([r[ok] for r in a]) for _, w, a, b in layers) / wsum
        m0 = sum(w * st.mean([r[ok] for r in b]) for _, w, a, b in layers) / wsum
        res[ok] = dict(ff=round(m1, 4), ref=round(m0, 4), diff=round(m1 - m0, 4))
    return res


BANDS3 = ["角度10度未満", "角度10〜20度", "角度20度以上"]
BANDS5 = ["5度未満", "5〜10度", "10〜15度", "15〜20度", "20〜30度", "30度以上"]
out["strata_angle"] = {}
for key, lab, order in (("angle_band3", "角度3帯（10度・20度）", BANDS3),
                        ("angle_band5", "角度6帯（細かい感度）", BANDS5)):
    out["strata_angle"][lab] = dict(
        table={v: dict(all261=agg([r for r in ent if r[key] == v]),
                       ff=agg([r for r in fast if r[key] == v and r["group"] == FF]),
                       fnf=agg([r for r in fast if r[key] == v and r["group"] == FNF]),
                       slow_facing=agg([r for r in ent if r[key] == v and r["group"] == SF]),
                       slow_not=agg([r for r in ent if r[key] == v and r["group"] == SNF]))
               for v in order},
        standardized_fast141=standardized(fast, key, order))

# ------------------------------------------------------------ 段階回帰（理由測定と同一の作り）
CATS = {"team": (["ノジマ", "相手"], "ノジマ"),
        "edge3": (["手前側の線から", "側面の線から", "その他（角・開始時すでにエリア内）"], "側面の線から"),
        "when_ft": (["入口から5秒以内", "入口から5〜15秒", "入口から15秒超"], "入口から15秒超"),
        "transition3": (["ファイナルサードで奪って", "後方・中盤から15秒以内", "後方・中盤から15秒超"],
                        "後方・中盤から15秒超"),
        "why_line": (["ラインがエリアの外（16.5m超）", "ラインがエリア内（10〜16.5m）",
                      "ラインが深い（ゴールから10m以内）"], "ラインが深い（ゴールから10m以内）"),
        "why_nearest_opp": (["最寄り相手2m未満", "最寄り相手2〜4m", "最寄り相手4m超"], "最寄り相手2m未満"),
        "supply4": (["パス（中央・ハーフスペースから）", "パス（ワイドから）", "クロス", "運び"], "運び"),
        "where_reception_region": (["中央エリア", "ポケット", "エリア外"], "エリア外"),
        "supply_lead4": (["前方へ出された（+3m超）", "足元付近（±3m）",
                          "後方へ・戻って受ける（-3m未満）", "運び"], "運び"),
        "angle_band3": (BANDS3, "角度10度未満")}
CTX = ["team", "edge3", "when_ft"]
DEF = ["b_near_goal_side", "b_near_facing", "near_def_speed_ms", "b_returning"]
SPACE = ["goal_side_n", "b_blocked", "entrant_goal_dist_m"]
SUPPLY = ["supply_lead4", "is_cross"]
C4E = CTX + DEF + SPACE + SUPPLY + ["b_near_facing_goal", "lead_m_carry0"]
C4E_NODIST = [k for k in C4E if k != "entrant_goal_dist_m"]
PREV_M4 = ["team", "transition3", "why_line", "why_nearest_opp", "opp_in_box", "edge3",
           "supply4", "where_reception_region", "when_ft"]
MODELS = {
    "M0 群のみ": [],
    "A0 進入角度のみ": ["entry_angle_deg"],
    "A1 文脈＋進入角度": CTX + ["entry_angle_deg"],
    "C1 文脈（チーム・線・入口からの時間）": CTX,
    "C4e 進入時点の最大形（前段の再現）": C4E,
    "G1 C4e＋進入角度（主）": C4E + ["entry_angle_deg"],
    "G2 C4eの距離を進入角度へ置換": C4E_NODIST + ["entry_angle_deg"],
    "G3 C4e＋横位置|lx|（角度の代わり）": C4E + ["entry_abs_lx"],
    "G4 C4e＋角度3帯（非線形・丸い境界）": C4E + ["angle_band3"],
    "G5 C4e＋角度＋角度の2乗": C4E + ["entry_angle_deg", "angle_sq100"],
    "G6 C4e＋進入角度＋横位置|lx|": C4E + ["entry_angle_deg", "entry_abs_lx"],
    "R1 C4e＋受領角度（下流）": C4E + ["reception_angle_deg"],
    "R2 C4e＋進入角度＋受領角度（下流）": C4E + ["entry_angle_deg", "reception_angle_deg"],
    "P1 前段M4の再現": PREV_M4,
    "P3 前段M4＋進入角度": PREV_M4 + ["entry_angle_deg"],
    "D3 G1＋受けた場所（下流上限）": C4E + ["entry_angle_deg", "where_reception_region"],
    "I1 G1＋群×角度（探索的、角度15度中心）": C4E + ["angle_c15", "ff_x_angle15", "fnf_x_angle15"],
}
# I1は基準群FNFにも傾きを持たせるため、主差は角度15度での差として読む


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
OUTCOMES = (("xg", "xg_per_phase"), ("shot_phase", "shot_rate"),
            ("entrant_shoots", "entrant_shoot_rate"))
out["models"], boot_main = {}, {}
for mname, spec in MODELS.items():
    X, cols = design(ent, spec)
    entry = dict(n=len(ent), parameters=len(cols), covariates=spec, columns=cols)
    for ykey, ylab in OUTCOMES:
        y = np.array([float(r[ykey]) for r in ent])
        beta = ols(X, y)
        resid = y - X @ beta
        boots = np.array([ols(X[ix], y[ix]) for ix in boot_idx])
        ci = lambda v: [round(float(np.percentile(v, 5)), 4), round(float(np.percentile(v, 95)), 4)]
        j = cols.index(SHORT[FF])
        boot_main[(mname, ylab)] = boots[:, j]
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
          "本人", entry["entrant_shoot_rate"]["main_diff"], flush=True)

raw = out["models"]["M0 群のみ"]["xg_per_phase"]["main_diff"]
assert abs(raw - 0.0831) < 0.0002, raw
assert abs(out["models"]["C4e 進入時点の最大形（前段の再現）"]["xg_per_phase"]["main_diff"]
           - 0.0613) < 0.0002
assert abs(out["models"]["P1 前段M4の再現"]["xg_per_phase"]["main_diff"] - 0.0650) < 0.0002
print("REPRO OK 生差+0.0831・C4e+0.0613・前段M4+0.0650")

# 縮小量そのもの（同じ取り直しでの対応のある差）
out["shrinkage_vs_c4e"] = {}
for mname in MODELS:
    if mname.startswith(("M0", "C4e")):
        continue
    d = {}
    for _, ylab in OUTCOMES:
        base = out["models"]["C4e 進入時点の最大形（前段の再現）"][ylab]["main_diff"]
        now = out["models"][mname][ylab]["main_diff"]
        boots = boot_main[("C4e 進入時点の最大形（前段の再現）", ylab)] - boot_main[(mname, ylab)]
        d[ylab] = dict(c4e=base, now=now, shrinkage=round(base - now, 4),
                       shrinkage_ci90=[round(float(np.percentile(boots, 5)), 4),
                                       round(float(np.percentile(boots, 95)), 4)],
                       remaining_share_of_c4e=round(now / base, 3) if base else None,
                       remaining_share_of_raw=round(now / raw, 3) if ylab == "xg_per_phase" else None)
    out["shrinkage_vs_c4e"][mname] = d
out["raw_main"] = dict(xg_diff=raw,
                       shot_diff=out["models"]["M0 群のみ"]["shot_rate"]["main_diff"],
                       entrant_shoot_diff=out["models"]["M0 群のみ"]["entrant_shoot_rate"]["main_diff"],
                       ff=agg(ff), fnf=agg(fnf))

# ------------------------------------------------------------ 頑健性
def main_diff(rs, spec):
    if sum(r["group"] == FF for r in rs) < 3 or sum(r["group"] == FNF for r in rs) < 3:
        return None
    X, cols = design(rs, spec)
    return {y: round(float(ols(X, np.array([float(r[y]) for r in rs]))[cols.index(SHORT[FF])]), 4)
            for y in ("xg", "shot_phase", "entrant_shoots")}


G1 = MODELS["G1 C4e＋進入角度（主）"]
KEY = dict(raw=[], c4e=C4E, g1_angle=G1)


def key_diffs(rs, drop_team=False):
    return {k: main_diff(rs, [s for s in spec if not (drop_team and s == "team")])
            for k, spec in KEY.items()}


nonb = [r for r in ent if not r["beleza"]]
common = [r for r in ent if lo <= r["entry_angle_deg"] <= hi]
top3 = sorted(ent, key=lambda r: -r["xg"])[:3]
out["robustness"] = dict(
    exclude_beleza=dict(n=len(nonb), ff=sum(r["group"] == FF for r in nonb),
                        fnf=sum(r["group"] == FNF for r in nonb), **key_diffs(nonb)),
    common_support_only=dict(n=len(common), range_deg=[round(lo, 1), round(hi, 1)],
                             ff=sum(r["group"] == FF for r in common),
                             fnf=sum(r["group"] == FNF for r in common), **key_diffs(common)),
    exclude_top3_xg=dict(n=len(ent) - 3,
                         top3=[dict(seq_id=r["seq_id"], group=SHORT[r["group"]], xg=r["xg"],
                                    entry_angle=round(r["entry_angle_deg"], 1)) for r in top3],
                         **key_diffs([r for r in ent if r not in top3])),
    leave_one_match_out={}, by_team={}, by_supply={})
for d in sorted(set(r["date"] for r in ent)):
    rs = [r for r in ent if r["date"] != d]
    out["robustness"]["leave_one_match_out"][d] = dict(
        n=len(rs), opponent=next(r["opponent"] for r in ent if r["date"] == d), **key_diffs(rs))
for t in ("ノジマ", "相手"):
    rs = [r for r in ent if r["team"] == t]
    out["robustness"]["by_team"][t] = dict(
        n=len(rs), ff=sum(r["group"] == FF for r in rs), fnf=sum(r["group"] == FNF for r in rs),
        ff_angle=dist([r["entry_angle_deg"] for r in rs if r["group"] == FF]),
        fnf_angle=dist([r["entry_angle_deg"] for r in rs if r["group"] == FNF]),
        **key_diffs(rs, drop_team=True))
for lab, rs in (("運びのみ", [r for r in ent if r["what_choice"] == "運び"]),
                ("パス・クロスのみ", [r for r in ent if r["what_choice"] != "運び"])):
    # 供給で限ると供給区分・リードが定数になるため、文脈＋角度までの簡潔形で見る（探索的）
    out["robustness"]["by_supply"][lab] = dict(
        n=len(rs), ff=sum(r["group"] == FF for r in rs), fnf=sum(r["group"] == FNF for r in rs),
        ff_angle=dist([r["entry_angle_deg"] for r in rs if r["group"] == FF]),
        fnf_angle=dist([r["entry_angle_deg"] for r in rs if r["group"] == FNF]),
        raw=main_diff(rs, []), context=main_diff(rs, CTX),
        context_angle=main_diff(rs, CTX + ["entry_angle_deg"]),
        note="供給区分が定数になるためC4eではなく文脈までの簡潔形。小母数・探索的")

KEEP = ["date", "opponent", "team", "seq_id", "beleza", "group", "xg", "shots", "goals",
        "entry_edge", "what_choice", "supply_lead4", "supply_lead_m", "entry_lx",
        "entry_depth_m", "reception_lx", "reception_depth_m", "entrant_goal_dist_m",
        "where_reception_region", "entry_speed_ms", "entry_facing_goal_deg",
        "down_entrant_shoots", "angle_band3"]
out["records"] = [dict({k: r.get(k) for k in KEEP},
                       entry_angle_deg=round(r["entry_angle_deg"], 2),
                       reception_angle_deg=round(r["reception_angle_deg"], 2),
                       entry_abs_lx=round(r["entry_abs_lx"], 2)) for r in ent]
(BASE / "t20-hypothesis-e-goal-angle-2026-12-11.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: out[k] for k in ("overlap_main", "shrinkage_vs_c4e")},
                 ensure_ascii=False, indent=1)[:4000])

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
fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.8), gridspec_kw=dict(width_ratios=[1.2, 1]))
fig.suptitle("T-20 仮説E：進入時点のゴール角度を足すと「走って前向き」58局面 対「走って前向きでない」83局面の差はどれだけ縮むか\n"
             "（両チーム合算261局面・9試合オープンプレー。区間は試合×チーム18組の90%区間。角度は供給・走路の産物でもあり、縮小分は因果の配分ではない）",
             fontsize=11.5, color=NAVY, weight="bold")
stages = [("M0 群のみ", "生の差"),
          ("C4e 進入時点の最大形（前段の再現）", "進入時点の最大形\n（距離・守備・供給まで）"),
          ("G1 C4e＋進入角度（主）", "＋進入角度（主）"),
          ("G4 C4e＋角度3帯（非線形・丸い境界）", "＋角度3帯（非線形）"),
          ("G3 C4e＋横位置|lx|（角度の代わり）", "＋横位置|lx|（代わり）"),
          ("P3 前段M4＋進入角度", "前段M4＋進入角度"),
          ("R1 C4e＋受領角度（下流）", "＋受領角度 ※下流"),
          ("D3 G1＋受けた場所（下流上限）", "＋進入角度＋受けた場所\n※下流上限")]
ax = axes[0]
ys = list(range(len(stages)))[::-1]
for y, (m, _) in zip(ys, stages):
    e = out["models"][m]["xg_per_phase"]
    col = RUST if m[0] in "RD" else TEAL if m.startswith(("G1", "G4")) else NAVY
    ax.errorbar(e["main_diff"], y, xerr=[[e["main_diff"] - e["ci90_cluster"][0]],
                                         [e["ci90_cluster"][1] - e["main_diff"]]],
                fmt="o", color=col, ecolor=col, capsize=3, ms=6)
    ax.text(e["ci90_cluster"][1] + .004, y, f"{e['main_diff']:+.4f}", va="center", fontsize=9)
ax.axvline(0, color=GRAY, lw=1)
ax.set_yticks(ys); ax.set_yticklabels([s[1] for s in stages], fontsize=9)
ax.set_title("段階調整：xG／局面の差（分母261局面）", fontsize=11)
ax.set_xlabel("xG／局面の差", fontsize=9); ax.margins(x=.25); ax.grid(axis="x", alpha=.25)

ax = axes[1]
bins = np.arange(0, 55, 5)
ax.hist([r["entry_angle_deg"] for r in fnf], bins=bins, color=RUST, alpha=.75,
        label=f"走って前向きでない 83局面（中央値{out['overlap_main']['fnf_angle']['median']}度）")
ax.hist([r["entry_angle_deg"] for r in ff], bins=bins, color=TEAL, alpha=.75,
        label=f"走って前向き 58局面（中央値{out['overlap_main']['ff_angle']['median']}度）")
for x in (10, 20):
    ax.axvline(x, color=GRAY, ls="--", lw=1)
ax.set_title("進入時点のゴール角度の重なり（速い141局面）", fontsize=11)
ax.set_xlabel("進入時点のゴール角度（度）", fontsize=9)
ax.set_ylabel("局面", fontsize=9); ax.legend(fontsize=8.5); ax.grid(axis="y", alpha=.25)
fig.tight_layout(rect=(0, 0, 1, .91))
fig.savefig(BASE / "t20-hypothesis-e-goal-angle-2026-12-11.png", dpi=180)
print("WROTE json + png")

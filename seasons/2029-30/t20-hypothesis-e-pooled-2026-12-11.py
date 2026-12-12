#!/usr/bin/env python3
"""T-20 仮説Eの分離測定（両チーム合算、2026-12-11。決定C維持＝検証集計のみ）。

仮説E（unresolved-reports-2026-12-10/T-20.md §3）:
  「走って前向きの進入者は、守備が整う前に受けている」。
  予測: 走って（4.5m/s超）前向き（ゴール中央への方向と45度以内）の局面は、
  走って前向きでない局面より守備ラインが高く、最寄りの守備者が遠く、
  入口からの時間が短い。つまり体勢そのものより「守備が整っていないことの印」。
  反証条件: 守備の状態を揃えても速度×向きの差がそのまま残ること
  （その場合は体勢自体に効果がある）。あるいは母数を重ねると差自体が消えること。

承認（2026-12-11）: 仮説Eの支持寄りへの格上げと、分離測定を両チーム合算
（進入者あり261局面）で実行すること。本脚本はその分離測定であり、戦術設定の
変更・試行はしない（決定C）。

データ: 新規抽出はせず、t20-opponent-contrast-2026-12-11.py が両チームを
同じ関数 extract_entries（t20-box-entry-method-2026-12-10.py の抽出をチーム
引数化）で抽出した明細（同名JSONの teams[*].records）をそのまま使う。
定義は原典・FORMAT.md第9節どおり: セットプレー除外区間方式、弾道を除いた
エリア到達、1局面の最初の進入、xGはシュート単位帰属のみ、クロスは蹴った
レーン別、ポケット＝ハーフスペースかつペナルティエリア内、運び＝進入瞬間に
最寄り自軍2.0m以内、前向き＝45度以内、走って＝4.5m/s超（速度はcm/s推定）。
最初にノジマ342局面・相手243局面・進入者261局面と既存の主要数字の再現を
確認し、合わなければ停止する。

事前に決めた交絡候補（結果を見る前に、T-20 §3仮説Eの予測と課題文から固定。
事後の切り方探索はしない。帯は原典の既存帯をそのまま使い、新しい境界は
受けた場所からゴール中央までの距離の帯だけ＝ペナルティスポット付近11mと
エリアの深さ16.5mという既存の目印）:
  (1) チーム（ノジマ／相手）
  (2) 進入した線（手前側／側面／その他＝角＋局面開始時すでにエリア内）
  (3) 受けた場所（中央エリア／ポケット／エリア外）
  (4) 受けた場所からゴール中央までの距離（連続量＋11m以内／11〜16.5m／16.5m超）
  (5) 通った供給の種類（パス・内側から〔中央＋ハーフスペース〕／パス・ワイドから／
      クロス〔蹴ったレーンはワイド24・ハーフスペース1〕／運び）
  (6) 守備の近さ・人数・ライン（進入者への最寄り守備者 2m未満／2〜4m／4m超、
      エリア内の守備側人数、守備ラインの高さ 10m以内／10〜16.5m／16.5m超）
  (7) トランジションかどうか（原典の3分類）＋入口からの秒数（仮説Eの予測そのもの）

時間順序の注意（解釈の土台）: 速度×向きはボールがエリアの線を越えた瞬間の
量である。チーム・トランジション・入口からの秒数・守備の配置はその時点以前〜
同時の文脈、線と供給の種類は同時の幾何、受けた場所・ゴールまでの距離は
供給の完了時点＝進入の「後」の量で、走り方と供給の結果の一部でもありうる。
したがって調整は段階に分け、受けた場所まで揃えた段は「交絡の除去」ではなく
「経路まで揃えた上限側の感度」として読む。

方法（母数261局面、xGが上位局面に集中する分布に合わせる）:
  - 結果は2つ: 局面xG（xG／局面）と、シュートが1本以上あった局面かどうか
    （シュート到達率）。xGの集中で動く結論かどうかを後者で見る。
  - 主対照は仮説Eの予測どおり「走って前向き」対「走って前向きでない」。
    あわせて速度×向きの4群から、速い中での向きの差／遅い中での向きの差／
    前向きの中での速度の差／前向きでない中での速度の差／その差の差を出す。
  - 交絡候補1つずつの層別表（各セル分母つき）と、層の構成を全体にそろえた
    標準化した差（両群がいる層のみ、重みは両群合算の層の局面数）。
  - 段階調整の線形回帰（xGは通常の最小二乗、シュート到達は線形確率）。
    M0 群のみ／M1 ＋チーム・トランジション・守備ライン・最寄り守備者・
    エリア内守備側人数／M2 ＋進入した線・供給の種類／M3 ＋受けた場所
    （経路まで揃える感度）／M3b 受けた場所の代わりにゴールまでの距離（連続量）／
    M4 M3＋入口から進入までの時間（事前指定の交絡候補を全部入れた段。始まり方と
    重なる量なので主段とは分けて感度として置く）。
    変数は上記の事前指定のみで、追加探索はしない。
  - 区間は試合×チーム（18組）を単位に取り直すクラスターブートストラップの
    90%区間（既存T-20集計の90%区間に合わせる。局面単位より広く、試合内の
    固まりを一部反映する。ただし18組しかないので区間自体も目安）。
  - 感度: 速度4.0／5.0m/s、向き30／60度へ境界を1つずつ動かす。ベレーザ戦
    2試合の除外、1試合ずつ抜く範囲、xG上位3局面の除外（影響の確認）。

出力: t20-hypothesis-e-pooled-2026-12-11.json ＋ 図2枚PNG
再実行: python3 t20-hypothesis-e-pooled-2026-12-11.py
"""
import collections, json, math, pathlib, random, statistics as st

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

SRC = BASE / "t20-opponent-contrast-2026-12-11.json"
SEED = 20261211
REPS = 4000

# ---------------------------------------------------------------- 読み込みと再現確認
d = json.loads(SRC.read_text(encoding="utf-8"))
rows = []
for team in ("ノジマ", "相手"):
    for r in d["teams"][team]["records"]:
        rows.append(dict(r, team=team))

def agg(rs):
    n = len(rs)
    if not n:
        return dict(n=0)
    return dict(
        n=n, xg=round(sum(r["xg"] for r in rs), 3),
        xg_per=round(sum(r["xg"] for r in rs) / n, 4),
        shots=sum(r["shots"] for r in rs),
        shot_phases=sum(r["shots"] > 0 for r in rs),
        shot_rate=round(sum(r["shots"] > 0 for r in rs) / n, 4),
        goals=sum(r["goals"] for r in rs))

FF = "走って（4.5m/s超）・前向き"
FNF = "走って（4.5m/s超）・前向きでない"
SF = "走らず（4.5m/s以下）・前向き"
SNF = "走らず（4.5m/s以下）・前向きでない"
GROUPS = [FF, FNF, SF, SNF]
SHORT = {FF: "走って・前向き", FNF: "走って・前向きでない",
         SF: "走らず・前向き", SNF: "走らず・前向きでない"}

rows = _base(rows)   # Q-132: 本脚本は発見標本の再分析。新規分は混ぜない（件数門は不変で通る）
ent = [r for r in rows if r.get("how_speed_x_facing")]
repro = {}
for team, exp in (("ノジマ", dict(n=342, xg=10.772, shots=66, goals=9, ent=167,
                                 ff=(37, 0.1093, 5), fnf=(47, 0.0268, 0))),
                  ("相手", dict(n=243, xg=4.013, shots=30, goals=1, ent=94,
                                ff=(21, 0.0943, None), fnf=(36, 0.0129, None)))):
    rs = [r for r in rows if r["team"] == team]
    es = [r for r in ent if r["team"] == team]
    a = agg(rs)
    repro[team] = dict(overall=a, entrant_n=len(es),
                       edges=dict(collections.Counter(r["entry_edge"] for r in rs)),
                       groups={SHORT[g]: agg([r for r in es if r["how_speed_x_facing"] == g])
                               for g in GROUPS},
                       central_reception=agg([r for r in es
                                              if r["where_reception_region"] == "中央エリア"]))
    assert a["n"] == exp["n"] and a["xg"] == exp["xg"] and a["shots"] == exp["shots"] \
        and a["goals"] == exp["goals"] and len(es) == exp["ent"], (team, a, len(es))
    for g, key in ((FF, "ff"), (FNF, "fnf")):
        ga = repro[team]["groups"][SHORT[g]]
        assert (ga["n"], ga["xg_per"]) == exp[key][:2], (team, g, ga)
        if exp[key][2] is not None:
            assert ga["goals"] == exp[key][2], (team, g, ga)
assert len(ent) == 261, len(ent)
# 進入者あり＝受け手・保持者ありと一致し、速度・向きの欠損がないこと
assert len([r for r in rows if r["controlled"] == "受け手・保持者あり"]) == 261
assert all(r.get("entry_speed_ms") is not None and r.get("entry_facing_goal_deg") is not None
           for r in ent)
print("REPRO OK ノジマ342・相手243・進入者261（167+94）、主要数字一致")

# ---------------------------------------------------------------- 事前指定の変数
for r in ent:
    r["group"] = r["how_speed_x_facing"]
    r["shot_phase"] = 1.0 if r["shots"] > 0 else 0.0
    r["edge3"] = (r["entry_edge"] if r["entry_edge"] in ("手前側の線から", "側面の線から")
                  else "その他（角・開始時すでにエリア内）")
    if r["what_choice"] == "運び":
        r["supply4"] = "運び"
    elif r["what_choice"] == "クロス":
        r["supply4"] = "クロス"
    elif r["kick_lane"] == "ワイド":
        r["supply4"] = "パス（ワイドから）"
    else:
        r["supply4"] = "パス（中央・ハーフスペースから）"
    r["goal_dist_m"] = round(math.hypot(r["reception_lx"], r["reception_depth_m"]), 2)
    g = r["goal_dist_m"]
    r["goal_dist_band"] = ("ゴール中央から11m以内" if g <= 11 else
                           "ゴール中央から11〜16.5m" if g <= 16.5 else "ゴール中央から16.5m超")
    r["transition3"] = {
        "ファイナルサードで奪って進入": "ファイナルサードで奪って",
        "後方・中盤から15秒以内に進入（速い攻撃）": "後方・中盤から15秒以内",
        "後方・中盤から15秒超かけて進入（保持）": "後方・中盤から15秒超"}[r["when_transition"]]
    r["cluster"] = f'{r["date"]}-{r["team"]}'

CONFOUNDERS = [  # (キー, 表示名, 層の順序)
    ("team", "チーム", ["ノジマ", "相手"]),
    ("edge3", "進入した線", ["手前側の線から", "側面の線から", "その他（角・開始時すでにエリア内）"]),
    ("where_reception_region", "受けた場所", ["中央エリア", "ポケット", "エリア外"]),
    ("goal_dist_band", "受けた場所からゴール中央までの距離",
     ["ゴール中央から11m以内", "ゴール中央から11〜16.5m", "ゴール中央から16.5m超"]),
    ("supply4", "通った供給の種類",
     ["パス（中央・ハーフスペースから）", "パス（ワイドから）", "クロス", "運び"]),
    ("why_nearest_opp", "進入者への最寄りの守備者",
     ["最寄り相手2m未満", "最寄り相手2〜4m", "最寄り相手4m超"]),
    ("why_opp_box", "エリア内の守備側人数", ["相手3人以下", "相手4〜5人", "相手6人以上"]),
    ("why_line", "守備ラインの高さ",
     ["ラインがエリアの外（16.5m超）", "ラインがエリア内（10〜16.5m）", "ラインが深い（ゴールから10m以内）"]),
    ("transition3", "局面の始まり方",
     ["ファイナルサードで奪って", "後方・中盤から15秒以内", "後方・中盤から15秒超"]),
    ("when_ft", "入口から進入までの時間", ["入口から5秒以内", "入口から5〜15秒", "入口から15秒超"]),
]

def med(rs, k, nd=2):
    xs = [r[k] for r in rs if r.get(k) is not None]
    return round(st.median(xs), nd) if xs else None

def share(rs, k, v):
    return round(sum(r.get(k) == v for r in rs) / len(rs), 4) if rs else None

out = dict(
    title="T-20 仮説Eの分離測定（両チーム合算・進入者あり261局面）",
    definition=dict(
        source="t20-opponent-contrast-2026-12-11.json の明細（両チーム同じ extract_entries、"
               "セットプレー除外区間方式・弾道を除いたエリア到達・1局面の最初の進入・"
               "xGシュート単位帰属・ポケット＝ハーフスペースかつペナルティエリア内）",
        exposure="ボールがエリアの線を越えた瞬間の進入者（受け手／保持者）の速度と身体の向き。"
                 "走って＝4.5m/s超、前向き＝ゴール中央への方向と45度以内",
        outcomes="局面xG（xG／局面）とシュート1本以上あった局面の割合（シュート到達率）",
        interval="試合×チーム18組のクラスターブートストラップ90%区間（4000回、目安）",
        prespecified_confounders=[c[1] for c in CONFOUNDERS]),
    reproduction=repro,
    population=dict(overall=agg(ent),
                    xg_zero_phases=sum(r["xg"] == 0 for r in ent),
                    top10_xg_share=round(sum(sorted((r["xg"] for r in ent), reverse=True)[:10])
                                         / sum(r["xg"] for r in ent), 4),
                    matches=9, clusters=len(set(r["cluster"] for r in ent))))

# ---------------------------------------------------------------- 4群と文脈の偏り
out["groups_pooled"] = {SHORT[g]: agg([r for r in ent if r["group"] == g]) for g in GROUPS}
out["groups_by_team"] = {t: {SHORT[g]: agg([r for r in ent if r["team"] == t and r["group"] == g])
                             for g in GROUPS} for t in ("ノジマ", "相手")}

CONT = [("def_line_height_m", "守備ラインの高さm（大きいほど高い）"),
        ("entry_nearest_opp_m", "最寄りの守備者までの距離m"),
        ("seconds_ft_to_box", "入口から進入までの秒数"),
        ("seconds_possession_to_box", "保持開始から進入までの秒数"),
        ("opp_in_box", "エリア内の守備側人数"),
        ("own_in_box", "エリア内の攻撃側人数"),
        ("box_diff", "エリア内の人数差（攻撃−守備）"),
        ("goal_dist_m", "受けた場所からゴール中央までの距離m"),
        ("entry_speed_ms", "進入者の速度m/s"),
        ("entry_facing_goal_deg", "身体の向きとゴール中央への方向の角度")]
SHARES = [("team", "ノジマ", "ノジマの割合"),
          ("edge3", "手前側の線から", "手前側の線からの割合"),
          ("where_reception_region", "中央エリア", "中央エリアで受けた割合"),
          ("where_reception_region", "エリア外", "エリア外で受けた割合"),
          ("supply4", "クロス", "クロスの割合"),
          ("supply4", "運び", "運びの割合"),
          ("supply4", "パス（中央・ハーフスペースから）", "内側からのパスの割合"),
          ("transition3", "後方・中盤から15秒超", "後方・中盤から15秒超（保持）の割合"),
          ("when_ft", "入口から5秒以内", "入口から5秒以内の割合"),
          ("why_line", "ラインがエリアの外（16.5m超）", "ラインがエリアの外の割合"),
          ("beleza", True, "ベレーザ戦の割合")]
out["context_by_group"] = {}
for g in GROUPS:
    rs = [r for r in ent if r["group"] == g]
    out["context_by_group"][SHORT[g]] = dict(
        n=len(rs),
        medians={lab: med(rs, k) for k, lab in CONT},
        means={lab: round(st.mean([r[k] for r in rs if r.get(k) is not None]), 2)
               for k, lab in CONT},
        shares={lab: share(rs, k, v) for k, v, lab in SHARES},
        counts={lab: dict(collections.Counter(str(r.get(k)) for r in rs))
                for k, lab, _ in CONFOUNDERS})

# ---------------------------------------------------------------- 層別と標準化
def standardized(rs, key, order, g1=FF, g0=FNF):
    """層の構成を両群合算にそろえた差。両群がいる層のみ使う。"""
    layers, wsum = [], 0
    for v in order:
        a = [r for r in rs if r.get(key) == v and r["group"] == g1]
        b = [r for r in rs if r.get(key) == v and r["group"] == g0]
        if a and b:
            layers.append((v, len(a) + len(b), a, b))
            wsum += len(a) + len(b)
    if not wsum:
        return None
    res = dict(n_used=wsum, layers_used=[v for v, *_ in layers])
    for outk, f in (("xg", lambda r: r["xg"]), ("shot_rate", lambda r: r["shot_phase"])):
        m1 = sum(w * st.mean([f(r) for r in a]) for _, w, a, b in layers) / wsum
        m0 = sum(w * st.mean([f(r) for r in b]) for _, w, a, b in layers) / wsum
        res[outk] = dict(standardized_ff=round(m1, 4), standardized_ref=round(m0, 4),
                         diff=round(m1 - m0, 4))
    return res

out["strata"] = {}
for key, lab, order in CONFOUNDERS:
    out["strata"][lab] = dict(
        field=key,
        table={v: dict(all=agg([r for r in ent if r.get(key) == v]),
                       **{SHORT[g]: agg([r for r in ent if r.get(key) == v and r["group"] == g])
                          for g in GROUPS})
               for v in order},
        standardized_ff_vs_running_not_forward=standardized(ent, key, order),
        standardized_ff_vs_slow_forward=standardized(ent, key, order, FF, SF))

# 生の主対照（並べ替え検定のp値は目安。試合内の固まりを無視する）
def perm_p(a, b, f, reps=10000, seed=SEED):
    xs = [f(r) for r in a] + [f(r) for r in b]
    n1, obs = len(a), abs(st.mean([f(r) for r in a]) - st.mean([f(r) for r in b]))
    rng = random.Random(seed)
    hits = 0
    for _ in range(reps):
        rng.shuffle(xs)
        if abs(st.mean(xs[:n1]) - st.mean(xs[n1:])) >= obs - 1e-12:
            hits += 1
    return round((hits + 1) / (reps + 1), 4)

def contrast_raw(rs, g1, g0, p=False):
    a = [r for r in rs if r["group"] == g1]
    b = [r for r in rs if r["group"] == g0]
    if not a or not b:
        return dict(n1=len(a), n0=len(b))
    res = dict(n1=len(a), n0=len(b), group1=agg(a), group0=agg(b),
               xg_diff=round(st.mean([r["xg"] for r in a]) - st.mean([r["xg"] for r in b]), 4),
               shot_rate_diff=round(st.mean([r["shot_phase"] for r in a])
                                    - st.mean([r["shot_phase"] for r in b]), 4))
    if p:
        res["perm_p_xg"] = perm_p(a, b, lambda r: r["xg"])
        res["perm_p_shot"] = perm_p(a, b, lambda r: r["shot_phase"])
    return res

out["raw_contrasts"] = dict(
    facing_among_fast=contrast_raw(ent, FF, FNF, p=True),
    facing_among_slow=contrast_raw(ent, SF, SNF, p=True),
    speed_among_forward=contrast_raw(ent, FF, SF, p=True),
    speed_among_not_forward=contrast_raw(ent, FNF, SNF, p=True),
    ff_vs_all_others=dict(
        n1=sum(r["group"] == FF for r in ent), n0=sum(r["group"] != FF for r in ent),
        group1=agg([r for r in ent if r["group"] == FF]),
        group0=agg([r for r in ent if r["group"] != FF])))

# ---------------------------------------------------------------- 段階調整の回帰
# 参照群は「走って・前向きでない」。列は固定し、ブートストラップで層が消えても同じ列を使う。
CATS = {
    "team": (["ノジマ", "相手"], "ノジマ"),
    "transition3": (["ファイナルサードで奪って", "後方・中盤から15秒以内", "後方・中盤から15秒超"],
                    "後方・中盤から15秒超"),
    "why_line": (["ラインがエリアの外（16.5m超）", "ラインがエリア内（10〜16.5m）",
                  "ラインが深い（ゴールから10m以内）"], "ラインが深い（ゴールから10m以内）"),
    "why_nearest_opp": (["最寄り相手2m未満", "最寄り相手2〜4m", "最寄り相手4m超"], "最寄り相手2m未満"),
    "edge3": (["手前側の線から", "側面の線から", "その他（角・開始時すでにエリア内）"], "側面の線から"),
    "supply4": (["パス（中央・ハーフスペースから）", "パス（ワイドから）", "クロス", "運び"], "運び"),
    "where_reception_region": (["中央エリア", "ポケット", "エリア外"], "エリア外"),
    "when_ft": (["入口から5秒以内", "入口から5〜15秒", "入口から15秒超"], "入口から15秒超"),
}
MODELS = {
    "M0 群のみ": [],
    "M1 ＋チーム・始まり方・守備の配置": ["team", "transition3", "why_line", "why_nearest_opp",
                                          "opp_in_box"],
    "M2 ＋進入した線・供給の種類": ["team", "transition3", "why_line", "why_nearest_opp",
                                    "opp_in_box", "edge3", "supply4"],
    "M3 ＋受けた場所（経路まで揃える感度）": ["team", "transition3", "why_line", "why_nearest_opp",
                                              "opp_in_box", "edge3", "supply4",
                                              "where_reception_region"],
    "M3b 受けた場所の代わりにゴールまでの距離": ["team", "transition3", "why_line",
                                                  "why_nearest_opp", "opp_in_box", "edge3",
                                                  "supply4", "goal_dist_m"],
    "M4 M3＋入口からの時間（全部入り）": ["team", "transition3", "why_line", "why_nearest_opp",
                                           "opp_in_box", "edge3", "supply4",
                                           "where_reception_region", "when_ft"],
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
                    X[i, j] = 1.0 if r.get(k) == v else 0.0
                    j += 1
            else:
                X[i, j] = float(r[k])
                j += 1
    return X, cols

# 対照は係数の線形結合（参照群＝走って・前向きでない＝0）
CONTRASTS = {
    "走って前向き − 走って前向きでない（速い中での向き）": {SHORT[FF]: 1},
    "走らず前向き − 走らず前向きでない（遅い中での向き）": {SHORT[SF]: 1, SHORT[SNF]: -1},
    "走って前向き − 走らず前向き（前向きの中での速度）": {SHORT[FF]: 1, SHORT[SF]: -1},
    "走って前向きでない − 走らず前向きでない（前向きでない中での速度）": {SHORT[SNF]: -1},
    "差の差（向きの差が速い中と遅い中で違うか）": {SHORT[FF]: 1, SHORT[SF]: -1, SHORT[SNF]: 1},
}

def fit(rs, spec, ykey):
    X, cols = design(rs, spec)
    y = np.array([float(r[ykey]) for r in rs])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    r2 = 1 - float(resid @ resid) / float(((y - y.mean()) ** 2).sum()) if len(rs) > 1 else None
    return beta, cols, r2

def contrast_value(beta, cols, weights):
    return float(sum(w * beta[cols.index(c)] for c, w in weights.items()))

clusters = sorted(set(r["cluster"] for r in ent))
by_cluster = {c: [r for r in ent if r["cluster"] == c] for c in clusters}
rng = np.random.default_rng(SEED)
boot_sets = [[r for c in rng.choice(clusters, size=len(clusters), replace=True)
              for r in by_cluster[c]] for _ in range(REPS)]

out["models"] = {}
for mname, spec in MODELS.items():
    entry = dict(n=len(ent), parameters=len(columns(spec)), covariates=spec)
    for ykey, ylab in (("xg", "xg_per_phase"), ("shot_phase", "shot_rate")):
        beta, cols, r2 = fit(ent, spec, ykey)
        boot = {c: [] for c in CONTRASTS}
        boot_coef = collections.defaultdict(list)
        for bs in boot_sets:
            try:
                b, _, _ = fit(bs, spec, ykey)
            except np.linalg.LinAlgError:
                continue
            for c, w in CONTRASTS.items():
                boot[c].append(contrast_value(b, cols, w))
            for j, c in enumerate(cols):
                boot_coef[c].append(float(b[j]))
        def ci(xs):
            return [round(float(np.percentile(xs, 5)), 4),
                    round(float(np.percentile(xs, 95)), 4)]
        entry[ylab] = dict(
            r2=round(r2, 4),
            contrasts={c: dict(diff=round(contrast_value(beta, cols, w), 4),
                               ci90_cluster=ci(boot[c]),
                               boot_share_positive=round(float(np.mean(np.array(boot[c]) > 0)), 3))
                       for c, w in CONTRASTS.items()},
            coefficients={c: dict(coef=round(float(beta[j]), 4), ci90_cluster=ci(boot_coef[c]))
                          for j, c in enumerate(cols)})
    out["models"][mname] = entry
    print(mname, "params", entry["parameters"],
          "xG主対照", entry["xg_per_phase"]["contrasts"][list(CONTRASTS)[0]],
          "シュート", entry["shot_rate"]["contrasts"][list(CONTRASTS)[0]], flush=True)

# チームを揃えた上でチーム別に同じ向きか（群×チームの生の差＋M2をチーム別に当てた感度）
out["by_team"] = {}
for t in ("ノジマ", "相手"):
    rs = [r for r in ent if r["team"] == t]
    out["by_team"][t] = dict(
        n=len(rs), overall=agg(rs),
        facing_among_fast=contrast_raw(rs, FF, FNF),
        facing_among_slow=contrast_raw(rs, SF, SNF),
        speed_among_forward=contrast_raw(rs, FF, SF),
        beleza_share=round(sum(r["beleza"] for r in rs) / len(rs), 4),
        beleza=agg([r for r in rs if r["beleza"]]),
        non_beleza=agg([r for r in rs if not r["beleza"]]))

# ---------------------------------------------------------------- 感度
def regroup(rs, speed_cut, angle_cut):
    cp = []
    for r in rs:
        fast, fw = r["entry_speed_ms"] > speed_cut, r["entry_facing_goal_deg"] <= angle_cut
        cp.append(dict(r, group=FF if fast and fw else FNF if fast else SF if fw else SNF))
    return cp

out["sensitivity"] = dict(thresholds={})
for lab, sc, ac in (("基準 4.5m/s・45度", 4.5, 45), ("速度4.0m/s・45度", 4.0, 45),
                   ("速度5.0m/s・45度", 5.0, 45), ("4.5m/s・向き30度", 4.5, 30),
                   ("4.5m/s・向き60度", 4.5, 60)):
    rs = regroup(ent, sc, ac)
    out["sensitivity"]["thresholds"][lab] = dict(
        groups={SHORT[g]: agg([r for r in rs if r["group"] == g]) for g in GROUPS},
        facing_among_fast=contrast_raw(rs, FF, FNF),
        speed_among_forward=contrast_raw(rs, FF, SF))

nonb = [r for r in ent if not r["beleza"]]
out["sensitivity"]["exclude_beleza_matches"] = dict(
    n=len(nonb), excluded_n=len(ent) - len(nonb),
    excluded=agg([r for r in ent if r["beleza"]]),
    groups={SHORT[g]: agg([r for r in nonb if r["group"] == g]) for g in GROUPS},
    facing_among_fast=contrast_raw(nonb, FF, FNF),
    facing_among_slow=contrast_raw(nonb, SF, SNF),
    speed_among_forward=contrast_raw(nonb, FF, SF))
# ベレーザ戦の寄与（進入者ありの中での局面・xGのシェア、チーム別）
out["sensitivity"]["beleza_contribution"] = {
    t: dict(n=sum(r["beleza"] for r in ent if r["team"] == t),
            n_total=sum(r["team"] == t for r in ent),
            xg=round(sum(r["xg"] for r in ent if r["team"] == t and r["beleza"]), 3),
            xg_total=round(sum(r["xg"] for r in ent if r["team"] == t), 3),
            ff=agg([r for r in ent if r["team"] == t and r["beleza"] and r["group"] == FF]),
            fnf=agg([r for r in ent if r["team"] == t and r["beleza"] and r["group"] == FNF]))
    for t in ("ノジマ", "相手")}
top3 = sorted(ent, key=lambda r: -r["xg"])[:3]
rest = [r for r in ent if r not in top3]
out["sensitivity"]["exclude_top3_xg_phases"] = dict(
    excluded=[dict(seq_id=r["seq_id"], team=r["team"], group=SHORT[r["group"]], xg=r["xg"],
                   edge=r["edge3"], reception=r["where_reception_region"], supply=r["supply4"])
              for r in top3],
    n=len(rest), facing_among_fast=contrast_raw(rest, FF, FNF),
    speed_among_forward=contrast_raw(rest, FF, SF))
loo = {}
for date in sorted(set(r["date"] for r in ent)):
    rs = [r for r in ent if r["date"] != date]
    c = contrast_raw(rs, FF, FNF)
    loo[date] = dict(n=len(rs), xg_diff=c["xg_diff"], shot_rate_diff=c["shot_rate_diff"],
                     opponent=next(r["opponent"] for r in ent if r["date"] == date))
out["sensitivity"]["leave_one_match_out"] = dict(
    per_match=loo,
    xg_diff_range=[min(v["xg_diff"] for v in loo.values()), max(v["xg_diff"] for v in loo.values())],
    shot_rate_diff_range=[min(v["shot_rate_diff"] for v in loo.values()),
                          max(v["shot_rate_diff"] for v in loo.values())])

# 速度と向きを1軸ずつ（合算）
out["single_axes"] = dict(
    speed_only=dict(
        fast=agg([r for r in ent if r["entry_speed_ms"] > 4.5]),
        slow=agg([r for r in ent if r["entry_speed_ms"] <= 4.5]),
        bands={v: agg([r for r in ent if r["how_speed"] == v])
               for v in ("静止〜歩き（2.0m/s未満）", "ジョグ〜走り（2.0〜4.5m/s）",
                         "高速で走行（4.5m/s超）")}),
    facing_only=dict(
        forward=agg([r for r in ent if r["entry_facing_goal_deg"] <= 45]),
        not_forward=agg([r for r in ent if r["entry_facing_goal_deg"] > 45]),
        bands={v: agg([r for r in ent if r["how_facing"] == v])
               for v in ("前向き（45度以内）", "横向き（45〜135度）", "後ろ向き（135度超）")}))

# 明細（再現用。元明細への参照キーと本脚本で付けた変数だけ）
out["records"] = [dict(seq_id=r["seq_id"], team=r["team"], date=r["date"], beleza=r["beleza"],
                       group=SHORT[r["group"]], edge3=r["edge3"], supply4=r["supply4"],
                       reception=r["where_reception_region"], goal_dist_m=r["goal_dist_m"],
                       transition3=r["transition3"], xg=r["xg"], shots=r["shots"],
                       goals=r["goals"]) for r in ent]

(BASE / "t20-hypothesis-e-pooled-2026-12-11.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(dict(groups=out["groups_pooled"], raw=out["raw_contrasts"],
                      single=out["single_axes"]), ensure_ascii=False, indent=1))

# ---------------------------------------------------------------- 図（既存T-20図の様式）
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
    if pathlib.Path(p).exists():
        font_manager.fontManager.addfont(p)
        plt.rcParams["font.family"] = "Noto Sans CJK JP"
        break
NAVY, TEAL, RUST, GREY, GOLD = "#1f3557", "#1b8a7a", "#c1553b", "#8a8f98", "#c49363"
ORDER = [SHORT[FF], SHORT[SF], SHORT[SNF], SHORT[FNF]]
COLS = {SHORT[FF]: TEAL, SHORT[SF]: "#7fb8ae", SHORT[SNF]: GREY, SHORT[FNF]: RUST}

fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.9))
fig.suptitle("T-20 仮説E 分離測定1 速度×向きの4群（両チーム合算・進入者あり261局面、"
             "9試合・オープンプレー）", fontsize=13, color=NAVY, weight="bold")
for ax, key, title, xlabel, fmt in (
        (axes[0], "xg_per", "xG／局面（合算261局面）", "xG／局面", "{:.4f}"),
        (axes[1], "shot_rate", "シュート到達率（合算261局面）", "シュートが1本以上あった局面の割合",
         "{:.1%}")):
    ys = list(range(len(ORDER)))[::-1]
    for y, g in zip(ys, ORDER):
        a = out["groups_pooled"][g]
        ax.barh(y, a[key], height=.58, color=COLS[g])
        ax.text(a[key] * 1.02, y, f"{fmt.format(a[key])}（n={a['n']}）", va="center", fontsize=9)
    ax.set_yticks(ys); ax.set_yticklabels(ORDER, fontsize=9.5)
    ax.set_title(title, fontsize=11); ax.set_xlabel(xlabel, fontsize=9); ax.margins(x=.34)
ax = axes[2]
ys = list(range(len(ORDER)))[::-1]
for y, g in zip(ys, ORDER):
    for j, (t, c) in enumerate((("ノジマ", TEAL), ("相手", RUST))):
        a = out["groups_by_team"][t][g]
        yy = y + (0.19 if j == 0 else -0.19)
        ax.barh(yy, a["xg_per"], height=.36, color=c, label=t if y == ys[0] else None)
        ax.text(a["xg_per"] * 1.02 + .002, yy, f"{a['xg_per']:.3f}（n={a['n']}）",
                va="center", fontsize=8.5)
ax.set_yticks(ys); ax.set_yticklabels(ORDER, fontsize=9.5)
ax.set_title("チーム別 xG／局面（ノジマ167／相手94局面）", fontsize=11)
ax.set_xlabel("xG／局面", fontsize=9); ax.margins(x=.36)
ax.legend(fontsize=9, loc="lower right", frameon=False)
for ax in axes:
    ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="x", alpha=.18)
fig.tight_layout(rect=(0, 0, 1, .92))
fig.savefig(BASE / "t20-hypothesis-e-pooled-2026-12-11-fig1.png", dpi=170)
plt.close(fig)

# 図2: 段階調整で主対照がどう動くか（90%区間つき）＋層別の標準化した差
MAIN = list(CONTRASTS)[0]
MODEL_LAB = {"M0 群のみ": "M0 群のみ",
             "M1 ＋チーム・始まり方・守備の配置": "M1 ＋チーム・始まり方\n・守備の配置",
             "M2 ＋進入した線・供給の種類": "M2 ＋線・供給の種類",
             "M3 ＋受けた場所（経路まで揃える感度）": "M3 ＋受けた場所\n（経路まで揃える）",
             "M3b 受けた場所の代わりにゴールまでの距離": "M3b 距離で代用",
             "M4 M3＋入口からの時間（全部入り）": "M4 ＋入口からの時間\n（全部入り）"}
fig, axes = plt.subplots(1, 3, figsize=(14.5, 5.2))
fig.suptitle("T-20 仮説E 分離測定2 「走って前向き」58局面 対「走って前向きでない」83局面の差"
             "（分母261局面、横線は試合×チーム18組の90%区間）",
             fontsize=12.5, color=NAVY, weight="bold")
for ax, ykey, title, xlabel in (
        (axes[0], "xg_per_phase", "段階調整：xG／局面の差", "xG／局面の差"),
        (axes[1], "shot_rate", "段階調整：シュート到達率の差", "シュート到達率の差")):
    names = list(MODELS)
    ys = list(range(len(names)))[::-1]
    for y, m in zip(ys, names):
        c = out["models"][m][ykey]["contrasts"][MAIN]
        ax.errorbar(c["diff"], y, xerr=[[c["diff"] - c["ci90_cluster"][0]],
                                        [c["ci90_cluster"][1] - c["diff"]]],
                    fmt="o", color=TEAL if m.split()[0] in ("M0","M1","M2") else GOLD,
                    ecolor=GREY, capsize=4, markersize=7)
        ax.text(c["ci90_cluster"][1] + abs(c["ci90_cluster"][1]) * .06 + .004, y,
                f"{c['diff']:+.3f}", va="center", fontsize=9)
    ax.axvline(0, color=RUST, lw=1.2, ls="--")
    ax.set_yticks(ys); ax.set_yticklabels([MODEL_LAB[m] for m in names], fontsize=9)
    ax.set_title(title, fontsize=11); ax.set_xlabel(xlabel, fontsize=9); ax.margins(x=.22)
ax = axes[2]
labs = [c[1] for c in CONFOUNDERS]
raw = out["raw_contrasts"]["facing_among_fast"]["xg_diff"]
ys = list(range(len(labs) + 1))[::-1]
ax.barh(ys[0], raw, height=.58, color=NAVY)
ax.text(raw * 1.02, ys[0], f"{raw:+.4f}（n=141）", va="center", fontsize=8.5)
for y, lab in zip(ys[1:], labs):
    s = out["strata"][lab]["standardized_ff_vs_running_not_forward"]
    ax.barh(y, s["xg"]["diff"], height=.58, color=TEAL)
    ax.text(max(s["xg"]["diff"], 0) * 1.02 + .002, y,
            f"{s['xg']['diff']:+.4f}（n={s['n_used']}）", va="center", fontsize=8.5)
ax.axvline(0, color=RUST, lw=1.2, ls="--")
ax.set_yticks(ys); ax.set_yticklabels(["揃えない（生の差）"] + labs, fontsize=8.5)
ax.set_title("1つずつ層の構成をそろえた xG／局面の差", fontsize=11)
ax.set_xlabel("xG／局面の差（58局面 対 83局面）", fontsize=9); ax.margins(x=.38)
for ax in axes:
    ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="x", alpha=.18)
fig.tight_layout(rect=(0, 0, 1, .92))
fig.savefig(BASE / "t20-hypothesis-e-pooled-2026-12-11-fig2.png", dpi=170)
plt.close(fig)
print("figures done")

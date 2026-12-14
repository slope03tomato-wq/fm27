#!/usr/bin/env python3
"""T-20 供給時点の決まり方（2026-12-11ユーザー承認、決定C維持＝設定変更・試行なし）。

問い: 供給（パス/クロス）を蹴った瞬間に測れる量だけで、進入時（ボールが
ペナルティエリアの線を越えたフレーム）に進入者が (a) 走って前向き
（4.5m/s超 かつ 身体の向きがゴール中央への方向と45度以内）になるか、
(b) 進入時点のゴール角度が20度以上になるか、(c) 進入角度そのもの、が
どれだけ予測できるか。

結果を見る前に固定した設計:
- 母数1（受け手が特定できる版）: 両チーム合算の進入者あり261局面のうち
  パス・クロスで入った局面。運びは供給の瞬間が存在しないため別区分として
  本数と内訳のみ併記し、混ぜない。スローインは蹴った瞬間が無いため除外し本数を明記。
  留保: 受け手の同定（receiverId）自体は供給が通った後の情報であり、
  母数1は「通った供給」への条件付けである。説明変数の値はすべて蹴った
  瞬間以前の量に限るが、誰を測るかは結果で決まっている。
- 母数2（分母を戻した版）: エリア到達585局面のうち、最初の進入がパス・クロスの
  飛行中に起きた局面全部（受け手なし＝通らなかった供給を含む）。受け手を
  同定しない説明変数（蹴った場所・種類・味方と守備の配置の集約量）だけで、
  結末3区分（通って走って前向き／通ったがそれ以外／通らなかった）を測る。
  戻せない分: エリアへ届く前に遮断された供給は「エリアへ入れる狙いだったか」を
  データから一意に決められないため含めない。したがって母数2も
  「ボールがエリアの線まで届いた供給」への条件付けが残る。
- 説明変数に入れない量（結果・実現値）: 供給の軌跡終点とそれから作る前方リード、
  着地点への近さ、飛行時間・供給の速さ・弾道の最高点、進入した線、受けた場所、
  通ったかどうか。蹴ってから進入までの秒数は文脈の記述と感度の層別にのみ使い、
  予測の説明変数には入れない（進入がいつ起きるかは蹴った瞬間には決まっていない）。
- 母数1の説明変数（すべて蹴った瞬間。受け手の直前0.5秒の移動は過去の量）:
  簡潔形 = 受け手の速度・身体の向き（ゴール中央への角度、度）・ゴール角度・
           ゴール中央までの距離（角度と距離は併記し、距離を落とさない）
  全部入り = 簡潔形 + 直前0.5秒のゴール方向への移動速度・中央へ寄る移動速度 +
           クロスかどうか・蹴った場所の|lx|・蹴った場所の深さ・
           受け手への最寄り守備者（GK除く）・エリア内の守備側人数（GK除く）
- 母数2の説明変数: クロスかどうか・蹴った場所の|lx|・深さ・
  走って前向きの味方（出し手とGKを除くフィールド選手）の人数・
  エリア内の味方人数・エリア内の守備側人数・守備ラインの高さ
  （GK除く4人目に深い守備者のゴールラインからの距離）・
  深さ30m以内の味方のゴール角度の最大値。
- 評価は標本内の当てはまりではなく、試合×チームを1組ずつ抜く交差検証
  （抜いた組は学習に一切使わない）。二値はリッジ罰則つきロジスティック回帰
  （罰則は標準化後の係数に1.0、切片は罰則なし。結果を見て調整しない）で
  AUC・Brier（予測確率と実現0/1の平均2乗誤差、小さいほど良い）を、
  基準（学習側の全体割合を一律に予測）と比較する。連続量はリッジ回帰で
  平均絶対誤差と、基準（学習側の平均）に対する2乗誤差の削減率を出す。
  あわせて素朴な持続予測（蹴った瞬間にすでに走って前向きか／角度帯のままか）の
  混同表を分母つきで出す。帯の境界はFORMAT.md第9節14項の既定
  （10度未満／10度以上20度未満／20度以上）で、結果を見て動かさない。
- ゴール角度は fmlens_metrics.goal_angle_deg（第9節14項）。位置指標は
  ゴール中央までの距離を常に併記する。
- 予測できることと、指示で増やしたときの見返りは別である。介入の見返りは
  本測定では出ない。

抽出は t20-opponent-contrast-2026-12-11.py の extract_entries を定義不変で
再実行し（内部参照のみ追加、理由測定と同一パッチ）、585局面・進入者261局面と
主要フィールド、進入角度（角度測定JSONの261件）の一致を照合し、不一致なら停止する。
出力: t20-supply-time-prediction-2026-12-11.json ＋ -fig1.png / -fig2.png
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
from fmlens_metrics import goal_angle_deg  # noqa: E402

_src = (BASE / "t20-opponent-contrast-2026-12-11.py").read_text(encoding="utf-8")
_head, _sep, _ = _src.partition("\n# ------------------------------------------------------------ 全試合\n")
assert _sep
_old = "        records.append(rec)\n    return records, ft_rows, dict(diag)"
_new = ('        rec.update(_k=k, _halfL=halfL, _a=a, _ob=ob,\n'
        '                   _supply_i=(e["_i"] if e is not None else None))\n'
        "        records.append(rec)\n    return records, ft_rows, dict(diag)")
assert _head.count(_old) == 1
G = {"__file__": str(BASE / "t20-opponent-contrast-2026-12-11.py"), "__name__": "t20_opp_head"}
exec(compile(_head.replace(_old, _new), "t20-opponent-contrast(head+refs)", "exec"), G)
B, Match, View = G["B"], G["Match"], G["View"]
extract_entries, angle_between, in_box = G["extract_entries"], G["angle_between"], G["in_box"]

FAST, FWD = 4.5, 45.0


def band(a):
    return "10度未満" if a < 10 else "10度以上20度未満" if a < 20 else "20度以上"


def kick_state(M, team, r):
    """蹴った瞬間（と直前0.5秒）の量だけを足す。軌跡・着地点・飛行は読まない。"""
    V = View(M, team)
    halfL, i = r["_halfL"], r["_supply_i"]
    kf = M.frames[i]
    rf, plist = V.players_at(kf["tick"])
    own = [p for p in plist if p["team"] == team]
    dfn = [p for p in plist if p["team"] == V.def_team]
    dfield = [p for p in dfn if p["slot"] != V.gk_def]
    ofield = [p for p in own if p["slot"] != V.gk_own]

    def state(p):
        u = V.body_vector(rf["period"], p["angle"])
        deg = angle_between(u, (0 - p["lx"], halfL - p["ay"]))
        depth = halfL - p["ay"]
        return dict(lx=round(p["lx"], 2), depth_m=round(depth, 2),
                    speed_ms=p["speed_ms"], facing_deg=deg,
                    angle_deg=round(goal_angle_deg(p["lx"], depth), 2),
                    goal_dist_m=round(math.hypot(p["lx"], depth), 2),
                    fast_forward=bool((p["speed_ms"] or 0) > FAST and (deg or 999) <= FWD),
                    in_box=bool(in_box(p["lx"], p["ay"], halfL)))

    depths = sorted(halfL - p["ay"] for p in dfield)
    mates = [p for p in ofield if p["pid"] != r.get("supplier_pid")]
    mst = [state(p) for p in mates]
    near_goal = [s["angle_deg"] for s in mst if 0 <= s["depth_m"] <= 30]
    r.update(
        kick_cross=1 if r["what_choice"] == "クロス" else 0,
        kick_abs_lx=abs(r["kick_lx"]),
        kick_n_ff_mates=sum(s["fast_forward"] for s in mst),
        kick_n_own_box=sum(s["in_box"] for s in mst),
        kick_n_def_box=sum(1 for p in dfield if in_box(p["lx"], p["ay"], halfL)),
        kick_line_depth_m=round(depths[3], 2) if len(depths) >= 4 else None,
        kick_max_mate_angle=max(near_goal) if near_goal else 0.0,
    )
    recv = next((p for p in plist if p["pid"] == r.get("entrant_pid")), None)
    if recv is None:
        return r
    s = state(recv)
    r.update({f"kick_recv_{k}": v for k, v in s.items()})
    r["kick_recv_nearest_def_m"] = round(
        min(math.hypot(p["lx"] - recv["lx"], p["ay"] - recv["ay"]) for p in dfield), 2)
    # 直前0.5秒の移動（過去の量。同じピリオドの2フレーム前）
    r["kick_recv_prior_goal_ms"] = r["kick_recv_prior_center_ms"] = None
    j = i - 2
    if j >= 0 and M.frames[j]["per"] == kf["per"]:
        secs = (kf["dt"] - M.frames[j]["dt"]) / 4
        _, pl0 = V.players_at(M.frames[j]["tick"])
        p0 = next((p for p in pl0 if p["pid"] == recv["pid"]), None)
        if p0 is not None and secs > 0:
            r["kick_recv_prior_goal_ms"] = round((recv["ay"] - p0["ay"]) / secs, 2)
            r["kick_recv_prior_center_ms"] = round(
                (abs(p0["lx"]) - abs(recv["lx"])) / secs, 2)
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
            if r["_supply_i"] is not None and r["what_choice"] in ("パス", "クロス"):
                kick_state(M, team, r)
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
              "entrant_pid", "entry_speed_ms", "entry_facing_goal_deg"):
        if r.get(f) != o.get(f):
            _mm[f] += 1
assert not _mm, dict(_mm)

for r in ent:
    r["entry_angle_deg"] = round(goal_angle_deg(r["entry_lx"], r["entry_depth_m"]), 2)
    r["entry_goal_dist_m"] = round(math.hypot(r["entry_lx"], r["entry_depth_m"]), 2)
    r["entry_ff"] = bool(r["entry_speed_ms"] > FAST and r["entry_facing_goal_deg"] <= FWD)
    r["entry_angle20"] = r["entry_angle_deg"] >= 20
_ga = json.loads((BASE / "t20-hypothesis-e-goal-angle-2026-12-11.json").read_text(encoding="utf-8"))
_ga_by = {r["seq_id"]: r for r in _ga["records"]}
_bad = [r["seq_id"] for r in _base(ent)
        if abs(r["entry_angle_deg"] - _ga_by[r["seq_id"]]["entry_angle_deg"]) > 0.05]
assert not _bad, _bad[:5]
assert sum(r["entry_ff"] for r in _base(ent)) == 58 and sum(r["entry_angle20"] for r in _base(ent)) == 52  # Q-132
print("REPRO OK 585局面・進入者261・進入角度261件一致・走って前向き58・20度以上52")

supply_ent = [r for r in ent if r["what_choice"] in ("パス", "クロス")]
carry = [r for r in ent if r["what_choice"] == "運び"]
throw = [r for r in ent if r["what_choice"] == "スローイン"]
all_supply = [r for r in rows if r["what_choice"] in ("パス", "クロス")
              and r.get("kick_cross") is not None]
for r in all_supply:
    r["completed"] = r.get("entrant_pid") is not None and r.get("how_speed_x_facing") is not None
    r["outcome3"] = ("通って走って前向き" if r["completed"] and r.get("entry_ff")
                     else "通ったがそれ以外" if r["completed"] else "通らなかった")

# ---------------------------------------------------------------- 予測の部品
def design(rs, feats):
    return np.array([[float(r[f]) for f in feats] for r in rs], dtype=float)


def _std(Xtr, Xte):
    mu, sd = Xtr.mean(0), Xtr.std(0)
    sd = np.where(sd < 1e-9, 1.0, sd)
    return (Xtr - mu) / sd, (Xte - mu) / sd


def fit_logistic(X, y, lam=1.0, iters=200):
    X = np.column_stack([np.ones(len(X)), X]); b = np.zeros(X.shape[1])
    P = np.diag([0.0] + [lam] * (X.shape[1] - 1))
    for _ in range(iters):
        p = 1 / (1 + np.exp(-np.clip(X @ b, -30, 30)))
        W = np.clip(p * (1 - p), 1e-6, None)
        H = X.T @ (X * W[:, None]) + P + 1e-8 * np.eye(X.shape[1])
        step = np.linalg.solve(H, X.T @ (y - p) - P @ b)
        b += step
        if np.max(np.abs(step)) < 1e-9:
            break
    return b


def auc(y, p):
    pos, neg = p[y == 1], p[y == 0]
    if not len(pos) or not len(neg):
        return None
    return round(float(np.mean([(a > neg).mean() + 0.5 * (a == neg).mean() for a in pos])), 3)


def cv_binary(rs, feats, key):
    """試合×チームを1組ずつ抜く交差検証。欠損のある局面は分母から外し本数を返す。"""
    use = [r for r in rs if all(r.get(f) is not None for f in feats)]
    groups = sorted({(r["date"], r["team"]) for r in use})
    pred, base = {}, {}
    for g in groups:
        tr = [r for r in use if (r["date"], r["team"]) != g]
        te = [r for r in use if (r["date"], r["team"]) == g]
        y = np.array([1.0 if r[key] else 0.0 for r in tr])
        Xtr, Xte = _std(design(tr, feats), design(te, feats))
        b = fit_logistic(Xtr, y)
        p = 1 / (1 + np.exp(-np.clip(np.column_stack([np.ones(len(te)), Xte]) @ b, -30, 30)))
        for r, v in zip(te, p):
            pred[r["seq_id"]] = float(v); base[r["seq_id"]] = float(y.mean())
    y = np.array([1.0 if r[key] else 0.0 for r in use])
    p = np.array([pred[r["seq_id"]] for r in use]); q = np.array([base[r["seq_id"]] for r in use])
    return dict(n=len(use), events=int(y.sum()), rate=round(float(y.mean()), 3),
                dropped_missing=len(rs) - len(use), groups=len(groups),
                auc=auc(y, p), brier=round(float(np.mean((p - y) ** 2)), 4),
                brier_base=round(float(np.mean((q - y) ** 2)), 4),
                brier_reduction_pct=round(100 * (1 - np.mean((p - y) ** 2) / np.mean((q - y) ** 2)), 1),
                features=feats), {r["seq_id"]: round(pred[r["seq_id"]], 3) for r in use}


def cv_continuous(rs, feats, key, lam=1.0):
    use = [r for r in rs if all(r.get(f) is not None for f in feats)]
    groups = sorted({(r["date"], r["team"]) for r in use})
    pred, base = {}, {}
    for g in groups:
        tr = [r for r in use if (r["date"], r["team"]) != g]
        te = [r for r in use if (r["date"], r["team"]) == g]
        y = np.array([float(r[key]) for r in tr])
        Xtr, Xte = _std(design(tr, feats), design(te, feats))
        Xtr = np.column_stack([np.ones(len(tr)), Xtr]); Xte = np.column_stack([np.ones(len(te)), Xte])
        P = np.diag([0.0] + [lam] * (Xtr.shape[1] - 1))
        b = np.linalg.solve(Xtr.T @ Xtr + P, Xtr.T @ y)
        for r, v in zip(te, Xte @ b):
            pred[r["seq_id"]] = float(v); base[r["seq_id"]] = float(y.mean())
    y = np.array([float(r[key]) for r in use])
    p = np.array([pred[r["seq_id"]] for r in use]); q = np.array([base[r["seq_id"]] for r in use])
    return dict(n=len(use), dropped_missing=len(rs) - len(use), groups=len(groups),
                mae=round(float(np.mean(np.abs(p - y))), 2),
                mae_base=round(float(np.mean(np.abs(q - y))), 2),
                mse_reduction_pct=round(100 * (1 - np.mean((p - y) ** 2) / np.mean((q - y) ** 2)), 1),
                corr=round(float(np.corrcoef(p, y)[0, 1]), 3), features=feats)


def confusion(rs, pred_key, true_key):
    tp = sum(1 for r in rs if r[pred_key] and r[true_key])
    fp = sum(1 for r in rs if r[pred_key] and not r[true_key])
    fn = sum(1 for r in rs if not r[pred_key] and r[true_key])
    tn = sum(1 for r in rs if not r[pred_key] and not r[true_key])
    return dict(n=len(rs), pred_yes=tp + fp, true_yes=tp + fn, tp=tp, fp=fp, fn=fn, tn=tn,
                precision=f"{tp}/{tp+fp}" if tp + fp else None,
                recall=f"{tp}/{tp+fn}" if tp + fn else None,
                rate_if_pred_yes=round(tp / (tp + fp), 3) if tp + fp else None,
                rate_if_pred_no=round(fn / (fn + tn), 3) if fn + tn else None,
                accuracy=round((tp + tn) / len(rs), 3))


def summ(rs):
    return dict(n=len(rs),
                ff=sum(bool(r.get("entry_ff")) for r in rs),
                angle20=sum(bool(r.get("entry_angle20")) for r in rs),
                xg_per=round(st.mean([r["xg"] for r in rs]), 4) if rs else None)


SIMPLE = ["kick_recv_speed_ms", "kick_recv_facing_deg", "kick_recv_angle_deg",
          "kick_recv_goal_dist_m"]
FULL = SIMPLE + ["kick_recv_prior_goal_ms", "kick_recv_prior_center_ms", "kick_cross",
                 "kick_abs_lx", "kick_depth_m", "kick_recv_nearest_def_m", "kick_n_def_box"]
AGNOSTIC = ["kick_cross", "kick_abs_lx", "kick_depth_m", "kick_n_ff_mates",
            "kick_n_own_box", "kick_n_def_box", "kick_line_depth_m", "kick_max_mate_angle"]

for r in supply_ent:
    r["kick_ff"] = bool(r["kick_recv_fast_forward"])
    r["kick_angle20"] = r["kick_recv_angle_deg"] >= 20
    r["kick_fast"] = (r["kick_recv_speed_ms"] or 0) > FAST
    r["kick_fwd"] = (r["kick_recv_facing_deg"] or 999) <= FWD

models, preds = {}, {}
for name, key in (("entry_ff", "entry_ff"), ("entry_angle20", "entry_angle20")):
    for lab, feats in (("簡潔形", SIMPLE), ("全部入り", FULL)):
        models[f"{name}_{lab}"], p = cv_binary(supply_ent, feats, key)
        if lab == "全部入り":
            preds[name] = p
models["entry_angle_簡潔形"] = cv_continuous(supply_ent, SIMPLE, "entry_angle_deg")
models["entry_angle_全部入り"] = cv_continuous(supply_ent, FULL, "entry_angle_deg")
models["entry_angle_持続のみ"] = cv_continuous(supply_ent, ["kick_recv_angle_deg"], "entry_angle_deg")
for r in all_supply:
    r["completed_ff"] = r["outcome3"] == "通って走って前向き"
    r["completed_angle20"] = bool(r["completed"] and r.get("entry_angle20"))
for key in ("completed", "completed_ff", "completed_angle20"):
    models[f"母数2_{key}"], _ = cv_binary(all_supply, AGNOSTIC, key)

# 探索的な内訳（主判定の後。境界・説明変数の組は主測定の部分集合で、新しい境界は作らない）
for lab, feats in (("簡潔形+直前0.5秒の移動", SIMPLE + ["kick_recv_prior_goal_ms", "kick_recv_prior_center_ms"]),
                   ("簡潔形+供給と守備の文脈", SIMPLE + ["kick_cross", "kick_abs_lx", "kick_depth_m",
                                                         "kick_recv_nearest_def_m", "kick_n_def_box"])):
    models[f"探索_entry_ff_{lab}"], _ = cv_binary(supply_ent, feats, "entry_ff")
_lost = [r for r in supply_ent if r["kick_ff"] and not r["entry_ff"]]
_gained = [r for r in supply_ent if not r["kick_ff"] and r["entry_ff"]]
diagnostics = dict(
    ff_lost=dict(n=len(_lost),
                 speed_only=sum(1 for r in _lost if r["entry_speed_ms"] <= FAST and r["entry_facing_goal_deg"] <= FWD),
                 facing_only=sum(1 for r in _lost if r["entry_speed_ms"] > FAST and r["entry_facing_goal_deg"] > FWD),
                 both=sum(1 for r in _lost if r["entry_speed_ms"] <= FAST and r["entry_facing_goal_deg"] > FWD)),
    ff_gained=dict(n=len(_gained), kick_states=dict(collections.Counter(
        ("走って前向きでない" if r["kick_fast"] else "走らず前向き" if r["kick_fwd"]
         else "走らず前向きでない") for r in _gained))),
    recv_at_kick=dict(in_box=sum(bool(r["kick_recv_in_box"]) for r in supply_ent),
                      in_box_and_angle20=sum(1 for r in supply_ent if r["kick_recv_in_box"] and r["entry_angle20"]),
                      angle20_n=sum(r["entry_angle20"] for r in supply_ent),
                      depth_median=round(st.median([r["kick_recv_depth_m"] for r in supply_ent]),1),
                      depth_median_angle20=round(st.median([r["kick_recv_depth_m"] for r in supply_ent if r["entry_angle20"]]),1),
                      dist_median_angle20=round(st.median([r["kick_recv_goal_dist_m"] for r in supply_ent if r["entry_angle20"]]),1)),
    completion_by_kind={k: dict(n=len(rs), completed=sum(r["completed"] for r in rs))
                        for k in ("パス","クロス") if (rs:=[r for r in all_supply if r["what_choice"]==k])})

secs = [r["supply_seconds_before_entry"] for r in supply_ent
        if r.get("supply_seconds_before_entry") is not None]
def by(rs, keyfn, order):
    return {o: summ([r for r in rs if keyfn(r) == o]) for o in order
            if any(keyfn(r) == o for r in rs)}

out = dict(
    title="T-20 供給時点で、走って前向きになるか・進入角度がどれだけ決まっているか（2026-12-11、決定C維持）",
    population=dict(
        entries=len(rows), entrant=len(ent), supply_entrant=len(supply_ent),
        supply_by_kind=dict(collections.Counter(r["what_choice"] for r in supply_ent)),
        supply_by_team=dict(collections.Counter(r["team"] for r in supply_ent)),
        carry=summ(carry), carry_groups=dict(collections.Counter(r["how_speed_x_facing"] for r in carry)),
        throw_n=len(throw),
        all_supply=len(all_supply),
        all_supply_by_kind=dict(collections.Counter(r["what_choice"] for r in all_supply)),
        all_supply_outcome3=dict(collections.Counter(r["outcome3"] for r in all_supply)),
        all_supply_by_team={t: dict(collections.Counter(r["outcome3"] for r in all_supply if r["team"] == t))
                            for t in ("ノジマ", "相手")},
        not_supply_entries=len(rows) - len(all_supply),
        kick_to_entry_s=dict(n=len(secs), median=round(st.median(secs), 2),
                             q1=round(sorted(secs)[len(secs)//4], 2),
                             q3=round(sorted(secs)[3*len(secs)//4], 2),
                             max=max(secs), le1=sum(s <= 1 for s in secs),
                             gt2=sum(s > 2 for s in secs))),
    persistence=dict(
        ff=confusion(supply_ent, "kick_ff", "entry_ff"),
        ff_by_kick_state=by(supply_ent, lambda r: ("走って前向き" if r["kick_ff"] else
                            "走って前向きでない" if r["kick_fast"] else
                            "走らず前向き" if r["kick_fwd"] else "走らず前向きでない"),
                            ["走って前向き", "走って前向きでない", "走らず前向き", "走らず前向きでない"]),
        ff_by_kind={k: confusion([r for r in supply_ent if r["what_choice"] == k], "kick_ff", "entry_ff")
                    for k in ("パス", "クロス")},
        ff_by_team={t: confusion([r for r in supply_ent if r["team"] == t], "kick_ff", "entry_ff")
                    for t in ("ノジマ", "相手")},
        ff_by_flight_sensitivity={  # 飛行秒数は事後の層別（説明変数ではない）
            lab: confusion(rs, "kick_ff", "entry_ff") for lab, rs in (
                ("蹴ってから進入まで1秒以内", [r for r in supply_ent if (r["supply_seconds_before_entry"] if r.get("supply_seconds_before_entry") is not None else 9) <= 1]),
                ("1秒超2秒以内", [r for r in supply_ent if 1 < (r["supply_seconds_before_entry"] if r.get("supply_seconds_before_entry") is not None else 9) <= 2]),
                ("2秒超", [r for r in supply_ent if (r["supply_seconds_before_entry"] or 0) > 2])) if rs},
        angle20=confusion(supply_ent, "kick_angle20", "entry_angle20"),
        angle_bands={b: dict(summ([r for r in supply_ent if band(r["kick_recv_angle_deg"]) == b]),
                             entry_bands=dict(collections.Counter(
                                 band(r["entry_angle_deg"]) for r in supply_ent
                                 if band(r["kick_recv_angle_deg"]) == b)),
                             entry_angle_median=round(st.median(
                                 [r["entry_angle_deg"] for r in supply_ent
                                  if band(r["kick_recv_angle_deg"]) == b]), 1) if any(
                                 band(r["kick_recv_angle_deg"]) == b for r in supply_ent) else None,
                             entry_dist_median=round(st.median(
                                 [r["entry_goal_dist_m"] for r in supply_ent
                                  if band(r["kick_recv_angle_deg"]) == b]), 1) if any(
                                 band(r["kick_recv_angle_deg"]) == b for r in supply_ent) else None)
                     for b in ("10度未満", "10度以上20度未満", "20度以上")},
        angle_corr=round(float(np.corrcoef([r["kick_recv_angle_deg"] for r in supply_ent],
                                           [r["entry_angle_deg"] for r in supply_ent])[0, 1]), 3),
        angle_mae_persistence=round(st.mean([abs(r["entry_angle_deg"] - r["kick_recv_angle_deg"])
                                             for r in supply_ent]), 2),
        dist_medians=dict(kick=round(st.median([r["kick_recv_goal_dist_m"] for r in supply_ent]), 1),
                          entry=round(st.median([r["entry_goal_dist_m"] for r in supply_ent]), 1),
                          kick_angle=round(st.median([r["kick_recv_angle_deg"] for r in supply_ent]), 1),
                          entry_angle=round(st.median([r["entry_angle_deg"] for r in supply_ent]), 1))),
    models_cv=models,
    diagnostics_exploratory=diagnostics,
    denominator2=dict(
        by_kind_lane={f"{k}・{l}": dict(n=len(rs), **{o: sum(r["outcome3"] == o for r in rs)
                        for o in ("通って走って前向き", "通ったがそれ以外", "通らなかった")},
                        angle20=sum(r["completed_angle20"] for r in rs))
                      for k in ("パス", "クロス") for l in ("中央", "ハーフスペース", "ワイド")
                      if (rs := [r for r in all_supply if r["what_choice"] == k and r["kick_lane"] == l])},
        by_ff_mates={lab: dict(n=len(rs), completed=sum(r["completed"] for r in rs),
                               completed_ff=sum(r["completed_ff"] for r in rs),
                               completed_angle20=sum(r["completed_angle20"] for r in rs))
                     for lab, rs in (("走って前向きの味方0人", [r for r in all_supply if r["kick_n_ff_mates"] == 0]),
                                     ("1人", [r for r in all_supply if r["kick_n_ff_mates"] == 1]),
                                     ("2人以上", [r for r in all_supply if r["kick_n_ff_mates"] >= 2]))},
        by_max_mate_angle={b: dict(n=len(rs), completed=sum(r["completed"] for r in rs),
                                   completed_ff=sum(r["completed_ff"] for r in rs),
                                   completed_angle20=sum(r["completed_angle20"] for r in rs))
                           for b in ("10度未満", "10度以上20度未満", "20度以上")
                           if (rs := [r for r in all_supply if band(r["kick_max_mate_angle"]) == b])}),
    records=[{k: r.get(k) for k in (
        "seq_id", "date", "team", "opponent", "what_choice", "kick_lane", "kick_lx",
        "kick_depth_m", "supply_seconds_before_entry", "entry_ff", "entry_angle_deg",
        "entry_goal_dist_m", "entry_speed_ms", "entry_facing_goal_deg", "xg",
        "kick_recv_speed_ms", "kick_recv_facing_deg", "kick_recv_angle_deg",
        "kick_recv_goal_dist_m", "kick_recv_lx", "kick_recv_depth_m",
        "kick_recv_prior_goal_ms", "kick_recv_prior_center_ms",
        "kick_recv_nearest_def_m", "kick_n_def_box", "kick_n_ff_mates")}
        | {"cv_p_ff": preds.get("entry_ff", {}).get(r["seq_id"]),
           "cv_p_angle20": preds.get("entry_angle20", {}).get(r["seq_id"])}
        for r in supply_ent],
    records_denominator2=[{k: r.get(k) for k in (
        "seq_id", "date", "team", "what_choice", "kick_lane", "kick_lx", "kick_depth_m",
        "kick_n_ff_mates", "kick_n_own_box", "kick_n_def_box", "kick_line_depth_m",
        "kick_max_mate_angle", "outcome3", "completed_angle20", "xg")} for r in all_supply],
)
(BASE / "t20-supply-time-prediction-2026-12-11.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: out[k] for k in ("population", "persistence", "models_cv", "diagnostics_exploratory", "denominator2")},
                 ensure_ascii=False, indent=1))

# ---------------------------------------------------------------- 図
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
    if pathlib.Path(p).exists():
        font_manager.fontManager.addfont(p); plt.rcParams["font.family"] = "Noto Sans CJK JP"
NAVY, RED, TEAL, GREY = "#1b3a5c", "#c0392b", "#1a7f7a", "#8a8f98"
P = out["persistence"]; n1 = len(supply_ent)

fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.2), gridspec_kw=dict(width_ratios=[1, 1.15]))
fig.suptitle(f"供給を蹴った瞬間に、進入時の体勢と角度はどれだけ決まっているか"
             f"（通ったパス・クロス{n1}局面、両チーム合算）", fontsize=12, color=NAVY, weight="bold")
ax = axes[0]
states = list(P["ff_by_kick_state"].items())
ys = range(len(states))[::-1]
for y, (lab, d) in zip(ys, states):
    ax.barh(y, 100 * d["ff"] / d["n"], color=RED if lab == "走って前向き" else NAVY, height=.58)
    ax.text(100 * d["ff"] / d["n"] + 1.5, y, f"{d['ff']}/{d['n']}局面・{100*d['ff']/d['n']:.0f}%",
            va="center", fontsize=10)
ax.set_yticks(list(ys)); ax.set_yticklabels([s[0] for s in states], fontsize=10)
ax.set_xlim(0, 118); ax.set_xlabel("進入時に走って前向きだった割合（%）", fontsize=9.5)
ax.set_title("蹴った瞬間の受け手の体勢 → 進入時の体勢", fontsize=11)
ax.grid(axis="x", alpha=.25)
ax = axes[1]
for rs, c, lab, mk in (([r for r in supply_ent if r["entry_ff"]], RED, "進入時に走って前向き", "o"),
                       ([r for r in supply_ent if not r["entry_ff"]], GREY, "それ以外", "s")):
    ax.scatter([r["kick_recv_angle_deg"] for r in rs], [r["entry_angle_deg"] for r in rs],
               s=34, c=c, alpha=.78, marker=mk, label=f"{lab}（{len(rs)}局面）", edgecolors="white", linewidths=.5)
lim = 55.0
_out = [r for r in supply_ent if r["kick_recv_angle_deg"] > lim or r["entry_angle_deg"] > lim]
if _out:
    ax.text(.97, .94, "範囲外 " + "、".join(
        f"{r['kick_recv_angle_deg']:.0f}度→{r['entry_angle_deg']:.0f}度" for r in _out)
        + f"（{len(_out)}局面）", transform=ax.transAxes, ha="right", fontsize=8.5, color="#555")
ax.plot([0, lim], [0, lim], color=NAVY, lw=1, ls="--", label="角度が変わらない線")
for v in (10, 20):
    ax.axhline(v, color=TEAL, lw=.8, ls=":"); ax.axvline(v, color=TEAL, lw=.8, ls=":")
ax.set_xlim(0, lim); ax.set_ylim(0, lim)
ax.set_xlabel("蹴った瞬間の受け手のゴール角度（度）", fontsize=9.5)
ax.set_ylabel("進入時点のゴール角度（度）", fontsize=9.5)
ax.set_title("ゴール角度は蹴った瞬間から進入までどう動くか", fontsize=11)
ax.legend(fontsize=8.5, loc="upper left"); ax.grid(alpha=.2)
fig.tight_layout(rect=(0, 0, 1, .93))
fig.savefig(BASE / "t20-supply-time-prediction-2026-12-11-fig1.png", dpi=170)
plt.close(fig)

fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.2), gridspec_kw=dict(width_ratios=[1.25, 1]))
fig.suptitle(f"分母を通らなかった供給まで戻すと（エリアの線まで届いたパス・クロス{len(all_supply)}本）",
             fontsize=12, color=NAVY, weight="bold")
ax = axes[0]
items = list(out["denominator2"]["by_kind_lane"].items())
ys = list(range(len(items)))[::-1]
for y, (lab, d) in zip(ys, items):
    left = 0
    for o, c in (("通って走って前向き", RED), ("通ったがそれ以外", TEAL), ("通らなかった", "#d5d8de")):
        w = 100 * d[o] / d["n"]
        ax.barh(y, w, left=left, color=c, height=.58,
                label=o if y == ys[0] else None)
        if d[o]:
            ax.text(left + w / 2, y, str(d[o]), ha="center", va="center", fontsize=9.5,
                    color="white" if c != "#d5d8de" else "#444")
        left += w
    ax.text(101.5, y, f"n={d['n']}", va="center", fontsize=9.5)
ax.set_yticks(ys); ax.set_yticklabels([i[0] for i in items], fontsize=10)
ax.set_xlim(0, 112); ax.set_xlabel("結末の構成（%、数字は本数）", fontsize=9.5)
ax.set_title("種類×蹴ったレーン別の結末", fontsize=11); ax.legend(fontsize=8.5, loc="upper center", bbox_to_anchor=(.5,-.14), ncol=3, frameon=False)
ax.grid(axis="x", alpha=.25)
ax = axes[1]
bars = [("走って前向き\n（通った供給）", models["entry_ff_全部入り"]),
        ("角度20度以上\n（通った供給）", models["entry_angle20_全部入り"]),
        ("通るか\n（戻した分母）", models["母数2_completed"]),
        ("通って走って\n前向き（戻した分母）", models["母数2_completed_ff"]),
        ("通って角度20度以上\n（戻した分母）", models["母数2_completed_angle20"])]
xs = range(len(bars))
ax.bar(xs, [b[1]["auc"] for b in bars], color=[NAVY, TEAL, GREY, RED, "#e08a3c"], width=.66)
ax.axhline(.5, color=RED, ls="--", lw=1.2)
ax.text(len(bars) - .4, .515, "0.5＝当てずっぽう", fontsize=8.5, color=RED, ha="right")
for x, (_, d) in zip(xs, bars):
    ax.text(x, d["auc"] + .015, f"{d['auc']:.2f}\n{d['events']}/{d['n']}", ha="center", fontsize=9)
ax.set_xticks(list(xs)); ax.set_xticklabels([b[0] for b in bars], fontsize=8)
ax.set_ylim(0, 1.08); ax.set_ylabel("交差検証のAUC", fontsize=9.5)
ax.set_title("蹴った瞬間の量だけの予測（試合×チームを抜く交差検証）", fontsize=11)
ax.grid(axis="y", alpha=.25)
fig.tight_layout(rect=(0, 0, 1, .93))
fig.savefig(BASE / "t20-supply-time-prediction-2026-12-11-fig2.png", dpi=170)
print("figures done")

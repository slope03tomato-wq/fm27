#!/usr/bin/env python3
"""Q-029 ルチル独立検算: 承認束 approval-bundle-2026-12-12-morning.md（骨格版）の
今夜の数字を、出典明細JSONの「行」から数え直す。

- 元の生成スクリプトの集計関数は一切呼ばない（importしない）。明細の行
  （receptions / rows / detail / records / passes 等）だけを数える。
- 明細JSON内の集計表（tables / summary / checks 等）は「束の数字の出典」として
  読むことはあっても、検算値の計算には使わない。例外は、行が無い項目を
  「明細からは検算不能」と判定するために構造を見る場合のみ。
- 出力: 1検査1行。束の値 / 行から数えた値 / 判定（一致・不一致・検算不能）。
"""
import json, math, collections, statistics, pathlib

F = pathlib.Path(__file__).resolve().parent
L = lambda n: json.loads((F / n).read_text())
RESULTS = []

def chk(item, label, claimed, computed, tol=0):
    if computed is None:
        verdict = "検算不能"
    elif isinstance(claimed, (int, float)) and isinstance(computed, (int, float)):
        verdict = "一致" if abs(claimed - computed) <= tol else "不一致"
    else:
        verdict = "一致" if claimed == computed else "不一致"
    RESULTS.append((item, label, claimed, computed, verdict))
    return computed

def pct(k, n): return round(100 * k / n, 1) if n else None

# ============ Q-012 選手別スキャン / B-1 ============
d = L("night-phenomena-scan-2026-12-11.json")
rec, tr, sp = d["receptions"], d["transitions"], d["setpieces"]
chk("Q-012", "受領行数", 8780, len(rec))
chk("Q-012", "トランジション行数", 1685, len(tr))
chk("Q-012", "セットプレー行数", 140, len(sp))
chk("Q-012", "トランジション loser_side ノジマ/相手", (840, 845),
    (sum(x["loser_side"] == "ノジマ" for x in tr), sum(x["loser_side"] == "相手" for x in tr)))
own = [x for x in rec if x["side"] == "ノジマ"]
chk("Q-012", "ノジマ受領/相手受領", (4132, 4648), (len(own), len(rec) - len(own)))
chk("Q-012", "名前不明（receiver空文字）ノジマ", 21, sum(not x["receiver"] for x in own))

def expected_diff(pool, sub, key, metric="final_10s"):
    """各回に『同じ層の、その選手以外の味方』の率を当てて合計（束の定義を自前で実装）。"""
    agg = collections.defaultdict(lambda: [0, 0])
    for y in pool:
        a = agg[key(y)]; a[0] += bool(y[metric]); a[1] += 1
    name = sub[0]["receiver"]
    ownagg = collections.defaultdict(lambda: [0, 0])
    for y in pool:
        if y["receiver"] == name:
            a = ownagg[key(y)]; a[0] += bool(y[metric]); a[1] += 1
    exp, usable = 0.0, 0
    for x in sub:
        k = key(x); a, b = agg[k][0] - ownagg[k][0], agg[k][1] - ownagg[k][1]
        if b: exp += a / b; usable += 1
    k = sum(bool(x[metric]) for x in sub)
    return k, exp, usable, 100 * (k - exp) / len(sub)

named = [x for x in own if x["receiver"]]          # 生成側は名前不明21回を期待値の母集団から外す
sub = [x for x in named if x["receiver"] == "Namie Shimabukuro" and x["third"] == "ミドルサード"]
k = sum(x["final_10s"] for x in sub)
chk("Q-012", "右SBミドルサード受領 分母/到達", (181, 143), (len(sub), k))
chk("Q-012", "到達率%", 79.0, pct(k, len(sub)), 0.05)
k, exp, usable, diff = expected_diff(named, sub, lambda x: (x["third"], x["nearest_band"]))
chk("Q-012", "事前固定 期待値（回）", 119.3, round(exp, 1), 0.05)
chk("Q-012", "事前固定 期待値差（ポイント）", 13.1, round(diff, 1), 0.05)
# 名前不明21回を母集団に入れるとどう動くか（定義の感度。束に無い参考値）
_, exp2, _, diff2 = expected_diff(own, sub, lambda x: (x["third"], x["nearest_band"]))
print(f"# 参考 Q-012 名前不明21回込み: 期待{exp2:.2f} 差{diff2:+.2f}ポイント")
sub_nb = [x for x in sub if not x["beleza"]]
pool_nb = [x for x in named if not x["beleza"]]
k, exp, _, diff = expected_diff(pool_nb, sub_nb, lambda x: (x["third"], x["nearest_band"]))
chk("Q-012", "ベレーザ除外 到達/分母", (115, 149), (k, len(sub_nb)))
chk("Q-012", "ベレーザ除外 差", 11.5, round(diff, 1), 0.05)
# 事後: レーン5まで / さらに縦位置8m帯。帯の境界は文書に無いので floor(ay/8) で試す
_, _, _, d_lane = expected_diff(named, sub, lambda x: (x["third"], x["nearest_band"], x["lane5"]))
chk("Q-012", "事後 レーン5まで揃えた差", 12.2, round(d_lane, 1), 0.05)
_, exp8, usable8, d8 = expected_diff(
    named, sub, lambda x: (x["third"], x["nearest_band"], x["lane5"], math.floor(x["ay"] / 8)))
chk("Q-012", "事後 縦位置8m帯（floor(ay/8)）まで揃えた差", 8.0, round(d8, 1), 0.05)
for nm, b in [("round(ay/8)", lambda a: round(a / 8)),
              ("サード下端起点8m", lambda a: math.floor((a + 16.775) / 8))]:
    _, _, _, dd = expected_diff(named, sub,
        lambda x, b=b: (x["third"], x["nearest_band"], x["lane5"], b(x["ay"])))
    print(f"# 参考 Q-012 事後8m帯 {nm}: 差{dd:+.2f}ポイント")
kiryu = [x for x in named if x["receiver"] == "Aki Kiryu" and x["third"] == "ミドルサード" and x["lane5"] == "右ワイド"]
chk("Q-012", "Kiryu 同ゾーン 到達/分母", (37, 47), (sum(x["final_10s"] for x in kiryu), len(kiryu)))
chk("Q-012", "Shimabukuro受領レーン内訳 右ワイド/右HS/中央", (145, 26, 10),
    tuple(sum(x["lane5"] == q for x in sub) for q in ("右ワイド", "右ハーフスペース", "中央")))
_thirds = ["自陣サード", "ミドルサード", "ファイナルサード"]
_cells = (sum(len({x["receiver"] for x in named if x["third"] == t}) for t in _thirds)      # 喪失 選手×サード
          + sum(len({x["receiver"] for x in named if x["third"] == t}) for t in _thirds[:2])  # 到達（FT除く）
          + 3 * len({x["defender"] for x in rec if x["side"] == "相手" and x["defender"]}))  # 非保持3指標
chk("Q-012", "比較セル129件（喪失47+到達34+非保持48、行の選手集合から）", 129, _cells)

# ============ Q-028 定義事故 / B-1 ============
# Q-012明細の行には受領フレームのボール縦位置が無い（あるのは受け手lx/ayと
# ball_max_ay_5s）。「受領瞬間にボールが線の向こう4/181」は行からは数えられない。
chk("Q-028", "定義事故4/181（受領時ボールが線の向こう）", 4, None)
chk("Q-028", "4回を到達から外した率 139/181 %", 76.8, pct(143 - 4, 181), 0.05)
chk("Q-028", "未到達", 38, len(sub) - sum(x["final_10s"] for x in sub))

# ============ Q-004 T-11 / B-3行3-1 ============
d = L("t11-baseline-2026-12-11.json")
rcv, base = d["own_recovery_detail"], d["own_baseline_detail"]
chk("Q-004", "回収行/基準線行", (27, 59), (len(rcv), len(base)))
base_layers = {x["layer"] for x in base}
main = [x for x in rcv if x["layer"] and x["layer"] in base_layers]
nolayer = [x for x in rcv if x["layer"] and x["layer"] not in base_layers]
outside = [x for x in rcv if not x["layer"]]
chk("Q-004", "主判定/基準線の無い層/FT外", (15, 3, 9), (len(main), len(nolayer), len(outside)))
chk("Q-004", "基準線の無い層は16.5m以内×中央で基準線0局面", 0,
    sum(x["layer"] == "16.5m以内×中央" for x in base))
chk("Q-004", "こぼれ回収シュートあり/主判定", (3, 15),
    (sum(x["main30"]["shot_any"] for x in main), len(main)))
# 標準化: 回収側の層分布を重みに、基準線の層別率を加重
used = [x for x in base if x["layer"] in {y["layer"] for y in main}]
chk("Q-004", "標準化に実際に使った基準線局面（束は『59局面』と表記）", 59, len(used))
std = 0.0
for lay, n in collections.Counter(x["layer"] for x in main).items():
    rows = [x for x in base if x["layer"] == lay]
    std += n / len(main) * sum(x["main30"]["shot_any"] for x in rows) / len(rows)
chk("Q-004", "位置を揃えた基準線%", 18.4, round(100 * std, 1), 0.05)
chk("Q-004", "差（ポイント）", 1.6, round(20.0 - 100 * std, 1), 0.05)
chk("Q-004", "基準線 素の率 10/59 %", 16.9, pct(sum(x["main30"]["shot_any"] for x in base), 59), 0.05)
chk("Q-004", "ゴール側の相手 中央値 回収15/基準線59", (11, 7),
    (statistics.median(x["opponents_goal_side"] for x in main),
     statistics.median(x["opponents_goal_side"] for x in base)))
chk("Q-004", "エリア内の相手 中央値", (10, 2),
    (statistics.median(x["box_def_at_origin"] for x in main),
     statistics.median(x["box_def_at_origin"] for x in base)))
chk("Q-004", "回収27本全部 シュートあり", 6, sum(x["main30"]["shot_any"] for x in rcv))
chk("Q-004", "95%区間 −22.5〜+26.9（ブートストラップ4000回）", (-22.5, 26.9), None)

# ============ Q-005 T-12 / B-3行3-2 ============
d = L("t12-remaining-2026-12-11.json"); rows = d["rows"]
chk("Q-005", "明細行数 ノジマ/相手", (128, 160),
    (sum(x["side"] == "ノジマ" for x in rows), sum(x["side"] == "相手" for x in rows)))
for side, claim_no, claim_yes in [("ノジマ", (63, 102), (10, 26)), ("相手", (46, 141), (13, 19))]:
    rs = [x for x in rows if x["side"] == side]
    no = [x for x in rs if not x["outlet_forward90_10m"]]
    yes = [x for x in rs if x["outlet_forward90_10m"]]
    chk("Q-005", f"{side} つなぎ先なし層 30m以上/分母", claim_no,
        (sum(x["dist"] >= 30 for x in no), len(no)))
    chk("Q-005", f"{side} つなぎ先あり層 30m以上/分母", claim_yes,
        (sum(x["dist"] >= 30 for x in yes), len(yes)))
chk("Q-005", "つなぎ先なし 61.8% 対 32.6%", (61.8, 32.6), (pct(63, 102), pct(46, 141)))
# セカンドボール: 競り合い・こぼれ層 = 30m以上・フリー受領とピッチ外を除く
for side, claim in [("ノジマ", (22, 30, 56)), ("相手", (22, 18, 46))]:
    rs = [x for x in rows if x["side"] == side and x["dist"] >= 30
          and not x["free_reception"] and x["contact_reason"] != "ピッチ外"]
    est = collections.Counter(x["after10"]["established"] for x in rs)
    chk("Q-005", f"{side} セカンドボール 蹴った側/相手側/分母", claim,
        (est.get("蹴った側", 0), est.get("相手側", 0), len(rs)))
    print(f"# 参考 Q-005 {side} セカンドボール内訳 {dict(est)}")
chk("Q-005", "フリー受領 全配球分母 ノジマ71/128 相手114/160", (71, 114),
    tuple(sum(x["free_reception"] for x in rows if x["side"] == s) for s in ("ノジマ", "相手")))

# ============ Q-006 T-17/T-19 / B-3行3-3・B-4 ============
bins_ = L("minute-bins-canonical-2026-12-11.json")["rows"]
A = [x for x in bins_ if not x["hazekawa_on"] and x["sasai_on"]]     # 不在189
B = [x for x in bins_ if x["hazekawa_on"] and x["sasai_on"]]          # 両名638
chk("Q-006", "不在/両名/両方不在 区間", (189, 638, 29), (len(A), len(B), len(bins_) - len(A) - len(B)))
def rate(rs, key): return 90 * sum(x[key] for x in rs) / sum(x["actual_minutes_frame_dt"] for x in rs)
rA, rB = rate(A, "nojima_passes_completed"), rate(B, "nojima_passes_completed")
chk("Q-006", "完了パス/90 実長 不在/両名", (366.0, 470.5), (round(rA, 1), round(rB, 1)))
chk("Q-006", "完了パス差/90（セットプレー込み）", 104.5, round(rB - rA, 1), 0.05)
print(f"# 参考 Q-006 オープンプレーのみ差 {rate(B,'nojima_passes_open')-rate(A,'nojima_passes_open'):.1f}/90"
      f"（{rate(A,'nojima_passes_open'):.1f} 対 {rate(B,'nojima_passes_open'):.1f}）")
chk("Q-006", "区間数分母の旧値 不在/両名", (354.8, 482.9),
    (round(90 * sum(x["nojima_passes_completed"] for x in A) / len(A), 1),
     round(90 * sum(x["nojima_passes_completed"] for x in B) / len(B), 1)))
# 受け手別分解（対称形 Oaxaca）を行から自前で: チーム率=Σ 出場割合×出場中受領率
def player_stats(rs):
    total_min = sum(x["actual_minutes_frame_dt"] for x in rs)
    mins, rcv_n = collections.Counter(), collections.Counter()
    for x in rs:
        for pid, m in x["frame_dt_minutes_nojima"].items(): mins[pid] += m
        for pid, c in x["nojima_player_counts"].items(): rcv_n[pid] += c["receptions"]
    return total_min, mins, rcv_n
tA, mA, cA = player_stats(A); tB, mB, cB = player_stats(B)
comp = within = 0.0; naive = [0.0, 0.0]
for pid in set(mA) | set(mB) | set(cA) | set(cB):
    sA, sB = mA[pid] / tA, mB[pid] / tB                       # 出場時間の割合
    qA = 90 * cA[pid] / mA[pid] if mA[pid] else 0.0           # 出場中受領率/90
    qB = 90 * cB[pid] / mB[pid] if mB[pid] else 0.0
    if mA[pid] < 5 or mB[pid] < 5:   # 出典の約束: 片側5分未満は編成分に全額
        comp += sB * qB - sA * qA
    else:
        comp += (sB - sA) * (qA + qB) / 2
        within += (sA + sB) / 2 * (qB - qA)
    naive[0] += (sB - sA) * (qA + qB) / 2
    naive[1] += (sA + sB) / 2 * (qB - qA)
print(f"# 参考 Q-006 受領合計 不在{sum(cA.values())} 両名{sum(cB.values())} / 完了パス"
      f" {sum(x['nojima_passes_completed'] for x in A)} {sum(x['nojima_passes_completed'] for x in B)}")
chk("Q-006", "編成分+同選手内分（出典の約束どおり自前実装）", (3.0, 101.5), (round(comp, 1), round(within, 1)))
print(f"# 参考 Q-006 片側5分未満の全額編成をしない素の対称形: 編成{naive[0]:+.1f} 同選手内{naive[1]:+.1f}")
chk("Q-006", "分解の合計＝差", 104.5, round(comp + within, 1), 0.1)
# 被覆: スコア×15分帯で両名側に区間のあるセルに属する不在実長の割合
cells_B = {(x["score_state"], x["band15"]) for x in B}
cov = sum(x["actual_minutes_frame_dt"] for x in A if (x["score_state"], x["band15"]) in cells_B) \
      / sum(x["actual_minutes_frame_dt"] for x in A)
chk("Q-006", "スコア×15分帯 被覆%（不在実長比）", 60.1, round(100 * cov, 1), 0.05)
chk("Q-006", "不在オープンプレー シュート本数", 13, sum(x["nojima_shots_open"] for x in A))
mixed = [x for x in bins_ if len(x["periods"]) > 1]
chk("Q-006", "両ピリオド混在区間（フレーム240超）", 26, len(mixed))
chk("Q-006", "その26区間は全部『両名出場』側", 26,
    sum(x["hazekawa_on"] and x["sasai_on"] for x in mixed))
chk("Q-006", "束『26区間は約2分ぶん』うち実長1.5分超", 26,
    sum(x["actual_minutes_frame_dt"] > 1.5 for x in mixed))
print("# 参考 Q-006 混在26区間の実長", sorted(round(x["actual_minutes_frame_dt"],3) for x in mixed))
K = [x for x in bins_ if x["kiryu_on"]]
chk("Q-006", "Kiryu区間", 177, len(K))
print(f"# 参考 Q-006 Kiryu 区間実長合計{sum(x['actual_minutes_frame_dt'] for x in K):.1f}分 / "
      f"本人のフレーム積算{sum(v for x in bins_ for p,v in x['frame_dt_minutes_nojima'].items() if p=='2000335272') if False else ''}")

# ============ Q-007 T-10 / B-3行3-4 ============
d = L("t10-upstream-2026-12-11.json"); det, opp = d["detail"], d["opponent_detail"]
chk("Q-007", "主分母/相手鏡像", (316, 852), (len(det), len(opp)))
chk("Q-007", "後ろ向き受領", 90, sum(x["facing"] == "後ろ向き" for x in det))
chk("Q-007", "戻し試行", 124, sum(x["return_attempt"] for x in det))
chk("Q-007", "戻し率%", 39.2, pct(124, 316), 0.05)
chk("Q-007", "5m以上運び", 167, sum(x["carry_ge5"] for x in det))
for lane, claim in [("右ワイド", (75, 170)), ("右ハーフスペース", (12, 88)), ("中央", (3, 39))]:
    rs = [x for x in det if x["sender_lane"] == lane]
    chk("Q-007", f"出し手{lane} 後ろ向き/分母", claim,
        (sum(x["facing"] == "後ろ向き" for x in rs), len(rs)))
print("# 参考 Q-007 出し手レーン内訳", dict(collections.Counter(x["sender_lane"] for x in det)))
sh = [x for x in det if x["sender"] == "Namie Shimabukuro"]
chk("Q-007", "出し手Shimabukuro 後ろ向き/分母", (59, 135),
    (sum(x["facing"] == "後ろ向き" for x in sh), len(sh)))
chk("Q-007", "相手鏡像 戻し率（束『突出なし』の相手側の数字）", None,
    pct(sum(x["return_attempt"] for x in opp), len(opp)))
RESULTS[-1] = RESULTS[-1][:4] + ("参考（束に数字なし）",)
chk("Q-007", "AUC 0.897/0.541/0.598（リッジ回帰・試合外しCV）", (0.897, 0.541, 0.598), None)

# ============ Q-008 T-20クロス68 / B-3行3-5 ============
d = L("t20-wide-cross-10-2026-12-11.json"); r68 = d["records"]
hit = [x for x in r68 if x["outcome"] != "シュートなし"] if False else None
print("# 参考 Q-008 outcome内訳", dict(collections.Counter(x["outcome"] for x in r68)))
hit = [x for x in r68 if x["shots"] > 0]; miss = [x for x in r68 if x["shots"] == 0]
chk("Q-008", "クロス開始/実った/シュートなし", (68, 10, 58), (len(r68), len(hit), len(miss)))
chk("Q-008", "実った10局面 受け手記録あり", 10, sum(bool(x["receiver_recorded"]) for x in hit))
chk("Q-008", "シュートなし58局面 受け手記録あり", 2, sum(bool(x["receiver_recorded"]) for x in miss))
norec = [x for x in r68 if not x["receiver_recorded"]]
chk("Q-008", "記録なし局面/そのうちシュート", (56, 0), (len(norec), sum(x["shots"] > 0 for x in norec)))
for lane, claim in [("ハーフスペース", (8, 31)), ("ワイド", (2, 37))]:
    rs = [x for x in r68 if x["reception_lane"] == lane]
    chk("Q-008", f"受領レーン{lane} 実った/分母", claim, (sum(x["shots"] > 0 for x in rs), len(rs)))
print("# 参考 Q-008 受領レーン内訳", dict(collections.Counter(x["reception_lane"] for x in r68)),
      "team", dict(collections.Counter(x["team"] for x in r68)),
      "実ったteam", dict(collections.Counter(x["team"] for x in hit)))
def auc(pos, neg, key):
    p = [x[key] for x in pos if x[key] is not None]; n = [x[key] for x in neg if x[key] is not None]
    return round(sum((a > b) + 0.5 * (a == b) for a in p for b in n) / (len(p) * len(n)), 3)
chk("Q-008", "受領時点ゴール角度 AUC（出典0.712）", 0.712, auc(hit, miss, "reception_angle_deg"), 0.001)
chk("Q-008", "エリア内味方人数 AUC（出典0.569）", 0.569, auc(hit, miss, "mates_in_box"), 0.001)

# ============ Q-027 ゾーン別 / B-2 ============
d = L("night-zone-scan-2026-12-11.json"); ps = d["passes"]
chk("Q-027", "パス行数（束B-3行3-6『9,778行』）", 9778, len(ps))
for side, claim in [("ノジマ", (229, 1171)), ("相手", (509, 1699))]:
    rs = [x for x in ps if x["side"] == side and x["completed"] and x["third0"] == "自陣サード"
          and x.get("third1")]
    chk("Q-027", f"{side} 自陣起点完了パス 10秒内喪失/分母", claim,
        (sum(bool(x["loss_10s"]) for x in rs), len(rs)))
chk("Q-027", "19.6% 対 30.0%", (19.6, 30.0), (pct(229, 1171), pct(509, 1699)))
chk("Q-027", "パス試み ノジマ/相手", (4612, 5166),
    (sum(x["side"] == "ノジマ" for x in ps), sum(x["side"] == "相手" for x in ps)))
def _gate(c):
    a, b = c["all"], c["no_beleza"]
    return (a["ノジマ"]["n"] >= 50 and a["相手"]["n"] >= 50 and abs(a["diff_pp"]) >= 10
            and abs(b["diff_pp"]) >= 5 and (a["diff_pp"] > 0) == (b["diff_pp"] > 0))
chk("Q-027", "門の数字を通ったセル（明細cells56件に門条件を自前で当てた）", 9,
    sum(_gate(c) for c in d["cells"]))
print("# 参考 Q-027 門通過セル", [c["cell"] for c in d["cells"] if _gate(c)])

# ============ Q-009 データストック / R-6・B-4・B-13 ============
chk("Q-009", "1分単位共通基盤 行数", 856, len(bins_))
chk("Q-009", "T-09列追加 行数", 131, len(L("t09-gk-long-s16-2026-12-11.json")["rows"]))
seq = L("sequence-start-and-duration-2026-12-11.json")["rows"]
chk("Q-009", "全局面 待ち時間分離 行数", 1918, len(seq))
for side, claim in [("相手", 36.3), ("ノジマ", 31.8)]:
    rs = [x for x in seq if x["possessing"] == side and x["wait_to_first_ball_event_sec"] is not None]
    chk("Q-009", f"{side} 待ち/保持表示継続 %（ボールイベントのある局面のみ）", claim,
        round(100 * sum(x["wait_to_first_ball_event_sec"] for x in rs)
              / sum(x["dur_possession_display_sec"] for x in rs), 1), 0.05)
    print(f"# 参考 Q-009 {side} 局面{len([x for x in seq if x['possessing']==side])} うちイベントあり{len(rs)}")
chk("Q-009", "10秒超の待ち 両軍", 567,
    sum((x["wait_to_first_ball_event_sec"] or 0) > 10 for x in seq))
for side, claim in [("相手", 526), ("ノジマ", 589)]:
    chk("Q-009", f"開始の形『その他』{side}（束B-4(6)）", claim,
        sum(x["possessing"] == side and str(x["start_form_proposal"]).startswith("その他") for x in seq))
print("# 参考 Q-009 開始の形", dict(collections.Counter((x["possessing"], x["start_form_proposal"]) for x in seq)))
idx = L("analysis-data-index.json")
only = [k for k, v in idx["items"].items() if v["status"].startswith("集計値のみ")]
print("# 参考 Q-009 索引", len(idx["items"]), "項目、集計値のみ", only)
chk("Q-009", "索引 行明細あり（束R-6は15件・表のみ2件）", (15, 2),
    (len(idx["items"]) - len(only), len(only)))
t16 = L("t16-rows-sub-ids-2026-12-11.json")
t16rows = t16["rows"] if isinstance(t16, dict) and "rows" in t16 else t16
chk("Q-009", "T-16交代ID結合 行数", 958, len(t16rows))

# ============ F-14 / A-2 ============
d = L("f14-rows-forwardness-2026-12-11.json")
ro, rw = d["rows_opponent"], d["rows_own_mirror"]
chk("F-14", "行明細 相手/自軍", (942, 931), (len(ro), len(rw)))
for nm, rs, claim in [("相手側", ro, 86), ("自軍側", rw, 81)]:
    beh = [x for x in rs if x["score"] == "ビハインド"]
    chk("F-14", f"ビハインド {nm} 局面", claim, len(beh))
    print(f"# 参考 F-14 {nm} ビハインド試合", dict(collections.Counter(x["date"] for x in beh)),
          "シュート行", sum(len(x["shots"]) if isinstance(x["shots"], list) else x["shots"] for x in beh),
          "xG列", round(sum(x.get("xg", 0) for x in beh), 4) if beh and "xg" in beh[0] else "列なし")
beh = [x for x in ro if x["score"] == "ビハインド"]
chk("F-14", "ビハインド被シュート", 8, sum(len(x["shots"]) for x in beh))
chk("F-14", "ビハインドxG", 1.0887, round(sum(x["xg"] for x in beh), 4), 0.0001)
chk("F-14", "除外前92局面・15本・xG2.544（除外後明細しか無い）", (92, 15, 2.544), None)
print(f"# 参考 F-14 xG比 {1.0887/2.544:.3f} シュート比 {8/15:.3f} 局面比 {86/92:.3f}")

# ============ Q-020 デコーダ / A-5・B-5 ============
d = L("fmlens-attribute-decoder-2026-12-11.json")
rows = d["csvAttributeCheck"]["rows"]
normal = [r for r in rows if r["name"] != "Mayu Otake"]
ok = sum(v["ok"] for r in normal for v in r["attributes"].values())
tot = sum(len(r["attributes"]) for r in normal)
chk("Q-020", "能力値一致（正常17人）", (484, 484), (ok, tot))
chk("Q-020", "Otake込みだと", (484, 512),
    (sum(v["ok"] for r in rows for v in r["attributes"].values()),
     sum(len(r["attributes"]) for r in rows)))
# display = round(raw/5) を1〜20に丸め、を自前で再計算して ok フラグ自体を検算
bad = 0
for r in rows:
    for v in r["attributes"].values():
        disp = max(1, min(20, round(v["raw"] / 5)))
        if disp != v["display"] or (disp == v["csv"]) != v["ok"]: bad += 1
chk("Q-020", "表示値変換とokフラグの自己矛盾", 0, bad)
ca = [r["csvCA"] - r["fmlensCA"] for r in rows if r["csvCA"] is not None]
pa = [r["csvPA"] - r["fmlensPA"] for r in rows if r["csvPA"] is not None]
chk("Q-020", "CA平均差 CSV−fmlens", 5.8, round(statistics.mean(ca), 1), 0.05)
chk("Q-020", "PA平均差", 7.6, round(statistics.mean(pa), 1), 0.05)
print(f"# 参考 Q-020 CA/PAの分母は{len(ca)}人（CSV18人中。空欄{len(rows)-len(ca)}人） CA差{sorted(ca)} PA差{sorted(pa)}")
chk("Q-020", "名前検算 浦和戦", 36, sum(x["nameOk"] and x["expected"] == x["decoded"]
                                      for x in d["urawaLineupCheck"]["rows"]))
anom = d["anomalyCensus"]["anomalies"]
chk("Q-020", "異常レコード", 10, len(anom))
jef = d["jefCup20291013"]
chk("Q-020", "JEF杯戦 枠/未同定だった枠", (18, 12),
    (len(jef), sum(not x["previouslyIdentified"] for x in jef)))
chk("Q-020", "JEF未同定12人中2009年以降生まれ（束『8人』）", 8,
    sum(not x["previouslyIdentified"] and x["profile"]["dateOfBirth"] >= "2009" for x in jef))
print("# 参考 Q-020 JEF生年月日", [(x["name"], x["profile"]["dateOfBirth"], x["previouslyIdentified"]) for x in jef])
chk("Q-020", "相手145人中136人（相手名簿の行が明細に無い）", (136, 145), None)

# ============ Q-022 適性 / B-6 ============
d = L("squad-suitability-audit-2026-12-11.json")
pl, xi = d["players"], d["startingXI_2029_10_24"]
chk("Q-022", "選手/適性ラベル", (20, 15), (len(pl), len(d["positionLabels"])))
chk("Q-022", "未確認（適性が空）", 1, sum(not any(v is not None for v in (p.get("familiarities") or {}).values()) for p in pl))
chk("Q-022", "先発 保持時16以下（未確認除く）", 0,
    sum(x["inPossessionFamiliarity"] is not None and x["inPossessionFamiliarity"] <= 16 for x in xi))
chk("Q-022", "非保持 16以下/未確認", (0, 1),
    (sum(x["outOfPossessionFamiliarity"] is not None and x["outOfPossessionFamiliarity"] <= 16 for x in xi),
     sum(x["outOfPossessionFamiliarity"] is None for x in xi)))
print("# 参考 Q-022 先発適性", [(x["name"], x["inPossessionSlot"], x["inPossessionFamiliarity"],
                              x["outOfPossessionSlot"], x["outOfPossessionFamiliarity"]) for x in xi])
chk("Q-022", "検算155/155（登録ポジション=20、全165人の行が無い）", 155, None)

# ============ Q-030 シーズンスタッツ ============
d = L("fmlens-season-stats-check-2026-12-11.json")
rows = [x for x in d["cleanIntervalPlayerRows"] if not x["anomaly"]]
chk("Q-030", "きれいな区間 選手・試合（異常除く）", 100, len(rows))
print(f"# 参考 Q-030 明細行{len(d['cleanIntervalPlayerRows'])} うち異常{sum(x['anomaly'] for x in d['cleanIntervalPlayerRows'])}"
      f" 出場あり{sum(x['increment']['minutes']>0 for x in rows)}")
pairs = [("得点", "goals", "eventGoals"), ("シュート", "det:shots", "eventShots"),
         ("枠内", "det:shotsOnTarget", "eventShotsOnTarget"),
         ("パス成功(スローイン除外)", "det:passesCompleted", "eventPassesCompletedExclThrow"),
         ("パス試行(スローイン除外)", "det:passesAttempted", "eventPassesExclThrow"),
         ("クロス試行", "det:crossesAttempted", "eventCrosses")]
claims = {"得点": 100, "シュート": 100, "枠内": 100, "パス成功(スローイン除外)": 100,
           "パス試行(スローイン除外)": 81, "クロス試行": 93}
for lab, ik, ek in pairs:
    chk("Q-030", f"{lab} 増分=イベント", claims[lab],
        sum(x["increment"].get(ik) == x[ek] for x in rows))
    nz = [x for x in rows if x[ek] or x["increment"].get(ik)]
    print(f"# 参考 Q-030 {lab}: 非ゼロ{len(nz)}/100 うち一致{sum(x['increment'].get(ik)==x[ek] for x in nz)}")
chk("Q-030", "先発 増分=キックオフ時フラグ", 100,
    sum(x["increment"]["starts"] == bool(x["onPitchAtKickoff"]) for x in rows))
items = list(rows[0]["increment"].keys())
chk("Q-030", "1枠の項目数", 56, len(items))
print("# 参考 Q-030 項目", items)
allzero = [k for k in items if all(not (x["increment"].get(k) or 0) for x in rows)]
print("# 参考 Q-030 きれいな区間で全て0の項目", allzero)
chk("Q-030", "52/56項目が使える（27検算済み+25内部整合）", 52, None)
chk("Q-030", "ユニーク165人（最新スナップショット）", 165, len(d["latestSnapshotByPlayer"]))

# ============ その他 束の数字 ============
chk("B-8", "TI-01 184/616=29.9% の割り算", 29.9, pct(184, 616), 0.05)
chk("B-8", "TI-01 269/616 の割り算", 43.7, pct(269, 616), 0.05)
chk("B-8", "TI-01 184/616・269/616 の行（設計文書のみ・明細なし）", (184, 269, 616), None)
chk("A-6", "明細24束・定点観測11行中9行", (24, 9, 11), None)
chk("B-4", "分母のずれ 両名+2.6% / 不在−3.1%（実長÷区間数−1）", (2.6, -3.1),
    tuple(round(100 * (sum(x["actual_minutes_frame_dt"] for x in rs) / len(rs) - 1), 1) for rs in (B, A)))
for rs, nm in [(A, "不在"), (B, "両名")]:
    print(f"# 参考 B-4 {nm} 実長{sum(x['actual_minutes_frame_dt'] for x in rs):.2f} 区間数{len(rs)}"
          f" 実長/区間数-1={100*(sum(x['actual_minutes_frame_dt'] for x in rs)/len(rs)-1):+.2f}%")
chk("件数", "束 A6+B13+依頼12+R7 の合計", 38, 6 + 13 + 12 + 7)

print()
w = collections.Counter(r[4] for r in RESULTS)
for item, label, claimed, computed, verdict in RESULTS:
    print(f"{verdict:6s} | {item:6s} | {label} | 束={claimed} | 行から={computed}")
print(f"\n検査{len(RESULTS)}件: {dict(w)}")

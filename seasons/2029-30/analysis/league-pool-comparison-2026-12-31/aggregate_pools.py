#!/usr/bin/env python3
"""Q-1405: WE/J1 両プールのFP平均能力値とスタッツ集計。"""
import csv, ast, re
from pathlib import Path

D = Path(__file__).parent
TECH = ["corners", "crossing", "dribbling", "finishing", "first_touch", "free_kick_taking",
        "heading", "long_shots", "long_throws", "marking", "passing", "penalty_taking",
        "tackling", "technique"]
MENT = ["aggression", "anticipation", "bravery", "composure", "concentration", "decisions",
        "determination", "flair", "leadership", "off_the_ball", "positioning", "teamwork",
        "vision", "work_rate"]
PHYS = ["acceleration", "agility", "balance", "jumping_reach", "natural_fitness", "pace",
        "stamina", "strength"]
ATTRS = TECH + MENT + PHYS
JP = {"corners": "コーナー", "crossing": "クロス", "dribbling": "ドリブル", "finishing": "決定力",
      "first_touch": "トラップ", "free_kick_taking": "フリーキック", "heading": "ヘディング",
      "long_shots": "ロングシュート", "long_throws": "ロングスロー", "marking": "マーキング",
      "passing": "パス", "penalty_taking": "PK", "tackling": "タックル", "technique": "テクニック",
      "aggression": "積極性", "anticipation": "予測", "bravery": "勇敢さ", "composure": "冷静さ",
      "concentration": "集中力", "decisions": "判断力", "determination": "決断力", "flair": "ひらめき",
      "leadership": "リーダーシップ", "off_the_ball": "オフザボール", "positioning": "ポジショニング",
      "teamwork": "チームワーク", "vision": "視野", "work_rate": "運動量",
      "acceleration": "加速", "agility": "敏捷性", "balance": "バランス", "jumping_reach": "ジャンプ到達点",
      "natural_fitness": "天然の体力", "pace": "ペース", "stamina": "スタミナ", "strength": "強さ"}

def load_attrs(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    fp = []
    for r in rows:
        pos = ast.literal_eval(r["positions"])
        gk = pos.get("gk", 1)
        best_out = max(v for k, v in pos.items() if k != "gk")
        if gk >= 15 and gk >= best_out:
            continue
        m = re.search(r"current=(\d+)", r["ca"])
        r["_ca"] = int(m.group(1)) if m else 0
        fp.append(r)
    return rows, fp

def num(r, k):
    try: return float(r.get(k) or 0)
    except ValueError: return 0.0

pools = {}
for name, apath in [("WE", D / "we-attributes-full.csv"), ("J1", D / "j1-attributes-full.csv")]:
    allr, fp = load_attrs(apath)
    pools[name] = fp
    print(f"{name}: プール {len(allr)} 人 → FP {len(fp)} 人（GK {len(allr)-len(fp)} 人を除外）, CA平均 {sum(r['_ca'] for r in fp)/len(fp):.1f}")

print("\n== 能力値平均（FP）: WE / J1 / 差 ==")
res = {}
for a in ATTRS:
    we = sum(num(r, a) for r in pools["WE"]) / len(pools["WE"])
    j1 = sum(num(r, a) for r in pools["J1"]) / len(pools["J1"])
    res[a] = (we, j1, we - j1)
for a, (we, j1, d) in sorted(res.items(), key=lambda x: -x[1][0]):
    print(f"{JP[a]:<10} WE {we:5.2f}  J1 {j1:5.2f}  差 {d:+.2f}")
print("\nWE内で高い順トップ6:", "、".join(f"{JP[a]} {res[a][0]:.1f}" for a in sorted(res, key=lambda a: -res[a][0])[:6]))
print("WE内で低い順トップ6:", "、".join(f"{JP[a]} {res[a][0]:.1f}" for a in sorted(res, key=lambda a: res[a][0])[:6]))
print("J1内で高い順トップ6:", "、".join(f"{JP[a]} {res[a][1]:.1f}" for a in sorted(res, key=lambda a: -res[a][1])[:6]))
print("J1内で低い順トップ6:", "、".join(f"{JP[a]} {res[a][1]:.1f}" for a in sorted(res, key=lambda a: res[a][1])[:6]))
print("WEがJ1より高い:", "、".join(f"{JP[a]} {res[a][2]:+.1f}" for a in sorted(res, key=lambda a: -res[a][2]) if res[a][2] > 0.3))
print("J1がWEより高い:", "、".join(f"{JP[a]} {res[a][2]:+.1f}" for a in sorted(res, key=lambda a: res[a][2]) if res[a][2] < -0.3))

# ---- スタッツ集計（リーグ戦のみ、FP、総量→/90と成功率） ----
def load_stats(path, uidset, kind=None):
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    out = []
    for r in rows:
        if kind and r.get("kind") != kind: continue
        if r["player_uid"] in uidset: out.append(r)
    return out

we_fp_uids = {r["player_uid"] for r in pools["WE"]}
j1_fp_uids = {r["player_uid"] for r in pools["J1"]}
stats = {
    "WE": load_stats(D / "we-league-player-season-stats-league-2029-30.csv", we_fp_uids),
    "J1": load_stats(Path.home() / "workspace/gamba-career/data/save-extract-2027-04-07/j1-player-season-stats-clean.csv", j1_fp_uids, kind="league"),
}
METRICS = ["goals", "assists", "expected_goals", "expected_assists", "shots", "shots_on_target",
           "key_passes", "progressive_passes", "dribbles", "crosses_attempted", "crosses_completed",
           "passes_attempted", "passes_completed", "pressures_attempted", "pressures_completed",
           "tackles_attempted", "tackles_completed", "distance_km", "high_intensity_sprints",
           "interceptions", "clearances", "aerial_challenges_attempted", "aerial_challenges_won"]
print("\n== スタッツ集計（FP・リーグ戦） ==")
for name, rows in stats.items():
    mins = sum(num(r, "minutes") for r in rows)
    print(f"-- {name}: {len(rows)} 人, 合計 {int(mins)} 分")
    line = {}
    for k in METRICS:
        if rows and k in rows[0]:
            tot = sum(num(r, k) for r in rows)
            line[k] = tot / mins * 90 if k not in () else tot
    for k, v in line.items():
        print(f"   {k:<28} /90 = {v:.3f}")
    if "passes_attempted" in line:
        pa = sum(num(r, "passes_attempted") for r in rows); pc = sum(num(r, "passes_completed") for r in rows)
        print(f"   パス成功率 = {pc/pa*100:.1f}%  クロス成功率 = {sum(num(r,'crosses_completed') for r in rows)/sum(num(r,'crosses_attempted') for r in rows)*100:.1f}%  タックル成功率 = {sum(num(r,'tackles_completed') for r in rows)/sum(num(r,'tackles_attempted') for r in rows)*100:.1f}%")

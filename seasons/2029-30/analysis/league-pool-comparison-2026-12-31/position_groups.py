#!/usr/bin/env python3
"""Q-1407: ポジション群別の能力値平均とスタッツ/90（WE vs J1）。"""
import csv, ast
from pathlib import Path

D = Path(__file__).parent
ATTRS = ["corners","crossing","dribbling","finishing","first_touch","free_kick_taking","heading",
 "long_shots","long_throws","marking","passing","penalty_taking","tackling","technique",
 "aggression","anticipation","bravery","composure","concentration","decisions","determination",
 "flair","leadership","off_the_ball","positioning","teamwork","vision","work_rate",
 "acceleration","agility","balance","jumping_reach","natural_fitness","pace","stamina","strength"]
JP = {"corners":"コーナー","crossing":"クロス","dribbling":"ドリブル","finishing":"決定力","first_touch":"トラップ",
 "free_kick_taking":"フリーキック","heading":"ヘディング","long_shots":"ロングシュート","long_throws":"ロングスロー",
 "marking":"マーキング","passing":"パス","penalty_taking":"PK","tackling":"タックル","technique":"テクニック",
 "aggression":"積極性","anticipation":"予測","bravery":"勇敢さ","composure":"冷静さ","concentration":"集中力",
 "decisions":"判断力","determination":"決断力","flair":"ひらめき","leadership":"リーダーシップ",
 "off_the_ball":"オフザボール","positioning":"ポジショニング","teamwork":"チームワーク","vision":"視野",
 "work_rate":"運動量","acceleration":"加速","agility":"敏捷性","balance":"バランス","jumping_reach":"ジャンプ",
 "natural_fitness":"天然の体力","pace":"ペース","stamina":"スタミナ","strength":"強さ"}
GROUP = {"dc":"CB","dl":"SB","dr":"SB","wbl":"SB","wbr":"SB","dm":"DM","mc":"CM",
         "amc":"AM","aml":"WG","amr":"WG","stc":"ST","sw":"CB"}
ORDER = ["CB","SB","DM","CM","AM","WG","ST"]

def num(r, k):
    try: return float(r.get(k) or 0)
    except (ValueError, TypeError): return 0.0

def load_pool(attrf, statf, kind=None):
    groups = {}
    for r in csv.DictReader(open(attrf, encoding="utf-8-sig")):
        pos = ast.literal_eval(r["positions"]); gk = pos.get("gk", 1)
        best_out = max(v for k, v in pos.items() if k != "gk")
        if gk >= 15 and gk >= best_out: continue
        primary = max(pos.items(), key=lambda kv: kv[1])[0]
        g = GROUP.get(primary)
        if g: groups[r["player_uid"]] = (g, r)
    stats = {}
    for r in csv.DictReader(open(statf, encoding="utf-8-sig")):
        if kind and r.get("kind") != kind: continue
        if r["player_uid"] in groups: stats[r["player_uid"]] = r
    return groups, stats

POOLS = {
    "WE": load_pool(D / "we-attributes-full.csv", D / "we-league-player-season-stats-league-2029-30.csv"),
    "J1": load_pool(D / "j1-attributes-full.csv", Path.home() / "workspace/gamba-career/data/save-extract-2027-04-07/j1-player-season-stats-clean.csv", kind="league"),
}

METRICS = ["goals","assists","expected_goals","expected_assists","shots","shots_on_target","key_passes",
 "progressive_passes","dribbles","crosses_attempted","crosses_completed","passes_attempted","passes_completed",
 "pressures_attempted","pressures_completed","tackles_attempted","tackles_completed","interceptions",
 "clearances","aerial_challenges_attempted","distance_km","high_intensity_sprints","fouls_made"]
MJ = {"goals":"得点","assists":"アシスト","expected_goals":"xG","expected_assists":"xA","shots":"シュート",
 "shots_on_target":"枠内","key_passes":"キーパス","progressive_passes":"プログレッシブパス","dribbles":"ドリブル成功",
 "crosses_attempted":"クロス試行","crosses_completed":"クロス成功","passes_attempted":"パス試行","passes_completed":"パス成功",
 "pressures_attempted":"プレス試行","pressures_completed":"プレス成功","tackles_attempted":"タックル試行",
 "tackles_completed":"タックル成功","interceptions":"インターセプト","clearances":"クリア",
 "aerial_challenges_attempted":"空中戦試行","distance_km":"走行距離","high_intensity_sprints":"スプリント","fouls_made":"ファウル"}

out = {}
for name, (groups, stats) in POOLS.items():
    out[name] = {}
    for g in ORDER:
        members = {u: r for u, (gg, r) in groups.items() if gg == g}
        srows = [stats[u] for u in members if u in stats]
        mins = sum(num(r, "minutes") for r in srows)
        abil = {a: sum(float(r[a]) for r in members.values()) / len(members) for a in ATTRS} if members else {}
        st = {}
        for m in METRICS:
            if srows and m in srows[0]: st[m] = sum(num(r, m) for r in srows) / mins * 90 if mins else 0.0
        if srows and mins:
            tt = lambda k: sum(num(r, k) for r in srows)
            st["pass_pct"] = tt("passes_completed") / tt("passes_attempted") * 100
            st["cross_pct"] = tt("crosses_completed") / tt("crosses_attempted") * 100 if tt("crosses_attempted") else 0
            st["xg_per_shot"] = tt("expected_goals") / tt("shots") if tt("shots") else 0
            st["conv"] = tt("goals") / tt("shots") * 100 if tt("shots") else 0
            st["goals_minus_xg"] = tt("goals") - tt("expected_goals")
        out[name][g] = {"n": len(members), "n_stats": len(srows), "minutes": mins, "abil": abil, "stats": st}
        print(f"{name} {g}: 能力{n if False else len(members)}人 / スタッツ{len(srows)}人 {int(mins)}分")

import json
json.dump(out, open(D / "position-groups.json", "w"), ensure_ascii=False)
print("\n== 群別の能力値: リーグ差が大きい項目（WE-J1） ==")
for g in ORDER:
    diffs = sorted(((out["WE"][g]["abil"][a] - out["J1"][g]["abil"][a], a) for a in ATTRS), key=lambda x: -abs(x[0]))[:5]
    print(g, " | ".join(f"{JP[a]}{d:+.2f}" for d, a in diffs))
print("\n== 群別の全体平均（36項目）と対11基準の突出 ==")
for name in ("WE", "J1"):
    for g in ORDER:
        ab = out[name][g]["abil"]
        if not ab: continue
        mean = sum(ab.values()) / len(ab)
        top = sorted(ab.items(), key=lambda kv: -kv[1])[:3]
        bot = sorted(ab.items(), key=lambda kv: kv[1])[:3]
        print(f"{name} {g} 平均{mean:.2f} | 高: " + " ".join(f"{JP[a]}{v:.1f}" for a, v in top) + " | 低: " + " ".join(f"{JP[a]}{v:.1f}" for a, v in bot))

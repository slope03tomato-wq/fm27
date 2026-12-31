#!/usr/bin/env python3
"""Q-1405検証: 能力値ベースの特徴づけがスタッツに反映されているか。"""
import csv, ast
from pathlib import Path

D = Path(__file__).parent

def num(r, k):
    try: return float(r.get(k) or 0)
    except (ValueError, TypeError): return 0.0

def load_attrs(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    fp = {}
    for r in rows:
        pos = ast.literal_eval(r["positions"]); gk = pos.get("gk", 1)
        best_out = max(v for k, v in pos.items() if k != "gk")
        if gk >= 15 and gk >= best_out: continue
        primary = max(pos.items(), key=lambda kv: kv[1])[0]
        grp = "FW" if primary == "stc" else ("DF" if primary in ("dc","dl","dr","sw","wbl","wbr") else "MF")
        fp[r["player_uid"]] = (grp, r)
    return fp

def load_stats(path, uidset, kind=None):
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    return [r for r in rows if (not kind or r.get("kind") == kind) and r["player_uid"] in uidset]

we_fp = load_attrs(D / "we-attributes-full.csv")
j1_fp = load_attrs(D / "j1-attributes-full.csv")
S = {
    "WE": load_stats(D / "we-league-player-season-stats-league-2029-30.csv", set(we_fp)),
    "J1": load_stats(Path.home() / "workspace/gamba-career/data/save-extract-2027-04-07/j1-player-season-stats-clean.csv", set(j1_fp), kind="league"),
}

def agg(rows):
    t = {}
    mins = sum(num(r, "minutes") for r in rows)
    for k in ["goals","assists","expected_goals","expected_assists","shots","shots_on_target",
              "key_passes","clear_cut_chances_created","dribbles","pressures_attempted","pressures_completed",
              "tackles_attempted","fouls_made","fouls_against","distance_km","high_intensity_sprints",
              "crosses_attempted","crosses_completed","passes_attempted","passes_completed",
              "aerial_challenges_attempted","penalties_taken","penalties_scored","free_kick_shots","offsides"]:
        if rows and k in rows[0]:
            t[k] = sum(num(r, k) for r in rows)
    t["minutes"] = mins
    return t

A = {n: agg(r) for n, r in S.items()}
for n, t in A.items():
    m = t["minutes"]
    print(f"== {n} (分 {int(m)}) ==")
    print(f"  xG/shot {t['expected_goals']/t['shots']:.3f} | 得点率(goals/shots) {t['goals']/t['shots']*100:.1f}% | 枠内率 {t['shots_on_target']/t['shots']*100:.1f}% | goals-xG {t['goals']-t['expected_goals']:+.1f}")
    print(f"  プレス成功率 {t['pressures_completed']/t['pressures_attempted']*100:.1f}% | プレス試行/90 {t['pressures_attempted']/m*90:.2f} | タックル試行/90 {t['tackles_attempted']/m*90:.2f} | ファウル/90 {t['fouls_made']/m*90:.2f}（受けた {t['fouls_against']/m*90:.2f}）")
    print(f"  CCC生成/90 {t['clear_cut_chances_created']/m*90:.3f} | アシスト-xA {t['assists']-t['expected_assists']:+.1f} | オフサイド/90 {t['offsides']/m*90:.2f}")
    print(f"  PK {int(t['penalties_scored'])}/{int(t['penalties_taken'])} | FKシュート/90 {t['free_kick_shots']/m*90:.3f}")

# FW限定: 決定力の検証
for n, fp, rows in [("WE", we_fp, S["WE"]), ("J1", j1_fp, S["J1"])]:
    fw_uids = {u for u, (g, _) in fp.items() if g == "FW"}
    fw = [r for r in rows if r["player_uid"] in fw_uids]
    t = agg(fw)
    fin = sum(float(r["finishing"]) for _, (g, r) in ((u, fp[u]) for u in fw_uids)) / len(fw_uids)
    print(f"{n} FW {len(fw_uids)}人: 決定力平均 {fin:.2f} | xG/shot {t['expected_goals']/t['shots']:.3f} | 得点率 {t['goals']/t['shots']*100:.1f}% | goals-xG {t['goals']-t['expected_goals']:+.1f} | シュート/90 {t['shots']/t['minutes']*90:.2f}")
# MF限定: 創造の検証
for n, fp, rows in [("WE", we_fp, S["WE"]), ("J1", j1_fp, S["J1"])]:
    mf_uids = {u for u, (g, _) in fp.items() if g == "MF"}
    mf = [r for r in rows if r["player_uid"] in mf_uids]
    t = agg(mf)
    vis = sum(float(r["vision"]) for _, (g, r) in ((u, fp[u]) for u in mf_uids)) / len(mf_uids)
    print(f"{n} MF {len(mf_uids)}人: 視野平均 {vis:.2f} | キーパス/90 {t['key_passes']/t['minutes']*90:.2f} | xA/90 {t['expected_assists']/t['minutes']*90:.3f} | CCC/90 {t['clear_cut_chances_created']/t['minutes']*90:.3f}")

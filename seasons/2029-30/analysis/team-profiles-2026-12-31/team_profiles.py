# -*- coding: utf-8 -*-
"""リーグ内チーム別プロファイル集計: 能力値（FP平均）とスタッツ（チーム/試合）を自リーグ平均と比較する。"""
import csv, ast, json, re, statistics as st

ATTRS36 = ["corners","crossing","dribbling","finishing","first_touch","free_kick_taking","heading","long_shots","long_throws","marking","passing","penalty_taking","tackling","technique","aggression","anticipation","bravery","composure","concentration","decisions","determination","flair","leadership","off_the_ball","positioning","teamwork","vision","work_rate","acceleration","agility","balance","jumping_reach","natural_fitness","pace","stamina","strength"]
JP = {"corners":"コーナー","crossing":"クロス","dribbling":"ドリブル","finishing":"決定力","first_touch":"トラップ","free_kick_taking":"フリーキック","heading":"ヘディング","long_shots":"ロングシュート","long_throws":"ロングスロー","marking":"マーキング","passing":"パス","penalty_taking":"PK","tackling":"タックル","technique":"テクニック","aggression":"積極性","anticipation":"予測力","bravery":"勇敢さ","composure":"冷静さ","concentration":"集中力","decisions":"判断力","determination":"決断力","flair":"ひらめき","leadership":"リーダーシップ","off_the_ball":"オフザボール","positioning":"ポジショニング","teamwork":"チームワーク","vision":"視野","work_rate":"運動量","acceleration":"加速","agility":"敏捷性","balance":"バランス","jumping_reach":"ジャンプ到達点","natural_fitness":"天然の体力","pace":"ペース","stamina":"スタミナ","strength":"強さ"}
TOT = ["goals","expected_goals","shots","shots_on_target","shots_outside_box","assists","expected_assists","key_passes","clear_cut_chances_created","passes_attempted","passes_completed","progressive_passes","crosses_attempted","crosses_completed","dribbles","tackles_completed","interceptions","pressures_attempted","pressures_completed","fouls_made","aerial_challenges_attempted","distance_km","high_intensity_sprints","goals_allowed","clearances"]
RATE = [("パス成功率","passes_completed","passes_attempted"),("クロス成功率","crosses_completed","crosses_attempted"),("枠内率","shots_on_target","shots"),("タックル成功率","tackles_completed",None),("プレス成功率","pressures_completed","pressures_attempted")]

def load_attr(path):
    out = {}
    for r in csv.DictReader(open(path, encoding="utf-8-sig")):
        pos = ast.literal_eval(r["positions"]); gk = pos.get("gk", 1)
        best_out = max(v for k, v in pos.items() if k != "gk")
        r["_fp"] = not (gk >= 15 and gk >= best_out)
        r["_ca"] = int(re.search(r"current=(\d+)", r["ca"]).group(1))
        out[r["player_uid"]] = r
    return out

def league_block(attr_path, stats_path, kind_filter=None):
    attrs = load_attr(attr_path)
    clubs = {}
    for r in attrs.values():
        if r["_fp"]:
            clubs.setdefault(r["club_name"], {"fp": []})["fp"].append(r)
    srows = [r for r in csv.DictReader(open(stats_path, encoding="utf-8-sig")) if kind_filter is None or r.get("kind") == kind_filter]
    for r in srows:
        c = clubs.setdefault(r["club_name"], {"fp": []})
        c.setdefault("stats", []).append(r)
    # リーグ所属クラブの判定: FP10人以上 かつ リーグ戦スタッツがあるクラブだけを対象にする
    # （スカウトプールにはカップ対戦等で他リーグ所属の少数選手が混ざるため）
    clubs = {n: c for n, c in clubs.items() if len(c["fp"]) >= 10 and c.get("stats")}
    # 能力値
    league_fp = [r for rs in clubs.values() for r in rs["fp"]]
    league_mean = {a: st.mean(float(r[a]) for r in league_fp) for a in ATTRS36}
    league_ca = st.mean(r["_ca"] for r in league_fp)
    teams = {}
    for name, c in clubs.items():
        fp = c["fp"]
        if not fp: continue
        tm = {a: st.mean(float(r[a]) for r in fp) for a in ATTRS36}
        teams[name] = {"n_fp": len(fp), "ca": round(st.mean(r["_ca"] for r in fp), 1),
                       "attr": {a: round(tm[a], 2) for a in ATTRS36},
                       "attr_dev": {a: round(tm[a] - league_mean[a], 2) for a in ATTRS36}}
    for a in ATTRS36:
        ranked = sorted(teams, key=lambda t: -teams[t]["attr"][a])
        for i, t in enumerate(ranked): teams[t].setdefault("attr_rank", {})[a] = i + 1
    # スタッツ
    def agg(rows):
        tot = {k: sum(float(r[k] or 0) for r in rows) for k in TOT}
        mins = sum(float(r["minutes"] or 0) for r in rows)
        per = {k: tot[k] / (mins / 990) for k in TOT}
        rates = {"パス成功率": tot["passes_completed"] / tot["passes_attempted"] * 100 if tot["passes_attempted"] else 0,
                 "クロス成功率": tot["crosses_completed"] / tot["crosses_attempted"] * 100 if tot["crosses_attempted"] else 0,
                 "枠内率": tot["shots_on_target"] / tot["shots"] * 100 if tot["shots"] else 0,
                 "プレス成功率": tot["pressures_completed"] / tot["pressures_attempted"] * 100 if tot["pressures_attempted"] else 0,
                 "xG/シュート": tot["expected_goals"] / tot["shots"] if tot["shots"] else 0,
                 "得点−xG": tot["goals"] - tot["expected_goals"],
                 "枠外シュート率": tot["shots_outside_box"] / tot["shots"] * 100 if tot["shots"] else 0}
        return {"minutes": mins, "per_match": {k: round(v, 2) for k, v in per.items()}, "rates": {k: round(v, 3) for k, v in rates.items()}}
    league_stats = agg(srows)
    for name, c in clubs.items():
        if name in teams and c.get("stats"):
            teams[name]["stats"] = agg(c["stats"])
    keys = list(league_stats["per_match"]) + list(league_stats["rates"])
    for k in keys:
        src = "per_match" if k in league_stats["per_match"] else "rates"
        ranked = sorted([t for t in teams if "stats" in teams[t]], key=lambda t: -teams[t]["stats"][src][k])
        for i, t in enumerate(ranked): teams[t].setdefault("stat_rank", {})[k] = i + 1
    return {"n_teams": len(teams), "league_attr_mean": {a: round(v, 2) for a, v in league_mean.items()}, "league_ca": round(league_ca, 1),
            "league_stats": league_stats, "teams": teams}

out = {"WE": league_block("/home/hatch/workspace/fm-saves/exports/we-attributes-full.csv", "/home/hatch/workspace/fm-saves/exports/we-league-player-season-stats-league-2029-30.csv"),
       "J1": league_block("/home/hatch/workspace/fm-saves/exports/j1-attributes-full.csv", "/home/hatch/workspace/gamba-career/data/save-extract-2027-04-07/j1-player-season-stats-clean.csv", "league")}
json.dump(out, open("/home/hatch/workspace/fm-saves/exports/team-profiles.json", "w"), ensure_ascii=False, indent=1)
for lg, b in out.items():
    print(f"== {lg}: {b['n_teams']}チーム, リーグCA平均 {b['league_ca']}")
    for t, d in b["teams"].items():
        top = sorted(d["attr_dev"].items(), key=lambda kv: -kv[1])[:3]
        bot = sorted(d["attr_dev"].items(), key=lambda kv: kv[1])[:3]
        print(f"  {t}: FP{d['n_fp']}人 CA{d['ca']} 強み {[(JP[a], v) for a, v in top]} 弱み {[(JP[a], v) for a, v in bot]}")

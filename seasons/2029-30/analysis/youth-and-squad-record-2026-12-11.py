#!/usr/bin/env python3
"""Q-024: ノジマ自選手20人の1回記録(価値・週給・出場率)を .fmlens メタデータから抽出。
役割(squad status)・契約満了・加入日・練習はメタデータにフィールドが無い(確認済み)。
昨季CSV(fmsh系)の Value/Wage/Contract end を照合材料として併記する。
"""
import csv, glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fmlens_metadata import latest_metadata, usable_season_stats

BASE = os.path.dirname(os.path.abspath(__file__))
files = sorted(glob.glob(os.path.join(BASE, "data/2029-30/fmlens/*.fmlens")))

snaps = []  # (date, comp, players_nojima)
for f in files:
    m = latest_metadata(f)
    date = os.path.basename(f)[:10]
    snaps.append((date, os.path.basename(f), m))

def nojima_side(m):
    return "home" if m["home"]["uid"] == 2000228393 else "away"

out = {"files": [], "players": {}, "team_matches_by_snapshot": {}}
for date, fn, m in snaps:
    side = nojima_side(m)
    comp = (m.get("competition") or {}).get("name")
    out["files"].append({"date": date, "file": fn, "competition": comp, "nojima_side": side,
                         "teams": [m["home"].get("name"), m["away"].get("name")], "matchDate": m.get("matchDate")})
    ps = [p for p in m["players"] if p["team"] == side]
    # チーム試合数(試合前時点): 先発数の最大値で推定し、出場分最大/90と併記
    tm = {}
    for slot in ("league", "cup", "clubTotal"):
        starts, mins = [], []
        for p in ps:
            s = usable_season_stats(p)
            if s and s.get(slot):
                starts.append(s[slot].get("starts") or 0)
                mins.append(s[slot].get("minutes") or 0)
        tm[slot] = {"max_starts": max(starts) if starts else 0, "max_minutes": max(mins) if mins else 0}
    out["team_matches_by_snapshot"][date] = tm
    for p in ps:
        prof = p.get("profile") or {}
        rec = out["players"].setdefault(p["displayName"], {"history": []})
        s = usable_season_stats(p)
        def slotd(k):
            if not s or not s.get(k): return None
            d = s[k]
            return {x: d.get(x) for x in ("minutes", "starts", "substituteAppearances", "ratedAppearances", "goals", "assists", "ratingSumTimes10") if x in d} or \
                   {x: d.get(x) for x in list(d)[:14]}
        rec["history"].append({
            "date": date, "shirt": p.get("shirtNumber"), "position": p.get("position"),
            "anomaly": (prof.get("potentialAbility") or 0) > 200,
            "dob": prof.get("dateOfBirth"), "weeklyWage": prof.get("weeklyWage"),
            "guideValueGbp": prof.get("guideValueGbp"), "CA": prof.get("currentAbility"),
            "PA": prof.get("potentialAbility"), "reputation": prof.get("currentReputation"),
            "morale": prof.get("morale"), "condition": prof.get("condition"),
            "matchSharpness": prof.get("matchSharpness"),
            "league": slotd("league"), "cup": slotd("cup"), "clubTotal": slotd("clubTotal"),
            "friendly_minutes": (s.get("friendly") or {}).get("minutes") if s else None,
        })
        rec["attributes_latest"] = p.get("attributes")
        rec["familiarities"] = p.get("positionFamiliarities")

# 昨季CSV照合
csvrows = {}
for f in glob.glob(os.path.join(BASE, "data/2029-30/csv/fmsh_*.csv")):
    with open(f, encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            name = r.get("Player")
            if name:
                csvrows.setdefault(name, []).append({k: r.get(k) for k in
                    ("Club", "Season", "Value", "Asking", "Wage (weekly)", "Wage", "Contract end", "CA", "PA", "Age") if r.get(k)})
out["csv_last_season"] = {n: csvrows[n] for n in out["players"] if n in csvrows}

with open(os.path.join(BASE, "youth-and-squad-record-2026-12-11.json"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1)

print(json.dumps(out["files"], ensure_ascii=False, indent=1))
print("TEAM", json.dumps(out["team_matches_by_snapshot"], ensure_ascii=False))
print("PLAYERS", len(out["players"]))
for n, r in sorted(out["players"].items()):
    h = r["history"][-1]
    print(n, "| first", r["history"][0]["date"], "last", h["date"], "| dob", h["dob"], "shirt", h["shirt"],
          "pos", h["position"], "anom", h["anomaly"], "| wage", h["weeklyWage"], "valGBP", h["guideValueGbp"],
          "CA/PA", h["CA"], h["PA"], "rep", h["reputation"], "| L", h["league"], "| C", h["cup"], "| club", h["clubTotal"],
          "| wage_hist", [(x["date"][5:], x["weeklyWage"], x["guideValueGbp"]) for x in r["history"]])
print("CSV", json.dumps(out["csv_last_season"], ensure_ascii=False, indent=1))

# --- 図: 出場率(クラブ分/900) x 価値、2029-10-24時点の正常レコードのみ ---
if __name__ == "__main__" and "--fig" in sys.argv:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = "Noto Sans CJK JP"
    fig, ax = plt.subplots(figsize=(9, 5.2))
    for n, r in out["players"].items():
        h = r["history"][-1]
        if h["anomaly"] or h["date"] != "2029-10-24":
            continue
        tm = (h["clubTotal"] or {}).get("minutes") or 0
        ax.scatter(tm / 9, h["guideValueGbp"] / 1000, s=55, color="#c8102e", zorder=3)
        ax.annotate(n.split()[-1], (tm / 9, h["guideValueGbp"] / 1000),
                    fontsize=8, xytext=(4, 4), textcoords="offset points")
    ax.set_xlabel("出場率 %（クラブ出場分 ÷ 900分、2029-10-24試合前）")
    ax.set_ylabel("価値 £千（guideValueGbp）")
    ax.set_title("ノジマ自選手: 出場率と価値（Otake異常・Shinbori/Hemmi時点違いを除く17人）")
    ax.grid(alpha=.3)
    fig.tight_layout()
    fig.savefig(os.path.join(BASE, "youth-and-squad-record-2026-12-11.png"), dpi=150)
    print("fig ok")

#!/usr/bin/env python3
"""Q-1406: FM27側（WE・J1両セーブ）のチーム/90を集計し、04テンプレートへ入力する。"""
import csv
from pathlib import Path

D = Path(__file__).parent
DS = Path.home() / "workspace/user/files/big5_stats/big5_stats_2023-24_to_2025-26"

def num(r, k):
    try: return float(r.get(k) or 0)
    except (ValueError, TypeError): return 0.0

def team90(path, kind=None):
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    if kind: rows = [r for r in rows if r.get("kind") == kind]
    mins = sum(num(r, "minutes") for r in rows)
    t90 = mins / 990.0  # 11人×90分 = チーム90分換算
    def per(k): return sum(num(r, k) for r in rows) / t90
    def tot(k): return sum(num(r, k) for r in rows)
    out = {}
    out["goals"] = per("goals"); out["assists"] = per("assists")
    out["non_penalty_goals"] = out["goals"] - per("penalties_scored")
    out["shots"] = per("shots"); out["shots_on_target"] = per("shots_on_target")
    out["shots_on_target_pct"] = tot("shots_on_target") / tot("shots") * 100
    out["goal_conversion_pct"] = tot("goals") / tot("shots") * 100
    out["xg"] = per("expected_goals"); out["npxg"] = per("non_penalty_expected_goals")
    out["xg_per_shot"] = tot("expected_goals") / tot("shots")
    out["goals_minus_xg"] = out["goals"] - out["xg"]
    out["clear_cut_chances"] = per("clear_cut_chances_created")
    out["passes_attempted"] = per("passes_attempted"); out["passes_completed"] = per("passes_completed")
    out["pass_completion_pct"] = tot("passes_completed") / tot("passes_attempted") * 100
    out["progressive_passes"] = per("progressive_passes")
    out["key_passes"] = per("key_passes"); out["open_play_key_passes"] = per("open_play_key_passes")
    out["xa"] = per("expected_assists")
    out["crosses_attempted_fbref"] = per("crosses_attempted")
    out["open_play_crosses_attempted"] = per("open_play_crosses_attempted")
    out["open_play_crosses_completed"] = per("open_play_crosses_completed")
    if tot("open_play_crosses_attempted"): out["open_play_cross_completion_pct"] = tot("open_play_crosses_completed") / tot("open_play_crosses_attempted") * 100
    out["successful_dribbles"] = per("dribbles")
    out["tackles_attempted"] = per("tackles_attempted"); out["tackles_won"] = per("tackles_completed")
    out["tackle_success_pct"] = tot("tackles_completed") / tot("tackles_attempted") * 100
    out["interceptions"] = per("interceptions"); out["clearances"] = per("clearances"); out["blocks"] = per("blocks")
    out["pressures_attempted"] = per("pressures_attempted"); out["pressures_completed"] = per("pressures_completed")
    out["aerial_duels_attempted"] = per("aerial_challenges_attempted")
    out["penalties_scored"] = per("penalties_scored"); out["penalties_attempted"] = per("penalties_taken")
    if tot("penalties_taken"): out["penalty_conversion_pct"] = tot("penalties_scored") / tot("penalties_taken") * 100
    out["offsides"] = per("offsides"); out["fouls_committed"] = per("fouls_made"); out["fouls_won"] = per("fouls_against")
    if rows and "yellow_cards" in rows[0]: out["yellow_cards"] = per("yellow_cards")
    if rows and "red_cards" in rows[0]: out["red_cards"] = per("red_cards")
    out["distance_km"] = per("distance_km"); out["sprints"] = per("high_intensity_sprints")
    out["possession_pct"] = 50.0  # リーグ平均は定義上50
    return out

FM = {
    "WE": team90(D / "we-league-player-season-stats-league-2029-30.csv"),
    "J1": team90(Path.home() / "workspace/gamba-career/data/save-extract-2027-04-07/j1-player-season-stats-clean.csv", kind="league"),
}
for n, d in FM.items():
    print(n, {k: round(v, 3) for k, v in list(d.items())[:8]}, "...")

# 04へ入力（元列は保持し、fm27_we_league / fm27_j1 / diff列を足す）
rows = list(csv.DictReader(open(DS / "04_fm27_input_template.csv", encoding="utf-8-sig")))
fields = list(rows[0].keys()) + ["fm27_we_league", "fm27_j1", "diff_we_minus_real", "diff_j1_minus_real"]
with open(DS / "04_fm27_input_filled.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields); w.writeheader()
    for r in rows:
        key = r["item_en"]
        real = r["real_big5_reference"]
        for col, src in [("fm27_we_league", FM["WE"]), ("fm27_j1", FM["J1"])]:
            if key in src: r[col] = f"{src[key]:.4g}"
        for dcol, src in [("diff_we_minus_real", FM["WE"]), ("diff_j1_minus_real", FM["J1"])]:
            if key in src and real:
                try: r[dcol] = f"{src[key] - float(real):.4g}"
                except ValueError: pass
        w.writerow(r)
print("wrote", DS / "04_fm27_input_filled.csv")

# 01のbig5平均との差分サマリ（主要項目）
ref = {r["item_en"]: r for r in csv.DictReader(open(DS / "01_team_league_per90.csv", encoding="utf-8-sig"))}
print("\n項目 | 現実big5 | WE | J1 | WE差% | J1差%")
for k in ["goals","assists","shots","shots_on_target","xg","xg_per_shot","passes_attempted","pass_completion_pct","progressive_passes","key_passes","xa","crosses_attempted_fbref","successful_dribbles","tackles_attempted","tackles_won","tackle_success_pct","interceptions","clearances","blocks","pressures_attempted","aerial_duels_attempted","corners","penalties_attempted","penalty_conversion_pct","offsides","fouls_committed","distance_km","sprints"]:
    b = ref.get(k, {}).get("big5_weighted_avg", "")
    if not b or k not in FM["WE"]: continue
    bv = float(b)
    print(f"{k}: {bv:.3f} | {FM['WE'][k]:.3f} | {FM['J1'][k]:.3f} | {(FM['WE'][k]-bv)/bv*100:+.1f}% | {(FM['J1'][k]-bv)/bv*100:+.1f}%")

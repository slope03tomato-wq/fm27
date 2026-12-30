# -*- coding: utf-8 -*-
"""Q-1371: INAC戦（2029-11-21）の台帳ドラフト2種を作る。
- inac-ledger-rows.csv: player-stats 台帳（player-stats-by-match-2026-12-22.csv）
  の様式で、両チーム36人分。出典は inac-player-stats-final.csv（公式）と
  replay のフレーム在場（minutes_est・slot_in_match）。
  opponent は行のチームから見た相手、score は行のチーム視点のスコアで書く
  （本台帳への結合時に統括が最終チェックする前提のドラフト）。
- inac-match-stats-row.csv: match-stats 台帳の様式で1行。
"""
import csv
import importlib.util
import json
import pathlib

BASE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("V", BASE / "postmatch-verification.py")
V = importlib.util.module_from_spec(spec)
spec.loader.exec_module(V)

LEDGER_HEADER = ["record_type", "date", "competition", "opponent", "score",
                 "player_id", "player_name", "name_status", "shirt_number",
                 "slot_in_match", "starter", "subbed_on_min", "subbed_off_min",
                 "minutes_est", "matches", "roster_matches", "appeared",
                 "rating_final", "goals", "assists", "xg", "xa", "shots",
                 "shotsOnTarget", "blockedShots", "clearCutChances",
                 "hitWoodwork", "penalties", "ownGoals", "passes",
                 "passesCompleted", "keyPasses", "progressivePasses", "crosses",
                 "crossesCompleted", "dribbles", "tacklesAttempted",
                 "tacklesWon", "keyTackles", "interceptions", "clearances",
                 "aerials", "aerialsWon", "throwIns", "corners",
                 "defensiveFreeKicks", "attackingFreeKicks", "fouls", "fouled",
                 "shotsFaced", "savesHeld", "savesParried", "savesTipped",
                 "distanceM", "saves_total", "pass_success_pct"]
STAT_COLS = LEDGER_HEADER[18:56]

rows = []
for pid, pl in V.PLAYERS.items():
    r = V.PSTATS[pid]
    team = pl["team"]
    mins = V.minutes_present(pid)
    appeared = 1 if mins > 0 else 0
    saves_total = (int(r["savesHeld"]) + int(r["savesParried"])
                   + int(r["savesTipped"]))
    passes = int(r["passes"])
    psp = round(int(r["passesCompleted"]) / passes * 100, 1) if passes else 0
    row = {
        "record_type": "match", "date": "2029-11-21", "competition": "WEリーグ",
        "opponent": "INAC神戸レオネッサ" if team == "home" else "ノジマステラ神奈川相模原",
        "score": "0-1" if team == "home" else "1-0",
        "player_id": pid, "player_name": pl["name"],
        "name_status": "confirmed", "shirt_number": r["shirt"],
        "slot_in_match": V.PID2ENT[pid],
        "starter": 0 if r["isSubstitute"] == "true" else 1,
        "subbed_on_min": r["subbedOnMinute"],
        "subbed_off_min": r["subbedOffMinute"],
        "minutes_est": mins, "matches": 1, "roster_matches": 1,
        "appeared": appeared, "rating_final": r["rating"],
        "saves_total": saves_total, "pass_success_pct": psp,
    }
    for c in STAT_COLS:
        if c in ("saves_total", "pass_success_pct"):
            continue
        row[c] = r[c]
    rows.append(row)

# replay に現れない未出場の控え（選手CSVにのみ居る4人）も行を作る
seen = {r["player_id"] for r in rows}
for pid_s, r in V.PSTATS.items():
    if pid_s in seen:
        continue
    team = r["team"]
    row = {
        "record_type": "match", "date": "2029-11-21", "competition": "WEリーグ",
        "opponent": "INAC神戸レオネッサ" if team == "home" else "ノジマステラ神奈川相模原",
        "score": "0-1" if team == "home" else "1-0",
        "player_id": pid_s, "player_name": r["name"],
        "name_status": "confirmed", "shirt_number": r["shirt"],
        "slot_in_match": "", "starter": 0,
        "subbed_on_min": r["subbedOnMinute"],
        "subbed_off_min": r["subbedOffMinute"],
        "minutes_est": 0.0, "matches": 1, "roster_matches": 1,
        "appeared": 0, "rating_final": r["rating"],
        "saves_total": (int(r["savesHeld"]) + int(r["savesParried"])
                        + int(r["savesTipped"])),
        "pass_success_pct": 0,
    }
    for c in STAT_COLS:
        if c in ("saves_total", "pass_success_pct"):
            continue
        row[c] = r[c]
    rows.append(row)

rows.sort(key=lambda r: (0 if r["opponent"] == "INAC神戸レオネッサ" else 1,
                         r["slot_in_match"] if r["slot_in_match"] != "" else 99))
with (BASE / "inac-ledger-rows.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=LEDGER_HEADER)
    w.writeheader()
    for r in rows:
        w.writerow(r)

# match-stats ドラフト行
T = V.TSTATS
poss_pct = round(T["home"]["possessionTime"]
                 / (T["home"]["possessionTime"] + T["away"]["possessionTime"]) * 100, 1)
ms_header = ["date", "competition", "opponent", "venue", "score_nojima",
             "score_opponent", "possession_pct_nojima", "xg_nojima",
             "xg_opponent", "shots_nojima", "shots_opponent",
             "shots_on_target_nojima", "shots_on_target_opponent",
             "passes_nojima", "passes_opponent", "pass_success_nojima",
             "pass_success_opponent", "final_third_passes_nojima",
             "final_third_passes_opponent", "final_third_arrivals_nojima",
             "final_third_arrivals_opponent", "crosses_nojima",
             "crosses_opponent", "crosses_completed_nojima",
             "crosses_completed_opponent", "corners_nojima", "corners_opponent",
             "fouls_nojima", "fouls_opponent", "source", "status", "notes"]
ms_row = {
    "date": "2029-11-21", "competition": "WEリーグ",
    "opponent": "INAC神戸レオネッサ", "venue": "ホーム",
    "score_nojima": 0, "score_opponent": 1,
    "possession_pct_nojima": poss_pct,
    "xg_nojima": round(T["home"]["xg"], 3), "xg_opponent": round(T["away"]["xg"], 3),
    "shots_nojima": T["home"]["shots"], "shots_opponent": T["away"]["shots"],
    "shots_on_target_nojima": T["home"]["shotsOnTarget"],
    "shots_on_target_opponent": T["away"]["shotsOnTarget"],
    "passes_nojima": T["home"]["passes"], "passes_opponent": T["away"]["passes"],
    "pass_success_nojima": T["home"]["passesCompleted"],
    "pass_success_opponent": T["away"]["passesCompleted"],
    "final_third_passes_nojima": T["home"]["finalThirdPasses"],
    "final_third_passes_opponent": T["away"]["finalThirdPasses"],
    "final_third_arrivals_nojima": "", "final_third_arrivals_opponent": "",
    "crosses_nojima": T["home"]["crosses"], "crosses_opponent": T["away"]["crosses"],
    "crosses_completed_nojima": T["home"]["crossesCompleted"],
    "crosses_completed_opponent": T["away"]["crossesCompleted"],
    "corners_nojima": T["home"]["corners"], "corners_opponent": T["away"]["corners"],
    "fouls_nojima": T["home"]["fouls"], "fouls_opponent": T["away"]["fouls"],
    "source": "fmlens解析", "status": "ドラフト（Q-1371）",
    "notes": "2026-12-30 試合後検証（Q-1371）で作成したドラフト。数値は新形式の最終フレーム累計（inac-team-stats-final.json）が正本。ファイナルサード到達数は teamStats に含まれないため空欄",
}
with (BASE / "inac-match-stats-row.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=ms_header)
    w.writeheader()
    w.writerow(ms_row)
print("ledger rows:", len(rows), "／ match-stats row written")

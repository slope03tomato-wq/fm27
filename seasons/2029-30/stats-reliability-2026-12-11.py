#!/usr/bin/env python3
"""手持ちFM27選手スタッツの分布集計 (2026-12-11)

主データ: data/2029-30/csv/fmsh_base_*.csv
  MANIFEST.csv の記載「昨季同リーグ他チーム選手スタッツCSV(ポジション別)」。
  実際は自チーム(ノジマ)の選手も含む WEリーグ 161人・重複IDなし。
  Season列は空欄、大会範囲はCSVからは特定できない (出場13-43試合)。
  全員 1,000分以上 = 書き出し時に出場時間の下限フィルタが掛かっていたとみられる。
出場時間: GKのみ Minutes 列あり。フィールドは Minutes per Game x Total Appearances で復元
  (Passes Attempted / (Passes Attempted /90) x 90 と一致することを確認済み)。
除外: player_attributes_* (能力値のみ・今季ノジマ18人), fmsh_meutime_* (昨季自チーム26人、
  baseと重複する選手を含み列定義も別なので合算しない), match-stats ledger (チーム単位・
  詳細が埋まっているのは11試合中2試合), fmlens既存JSON (局面集計で選手別スタッツ表はない)。
四分位: 線形補間 (numpy既定と同じ)。%列はパーセント値のまま。
注意列: 'Interceptions + Recoveries' / 'Balls Recovered' 系は /90 が 49-229 と非現実的で
  書き出し側の派生列バグとみられるため suspect フラグを付け、表には使わない。
"""
import csv, glob, json, os, collections

BASE = os.path.dirname(os.path.abspath(__file__))
GROUPS = {  # ファイル名のキー -> 実態 (Position列で確認)
    "gk":   "GK",
    "def":  "CB中心 (D(C)等)",
    "wing": "SB/WB (D/WB(LR)等。ウインガーではない)",
    "dm":   "DM",
    "b2b":  "M(C)中心",
    "amc":  "AM(C)",
    "att":  "ST+ワイドAM",
}
SUSPECT = ("Interceptions + Recoveries", "Balls Recovered")
NON_STAT = {"Player","Position","Nationality","League","Club","Season","Age","Height","CA","PA",
            "Value","Asking","Wage (weekly)","Contract end","Preferred foot","Date of birth",
            "Left foot","Right foot","Player id"}

def num(s):
    try: return float((s or "").replace(",", "").replace("%", "").strip())
    except ValueError: return None

def quantile(sorted_vals, q):
    if len(sorted_vals) == 1: return sorted_vals[0]
    pos = q * (len(sorted_vals) - 1); lo = int(pos); frac = pos - lo
    return sorted_vals[lo] + frac * (sorted_vals[min(lo + 1, len(sorted_vals) - 1)] - sorted_vals[lo])

def dist(vals):
    v = sorted(x for x in vals if x is not None)
    if not v: return None
    return {"n": len(v), "min": round(v[0], 3), "q25": round(quantile(v, .25), 3),
            "median": round(quantile(v, .5), 3), "q75": round(quantile(v, .75), 3),
            "max": round(v[-1], 3), "iqr": round(quantile(v, .75) - quantile(v, .25), 3)}

out = {"meta": {}, "groups": {}}
rows_by_group = {}
for f in sorted(glob.glob(os.path.join(BASE, "data/2029-30/csv/fmsh_base_*.csv"))):
    key = os.path.basename(f).split("_")[2]
    rows = list(csv.DictReader(open(f, encoding="utf-8-sig")))
    for r in rows:  # 出場時間を復元
        r["_Minutes"] = num(r.get("Minutes")) or round(num(r["Minutes per Game"]) * num(r["Total Appearances"]))
    rows_by_group[key] = rows
    cols = {}
    for c in rows[0]:
        if c in NON_STAT or c == "_Minutes": continue
        d = dist([num(r[c]) for r in rows])
        if d:
            if any(s in c for s in SUSPECT): d["suspect"] = "派生列バグ疑い(/90が非現実的)"
            cols[c] = d
    out["groups"][key] = {
        "label": GROUPS[key], "file": os.path.basename(f), "players": len(rows),
        "clubs": dict(collections.Counter(r["Club"] for r in rows)),
        "positions": dict(collections.Counter(r["Position"] for r in rows)),
        "minutes": dist([r["_Minutes"] for r in rows]),
        "appearances": dist([num(r.get("Total Appearances")) for r in rows]) if "Total Appearances" in rows[0] else None,
        "columns": cols,
    }

ids = [r["Player id"] for rows in rows_by_group.values() for r in rows]
out["meta"] = {
    "source": "fmsh_base_*.csv (昨季・WEリーグ・ポジション別、MANIFEST.csv記載)",
    "players_total": len(ids), "unique_ids": len(set(ids)),
    "minutes_all": dist([r["_Minutes"] for rows in rows_by_group.values() for r in rows]),
    "limits": ["Season列空欄・大会範囲不明(出場13-43試合)", "全員1000分以上=下限フィルタ済みで控え選手を含まない",
               "AMCは4人のみで四分位は参考値", "ポジションは書き出し時の分類で実際の起用位置ではない",
               "今季(2029-30)のシーズン通算選手スタッツCSVはcsv/配下にない(cross-ledgerはクロス局面単位で別物)"],
    "excluded": {"player_attributes_fp/gk": "能力値のみ 今季ノジマ16+2人",
                 "fmsh_meutime": "昨季自チーム26人(0-2880分、baseと重複・列定義別)",
                 "match-stats-ledger": "チーム単位11試合、詳細あり2試合",
                 "fmlens JSON": "data/2029-30/fmlens/の6本は7-8試合の局面集計で選手別スタッツ表は見当たらず(全JSONの網羅確認はしていない・新規パースなし)"},
}

# 報告用の主要項目 (無い列はスキップ)
CORE = {
 "gk":   ["Rating","Save %","Shots Faced","Shots Faced /90","Goals Conceded per Game","Clean Sheets %",
          "Expected Goals Prevented (xGP)","xG Saved /90","Pass Completion %","Passes Completed /90","Mistakes /90"],
 "def":  ["Rating","Pass Completion %","Passes Attempted","Passes Attempted /90","Progressive Passes /90",
          "Tackles Attempted","Tackles Won /90","Tackles Won %","Interceptions /90","Clearances /90",
          "Headers Attempted","Headers Won %","Duels Won %","Pressures Attempted /90","Errors /90","xA /90","xG /90"],
 "wing": ["Rating","Pass Completion %","Passes Attempted /90","Progressive Passes /90","Crosses Attempted",
          "Crosses Attempted /90","Crosses Completed %","Key Passes /90","xA /90","Dribbles Made /90",
          "Tackles Attempted","Tackles Won /90","Tackles Won %","Headers Won %","Possession Lost /90","Distance /90","Sprints /90"],
 "dm":   ["Rating","Pass Completion %","Passes Attempted","Passes Completed /90","Progressive Passes /90",
          "Key Passes /90","Tackles Attempted","Tackles Won /90","Tackles Won %","Balls Intercepted /90",
          "Pressures Attempted /90","Headers Won %","Possession Lost /90","Distance /90","Fouls /90"],
 "b2b":  ["Rating","Pass Completion %","Passes Attempted","Key Passes /90","xA /90","xG /90","Shots Attempted",
          "Shots /90","Tackles Attempted","Tackles Won /90","Tackles Won %","Balls Intercepted /90",
          "Pressures Attempted /90","Headers Won %","Distance /90"],
 "amc":  ["Rating","Pass Completion %","Passes Attempted /90","Progressive Passes /90","Key Passes (Total)",
          "Key Passes /90","xA /90","Non-Penalty xG /90","Goals + Assists /90","Shots Attempted","Shots /90",
          "Dribbles Made /90","Possession Lost /90"],
 "att":  ["Rating","Goals","Goals /90","Non-Penalty xG /90","xG /90","xA /90","Goals + Assists /90",
          "Shots Attempted","Shots /90","Shots on Target %","xG per Shot or Header","Key Passes /90",
          "Dribbles Made /90","Crosses Attempted","Crosses Completed %","Headers Attempted","Headers Won %",
          "Offsides /90","Interceptions /90"],
}
out["core"] = {k: {c: out["groups"][k]["columns"][c] for c in v if c in out["groups"][k]["columns"]}
               for k, v in CORE.items()}
out["core_missing"] = {k: [c for c in v if c not in out["groups"][k]["columns"]] for k, v in CORE.items()}

with open(os.path.join(BASE, "stats-reliability-2026-12-11.json"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1)

for k in ["gk","def","wing","dm","b2b","amc","att"]:
    g = out["groups"][k]; m = g["minutes"]; a = g["appearances"]
    print(f"\n### {k} {g['label']} n={g['players']} 分: 中央{m['median']:.0f} [{m['q25']:.0f}-{m['q75']:.0f}] 範囲{m['min']:.0f}-{m['max']:.0f}"
          + (f" 出場: 中央{a['median']:.0f} 範囲{a['min']:.0f}-{a['max']:.0f}" if a else ""))
    print("| 項目 | n | 中央値 | 25-75% | 範囲 |")
    print("|---|---|---|---|---|")
    for c, d in out["core"][k].items():
        f = lambda x: f"{x:.0f}" if abs(x) >= 100 else f"{x:.2f}".rstrip("0").rstrip(".")
        print(f"| {c} | {d['n']} | {f(d['median'])} | {f(d['q25'])}-{f(d['q75'])} | {f(d['min'])}-{f(d['max'])} |")
print("\nmissing:", {k: v for k, v in out["core_missing"].items() if v})
print("total", out["meta"]["players_total"], out["meta"]["minutes_all"])

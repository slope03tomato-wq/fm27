# -*- coding: utf-8 -*-
"""ユーザー結論（2026-12-09）の合流に伴う検証。
入力: long-possession-analysis.json の局面明細、phenomenon-05-06-recheck.json。
出力: long-possession-user-conclusion-check.json
観点: (1)継続時間と相手ゴールへの接近（終了・最大到達位置）の関係、
(2)短く完結する攻撃（短時間でシュートまで行く局面）と奪取後15秒以内シュートの少なさ、
(3)阻害の少なさ（45秒超局面の終了エリア分布は図7集計と接続）。
"""
import json, math, statistics, pathlib

base = pathlib.Path(__file__).parent
d = json.load(open(base / "long-possession-analysis.json", encoding="utf-8"))
seq = [s for s in d["sequences_nojima"] if s["dur"] >= 0]

def third(ay):
    return "FT" if ay > 17.5 else ("MT" if ay > -17.5 else "DT")

def ranks(v):
    order = sorted(range(len(v)), key=lambda i: v[i]); r = [0] * len(v); i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]:
            j += 1
        avg = (i + j) / 2 + 1
        for k in range(i, j + 1):
            r[order[k]] = avg
        i = j + 1
    return r

def spearman(xs, ys):
    rx, ry = ranks(xs), ranks(ys); n = len(xs)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return round(num / den, 3)

bins = []
for lo, hi, label in [(0, 15, "0-15秒"), (15, 30, "15-30秒"), (30, 45, "30-45秒"), (45, 1e9, "45秒以上（ちょうど45秒の4局面を含む）")]:
    sub = [s for s in seq if lo <= s["dur"] < hi]
    bins.append({
        "bin": label, "n": len(sub), "pct_of_all": round(len(sub) / len(seq) * 100, 1),
        "shot_n": sum(1 for s in sub if s["shots"] > 0),
        "shot_rate_pct": round(sum(1 for s in sub if s["shots"] > 0) / len(sub) * 100, 1),
        "ft_end_n": sum(1 for s in sub if third(s["end_bay"]) == "FT"),
        "ft_end_pct": round(sum(1 for s in sub if third(s["end_bay"]) == "FT") / len(sub) * 100, 1),
        "median_end_bay_m": round(statistics.median(s["end_bay"] for s in sub), 1),
        "median_max_bay_m": round(statistics.median(s["max_bay"] for s in sub), 1),
    })

short = [s for s in seq if s["dur"] < 15]
short_shot = [s for s in short if s["shots"] > 0]
first_shot_15 = [s for s in seq if s["shot_el"] and min(s["shot_el"]) <= 15]

p5 = json.load(open(base / "phenomenon-05-06-recheck.json", encoding="utf-8"))["phenomenon05"]["全9試合"]["by_dir_detail"]
regain_n = sum(v["n"] for v in p5.values())
regain_shot15 = sum(v["shot15"]["hit"] for v in p5.values())

out = {
    "valid_phases": len(seq),
    "duration_vs_proximity": {
        "bins": bins,
        "spearman_duration_vs_max_bay": spearman([s["dur"] for s in seq], [s["max_bay"] for s in seq]),
        "spearman_duration_vs_end_bay": spearman([s["dur"] for s in seq], [s["end_bay"] for s in seq]),
        "note": "単調な増加（中央値・順位相関）であり、文字どおりの比例（原点を通る直線）ではない。長く続くほど前進できるという機械的要素を含むため、時間の因果効果の証明には使わない。",
    },
    "short_completed_attacks": {
        "phases_under_15s": len(short), "pct_of_all": round(len(short) / len(seq) * 100, 1),
        "under_15s_with_shot": len(short_shot),
        "under_15s_shot_rate_pct": round(len(short_shot) / len(short) * 100, 1),
        "first_shot_within_15s_phases": len(first_shot_15),
        "first_shot_within_15s_pct_of_all": round(len(first_shot_15) / len(seq) * 100, 1),
        "regain_phases_with_first_pass": regain_n,
        "regain_shot_within_15s": regain_shot15,
        "regain_shot_within_15s_pct": round(regain_shot15 / regain_n * 100, 1),
        "note": "短い局面そのものは42.1%あるが、シュートまで完結する短い局面は少ない。奪取局面は項目5の集計（1本目の方向が記録された713局面）。",
    },
}
json.dump(out, open(base / "long-possession-user-conclusion-check.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))

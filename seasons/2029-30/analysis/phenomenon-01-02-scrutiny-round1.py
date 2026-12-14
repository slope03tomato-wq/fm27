#!/usr/bin/env python3
"""現象資料 項目1・2 精査ラウンド1（2026-12-09、ルチル視点）の追加検証。
別経路の再計算:
  項目1: long-possession-analysis.json の局面明細（有効955局面）から、
         閾値感度・初シュート打ち切り・初シュート発生率・ランドマーク窓感度
         （10/15/30秒、窓が完全にある局面のみ、サード境界16.775mに統一）を再計算。
  項目2: .fmlens 9試合を再パースし、Kitahara/Shimabukuro/Kitahara以外チームの
         前進するパス（主定義）について受領後10/15/30秒窓のシュート率・xGと、
         同じシュートの重複計上（パス単位件数と一意シュート件数の差）を再計算。
出力: phenomenon-01-02-scrutiny-round1.json
"""
import collections, importlib.util, json, pathlib, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "data/2029-30/cross-ledger"))
import build_cross_ledger as B  # noqa: E402

out = {}

# ---------- 項目1 ----------
D = json.loads((BASE / "long-possession-analysis.json").read_text(encoding="utf-8"))
seq = [s for s in D["sequences_nojima"] if s["dur"] >= 0]

def rate(rows):
    n = len(rows); k = sum(1 for s in rows if s["shots"] > 0)
    return {"n": n, "shot_seqs": k, "rate_pct": round(100 * k / n, 1) if n else None}

item1 = {"valid_seqs": len(seq), "threshold_sensitivity": {}, "first_shot_truncation": {}}
for th in (20, 30, 40, 45, 50, 60, 75):
    item1["threshold_sensitivity"][str(th)] = {
        "over": rate([s for s in seq if s["dur"] > th]),
        "under": rate([s for s in seq if s["dur"] <= th])}
    trunc = lambda s: min(s["dur"], s["shot_el"][0]) if s["shot_el"] else s["dur"]
    item1["first_shot_truncation"][str(th)] = {
        "over": rate([s for s in seq if trunc(s) > th]),
        "under": rate([s for s in seq if trunc(s) <= th])}
item1["beleza_excl_over45"] = rate([s for s in seq if s["dur"] > 45 and not s["beleza"]])
item1["beleza_excl_under45"] = rate([s for s in seq if s["dur"] <= 45 and not s["beleza"]])
item1["start_third_valid"] = {
    t: {"over45": rate([s for s in seq if s["third"] == t and s["dur"] > 45]),
        "under45": rate([s for s in seq if s["third"] == t and s["dur"] <= 45])}
    for t in ("自陣サード", "ミドルサード", "ファイナルサード")}
item1["score_long_share_valid"] = {}
for lab, cond in (("リード", lambda s: s["score"] > 0), ("同点", lambda s: s["score"] == 0),
                  ("ビハインド", lambda s: s["score"] < 0)):
    rows = [s for s in seq if cond(s)]
    item1["score_long_share_valid"][lab] = {
        "n": len(rows), "over45": sum(s["dur"] > 45 for s in rows),
        "share_pct": round(100 * sum(s["dur"] > 45 for s in rows) / len(rows), 1)}
# 初シュート発生率（露出は初シュートで打ち切り。本文の発生率は全シュート・露出打ち切りなし）
haz = {}
for lo, hi in ((0, 15), (15, 30), (30, 45), (45, 60), (60, 90)):
    exp_s = ev = atrisk = 0
    for s in seq:
        first = min(s["shot_el"]) if s["shot_el"] else None
        stop = min(s["dur"], first if first is not None else s["dur"])
        if stop > lo:
            atrisk += 1; exp_s += max(0.0, min(hi, stop) - lo)
            if first is not None and lo <= first < hi:
                ev += 1
    haz[f"{lo}-{hi}秒"] = {"first_shot_events": ev, "at_risk": atrisk,
                           "exposure_min": round(exp_s / 60, 1),
                           "per_100_seq_min": round(ev / (exp_s / 60) * 100, 1) if exp_s else None}
item1["first_shot_hazard"] = haz
# ランドマーク: ファイナルサード（ball_ay>16.775m、図2と統一）、窓10/15/30秒、窓完全局面のみ
lm = {}
for t in (0, 15, 30, 45, 60):
    rows = [s for s in seq if str(t) in s["lm"] and s["lm"][str(t)]["ball_ay"] > 16.775]
    entry = {"continuing_ft": len(rows),
             "shot_next15_all": sum(any(t <= e < t + 15 for e in s["shot_el"]) for s in rows),
             "ended_in_15s_window_without_shot": sum(
                 s["dur"] < t + 15 and not any(t <= e < t + 15 for e in s["shot_el"]) for s in rows)}
    for w in (10, 15, 30):
        strict = [s for s in rows if s["dur"] >= t + w]
        k = sum(any(t <= e < t + w for e in s["shot_el"]) for s in strict)
        entry[f"strict_window{w}s"] = {"n": len(strict), "shot_seqs": k,
                                       "rate_pct": round(100 * k / len(strict), 1) if strict else None}
    lm[str(t)] = entry
item1["landmark_ft_strict_windows"] = lm
out["item1"] = item1

# ---------- 項目2: .fmlens再パースで窓感度 ----------
spec = importlib.util.spec_from_file_location(
    "kprog", BASE / "kitahara-progressive-pass-analysis.py")
K = importlib.util.module_from_spec(spec); spec.loader.exec_module(K)

matches = B.collect_matches()
id2name = {}
ordered = sorted(matches, key=lambda m: m["date"] != "2029-10-24")
# 窓ごとに extract 相当を自前で回す（15秒固定の既存関数を使わない別経路）
prog_rows = []  # (player, date, {window: (shot_bool, xg, shot_ticks tuple)})
for m in ordered:
    frames, events = B.parse(m["path"])
    frames = [f for f in frames if f["period"] < 3]
    B.ORIENT.clear()
    for period in (1, 2):
        ys = [p[5] for f in frames[::200] if f["period"] == period
              for p in f["players"] if p[0] == 0 and p[4]]
        if ys:
            B.ORIENT[period] = -1 if sum(ys) / len(ys) > 0 else 1
    halfL = frames[-1]["halfL"] or 50.325
    nojima = m["nojima"]; opp = "away" if nojima == "home" else "home"
    by_tick = {f["tick"]: i for i, f in enumerate(frames)}
    slot_names = B.player_names() if m["date"] == "2029-10-24" else {}
    if slot_names:
        for f in frames:
            for p in f["players"]:
                if p[0] in slot_names and p[1]:
                    id2name[p[1]] = slot_names[p[0]]
    shots = [e for e in events if e["team"] == nojima and e["eventType"] in K.SHOT_TYPES
             and e["tick"] in by_tick]
    for e in events:
        if e["team"] != nojima or e["tick"] not in by_tick:
            continue
        if not (e["eventType"] == 7 and not (e["flags"] & K.THROW_IN_BIT)):
            continue
        f = frames[by_tick[e["tick"]]]
        sign = 1 if e["team"] == "home" else -1
        lx, ay = B.norm(f["period"], e["lat"], e["lon"]); lx, ay = sign * lx, sign * ay
        if e["traj"]:
            elx, eay = B.norm(f["period"], e["traj"][-1][0], e["traj"][-1][1])
            elx, eay = sign * elx, sign * eay
        else:
            elx, eay = lx, ay
        gain = eay - ay
        if gain < (30 if eay <= 0 else 15 if ay < 0 else 10):
            continue
        player = id2name.get(e["playerId"], "")
        start_i = by_tick.get(e["completionTick"], by_tick[e["tick"]])
        sf = frames[start_i]
        wins = {}
        for w in (10, 15, 30):
            j = start_i; loss_i = None
            while j + 1 < len(frames) and frames[j + 1]["period"] == sf["period"] \
                    and frames[j + 1]["displayTick"] - sf["displayTick"] <= w * 4:
                j += 1
                if frames[j]["possession"] == opp:
                    loss_i = j; break
            end_i = loss_i if loss_i is not None else j
            ef = frames[end_i]
            st = tuple(s["tick"] for s in shots if e["completionTick"] < s["tick"] <= ef["tick"])
            wins[w] = {"shot": bool(st), "shot_ticks": st,
                       "xg": max(0.0, ef[nojima]["xg"] - sf[nojima]["xg"])}
        prog_rows.append({"player": player, "date": m["date"], "windows": wins})
    print(m["date"], "prog cumulative", len(prog_rows), flush=True)

def summarize(rows):
    res = {"n": len(rows)}
    for w in (10, 15, 30):
        k = sum(r["windows"][w]["shot"] for r in rows)
        uniq = len({(r["date"], t) for r in rows for t in r["windows"][w]["shot_ticks"]})
        res[f"window{w}s"] = {
            "shot_passes": k, "rate_pct": round(100 * k / len(rows), 1) if rows else None,
            "xg_per_pass": round(sum(r["windows"][w]["xg"] for r in rows) / len(rows), 4) if rows else None,
            "unique_shots_attributed": uniq,
            "duplicate_attributions": sum(len(r["windows"][w]["shot_ticks"]) for r in rows) - uniq}
    return res

out["item2"] = {
    "definition": "主定義（Wyscout式30/15/10m）の完了パス。窓は同一ピリオド・相手保持で打ち切り（既存15秒定義を10/30秒へ拡張）",
    "kitahara": summarize([r for r in prog_rows if r["player"].endswith("Kitahara")]),
    "shimabukuro": summarize([r for r in prog_rows if r["player"].endswith("Shimabukuro")]),
    "team_excl_kitahara": summarize([r for r in prog_rows if not r["player"].endswith("Kitahara")]),
    "team_all": summarize(prog_rows),
}
dest = BASE / "phenomenon-01-02-scrutiny-round1.json"
dest.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=2))

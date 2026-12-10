#!/usr/bin/env python3
"""U-07 追加集計（2026-12-10）: ファイナルサード入口のレーン別に、入口後の供給手段と結末を数える。

「即クロス」の操作定義は2026-12-10にユーザーが採用したA案:
 入口フレーム後に最初に起きた供給イベントがクロスで、入口から5秒以内。
母数: .fmlens 9試合、ノジマ保持局面のうちファイナルサードへ到達した局面。
出力: 2d-gate-execution-u07-2026-12-10.json
"""
import collections, json, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "data/2029-30/cross-ledger"))
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("LP", BASE / "long-possession-analysis.py")
LP = _ilu.module_from_spec(_spec); _spec.loader.exec_module(LP)
import build_cross_ledger as B  # noqa: E402

SHOT, PASS, CROSS = LP.SHOT_TYPES, LP.PASS_TYPES, LP.CROSS_TYPES

rows = []
for m in B.collect_matches():
    frames, events = LP.prepare_frames(m)
    noj = m["nojima"]
    ns = LP.enrich(m, frames, events, noj)
    by_tick = {f["tick"]: f for f in frames}
    for (a, b), s in zip(LP.seq_indices(frames, noj), ns):
        if not s["arrive_ft"] or not s["ft_lm"].get("0"):
            continue
        fa = frames[a]
        entry_dt = fa["dt"] + s["ft_entry_el"] * 4
        lx = s["ft_lm"]["0"]["ball_lx"]
        lane = ("中央" if abs(lx) <= 9.16 else
                "ハーフスペース" if abs(lx) <= 20.16 else "ワイド")
        ev = sorted((e for e in events if e["team"] == noj
                     and fa["tick"] <= e["tick"] <= frames[b]["tick"]),
                    key=lambda e: e["tick"])
        first_supply = None
        cross_any = False
        for e in ev:
            if e["tick"] not in by_tick:
                continue
            el = (by_tick[e["tick"]]["dt"] - entry_dt) / 4
            if el < -0.3:
                continue
            if e["eventType"] in CROSS:
                cross_any = True
            if first_supply is None and e["eventType"] in SHOT + PASS + CROSS:
                kind = ("クロス" if e["eventType"] in CROSS else
                        "シュート" if e["eventType"] in SHOT else "パス")
                first_supply = (kind, el)
            if cross_any and first_supply is not None:
                break
        rows.append({
            "lane": lane, "beleza": s["beleza"], "dur": s["dur"],
            "shots": s["shots"], "xg": s["xg_seq"], "crosses": s["crosses"],
            "first_kind": first_supply[0] if first_supply else "供給イベントなし",
            "first_el": round(first_supply[1], 1) if first_supply else None,
            "immediate_cross": bool(first_supply and first_supply[0] == "クロス"
                                    and first_supply[1] <= 5.0),
            "cross_any": cross_any,
        })

def agg(rs):
    n = len(rs)
    def pct(k):
        return round(100 * k / n, 1) if n else None
    return {"n": n,
            "immediate_cross_pct": pct(sum(r["immediate_cross"] for r in rs)),
            "first_kind": dict(collections.Counter(r["first_kind"] for r in rs)),
            "cross_any_pct": pct(sum(r["cross_any"] for r in rs)),
            "shot_pct": pct(sum(r["shots"] > 0 for r in rs)),
            "xg_per": round(st.mean([r["xg"] for r in rs]), 4) if n else None}

out = {"denominator": "ノジマ保持局面のうちファイナルサード到達局面（9試合）",
       "all": agg(rows),
       "by_lane": {ln: agg([r for r in rows if r["lane"] == ln])
                   for ln in ("中央", "ハーフスペース", "ワイド")},
       "by_lane_no_beleza": {ln: agg([r for r in rows if r["lane"] == ln and not r["beleza"]])
                             for ln in ("中央", "ハーフスペース", "ワイド")}}
(BASE / "2d-gate-execution-u07-2026-12-10.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=1))

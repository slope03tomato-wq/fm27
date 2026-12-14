#!/usr/bin/env python3
"""T-07（旧U-07）追加集計（2026-12-10）: 入口レーン別の「入口後の前進」を数える。

背景（2026-12-10 ユーザー指摘）: クロスは定義上、大外（ワイド）からの供給として
カウントされるため、入口レーン別のクロス数は攻撃が大外へどれだけ流れたかの
指標にしかならず、入口の質の指標としては有意義でない。そこで主指標を
シュート到達・xGに加えて「入口後の前進」へ切り替えるための集計を行う。

前進の定義（入口フレームから局面終了まで、ノジマ攻撃方向基準のボール位置）:
- 内側化: 入口レーンより内側のレーンへボールが到達した局面の割合
  （ワイド入口→ハーフスペース以内、ハーフスペース入口→中央。中央入口は対象外）
- 中央到達: ボールが中央レーン（|lx|<=9.16）へ到達した局面の割合
- エリア到達: ボールがペナルティエリア深度（ay >= halfL-16.5）へ到達した局面の割合
母数: .fmlens 9試合、ノジマ保持局面のうちファイナルサードへ到達した局面
（2d-gate-execution-u07-2026-12-10.py と同一の母数646局面）。
出力: 2d-gate-execution-u07-progression-2026-12-10.json
"""
import collections, json, pathlib, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "data/2029-30/cross-ledger"))
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("LP", BASE / "long-possession-analysis.py")
LP = _ilu.module_from_spec(_spec); _spec.loader.exec_module(LP)
import build_cross_ledger as B  # noqa: E402

LANE_RANK = {"中央": 0, "ハーフスペース": 1, "ワイド": 2}


def lane_of(lx):
    return ("中央" if abs(lx) <= 9.16 else
            "ハーフスペース" if abs(lx) <= 20.16 else "ワイド")


rows = []
for m in B.collect_matches():
    frames, events = LP.prepare_frames(m)
    noj = m["nojima"]
    ns = LP.enrich(m, frames, events, noj)
    for (a, b), s in zip(LP.seq_indices(frames, noj), ns):
        if not s["arrive_ft"] or not s["ft_lm"].get("0"):
            continue
        halfL = frames[a]["halfL"]
        entry_k = None
        for k in range(a, b + 1):
            if frames[k]["bay"] > halfL / 3:
                entry_k = k
                break
        if entry_k is None:
            continue
        entry_lane = lane_of(frames[entry_k]["blx"])
        after = frames[entry_k:b + 1]
        min_abs_lx = min(abs(f["blx"]) for f in after)
        most_central = lane_of(min_abs_lx)
        max_ay = max(f["bay"] for f in after)
        rows.append({
            "lane": entry_lane, "beleza": s["beleza"],
            "shots": s["shots"], "xg": s["xg_seq"],
            "inward": LANE_RANK[most_central] < LANE_RANK[entry_lane],
            "central_reach": min_abs_lx <= 9.16,
            "box_reach": max_ay >= halfL - 16.5,
        })


def agg(rs):
    n = len(rs)

    def pct(k):
        return round(100 * k / n, 1) if n else None

    inward_den = [r for r in rs if r["lane"] != "中央"]
    return {"n": n,
            "shot_pct": pct(sum(r["shots"] > 0 for r in rs)),
            "xg_per": round(sum(r["xg"] for r in rs) / n, 4) if n else None,
            "inward_pct": (round(100 * sum(r["inward"] for r in inward_den) / len(inward_den), 1)
                           if inward_den else None),
            "inward_n": len(inward_den),
            "central_reach_pct": pct(sum(r["central_reach"] for r in rs)),
            "box_reach_pct": pct(sum(r["box_reach"] for r in rs))}


out = {"denominator": "ノジマ保持局面のうちファイナルサード到達局面（9試合）",
       "all": agg(rows),
       "by_lane": {ln: agg([r for r in rows if r["lane"] == ln])
                   for ln in ("中央", "ハーフスペース", "ワイド")},
       "by_lane_no_beleza": {ln: agg([r for r in rows if r["lane"] == ln and not r["beleza"]])
                             for ln in ("中央", "ハーフスペース", "ワイド")}}
(BASE / "2d-gate-execution-u07-progression-2026-12-10.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=1))
print("total rows:", len(rows), collections.Counter(r["lane"] for r in rows))

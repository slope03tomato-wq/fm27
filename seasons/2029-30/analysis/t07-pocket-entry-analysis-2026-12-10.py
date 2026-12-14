#!/usr/bin/env python3
"""T-07（旧U-07）追加集計（2026-12-10）: 「ポケット」への進入を数える。

ユーザー定義（2026-12-10）: ポケット = ハーフスペース かつ ペナルティエリア内。
本集計の座標条件（ノジマ攻撃方向基準、既存集計と同一の座標系）:
- ペナルティエリア内: bay >= halfL - 16.5 かつ |blx| <= 20.16
  （エリアの横幅40.32m＝ハーフスペース外縁20.16mと一致する）
- ポケット: 上記 かつ 9.16 < |blx| <= 20.16（左右別: blx>0が左、blx<0が右）
- 中央エリア内（対照）: bay >= halfL - 16.5 かつ |blx| <= 9.16

母数: .fmlens 9試合、ノジマ保持局面のうちファイナルサード到達局面
（2d-gate-execution-u07-progression-2026-12-10.py と同一の646局面）。
進入はボール位置で数える（入口レーンと同じ規約）。
出力: t07-pocket-entry-analysis-2026-12-10.json
"""
import collections, json, pathlib, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "data/2029-30/cross-ledger"))
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("LP", BASE / "long-possession-analysis.py")
LP = _ilu.module_from_spec(_spec); _spec.loader.exec_module(LP)
import build_cross_ledger as B  # noqa: E402


def region(blx, bay, halfL):
    if bay < halfL - 16.5 or abs(blx) > 20.16:
        return None
    return "ポケット" if abs(blx) > 9.16 else "中央エリア"


rows = []
per_match = collections.OrderedDict()
for m in B.collect_matches():
    frames, events = LP.prepare_frames(m)
    noj = m["nojima"]
    ns = LP.enrich(m, frames, events, noj)
    mrow = {"match": f'{m["date"]} {m["opponent"]}', "ft_phases": 0,
            "box": 0, "pocket_phases": 0, "pocket_entries": 0,
            "central_box_phases": 0}
    for (a, b), s in zip(LP.seq_indices(frames, noj), ns):
        if not s["arrive_ft"] or not s["ft_lm"].get("0"):
            continue
        halfL = frames[a]["halfL"]
        regs = [region(frames[k]["blx"], frames[k]["bay"], halfL)
                for k in range(a, b + 1)]
        pocket_entries = sum(1 for i, r in enumerate(regs)
                             if r == "ポケット" and (i == 0 or regs[i - 1] != "ポケット"))
        pocket_left = any(r == "ポケット" and frames[a + i]["blx"] > 0
                          for i, r in enumerate(regs))
        pocket_right = any(r == "ポケット" and frames[a + i]["blx"] < 0
                           for i, r in enumerate(regs))
        # ポケット滞在時間（秒）: ft_time と同じ刻みで近似
        dwell = 0.0
        for i, r in enumerate(regs):
            if r == "ポケット" and i < len(regs) - 1:
                dwell += min(frames[a + i + 1]["dt"] - frames[a + i]["dt"], 8) / 4
        first_box = next((r for r in regs if r is not None), None)
        row = {
            "beleza": s["beleza"], "shots": s["shots"], "xg": s["xg_seq"],
            "box": any(r is not None for r in regs),
            "pocket": pocket_entries > 0,
            "pocket_entries": pocket_entries,
            "pocket_left": pocket_left, "pocket_right": pocket_right,
            "central_box": any(r == "中央エリア" for r in regs),
            "first_box_region": first_box,
            "pocket_dwell_s": round(dwell, 2),
        }
        rows.append(row)
        mrow["ft_phases"] += 1
        mrow["box"] += int(row["box"])
        mrow["pocket_phases"] += int(row["pocket"])
        mrow["pocket_entries"] += pocket_entries
        mrow["central_box_phases"] += int(row["central_box"])
    per_match[m["date"]] = mrow


def agg(rs):
    n = len(rs)

    def pct(k):
        return round(100 * k / n, 1) if n else None

    return {"n": n,
            "shot_pct": pct(sum(r["shots"] > 0 for r in rs)),
            "xg_per": round(sum(r["xg"] for r in rs) / n, 4) if n else None,
            "xg_total": round(sum(r["xg"] for r in rs), 3)}


ft = rows
box = [r for r in ft if r["box"]]
pocket = [r for r in ft if r["pocket"]]
box_no_pocket = [r for r in box if not r["pocket"]]
central_only = [r for r in box if r["central_box"] and not r["pocket"]]
no_box = [r for r in ft if not r["box"]]
out = {
    "definition": "ポケット = ハーフスペース（9.16<|blx|<=20.16）かつペナルティエリア内（bay>=halfL-16.5, |blx|<=20.16）。ボール位置で判定",
    "denominator": "ノジマ保持局面のうちファイナルサード到達局面（9試合）",
    "ft_phases": agg(ft),
    "box_phases": agg(box),
    "pocket_phases": agg(pocket),
    "box_without_pocket": agg(box_no_pocket),
    "central_box_only": agg(central_only),
    "no_box": agg(no_box),
    "pocket_share_of_ft_pct": round(100 * len(pocket) / len(ft), 1) if ft else None,
    "pocket_share_of_box_pct": round(100 * len(pocket) / len(box), 1) if box else None,
    "pocket_entries_total": sum(r["pocket_entries"] for r in ft),
    "pocket_entries_per_ft_phase": round(sum(r["pocket_entries"] for r in ft) / len(ft), 3) if ft else None,
    "pocket_left_phases": sum(r["pocket_left"] for r in ft),
    "pocket_right_phases": sum(r["pocket_right"] for r in ft),
    "pocket_both_sides_phases": sum(r["pocket_left"] and r["pocket_right"] for r in ft),
    "first_box_via_pocket": sum(r["first_box_region"] == "ポケット" for r in ft),
    "first_box_via_central": sum(r["first_box_region"] == "中央エリア" for r in ft),
    "pocket_dwell_s_total": round(sum(r["pocket_dwell_s"] for r in ft), 1),
    "pocket_dwell_s_per_pocket_phase": (round(sum(r["pocket_dwell_s"] for r in pocket) / len(pocket), 2)
                                        if pocket else None),
    "pocket_no_beleza": agg([r for r in pocket if not r["beleza"]]),
    "box_no_beleza_n": len([r for r in box if not r["beleza"]]),
    "pocket_share_of_box_no_beleza_pct": (
        round(100 * len([r for r in pocket if not r["beleza"]])
              / len([r for r in box if not r["beleza"]]), 1)
        if box else None),
    "per_match": list(per_match.values()),
}
(BASE / "t07-pocket-entry-analysis-2026-12-10.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=1))

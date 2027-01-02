#!/usr/bin/env python3
"""C-25測定: 30m未満GK配球の完了・フリーを千葉・仙台以外の追加試合で集計する。

定義は T-12段階5確定形（matches/2029-10-31-jef/plan-t12-loop-2026-12-15.md）を正とする:
  母数 = 局面最初のGKパス（in_population かつ band=='30m未満'）
  完了 = receiver_recorded が True
  フリー = 完了時に最寄り相手4m超（nearest_opp_to_receiver_at_completion > 4）
材料は既存集計 t12-jef-stage3-2026-12-15.json の all_rows（再現ゲート通過済みの母数）。
新しい物差しは作らない。対象は千葉戦（2029-10-31）と仙台戦（2029-10-27）を除く9試合、両軍。
"""
import collections, json, pathlib

BASE = pathlib.Path(__file__).resolve().parent
stage3 = json.loads((BASE / "t12-jef-stage3-2026-12-15.json").read_text(encoding="utf-8"))
rows = [r for r in stage3["all_rows"]
        if r["in_population"] and r["band"] == "30m未満"
        and r["date"] not in ("2029-10-31", "2029-10-27")]

def is_complete(r):
    return bool(r.get("receiver_recorded"))

def is_free(r):
    v = r.get("nearest_opp_to_receiver_at_completion")
    return v is not None and v > 4

by_key = {}
for r in rows:
    k = (r["date"], r["opponent"], r["side"])
    m = by_key.setdefault(k, dict(date=r["date"], opponent=r["opponent"], side=r["side"],
                                  n=0, complete=0, free=0, incomplete_rows=[], notfree_rows=[]))
    m["n"] += 1
    if is_complete(r):
        m["complete"] += 1
        if is_free(r):
            m["free"] += 1
        else:
            m["notfree_rows"].append(dict(minute=r["minute"], dist=r["dist"],
                                         nearest_opp=r.get("nearest_opp_to_receiver_at_completion")))
    else:
        m["incomplete_rows"].append(dict(minute=r["minute"], dist=r["dist"]))

matches = [by_key[k] for k in sorted(by_key)]
tot_n = sum(m["n"] for m in matches)
tot_c = sum(m["complete"] for m in matches)
tot_f = sum(m["free"] for m in matches)

out = dict(
    candidate="C-25",
    definition="母数=局面最初のGKパス・30m未満／完了=受け手記録あり／フリー=完了時に最寄り相手4m超（T-12段階5確定形）",
    source="t12-jef-stage3-2026-12-15.json all_rows",
    excluded=["2029-10-31 (千葉)", "2029-10-27 (仙台)"],
    matches=matches,
    totals=dict(n=tot_n, complete=tot_c, free=tot_f),
)
(BASE / "c25-measurement-2026-12-18.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(out["totals"], ensure_ascii=False))
for m in matches:
    print(m["date"], m["opponent"], m["side"], f"n={m['n']} 完了={m['complete']} フリー={m['free']}")

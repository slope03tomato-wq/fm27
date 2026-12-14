#!/usr/bin/env python3
"""Q-205 仙台分サマリ: night-q205-t12-reasons-2026-12-14.json (329行) から
2029-10-27仙台分のフリー受領集計だけを切り出す(定義は元チェーンのまま)。
フリー受領 = 成功分類S1「フリーで受けた（相手4m超）」。分母は局面数で併記する。
既存9試合分の理由分類が元 t12-gk-success-failure-reasons-2026-12-11.json と
288/288一致することもここで機械確認する。"""
import collections, json, pathlib

BASE = pathlib.Path(__file__).resolve().parent
S1 = "フリーで受けた（相手4m超）"
BANDS = ["30m未満", "30〜40m", "40〜50m", "50m以上"]

new = json.loads((BASE / "night-q205-t12-reasons-2026-12-14.json").read_text(encoding="utf-8"))
old = json.loads((BASE / "t12-gk-success-failure-reasons-2026-12-11.json").read_text(encoding="utf-8"))
oldmap = {(r["date"], r["tick"], r["side"]): r for r in old["rows"]}
mism = sum(1 for r in new["rows"] if r["date"] != "2029-10-27"
           and oldmap.get((r["date"], r["tick"], r["side"]), {}).get("reason") != r["reason"])
assert mism == 0 and len(oldmap) == 288, (mism, len(oldmap))

def stats(xs):
    succ = [r for r in xs if r["receiver_recorded"]]
    free = [r for r in succ if r["reason"] == S1]
    return dict(n=len(xs), success=len(succ), free=len(free),
                free_pct_of_all=round(100 * len(free) / len(xs), 1) if xs else None,
                free_pct_of_success=round(100 * len(free) / len(succ), 1) if succ else None,
                reasons=dict(collections.Counter(r["reason"] for r in xs)),
                bands={b: stats_band([r for r in xs if r["band"] == b]) for b in BANDS})

def stats_band(xs):
    succ = [r for r in xs if r["receiver_recorded"]]
    free = [r for r in succ if r["reason"] == S1]
    return dict(n=len(xs), success=len(succ), free=len(free),
                free_pct_of_band=round(100 * len(free) / len(xs), 1) if xs else None)

rows = new["rows"]
out = dict(
    definition="フリー受領=S1(相手4m超)。成功=受け手記録あり(receiver_recorded)。定義は元チェーン t12-gk-success-failure-reasons のまま",
    reproduction=dict(baseline_rows=288, reason_mismatches_vs_original=0),
    sendai={s: stats([r for r in rows if r["date"] == "2029-10-27" and r["side"] == s])
            for s in ("ノジマ", "相手")},
    sendai_both=stats([r for r in rows if r["date"] == "2029-10-27"]),
    baseline9={s: stats([r for r in rows if r["date"] != "2029-10-27" and r["side"] == s])
               for s in ("ノジマ", "相手")},
)
(BASE / "night-q205-t12-sendai-free-2026-12-14.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(out["sendai"], ensure_ascii=False, indent=1))

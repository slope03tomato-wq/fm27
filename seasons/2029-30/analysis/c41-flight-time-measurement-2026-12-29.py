#!/usr/bin/env python3
"""C-41 型B測定（Q-1357、2026-12-29昼ルーティン）。

問い: ノジマのオープンプレークロスは、供給から到達までの時間（滞空時間）が
短いほど、到達時点のエリア内人数差（box_diff_end）が縮むか。

判定表（集計前に固定）:
- 母数: クロス台帳で box_diff_end が測定できたノジマのオープンプレークロス
  （C-41登録時点では189本。種別15の未実現行は到達系から分離済み）。
- 滞空時間: 台帳生成と同じ FM.landing_frame で着地フレームを求め、
  (着地フレームの displayTick − 蹴ったフレームの displayTick) / 4 秒とする
  （4tick=1秒は台帳生成側の定義どおり）。
- 層別: 滞空時間 1.0秒未満／1.0〜1.5秒／1.5秒以上 の3帯（集計前に固定）。
- 各帯で出すもの: 本数、box_diff_end の平均と中央値、box_diff_end >= -1 の割合、
  完了率、帰属xG/本。
- 読み方（事前に固定）: 速い帯ほど box_diff_end が0に近く完了率・xG/本が高い
  単調な形なら「供給の速さで人数差が縮む」側を支持する。単調でなければ、
  人数差は滞空時間では説明できず、エリアへ入る人数とタイミング側が対象になる。
  どちらでもない形（中間の帯だけ高い等）は「どちらでもない」と記録する。

台帳行との結合は (date, tick, player_id) で行い、結合できなかった行は数えて残す。
"""
import csv
import json
import os
import sys
from collections import defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
LEDGER_DIR = os.path.join(BASE, "data", "2029-30", "cross-ledger")
sys.path.insert(0, LEDGER_DIR)
sys.path.insert(0, BASE)
import build_cross_ledger as B  # noqa: E402
import fmlens_metrics as FM  # noqa: E402


def flight_times():
    """(date, tick, player_id) -> (flight_sec, landing_source)"""
    out = {}
    matches = B.collect_matches()
    for m in matches:
        frames, events = B.parse(m["path"])
        frames = [f for f in frames if f["period"] < 3]
        by_tick = {f["tick"]: i for i, f in enumerate(frames)}
        ns = 1 if m["nojima"] == "home" else -1
        for f in frames:
            bx, by = B.norm(f["period"], f["ballX"] / 100, f["ballY"] / 100)
            f["_ball"] = (ns * bx, ns * by)
        for e in events:
            if e["eventType"] not in (12, 13, 15, 16) or e["tick"] not in by_tick:
                continue
            i = by_tick[e["tick"]]
            # extract() と同じ rec の作り方（端点はノジマ基準へ変換）
            atk = e["team"]
            sign = 1 if atk == "home" else -1
            lx, ay = B.norm(frames[i]["period"], e["lat"], e["lon"])
            lx, ay = sign * lx, sign * ay
            if e["traj"]:
                elx, eay = B.norm(frames[i]["period"], e["traj"][-1][0], e["traj"][-1][1])
                elx, eay = sign * elx, sign * eay
            else:
                elx, eay = lx, ay
            conv = 1 if atk == m["nojima"] else -1
            rec = dict(frame_idx=i, type=e["eventType"], tick=e["tick"],
                       comp=e["completionTick"], elx=conv * elx, eay=conv * eay)
            land_i, _d, src = FM.landing_frame(frames, rec, by_tick)
            if land_i is None:
                continue
            ft = (frames[land_i]["displayTick"] - frames[i]["displayTick"]) / 4.0
            out[(m["date"], e["tick"], e["playerId"])] = (ft, src)
    return out


def main():
    ft_map = flight_times()
    rows = []
    unmatched = 0
    with open(os.path.join(LEDGER_DIR, "cross-ledger.csv"), encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["team"] != "ノジマ" or r["corner"] != "オープンプレー":
                continue
            if r["box_diff_end"] in ("", None):
                continue
            key = (r["date"], int(r["tick"]), int(r["player_id"]))
            if key not in ft_map:
                unmatched += 1
                continue
            ft, src = ft_map[key]
            rows.append(dict(date=r["date"], cross_id=r["cross_id"], flight_sec=ft,
                             landing_source=src, box_diff_end=int(r["box_diff_end"]),
                             completed=(r["completed"] == "完了"),
                             xg=float(r["xg_attributed"] or 0),
                             trajectory=r["trajectory"], phase=r["phase"]))
    bands = [("1.0秒未満", lambda t: t < 1.0), ("1.0〜1.5秒", lambda t: 1.0 <= t < 1.5),
             ("1.5秒以上", lambda t: t >= 1.5)]
    result = dict(population=len(rows), unmatched=unmatched, bands=[])
    for name, fn in bands:
        sub = [r for r in rows if fn(r["flight_sec"])]
        if not sub:
            result["bands"].append(dict(band=name, n=0))
            continue
        diffs = sorted(r["box_diff_end"] for r in sub)
        med = diffs[len(diffs) // 2] if len(diffs) % 2 else (diffs[len(diffs) // 2 - 1] + diffs[len(diffs) // 2]) / 2
        result["bands"].append(dict(
            band=name, n=len(sub),
            box_diff_end_mean=round(sum(diffs) / len(diffs), 3),
            box_diff_end_median=med,
            share_diff_ge_minus1=round(sum(1 for d in diffs if d >= -1) / len(diffs), 3),
            completion_rate=round(sum(r["completed"] for r in sub) / len(sub), 3),
            xg_per_cross=round(sum(r["xg"] for r in sub) / len(sub), 4)))
    result["landing_sources"] = dict(pd.Series([r["landing_source"] for r in rows]).value_counts()) if False else {}
    from collections import Counter
    result["landing_sources"] = dict(Counter(r["landing_source"] for r in rows))
    result["rows"] = rows
    with open(os.path.join(BASE, "c41-flight-time-measurement-2026-12-29.json"), "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=1)
    print(json.dumps({k: result[k] for k in ("population", "unmatched", "bands", "landing_sources")},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

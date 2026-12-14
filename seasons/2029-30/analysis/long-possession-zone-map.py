#!/usr/bin/env python3
"""長い保持攻撃（45秒超局面）の開始・終了・滞在エリア集計（2026-12-09）。

ノエル指示・リリ図版用の基礎集計。定義は long-possession-analysis.py と同一:
  保持局面: possession同一チームの継続区間。Noneは2秒（displayTick 8）以内なら
    継続、超えたら切断。前後半の境界で切断。
  長い保持: 継続時間 > 45秒のノジマ保持局面。
  エリア: 5レーン（中央=|lx|<=9.16m、ハーフスペース=<=20.16m、ワイド=>20.16m）
    ×3サード（縦3等分、halfL/3 基準）。座標はノジマ攻撃方向基準。
  開始エリア: 局面の最初のフレームのボール位置。
  終了エリア: 局面の最後のフレームのボール位置。
  滞在: フレーム間の時間差（上限8tick=2秒で頭打ち、既存 ft_time と同じ処理）を
    その区間開始フレームのボール位置のエリアへ加算した秒数。

出力: long-possession-zone-map.json
再実行: python3 long-possession-zone-map.py（9試合の解析に数分かかる）
"""
import collections, json, pathlib, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import importlib.util
spec = importlib.util.spec_from_file_location("lp", BASE / "long-possession-analysis.py")
lp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lp)
B = lp.B

THIRDS = ["自陣サード", "ミドルサード", "ファイナルサード"]
LANES = ["左ワイド", "左ハーフスペース", "中央", "右ハーフスペース", "右ワイド"]


def zone(blx, bay, halfL):
    third = 0 if bay < -halfL / 3 else 1 if bay <= halfL / 3 else 2
    a = abs(blx)
    if a <= 9.16:
        lane = 2
    elif a <= 20.16:
        lane = 1 if blx > 0 else 3   # lx+ = 左（2026-12-11左右監査で訂正。旧は左右逆）
    else:
        lane = 0 if blx > 0 else 4
    return third, lane


def main():
    matches = B.collect_matches()
    start = collections.Counter()
    end = collections.Counter()
    dwell = collections.Counter()
    n_long = 0
    total_dwell = 0.0
    per_match = collections.Counter()
    shot_by_end = collections.Counter()
    for m in matches:
        frames, events = lp.prepare_frames(m)
        att = m["nojima"]
        for a, b in lp.seq_indices(frames, att):
            fa, fb = frames[a], frames[b]
            dur = (fb["dt"] - fa["dt"]) / 4
            if dur <= 45:
                continue
            n_long += 1
            per_match[m["date"]] += 1
            halfL = fa["halfL"]
            start[zone(fa["blx"], fa["bay"], halfL)] += 1
            end[zone(fb["blx"], fb["bay"], halfL)] += 1
            shots = sum(1 for e in events if e["team"] == att
                        and e["eventType"] in lp.SHOT_TYPES
                        and fa["tick"] <= e["tick"] <= fb["tick"])
            if shots:
                shot_by_end[zone(fb["blx"], fb["bay"], halfL)] += 1
            for k in range(a, b):
                dt = min(frames[k + 1]["dt"] - frames[k]["dt"], 8) / 4
                if dt <= 0:
                    continue
                z = zone(frames[k]["blx"], frames[k]["bay"], frames[k]["halfL"])
                dwell[z] += dt
                total_dwell += dt
        print(m["date"], m["opponent"], flush=True)

    def grid(counter, total, digits=1):
        return [[dict(n=(round(counter[(t, l)], digits) if digits == 1 and isinstance(counter[(t, l)], float) else counter[(t, l)]),
                      pct=round(100 * counter[(t, l)] / total, 1) if total else None)
                 for l in range(5)] for t in range(3)]

    result = dict(
        definition=dict(
            matches=len(matches), long_threshold_s=45, n_long=n_long,
            area="5レーン（中央9.16m以内／ハーフスペース20.16m以内／ワイド20.16m超）×3サード（縦3等分）",
            start="局面の最初のフレームのボール位置",
            end="局面の最後のフレームのボール位置（シュート位置ではない）",
            dwell="フレーム間時間差（上限2秒で頭打ち）を区間開始フレームのボール位置のエリアへ加算",
            total_dwell_s=round(total_dwell, 1),
            note="滞在・終了は保持の途中で決まる量であり、因果の層別ではなく記述としてのみ使う。",
        ),
        per_match={k: per_match[k] for k in sorted(per_match)},
        thirds=THIRDS, lanes=LANES,
        start=grid(start, n_long, 0), end=grid(end, n_long, 0),
        dwell=grid(dwell, total_dwell, 1),
        dwell_avg_s_per_seq=[[round(dwell[(t, l)] / n_long, 1) if n_long else None
                              for l in range(5)] for t in range(3)],
        shot_seqs_by_end_zone={f"{THIRDS[t]}・{LANES[l]}": shot_by_end[(t, l)]
                               for t in range(3) for l in range(5) if shot_by_end[(t, l)]},
    )
    out = BASE / "long-possession-zone-map.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print("n_long", n_long, "total_dwell_s", round(total_dwell, 1), "wrote", out)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""C-38 型B測定2（Q-1358、2026-12-29昼ルーティン）。

問い: 奪取後に1本目のパスが出ないまま終わった局面（1本目なし局面）は、
どのように終わっているのか。内訳を切り分ける。

母数: F-05正本の抽出（bundle-a-f05-new3 の extract と同じ切り方）で、
ノジマの奪取局面（直前セグメントが相手保持）のうち、局面内に最初の
パス/クロス試行（スローイン除外）が無い局面。
再現ゲート: 発見標本9試合=141件・新規3試合=58件（Q-1262の assert と同じ値）。
大宮戦（2029-11-18）は新規分として別掲し、合計にも入れる。

終わり方の分類（集計前に固定。優先順位もこの順で固定）:
- S シュートで終了: 局面内に自チームのシュートイベントがある
- O ボールアウトの形: 局面最終フレームのボール位置（ノジマ基準）が
  ピッチ外か境界際（|lx| > halfW+1m、ay > halfL+1m、ay < -(halfL+1m) のいずれか）
- F 相手ファウルで停止: 局面終了後の最初の自チームボールイベントが
  FKフラグ付きで、終了から10秒以内に来る
- L 保持喪失（上記以外）: 相手に奪い返された／競り負けた等。
  機械では内訳をさらに分けられないため、この区分は残余として正直に置く

各区分で出すもの: 件数・割合、局面の長さ（秒）の中央値、
ボールの前進量（最終フレーム ay − 奪取時 ay）の中央値、ファイナルサード到達率。
読み方（事前に固定）: L（保持喪失）が大半なら「1本目なし」は奪取直後の
保持の弱さが本体。OやFが多ければ、1本目なしでも局面の終わり方は
必ずしも悪い形ではなく、低い到達率・シュート率の読みを割り引く必要がある。
"""
import bisect
import collections
import importlib.util
import json
import pathlib
import statistics
import sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as M  # noqa: E402


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


BA = _load("bundle_a_f05", BASE / "bundle-a-f05-new3-2026-12-18.py")
D, B = BA.D, BA.B

BASELINE = {"2029-08-26", "2029-09-01", "2029-09-16", "2029-09-22",
            "2029-09-26", "2029-10-07", "2029-10-13", "2029-10-20",
            "2029-10-24"}
NEW3 = {"2029-10-27", "2029-10-31", "2029-11-03"}
OMIYA = {"2029-11-18"}


def classify_match(d):
    frames, rows = d["frames"], d["rows"]
    team = d["nojima"]  # 'home' or 'away'
    opp = "away" if team == "home" else "home"
    halfL, halfW = d["halfL"], frames[-1].get("halfW") or 34.0
    segs, start = [], 0
    for i in range(1, len(frames) + 1):
        if i == len(frames) or frames[i]["_poss"] != frames[start]["_poss"] \
                or frames[i]["period"] != frames[start]["period"]:
            segs.append((start, i - 1))
            start = i
    idx = [r["frame_idx"] for r in rows]
    out = []
    for si, (s, e) in enumerate(segs):
        if frames[s]["_poss"] != team:
            continue
        prev = frames[segs[si - 1][0]]["_poss"] if si > 0 and \
            frames[segs[si - 1][0]]["period"] == frames[s]["period"] else None
        if prev != opp:
            continue
        seg = rows[bisect.bisect_left(idx, s):bisect.bisect_right(idx, e)]
        dist = [r for r in seg if r["team"] == team
                and r["type"] in M.PASS_TYPES + M.CROSS_TYPES
                and not (r["flags"] & M.THROW_BIT)]
        if dist:
            continue  # 1本目あり局面は対象外
        shots = [r for r in seg if r["team"] == team and r["type"] in M.SHOT_TYPES]
        t0 = frames[s]["displayTick"]
        dur = (frames[e]["displayTick"] - t0) / 4
        bx, by = frames[s]["_ball"]
        ex, ey = frames[e]["_ball"]
        if shots:
            cls = "S シュートで終了"
        elif abs(ex) > halfW + 1 or ey > halfL + 1 or ey < -(halfL + 1):
            cls = "O ボールアウトの形"
        else:
            cls = "L 保持喪失"
            # F: 終了後の最初の自チームボールイベントがFKで10秒以内
            j = bisect.bisect_right(idx, e)
            while j < len(rows):
                r = rows[j]
                gap = (frames[r["frame_idx"]]["displayTick"] - frames[e]["displayTick"]) / 4
                if gap > 10:
                    break
                if r["team"] == team and r["type"] in M.BALL_TYPES:
                    if r["flags"] & M.FK_BIT:
                        cls = "F 相手ファウルで停止"
                    break
                j += 1
        out.append(dict(date=d["match"]["date"], cls=cls, dur_s=round(dur, 2),
                        gain_m=round(ey - by, 2),
                        reached_ft=any(fr["_ball"][1] > halfL / 3 for fr in frames[s:e + 1]),
                        shots_n=len(shots)))
    return out


def summarize(rows):
    groups = collections.defaultdict(list)
    for r in rows:
        groups[r["cls"]].append(r)
    out = {}
    for k in sorted(groups):
        v = groups[k]
        out[k] = dict(
            n=len(v), share_pct=round(100 * len(v) / len(rows), 1) if rows else None,
            dur_median_s=round(statistics.median(r["dur_s"] for r in v), 2),
            gain_median_m=round(statistics.median(r["gain_m"] for r in v), 2),
            reached_ft_pct=round(100 * sum(r["reached_ft"] for r in v) / len(v), 1))
    return out


def main():
    all_rows = []
    for m in sorted(B.collect_matches(), key=lambda m: m["date"]):
        d = D.load(m, {})
        got = classify_match(d)
        all_rows += got
        print(m["date"], m["opponent"], "no-first:", len(got), flush=True)
    base = [r for r in all_rows if r["date"] in BASELINE]
    new = [r for r in all_rows if r["date"] in NEW3]
    omiya = [r for r in all_rows if r["date"] in OMIYA]
    assert len(base) == 141, len(base)
    assert len(new) == 58, len(new)
    result = dict(
        definition="本文書冒頭のとおり（分類と優先順位は集計前に固定）",
        counts=dict(baseline9=len(base), new3=len(new), omiya=len(omiya),
                    total=len(all_rows)),
        total_breakdown=summarize(all_rows),
        baseline9_breakdown=summarize(base),
        new3_breakdown=summarize(new),
        omiya_breakdown=summarize(omiya),
        rows=all_rows)
    with open(BASE / "c38-no-first-breakdown-2026-12-29.json", "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=1)
    print(json.dumps({k: result[k] for k in
                      ("counts", "total_breakdown")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""束G（Q-433）: 定点観測の加算（新規3試合: 仙台2029-10-27／千葉2029-10-31／セレッソ2029-11-03）。

- T-17: Hazekawa不在分（1分ビン・区間フレーム過半で出場判定。旧定義
  daytime-t17-t19-f05-2026-12-11.py と同じ物差し）。基準値: 不在189分／門300分超。
- T-19: Kiryu出場分（同ビン定義）。基準値177分／門300分超。
- T-18: Otakeのシュート数（種別1〜5、旧定義どおりセットプレー由来を含む）。
  基準値15本／門30本。
- T-22: 右SB Shimabukuroのミドルサード受領（完了パス種別7の受け手＝本人、
  着地点がミドルサード）件数と、10秒以内にノジマ保持でボールが
  ファイナルサードへ到達した件数。新規分のみを数える（判定は門到達時に1回）。
- F-14: ビハインド局面の加算。セレッソ戦はビハインド時間ゼロ（+0）。
  千葉戦はフレーム保持の連続区間（2秒以上）で数えた近似値を別欄に置き、
  公式表（f14-score-state-table）へは混ぜない。
- C-28: 束C（bundle-c-measurement-2026-12-18）で c0 の局面配分を測定済みのため、
  本束では加算なし（重複計上を避ける）。

座標はノジマ基準（ay+ = 攻撃方向）。記録と検証のみ。
出力: bundle-g-fixedobs-2026-12-18.json
"""
import collections, json, pathlib, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "data/2029-30/cross-ledger"))
import build_cross_ledger as B  # noqa: E402

HAZEKAWA = 2000458856
KIRYU = 2000335272
OTAKE = 2000335276
SHIMABUKURO = 2000231621
SHOT_TYPES = (1, 2, 3, 4, 5)
NEW_DATES = {"2029-10-27", "2029-10-31", "2029-11-03"}


def main():
    out = {"matches": []}
    tot = dict(hazekawa_absent_min=0, kiryu_min=0, otake_shots=0,
               t22_receptions=0, t22_arrive10=0)
    for m in [x for x in B.collect_matches() if x["date"] in NEW_DATES]:
        frames, events = B.parse(m["path"])
        frames = [f for f in frames if f["period"] < 3]
        # ノジマの home/away はファイルのラベルでなくフレームの実データから決める
        # （2029-11-03は collect_matches の既定判定が 'away' だが、実データでは
        # ノジマ選手の所属側は 'home'。束Gの監査で発見し、本束では実データ優先）
        nojima = None
        for f in frames[:200]:
            for p in f["players"]:
                if p[1] == HAZEKAWA and p[2] in ("home", "away"):
                    nojima = p[2]
                    break
            if nojima:
                break
        assert nojima, m["date"]
        # 1分ビン（displayTick基準: 4tick/秒×60秒=240tick/分）
        bins = collections.defaultdict(lambda: collections.Counter())
        bin_frames = collections.Counter()
        for f in frames:
            minute = f["displayTick"] // 240
            bin_frames[minute] += 1
            on = {p[1] for p in f["players"] if p[4] and p[2] == nojima and p[1]}
            for pid in (HAZEKAWA, KIRYU):
                if pid in on:
                    bins[minute][pid] += 1
        haz_abs = sum(1 for mn, c in bin_frames.items()
                      if bins[mn][HAZEKAWA] * 2 <= c)
        kiryu_min = sum(1 for mn in bin_frames if bins[mn][KIRYU] * 2 > bin_frames[mn])
        total_bins = len(bin_frames)
        # Otakeシュート
        shots = [e for e in events if e["eventType"] in SHOT_TYPES
                 and e["playerId"] == OTAKE]
        # T-22: Shimabukuro ミドルサード受領
        halfL = frames[-1]["halfL"] or 50.325
        sign = 1 if nojima == "home" else -1
        B.ORIENT.clear()
        for period in (1, 2):
            ys = [p[5] for f in frames[::200] if f["period"] == period
                  for p in f["players"] if p[0] == 0 and p[4]]
            if ys:
                B.ORIENT[period] = -1 if sum(ys) / len(ys) > 0 else 1
        def to_nojima(period, x, y):
            lx, ay = B.norm(period, x, y)
            return sign * lx, sign * ay
        # フレーム保持とボールay
        cur = None
        frame_info = []
        for f in frames:
            if f["possession"] is not None:
                cur = f["possession"]
            _, bay = to_nojima(f["period"], f["ballX"] / 100, f["ballY"] / 100)
            frame_info.append((f["tick"], cur, bay))
        tick2idx = {t: i for i, (t, _, _) in enumerate(frame_info)}
        rec = 0; arr = 0
        for e in events:
            if e["eventType"] != 7 or e["receiverId"] != SHIMABUKURO:
                continue
            if e["tick"] not in tick2idx:
                continue
            f = frames[tick2idx[e["tick"]]]
            if not e["traj"]:
                continue
            _, eay = to_nojima(f["period"], e["traj"][-1][0], e["traj"][-1][1])
            if not (-halfL / 3 <= eay <= halfL / 3):
                continue
            rec += 1
            i0 = tick2idx[e["tick"]]
            for t, poss, bay in frame_info[i0:]:
                if t - e["tick"] > 40:  # 10秒=40tick
                    break
                if poss == nojima and bay > halfL / 3:
                    arr += 1
                    break
        row = dict(date=m["date"], opponent=m["opponent"], total_bins=total_bins,
                   hazekawa_absent_min=haz_abs, kiryu_min=kiryu_min,
                   otake_shots=len(shots), t22_receptions=rec, t22_arrive10=arr)
        out["matches"].append(row)
        tot["hazekawa_absent_min"] += haz_abs
        tot["kiryu_min"] += kiryu_min
        tot["otake_shots"] += len(shots)
        tot["t22_receptions"] += rec
        tot["t22_arrive10"] += arr
    out["new3_totals"] = tot
    out["cumulative"] = dict(
        t17_absent_min=189 + tot["hazekawa_absent_min"], t17_gate=300,
        t19_kiryu_min=177 + tot["kiryu_min"], t19_gate=300,
        t18_otake_shots=15 + tot["otake_shots"], t18_gate=30,
        t22_new_receptions=tot["t22_receptions"], t22_gate_new_only=150)
    (BASE / "bundle-g-fixedobs-2026-12-18.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

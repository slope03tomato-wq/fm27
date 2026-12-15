#!/usr/bin/env python3
"""C-02測定: GK配球の30〜40m帯と左SB斜め配球の受け手依存を全11試合で測る。

材料は既存集計 `t12-jef-stage3-2026-12-15.json` の all_rows（T-12段階3で
再現ゲートを通した母数）と、受け手名の対応表
`t12-receivers-by-distance-2026-12-11.json` の nojima_id2name。
新しい物差しは作らない。追加の操作化は1つだけ:
  斜め配球 = 距離帯30〜40m かつ 横移動 lat >= 20m
  （T-12監査で「左SBへの斜め」とされた実例は lat 22.6〜34.7m。
    右サイドの同型は Shimabukuro 28.9m。Tomoe 18.8m は含めない）
左右は標準化座標の end_lx の符号（+側がKitaharaのいる左）。
"""
import collections, json, pathlib

BASE = pathlib.Path(__file__).resolve().parent
stage3 = json.loads((BASE / "t12-jef-stage3-2026-12-15.json").read_text(encoding="utf-8"))
recv = json.loads((BASE / "t12-receivers-by-distance-2026-12-11.json").read_text(encoding="utf-8"))
id2name = recv["nojima_id2name"]

rows = [r for r in stage3["all_rows"] if r["side"] == "ノジマ" and r["in_population"]]

def name(r):
    if r.get("receiver_name"):
        return r["receiver_name"]
    return id2name.get(str(r["receiver_pid"]))

for r in rows:
    r["_name"] = name(r)
    r["_diag"] = r["band"] == "30〜40m" and (r["lat"] or 0) >= 20
    r["_diag_side"] = ("左" if (r["end_lx"] or 0) > 0 else "右") if r["_diag"] else None

by_match = {}
for r in rows:
    m = by_match.setdefault(r["date"], dict(date=r["date"], opponent=r["opponent"],
                                            n=0, bands=collections.Counter(),
                                            diag_left_sb=0, diag_right=0, diag_other=0))
    m["n"] += 1
    m["bands"][r["band"]] += 1
    if r["_diag"]:
        if r["_name"] == "Shuka Kitahara":
            m["diag_left_sb"] += 1
        elif r["_diag_side"] == "右":
            m["diag_right"] += 1
        else:
            m["diag_other"] += 1

matches = []
for date in sorted(by_match):
    m = by_match[date]
    m["bands"] = dict(m["bands"])
    matches.append(m)

kitahara_matches = [m for m in matches if m["date"] != "2029-10-31"]
jef = [m for m in matches if m["date"] == "2029-10-31"][0]

receivers = collections.Counter(r["_name"] for r in rows)
diag_rows = [dict(date=r["date"], minute=r["minute"], receiver=r["_name"],
                  dist=r["dist"], lat=r["lat"], end_lx=r["end_lx"], end_lane=r["end_lane"])
             for r in rows if r["_diag"]]
band3040 = [dict(date=r["date"], minute=r["minute"], receiver=r["_name"],
                 dist=r["dist"], lat=r["lat"], end_lx=r["end_lx"], end_lane=r["end_lane"])
            for r in rows if r["band"] == "30〜40m"]

out = dict(
    title="C-02測定: GK配球の帯と左SB斜め配球（全11試合）",
    date="2026-12-15",
    definition=("母数 = t12-jef-stage3 の all_rows のうち side=ノジマ かつ "
                "in_population（保持局面の最初のイベントがGKパス、軌跡あり）。"
                "斜め配球 = 30〜40m帯 かつ lat>=20m（操作化は本ファイル冒頭）。"),
    population=len(rows),
    matches=matches,
    kitahara_present=dict(matches=len(kitahara_matches),
                          distributions=sum(m["n"] for m in kitahara_matches),
                          band_30_40=sum(m["bands"].get("30〜40m", 0) for m in kitahara_matches),
                          diag_to_kitahara=sum(m["diag_left_sb"] for m in kitahara_matches),
                          zero_band_matches=[m["date"] for m in kitahara_matches
                                             if m["bands"].get("30〜40m", 0) == 0]),
    jef_kitahara_absent=dict(distributions=jef["n"], bands=jef["bands"],
                             diag_to_kitahara=jef["diag_left_sb"]),
    gk_receptions=dict(kitahara=receivers.get("Shuka Kitahara", 0),
                       nagao=receivers.get("Nonoka Nagao", 0)),
    diag_rows=diag_rows,
    band_30_40_rows=band3040,
    sendai_band_30_40=[r for r in band3040 if r["date"] == "2029-10-27"],
)
(BASE / "c02-gk-distribution-receiver-measurement-2026-12-15.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({k: out[k] for k in ("population", "kitahara_present",
                                      "jef_kitahara_absent", "gk_receptions")},
                 ensure_ascii=False, indent=2))
print("diag rows:", len(diag_rows),
      collections.Counter(r["receiver"] for r in diag_rows))
print("zero-band matches (all):",
      [m["date"] for m in matches if m["bands"].get("30〜40m", 0) == 0])

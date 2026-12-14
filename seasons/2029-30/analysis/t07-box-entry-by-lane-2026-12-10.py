#!/usr/bin/env python3
"""T-07 追加集計（2026-12-10、ユーザー指示）: ペナルティエリア到達を
崩しの入口レーン別に分け、進入の仕方と進入した選手まで数える。

集計前に固定した定義:
  母数: .fmlens 9試合、ノジマ保持局面のうちファイナルサード到達局面
    （既存T-07集計と同一の646局面。再現を確認する）。
  入口レーン: ボールが初めてファイナルサード（bay > halfL/3）へ入った
    フレームの横位置（中央 |lx|<=9.16、ハーフスペース <=20.16、ワイド）。
  ペナルティエリア到達: 局面中にボールが bay >= halfL-16.5 かつ
    |blx| <= 20.16 へ入ったこと（ポケット集計
    t07-pocket-entry-analysis と同一の本来のエリア定義）。
    注意: 入口後の前進集計（u07-progression）の「エリア到達率」は
    深さ（bay）のみの定義であり、本集計とは別物である。
  進入の仕方: 局面の「最初の」エリア進入フレームについて、その時点で
    進行中だったノジマの供給イベント（イベント tick <= 進入 tick <=
    completionTick）で分ける。
    - クロス（種別12/13/15/16、コーナーフラグ64が立てば「コーナーキック」）
    - パス（種別7/8/10/11）
    - シュートの弾道（種別1〜5）
    - 運び・その他（進行中の供給イベントがない。ドリブル・運搬、
      こぼれ球、相手に当たったボール等を含む）
  進入した選手:
    - パス／クロス／コーナー: その供給の受け手（receiverId）。
      受け手が記録されていない供給は「受け手なし（未完了等）」。
    - 運び・その他: 進入フレームでボールに最も近いノジマ選手
      （保持者の代理。距離も記録し、遠い場合は留保する）。
    - シュートの弾道: 選手の進入ではないため「シュート（選手進入なし）」。
    名前は浦和戦（2029-10-24）のスロット→名前と選手IDで同定する。
    浦和戦のメンバー表にいない選手は「未同定」とする。
  進入先: 最初の進入フレームの位置で、左ポケット（blx>9.16）／
    中央エリア（|blx|<=9.16）／右ポケット（blx<-9.16）。
    blx>0 がノジマの左（既存集計と同一）。
  進入までの時間: ファイナルサード入口フレームから最初のエリア進入
    フレームまでの秒数（displayTick差/4。入口時点で既にエリア内の
    局面は0秒以下になるため0に丸める）。
出力: t07-box-entry-by-lane-2026-12-10.json
"""
import collections, json, math, pathlib, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
import build_cross_ledger as B  # noqa: E402
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("LP", BASE / "long-possession-analysis.py")
LP = _ilu.module_from_spec(_spec); _spec.loader.exec_module(LP)

LANES = ("中央", "ハーフスペース", "ワイド")
METHODS = ("パス", "クロス", "コーナーキック", "運び・その他", "シュートの弾道")


def lane_of(lx):
    return ("中央" if abs(lx) <= 9.16 else
            "ハーフスペース" if abs(lx) <= 20.16 else "ワイド")


def pct(n, d):
    return round(100 * n / d, 1) if d else None


rows = []
id2name = {}
for m in B.collect_matches():
    frames, events = LP.prepare_frames(m)
    noj = m["nojima"]
    ns = LP.enrich(m, frames, events, noj)
    raw, _ = B.parse(m["path"])
    raw = [f for f in raw if f["period"] < 3]
    B.ORIENT.clear()
    for period in (1, 2):
        ys = [p[5] for f in raw[::200] if f["period"] == period
              for p in f["players"] if p[0] == 0 and p[4]]
        if ys:
            B.ORIENT[period] = -1 if sum(ys) / len(ys) > 0 else 1
    sign = 1 if noj == "home" else -1
    raw_by_tick = {f["tick"]: f for f in raw}

    def conv(period, x, y):
        lx, ay = B.norm(period, x, y)
        return sign * lx, sign * ay

    if m["date"] == "2029-10-24":
        slot_names = B.player_names()
        for f in raw:
            for p in f["players"]:
                if p[2] == noj and p[0] in slot_names:
                    id2name[p[1]] = slot_names[p[0]]

    noj_events = [e for e in events if e["team"] == noj]
    for (a, b), s in zip(LP.seq_indices(frames, noj), ns):
        if not s["arrive_ft"] or not s["ft_lm"].get("0"):
            continue
        halfL = frames[a]["halfL"]
        entry_k = next((k for k in range(a, b + 1)
                        if frames[k]["bay"] > halfL / 3), None)
        if entry_k is None:
            continue
        box_k = next((k for k in range(a, b + 1)
                      if frames[k]["bay"] >= halfL - 16.5
                      and abs(frames[k]["blx"]) <= 20.16), None)
        row = dict(match=f'{m["date"]} {m["opponent"]}', beleza=s["beleza"],
                   lane=lane_of(frames[entry_k]["blx"]),
                   entry_side=("左" if frames[entry_k]["blx"] > 0 else "右"),
                   lane5=("中央" if lane_of(frames[entry_k]["blx"]) == "中央" else
                          ("左" if frames[entry_k]["blx"] > 0 else "右")
                          + lane_of(frames[entry_k]["blx"])),
                   shots=s["shots"], xg=s["xg_seq"], box=box_k is not None,
                   depth_only=max(frames[k]["bay"] for k in range(entry_k, b + 1)) >= halfL - 16.5)
        if box_k is not None:
            bf = frames[box_k]
            row["box_region"] = ("左ポケット" if bf["blx"] > 9.16 else
                                 "右ポケット" if bf["blx"] < -9.16 else "中央エリア")
            row["seconds_to_box"] = max(0.0, (bf["dt"] - frames[entry_k]["dt"]) / 4)
            row["box_blx"] = bf["blx"]; row["box_bay"] = bf["bay"]; row["halfL"] = halfL
            active = [e for e in noj_events
                      if e["tick"] <= bf["tick"] <= e["completionTick"]
                      and e["completionTick"] > e["tick"]
                      and e["eventType"] in LP.PASS_TYPES + LP.CROSS_TYPES + LP.SHOT_TYPES]
            e = max(active, key=lambda e: e["tick"]) if active else None
            if e is None:
                row["method"] = "運び・その他"
                rf = raw_by_tick.get(bf["tick"])
                best = None
                if rf is not None:
                    for p in rf["players"]:
                        if not p[4] or p[2] != noj:
                            continue
                        lx, ay = conv(rf["period"], p[3], p[5])
                        d = math.hypot(lx - bf["blx"], ay - bf["bay"])
                        if best is None or d < best[1]:
                            best = (p[1], d)
                row["player_pid"] = best[0] if best else None
                row["carrier_dist_m"] = round(best[1], 2) if best else None
                row["supplier_pid"] = None
            elif e["eventType"] in LP.SHOT_TYPES:
                row["method"] = "シュートの弾道"
                row["player_pid"] = None; row["supplier_pid"] = e["playerId"]
            else:
                if e["eventType"] in LP.CROSS_TYPES:
                    row["method"] = "コーナーキック" if (e["flags"] & 64) else "クロス"
                else:
                    row["method"] = "パス"
                row["supplier_pid"] = e["playerId"]
                row["player_pid"] = (e["receiverId"]
                                     if e["receiverSlot"] != 255 else None)
                row["no_receiver"] = e["receiverSlot"] == 255
        rows.append(row)


def name_of(r):
    if r.get("method") == "シュートの弾道":
        return "シュート（選手進入なし）"
    if r.get("player_pid") is None:
        return "受け手なし（未完了等）"
    return id2name.get(r["player_pid"], "未同定")


for r in rows:
    if r["box"]:
        r["player"] = name_of(r)
        r["supplier"] = id2name.get(r.get("supplier_pid"), "未同定") if r.get("supplier_pid") else None

box = [r for r in rows if r["box"]]


def lane_agg(lane, key="lane"):
    rs = [r for r in rows if r[key] == lane]
    bs = [r for r in rs if r["box"]]
    return dict(
        ft_phases=len(rs), box_phases=len(bs),
        share_of_box_pct=pct(len(bs), len(box)),
        box_rate_pct=pct(len(bs), len(rs)),
        box_rate_no_beleza_pct=pct(sum(r["box"] for r in rs if not r["beleza"]),
                                   sum(not r["beleza"] for r in rs)),
        depth_only_rate_pct=pct(sum(r["depth_only"] for r in rs), len(rs)),
        methods={mm: dict(n=sum(r["method"] == mm for r in bs),
                          pct=pct(sum(r["method"] == mm for r in bs), len(bs)))
                 for mm in METHODS},
        box_regions={g: dict(n=sum(r["box_region"] == g for r in bs),
                             pct=pct(sum(r["box_region"] == g for r in bs), len(bs)))
                     for g in ("左ポケット", "中央エリア", "右ポケット")},
        median_seconds_to_box=(round(statistics.median(r["seconds_to_box"] for r in bs), 1)
                               if bs else None),
        within_5s_pct=pct(sum(r["seconds_to_box"] <= 5 for r in bs), len(bs)),
        xg_per_ft=round(sum(r["xg"] for r in rs) / len(rs), 4) if rs else None,
        xg_total=round(sum(r["xg"] for r in rs), 3),
        shot_pct_of_ft=pct(sum(r["shots"] > 0 for r in rs), len(rs)),
        shot_pct_of_box=pct(sum(r["shots"] > 0 for r in bs), len(bs)),
        xg_per_box=round(sum(r["xg"] for r in bs) / len(bs), 4) if bs else None,
        entry_sides={sd: dict(ft=sum(r["entry_side"] == sd for r in rs),
                              box=sum(r["entry_side"] == sd for r in bs))
                     for sd in ("左", "右")},
        players=collections.Counter(r["player"] for r in bs).most_common(),
    )


players_all = []
for name, n in collections.Counter(r["player"] for r in box).most_common():
    rs = [r for r in box if r["player"] == name]
    players_all.append(dict(
        player=name, n=n, share_pct=pct(n, len(box)),
        by_lane={ln: sum(r["lane"] == ln for r in rs) for ln in LANES},
        by_method={mm: sum(r["method"] == mm for r in rs) for mm in METHODS
                   if sum(r["method"] == mm for r in rs)},
        by_region={g: sum(r["box_region"] == g for r in rs)
                   for g in ("左ポケット", "中央エリア", "右ポケット")},
    ))

carry = [r for r in box if r["method"] == "運び・その他"]
out = dict(
    definition=("エリア到達＝局面中にボールが bay>=halfL-16.5 かつ |blx|<=20.16"
                "（ポケット集計と同一）。進入の仕方・選手は局面の最初の進入で数える"),
    denominator="ノジマ保持局面のうちファイナルサード到達局面（9試合）",
    ft_phases=len(rows), box_phases=len(box),
    box_rate_pct=pct(len(box), len(rows)),
    reproduction=dict(ft_expected=646, box_expected=387,
                      lanes=dict(collections.Counter(r["lane"] for r in rows))),
    by_lane={ln: lane_agg(ln) for ln in LANES},
    by_lane5={ln: lane_agg(ln, "lane5") for ln in
              ("左ワイド", "左ハーフスペース", "中央", "右ハーフスペース", "右ワイド")},
    xg_per_ft_by_lane={ln: round(sum(r["xg"] for r in rows if r["lane"] == ln)
                                 / max(1, sum(r["lane"] == ln for r in rows)), 4)
                       for ln in LANES},
    xg_total_by_lane={ln: round(sum(r["xg"] for r in rows if r["lane"] == ln), 3)
                      for ln in LANES},
    methods_all={mm: dict(n=sum(r["method"] == mm for r in box),
                          pct=pct(sum(r["method"] == mm for r in box), len(box)))
                 for mm in METHODS},
    players=players_all,
    suppliers=collections.Counter(r["supplier"] for r in box if r.get("supplier")).most_common(),
    carry_carrier_dist_m=dict(
        n=len(carry),
        median=round(statistics.median(r["carrier_dist_m"] for r in carry
                                       if r["carrier_dist_m"] is not None), 2) if carry else None,
        over_3m=sum((r["carrier_dist_m"] or 0) > 3 for r in carry)),
    entry_points=[dict(lane=r["lane"], method=r["method"], blx=r["box_blx"],
                       depth_from_goalline=round(r["halfL"] - r["box_bay"], 2))
                  for r in box],
)
(BASE / "t07-box-entry-by-lane-2026-12-10.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: v for k, v in out.items() if k != "entry_points"},
                 ensure_ascii=False, indent=1))

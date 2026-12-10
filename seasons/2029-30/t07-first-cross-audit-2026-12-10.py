#!/usr/bin/env python3
"""T-07監査（2026-12-10）: ハーフスペース／中央入口なのに「最初のプレーがクロス」
になるのは定義から外れていないか。

従指標表（2d-gate-execution-u07-2026-12-10.py）を1局面ずつ再現し、
最初の供給イベントがクロスだった局面について、
  - 入口フレームのボール位置（レーン）
  - クロスを蹴った位置（イベント座標。レーン・ゴールラインからの深さ）
  - 入口からキックまでの秒数と、その間のボールの横位置の最大値
  - イベント種別・flags（コーナー bit6=64、FK bit4=16）
  - 到達点
を明細化する。クロスの定義は fmlens イベント種別 12/13/15/16 で、
供給位置の条件は入っていない（クロス台帳 build_cross_ledger.py と同一）。
あわせてクロス台帳のノジマ・オープンプレー全クロスの供給レーン分布も出す。
出力: t07-first-cross-audit-2026-12-10.json
"""
import collections, csv, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "data/2029-30/cross-ledger"))
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("LP", BASE / "long-possession-analysis.py")
LP = _ilu.module_from_spec(_spec); _spec.loader.exec_module(LP)
import build_cross_ledger as B  # noqa: E402

SHOT, PASS, CROSS = LP.SHOT_TYPES, LP.PASS_TYPES, LP.CROSS_TYPES
FK_BIT, CORNER_BIT = 16, 64


def lane(lx):
    d = abs(lx)
    return "中央" if d <= 9.16 else "ハーフスペース" if d <= 20.16 else "ワイド"


def lane5(lx):
    if abs(lx) <= 9.16:
        return "中央"
    return ("左" if lx > 0 else "右") + lane(lx)


# 選手ID -> 名前（クロス台帳で同定済みの分）
id2name = {}
ledger_rows = list(csv.DictReader(
    (BASE / "data/2029-30/cross-ledger/cross-ledger.csv").open(encoding="utf-8")))
for r in ledger_rows:
    if r["player"]:
        id2name[int(r["player_id"])] = r["player"]

rows = []          # 646局面の再現（最初のプレー）
detail = []        # 最初のプレーがクロスの明細
for m in B.collect_matches():
    frames, events = LP.prepare_frames(m)
    noj = m["nojima"]
    sign = 1 if noj == "home" else -1

    def conv(period, x, y):
        lx, ay = B.norm(period, x, y)
        return sign * lx, sign * ay

    ns = LP.enrich(m, frames, events, noj)
    by_tick = {f["tick"]: i for i, f in enumerate(frames)}
    for (a, b), s in zip(LP.seq_indices(frames, noj), ns):
        if not s["arrive_ft"] or not s["ft_lm"].get("0"):
            continue
        fa = frames[a]
        entry_dt = fa["dt"] + s["ft_entry_el"] * 4
        lx = s["ft_lm"]["0"]["ball_lx"]
        ay = s["ft_lm"]["0"]["ball_ay"]
        entry_lane = lane(lx)
        ev = sorted((e for e in events if e["team"] == noj
                     and fa["tick"] <= e["tick"] <= frames[b]["tick"]),
                    key=lambda e: e["tick"])
        first = None
        for e in ev:
            if e["tick"] not in by_tick:
                continue
            el = (frames[by_tick[e["tick"]]]["dt"] - entry_dt) / 4
            if el < -0.3:
                continue
            if e["eventType"] in SHOT + PASS + CROSS:
                kind = ("クロス" if e["eventType"] in CROSS else
                        "シュート" if e["eventType"] in SHOT else "パス")
                first = (kind, el, e)
                break
        rows.append(dict(lane=entry_lane,
                         first_kind=first[0] if first else "供給イベントなし",
                         first_el=round(first[1], 2) if first else None))
        if not first or first[0] != "クロス":
            continue
        kind, el, e = first
        k = by_tick[e["tick"]]
        f = frames[k]
        halfL = f["halfL"]
        klx, kay = conv(f["per"], e["lat"], e["lon"])
        if e["traj"]:
            elx, eay = conv(f["per"], e["traj"][-1][0], e["traj"][-1][1])
        else:
            elx, eay = klx, kay
        # 入口フレーム〜キックフレームのボールの横位置
        ei = min((j for j in range(a, b + 1) if frames[j]["dt"] >= entry_dt),
                 default=a)
        seg = frames[min(ei, k):max(ei, k) + 1]
        max_abs_lx = max(abs(x["blx"]) for x in seg) if seg else None
        corner = bool(e["flags"] & CORNER_BIT)
        fk = bool(e["flags"] & FK_BIT)
        kick_lane = lane(klx)
        if corner or fk:
            cat = "セットプレー（コーナー／FK）"
        elif kick_lane == "ワイド":
            cat = "入口の後にボールが大外へ出てからクロス"
        else:
            cat = "ハーフスペース／中央から直接クロス判定"
        detail.append(dict(
            date=m["date"], opponent=m["opponent"],
            minute=round(f["dt"] / 240, 1),
            entry_lane=entry_lane, entry_lane5=lane5(lx),
            entry_lx=lx, entry_depth_m=round(halfL - ay, 1),
            sec_after_entry=round(el, 2),
            immediate=el <= 5.0,
            event_type=e["eventType"], flags=e["flags"],
            corner=corner, fk=fk,
            player=id2name.get(e["playerId"], ""),
            kick_lane=kick_lane, kick_lane5=lane5(klx),
            kick_lx=round(klx, 2), kick_width_m=round(abs(klx), 2),
            kick_depth_m=round(halfL - kay, 1),
            kick_third=("ファイナルサード" if kay > halfL / 3 else
                        "ミドルサード" if kay >= -halfL / 3 else "自陣サード"),
            end_lx=round(elx, 2), end_depth_m=round(halfL - eay, 1),
            end_in_box=bool(eay >= halfL - 16.5 and abs(elx) <= 20.16),
            dist_m=round(math.hypot(elx - klx, eay - kay), 1),
            completed=e["receiverSlot"] != 255,
            max_abs_lx_entry_to_kick=max_abs_lx,
            ball_lx_at_kick_frame=f["blx"],
            category=cat,
        ))

# 再現確認
repro = {ln: dict(n=sum(r["lane"] == ln for r in rows),
                  first=dict(collections.Counter(
                      r["first_kind"] for r in rows if r["lane"] == ln)))
         for ln in ("中央", "ハーフスペース", "ワイド")}

inner = [d for d in detail if d["entry_lane"] in ("中央", "ハーフスペース")]
summary = {}
for ln in ("中央", "ハーフスペース", "ワイド"):
    ds = [d for d in detail if d["entry_lane"] == ln]
    summary[ln] = dict(
        n=len(ds),
        by_category=dict(collections.Counter(d["category"] for d in ds)),
        by_kick_lane=dict(collections.Counter(d["kick_lane"] for d in ds)),
        by_event_type=dict(collections.Counter(d["event_type"] for d in ds)),
        immediate=sum(d["immediate"] for d in ds),
        sec_median=round(st.median([d["sec_after_entry"] for d in ds]), 1) if ds else None,
        sec_range=[min(d["sec_after_entry"] for d in ds),
                   max(d["sec_after_entry"] for d in ds)] if ds else None,
        kick_width_median=round(st.median([d["kick_width_m"] for d in ds]), 1) if ds else None,
    )

# クロス台帳: ノジマ全クロスの供給レーン（定義に位置条件がないことの実測）
def ledger_dist(rs):
    return dict(n=len(rs),
                by_kick_lane=dict(collections.Counter(
                    lane(float(r["lx"])) for r in rs)),
                by_event_type=dict(collections.Counter(
                    int(r["event_type"]) for r in rs)))

noj_open = [r for r in ledger_rows if r["team"] == "ノジマ" and r["corner"] == "オープンプレー"]
noj_all = [r for r in ledger_rows if r["team"] == "ノジマ"]
ledger = dict(
    nojima_open=ledger_dist(noj_open),
    nojima_all=ledger_dist(noj_all),
    open_by_type_kick_lane={
        str(t): dict(collections.Counter(
            lane(float(r["lx"])) for r in noj_open if int(r["event_type"]) == t))
        for t in (12, 13, 15, 16)},
    open_central_kicks=[
        {k: r[k] for k in ("date", "opponent", "time", "player", "zone", "lx",
                           "depth_from_goalline_m", "event_type", "flags",
                           "trajectory", "end_zone", "completed")}
        for r in noj_open if lane(float(r["lx"])) == "中央"],
)

out = dict(
    definition=("クロス = fmlensイベント種別12/13/15/16（ゲーム側のイベント分類）。"
                "供給位置の条件は入っていない。コーナー(flags bit6)とFK(bit4)も含む。"
                "入口レーンはボールがファイナルサードへ入ったフレームのレーン、"
                "最初のプレーは入口後（-0.3秒の許容つき）最初に起きたパス／クロス／"
                "シュートのイベントで、時間の上限はない（即クロスだけ5秒以内）。"),
    reproduction=repro, summary=summary, ledger=ledger,
    inner_entry_detail=inner, all_first_cross_detail=detail)
(BASE / "t07-first-cross-audit-2026-12-10.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(dict(reproduction=repro, summary=summary,
                      ledger={k: v for k, v in ledger.items()
                              if k != "open_central_kicks"},
                      n_central_kicks_ledger=len(ledger["open_central_kicks"])),
                 ensure_ascii=False, indent=1))
print("\n--- 内側入口で最初のプレーがクロスの明細 ---")
for d in inner:
    print(f"{d['date']} {d['minute']:>5}分 入口{d['entry_lane5']}(lx{d['entry_lx']}) "
          f"+{d['sec_after_entry']}秒 type{d['event_type']} flags{d['flags']} "
          f"{'CK' if d['corner'] else ''}{'FK' if d['fk'] else ''} "
          f"蹴り{d['kick_lane5']}(幅{d['kick_width_m']}m 深さ{d['kick_depth_m']}m {d['kick_third']}) "
          f"{d['player']} 距離{d['dist_m']}m 到達lx{d['end_lx']} 深さ{d['end_depth_m']} "
          f"{'完了' if d['completed'] else '未完了'} | {d['category']}")

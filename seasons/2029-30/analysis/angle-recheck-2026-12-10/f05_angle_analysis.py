#!/usr/bin/env python3
"""F-05／A-1 angle再検証（2026-12-10、新ゲームモデル再検証）。

奪取局面について、奪った選手（局面開始フレームのボール保持者スロット。
取れない場合はボール最寄りの自チーム選手で代替）の身体の向き（angle）を、
新ゲームモデルA-1の分岐軸として初めて機械集計する。

定義は phenomenon-05（wide-to-central-and-regain-distribution-analysis.py）と同一:
- 奪取局面: 保持セグメント（possession、Noneは直前継続）の直前セグメントが相手。
- 1本目: 局面内の最初の自チームのパス／クロス試行（スローイン除外）。
  方向は到達点−開始点の縦差で 後ろ（-2m未満）／横（-2〜2m）／前（2m超）。
- シュート: 同一局面内の自チームのシュートイベント有無。
- 向き: angle を B.norm と同じ線形変換＋チーム符号で変換し、
  自チーム攻撃方向から測った角度（0=前、180=後ろ）。
  分類は 前向き45度以内／横向き45〜135度／後ろ向き135度超。
- セーフティの受け手の代理: 1本目の受け手が、受領フレームで最寄り相手3m以上
  （フリー）かつ前向き90度以内で受けられたこと。
出力: f05-angle-analysis.json
"""
import collections, json, math, pathlib, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent / "data/2029-30/angle-ledger"))
import build_cross_ledger as B  # noqa: E402

PASS_TYPES = (7, 8, 10, 11)
CROSS_TYPES = (12, 13, 15, 16)
SHOT_TYPES = (1, 2, 3, 4, 5)
THROW_IN_BIT = 8


def pct(n, d):
    return round(100 * n / d, 1) if d else None


def facing_deg(period, ang, nojima):
    if ang is None or ang >= 361:
        return None
    s = B.ORIENT.get(period, -1 if period == 1 else 1)
    vy = s * math.cos(math.radians(ang))
    if nojima != "home":
        vy = -vy
    return round(math.degrees(math.acos(max(-1.0, min(1.0, vy)))), 1)


def facing_class(deg):
    if deg is None:
        return "不明"
    return "前向き" if deg <= 45 else "横向き" if deg <= 135 else "後ろ向き"


def extract(match):
    frames, events = B.parse(match["path"])
    frames = [f for f in frames if f["period"] < 3]
    B.ORIENT.clear()
    for period in (1, 2):
        ys = [p[5] for f in frames[::200] if f["period"] == period
              for p in f["players"] if p[0] == 0 and p[4]]
        if ys:
            B.ORIENT[period] = -1 if sum(ys) / len(ys) > 0 else 1
    halfL = frames[-1]["halfL"] or 50.325
    nojima = match["nojima"]
    opp = "away" if nojima == "home" else "home"
    sign_n = 1 if nojima == "home" else -1
    by_tick = {f["tick"]: i for i, f in enumerate(frames)}

    def to_nojima(period, x, y):
        lx, ay = B.norm(period, x, y)
        return sign_n * lx, sign_n * ay

    cur = None
    for f in frames:
        if f["possession"] is not None:
            cur = f["possession"]
        f["_poss"] = cur
        f["_ball"] = to_nojima(f["period"], f["ballX"] / 100, f["ballY"] / 100)

    evs = []
    for e in events:
        if e["tick"] not in by_tick:
            continue
        f = frames[by_tick[e["tick"]]]
        lx, ay = to_nojima(f["period"], e["lat"], e["lon"])
        if e["traj"]:
            elx, eay = to_nojima(f["period"], e["traj"][-1][0], e["traj"][-1][1])
        else:
            elx, eay = lx, ay
        evs.append(dict(type=e["eventType"], flags=e["flags"], team=e["team"],
                        tick=e["tick"], comp=e["completionTick"], disp=f["displayTick"],
                        period=f["period"], lx=lx, ay=ay, elx=elx, eay=eay,
                        frame_idx=by_tick[e["tick"]], pid=e["playerId"], rid=e["receiverId"]))
    evs.sort(key=lambda r: (r["tick"], r["frame_idx"]))

    segs = []
    start = 0
    for i in range(1, len(frames) + 1):
        if i == len(frames) or frames[i]["_poss"] != frames[start]["_poss"] \
                or frames[i]["period"] != frames[start]["period"]:
            segs.append((start, i - 1))
            start = i

    import bisect
    ev_frame_idx = [ev["frame_idx"] for ev in evs]
    rows = []
    for si, (s, e_idx) in enumerate(segs):
        if frames[s]["_poss"] != nojima:
            continue
        prev_team = frames[segs[si - 1][0]]["_poss"] if si > 0 and \
            frames[segs[si - 1][0]]["period"] == frames[s]["period"] else None
        if prev_team != opp:
            continue
        f0 = frames[s]
        seg_evs = evs[bisect.bisect_left(ev_frame_idx, s):bisect.bisect_right(ev_frame_idx, e_idx)]
        shots = [ev for ev in seg_evs if ev["team"] == nojima and ev["type"] in SHOT_TYPES]
        dist_evs = [ev for ev in seg_evs if ev["team"] == nojima
                    and ev["type"] in PASS_TYPES + CROSS_TYPES
                    and not (ev["flags"] & THROW_IN_BIT)]
        first = dist_evs[0] if dist_evs else None

        # 奪った選手: 開始フレームの保持者スロット。相手/不明なら最寄りの自チーム選手。
        winner = None
        hs = f0["holderSlot"]
        for p in f0["players"]:
            if p[0] == hs and p[4]:
                winner = p
                break
        bx, by = f0["_ball"]
        if winner is None or winner[2] != nojima:
            cand = []
            for p in f0["players"]:
                if p[4] and p[2] == nojima:
                    px, py = to_nojima(f0["period"], p[3], p[5])
                    cand.append((math.hypot(px - bx, py - by), p))
            winner = min(cand)[1] if cand else None
        w_deg = facing_deg(f0["period"], winner[6] if winner and len(winner) > 6 else 361, nojima) \
            if winner else None

        # 1本目の受け手の向きとフリーさ（受領フレーム=完了tickのフレーム、無ければキックフレーム）
        r_deg, r_free = None, None
        if first is not None:
            ci = by_tick.get(first["comp"], first["frame_idx"])
            cf = frames[ci]
            rp = next((p for p in cf["players"] if p[1] == first["rid"] and p[4]), None)
            if rp is not None:
                r_deg = facing_deg(cf["period"], rp[6] if len(rp) > 6 else 361, nojima)
                rx, ry = to_nojima(cf["period"], rp[3], rp[5])
                dists = []
                for p in cf["players"]:
                    if p[4] and p[2] == opp:
                        ox, oy = to_nojima(cf["period"], p[3], p[5])
                        dists.append(math.hypot(ox - rx, oy - ry))
                r_free = (min(dists) >= 3) if dists else None

        def direction(ev):
            if ev is None:
                return None
            g = ev["eay"] - ev["ay"]
            return "後ろ" if g < -2 else "前" if g > 2 else "横"

        lx, ay = f0["_ball"]
        rows.append(dict(
            date=match["date"], opponent=match["opponent"],
            minute=round(f0["displayTick"] / 240, 1),
            regain_third=("ファイナルサード" if ay > halfL / 3 else
                          "自陣サード" if ay < -halfL / 3 else "ミドルサード"),
            winner_facing_deg=w_deg, winner_facing=facing_class(w_deg),
            first_dir=direction(first),
            first_completed=bool(first and first["type"] == 7),
            receiver_facing_deg=r_deg, receiver_facing=facing_class(r_deg),
            receiver_free=r_free,
            safety_receiver=bool(r_free and r_deg is not None and r_deg <= 90),
            reached_ft=any(fr["_ball"][1] > halfL / 3 for fr in frames[s:e_idx + 1]),
            shot=bool(shots),
            dur_sec=round((frames[e_idx]["displayTick"] - f0["displayTick"]) / 4, 1),
        ))
    return rows


def rate(rows, key="shot"):
    return dict(n=len(rows), shot_n=sum(r[key] for r in rows),
                shot_pct=pct(sum(r[key] for r in rows), len(rows)),
                reached_ft_pct=pct(sum(r["reached_ft"] for r in rows), len(rows)))


def main():
    matches = B.collect_matches()
    rows = []
    for m in matches:
        r = extract(m)
        rows += r
        print(m["date"], m["opponent"], "regains", len(r))
    with_first = [r for r in rows if r["first_dir"]]
    out = dict(
        scope=dict(matches=len(matches), regains=len(rows), with_first=len(with_first),
                   winner_angle_coverage=pct(sum(r["winner_facing_deg"] is not None for r in rows), len(rows))),
        by_first_dir={d: rate([r for r in with_first if r["first_dir"] == d])
                      for d in ("後ろ", "横", "前")},
        by_winner_facing={c: rate([r for r in rows if r["winner_facing"] == c])
                          for c in ("前向き", "横向き", "後ろ向き", "不明")},
        winner_facing_x_first_dir={
            c: {d: rate([r for r in with_first if r["winner_facing"] == c and r["first_dir"] == d])
                for d in ("後ろ", "横", "前")}
            for c in ("前向き", "横向き", "後ろ向き")},
        back_first_by_winner_facing={
            c: rate([r for r in with_first if r["first_dir"] == "後ろ" and r["winner_facing"] == c])
            for c in ("前向き", "横向き", "後ろ向き")},
        a1_safety_pattern=dict(
            winner_back_first_back=rate([r for r in with_first
                                         if r["winner_facing"] == "後ろ向き" and r["first_dir"] == "後ろ"]),
            winner_back_first_back_safety_receiver=rate(
                [r for r in with_first if r["winner_facing"] == "後ろ向き"
                 and r["first_dir"] == "後ろ" and r["safety_receiver"]]),
            winner_back_first_back_no_safety=rate(
                [r for r in with_first if r["winner_facing"] == "後ろ向き"
                 and r["first_dir"] == "後ろ" and not r["safety_receiver"]]),
            winner_back_first_forward=rate([r for r in with_first
                                            if r["winner_facing"] == "後ろ向き" and r["first_dir"] == "前"]),
            winner_forward_first_back=rate([r for r in with_first
                                            if r["winner_facing"] == "前向き" and r["first_dir"] == "後ろ"]),
            winner_forward_first_forward=rate([r for r in with_first
                                               if r["winner_facing"] == "前向き" and r["first_dir"] == "前"]),
        ),
        by_regain_third_x_winner_facing={
            t: {c: rate([r for r in rows if r["regain_third"] == t and r["winner_facing"] == c])
                for c in ("前向き", "横向き", "後ろ向き")}
            for t in ("自陣サード", "ミドルサード", "ファイナルサード")},
    )
    (BASE / "f05-angle-analysis.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

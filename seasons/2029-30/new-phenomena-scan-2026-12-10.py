#!/usr/bin/env python3
"""新鮮な目スキャン第2弾（2026-12-10）: 10項目・未解決シートと重ならない現象を探す。

母数: .fmlens 9試合。保持局面の定義は long-possession-analysis.py と同一
（possession継続、None 2秒以内は継続、前後半境界で切断）。
角度（事前に固定）:
 A 相手保持局面の時間帯別シュート率・xG（被攻撃の時間帯集中）
 B スコア状態別の相手保持局面の危険度（ノジマ視点: リード/同点/ビハインド時）
 C ノジマGK起点局面: 最初の配球の距離（ロング/ショート）別の到達・シュート・喪失
 D イベント種別の分布（スローイン等の未使用イベントの有無確認）
 E ノジマのキックオフ直後局面（試合開始・失点後を含む再開直後60秒以内に始まる局面）
 F 相手のファイナルサード開始局面（相手が高い位置で保持を開始した局面の危険度）
 G ノジマ保持局面のパス本数0〜1本局面（直接性）の結末
出力: new-phenomena-scan-2026-12-10.json
"""
import collections, json, math, pathlib, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "data/2029-30/cross-ledger"))
import build_cross_ledger as B  # noqa: E402
import importlib.util as _ilu  # noqa: E402
_spec = _ilu.spec_from_file_location("LP", BASE / "long-possession-analysis.py")
LP = _ilu.module_from_spec(_spec); _spec.loader.exec_module(LP)

SHOT = (1, 2, 3, 4, 5)
PASS = (7, 8, 10, 11)


def rate(seqs):
    n = len(seqs)
    k = sum(1 for s in seqs if s["shots"] > 0)
    return dict(n=n, shot_seqs=k,
                rate_pct=round(100 * k / n, 1) if n else None,
                xg_per_seq=round(statistics.mean([s["xg_seq"] for s in seqs]), 4) if n else None,
                dur_med=round(statistics.median([s["dur"] for s in seqs]), 1) if n else None)


def band(minute):
    for lo, hi in [(0, 15), (15, 30), (30, 45), (45, 60), (60, 75), (75, 200)]:
        if lo <= minute < hi:
            return f"{lo}-{hi if hi < 200 else '90+'}分"
    return "?"


def main():
    matches = B.collect_matches()
    noj_seqs, opp_seqs = [], []
    gk_rows, restart_rows, ev_types = [], [], collections.Counter()
    for m in matches:
        frames, events = LP.prepare_frames(m)
        noj = m["nojima"]
        opp = "away" if noj == "home" else "home"
        ns = LP.enrich(m, frames, events, noj)
        os_ = LP.enrich(m, frames, events, opp)
        # enrich の score は攻撃側視点。相手局面は符号反転してノジマ視点に統一
        for s in os_:
            s["score_noj"] = -s["score"]
        for s in ns:
            s["score_noj"] = s["score"]
        noj_seqs += ns
        opp_seqs += os_
        ev_types.update(e["eventType"] for e in events)
        # C: GK起点（局面の最初のイベントがGKのパス）
        gk_slot = 0 if noj == "home" else 18
        by_tick = {f["tick"]: i for i, f in enumerate(frames)}
        for a, b in LP.seq_indices(frames, noj):
            fa, fb = frames[a], frames[b]
            ev = [e for e in events if e["team"] == noj
                  and fa["tick"] <= e["tick"] <= fb["tick"]]
            if not ev:
                continue
            e0 = min(ev, key=lambda e: e["tick"])
            if e0["playerSlot"] != gk_slot or e0["eventType"] not in PASS:
                continue
            # 配球距離: キック地点と受け手地点（イベント座標 lat/lon をそのまま距離近似）
            dist = None
            if e0["traj"]:
                (x1, y1), (x2, y2) = e0["traj"][0], e0["traj"][-1]
                dist = math.hypot(x2 - x1, y2 - y1)
            seq = next((s for s in ns if abs(s["minute"] - fa["dt"] / 240) < 0.3
                        and s["date"] == m["date"]), None)
            gk_rows.append(dict(date=m["date"], dist=dist,
                                dur=(fb["dt"] - fa["dt"]) / 4,
                                shots=sum(1 for e in ev if e["eventType"] in SHOT)))
        # E: 再開直後（各ピリオド開始およびゴール直後60秒以内に始まるノジマ局面）
        goal_ticks = [f["tick"] for i, f in enumerate(frames)
                      if i and (f["hg"] + f["ag"]) != (frames[i - 1]["hg"] + frames[i - 1]["ag"])]
        period_starts = {}
        for f in frames:
            period_starts.setdefault(f["per"], f["tick"])
        marks = list(period_starts.values()) + goal_ticks
        for s in ns:
            st_tick = None
            # seq開始tickは minute から近似できないため frames との対応は dur/開始dtで代用しない
        print(m["date"], m["opponent"], "noj", len(ns), "opp", len(os_), flush=True)

    out = {}
    # A 時間帯別（相手）
    out["A_opp_by_time_band"] = {
        b: rate([s for s in opp_seqs if band(s["minute"]) == b])
        for b in ["0-15分", "15-30分", "30-45分", "45-60分", "60-75分", "75-90+分"]}
    out["A_noj_by_time_band"] = {
        b: rate([s for s in noj_seqs if band(s["minute"]) == b])
        for b in ["0-15分", "15-30分", "30-45分", "45-60分", "60-75分", "75-90+分"]}
    # B スコア状態別（相手危険度、ノジマ視点）
    out["B_opp_by_score_noj"] = {
        k: rate([s for s in opp_seqs if (s["score_noj"] > 0) == (k == "リード")
                 and (s["score_noj"] == 0) == (k == "同点")
                 and (s["score_noj"] < 0) == (k == "ビハインド")])
        for k in ["リード", "同点", "ビハインド"]}
    # F 相手の開始サード別
    out["F_opp_by_start_third"] = {
        t: rate([s for s in opp_seqs if s["third"] == t])
        for t in ["自陣サード", "ミドルサード", "ファイナルサード"]}
    out["F_noj_by_start_third"] = {
        t: rate([s for s in noj_seqs if s["third"] == t])
        for t in ["自陣サード", "ミドルサード", "ファイナルサード"]}
    # G パス本数（ノジマ）
    out["G_noj_by_passes"] = {
        k: rate([s for s in noj_seqs if (s["passes"] == 0) == (k == "0本")
                 or (s["passes"] in (1, 2)) == (k == "1-2本")
                 or (s["passes"] >= 3) == (k == "3本以上")])
        for k in ["0本", "1-2本", "3本以上"]}
    # C GK起点
    gk_long = [g for g in gk_rows if g["dist"] is not None and g["dist"] >= 30]
    gk_short = [g for g in gk_rows if g["dist"] is not None and g["dist"] < 30]
    def gkr(rows):
        n = len(rows)
        return dict(n=n, shot_seqs=sum(1 for g in rows if g["shots"] > 0),
                    rate_pct=round(100 * sum(1 for g in rows if g["shots"] > 0) / n, 1) if n else None,
                    dur_med=round(statistics.median([g["dur"] for g in rows]), 1) if n else None)
    out["C_gk_start"] = dict(all=len(gk_rows), long30m=gkr(gk_long), short30m=gkr(gk_short),
                             dist_missing=sum(1 for g in gk_rows if g["dist"] is None))
    out["D_event_types"] = dict(sorted(ev_types.items()))
    out["totals"] = dict(noj_seqs=len(noj_seqs), opp_seqs=len(opp_seqs))
    pathlib.Path(BASE / "new-phenomena-scan-2026-12-10.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""C-13測定の実施（Q-256、2026-12-17、段階3=実装、型X新規抽出1件）。

設計は c13-supply-downstream-design-2026-12-17.md（段階1計画・段階2テスト完了、
判定表は結果を見る前に固定済み）。既存束 c07-v2-all-matches-2026-12-16.json の
成立ランと供給分類は再計算しない。検算ゲート: 群別件数が既存束の
supply_achieved_total と一致し、再導出した供給分類が保存分類と全件一致すること。

下流の接続（本抽出が新規に行う部分）:
- 起点: a/b群=窓内（開始〜到達+2秒）の供給イベントのフレーム。
  供給イベントの直前までに保持が相手へ途切れた件は b/a から外し
  「供給（保持の途切れ）」として件数だけ別行に出す（段階2の直し）。
  c群=到達フレーム（achieved_i）。
- 主窓: 起点から同じ保持系列（_poss が自チームのまま、period同一）の終わりまで。
  系列の途中でセットプレー除外区間に入った件はその時点で打ち切り（件数を併記）。
- 補助窓: 起点から10秒（40フレーム）以内、かつ系列内。
- 指標: シュート有無・シュート単位xG（assign_shot_xg済み _xg）、
  ボックス到達（弾道を除く現行方式 box_arrival_excl_shot_flight）、
  ファイナルサード到達。系列の長さ（秒）の分布も併記する（段階2の直し）。
出力: c13-supply-downstream-2026-12-17.json
再実行: python3 c13-supply-downstream-2026-12-17.py
"""
import collections, glob, importlib.util, json, pathlib, statistics, sys
BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as M
spec = importlib.util.spec_from_file_location("trial", BASE / "c07-behind-line-runs-trial-2026-12-15.py")
T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)
D = T.D
AFTER = T.AFTER
PASS_TYPES = T.PASS_TYPES

existing = json.loads((BASE / "c07-v2-all-matches-2026-12-16.json").read_text(encoding="utf-8"))
FDIR = BASE / "data/2029-30/fmlens"
metas, name2pid_all = {}, {}
for p in sorted(FDIR.glob("replay-*.json")):
    d = json.loads(p.read_text(encoding="utf-8"))
    metas[d["meta"]["date"]] = d["meta"]
    name2pid_all[d["meta"]["date"]] = {pl["name"]: pl["id"] for pl in d["players"]}
paths = {p.name[:10]: p for p in sorted(FDIR.glob("*.fmlens"))}

def agg(rows):
    n = len(rows)
    if not n: return dict(n=0)
    return dict(
        n=n,
        shot_runs=sum(1 for r in rows if r["shot_main"]),
        shot_rate=round(sum(1 for r in rows if r["shot_main"]) / n, 4),
        shots=sum(r["shots_main"] for r in rows),
        xg_per_run=round(sum(r["xg_main"] for r in rows) / n, 4),
        box_rate=round(sum(1 for r in rows if r["box_main"]) / n, 4),
        ft_rate=round(sum(1 for r in rows if r["ft_main"]) / n, 4),
        shot_rate_10s=round(sum(1 for r in rows if r["shot_10s"]) / n, 4),
        xg_per_run_10s=round(sum(r["xg_10s"] for r in rows) / n, 4),
        box_rate_10s=round(sum(1 for r in rows if r["box_10s"]) / n, 4),
        series_sec_median=round(statistics.median(r["series_sec"] for r in rows), 2),
        series_sec_mean=round(statistics.mean(r["series_sec"] for r in rows), 2),
    )

all_rows, mismatches, gate_counts = [], 0, collections.Counter()
truncated_total = 0
for date in sorted(paths):
    meta = metas[date]
    nojima_side = "home" if "Nojima" in meta["home"] or "ノジマ" in meta["home"] else "away"
    d = D.load(dict(path=paths[date], nojima=nojima_side, date=date), {})
    frames, rows = d["frames"], d["rows"]
    nojima, opp, halfL = d["nojima"], d["opp"], d["halfL"]
    name2pid = name2pid_all[date]
    # セットプレー除外区間（打ち切り判定用）
    ivs = []
    for t in ("home", "away"):
        ivs += M.setpiece_exclusion_intervals(frames, t, [r for r in rows if r["team"] == t],
                                              per_key="period", poss_key="_poss", idx_key="frame_idx")
    def sp_cut(team, a, b):
        for lo, hi, kind, e in ivs:
            if e["team"] == team and a < lo <= b:
                return lo
        return None
    events_by_team = collections.defaultdict(list)
    for r in rows:
        if r["type"] in PASS_TYPES: events_by_team[r["team"]].append(r)
    shots_by_team = collections.defaultdict(list)
    for r in rows:
        if r["team"] in (nojima, opp) and r["type"] in M.SHOT_TYPES: shots_by_team[r["team"]].append(r)
    for run in existing["matches"][date]["runs"]:
        if not run["achieved"]: continue
        gate_counts[run["supply"]] += 1
        team = run["team"]; pid = name2pid.get(run["name"])
        end_w = run["achieved_i"] + AFTER
        evs = [r for r in events_by_team[team] if run["start"] <= r["frame_idx"] <= end_w]
        # 供給分類の再導出（保存分類と一致するはず）
        if any(r.get("rid") == pid for r in evs): cls = "a_本人宛て"
        elif any(r.get("rid") not in (None, 0) for r in evs): cls = "b_別選手宛て"
        elif evs: cls = "宛先不明"
        else: cls = "c_供給なし"
        if cls != run["supply"]: mismatches += 1; continue
        if cls == "宛先不明": continue
        group = cls
        if cls in ("a_本人宛て", "b_別選手宛て"):
            cand = [r for r in evs if (r.get("rid") == pid if cls.startswith("a") else (r.get("rid") not in (None, 0) and r.get("rid") != pid))]
            sup = cand[0]
            origin = sup["frame_idx"]
            # 段階2: 供給前に保持が途切れた件は別行
            broke = any(frames[i]["_poss"] not in (None, team) for i in range(run["achieved_i"], origin + 1))
            if broke:
                all_rows.append(dict(date=date, side=run["side"], group="x_供給_保持途切れ", count_only=True))
                continue
        else:
            origin = run["achieved_i"]
        # 保持系列の終わり
        per = frames[origin]["period"]
        e = origin
        while e + 1 < len(frames) and frames[e + 1]["period"] == per and frames[e + 1]["_poss"] == team:
            e += 1
        truncated = False
        cut = sp_cut(team, origin, e)
        if cut is not None:
            e = cut - 1; truncated = True; truncated_total += 1
        def window_metrics(hi):
            shots = [r for r in shots_by_team[team] if origin <= r["frame_idx"] <= hi]
            coords, fs_rel, fs_xy = [], None, None
            sgn = 1 if team == nojima else -1
            for i in range(origin, hi + 1):
                lx, ay = frames[i]["_ball"]; coords.append((lx, sgn * ay))
            if shots:
                fs_rel = shots[0]["frame_idx"] - origin
                lx, ay = frames[shots[0]["frame_idx"]]["_ball"]; fs_xy = (lx, sgn * ay)
            ba = M.box_arrival_excl_shot_flight(coords, fs_rel, fs_xy, halfL)
            ft = any(c[1] > halfL / 3 for c in coords)
            return dict(shot=bool(shots), shots=len(shots), xg=round(sum(r.get("_xg", 0.0) for r in shots), 4),
                        box=bool(ba["box_excl_flight"]), ft=ft)
        m_main = window_metrics(e)
        m_10 = window_metrics(min(e, origin + 40))
        sgn = 1 if team == nojima else -1
        slx, say = frames[run["start"]]["_ball"]
        start_third = M.third_of(sgn * say, halfL)
        fo = frames[origin]
        diff = fo[team]["goals"] - fo[opp]["goals"]
        score = "リード" if (diff > 0) == (team == nojima) and diff != 0 else ("ビハインド" if diff != 0 else "同点")
        # スコア状態はノジマ基準でなく当該チーム基準に直す
        td = fo[team]["goals"] - fo[opp]["goals"]
        score = "リード" if td > 0 else "ビハインド" if td < 0 else "同点"
        all_rows.append(dict(date=date, side=run["side"], group=group, count_only=False,
                             origin=origin, series_end=e, series_sec=round((e - origin) / 4, 2),
                             truncated=truncated, start_third=start_third, score=score,
                             shot_main=m_main["shot"], shots_main=m_main["shots"], xg_main=m_main["xg"],
                             box_main=m_main["box"], ft_main=m_main["ft"],
                             shot_10s=m_10["shot"], xg_10s=m_10["xg"], box_10s=m_10["box"]))

gate_ok = dict(gate_counts) == existing["supply_achieved_total"]
main = [r for r in all_rows if not r.get("count_only")]
count_only = collections.Counter(r["group"] for r in all_rows if r.get("count_only"))
out = dict(
    definition="C-13段階3実施（設計 c13-supply-downstream-design-2026-12-17.md、段階2の直し反映）。主窓=保持系列全体、補助窓=10秒。",
    gate=dict(supply_counts_match_existing=gate_ok, gate_counts=dict(gate_counts),
              existing=existing["supply_achieved_total"], classification_mismatches=mismatches),
    count_only_rows=dict(count_only), setpiece_truncated=truncated_total,
    main_table={}, by_side={}, by_start_third={}, by_score={}, rows=main)
for g in ("a_本人宛て", "b_別選手宛て", "c_供給なし"):
    out["main_table"][g] = agg([r for r in main if r["group"] == g])
    for side in ("ノジマ", "相手"):
        out["by_side"][f"{side}|{g}"] = agg([r for r in main if r["group"] == g and r["side"] == side])
    for th in ("自陣サード", "ミドルサード", "ファイナルサード"):
        out["by_start_third"][f"{th}|{g}"] = agg([r for r in main if r["group"] == g and r["start_third"] == th])
    for sc in ("リード", "同点", "ビハインド"):
        out["by_score"][f"{sc}|{g}"] = agg([r for r in main if r["group"] == g and r["score"] == sc])
(BASE / "c13-supply-downstream-2026-12-17.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("GATE", gate_ok, dict(gate_counts), "mismatch", mismatches, "count_only", dict(count_only), "truncated", truncated_total)
for g, v in out["main_table"].items(): print(g, v)
for k in ("ノジマ|b_別選手宛て", "ノジマ|c_供給なし", "相手|b_別選手宛て", "相手|c_供給なし"):
    print(k, out["by_side"][k])

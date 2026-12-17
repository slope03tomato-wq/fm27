#!/usr/bin/env python3
"""C-13次条件(b)段階3実施（Q-273、2026-12-17）: c群の系列が短い理由の切り分け。

設計は c13-cgroup-short-series-design-2026-12-17.md（段階1〜2完了、段階2の直し反映）。
既存束 c13-supply-downstream-2026-12-17.json の c群明細（807件）へ、到達フレームと
到達〜到達+2秒（8フレーム）の保持チームを接続する新規抽出1件。
分類（段階2の直しどおり）:
- c0 保持なし: 到達〜到達+8フレームの全フレームで _poss が自チームでない
- c2 打ち切り: 既存束の truncated が真（c0と重なる場合は c0 を優先し、重なり件数を併記）
- c1 即時喪失: c0・c2でなく、系列長さが2秒以下
- c3 保持継続: 上記以外
- 到達が period 終端から2秒以内の件は分類から外し件数だけ併記（段階2の直し）。
下流（シュート・xG）は c1・c3 だけで比べ、c0 では数えない（段階2の直し）。
出力: c13-cgroup-classify-2026-12-17.json
再実行: python3 c13-cgroup-classify-2026-12-17.py
"""
import collections, importlib.util, json, pathlib, sys
BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
spec = importlib.util.spec_from_file_location("allm", BASE / "c07-v2-all-matches-2026-12-16.py")
# c07-v2-all-matches は import 時に全試合集計を再実行してしまうため、loader だけを trial 経由で取る
spec2 = importlib.util.spec_from_file_location("trial", BASE / "c07-behind-line-runs-trial-2026-12-15.py")
T = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(T)
D = T.D
FDIR = BASE / "data/2029-30/fmlens"
down = json.loads((BASE / "c13-supply-downstream-2026-12-17.json").read_text(encoding="utf-8"))
runs07 = json.loads((BASE / "c07-v2-all-matches-2026-12-16.json").read_text(encoding="utf-8"))
c_rows = [r for r in down["rows"] if r["group"] == "c_供給なし"]
by_key = collections.defaultdict(list)
for r in c_rows: by_key[r["date"]].append(r)
metas = {}
for p in sorted(FDIR.glob("replay-*.json")):
    dd = json.loads(p.read_text(encoding="utf-8")); metas[dd["meta"]["date"]] = dd["meta"]
paths = {p.name[:10]: p for p in sorted(FDIR.glob("*.fmlens"))}
out_rows, edge_excluded, overlap_c0_c2 = [], 0, 0
for date, rs in sorted(by_key.items()):
    meta = metas[date]
    ns = "home" if "Nojima" in meta["home"] or "ノジマ" in meta["home"] else "away"
    d = D.load(dict(path=paths[date], nojima=ns, date=date), {})
    frames = d["frames"]
    # 既存束の runs と c明細を origin（到達フレーム）で対応させる: c明細の origin が到達フレーム
    achieved = {}
    for run in runs07["matches"][date]["runs"]:
        if run["achieved"] and run["supply"] == "c_供給なし":
            achieved.setdefault(run["achieved_i"], []).append(run)
    used = collections.Counter()
    for r in rs:
        origin = r["origin"]
        team = None
        # 明細の side から team を引く
        team = d["nojima"] if r["side"] == "ノジマ" else d["opp"]
        per = frames[origin]["period"]
        # period 終端までの距離
        last = max(i for i, f in enumerate(frames) if f["period"] == per)
        if last - origin <= 8:
            edge_excluded += 1; continue
        window = frames[origin:origin + 9]
        has_poss = any(f["_poss"] == team for f in window)
        cls = None
        if not has_poss: cls = "c0_保持なし"
        if r["truncated"] and cls == "c0_保持なし": overlap_c0_c2 += 1
        if cls is None and r["truncated"]: cls = "c2_打ち切り"
        if cls is None and r["series_sec"] <= 2: cls = "c1_即時喪失"
        if cls is None: cls = "c3_保持継続"
        out_rows.append(dict(date=date, side=r["side"], cls=cls, series_sec=r["series_sec"],
                             shot_main=r["shot_main"], xg_main=r["xg_main"], truncated=r["truncated"]))
def agg(rs):
    n = len(rs)
    return dict(n=n, shot_rate=round(sum(1 for r in rs if r["shot_main"]) / n, 4) if n else None,
                xg_per_run=round(sum(r["xg_main"] for r in rs) / n, 4) if n else None)
summary = {}
for side in ("ノジマ", "相手"):
    summary[side] = {}
    for cls in ("c0_保持なし", "c1_即時喪失", "c2_打ち切り", "c3_保持継続"):
        summary[side][cls] = agg([r for r in out_rows if r["side"] == side and r["cls"] == cls])
res = dict(gate=dict(c_rows_in=len(c_rows), classified=len(out_rows), edge_excluded=edge_excluded,
                     overlap_c0_and_truncated=overlap_c0_c2),
           summary=summary, rows=out_rows)
(BASE / "c13-cgroup-classify-2026-12-17.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(res["gate"], ensure_ascii=False))
print(json.dumps(summary, ensure_ascii=False, indent=1))

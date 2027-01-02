#!/usr/bin/env python3
"""束C（Q-429、2026-12-18夜）: C-13残り条件／C-28局面分類／C-29層別。

定義は結果を見る前に本docstringで固定する（既存の物差しは変えない）。

C-13残り条件（ノジマ側c群の系列が短い理由の切り分け）:
- 対象: c13-supply-downstream の c群807件のうち、c13-cgroup-classify で
  分類済みの805件（端数2件除外は既存分類どおり）。
- c0（保持なし）については、到達フレーム origin の前後2秒（±8フレーム）の
  保持表示 _poss の並びで内訳を分ける:
  A 相手保持継続: 前後とも相手保持のみ
  B 喪失直後: 前2秒内に自チーム保持→相手保持の変化があり到達後は相手保持
  C 保持なし混在: 前後に保持表示なし（None）を含む
  D その他混在
- c1（即時喪失）については、系列長（series_sec）の分布と、到達後に最初に
  現れる自チームのボールイベント種別（d["rows"]、種別は fmlens_metrics の
  PASS_TYPES/CROSS_TYPES/SHOT_TYPES/種別24で分類）を併記する。

C-28（c0のランの局面分類）:
- c0全件（両軍）へ上記A〜Dの局面分類をそのまま適用し、側別に集計する。
  c0の定義（到達〜+2秒で自チーム保持なし）は既存分類どおり。

C-29（選手別成立率の層別）:
- 対象: c07-v2-all-matches の runs 全件（v2主定義）。開始位置は start_rel
  （ライン手前距離m）を 1〜2／2〜3／3〜5／5〜7m の帯で層別する。
- 相手ラインの高さは、開始フレームで守備側の後ろから2人目の選手の ay
  （ノジマ基準。ノジマのランでは相手ライン、相手のランではノジマライン）を
  取り、そのランが攻撃する側のゴールへの近さで3層（自陣側／中間／相手陣側、
  絶対値の三分位ではなく ay の符号側で -17／+17 を境界にする固定層）にする。
- 選手別はノジマの開始200件以上の選手だけを出す（率の読みは分母つき）。

出力: bundle-c-measurement-2026-12-18.json
"""
import collections, importlib.util, json, pathlib, statistics, sys
BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
spec2 = importlib.util.spec_from_file_location("trial", BASE / "c07-behind-line-runs-trial-2026-12-15.py")
T = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(T)
D = T.D
FDIR = BASE / "data/2029-30/fmlens"

down = json.loads((BASE / "c13-supply-downstream-2026-12-17.json").read_text(encoding="utf-8"))
cls = json.loads((BASE / "c13-cgroup-classify-2026-12-17.json").read_text(encoding="utf-8"))
runs07 = json.loads((BASE / "c07-v2-all-matches-2026-12-16.json").read_text(encoding="utf-8"))
cls_by_key = {}
for r in cls["rows"]:
    cls_by_key.setdefault((r["date"], r["side"]), []).append(r)
c_rows = [r for r in down["rows"] if r["group"] == "c_供給なし"]
by_date = collections.defaultdict(list)
for r in c_rows:
    by_date[r["date"]].append(r)
metas, paths = {}, {}
for p in sorted(FDIR.glob("replay-*.json")):
    dd = json.loads(p.read_text(encoding="utf-8")); metas[dd["meta"]["date"]] = dd["meta"]
for p in sorted(FDIR.glob("*.fmlens")):
    paths[p.name[:10]] = p

PASS = {7, 8, 10, 11}; CROSS = {12, 13, 15, 16}; SHOT = {1, 2, 3, 4, 5}
def ev_kind(t):
    return "パス" if t in PASS else "クロス" if t in CROSS else "シュート" if t in SHOT else "クリア(24)" if t == 24 else f"種別{t}"

out_c = []   # C-13/C-28 rows
out_29 = []  # C-29 rows
for date, rs in sorted(by_date.items()):
    meta = metas[date]
    ns = "home" if "Nojima" in meta["home"] or "ノジマ" in meta["home"] else "away"
    d = D.load(dict(path=paths[date], nojima=ns, date=date), {})
    frames, rows = d["frames"], d["rows"]
    # classify rows are in same order as c_rows per (date, side)? classify script iterated
    # by_key[date] order = down rows order filtered c; and appended per row in that order.
    cls_list = []
    for side in ("ノジマ", "相手"):
        cls_list += cls_by_key.get((date, side), [])
    # safer: rebuild key by (side, series_sec, shot_main, xg_main) matching is fragile;
    # classify script processed by_key[date] in down-rows order, so zip in that order:
    crs = [r for r in c_rows if r["date"] == date]
    cls_flat = [r for (dt, sd), lst in sorted(cls_by_key.items()) if dt == date for r in lst]
    # NOTE: order check is done by gate below (count only). Per-row cls is taken from
    # a queue per side to avoid cross-side mixing:
    queues = {sd: list(lst) for (dt, sd), lst in cls_by_key.items() if dt == date}
    for r in crs:
        side = r["side"]
        team = d["nojima"] if side == "ノジマ" else d["opp"]
        opp = d["opp"] if side == "ノジマ" else d["nojima"]
        origin = r["origin"]
        lo, hi = max(0, origin - 8), min(len(frames) - 1, origin + 8)
        pre = [frames[i]["_poss"] for i in range(max(0, origin - 8), origin)]
        post = [frames[i]["_poss"] for i in range(origin, min(len(frames), origin + 9))]
        def lab(seq):
            s = set(seq)
            if s == {opp}: return "opp"
            if s == {team}: return "own"
            if opp in s and team in s: return "mixed"
            return "none/mixed"
        pre_lab, post_lab = lab(pre), lab(post)
        changed = any(pre[i] == team and pre[i + 1] == opp for i in range(len(pre) - 1)) or \
                  (pre and pre[-1] == team and post and post[0] == opp)
        if pre_lab == "opp" and post_lab == "opp":
            phase = "A_相手保持継続"
        elif changed and post_lab == "opp":
            phase = "B_喪失直後"
        elif pre_lab.startswith("none") or post_lab.startswith("none"):
            phase = "C_保持なし混在"
        else:
            phase = "D_その他混在"
        clsr = queues[side].pop(0) if queues.get(side) else {}
        # first own/opp ball event after origin (within 10s = 40 frames of rows frame_idx)
        evs = [e for e in rows if origin < e["frame_idx"] <= origin + 160]
        first_own = next((e for e in evs if e["team"] == team), None)
        first_opp = next((e for e in evs if e["team"] == opp), None)
        out_c.append(dict(date=date, side=side, cls=clsr.get("cls"), phase=phase,
                          series_sec=r["series_sec"],
                          first_own_event=ev_kind(first_own["type"]) if first_own else None,
                          first_opp_event=ev_kind(first_opp["type"]) if first_opp else None))
    # ---- C-29: runs of this match ----
    runs = runs07["matches"][date]["runs"]
    for run in runs:
        fi = run["start"]
        if fi is None or fi >= len(frames):
            continue
        f = frames[fi]
        side = run["side"]
        atk = d["nojima"] if side == "ノジマ" else d["opp"]
        dfn = d["opp"] if side == "ノジマ" else d["nojima"]
        ays = []
        for p in f["players"]:
            if p[4] and p[2] == dfn:
                ays.append(d["to_nojima"](f["period"], p[3], p[5])[1])
        if len(ays) < 2:
            continue
        ays.sort()
        line_ay = ays[-2] if side == "ノジマ" else ays[1]
        out_29.append(dict(date=date, side=side, name=run["name"], achieved=bool(run["achieved"]),
                           start_rel=run["start_rel"], line_ay=round(line_ay, 2)))
    print(date, "c", len([r for r in out_c if r["date"] == date]), "runs", len([r for r in out_29 if r["date"] == date]), flush=True)

def rate(rs):
    return dict(n=len(rs), achieved=sum(r["achieved"] for r in rs),
                rate=round(100 * sum(r["achieved"] for r in rs) / len(rs), 1) if rs else None)

rel_band = lambda v: "1-2m" if v < 2 else "2-3m" if v < 3 else "3-5m" if v < 5 else "5-7m"
line_band = lambda ay, side: ("相手陣側" if ay > 17 else "自陣側" if ay < -17 else "中間") if side == "ノジマ" else \
                             ("相手陣側" if ay < -17 else "自陣側" if ay > 17 else "中間")
players = {}
noj_runs = [r for r in out_29 if r["side"] == "ノジマ"]
cnt = collections.Counter(r["name"] for r in noj_runs)
for name, n in cnt.most_common():
    if n < 200:
        continue
    rs = [r for r in noj_runs if r["name"] == name]
    players[name] = dict(
        overall=rate(rs),
        by_rel={b: rate([r for r in rs if rel_band(r["start_rel"]) == b]) for b in ("1-2m", "2-3m", "3-5m", "5-7m")},
        by_line={b: rate([r for r in rs if line_band(r["line_ay"], "ノジマ") == b]) for b in ("自陣側", "中間", "相手陣側")})

res = dict(
    gate=dict(c_rows=len(out_c), c29_runs=len(out_29)),
    c13_nojima=dict(
        c0_phase=dict(collections.Counter(r["phase"] for r in out_c if r["side"] == "ノジマ" and r["cls"] == "c0_保持なし")),
        c0_n=sum(1 for r in out_c if r["side"] == "ノジマ" and r["cls"] == "c0_保持なし"),
        c1_n=sum(1 for r in out_c if r["side"] == "ノジマ" and r["cls"] == "c1_即時喪失"),
        c1_series_sec_median=statistics.median([r["series_sec"] for r in out_c if r["side"] == "ノジマ" and r["cls"] == "c1_即時喪失"]) if any(r["side"] == "ノジマ" and r["cls"] == "c1_即時喪失" for r in out_c) else None,
        c1_first_opp_event=dict(collections.Counter(r["first_opp_event"] for r in out_c if r["side"] == "ノジマ" and r["cls"] == "c1_即時喪失")),
        c1_first_own_event=dict(collections.Counter(r["first_own_event"] for r in out_c if r["side"] == "ノジマ" and r["cls"] == "c1_即時喪失")),
        all_cls_phase={c: dict(collections.Counter(r["phase"] for r in out_c if r["side"] == "ノジマ" and r["cls"] == c))
                       for c in ("c0_保持なし", "c1_即時喪失", "c2_打ち切り", "c3_保持継続")}),
    c28=dict(
        nojima_c0_phase=dict(collections.Counter(r["phase"] for r in out_c if r["side"] == "ノジマ" and r["cls"] == "c0_保持なし")),
        opp_c0_phase=dict(collections.Counter(r["phase"] for r in out_c if r["side"] == "相手" and r["cls"] == "c0_保持なし")),
        opp_c0_n=sum(1 for r in out_c if r["side"] == "相手" and r["cls"] == "c0_保持なし")),
    c29=dict(players=players,
             all_nojima_by_rel={b: rate([r for r in noj_runs if rel_band(r["start_rel"]) == b]) for b in ("1-2m", "2-3m", "3-5m", "5-7m")},
             all_nojima_by_line={b: rate([r for r in noj_runs if line_band(r["line_ay"], "ノジマ") == b]) for b in ("自陣側", "中間", "相手陣側")}),
    rows_c=out_c)
(BASE / "bundle-c-measurement-2026-12-18.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: res[k] for k in ("gate", "c13_nojima", "c28")}, ensure_ascii=False, indent=1))
print(json.dumps(res["c29"], ensure_ascii=False, indent=1)[:3000])

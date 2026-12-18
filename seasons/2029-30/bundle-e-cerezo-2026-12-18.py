#!/usr/bin/env python3
"""束E（Q-431、2026-12-18夜）: セレッソ戦（2029-11-03）への追随測定。

千葉戦（2029-10-31）で測った定義をそのまま適用する（物差しは変えない）。

C-08: Viklundの走り込み。分母=Viklund出場中の味方オープンプレークロス
（本人が蹴った分は除く。コーナー／FKはflagsで除外）。蹴った時点で
エリア内にいた分と、外からエリア左（ノジマ基準 lx>0）へ入った分を分け、
窓（蹴ったフレーム〜完了フレーム＋2秒、保持局面の終わりで打ち切り）内の
本人のシュートを数える。定義は jef postmatch-verification.py viklund_runs と同一。
エリア判定は fmlens_metrics.in_box を使う。

C-09: スコア状態×時間帯の保持率。フレームの保持表示とスコア（ホーム/
アウェイのゴール数）から、15分帯×スコア状態（同点／リード／ビハインド、
ノジマ基準）のノジマ保持率を出す。

C-14: 相手の自陣サード受領の配分。対象はセレッソの GK／DF（DC・DL・DR・
WB）／DM（replay JSON の players の position で同定、先発・途中出場とも）。
受け手のあるパス／クロス完了のうち、受領位置（軌跡終点）がセレッソの
自陣サード（ノジマ基準 ay > halfL/3）にあるものを数え、CB／SB・WB／DM／
GK の配分と、各受領の最寄りノジマ選手距離の中央値を出す。

出力: bundle-e-cerezo-2026-12-18.json
"""
import collections, importlib.util, json, pathlib, statistics, sys
BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as M
_spec = importlib.util.spec_from_file_location("daytime", BASE / "daytime-t17-t19-f05-2026-12-11.py")
D = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(D)

DATE = "2029-11-03"
path = BASE / "data/2029-30/fmlens" / "2029-11-03-ノジマステラ神奈川相模原-vs-セレッソ大阪ヤンマーレディース-2-0.fmlens"
replay = json.loads((BASE / "data/2029-30/fmlens/replay-2029-11-03-cerezo.json").read_text(encoding="utf-8"))
players_meta = {p["id"]: p for p in replay["players"]}
d = D.load(dict(path=path, nojima="home", date=DATE), {})
frames, rows = d["frames"], d["rows"]
nojima, opp, halfL = d["nojima"], d["opp"], d["halfL"]
by_tick = d["by_tick"]

# ---------- C-09 ----------
bands = {}
for f in frames:
    minute = f["displayTick"] / 240
    band = "0-15分" if minute < 15 else "15-30分" if minute < 30 else "30-45分" if minute < 45 else \
           "45-60分" if minute < 60 else "60-75分" if minute < 75 else "75分以降"
    diff = f[nojima]["goals"] - f[opp]["goals"]
    state = "リード" if diff > 0 else "ビハインド" if diff < 0 else "同点"
    b = bands.setdefault((band, state), [0, 0])
    b[1] += 1
    if f["_poss"] == nojima:
        b[0] += 1
c09 = {f"{k[0]}|{k[1]}": dict(frames=v[1], nojima_possession_pct=round(100 * v[0] / v[1], 1))
       for k, v in sorted(bands.items()) if v[1] > 0}
band_only = {}
for (band, state), v in bands.items():
    b = band_only.setdefault(band, [0, 0]); b[0] += v[0]; b[1] += v[1]
c09_bands = {k: round(100 * v[0] / v[1], 1) for k, v in sorted(band_only.items())}

# ---------- C-08 ----------
vik = next(p for p in replay["players"] if p["team"] == nojima and "Viklund" in p["name"])
vpid = vik["id"]
segs, start = [], 0
for i in range(1, len(frames) + 1):
    if i == len(frames) or frames[i]["_poss"] != frames[start]["_poss"] or frames[i]["period"] != frames[start]["period"]:
        segs.append((start, i - 1)); start = i
def seg_end(i):
    for s, e in segs:
        if s <= i <= e:
            return e
    return i
def pos_of(frame, pid):
    for p in frame["players"]:
        if p[1] == pid and p[4]:
            return d["to_nojima"](frame["period"], p[3], p[5])
    return None
c08_rows = []
for e in rows:
    if e["team"] != nojima or e["type"] not in M.CROSS_TYPES:
        continue
    if e["flags"] & (M.CORNER_BIT | M.FK_BIT):
        continue
    if e["pid"] == vpid:
        continue
    k = e["frame_idx"]
    vp = pos_of(frames[k], vpid)
    if vp is None:
        continue
    comp_i = by_tick.get(e["comp"], k)
    endk = min(comp_i + 8, seg_end(k))
    entered = False
    for j in range(k, endk + 1):
        v = pos_of(frames[j], vpid)
        if v and M.in_box(v[0], v[1], halfL) and v[0] > 0:
            entered = True; break
    shots = [r for r in rows if k <= r["frame_idx"] <= endk and r["type"] in M.SHOT_TYPES]
    c08_rows.append(dict(minute=round(e["minute"], 1), crosser=e["pid"],
                         in_box_at_kick=bool(M.in_box(vp[0], vp[1], halfL)),
                         entered_box_left=entered,
                         shots_in_window=len(shots),
                         viklund_shot=any(r["pid"] == vpid for r in shots),
                         any_shot_xg=None))
c08 = dict(n=len(c08_rows),
           in_box_at_kick=sum(r["in_box_at_kick"] for r in c08_rows),
           entered_from_outside=sum(1 for r in c08_rows if not r["in_box_at_kick"] and r["entered_box_left"]),
           not_entered=sum(1 for r in c08_rows if not r["in_box_at_kick"] and not r["entered_box_left"]),
           viklund_shots=sum(1 for r in c08_rows if r["viklund_shot"]),
           rows=c08_rows)

# ---------- C-14 ----------
def group_of(p):
    pos = p["position"]
    if p["isGK"]:
        return "GK"
    if pos.startswith("DC"):
        return "CB"
    if pos in ("DL", "DR", "WBL", "WBR") or pos.startswith(("DL", "DR", "WB")):
        return "SB/WB"
    if pos.startswith("DM"):
        return "DM"
    return None
targets = {p["id"]: (p["name"], group_of(p)) for p in replay["players"]
           if p["team"] == opp and group_of(p)}
recs = []
for e in rows:
    if e["team"] != opp or e["type"] not in M.PASS_TYPES + M.CROSS_TYPES:
        continue
    if e["rid"] not in targets:
        continue
    if not (e["eay"] > halfL / 3):
        continue
    f = frames[e["frame_idx"]]
    # 最寄りノジマ選手（受領フレーム=完了フレーム）
    cf = frames[by_tick.get(e["comp"], e["frame_idx"])]
    rp = None
    for p in cf["players"]:
        if p[1] == e["rid"] and p[4]:
            rp = d["to_nojima"](cf["period"], p[3], p[5])
    nearest = None
    if rp:
        ds = []
        for p in cf["players"]:
            if p[4] and p[2] == nojima:
                lx, ay = d["to_nojima"](cf["period"], p[3], p[5])
                ds.append(((lx - rp[0]) ** 2 + (ay - rp[1]) ** 2) ** 0.5)
        nearest = round(min(ds), 2) if ds else None
    nm, gr = targets[e["rid"]]
    recs.append(dict(name=nm, group=gr, nearest_nojima_m=nearest))
by_name = {}
for nm in sorted({r["name"] for r in recs}):
    g = [r for r in recs if r["name"] == nm]
    by_name[nm] = dict(group=g[0]["group"], n=len(g),
                       nearest_med=round(statistics.median([r["nearest_nojima_m"] for r in g if r["nearest_nojima_m"] is not None]), 2) if any(r["nearest_nojima_m"] is not None for r in g) else None)
by_group = {gr: sum(1 for r in recs if r["group"] == gr) for gr in ("GK", "CB", "SB/WB", "DM")}
c14 = dict(total=len(recs), by_group=by_group, by_name=by_name,
           cb_share=round(100 * (by_group["CB"]) / len(recs), 1) if recs else None,
           dm_share=round(100 * (by_group["DM"]) / len(recs), 1) if recs else None)

res = dict(c08=c08, c09=dict(by_band_state=c09, by_band=c09_bands), c14=c14)
(BASE / "bundle-e-cerezo-2026-12-18.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=1)[:3000])

#!/usr/bin/env python3
"""束D（Q-430、2026-12-18夜）: C-30フレーム測定／C-31サード別層別／C-24材料。

定義は結果を見る前に固定する。ロストの検出・除外・座標は
c06-c23-c24-progress-measurement-2026-12-18.py と同一の機械を使い、
再検出ゲート（ノジマ880／相手891、同セル203件、前進速度中央値の再現）を
通過した行だけを材料にする。

C-30: ミドルサード×ハーフスペースのロスト203件について、奪った側の
- 前方人数: 奪取セグメント開始フレームで、奪った側FPのうちボールより
  攻撃方向へ0.5m以上前にいる人数
- 最初の受け手の身体の向き: 奪った側の最初のパス／クロス（スローイン除外）の
  受け手について、完了フレームの身体の向きを F-05 と同じ facing_deg で
  前向き（45度以内）／横向き（135度以内）／後ろ向きへ分類
で層別し、最初の前進速度（既存行の fwd_speed）を比べる。

C-31: 既存行1,771件をロスト位置のサード別（ロスト側の攻撃方向基準で
自陣／ミドル／ファイナル）に層別し、5秒時点の後方人数の絶対水準と
回復量の中央値を両軍で比べる（再集計のみ）。

出力: bundle-d-measurement-2026-12-18.json
"""
import collections, importlib.util, json, pathlib, statistics, sys
BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as M
_spec = importlib.util.spec_from_file_location("daytime", BASE / "daytime-t17-t19-f05-2026-12-11.py")
D = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(D)
F05 = D.F05
PHEN = json.loads((BASE / "night-phenomena-scan-2026-12-11.json").read_text(encoding="utf-8"))
MATCH_INFO = {m["date"]: m for m in PHEN["matches"]}
FDIR = BASE / "data/2029-30/fmlens"
PATHS = {p.name[:10]: p for p in sorted(FDIR.glob("*.fmlens")) if p.name[:10] in MATCH_INFO}
FPS = 4

def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 2) if xs else None

rows = []
for date in sorted(PATHS):
    info = MATCH_INFO[date]
    d = D.load(dict(path=PATHS[date], nojima=info["nojima"], date=date), {})
    frames, erows = d["frames"], d["rows"]
    nojima, opp, halfL = d["nojima"], d["opp"], d["halfL"]
    to_nojima = d["to_nojima"]
    ivs = []
    for t in ("home", "away"):
        ivs += M.setpiece_exclusion_intervals(frames, t, [r for r in erows if r["team"] == t],
                                              per_key="period", poss_key="_poss", idx_key="frame_idx")
    def in_excl(i):
        return any(a <= i <= b for a, b, *_ in ivs)
    segs, start = [], 0
    for i in range(1, len(frames) + 1):
        if i == len(frames) or frames[i]["_poss"] != frames[start]["_poss"] or frames[i]["period"] != frames[start]["period"]:
            segs.append((start, i - 1)); start = i
    by_tick = d["by_tick"]
    for si, (s, e) in enumerate(segs):
        loser_team = frames[s]["_poss"]
        if loser_team not in (nojima, opp) or si + 1 >= len(segs):
            continue
        ns, ne = segs[si + 1]
        gainer_team = frames[ns]["_poss"]
        if gainer_team not in (nojima, opp) or gainer_team == loser_team:
            continue
        if frames[ns]["period"] != frames[s]["period"]:
            continue
        if in_excl(e):
            continue
        loser = "nojima" if loser_team == nojima else "opp"
        gainer = "opp" if loser == "nojima" else "nojima"
        f = frames[e]
        ball = f["_ball"]
        gdir = 1 if gainer_team == nojima else -1
        # 前進速度（既存測定と同一式）
        regain = None
        for j in range(e + 1, min(e + 60, len(frames) - 1) + 1):
            if frames[j]["period"] != f["period"]:
                break
            if frames[j]["_poss"] == loser_team:
                regain = j - e; break
        fend = 8 if regain is None else min(8, regain)
        fend = min(fend, len(frames) - 1 - e)
        speed = None
        if fend > 0 and frames[e + fend]["period"] == f["period"]:
            speed = round((frames[e + fend]["_ball"][1] - ball[1]) * gdir / (fend / FPS), 2)
        # 奪った側の前方人数（奪取セグメント開始フレーム）
        gf = frames[ns]
        gk = M.frame_gk_slot(gainer_team)
        ahead = 0
        for p in gf["players"]:
            if not p[4] or not p[1] or p[2] != gainer_team or p[0] == gk:
                continue
            lx, ay = to_nojima(gf["period"], p[3], p[5])
            if (ay - gf["_ball"][1]) * gdir > 0.5:
                ahead += 1
        # 最初の受け手の身体の向き
        facing = None
        seg_evs = [r for r in erows if ns <= r["frame_idx"] <= ne and r["team"] == gainer_team
                   and r["type"] in M.PASS_TYPES + M.CROSS_TYPES and not (r["flags"] & M.THROW_BIT)]
        if seg_evs:
            ev = seg_evs[0]
            cf = frames[by_tick.get(ev["comp"], ev["frame_idx"])]
            rp = next((p for p in cf["players"] if p[1] == ev["rid"] and p[4]), None)
            if rp is not None:
                deg = F05.facing_deg(cf["period"], rp[6] if len(rp) > 6 else 361, gainer_team)
                facing = F05.facing_class(deg) if hasattr(F05, "facing_class") else (
                    "前向き" if deg is not None and deg <= 45 else "横向き" if deg is not None and deg <= 135 else "後ろ向き" if deg is not None else "不明")
        rows.append(dict(date=date, loser=loser, gainer=gainer,
                         ball_lx=round(ball[0], 2), ball_ay=round(ball[1], 2),
                         middle_third=abs(ball[1]) <= halfL / 3,
                         halfspace=9.16 < abs(ball[0]) <= 20.16,
                         fwd_speed=speed, ahead_n=ahead, first_receiver_facing=facing))
    print(date, len(rows), flush=True)

gate = dict(nojima_losses=sum(1 for r in rows if r["loser"] == "nojima"),
            opp_losses=sum(1 for r in rows if r["loser"] == "opp"))
gate["pass"] = gate["nojima_losses"] == 880 and gate["opp_losses"] == 891
cell = [r for r in rows if r["middle_third"] and r["halfspace"]]
gate["cell_n"] = dict(nojima=sum(1 for r in cell if r["loser"] == "nojima"),
                      opp=sum(1 for r in cell if r["loser"] == "opp"))
gate["cell_speed_median"] = dict(
    nojima_gain=med([r["fwd_speed"] for r in cell if r["gainer"] == "nojima"]),
    opp_gain=med([r["fwd_speed"] for r in cell if r["gainer"] == "opp"]))

def layer(rs, key):
    out = {}
    for k in sorted({str(r[key]) for r in rs}):
        g = [r for r in rs if str(r[key]) == k]
        out[k] = dict(n=len(g), speed_median=med([r["fwd_speed"] for r in g]))
    return out

c30 = {}
for gname in ("nojima", "opp"):
    g = [r for r in cell if r["gainer"] == gname]
    c30[gname] = dict(n=len(g), speed_median=med([r["fwd_speed"] for r in g]),
                      by_ahead=layer(g, "ahead_n"),
                      by_facing=layer(g, "first_receiver_facing"),
                      ahead_median=med([r["ahead_n"] for r in g]))

# C-31: 既存行のサード別層別
old = json.loads((BASE / "c06-c23-c24-progress-measurement-2026-12-18.json").read_text(encoding="utf-8"))
halfL_ref = 50.325  # 層の境界は各行の middle_third と対で、サードは ball_ay の符号側で切る
def third_of(r):
    atk = 1 if r["loser"] == "nojima" else -1
    v = r["ball_ay"] * atk
    return "ファイナルサード" if v > 17 else "自陣サード" if v < -17 else "ミドルサード"
c31 = {}
for loser in ("nojima", "opp"):
    c31[loser] = {}
    for th in ("自陣サード", "ミドルサード", "ファイナルサード"):
        g = [r for r in old["rows"] if r["loser"] == loser and third_of(r) == th]
        rec = [r for r in g if r["recovery5"] is not None]
        c31[loser][th] = dict(n=len(g), recovery5_n=len(rec),
                              recovery5_median=med([r["recovery5"] for r in rec]),
                              recovery5_diff_median=med([r["recovery5_diff"] for r in rec]),
                              censored=sum(1 for r in g if r["recovery_censored"]))

res = dict(gate=gate, c30=c30, c31=c31, cell_rows=cell)
(BASE / "bundle-d-measurement-2026-12-18.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=1)[:3500])

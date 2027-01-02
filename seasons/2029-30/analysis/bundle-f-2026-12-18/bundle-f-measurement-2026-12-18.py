#!/usr/bin/env python3
"""束F（Q-432、2026-12-18夜）: C-02フレーム測定／C-11分解。

C-02: ノジマGK配球（保持局面の最初かどうかを問わない全GKパス、種別7・8・
10・11、軌跡あり）について、蹴ったフレームで
- 相手最終ラインの高さ: 相手FPの ay（ノジマ基準）の大きい方から2人目の値
  （相手ゴールは +ay 側。値が大きいほどラインが高い）
- 左SB（Kitahara。出場していない試合はその試合の左SB先発）の位置:
  GKからの距離、lx（左に開いているか）、最寄り相手までの距離
を測り、斜め配球（距離30〜40m・横移動20m以上、C-02の操作化）と
それ以外の配球で比べる。定義は結果を見る前に固定する。

C-11: play-xvd-2026-12-15.json の dribbles 明細（閾値5m、ノジマ808・
相手667件）を選手別（ノジマのみ、名前は replay JSON の players）と
終点ゾーン別（サード×レーン）に分解する再集計。新規測定なし。

出力: bundle-f-measurement-2026-12-18.json
"""
import collections, importlib.util, json, pathlib, statistics, sys
BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as M
_spec = importlib.util.spec_from_file_location("daytime", BASE / "daytime-t17-t19-f05-2026-12-11.py")
D = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(D)
FDIR = BASE / "data/2029-30/fmlens"

def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 2) if xs else None

# ---------------- C-02 ----------------
metas = {}
for p in sorted(FDIR.glob("replay-*.json")):
    dd = json.loads(p.read_text(encoding="utf-8")); metas[dd["meta"]["date"]] = dd
paths = {p.name[:10]: p for p in sorted(FDIR.glob("*.fmlens"))}
dist_rows = []
for date in sorted(metas):
    meta = metas[date]["meta"]
    ns = "home" if "Nojima" in meta["home"] or "ノジマ" in meta["home"] else "away"
    d = D.load(dict(path=paths[date], nojima=ns, date=date), {})
    frames, rows = d["frames"], d["rows"]
    nojima, opp, halfL = d["nojima"], d["opp"], d["halfL"]
    plist = metas[date]["players"]
    gk_pid = next(p["id"] for p in plist if p["team"] == nojima and p["isGK"])
    # 左SB: Kitahara がいれば Kitahara、いなければ position が DL/WBL の先発スロット最小
    lb = next((p for p in plist if p["team"] == nojima and "Kitahara" in p["name"]), None)
    if lb is None:
        cands = [p for p in plist if p["team"] == nojima and p["position"] in ("DL", "WBL")]
        lb = cands[0] if cands else None
    for e in rows:
        if e["team"] != nojima or e["pid"] != gk_pid or e["type"] not in M.PASS_TYPES:
            continue
        dist = ((e["elx"] - e["lx"]) ** 2 + (e["eay"] - e["ay"]) ** 2) ** 0.5
        lat = abs(e["elx"] - e["lx"])
        f = frames[e["frame_idx"]]
        opp_ays = []
        lb_pos, gk_pos = None, None
        for p in f["players"]:
            if not p[4]:
                continue
            lx, ay = d["to_nojima"](f["period"], p[3], p[5])
            if p[2] == opp and p[0] != M.frame_gk_slot(opp):
                opp_ays.append(ay)
            if lb and p[1] == lb["id"]:
                lb_pos = (lx, ay)
            if p[1] == gk_pid:
                gk_pos = (lx, ay)
        opp_ays.sort(reverse=True)
        line_ay = opp_ays[1] if len(opp_ays) >= 2 else None
        lb_info = None
        if lb_pos and gk_pos:
            nearest = None
            ds = []
            for p in f["players"]:
                if p[4] and p[2] == opp:
                    lx, ay = d["to_nojima"](f["period"], p[3], p[5])
                    ds.append(((lx - lb_pos[0]) ** 2 + (ay - lb_pos[1]) ** 2) ** 0.5)
            nearest = round(min(ds), 2) if ds else None
            lb_info = dict(name=lb["name"], lx=round(lb_pos[0], 2), ay=round(lb_pos[1], 2),
                           dist_from_gk=round(((lb_pos[0] - gk_pos[0]) ** 2 + (lb_pos[1] - gk_pos[1]) ** 2) ** 0.5, 2),
                           nearest_opp_m=nearest)
        dist_rows.append(dict(date=date, dist=round(dist, 2), lat=round(lat, 2),
                              diagonal=bool(30 <= dist < 40 and lat >= 20),
                              line_ay=round(line_ay, 2) if line_ay is not None else None,
                              lb=lb_info,
                              receiver_is_lb=bool(lb and e["rid"] == lb["id"])))
    print(date, len(dist_rows), flush=True)

def agg(rs):
    return dict(n=len(rs),
                line_ay_median=med([r["line_ay"] for r in rs]),
                lb_dist_median=med([r["lb"]["dist_from_gk"] for r in rs if r["lb"]]),
                lb_lx_median=med([r["lb"]["lx"] for r in rs if r["lb"]]),
                lb_nearest_median=med([r["lb"]["nearest_opp_m"] for r in rs if r["lb"]]),
                to_lb=sum(1 for r in rs if r["receiver_is_lb"]))
diag = [r for r in dist_rows if r["diagonal"]]
c02 = dict(all=agg(dist_rows), diagonal=agg(diag), other=agg([r for r in dist_rows if not r["diagonal"]]),
           diagonal_by_match=dict(collections.Counter(r["date"] for r in diag)),
           rows=dist_rows)

# ---------------- C-11 ----------------
xvd = json.loads((BASE / "play-xvd-2026-12-15.json").read_text(encoding="utf-8"))
dr = xvd["results"]["閾値5m"]["dribbles"]
name_of = {}
for date, dd in metas.items():
    for p in dd["players"]:
        name_of[p["id"]] = p["name"]
def aggx(rs):
    return dict(n=len(rs), xvd_mean=round(sum(r["xvd"] for r in rs) / len(rs), 5) if rs else None,
                xvd_sum=round(sum(r["xvd"] for r in rs), 3),
                success_rate=round(sum(1 for r in rs if r["success"]) / len(rs), 3) if rs else None)
players = {}
for pid, g in collections.defaultdict(list, {}).items():
    pass
byg = collections.defaultdict(list)
for r in dr:
    if r["side"] == "ノジマ":
        byg[r["pid"]].append(r)
for pid, g in sorted(byg.items(), key=lambda kv: -len(kv[1])):
    if len(g) >= 30:
        players[name_of.get(pid, str(pid))] = aggx(g)
zones = {}
for r in dr:
    third = r["end_zone"].split("-")[0]
    zones.setdefault((r["side"], third), []).append(r)
zone_agg = {f"{k[0]}|{k[1]}": aggx(v) for k, v in sorted(zones.items())}
c11 = dict(players_nojima=players, by_end_third=zone_agg,
           overall={s: aggx([r for r in dr if r["side"] == s]) for s in ("ノジマ", "相手")})

res = dict(c02={k: v for k, v in c02.items() if k != "rows"}, c02_rows=c02["rows"], c11=c11)
(BASE / "bundle-f-measurement-2026-12-18.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: res[k] for k in ("c02", "c11")}, ensure_ascii=False, indent=1)[:3500])

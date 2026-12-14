#!/usr/bin/env python3
"""ゾーン価値グリッドの算定（2026-12-15、ユーザー決定の反映）。

定義は結果を見る前にここで固定した:
- ゾーン価値 = そのゾーンに到達した保持（局面）から生まれたシュートの
  xG合計 ÷ 到達回数。
  - 保持 = 保持表示 _poss の区間。オープンプレー限定: FORMAT §9の
    セットプレー除外区間（両チーム分合併）と重なる区間は除外する。
  - 到達 = その保持の中でボールが初めてそのゾーンに入ったこと。
    同一保持で同一ゾーンは初回到達のみ1回。
  - 「から生まれたシュート」 = 同じ保持の中で、初回到達フレーム以降に
    出た自チームのシュート（種別1〜5）。xGはシュート単位帰属
    （fmlens_metrics.assign_shot_xg、load() 済み）。
- ゾーン: 攻撃側基準の 5レーン × 3サード（レーン境界は辞書の固定値:
  中央 |lx|<=9.16、ハーフスペース <=20.16、ワイド それ以外。左右は符号）。
  ファイナルサードはペナルティエリア内／外で細分する（2026-12-15決定）。
  エリア内 = ay >= halfL-16.5 かつ |lx| <= 20.16（fmlens_metrics.in_box と
  同じ現行定義）。ポケット（ハーフスペースかつエリア内）はエリア内に含む。
  ワイドはエリアの横範囲の外なので、ファイナルサード・ワイドは
  エリア外のみ。ゾーンは全部で 5+5+8 = 18セル。
- 正本グリッド = 両チーム合算（ノジマ＋相手の到達データ）。内訳として
  ノジマ分のみ／相手分のみも同じ物差しで出す。
- 平滑化: 到達回数が少ないセルは、全体値（全セルの xG合計/到達回数）へ
  k=30 で縮める平滑化値を併記する。信頼度の既定（設計書 §4）:
  到達100以上 = そのまま／30以上100未満 = 平滑化あり／30未満 = 参考値
  （判定に使わない）。
- 座標は各チームの攻撃方向基準（相手はノジマ基準の両軸反転）。

出力: zone-value-grid-2026-12-15.json（セル明細+3表）。 .md は手書き。
再実行: python3 zone-value-grid-2026-12-15.py
"""
import collections, importlib.util, json, pathlib, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as M  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "daytime", BASE / "daytime-t17-t19-f05-2026-12-11.py")
D = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(D)

PHEN = json.loads((BASE / "night-phenomena-scan-2026-12-11.json").read_text(encoding="utf-8"))
MATCH_INFO = {m["date"]: m for m in PHEN["matches"]}
FDIR = BASE / "data/2029-30/fmlens"
PATHS = {p.name[:10]: p for p in sorted(FDIR.glob("*.fmlens"))}
K_SMOOTH = 30


def zone_of(lx, ay, halfL):
    third = ("ファイナルサード" if ay > halfL / 3 else
             "自陣サード" if ay < -halfL / 3 else "ミドルサード")
    a = abs(lx)
    lane = ("中央" if a <= 9.16 else
            ("左" if lx > 0 else "右") + "ハーフスペース" if a <= 20.16 else
            ("左" if lx > 0 else "右") + "ワイド")
    if third == "ファイナルサード":
        inb = ay >= halfL - 16.5 and a <= 20.16
        return f"ファイナルサード-{lane}-" + ("エリア内" if inb else "エリア外")
    return f"{third}-{lane}"


def main():
    id2name = {}
    # cell[side][zone] = [arrivals, shots, xg]
    cells = {s: collections.defaultdict(lambda: [0, 0, 0.0]) for s in ("ノジマ", "相手")}
    diag = collections.Counter()
    for date in sorted(PATHS):
        info = MATCH_INFO[date]
        d = D.load(dict(path=PATHS[date], nojima=info["nojima"], date=date), id2name)
        frames, rows = d["frames"], d["rows"]
        halfL = d["halfL"]
        ivs = []
        for t in ("home", "away"):
            ivs += M.setpiece_exclusion_intervals(
                frames, t, [r for r in rows if r["team"] == t],
                per_key="period", poss_key="_poss", idx_key="frame_idx")
        def overlaps_sp(a, b):
            return any(a <= hi and lo <= b for lo, hi, *_ in ivs)
        segs, start = [], 0
        for i in range(1, len(frames) + 1):
            if i == len(frames) or frames[i]["_poss"] != frames[start]["_poss"] \
                    or frames[i]["period"] != frames[start]["period"]:
                segs.append((start, i - 1)); start = i
        shots = {t: collections.defaultdict(float) for t in ("home", "away")}
        shotn = {t: collections.Counter() for t in ("home", "away")}
        for r in rows:
            if r["type"] in M.SHOT_TYPES:
                shots[r["team"]][r["frame_idx"]] += r.get("_xg") or 0.0
                shotn[r["team"]][r["frame_idx"]] += 1
        for (s, e) in segs:
            team = frames[s]["_poss"]
            if team not in ("home", "away"):
                continue
            diag["保持区間全件"] += 1
            if overlaps_sp(s, e):
                diag["セットプレー除外と重なる区間（除外）"] += 1
                continue
            side = "ノジマ" if team == d["nojima"] else "相手"
            flip = 1 if team == d["nojima"] else -1
            arrived = {}  # zone -> first frame idx
            for j in range(s, e + 1):
                bx, by = frames[j]["_ball"]
                z = zone_of(flip * bx, flip * by, halfL)
                if z not in arrived:
                    arrived[z] = j
            for z, aj in arrived.items():
                xg = sum(v for k, v in shots[team].items() if aj <= k <= e)
                n = sum(v for k, v in shotn[team].items() if aj <= k <= e)
                c = cells[side][z]
                c[0] += 1; c[1] += n; c[2] += xg
    def table(side_cells_list):
        tot_a = sum(c[0] for c in side_cells_list.values())
        tot_x = sum(c[2] for c in side_cells_list.values())
        gval = (tot_x / tot_a) if tot_a else 0.0
        out = {}
        for z in sorted(side_cells_list):
            a, n, x = side_cells_list[z]
            raw = (x / a) if a else None
            sm = ((x + K_SMOOTH * gval) / (a + K_SMOOTH)) if a else None
            conf = ("そのまま" if a >= 100 else "平滑化あり" if a >= 30 else "参考値（判定に使わない）")
            out[z] = dict(arrivals=a, shots=n, xg=round(x, 3),
                          value=round(raw, 4) if raw is not None else None,
                          value_smoothed=round(sm, 4) if sm is not None else None,
                          confidence=conf)
        return out, dict(total_arrivals=tot_a, total_xg=round(tot_x, 3),
                         global_value=round(gval, 4))
    combined = collections.defaultdict(lambda: [0, 0, 0.0])
    for s in ("ノジマ", "相手"):
        for z, c in cells[s].items():
            cc = combined[z]; cc[0] += c[0]; cc[1] += c[1]; cc[2] += c[2]
    res = {}
    for name, cc in (("両チーム合算（正本）", combined), ("ノジマ分のみ", cells["ノジマ"]), ("相手分のみ", cells["相手"])):
        t, meta = table(cc); res[name] = dict(meta=meta, cells=t)
    out = dict(definition="ゾーン価値 = そのゾーンに初回到達した保持（オープンプレー、同一保持で同一ゾーンは1回）の中で到達以降に出たシュートのxG合計 ÷ 到達回数。ファイナルサードはエリア内（ポケットを含む）／エリア外で細分。全18セル。正本は両チーム合算。",
               smoothing=f"全体値へ k={K_SMOOTH} で縮める平滑化値を併記",
               diag=dict(diag), tables=res)
    (BASE / "zone-value-grid-2026-12-15.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for name, t in res.items():
        print(f"== {name} {t['meta']}")
        for z, c in t["cells"].items():
            print(f"  {z}: 到達{c['arrivals']} シュート{c['shots']} xG{c['xg']} 値{c['value']} 平滑{c['value_smoothed']} {c['confidence']}")

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""プレー選択の期待値 xV の全10試合算定（2026-12-15、ユーザー指示）。

定義の正本: play-selection-xv-design-2026-12-15.md（FORMAT §9-25）。
  xV = 成功確率 × 到達ゾーンの価値（zone-value-grid-2026-12-15 の
  両チーム合算グリッドが正本。ファイナルサードはエリア内／外で細分）。
  被カウンターリスクは xV に入れない（ユーザー決定）。

版: xV v1.1（係数調整版、2026-12-15ユーザー指示）。
  xV には係数 XV_COEF を掛ける。係数は v1.0（係数なし）の全10試合の
  総xV 92.13137（1試合あたり平均 9.21314）から 3 ÷ 9.21314 で決めた
  固定値で、「1試合の全選手総xVが平均3になる」物差しにするための調整。
  試合ごとの総xVは3前後に分布する（各試合を個別に3へは丸めない）。
  係数は版ごとに固定し、試合が増えても v1.1 の係数は変えない。
  選び損ない等の差分値も同じ係数で換算され、順位・比率は v1.0 と
  変わらない（「最善が上にあった割合」の閾値も係数倍して読む）。

算定の固定（結果を見る前にここで決めた）:
- 判断時点 = オープンプレーのボールイベント（パス試行 種別7/8/10/11、
  クロス 12/13/15/16、シュート 1〜5）。再開フラグ（スローイン8・FK16・
  自陣FK32・コーナー64）のあるイベントと、セットプレー除外区間
  （FORMAT §9方式、両チーム合併）内のイベントは除く。
- 成功確率: 全10試合・両チームの試行実績から作る層別率。
  層 = 種別（パス／クロス）× 距離帯（ショート<15m／ミドル15〜30m／
  ロング>30m）× 終点プレッシャー帯（終点への最寄り相手距離 <3m／
  3〜6m／6m以上）。層の母数が30未満なら（種別×距離帯）の周辺率へ、
  それも30未満なら種別全体の率へ畳む。完了 = パス種別7／クロス種別12。
- 選択したプレーの xV:
  - 完了パス／クロス: 到達ゾーン = 完了+1フレームの受け手位置のゾーン。
    距離・プレッシャーは実測（出し手→受け手距離、受け手の最寄り相手）。
  - 未完了パス／クロス: 到達ゾーン = 軌跡終点のゾーン。プレッシャーは
    蹴ったフレームでの終点への最寄り相手距離。
  - シュート: xV = シュート位置ゾーンのグリッド値（設計書 §2の読み。
    シュート自体の xG は別列に併記し、混ぜない）。
- 空いていた最善の選択肢: 蹴ったフレームで、出し手以外の味方全員
  （GKは受け手候補から除く）へのパスを候補とし、候補ごとに
  距離・その選手の最寄り相手距離から同じ層別率で成功確率を付け、
  到達ゾーン = その選手のその時点のゾーン。シュート選択肢（ボール位置
  ゾーンのグリッド値）も候補に入れる。最善 = 候補の最大値。
  選び損ない = 最善の xV − 選択したプレーの xV。
- ドリブルは fmlens のイベントとして同定できないため、選択したプレーの
  種別には入っていない（留保として明記。候補側にも入れない）。

出力: play-xv-2026-12-15.json（層別率表・プレー明細・集計）。 .md は手書き。
再実行: python3 play-xv-2026-12-15.py
"""
import collections, importlib.util, json, math, pathlib, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as M  # noqa: E402
import fmlens_metadata as FMETA  # noqa: E402

def _load_mod(name, fn):
    spec = importlib.util.spec_from_file_location(name, BASE / fn)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

D = _load_mod("daytime", "daytime-t17-t19-f05-2026-12-11.py")
ZG = _load_mod("zg", "zone-value-grid-2026-12-15.py")
zone_of = ZG.zone_of

PHEN = json.loads((BASE / "night-phenomena-scan-2026-12-11.json").read_text(encoding="utf-8"))
MATCH_INFO = {m["date"]: m for m in PHEN["matches"]}
FDIR = BASE / "data/2029-30/fmlens"
PATHS = {p.name[:10]: p for p in sorted(FDIR.glob("*.fmlens"))}
GRID = json.loads((BASE / "zone-value-grid-2026-12-15.json").read_text(encoding="utf-8"))
GRID_VAL = {z: c["value"] for z, c in GRID["tables"]["両チーム合算（正本）"]["cells"].items()}
# xV v1.1 の係数（固定値）: v1.0総xV 92.13137 ÷ 10試合 = 平均9.21314、係数 = 3 ÷ 9.21314
XV_COEF = 0.325622
XV_VERSION = "xV v1.1（係数調整版）"
RESTART_BITS = M.THROW_BIT | M.FK_BIT | M.CORNER_BIT | 32


def dist_band(d):
    return "ショート" if d < 15 else "ミドル" if d <= 30 else "ロング"

def press_band(d):
    return "<3m" if d < 3 else "3-6m" if d <= 6 else "6m以上"

def load_match(date):
    info = MATCH_INFO[date]
    d = D.load(dict(path=PATHS[date], nojima=info["nojima"], date=date), {})
    meta = FMETA.latest_metadata(PATHS[date])
    names = {pl["playerId"]: pl.get("shirtName") or pl.get("displayName") for pl in meta["players"]}
    return d, info, names


def frame_players_team(frame, to_nojima, team, flip):
    """frame の選手を (pid, lx, ay)（team攻撃基準）で返す。"""
    out = []
    for p in frame["players"]:
        if not p[4] or not p[1]:
            continue
        lx, ay = to_nojima(frame["period"], p[3], p[5])
        out.append((p[1], p[2], flip * lx, flip * ay, p[0]))
    return out


def nearest_opp(players, team, x, y):
    ds = [math.hypot(px - x, py - y) for (pid, t, px, py, s) in players if t != team]
    return min(ds) if ds else 99.0


def main():
    # ---- 第1パス: 成功確率の層別率
    layers = collections.defaultdict(lambda: [0, 0])       # (kind, dist, press) -> [完了, 試行]
    layers_d = collections.defaultdict(lambda: [0, 0])     # (kind, dist)
    layers_k = collections.defaultdict(lambda: [0, 0])     # kind
    cache = {}
    for date in sorted(PATHS):
        d, info, names = load_match(date)
        cache[date] = (d, info, names)
        frames, rows = d["frames"], d["rows"]
        ivs = []
        for t in ("home", "away"):
            ivs += M.setpiece_exclusion_intervals(
                frames, t, [r for r in rows if r["team"] == t],
                per_key="period", poss_key="_poss", idx_key="frame_idx")
        def in_excl(i):
            return any(a <= i <= b for a, b, *_ in ivs)
        for r in rows:
            if r["type"] not in M.PASS_TYPES + M.CROSS_TYPES:
                continue
            if r["flags"] & RESTART_BITS or in_excl(r["frame_idx"]):
                continue
            team = r["team"]; flip = 1 if team == d["nojima"] else -1
            kind = "パス" if r["type"] in M.PASS_TYPES else "クロス"
            done = (r["type"] == 7) if kind == "パス" else (r["type"] == 12)
            sx, sy = flip * r["lx"], flip * r["ay"]
            ex, ey = flip * r["elx"], flip * r["eay"]
            dist = math.hypot(ex - sx, ey - sy)
            ci = d["by_tick"].get(r["comp"], r["frame_idx"])
            ci = min(ci + 1, len(frames) - 1)
            pls = frame_players_team(frames[ci], d["to_nojima"], team, flip)
            pr = nearest_opp(pls, team, ex, ey)
            for tab, key in ((layers, (kind, dist_band(dist), press_band(pr))),
                             (layers_d, (kind, dist_band(dist))), (layers_k, (kind,))):
                tab[key][1] += 1
                if done:
                    tab[key][0] += 1
    def rate(kind, db, pb):
        c = layers.get((kind, db, pb))
        if c and c[1] >= 30:
            return c[0] / c[1], f"層({kind}/{db}/{pb}) n={c[1]}"
        c = layers_d.get((kind, db))
        if c and c[1] >= 30:
            return c[0] / c[1], f"周辺({kind}/{db}) n={c[1]}"
        c = layers_k[(kind,)]
        return c[0] / c[1], f"全体({kind}) n={c[1]}"
    layer_table = {f"{k[0]}/{k[1]}/{k[2]}": dict(done=v[0], att=v[1], rate=round(v[0] / v[1], 4))
                   for k, v in sorted(layers.items())}

    # ---- 第2パス: 判断時点ごとの xV
    plays = []
    diag = collections.Counter()
    for date in sorted(PATHS):
        d, info, names = cache[date]
        frames, rows = d["frames"], d["rows"]
        nojima = d["nojima"]
        ivs = []
        for t in ("home", "away"):
            ivs += M.setpiece_exclusion_intervals(
                frames, t, [r for r in rows if r["team"] == t],
                per_key="period", poss_key="_poss", idx_key="frame_idx")
        def in_excl(i):
            return any(a <= i <= b for a, b, *_ in ivs)
        gk_slots = {t: M.frame_gk_slot(t) for t in ("home", "away")}
        for r in rows:
            if r["type"] not in M.PASS_TYPES + M.CROSS_TYPES + M.SHOT_TYPES:
                continue
            if r["flags"] & RESTART_BITS or in_excl(r["frame_idx"]):
                diag["除外（再開フラグ／セットプレー区間）"] += 1
                continue
            team = r["team"]; flip = 1 if team == nojima else -1
            side = "ノジマ" if team == nojima else "相手"
            halfL = d["halfL"]
            sx, sy = flip * r["lx"], flip * r["ay"]
            kf = frames[r["frame_idx"]]
            kpls = frame_players_team(kf, d["to_nojima"], team, flip)
            if r["type"] in M.SHOT_TYPES:
                kind = "シュート"
                z = zone_of(sx, sy, halfL)
                chosen = GRID_VAL.get(z, 0.0)
                chosen_zone = z
            else:
                kind = "パス" if r["type"] in M.PASS_TYPES else "クロス"
                done = (r["type"] == 7) if kind == "パス" else (r["type"] == 12)
                if done and r["rid"] not in (None, M.EVENT_NO_RECEIVER):
                    ci = min(d["by_tick"].get(r["comp"], r["frame_idx"]) + 1, len(frames) - 1)
                    cpls = frame_players_team(frames[ci], d["to_nojima"], team, flip)
                    rp = next(((px, py) for (pid, t, px, py, s) in cpls if pid == r["rid"]), None)
                    if rp is not None:
                        dist = math.hypot(rp[0] - sx, rp[1] - sy)
                        pr = nearest_opp(cpls, team, rp[0], rp[1])
                        chosen_zone = zone_of(rp[0], rp[1], halfL)
                    else:
                        dist = math.hypot(flip * r["elx"] - sx, flip * r["eay"] - sy)
                        pr = nearest_opp(kpls, team, flip * r["elx"], flip * r["eay"])
                        chosen_zone = zone_of(flip * r["elx"], flip * r["eay"], halfL)
                else:
                    ex, ey = flip * r["elx"], flip * r["eay"]
                    dist = math.hypot(ex - sx, ey - sy)
                    pr = nearest_opp(kpls, team, ex, ey)
                    chosen_zone = zone_of(ex, ey, halfL)
                p, _src = rate(kind, dist_band(dist), press_band(pr))
                chosen = p * GRID_VAL.get(chosen_zone, 0.0)
            # 候補（味方へのパス＋シュート）
            best = GRID_VAL.get(zone_of(sx, sy, halfL), 0.0)  # シュート選択肢
            best_kind = "シュート"
            for (pid, t, px, py, slot) in kpls:
                if t != team or pid == r["pid"] or slot == gk_slots[team]:
                    continue
                dist = math.hypot(px - sx, py - sy)
                pr = nearest_opp(kpls, team, px, py)
                p, _ = rate("パス", dist_band(dist), press_band(pr))
                v = p * GRID_VAL.get(zone_of(px, py, halfL), 0.0)
                if v > best:
                    best, best_kind = v, "パス"
            plays.append(dict(date=date, opponent=info["opponent"], side=side,
                              minute=round(r["minute"], 2), kind=kind,
                              player=names.get(r["pid"]), pid=r["pid"],
                              zone_from=zone_of(sx, sy, halfL), chosen_zone=chosen_zone,
                              chosen_xv=round(chosen, 5), best_xv=round(best, 5),
                              best_kind=best_kind, diff=round(best - chosen, 5),
                              shot_xg=(r.get("_xg") if kind == "シュート" else None)))
    # ---- xV v1.1: 係数を掛けて明細を換算する（順位・比率は変わらない）
    for r in plays:
        r["chosen_xv"] = round(r["chosen_xv"] * XV_COEF, 5)
        r["best_xv"] = round(r["best_xv"] * XV_COEF, 5)
        r["diff"] = round(r["best_xv"] - r["chosen_xv"], 5)
    def agg(rows):
        n = len(rows)
        return dict(n=n, xv_sum=round(sum(r["chosen_xv"] for r in rows), 3),
                    xv_mean=round(sum(r["chosen_xv"] for r in rows) / n, 5) if n else None,
                    diff_mean=round(sum(r["diff"] for r in rows) / n, 5) if n else None,
                    diff_pos_share=round(100 * sum(1 for r in rows if r["diff"] > 0.005 * XV_COEF) / n, 1) if n else None)
    out = dict(
        version=XV_VERSION,
        coefficient=XV_COEF,
        coefficient_basis="係数 = 3 ÷（1試合あたり平均総xV）。v1.0（係数なし）の総xV 92.13137（全10試合・両チーム全プレー11,108件）÷ 10試合 = 9.21314。3 ÷ 9.21314 = 0.325622（固定値）。試合ごとの総xVは3前後に分布する。",
        definition="xV = 係数0.325622 × 成功確率（種別×距離帯×終点プレッシャー帯の層別率、母数30未満は周辺率へ畳む）× 到達ゾーンの価値（両チーム合算グリッド zone-value-grid-2026-12-15）。係数は1試合の全選手総xVが平均3になるための調整（xV v1.1）。被カウンターリスクは含まない。ドリブルはイベント同定不能のため選択種別に含まない。",
        diag=dict(diag), layer_table=layer_table,
        overall={s: agg([r for r in plays if r["side"] == s]) for s in ("ノジマ", "相手")},
        by_kind={s: {k: agg([r for r in plays if r["side"] == s and r["kind"] == k])
                     for k in ("パス", "クロス", "シュート")} for s in ("ノジマ", "相手")},
        by_player_nojima={},
        plays=plays)
    pp = collections.defaultdict(list)
    for r in plays:
        if r["side"] == "ノジマ" and r["player"]:
            pp[r["player"]].append(r)
    out["by_player_nojima"] = {k: agg(v) for k, v in sorted(pp.items(), key=lambda kv: -sum(x["chosen_xv"] for x in kv[1]))}
    mm = collections.defaultdict(list)
    for r in plays:
        mm[r["date"]].append(r)
    out["by_match"] = {dt: dict(opponent=MATCH_INFO[dt]["opponent"], **agg(v))
                       for dt, v in sorted(mm.items())}
    (BASE / "play-xv-2026-12-15.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("diag", "overall", "by_kind")}, ensure_ascii=False, indent=1))
    print("players:", json.dumps(out["by_player_nojima"], ensure_ascii=False, indent=1)[:1500])

if __name__ == "__main__":
    main()

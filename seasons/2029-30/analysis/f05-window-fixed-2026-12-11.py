#!/usr/bin/env python3
"""F-05 明細追加+窓固定比較（2026-12-11、測定バックログ1番）。

定義の正本: unresolved-reports-2026-12-10/U-05.md §1（2026-12-11ユーザー確定）。
- 母数の切り方は変えない: 直前セグメントが相手保持の奪取局面、1本目=局面内
  最初のパス/クロス試行（スローイン除外）、方向は縦差±2m、向きは攻撃方向基準
  前向き45度以内/横向き45度超135度以下/後ろ向き135度超（進入専用境界を流用しない）。
  抽出は daytime-t17-t19-f05-2026-12-11.py の load と f05_angle_analysis.py の
  向き関数を再利用し、旧件数 854/713/141・後ろ181横102前430 の再現を assert する。
- 束: 確保=後ろ+横 対 前。主範囲 ay<=0（中央線手前、奪取フレームのボール位置、
  当該チーム基準 ay+=攻撃方向・lx+=左。FORMAT第9節18: 相手基準は両軸反転）。
  ay>0 は別掲、1本目なしは主分母外に併記、4区分は仮説I感度。
- 標準化層: 奪取位置帯3（ay<-42 / -42以上-17未満 / -17以上0以下）×向き3×
  奪い方代理2（直前10秒以内の最後のパス・クロス・シュートが相手パス
  （完了/未完了）=「相手のパスに起因」/ それ以外。旧 wide-to-central の代理分類）。
  両束のある層だけ、対象局面全体の層分布を重み（覆われた層内で正規化）。
  被覆80%未満なら結果を見ずに決めた順序で畳む（先に奪い方を落とす→向き2区分）。
- 指標: 主=奪取（保持表示の局面開始）から30秒以内・同一保持局面内のシュート率と
  xG/局面（シュート単位帰属、fmlens_metrics.assign_shot_xg）。15/60秒・局面全体併記。
  秒数は displayTick 差/4。局面の長さは保持表示と最初のボールイベントからの両方
  （FORMAT第9節12）。受け手の空きは最寄り相手距離の連続量（層に入れない）。
- セットプレー: 確定した母数・主指標（同一保持局面内）は変えず、FORMAT第9節4の
  除外区間方式（コーナー/FKで切り継続局面も除外）のフラグと、オープンプレー版
  （切断点より前のシュートのみ）を感度として同じ表に置く。混入の大きさを実数で示す。
- ベレーザ側はベレーザ2試合の相手側を同一定義・同じ行の形で抽出（両軸反転）。
- 不確実性: 標準化差は局面ブートストラップ2000回（seed固定、層の集合は固定）。
  試合内相関は未調整の留保つき。卒業判定は3試合追加後の主表と合わせる条件のまま。
出力: f05-window-fixed-2026-12-11.json（局面明細つき）/ .png
"""
import bisect, collections, copy, importlib.util, json, math, pathlib, random, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as M  # noqa: E402

def _load_mod(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

D = _load_mod("daytime_f05", BASE / "daytime-t17-t19-f05-2026-12-11.py")  # load(), F05, B
B, F05 = D.B, D.F05
WINDOWS = [15, 30, 60, None]  # None=局面全体

def wkey(w): return "局面全体" if w is None else f"{w}秒"
def pct(n, d): return round(100 * n / d, 1) if d else None
def med(xs): return round(statistics.median(xs), 2) if xs else None

def extract(d, team, label):
    frames, rows = d["frames"], d["rows"]
    opp = "away" if team == "home" else "home"
    flip = 1 if team == d["nojima"] else -1  # rows/_ball はノジマ基準。相手基準は両軸反転
    halfL, by_tick = d["halfL"], d["by_tick"]
    def to_team(period, x, y):
        lx, ay = d["to_nojima"](period, x, y); return flip * lx, flip * ay
    segs, start = [], 0
    for i in range(1, len(frames) + 1):
        if i == len(frames) or frames[i]["_poss"] != frames[start]["_poss"] \
                or frames[i]["period"] != frames[start]["period"]:
            segs.append((start, i - 1)); start = i
    idx = [r["frame_idx"] for r in rows]
    intervals = M.setpiece_exclusion_intervals(
        frames, team, [r for r in rows if r["team"] == team],
        per_key="period", poss_key="_poss", idx_key="frame_idx")
    out = []
    for si, (s, e) in enumerate(segs):
        if frames[s]["_poss"] != team:
            continue
        prev = frames[segs[si - 1][0]]["_poss"] if si > 0 and \
            frames[segs[si - 1][0]]["period"] == frames[s]["period"] else None
        if prev != opp:
            continue
        f0 = frames[s]; t0 = f0["displayTick"]
        seg = rows[bisect.bisect_left(idx, s):bisect.bisect_right(idx, e)]
        shots = [r for r in seg if r["team"] == team and r["type"] in M.SHOT_TYPES]
        dist = [r for r in seg if r["team"] == team
                and r["type"] in M.PASS_TYPES + M.CROSS_TYPES and not (r["flags"] & M.THROW_BIT)]
        first = dist[0] if dist else None
        bx, by = flip * f0["_ball"][0], flip * f0["_ball"][1]
        winner = next((p for p in f0["players"] if p[0] == f0["holderSlot"] and p[4]), None)
        holder_ok = bool(winner is not None and winner[2] == team)
        if not holder_ok:
            cand = [(math.hypot(to_team(f0["period"], p[3], p[5])[0] - bx,
                                to_team(f0["period"], p[3], p[5])[1] - by), p)
                    for p in f0["players"] if p[4] and p[2] == team]
            winner = min(cand)[1] if cand else None
        w_deg = F05.facing_deg(f0["period"], winner[6] if winner and len(winner) > 6 else 361,
                               team) if winner else None
        # 奪い方の代理（旧定義そのまま）
        lo = bisect.bisect_left(idx, s - 400)
        prev_evs = [r for r in rows[lo:bisect.bisect_left(idx, s)]
                    if t0 - frames[r["frame_idx"]]["displayTick"] <= 40
                    and r["period"] == f0["period"]
                    and r["type"] in M.PASS_TYPES + M.CROSS_TYPES + M.SHOT_TYPES]
        last = prev_evs[-1] if prev_evs else None
        if last is None: method = "直前10秒にパス・クロス・シュートなし"
        elif last["team"] == opp and last["type"] in (8, 10, 11): method = "相手パス未完了の直後"
        elif last["team"] == opp and last["type"] == 7: method = "相手パス完了の直後（保持者から奪取等）"
        elif last["team"] == opp and last["type"] in M.CROSS_TYPES: method = "相手クロスの直後"
        elif last["team"] == opp and last["type"] in M.SHOT_TYPES: method = "相手シュートの直後"
        else: method = "自チームのパス・クロス・シュートの直後（こぼれ回収等）"
        r_deg, r_dist = None, None
        if first is not None:
            cf = frames[by_tick.get(first["comp"], first["frame_idx"])]
            rp = next((p for p in cf["players"] if p[1] == first["rid"] and p[4]), None)
            if rp is not None:
                r_deg = F05.facing_deg(cf["period"], rp[6] if len(rp) > 6 else 361, team)
                rx, ry = to_team(cf["period"], rp[3], rp[5])
                ds = [math.hypot(to_team(cf["period"], p[3], p[5])[0] - rx,
                                 to_team(cf["period"], p[3], p[5])[1] - ry)
                      for p in cf["players"] if p[4] and p[2] == opp]
                r_dist = round(min(ds), 2) if ds else None
        g = flip * (first["eay"] - first["ay"]) if first else None
        direction = None if g is None else "後ろ" if g < -2 else "前" if g > 2 else "横"
        split = M.apply_setpiece_split(s, e, intervals)
        open_b = split["open_b"]
        ball_evs = [r for r in seg if r["type"] in M.BALL_TYPES]
        dur = (frames[e]["displayTick"] - t0) / 4
        wait = (frames[ball_evs[0]["frame_idx"]]["displayTick"] - t0) / 4 if ball_evs else None
        minute = t0 / 240
        out.append(dict(
            team=label, date=d["match"]["date"], opponent=d["match"]["opponent"],
            beleza_match=d["match"]["date"] in M.BELEZA_DATES, period=f0["period"],
            minute=round(minute, 1),
            time_band="0-30分" if minute < 30 else "30-60分" if minute < 60 else
                      "60-75分" if minute < 75 else "75分以降",
            score_diff=f0[team]["goals"] - f0[opp]["goals"],
            regain_lx=round(bx, 2), regain_ay=round(by, 2),
            ay_band=("ay<-42" if by < -42 else "-42以上-17未満" if by < -17 else
                     "-17以上0以下" if by <= 0 else "ay>0"),
            winner_facing_deg=w_deg, winner_facing=F05.facing_class(w_deg),
            winner_from_holder=holder_ok,
            method=method,
            method_proxy2="相手のパスに起因" if method.startswith("相手パス") else "それ以外",
            first_dir=direction,
            bundle=None if direction is None else "前" if direction == "前" else "確保（後ろ・横）",
            first_is_cross=bool(first and first["type"] in M.CROSS_TYPES),
            first_kick_lane=M.lane_of(flip * first["lx"]) if first else None,
            first_gain_m=round(g, 2) if g is not None else None,
            first_flags=first["flags"] if first else None,
            first_setpiece=bool(first and first["flags"] & (M.CORNER_BIT | M.FK_BIT)),
            sec_to_first=round((frames[first["frame_idx"]]["displayTick"] - t0) / 4, 2) if first else None,
            receiver_nearest_opp_m=r_dist, receiver_facing_deg=r_deg,
            safety_receiver=bool(r_dist is not None and r_dist >= 3 and r_deg is not None and r_deg <= 90),
            dur_poss_s=round(dur, 2), wait_to_first_ball_s=None if wait is None else round(wait, 2),
            dur_from_first_ball_s=None if wait is None else round(dur - wait, 2),
            setpiece_cut=split["cut_type"], setpiece_kind=split["kind"],
            reached_ft=any(flip * fr["_ball"][1] > halfL / 3 for fr in frames[s:e + 1]),
            shots=[dict(sec=round((frames[r["frame_idx"]]["displayTick"] - t0) / 4, 2),
                        xg=round(r.get("_xg") or 0, 4), type=r["type"], flags=r["flags"],
                        open_play=bool(r["frame_idx"] <= open_b)) for r in shots]))
    return out

def seg_metric(r, w, open_only=False):
    sh = [x for x in r["shots"] if (w is None or x["sec"] <= w) and (x["open_play"] or not open_only)]
    return (1.0 if sh else 0.0), sum(x["xg"] for x in sh), len(sh)

def raw(rows, w, open_only=False):
    n = len(rows)
    ms = [seg_metric(r, w, open_only) for r in rows]
    return dict(n=n, shot_segments=int(sum(a for a, _, _ in ms)),
                shot_pct=pct(sum(a for a, _, _ in ms), n),
                shots_n=sum(c for _, _, c in ms),
                xg_sum=round(sum(b for _, b, _ in ms), 3),
                xg_per_segment=round(sum(b for _, b, _ in ms) / n, 4) if n else None)

def layer_key(r, mode):
    if mode == "位置3×向き3×奪い方2": return (r["ay_band"], r["winner_facing"], r["method_proxy2"])
    if mode == "位置3×向き3": return (r["ay_band"], r["winner_facing"])
    return (r["ay_band"], "前向き" if r["winner_facing"] == "前向き" else "それ以外")

def standardized(rows, w, mode=None, open_only=False, fixed_layers=None):
    """事前固定の畳み方。mode/fixed_layers 指定時はブートストラップ用に層を固定。"""
    modes = [mode] if mode else ["位置3×向き3×奪い方2", "位置3×向き3", "位置3×向き2"]
    for md in modes:
        layers = collections.defaultdict(list)
        for r in rows: layers[layer_key(r, md)].append(r)
        covered = fixed_layers if fixed_layers is not None else \
            [k for k, v in layers.items() if {r["bundle"] for r in v} == {"確保（後ろ・横）", "前"}]
        cov_n = sum(len(layers.get(k, [])) for k in covered)
        if mode is None and md != modes[-1] and cov_n < 0.8 * len(rows):
            continue
        res = dict(mode=md, target_n=len(rows), covered_n=cov_n,
                   coverage_pct=pct(cov_n, len(rows)), layers_total=len(layers),
                   layers_covered=len(covered), _covered=covered)
        for bun in ("確保（後ろ・横）", "前"):
            sp = xg = 0.0
            for k in covered:
                v = layers.get(k, []); sub = [r for r in v if r["bundle"] == bun]
                if not v or not sub: continue
                wt = len(v) / cov_n
                ms = [seg_metric(r, w, open_only) for r in sub]
                sp += wt * sum(a for a, _, _ in ms) / len(sub)
                xg += wt * sum(b for _, b, _ in ms) / len(sub)
            res[bun] = dict(shot_pct=round(100 * sp, 1), xg_per_segment=round(xg, 4),
                            n=sum(r["bundle"] == bun for k in covered for r in layers.get(k, [])))
        res["diff_確保−前"] = dict(
            shot_pct_pt=round(res["確保（後ろ・横）"]["shot_pct"] - res["前"]["shot_pct"], 1),
            xg_per_segment=round(res["確保（後ろ・横）"]["xg_per_segment"] - res["前"]["xg_per_segment"], 4))
        return res

def bootstrap_diff(rows, base, w=30, n_boot=2000):
    rng = random.Random(20261211); diffs = []
    for _ in range(n_boot):
        sample = [rng.choice(rows) for _ in rows]
        r = standardized(sample, w, mode=base["mode"], fixed_layers=base["_covered"])
        diffs.append((r["diff_確保−前"]["shot_pct_pt"], r["diff_確保−前"]["xg_per_segment"]))
    def ci(i):
        xs = sorted(x[i] for x in diffs); return [xs[int(.025 * n_boot)], xs[int(.975 * n_boot) - 1]]
    return dict(n_boot=n_boot, shot_pct_pt_95ci=ci(0), xg_per_segment_95ci=ci(1),
                note="局面ブートストラップ（層固定・seed 20261211）。試合内相関未調整")

def bundle_table(rows, open_only=False):
    return {wkey(w): {b: raw([r for r in rows if r["bundle"] == b], w, open_only)
                      for b in ("確保（後ろ・横）", "前")} for w in WINDOWS}

def analyze(rows, label, boot=False):
    with_first = [r for r in rows if r["first_dir"]]
    main = [r for r in with_first if r["regain_ay"] <= 0 and r["winner_facing"] != "不明"]
    std = {wkey(w): standardized(main, w) for w in WINDOWS}
    mode, covered = std["30秒"]["mode"], std["30秒"]["_covered"]
    # 窓ごとに畳み方が変わらないよう主窓の層で全窓を揃える（被覆は窓に依らないので通常同一）
    std = {wkey(w): standardized(main, w, mode=mode, fixed_layers=covered) for w in WINDOWS}
    std_open = {wkey(w): standardized(main, w, mode=mode, fixed_layers=covered, open_only=True)
                for w in (30, None)}
    layers = collections.defaultdict(list)
    for r in main: layers[layer_key(r, mode)].append(r)
    layer_rows = [dict(layer=list(k), n=len(v),
                       **{b: raw([r for r in v if r["bundle"] == b], 30) for b in ("確保（後ろ・横）", "前")})
                  for k, v in sorted(layers.items(), key=lambda kv: str(kv[0]))]
    # 定義点検の感度（事後・主値を置き換えない）: 窓の起点を最初のボールイベントへ
    shifted = []
    for r in main:
        q = copy.deepcopy(r); w0 = r["wait_to_first_ball_s"] or 0
        for x in q["shots"]: x["sec"] = round(x["sec"] - w0, 2)
        shifted.append(q)
    std_fb = standardized(shifted, 30, mode=mode, fixed_layers=covered)
    for s in list(std.values()) + list(std_open.values()) + [std_fb]: s.pop("_covered", None)
    out = dict(
        label=label, regains=len(rows), with_first=len(with_first),
        no_first=len(rows) - len(with_first),
        by_dir=dict(collections.Counter(r["first_dir"] for r in with_first)),
        facing_unknown_with_first=sum(r["winner_facing"] == "不明" for r in with_first),
        main_ay_le_0=dict(n=len(main),
                          bundles=dict(collections.Counter(r["bundle"] for r in main)),
                          raw=bundle_table(main), standardized=std,
                          standardized_open_play_sensitivity=std_open,
                          layers_30s=layer_rows,
                          sensitivity_30s_from_first_ball=dict(
                              raw={b: raw([r for r in shifted if r["bundle"] == b], 30)
                                   for b in ("確保（後ろ・横）", "前")},
                              standardized=std_fb,
                              note="事後の定義点検感度。主指標（保持表示開始から30秒、既存15秒窓と同起点）は置き換えない"),
                          dir_inner_30s={d: raw([r for r in main if r["first_dir"] == d], 30)
                                         for d in ("後ろ", "横", "前")},
                          duration={b: dict(
                              n=len([r for r in main if r["bundle"] == b]),
                              poss_median_s=med([r["dur_poss_s"] for r in main if r["bundle"] == b]),
                              from_first_ball_median_s=med([r["dur_from_first_ball_s"] for r in main
                                                            if r["bundle"] == b and r["dur_from_first_ball_s"] is not None]),
                              sec_to_first_median=med([r["sec_to_first"] for r in main if r["bundle"] == b]))
                              for b in ("確保（後ろ・横）", "前")},
                          receiver_space={b: dict(
                              n_with_receiver=len([r for r in main if r["bundle"] == b and r["receiver_nearest_opp_m"] is not None]),
                              median_m=med([r["receiver_nearest_opp_m"] for r in main
                                            if r["bundle"] == b and r["receiver_nearest_opp_m"] is not None]),
                              lt3m_30s=raw([r for r in main if r["bundle"] == b and r["receiver_nearest_opp_m"] is not None
                                            and r["receiver_nearest_opp_m"] < 3], 30),
                              ge3m_30s=raw([r for r in main if r["bundle"] == b and r["receiver_nearest_opp_m"] is not None
                                            and r["receiver_nearest_opp_m"] >= 3], 30))
                              for b in ("確保（後ろ・横）", "前")}),
        ay_gt_0=dict(n=len([r for r in with_first if r["regain_ay"] > 0]),
                     raw=bundle_table([r for r in with_first if r["regain_ay"] > 0])),
        four_groups_all_ay_30s={d: raw([r for r in rows if (r["first_dir"] or "なし") == d], 30)
                                for d in ("後ろ", "横", "前", "なし")},
        four_groups_all_ay_full={d: raw([r for r in rows if (r["first_dir"] or "なし") == d], None)
                                 for d in ("後ろ", "横", "前", "なし")},
        setpiece_audit=dict(
            segments_cut=sum(r["setpiece_cut"] is not None for r in rows),
            cut_types=dict(collections.Counter(r["setpiece_cut"] for r in rows if r["setpiece_cut"])),
            first_is_setpiece=sum(r["first_setpiece"] for r in with_first),
            shots_total=sum(len(r["shots"]) for r in rows),
            shots_after_setpiece_cut=sum(not x["open_play"] for r in rows for x in r["shots"]),
            xg_after_setpiece_cut=round(sum(x["xg"] for r in rows for x in r["shots"] if not x["open_play"]), 3),
            main_shots_30s_after_cut=sum(1 for r in main for x in r["shots"] if x["sec"] <= 30 and not x["open_play"])),
        holder_fallback=sum(not r["winner_from_holder"] for r in rows),
        definition_audit=dict(
            main_holder_fallback=sum(not r["winner_from_holder"] for r in main),
            main_n=len(main),
            main_wait_median_s=med([r["wait_to_first_ball_s"] for r in main if r["wait_to_first_ball_s"] is not None]),
            main_wait_gt10s=sum((r["wait_to_first_ball_s"] or 0) > 10 for r in main),
            main_sec_to_first_gt10s=sum((r["sec_to_first"] or 0) > 10 for r in main),
            main_first_setpiece=sum(r["first_setpiece"] for r in main),
            main_first_cross=sum(r["first_is_cross"] for r in main),
            alive={b: dict(n=len([r for r in main if r["bundle"] == b]),
                           ge30s=sum(r["dur_poss_s"] >= 30 for r in main if r["bundle"] == b),
                           ge60s=sum(r["dur_poss_s"] >= 60 for r in main if r["bundle"] == b),
                           shot_segments_after60s=sum(any(x["sec"] > 60 for x in r["shots"])
                                                      for r in main if r["bundle"] == b),
                           xg_after60s=round(sum(x["xg"] for r in main if r["bundle"] == b
                                                 for x in r["shots"] if x["sec"] > 60), 3))
                   for b in ("確保（後ろ・横）", "前")},
            note="窓の起点は既存15秒窓と同じ保持表示の局面開始。待ち時間が長い局面では実プレー時間より窓が短く出る"))
    if boot:
        base = standardized(main, 30)
        out["main_ay_le_0"]["bootstrap_30s_diff"] = bootstrap_diff(main, base)
    return out

def main():
    nojima, beleza = [], []
    for m in sorted(B.collect_matches(), key=lambda m: m["date"]):
        d = D.load(m, {})  # ORIENTを当該試合へ
        nojima += extract(d, d["nojima"], "ノジマ")
        if m["date"] in M.BELEZA_DATES:
            beleza += extract(d, d["opp"], "ベレーザ")
        print(m["date"], m["opponent"], len(nojima), len(beleza), flush=True)
    BASELINE_DATES = {"2029-08-26","2029-09-01","2029-09-16","2029-09-22","2029-09-26","2029-10-07","2029-10-13","2029-10-20","2029-10-24"}  # Q-147当日分: 門は既存9試合分の部分集合で再現（Q-132と同形）
    noj_b = [r for r in nojima if r["date"] in BASELINE_DATES]
    wf = [r for r in noj_b if r["first_dir"]]
    check = dict(regains=len(noj_b), with_first=len(wf), no_first=len(noj_b) - len(wf),
                 by_dir=dict(collections.Counter(r["first_dir"] for r in wf)))
    assert check == dict(regains=854, with_first=713, no_first=141,
                         by_dir={"後ろ": 181, "横": 102, "前": 430}) or \
        (check["regains"], check["with_first"], check["no_first"]) == (854, 713, 141) and \
        check["by_dir"] == {"後ろ": 181, "横": 102, "前": 430}, check
    out = dict(
        definition_version="U-05.md §1 2026-12-11ユーザー確定の束条件。本スクリプト冒頭docstringが実装定義",
        reproduction_check=check,
        nojima=analyze(nojima, "ノジマ9試合", boot=True),
        nojima_excl_beleza_main_raw_30s=None,
        beleza=analyze(beleza, "ベレーザ2試合（相手側、同一定義）"),
        segments=nojima + beleza)
    sub = [r for r in nojima if r["first_dir"] and r["regain_ay"] <= 0 and not r["beleza_match"]]
    out["nojima_excl_beleza_main_raw_30s"] = dict(
        n=len(sub), **{b: raw([r for r in sub if r["bundle"] == b], 30) for b in ("確保（後ろ・横）", "前")})
    (BASE / "f05-window-fixed-2026-12-11.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    make_fig(out)
    print(json.dumps({k: out[k] for k in ("reproduction_check", "nojima", "nojima_excl_beleza_main_raw_30s", "beleza")},
                     ensure_ascii=False, indent=1))

def make_fig(o):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = ["Noto Sans CJK JP", "DejaVu Sans"]
    std = o["nojima"]["main_ay_le_0"]["standardized"]
    labels = ["15秒", "30秒（主）", "60秒", "局面全体"]
    keys = ["15秒", "30秒", "60秒", "局面全体"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    for ax, metric, title, fmt in ((axes[0], "shot_pct", "シュート率（%）", "{:.1f}"),
                                   (axes[1], "xg_per_segment", "xG／局面", "{:.3f}")):
        x = range(len(keys)); w = .38
        for j, (b, c) in enumerate((("確保（後ろ・横）", "#2e6f8e"), ("前", "#c0504d"))):
            vs = [std[k][b][metric] for k in keys]
            ax.bar([i + (j - .5) * w for i in x], vs, width=w, label=b, color=c)
            for i, v in enumerate(vs):
                ax.text(i + (j - .5) * w, v, fmt.format(v), ha="center", va="bottom", fontsize=9)
        ax.set_xticks(list(x)); ax.set_xticklabels(labels)
        ax.set_title(title, fontsize=11, loc="left"); ax.margins(y=.18)
        ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", alpha=.15)
    axes[0].legend(frameon=False, fontsize=9)
    m = o["nojima"]["main_ay_le_0"]
    fig.suptitle(f"F-05 窓固定・標準化（ノジマ、ay≤0 {m['n']}局面、{std['30秒']['mode']}、"
                 f"被覆{std['30秒']['covered_n']}/{m['n']}局面）", fontsize=12, x=.02, ha="left")
    fig.tight_layout(rect=(0, 0, 1, .92))
    fig.savefig(BASE / "f05-window-fixed-2026-12-11.png", dpi=170)

if __name__ == "__main__":
    main()

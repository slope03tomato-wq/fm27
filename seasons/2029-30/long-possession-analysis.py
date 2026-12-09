#!/usr/bin/env python3
"""45秒超の保持（既存ラベル「煮込み型保持」）の因果方向の切り分け（2026-12-09）。

問い: 長い保持が相手の守備ラインを下げてシュートに至るのか、
それとも、もともと打てる／長く続けられる局面が45秒を超えただけか
（逆因果・生存バイアス）。

集計前に固定した定義:
  母数: 保持局面1回。取得済み .fmlens 9試合（2029-08-26〜2029-10-24）の
    ノジマ保持。既存数値（8試合・45秒超141局面・シュート率24.1%）との
    接続のため、浦和戦を除く8試合の再現値も併記する。
  保持局面: possession が同一チームで続く区間。possession=None（ボールが
    どちらにも属さない時間）が2秒（displayTick 8）以内なら継続とし、
    2秒を超えたら局面を切る。前後半の境界でも切る。
    感度: Noneを無制限に継続扱いする定義（クロス台帳の定義）でも集計する。
  継続時間: 局面開始から終了までの displayTick 差 / 4（秒）。
  シュート: 局面内に発生したシュートイベント（種別1〜5）。局面の
    シュート率は「シュートが1本以上あった局面の割合」。
  ゾーン: 5レーン（中央は中央線から9.16m以内＝ペナルティエリア幅40.32mの
    半分20.16mを基準に、ハーフスペースは20.16m以内、ワイドは20.16m超）
    ×3サード（縦を3等分）。座標はノジマ攻撃方向基準（ay+ = 相手ゴール方向、
    中央線0、ゴールライン±halfL）。
  相手守備ラインの高さ（line_h）: 相手GKを除くフィールドプレーヤーのうち
    自陣ゴールに最も近い4人目の縦位置から、相手ゴールラインまでの距離(m)。
    小さいほどラインが下がっている（ゴールに近い）。
  事前条件（局面開始時点）: ボール位置（サード・レーン）、相手ライン高さ、
    ボール保持者への最寄り相手距離、スコア差、相手、時間帯。
    これらは保持の長さより前に決まっているため、層別に使える。
  到達の有無（局面中にボールがファイナルサードへ入ったか）は保持の途中で
    決まる量（処置後の量）であり、因果の層別には使わず、記述としてのみ出す。
  ランドマーク分析: 局面開始から t 秒時点で継続中の局面だけを母数に、
    その時点のボール位置のサードで分け、次の15秒以内のシュート有無を見る。
    「長く続いた局面ほど打てる」という累積の見かけ（生存バイアス）を、
    経過時間ごとの発生率（ハザード）で置き換えるための分析。
  15秒窓の留保: 「局面終了後15秒以内の相手シュート／xG」は重複計上が
    あり得るため、因果ではなく集中場所の指標として読む。
  xG: チーム累積xGの差分。局面内xGは終了後4秒までの登録分を含む
    （シュート直後の登録遅れへの対応。次の局面のシュートが混ざる可能性は
    小さいがゼロではない）。

出力: 同フォルダ long-possession-analysis.json と標準出力の要約。
再実行: python3 long-possession-analysis.py（9試合の解析に数分かかる）
"""
import argparse, bisect, collections, json, math, pathlib, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "data/2029-30/cross-ledger"))
import build_cross_ledger as B  # noqa: E402

SHOT_TYPES = (1, 2, 3, 4, 5)
PASS_TYPES = (7, 8, 10, 11)
CROSS_TYPES = (12, 13, 15, 16)
NONE_BREAK_TICKS = 8  # 2秒


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 2) if xs else None


def mean(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.mean(xs), 3) if xs else None


def wilson(k, n):
    if not n:
        return None
    z = 1.96
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(100 * max(0.0, c - h), 1), round(100 * min(1.0, c + h), 1)]


def rate_row(seqs):
    n = len(seqs)
    k = sum(1 for x in seqs if x["shots"] > 0)
    return dict(n=n, shot_seqs=k, shots=sum(x["shots"] for x in seqs),
                rate_pct=round(100 * k / n, 1) if n else None,
                wilson95=wilson(k, n))


# ---------------------------------------------------------------- frames
def prepare_frames(match):
    frames, events = B.parse(match["path"])
    frames = [f for f in frames if f["period"] < 3]
    B.ORIENT.clear()
    for period in (1, 2):
        ys = [p[5] for f in frames[::200] if f["period"] == period
              for p in f["players"] if p[0] == 0 and p[4]]
        if ys:
            B.ORIENT[period] = -1 if sum(ys) / len(ys) > 0 else 1
    noj = match["nojima"]
    sign = 1 if noj == "home" else -1

    def conv(period, x, y):
        lx, ay = B.norm(period, x, y)
        return sign * lx, sign * ay

    out = []
    for f in frames:
        pos = {"home": [], "away": []}
        for p in f["players"]:
            if p[4]:
                lx, ay = conv(f["period"], p[3], p[5])
                pos[p[2]].append((p[0], round(lx, 2), round(ay, 2)))
        blx, bay = conv(f["period"], f["ballX"] / 100, f["ballY"] / 100)
        out.append(dict(tick=f["tick"], dt=f["displayTick"], per=f["period"],
                        poss=f["possession"], blx=round(blx, 2), bay=round(bay, 2),
                        halfL=f["halfL"], home=pos["home"], away=pos["away"],
                        hg=f["home"]["goals"], ag=f["away"]["goals"],
                        hxg=f["home"]["xg"], axg=f["away"]["xg"]))
    return out, events


def frame_metrics(f, att, noj):
    """att の攻撃方向基準で、守備側ライン等の状態を測る。"""
    s = 1 if att == noj else -1
    dfn = "away" if att == "home" else "home"
    gk_d = 0 if dfn == "home" else 18
    gk_a = 0 if att == "home" else 18
    dpos = [(s * lx, s * ay) for slot, lx, ay in f[dfn] if slot != gk_d]
    apos = [(s * lx, s * ay) for slot, lx, ay in f[att] if slot != gk_a]
    ball = (s * f["blx"], s * f["bay"])
    halfL = f["halfL"]
    days = sorted((ay for _, ay in dpos), reverse=True)
    line_ay = days[3] if len(days) >= 4 else None
    return dict(
        ball_lx=round(ball[0], 2), ball_ay=round(ball[1], 2),
        line_ay=round(line_ay, 2) if line_ay is not None else None,
        line_h=round(halfL - line_ay, 2) if line_ay is not None else None,
        def_cent=round(statistics.mean([ay for _, ay in dpos]), 2) if dpos else None,
        def_ft=sum(1 for _, ay in dpos if ay > halfL / 3),
        def_box=sum(1 for lx, ay in dpos if ay >= halfL - 16.5 and abs(lx) <= 20.16),
        att_ft=sum(1 for _, ay in apos if ay > halfL / 3),
        att_box=sum(1 for lx, ay in apos if ay >= halfL - 16.5 and abs(lx) <= 20.16),
        def_behind_ball=sum(1 for _, ay in dpos if ay > ball[1]),
        nearest_def=round(min((math.hypot(lx - ball[0], ay - ball[1])
                               for lx, ay in dpos), default=99.0), 2),
    )


def seq_indices(frames, att, none_break_ticks=NONE_BREAK_TICKS, break_period=True):
    seqs, cur, none_run = [], None, 0
    for i, f in enumerate(frames):
        if cur is not None and break_period and f["per"] != frames[cur[0]]["per"]:
            seqs.append(cur); cur = None
        poss = f["poss"]
        if poss == att:
            if cur is None:
                cur = [i, i]
            else:
                cur[1] = i
            none_run = 0
        elif poss is None:
            none_run += 1
            if cur is not None:
                if none_break_ticks is not None and none_run > none_break_ticks:
                    seqs.append(cur); cur = None
                else:
                    cur[1] = i
        else:
            if cur is not None:
                seqs.append(cur); cur = None
            none_run = 0
    if cur:
        seqs.append(cur)
    return seqs


def enrich(match, frames, events, att):
    noj = match["nojima"]
    opp = "away" if att == "home" else "home"
    dts = [f["dt"] for f in frames]
    by_tick = {f["tick"]: i for i, f in enumerate(frames)}
    att_events = [e for e in events if e["team"] == att]
    opp_shots = [e for e in events if e["team"] == opp and e["eventType"] in SHOT_TYPES]
    sgn = 1 if att == noj else -1
    out = []
    for a, b in seq_indices(frames, att):
        fa, fb = frames[a], frames[b]
        halfL = fa["halfL"]
        dur = (fb["dt"] - fa["dt"]) / 4
        ev = [e for e in att_events if fa["tick"] <= e["tick"] <= fb["tick"]]
        shot_el = [(frames[by_tick[e["tick"]]]["dt"] - fa["dt"]) / 4
                   for e in ev if e["eventType"] in SHOT_TYPES and e["tick"] in by_tick]
        m0 = frame_metrics(fa, att, noj)
        third = ("ファイナルサード" if m0["ball_ay"] > halfL / 3 else
                 "自陣サード" if m0["ball_ay"] < -halfL / 3 else "ミドルサード")
        lane = ("中央" if abs(m0["ball_lx"]) <= 9.16 else
                "ハーフスペース" if abs(m0["ball_lx"]) <= 20.16 else "ワイド")
        ng = fa["hg"] if noj == "home" else fa["ag"]
        og = fa["ag"] if noj == "home" else fa["hg"]
        score = (ng - og) if att == noj else (og - ng)
        # ボール縦位置の推移（攻撃方向基準）
        bays = [sgn * frames[k]["bay"] for k in range(a, b + 1)]
        ft_idx = [k for k in range(a, b + 1) if sgn * frames[k]["bay"] > halfL / 3]
        ft_time = 0.0
        for k in range(a, b):
            if sgn * frames[k]["bay"] > halfL / 3:
                ft_time += min(frames[k + 1]["dt"] - frames[k]["dt"], 8) / 4
        lm = {}
        for t in (0, 15, 30, 45, 60):
            if dur >= t:
                k = min(bisect.bisect_left(dts, fa["dt"] + t * 4, a, b + 1), b)
                lm[str(t)] = frame_metrics(frames[k], att, noj)
        ft_lm = {}
        if ft_idx:
            for t in (0, 15, 30):
                target = frames[ft_idx[0]]["dt"] + t * 4
                if target <= fb["dt"]:
                    k = min(bisect.bisect_left(dts, target, a, b + 1), b)
                    ft_lm[str(t)] = frame_metrics(frames[k], att, noj)
        # 終了後15秒の相手シュート／xG（窓指標・重複計上あり）
        j15 = min(bisect.bisect_left(dts, fb["dt"] + 60), len(frames) - 1)
        j4 = min(bisect.bisect_left(dts, fb["dt"] + 16), len(frames) - 1)
        xkey = "hxg" if att == "home" else "axg"
        okey = "axg" if att == "home" else "hxg"
        out.append(dict(
            date=match["date"], opponent=match["opponent"],
            beleza="ベレーザ" in match["opponent"],
            dur=round(dur, 2), minute=round(fa["dt"] / 240, 1), period=fa["per"],
            shots=len(shot_el), shot_el=[round(x, 2) for x in shot_el],
            third=third, lane=lane, score=score, m0=m0, lm=lm, ft_lm=ft_lm,
            arrive_ft=bool(ft_idx),
            ft_entry_el=round((frames[ft_idx[0]]["dt"] - fa["dt"]) / 4, 2) if ft_idx else None,
            ft_time=round(ft_time, 2), max_bay=round(max(bays), 2) if bays else None,
            end_bay=round(sgn * fb["bay"], 2),
            passes=sum(1 for e in ev if e["eventType"] in PASS_TYPES),
            crosses=sum(1 for e in ev if e["eventType"] in CROSS_TYPES),
            xg_seq=round(max(0.0, frames[j4][xkey] - fa[xkey]), 4),
            opp_shot_15after=sum(1 for e in opp_shots
                                 if fb["tick"] < e["tick"] <= frames[j15]["tick"]),
            opp_xg_15after=round(max(0.0, frames[j15][okey] - fb[okey]), 4),
        ))
    return out


# ---------------------------------------------------------------- aggregates
def duration_bins(seqs):
    rows = []
    for lo, hi in [(0, 10), (10, 20), (20, 30), (30, 45), (45, 60), (60, 90), (90, 9999)]:
        s = [x for x in seqs if lo <= x["dur"] < hi]
        r = rate_row(s)
        r.update(bin=f"{lo}-{hi if hi < 9999 else '超'}秒",
                 arrive_ft_pct=round(100 * sum(x["arrive_ft"] for x in s) / len(s), 1) if s else None,
                 xg_per_seq=mean([x["xg_seq"] for x in s]))
        rows.append(r)
    return rows


def thresholds(seqs):
    rows = []
    for th in (30, 45, 60):
        rows.append(dict(threshold_s=th,
                         over=rate_row([x for x in seqs if x["dur"] > th]),
                         under=rate_row([x for x in seqs if x["dur"] <= th])))
    return rows


def hazard(seqs, origin="start"):
    """経過時間帯ごとのシュート発生率。origin='ft' はファイナルサード到達時点起点。"""
    if origin == "ft":
        seqs = [x for x in seqs if x["ft_entry_el"] is not None]
        elapsed = lambda x: x["dur"] - x["ft_entry_el"]  # noqa: E731
        shot_at = lambda x: [e - x["ft_entry_el"] for e in x["shot_el"]]  # noqa: E731
    else:
        elapsed = lambda x: x["dur"]  # noqa: E731
        shot_at = lambda x: x["shot_el"]  # noqa: E731
    rows = []
    for lo, hi in [(0, 15), (15, 30), (30, 45), (45, 60), (60, 90), (90, 150)]:
        alive = [x for x in seqs if elapsed(x) > lo]
        expo_min = sum(min(elapsed(x), hi) - lo for x in alive) / 60
        shots = sum(1 for x in seqs for e in shot_at(x) if lo <= e < hi)
        cond = sum(1 for x in alive if any(lo <= e < hi for e in shot_at(x)))
        rows.append(dict(interval=f"{lo}-{hi}秒", alive=len(alive),
                         exposure_min=round(expo_min, 1), shots=shots,
                         per_100_seq_min=round(100 * shots / expo_min, 1) if expo_min else None,
                         cond_shot_pct=round(100 * cond / len(alive), 1) if alive else None))
    return rows


def stratify(seqs, key_fn, order):
    rows = []
    for v in order:
        s = [x for x in seqs if key_fn(x) == v]
        if not s:
            continue
        rows.append(dict(group=v, all=rate_row(s),
                         over45=rate_row([x for x in s if x["dur"] > 45]),
                         under45=rate_row([x for x in s if x["dur"] <= 45]),
                         over45_share_pct=round(100 * sum(1 for x in s if x["dur"] > 45) / len(s), 1),
                         dur_med=med([x["dur"] for x in s])))
    return rows


def start_conditions(seqs):
    rows = []
    for lo, hi in [(0, 15), (15, 30), (30, 45), (45, 60), (60, 9999)]:
        s = [x for x in seqs if lo <= x["dur"] < hi]
        if not s:
            continue
        rows.append(dict(
            bin=f"{lo}-{hi if hi < 9999 else '超'}秒", n=len(s),
            ball_ay_med=med([x["m0"]["ball_ay"] for x in s]),
            line_h_med=med([x["m0"]["line_h"] for x in s]),
            def_cent_med=med([x["m0"]["def_cent"] for x in s]),
            nearest_def_med=med([x["m0"]["nearest_def"] for x in s]),
            def_behind_ball_med=med([x["m0"]["def_behind_ball"] for x in s]),
            lead_pct=round(100 * sum(1 for x in s if x["score"] > 0) / len(s), 1),
            start_third=dict(collections.Counter(x["third"] for x in s))))
    return rows


def landmark(seqs):
    rows = []
    for t in (0, 15, 30, 45, 60):
        s = [x for x in seqs if str(t) in x["lm"]]
        for third, cond in [("自陣サード", lambda ay: ay < -16.775),
                            ("ミドルサード", lambda ay: -16.775 <= ay <= 16.775),
                            ("ファイナルサード", lambda ay: ay > 16.775)]:
            ss = [x for x in s if cond(x["lm"][str(t)]["ball_ay"])]
            nxt = sum(1 for x in ss if any(t <= e < t + 15 for e in x["shot_el"]))
            rows.append(dict(t=t, ball_third=third, n=len(ss), shot_next15=nxt,
                             shot_next15_pct=round(100 * nxt / len(ss), 1) if ss else None,
                             line_h_med=med([x["lm"][str(t)]["line_h"] for x in ss]),
                             def_box_med=med([x["lm"][str(t)]["def_box"] for x in ss]),
                             att_box_med=med([x["lm"][str(t)]["att_box"] for x in ss])))
    return rows


def paired_line(seqs, lm_key="lm", times=(15, 30, 45, 60)):
    rows = []
    for t in times:
        s = [x for x in seqs if str(t) in x[lm_key] and "0" in x[lm_key]]
        if not s:
            continue
        rows.append(dict(
            t=t, n=len(s),
            line_h_from=med([x[lm_key]["0"]["line_h"] for x in s]),
            line_h_to=med([x[lm_key][str(t)]["line_h"] for x in s]),
            line_h_delta_med=med([x[lm_key][str(t)]["line_h"] - x[lm_key]["0"]["line_h"]
                                  for x in s if x[lm_key][str(t)]["line_h"] is not None
                                  and x[lm_key]["0"]["line_h"] is not None]),
            ball_ay_from=med([x[lm_key]["0"]["ball_ay"] for x in s]),
            ball_ay_to=med([x[lm_key][str(t)]["ball_ay"] for x in s]),
            ball_ay_delta_med=med([x[lm_key][str(t)]["ball_ay"] - x[lm_key]["0"]["ball_ay"]
                                   for x in s]),
            def_ft_from=med([x[lm_key]["0"]["def_ft"] for x in s]),
            def_ft_to=med([x[lm_key][str(t)]["def_ft"] for x in s]),
            def_box_from=med([x[lm_key]["0"]["def_box"] for x in s]),
            def_box_to=med([x[lm_key][str(t)]["def_box"] for x in s]),
            att_box_from=med([x[lm_key]["0"]["att_box"] for x in s]),
            att_box_to=med([x[lm_key][str(t)]["att_box"] for x in s])))
    return rows


def cost_after(seqs):
    rows = []
    for lo, hi in [(0, 15), (15, 30), (30, 45), (45, 60), (60, 9999)]:
        for shot in (False, True):
            s = [x for x in seqs if lo <= x["dur"] < hi and (x["shots"] > 0) == shot]
            if not s:
                continue
            rows.append(dict(bin=f"{lo}-{hi if hi < 9999 else '超'}秒",
                             ended_with_shot=shot, n=len(s),
                             opp_shot_15after_pct=round(
                                 100 * sum(1 for x in s if x["opp_shot_15after"]) / len(s), 1),
                             opp_xg_15after_per_seq=mean([x["opp_xg_15after"] for x in s]),
                             end_bay_med=med([x["end_bay"] for x in s])))
    return rows


def regression_line_delta(seqs):
    """開始→30秒のライン高さ変化を、ボール前進量等で説明する最小二乗（記述的）。"""
    try:
        import numpy as np
    except ImportError:
        return None
    rows = []
    for x in seqs:
        if "30" not in x["lm"]:
            continue
        a, b = x["lm"]["0"], x["lm"]["30"]
        if a["line_h"] is None or b["line_h"] is None:
            continue
        rows.append([b["line_h"] - a["line_h"], b["ball_ay"] - a["ball_ay"],
                     a["line_h"], 1.0 if x["score"] > 0 else 0.0,
                     1.0 if x["beleza"] else 0.0])
    if len(rows) < 30:
        return None
    y = np.array([r[0] for r in rows])
    X = np.column_stack([np.ones(len(rows))] + [np.array([r[i] for r in rows])
                                                for i in range(1, 5)])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    r2 = 1 - float(resid @ resid) / float(((y - y.mean()) ** 2).sum())
    names = ["切片", "ボール前進量1mあたり", "開始時ライン高さ1mあたり",
             "リード時", "ベレーザ戦"]
    return dict(n=len(rows), r2=round(r2, 3),
                coef={n: round(float(b), 3) for n, b in zip(names, beta)},
                note="記述的な最小二乗。因果推定ではない。")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None, help="先頭N試合だけ（動作確認用）")
    ap.add_argument("--out", default=str(BASE / "long-possession-analysis.json"))
    args = ap.parse_args()

    matches = B.collect_matches()
    if args.limit:
        matches = matches[:args.limit]
    noj_seqs, opp_seqs, none_continue = [], [], []
    for m in matches:
        frames, events = prepare_frames(m)
        noj_seqs += enrich(m, frames, events, m["nojima"])
        opp = "away" if m["nojima"] == "home" else "home"
        opp_seqs += enrich(m, frames, events, opp)
        # 感度: None無制限継続（クロス台帳定義）での45秒超だけ数える
        for a, b in seq_indices(frames, m["nojima"], none_break_ticks=None,
                                break_period=False):
            dur = (frames[b]["dt"] - frames[a]["dt"]) / 4
            shots = sum(1 for e in events if e["team"] == m["nojima"]
                        and e["eventType"] in SHOT_TYPES
                        and frames[a]["tick"] <= e["tick"] <= frames[b]["tick"])
            none_continue.append(dict(date=m["date"], dur=dur, shots=shots))
        print(m["date"], m["opponent"], flush=True)

    seq8 = [x for x in noj_seqs if x["date"] != "2029-10-24"]
    seq_nb = [x for x in noj_seqs if not x["beleza"]]
    result = dict(
        definition=dict(
            matches=len(matches), date_range=[matches[0]["date"], matches[-1]["date"]],
            sequence="possession同一チームの継続区間。Noneは2秒以内なら継続、超えたら切断。前後半境界で切断。",
            shot="局面内のシュートイベント種別1-5が1本以上あった局面の割合",
            line_h="相手GK除く自陣ゴールに近い4人目の縦位置から相手ゴールラインまでの距離(m)。小さいほど下がっている",
            lanes="中央9.16m以内/ハーフスペース20.16m以内/ワイド20.16m超（ペナルティエリア幅基準）"),
        headline=dict(
            nojima_9=rate_row(noj_seqs), nojima_8_excl_urawa=rate_row(seq8),
            nojima_beleza_excl=rate_row(seq_nb), opponent_9=rate_row(opp_seqs),
            thresholds_9=thresholds(noj_seqs), thresholds_8=thresholds(seq8),
            thresholds_beleza_excl=thresholds(seq_nb),
            thresholds_opponent=thresholds(opp_seqs),
            none_continue_8_over45=rate_row(
                [x for x in none_continue if x["date"] != "2029-10-24" and x["dur"] > 45])),
        duration_bins_9=duration_bins(noj_seqs),
        duration_bins_beleza_excl=duration_bins(seq_nb),
        duration_bins_opponent=duration_bins(opp_seqs),
        hazard_9=hazard(noj_seqs), hazard_beleza_excl=hazard(seq_nb),
        hazard_opponent=hazard(opp_seqs), hazard_from_ft_entry=hazard(noj_seqs, "ft"),
        by_start_third=stratify(noj_seqs, lambda x: x["third"],
                                ["自陣サード", "ミドルサード", "ファイナルサード"]),
        by_start_lane=stratify(noj_seqs, lambda x: x["lane"],
                               ["中央", "ハーフスペース", "ワイド"]),
        by_score=stratify(noj_seqs,
                          lambda x: "リード" if x["score"] > 0 else
                          "同点" if x["score"] == 0 else "ビハインド",
                          ["リード", "同点", "ビハインド"]),
        by_opponent=stratify(noj_seqs, lambda x: x["opponent"],
                             sorted(set(x["opponent"] for x in noj_seqs))),
        by_start_line_h=stratify(
            noj_seqs,
            lambda x: ("0-35m" if x["m0"]["line_h"] < 35 else "35-50m"
                       if x["m0"]["line_h"] < 50 else "50-65m"
                       if x["m0"]["line_h"] < 65 else "65m超"),
            ["0-35m", "35-50m", "50-65m", "65m超"]),
        by_start_nearest_def=stratify(
            noj_seqs,
            lambda x: ("2m未満" if x["m0"]["nearest_def"] < 2 else "2-4m"
                       if x["m0"]["nearest_def"] < 4 else "4-7m" if x["m0"]["nearest_def"] < 7
                       else "7m以上"),
            ["2m未満", "2-4m", "4-7m", "7m以上"]),
        by_arrival_descriptive=stratify(
            noj_seqs, lambda x: "到達あり" if x["arrive_ft"] else "到達なし",
            ["到達あり", "到達なし"]),
        start_conditions=start_conditions(noj_seqs),
        landmark=landmark(noj_seqs),
        paired_line=paired_line(noj_seqs),
        paired_line_opponent=paired_line(opp_seqs),
        paired_line_from_ft_entry=paired_line(noj_seqs, "ft_lm", (15, 30)),
        cost_after=cost_after(noj_seqs),
        regression_line_delta_30s=regression_line_delta(noj_seqs),
        long_seq_profile=dict(
            shot=[dict(n=len(s), start_third=dict(collections.Counter(x["third"] for x in s)),
                       lead_pct=round(100 * sum(1 for x in s if x["score"] > 0) / len(s), 1),
                       ft_entry_el_med=med([x["ft_entry_el"] for x in s]),
                       ft_time_med=med([x["ft_time"] for x in s]),
                       max_bay_med=med([x["max_bay"] for x in s]),
                       passes_per_min_med=med([x["passes"] / (x["dur"] / 60) for x in s]),
                       crosses_med=med([x["crosses"] for x in s]),
                       beleza_n=sum(x["beleza"] for x in s),
                       xg_per_seq=mean([x["xg_seq"] for x in s]))
                  for s in [[x for x in noj_seqs if x["dur"] > 45 and x["shots"] > 0],
                            [x for x in noj_seqs if x["dur"] > 45 and x["shots"] == 0]]],
            labels=["45秒超・シュートあり", "45秒超・シュートなし"]),
        sequences_nojima=noj_seqs,
    )
    pathlib.Path(args.out).write_text(
        json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    h = result["headline"]
    print("9試合 局面", h["nojima_9"], "45秒超", h["thresholds_9"][1]["over"])
    print("8試合 45秒超", h["thresholds_8"][1]["over"],
          "ベレーザ除外45秒超", h["thresholds_beleza_excl"][1]["over"],
          "相手45秒超", h["thresholds_opponent"][1]["over"])
    print("wrote", args.out)


if __name__ == "__main__":
    main()

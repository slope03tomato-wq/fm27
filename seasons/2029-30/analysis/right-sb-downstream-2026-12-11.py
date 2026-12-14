#!/usr/bin/env python3
"""Q-042 右SB発見標本181回の下流記述（2026-12-11夜、ノエル）。

Q-012候補（Shimabukuroミドルサード受領181回・10秒以内ファイナルサード
到達143回）は多重比較93セルから残った発見標本であり、本書は判定に
使わない。目的はルチル精査Q-029の指摘どおり、新規150回が溜まる前に
(1) 到達の先（エリア・シュート・xG・クロス・戻り・喪失までの時間）を
発見標本で記述して比べる相手を先に残す、(2) 定義事故4回（受領瞬間に
ボールが既に線の向こう。Q-028）を期待値側も同じ除外で感度にする、
(3) 記録の無かった縦位置8m帯の式を境界感度（+6.5〜+8.4）つきで再現し、
正本の式を1つ提案する、の3点。決定C維持（設定変更の試行・採用なし）。
候補は承認候補のままで、決定・確定ではない。

=== 定義（結果を見る前に固定。Q-012と同一定義の再抽出＋下流の追加） ===
母数: night-phenomena-scan-2026-12-11.py（Q-012）の Match を import し、
  同じ門でノジマのオープンプレー受領を9試合再抽出する（完了パス種別7／
  完了クロス種別12、再開フラグとセットプレー除外区間を除く、受領瞬間=
  完了フレーム+1［FORMAT.md第9節19項］、サード・レーンは受け手位置、
  座標は第9節18項でノジマ基準 lx+=左・ay+=攻撃方向）。Shimabukuroの
  ミドルサード181行がQ-012 JSON明細と日付・時刻・位置・到達判定で
  不一致0件であることを assert する。Q-012明細に無かった「受領フレームの
  ボール位置」の列を今回から明細に足す（Q-029提案）。
到達（原定義V0）: 受領から10秒以内・保持表示が相手へ移る前に、ボールが
  ファイナルサード線 ay>halfL/3 へ（受領フレーム自体を含む）。
定義事故: 受領フレームで既にボール ay>halfL/3（受け手はミドルサード）。
  感度は両側そろえる。V1=事故回を分母からも期待値の母集団からも外す
  （「受け手もボールも線以下」）。V2=到達判定を受領フレームの次以降に
  限る（事故回も、その後いったん戻って10秒以内に越え直せば到達）。
窓（下流は3つ全部出す。どれもオープンプレーで、セットプレーが始まれば
  その直前で切る［fmlens_metrics.apply_setpiece_split］）:
  局面窓 = 受領から、その受領を含む保持局面（保持表示の連続、無保持2秒
    超で切断）の終わりまで。受領フレームが局面の外にある回は5秒以内に
    始まる自チームの次の局面につなぎ、その件数を診断に残す。
  固定10秒／30秒窓 = 受領から10秒／30秒。ただし保持表示が相手へ移る
    フレームの直前、セットプレー開始の直前、ピリオド末のうち最も早い
    ところで止める（局面をまたいで次の保持のシュートを数えない）。
    到達の原定義の10秒窓はセットプレーで切っていないため、切断が
    10秒以内に起きた回数を診断に残す。
下流の量（窓ごと）: エリア到達・ポケット到達（シュートの弾道を除く現行
  定義 box_arrival_excl_shot_flight。パス・クロスの飛行中のボールは
  数える）、シュート本数（種別1〜5）とxG（シュート単位帰属
  assign_shot_xg。本数と段差数が合わない試合は診断に明記）、クロス
  （種別12/13/15/16の試行。蹴ったレーン別［蹴り手位置、無ければボール］
  と完了12の別）、ボールの最高到達点、線の向こうにボールがあった秒数。
戻り（到達回のみ、局面窓）: 最初に線を越えたフレームの後で、ボールが
  (a) 線の手前へ戻ったか (b) 中央線以下まで戻ったか (c) 自陣サードまで
  戻ったか (d) センターバック2人（Tsutsui／Sokołowska）の受領があったか
  (e) 戻った後に越え直したか、戻りの最深点、局面の終わりのボール位置と
  最後のボールイベントの種類。
喪失までの時間: 受領から保持表示が相手へ移る最初のフレームまで（同
  ピリオド内。移らずにピリオドが終わる回は打ち切りとして件数を残す）。
  到達回は線を越えてから喪失までも出す。保持表示は第9節3の補助物差しで、
  競り合い中は蹴った側に残りうる。
行の重なり: 受領1回=1行なので、同じ保持局面にShimabukuroの受領が複数
  あれば下流のシュート・xGは行の数だけ重なって数えられる。局面の数と
  シュートの実数（イベント単位の重複なし）を必ず併記する。
対照の記述（判定ではない）: 同じ物差しで、他の味方のミドルサード受領で
  到達した回、左WB Kitaharaの到達回、右ワイドで受けた他の選手の到達回。
  受領位置・寄せが違う集団同士の素の並びであり、揃えた比較ではない。
帯の式: 事後の「縦位置8m帯まで揃えた差」は層=最寄り相手距離帯3×
  レーン5×縦帯（サードはミドル固定）、期待値は同じ層の他の味方
  （名前のある選手のみ。名前不明21回の除外はQ-012生成側の仕様で、
  Q-029が指摘した未記載の除外。ここに明記する）。式は4つ比べる:
  floor(ay/8)（Q-012の+8.0の再現）／round(ay/8)（+6.5）／
  floor((ay+16.775)/8)（サード下端起点、+8.4）／ミドルサード等分4帯
  min(3, floor((ay+halfL/3)/(halfL/6)))（提案。帯幅halfL/6≒8.39m、
  境界は -halfL/3, -halfL/6, 0, +halfL/6, +halfL/3 で、端の細切れ帯が
  無く、ピッチ寸法に追随し、中央線で対称）。式の選択理由は差の大きさ
  ではなく帯の形であり、提案式の差がいくつでもそのまま出す。

出力: right-sb-downstream-2026-12-11.json（ミドルサード受領の行明細＋
  全表＋診断）と図1点 .png。考察は .md（手書き）。
再実行: python3 right-sb-downstream-2026-12-11.py （9試合再抽出で約2分）
"""
import collections, importlib.util, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
STEM = "right-sb-downstream-2026-12-11"


def load(name, fn):
    spec = importlib.util.spec_from_file_location(name, BASE / fn)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


S = load("SCAN", "night-phenomena-scan-2026-12-11.py")   # Q-012定義の正本
B, FM = S.B, S.FM
SHIMA, KITAHARA = 2000231621, 2000333995
CB = {2000333853, 2000341681}                              # Tsutsui / Sokołowska
SCAN = json.loads((BASE / "night-phenomena-scan-2026-12-11.json").read_text(encoding="utf-8"))
NAME = {}
for r in SCAN["receptions"]:
    for a, b in (("receiver_id", "receiver"), ("passer_id", "passer"), ("defender_id", "defender")):
        if r.get(a) and r.get(b):
            NAME[r[a]] = r[b]

# Match は累積xGを落とすので、parse の生フレームを捕まえて tick で付け直す
_orig_parse, _cap = B.parse, {}
def _parse_cap(path):
    raw, ev = _orig_parse(path); _cap["raw"] = raw; return raw, ev
B.parse = _parse_cap


def pct(k, n): return round(100 * k / n, 1) if n else None
def med(xs):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), 2) if xs else None
def q13(xs):
    xs = sorted(x for x in xs if x is not None)
    if len(xs) < 4: return None
    q = st.quantiles(xs, n=4); return [round(q[0], 2), round(q[2], 2)]


def window_metrics(M, i, b):
    """受領フレーム i から b まで（ノジマ基準、オープンプレーに切断済み前提）。"""
    F, line = M.frames, M.halfL / 3
    if b < i: b = i
    coords = [(F[k]["blx"], F[k]["bay"]) for k in range(i, b + 1)]
    ev = [e for e in M.events_in(i, b) if e["team"] == M.noj]
    shots = [e for e in ev if e["eventType"] in FM.SHOT_TYPES]
    fs = shots[0] if shots else None
    fs_xy = None
    if fs is not None:
        fs_xy = M.conv(F[fs["_i"]]["per"], fs["lat"], fs["lon"])   # ノジマ基準
    arr = FM.box_arrival_excl_shot_flight(coords, (fs["_i"] - i) if fs else None, fs_xy, M.halfL)
    crosses = []
    for e in ev:
        if e["eventType"] in FM.CROSS_TYPES:
            p = F[e["_i"]]["pos"].get(e["playerId"])
            lx = p["lx"] if p else F[e["_i"]]["blx"]
            crosses.append(dict(lane=S.lane5(lx), type=e["eventType"],
                                kicker=NAME.get(e["playerId"], ""),
                                sec=round((M.clock[e["_i"]] - M.clock[i]) / 4, 2)))
    beyond = sum((M.clock[k + 1] - M.clock[k]) / 4 for k in range(i, b)
                 if F[k]["bay"] > line)
    return dict(
        end_sec=round((M.clock[b] - M.clock[i]) / 4, 2),
        box=arr["box_excl_flight"], pocket=arr["pocket_excl_flight"],
        shots=len(shots), xg=round(sum(e.get("_xg") or 0 for e in shots), 4),
        shot_ids=[e["eventIndex"] for e in shots],
        shot_secs=[round((M.clock[e["_i"]] - M.clock[i]) / 4, 2) for e in shots],
        shot_types=[e["eventType"] for e in shots],
        crosses=len(crosses), crosses_completed=sum(c["type"] == 12 for c in crosses),
        cross_lanes=[c["lane"] for c in crosses], cross_detail=crosses,
        passes=sum(e["eventType"] in FM.PASS_TYPES for e in ev),
        max_ay=round(max(y for _, y in coords), 2),
        beyond_line_sec=round(beyond, 2))


def extract():
    id2name, rows, diag = {}, [], collections.Counter()
    xg_diag, half_ls = {}, {}
    for m in B.collect_matches():
        M = S.Match(m, id2name)
        raw = [f for f in _cap["raw"] if f["period"] < 3]
        assert len(raw) == len(M.frames) and all(r["tick"] == f["tick"] for r, f in zip(raw, M.frames))
        for r, f in zip(raw, M.frames):
            f["xg"] = {t: r[t]["xg"] for t in ("home", "away")}
        half_ls[m["date"]] = M.halfL
        d = FM.assign_shot_xg(M.frames, M.events, M.noj,
                              xg_of_frame=lambda f, t: f["xg"][t],
                              idx_key="_i", type_key="eventType")
        xg_diag[m["date"]] = {k: v for k, v in d.items() if k != "delay_frames"}
        F, line = M.frames, M.halfL / 3
        seqs = M.seqs[M.noj]
        for e in M.events:                     # Q-012 receptions() と同じ門（ノジマのみ）
            if e["eventType"] not in (7, 12) or e["receiverSlot"] == FM.EVENT_NO_RECEIVER:
                continue
            if e["flags"] & (FM.THROW_BIT | FM.FK_BIT | FM.CORNER_BIT):
                continue
            ci = M.by_tick.get(e.get("completionTick"))
            if ci is None or ci < e["_i"]:
                continue
            i = min(ci + 1, len(F) - 1)        # 第9節19項: 接触は完了+1
            if F[i]["per"] != F[e["_i"]]["per"] or e["team"] != M.noj or M.in_sp(M.noj, i):
                continue
            f = F[i]; rp = f["pos"].get(e["receiverId"])
            if rp is None:
                continue
            lx, ay = rp["lx"], rp["ay"]
            if FM.third_of(ay, M.halfL) != "ミドルサード":
                continue
            defs = sorted(math.hypot(p["lx"] - lx, p["ay"] - ay)
                          for p in f["pos"].values() if p["team"] == M.opp)
            # 原定義の10秒窓（保持交代まで、セットプレーで切らない）
            j10 = M.frame_after(i, 10); loss10, coords10 = None, []
            for k in range(i, j10 + 1):
                if F[k]["poss"] == M.opp:
                    loss10 = k; break
                coords10.append((k, F[k]["blx"], F[k]["bay"]))
            cross_k = next((k for k, _, y in coords10 if y > line), None)
            cross_k_next = next((k for k, _, y in coords10 if k > i and y > line), None)
            # 局面と、喪失（同ピリオド内で保持表示が相手へ移る最初）
            seq = next(((a, b) for a, b in seqs if a <= i <= b), None)
            relation = "局面内"
            if seq is None:
                seq = next(((a, b) for a, b in seqs if a > i and F[a]["per"] == f["per"]
                            and (M.clock[a] - M.clock[i]) / 4 <= 5), None)
                relation = "次の局面へ接続" if seq else "局面なし"
            loss = next((k for k in range(i, len(F))
                         if F[k]["per"] == f["per"] and F[k]["poss"] == M.opp), None) \
                if True else None
            per_end = max(k for k in range(i, len(F)) if F[k]["per"] == f["per"])
            if loss is not None and loss > per_end:
                loss = None
            b_seq = seq[1] if seq else i
            split = FM.apply_setpiece_split(i, b_seq, M.sp[M.noj])
            open_b = split["open_b"] if split["open_b"] >= i else i
            windows = {"局面": window_metrics(M, i, open_b)}
            for sec in (10, 30):
                b = min(M.frame_after(i, sec), open_b,
                        (loss - 1) if loss is not None else per_end, per_end)
                windows[f"固定{sec}秒"] = window_metrics(M, i, max(i, b))
            sec_of = lambda k: round((M.clock[k] - M.clock[i]) / 4, 2) if k is not None else None
            ret = None
            if cross_k is not None and cross_k > open_b:
                # セットプレー切断／局面終了の後に線を越えた回（原定義の10秒窓は
                # 切断しないため到達に入る）。戻りは測らず、件数を表の外に残す
                ret = dict(cross_sec=sec_of(cross_k), entry_lane=S.lane5(F[cross_k]["blx"]),
                           entry_lx=round(F[cross_k]["blx"], 2), outside_open_window=True,
                           back_below_line=None)
            elif cross_k is not None:
                after = [(k, F[k]["blx"], F[k]["bay"]) for k in range(cross_k, open_b + 1)]
                back = next((k for k, _, y in after if y <= line), None)
                ev_after = [x for x in M.events_in(cross_k, open_b) if x["team"] == M.noj]
                ball_ev = [x for x in M.events_in(i, open_b)
                           if x["team"] == M.noj and x["eventType"] in FM.BALL_TYPES]
                last = ball_ev[-1]["eventType"] if ball_ev else None
                ret = dict(
                    outside_open_window=False,
                    cross_sec=sec_of(cross_k), entry_lane=S.lane5(F[cross_k]["blx"]),
                    entry_lx=round(F[cross_k]["blx"], 2),
                    back_below_line=back is not None,
                    back_sec=sec_of(back),
                    back_below_zero=any(y <= 0 for _, _, y in after),
                    back_own_third=any(y < -line for _, _, y in after),
                    min_ay_after_cross=round(min(y for _, _, y in after), 2),
                    cb_reception_after_cross=any(
                        x["eventType"] in (7, 12) and x["receiverId"] in CB for x in ev_after),
                    re_cross=bool(back is not None and any(
                        y > line for k, _, y in after if k > back)),
                    end_ay=round(F[open_b]["bay"], 2),
                    last_event_type=last,
                    loss_after_cross_sec=(round((M.clock[loss] - M.clock[cross_k]) / 4, 2)
                                          if loss is not None else None))
            rows.append(dict(
                date=m["date"], opponent=m["opponent"], beleza=M.beleza,
                minute=round(f["dt"] / 240, 1), frame_i=i, type=e["eventType"],
                receiver_id=e["receiverId"], receiver=NAME.get(e["receiverId"], ""),
                passer=NAME.get(e["playerId"], ""),
                lx=round(lx, 2), ay=round(ay, 2), lane5=S.lane5(lx),
                nearest_def_m=round(defs[0], 2) if defs else None,
                nearest_band=S.dist_band(defs[0]) if defs else None,
                facing=S.facing3(M.facing_deg(f["per"], rp["ang"], M.noj)),
                ball_lx=round(f["blx"], 2), ball_ay=round(f["bay"], 2),
                ball_dist_m=round(math.hypot(f["blx"] - lx, f["bay"] - ay), 2),
                accident=f["bay"] > line, halfL=M.halfL,
                final_10s=cross_k is not None, final_10s_next=cross_k_next is not None,
                cross_sec=sec_of(cross_k),
                seq=list(seq) if seq else None, seq_relation=relation,
                seq_id=f"{m['date']}:{seq[0]}" if seq else None,
                setpiece_cut=split["cut_type"], setpiece_cut_sec=(
                    round((M.clock[open_b] - M.clock[i]) / 4, 2) if split["cut_type"] else None),
                loss_sec=sec_of(loss), loss_censored=loss is None,
                poss_at_reception=f["poss"],
                windows=windows, retreat=ret))
            diag[f"局面の関係_{relation}"] += 1
        print(m["date"], "ミドル受領累計", len(rows), "xG診断", xg_diag[m["date"]], flush=True)
    # Q-012明細との照合（181行＋ミドル全体の到達判定）
    jr = [r for r in SCAN["receptions"] if r["side"] == "ノジマ" and r["third"] == "ミドルサード"]
    a = collections.Counter((r["date"], r["minute"], r["receiver_id"], r["lx"], r["ay"], r["final_10s"])
                            for r in rows)
    b = collections.Counter((r["date"], r["minute"], r["receiver_id"], r["lx"], r["ay"], r["final_10s"])
                            for r in jr)
    assert a == b, ("Q-012明細と不一致", list((a - b).items())[:3], list((b - a).items())[:3])
    sh = [r for r in rows if r["receiver_id"] == SHIMA]
    assert len(sh) == 181 and sum(r["final_10s"] for r in sh) == 143
    diag["Q-012照合_ミドル受領行"] = len(rows)
    return rows, dict(diag), xg_diag, half_ls


BANDS = {
    "floor(ay/8)（Q-012の再現）": lambda r: math.floor(r["ay"] / 8),
    "round(ay/8)": lambda r: round(r["ay"] / 8),
    "floor((ay+16.775)/8)（サード下端起点8m）": lambda r: math.floor((r["ay"] + 16.775) / 8),
    "等分4帯 min(3,floor((ay+halfL/3)/(halfL/6)))（提案）":
        lambda r: min(3, math.floor((r["ay"] + r["halfL"] / 3) / (r["halfL"] / 6))),
}


def expected(pool, sub, key, metric):
    """同じ層の他の味方（Shimabukuro以外）の率からの期待値との差。"""
    agg = collections.defaultdict(lambda: [0, 0])
    for y in pool:
        if y["receiver_id"] == SHIMA: continue
        t = agg[key(y)]; t[0] += bool(y[metric]); t[1] += 1
    exp, usable, cells = 0.0, 0, []
    for x in sub:
        k, n = agg[key(x)]
        cells.append(n)
        if n: exp += k / n; usable += 1
    k = sum(bool(x[metric]) for x in sub)
    return dict(n=len(sub), k=k, pct=pct(k, len(sub)), expected_k=round(exp, 2),
                usable=usable, diff_pp=round(100 * (k - exp) / len(sub), 2) if sub else None,
                pool_n=sum(1 for y in pool if y["receiver_id"] != SHIMA),
                cell_pool_min=min(cells) if cells else None,
                cell_pool_med=med(cells), cells_under10=sum(c < 10 for c in cells))


def sensitivity(rows):
    named = [r for r in rows if r["receiver"]]
    out = {}
    strata = {"事前固定（距離帯3）": lambda r: (r["nearest_band"],),
              "＋レーン5": lambda r: (r["nearest_band"], r["lane5"])}
    for nm, fn in BANDS.items():
        strata[f"＋レーン5＋縦帯 {nm}"] = (lambda fn: lambda r: (r["nearest_band"], r["lane5"], fn(r)))(fn)
    variants = {
        "V0 原定義": (named, [r for r in named if r["receiver_id"] == SHIMA], "final_10s"),
        "V1 事故回を両側から除外": ([r for r in named if not r["accident"]],
                                     [r for r in named if r["receiver_id"] == SHIMA and not r["accident"]],
                                     "final_10s"),
        "V2 到達は受領フレームの次以降": (named, [r for r in named if r["receiver_id"] == SHIMA],
                                           "final_10s_next"),
    }
    for vn, (pool, sub, met) in variants.items():
        out[vn] = {sn: expected(pool, sub, key, met) for sn, key in strata.items()}
        nb_pool = [r for r in pool if not r["beleza"]]
        nb_sub = [r for r in sub if not r["beleza"]]
        out[vn]["ベレーザ除外_事前固定"] = expected(nb_pool, nb_sub, strata["事前固定（距離帯3）"], met)
        prop = [k for k in strata if "提案" in k][0]
        out[vn]["ベレーザ除外_提案帯まで"] = expected(nb_pool, nb_sub, strata[prop], met)
    return out


def funnel(rs, win):
    n = len(rs); w = [r["windows"][win] for r in rs]
    shot_ids = {(r["date"], s) for r, x in zip(rs, w) for s in x["shot_ids"]}
    return dict(
        n=n, 局面数=len({r["seq_id"] for r in rs if r["seq_id"]}),
        エリア到達=dict(k=sum(x["box"] for x in w), pct=pct(sum(x["box"] for x in w), n)),
        ポケット到達=dict(k=sum(x["pocket"] for x in w), pct=pct(sum(x["pocket"] for x in w), n)),
        シュートあり=dict(k=sum(x["shots"] > 0 for x in w), pct=pct(sum(x["shots"] > 0 for x in w), n)),
        シュート本数_行合計=sum(x["shots"] for x in w), シュート本数_重複なし=len(shot_ids),
        xG_行合計=round(sum(x["xg"] for x in w), 3),
        xG_1回あたり=round(sum(x["xg"] for x in w) / n, 4) if n else None,
        クロスあり=dict(k=sum(x["crosses"] > 0 for x in w), pct=pct(sum(x["crosses"] > 0 for x in w), n)),
        クロス本数=sum(x["crosses"] for x in w),
        クロス完了=sum(x["crosses_completed"] for x in w),
        クロス蹴ったレーン別=dict(collections.Counter(l for x in w for l in x["cross_lanes"])),
        最高到達点_中央値=med([x["max_ay"] for x in w]),
        線の向こうの秒数_中央値=med([x["beyond_line_sec"] for x in w]),
        窓の長さ_中央値=med([x["end_sec"] for x in w]),
        初シュートまで_中央値=med([x["shot_secs"][0] for x in w if x["shot_secs"]]))


def retreat_table(rs):
    Rall = [r["retreat"] for r in rs if r["retreat"]]
    R = [x for x in Rall if not x["outside_open_window"]]; n = len(R)
    f = lambda k: dict(k=sum(bool(x[k]) for x in R), pct=pct(sum(bool(x[k]) for x in R), n))
    return dict(
        n=n, 切断後に越えたため戻りを測らない回=len(Rall) - n,
        線を越えるまで_中央値秒=med([x["cross_sec"] for x in R]),
        入口レーン=dict(collections.Counter(x["entry_lane"] for x in R)),
        線の手前へ戻った=f("back_below_line"),
        戻るまで_中央値秒_戻った回のみ=med([x["back_sec"] for x in R if x["back_sec"] is not None]),
        中央線以下まで=f("back_below_zero"), 自陣サードまで=f("back_own_third"),
        センターバック受領あり=f("cb_reception_after_cross"),
        戻った後に越え直した=f("re_cross"),
        戻りの最深点_中央値=med([x["min_ay_after_cross"] for x in R]),
        局面終わりのボール縦位置_中央値=med([x["end_ay"] for x in R]),
        線を越えてから喪失まで_中央値秒=med([x["loss_after_cross_sec"] for x in R]),
        線を越えてから喪失まで_四分位=q13([x["loss_after_cross_sec"] for x in R]),
        越えて5秒以内に喪失=dict(
            k=sum(x["loss_after_cross_sec"] is not None and x["loss_after_cross_sec"] <= 5 for x in R),
            pct=pct(sum(x["loss_after_cross_sec"] is not None and x["loss_after_cross_sec"] <= 5 for x in R), n)),
        越えて10秒以内に喪失=dict(
            k=sum(x["loss_after_cross_sec"] is not None and x["loss_after_cross_sec"] <= 10 for x in R),
            pct=pct(sum(x["loss_after_cross_sec"] is not None and x["loss_after_cross_sec"] <= 10 for x in R), n)),
        最後のボールイベント種別=dict(collections.Counter(str(x["last_event_type"]) for x in R)))


def loss_table(rs):
    xs = [r["loss_sec"] for r in rs if r["loss_sec"] is not None]
    return dict(n=len(rs), 打ち切り_ピリオド末=sum(r["loss_censored"] for r in rs),
                受領から喪失_中央値秒=med(xs), 四分位=q13(xs),
                **{f"{s}秒以内に喪失": dict(k=sum(x <= s for x in xs), pct=pct(sum(x <= s for x in xs), len(rs)))
                   for s in (5, 10, 20, 30)})


def box_breakdown(rs, win="局面"):
    """エリア到達の内訳。現行定義はパス・クロスの飛行中のボールを数えるため、
    クロスを上げた回はほぼ自動的にエリア到達になる。その分を分けて出す。"""
    box = [r for r in rs if r["windows"][win]["box"]]
    seq = {}
    for r in rs: seq.setdefault(r["seq_id"], []).append(r)
    seq = {k: v for k, v in seq.items() if k}
    return dict(
        n=len(rs), エリア到達=len(box),
        うちクロスあり=sum(r["windows"][win]["crosses"] > 0 for r in box),
        うちクロスなし=sum(r["windows"][win]["crosses"] == 0 for r in box),
        うちシュートあり=sum(r["windows"][win]["shots"] > 0 for r in box),
        クロスもシュートもなし=sum(r["windows"][win]["crosses"] == 0
                                   and r["windows"][win]["shots"] == 0 for r in box),
        エリアなしでクロスあり=sum(r["windows"][win]["crosses"] > 0
                                   for r in rs if not r["windows"][win]["box"]),
        局面単位=dict(局面数=len(seq),
                      エリア局面=sum(any(r["windows"][win]["box"] for r in v) for v in seq.values()),
                      シュート局面=sum(any(r["windows"][win]["shots"] for r in v) for v in seq.values())),
        クロス蹴り手=dict(collections.Counter(c["kicker"] for r in rs
                                             for c in r["windows"][win]["cross_detail"])),
        シュート行のxG降順=sorted((r["windows"][win]["xg"] for r in rs
                                   if r["windows"][win]["shots"]), reverse=True))


def main():
    rows, diag, xg_diag, half_ls = extract()
    named = [r for r in rows if r["receiver"]]
    sh = [r for r in rows if r["receiver_id"] == SHIMA]
    reached = [r for r in sh if r["final_10s"]]; notreached = [r for r in sh if not r["final_10s"]]
    groups = {
        "Shimabukuro到達143回": reached,
        "Shimabukuro未到達38回": notreached,
        "Shimabukuro全181回": sh,
        "他の味方ミドルサード到達": [r for r in named if r["receiver_id"] != SHIMA and r["final_10s"]],
        "Kitaharaミドルサード到達": [r for r in named if r["receiver_id"] == KITAHARA and r["final_10s"]],
        "右ワイド他の選手到達": [r for r in named if r["receiver_id"] != SHIMA
                                  and r["lane5"] == "右ワイド" and r["final_10s"]],
        "Shimabukuro到達_事故4回除く": [r for r in reached if not r["accident"]],
    }
    tables = dict(
        窓別ファネル={g: {w: funnel(rs, w) for w in ("局面", "固定10秒", "固定30秒")}
                      for g, rs in groups.items()},
        戻り_局面窓={g: retreat_table(rs) for g, rs in groups.items() if "未到達" not in g and "全181" not in g},
        喪失までの時間={g: loss_table(rs) for g, rs in groups.items()},
        エリア到達の内訳_局面窓={g: box_breakdown(rs) for g, rs in groups.items()},
        エリア到達の内訳_固定10秒_Shimabukuro到達=box_breakdown(reached, "固定10秒"),
        定義事故=dict(
            Shimabukuro=dict(k=sum(r["accident"] for r in sh), n=len(sh),
                             明細=[{q: r[q] for q in ("date", "minute", "lx", "ay", "ball_lx", "ball_ay",
                                                      "ball_dist_m", "final_10s", "final_10s_next",
                                                      "passer", "lane5")} for r in sh if r["accident"]]),
            味方ミドルサード全体_名前あり=dict(k=sum(r["accident"] for r in named), n=len(named),
                                                pct=pct(sum(r["accident"] for r in named), len(named))),
            他の味方=dict(k=sum(r["accident"] for r in named if r["receiver_id"] != SHIMA),
                          n=sum(r["receiver_id"] != SHIMA for r in named)),
            事故回でV2でも到達_全体=sum(r["final_10s_next"] for r in named if r["accident"])),
        感度_期待値との差=sensitivity(rows),
        試合別={d: dict(n=sum(r["date"] == d for r in sh),
                        到達=sum(r["date"] == d and r["final_10s"] for r in sh),
                        局面窓エリア=sum(r["windows"]["局面"]["box"] for r in reached if r["date"] == d),
                        局面窓シュートあり=sum(r["windows"]["局面"]["shots"] > 0
                                               for r in reached if r["date"] == d),
                        xG_行合計=round(sum(r["windows"]["局面"]["xg"] for r in reached if r["date"] == d), 3))
                for d in sorted({r["date"] for r in sh})},
        受領レーン別_到達143回={l: funnel([r for r in reached if r["lane5"] == l], "局面")
                                for l in sorted({r["lane5"] for r in reached})},
        帯の形={nm: dict(帯別件数_Shimabukuro=dict(sorted(collections.Counter(fn(r) for r in sh).items())),
                         帯別件数_他の味方=dict(sorted(collections.Counter(
                             fn(r) for r in named if r["receiver_id"] != SHIMA).items())),
                         帯別縦位置範囲={str(b): [min(r["ay"] for r in named if fn(r) == b),
                                                  max(r["ay"] for r in named if fn(r) == b)]
                                         for b in sorted({fn(r) for r in named})})
                for nm, fn in BANDS.items()},
        診断=dict(diag, halfL=half_ls, xG帰属=xg_diag,
                  Shimabukuro_セットプレー切断=sum(bool(r["setpiece_cut"]) for r in sh),
                  Shimabukuro_10秒以内のセットプレー切断=sum(
                      r["setpiece_cut_sec"] is not None and r["setpiece_cut_sec"] <= 10 for r in sh),
                  Shimabukuro_局面関係=dict(collections.Counter(r["seq_relation"] for r in sh)),
                  Shimabukuro_受領時保持表示=dict(collections.Counter(str(r["poss_at_reception"]) for r in sh)),
                  Shimabukuro_局面の重なり=dict(
                      局面数=len({r["seq_id"] for r in sh if r["seq_id"]}),
                      **{"1局面の受領回数分布": dict(collections.Counter(
                          collections.Counter(r["seq_id"] for r in sh if r["seq_id"]).values()))},
                      到達143回の局面数=len({r["seq_id"] for r in reached if r["seq_id"]})),
                  名前不明ミドル受領=sum(not r["receiver"] for r in rows)),
    )
    # JSONのキー（帯番号など）を文字列にそろえる
    tables = json.loads(json.dumps(tables, ensure_ascii=False))
    out = dict(definitions="スクリプト冒頭のdocstringが正（right-sb-downstream-2026-12-11.py）",
               tables=tables, rows_shimabukuro181=sh, rows_middle_named=named)
    (BASE / f"{STEM}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(tables, ensure_ascii=False, indent=1))
    make_figure(sh, reached, groups, tables)


def make_figure(sh, reached, groups, tables):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
        if pathlib.Path(p).exists():
            font_manager.fontManager.addfont(p)
            plt.rcParams["font.family"] = "Noto Sans CJK JP"
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.6))
    # 左: ファネル（局面窓、181回分母）
    ax = axes[0]
    w = [r["windows"]["局面"] for r in reached]
    steps = [("ミドルサード受領", len(sh)), ("10秒以内に\nファイナルサード到達", len(reached)),
             ("同じ局面で\nエリア到達", sum(x["box"] for x in w)),
             ("ポケット到達", sum(x["pocket"] for x in w)),
             ("シュートあり", sum(x["shots"] > 0 for x in w)),
             ("クロスあり", sum(x["crosses"] > 0 for x in w))]
    ax.barh([s[0] for s in steps][::-1], [s[1] for s in steps][::-1],
            color=["#7d6608", "#c0392b", "#884ea0", "#2471a3", "#148f77", "#566573"][::-1], alpha=.85)
    for i, (lab, k) in enumerate(steps[::-1]):
        ax.text(k + 3, i, f"{k}回（{100*k/len(sh):.1f}%）", va="center", fontsize=10)
    ax.set_xlim(0, 225); ax.set_xlabel("回数（分母は発見標本181回）")
    ax.set_title("到達の先のファネル（局面窓）\n発見標本の記述。判定には使わない", fontsize=11)
    # 中: 到達143回の戻りと、他の味方の到達回との素の並び
    ax = axes[1]
    keys = [("線の手前へ戻った", "線の手前へ\n戻った"), ("中央線以下まで", "中央線\n以下まで"),
            ("センターバック受領あり", "センターバック\n受領あり"),
            ("越えて10秒以内に喪失", "越えて10秒\n以内に喪失")]
    gs = [("Shimabukuro到達143回", "#148f77"), ("他の味方ミドルサード到達", "#aab7b8"),
          ("Kitaharaミドルサード到達", "#f0b27a")]
    import numpy as np
    x = np.arange(len(keys)); wd = .26
    for j, (g, c) in enumerate(gs):
        t = tables["戻り_局面窓"][g]
        vals = [t[k]["pct"] for k, _ in keys]
        ax.bar(x + (j - 1) * wd, vals, wd, color=c,
               label=f"{g.replace('ミドルサード','')}（{t['n']}回）")
        for xi, v in zip(x + (j - 1) * wd, vals):
            ax.text(xi, v + 1.5, f"{v:.0f}", ha="center", fontsize=8.5)
    ax.set_xticks(x); ax.set_xticklabels([l for _, l in keys], fontsize=9.5)
    ax.set_ylim(0, 112); ax.set_ylabel("到達回の中の割合 %")
    ax.set_title("線を越えた後の戻り（局面窓）\n位置を揃えていない素の並び", fontsize=11)
    ax.legend(fontsize=8.5, loc="upper right")
    # 右: 受領から喪失までの時間
    ax = axes[2]
    for rs, c, lab in ((reached, "#148f77", f"到達{len(reached)}回"),
                       ([r for r in sh if not r["final_10s"]], "#c0392b", "未到達38回")):
        xs = sorted(min(r["loss_sec"], 60) for r in rs if r["loss_sec"] is not None)
        ax.step([0] + xs, [100 * (1 - i / len(xs)) for i in range(len(xs) + 1)],
                where="post", color=c, lw=2, label=lab)
    ax.axvline(10, color="#999", ls="--", lw=.9)
    ax.set_xlim(0, 60); ax.set_ylim(0, 105)
    ax.set_xlabel("受領からの秒数（60秒で打ち切り表示）")
    ax.set_ylabel("まだ保持表示が自チームにある回 %")
    ax.set_title("喪失までの時間（保持表示の交代）", fontsize=11)
    ax.legend(fontsize=9.5)
    fig.suptitle("右SB Shimabukuro ミドルサード受領181回（発見標本、9試合）の下流記述 Q-042",
                 fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, .94))
    fig.savefig(BASE / f"{STEM}.png", dpi=160)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""T-07（旧U-07）オープンプレーのみの数え直し（2026-12-10、ユーザー指示「セットプレーは外してね」）。

採用する定義（集計前に固定。このスクリプトの既定であり、JSONにも明記する）:

  「セットプレーで局面を切る」方式。
  保持局面（long-possession-analysis.py の seq_indices。possession が同一チームで
  続く区間、None 2秒以内は継続、前後半境界で切る）の中に、自チームの
  コーナーキック（flags bit6 = 64）または FK（flags bit4 = 16、FK直接シュートを
  含む）のイベントが現れた時点で局面を分割し、セットプレーイベントより前の
  部分（イベントのフレームの1つ前まで）だけをオープンプレー局面として残す。
  セットプレーから始まる部分（配球そのもの・流れ・こぼれ球を含み、次の保持交代
  ＝相手の possession が現れるまで。前後半の境界でも終わる）は T-07 の母数から
  除外する。seq_indices は possession=None が2秒を超えると局面を切るため、
  コーナーのこぼれ球を拾い直しただけの保持が「次の局面」として現れることが多い
  （実測で頻発した）。保持交代が起きていない以上、これら継続局面もセットプレー
  以降として局面ごと除外する。局面の最初からセットプレーの場合も局面ごと除外する。相手側の対照集計（シュート地点監査の相手分等）にも
  同じ方式を適用する。

  スローイン・GK配球は今回の除外対象に含めない（ユーザーの言うセットプレーは
  コーナーとFK）。キックオフも同様に対象外。コーナー／FKの同定はイベント種別では
  なく flags で行うため、ショートコーナー（パス種別）や自陣深いFKのパスも含む。
  自陣・ミドルサードのFKでも同じく切り、その後の保持（次の保持交代まで）は
  ビルドアップが続いても母数に入らない。この含意は診断
  （diagnostics.split_* のセットプレー位置・除外された保持の長さ）で見えるようにした。

分割後の再計算（enrich の既存値は流用しない）:
  ファイナルサード到達判定・入口フレーム／レーン・入口後の前進・エリア／ポケット
  到達・進入の仕方と選手・受け手有無・出口・最初の供給イベントは、すべて分割後
  セグメントのフレーム範囲だけで計算し直す。シュートはセグメント内のイベントのみ。
  xG は「シュート1本ごとの帰属」に変えた: チーム累積xGの段差（step）を時刻順に
  シュートイベントと1対1で対応付け（本数一致と登録遅れを診断に出す）、セグメントの
  xG はセグメント内のシュートの合計とする。従来の enrich 方式（局面開始から
  終了後4秒までの累積xG差分）は、切り取ったセグメントでは直後のセットプレーの
  シュートxGを吸い込みうるため主指標には使わず、対照（xg_cumulative_window、
  セットプレー直前で頭打ち）として併記する。旧数字との対応表の「旧」は、この
  シュート単位のxG帰属を未分割の局面にも適用した再計算値であり、セットプレー除外の
  効果だけを分離できる。公表済みの旧値（enrich方式）との差は
  diagnostics.reproduction_and_xg_method に別に示す。

入口レーンの統一:
  従来「最初のプレー」表だけは enrich の ft_lm（displayTick の二分探索）経由で、
  同じ displayTick のフレームが重なる場合に入口の1フレーム前を拾い、主表と1局面
  ずれていた（中央97／ハーフスペース149 対 96／150）。本集計では全表を
  「ボールが初めて bay > halfL/3 になったフレーム」に統一する。対応表の旧も統一後の
  再計算値である。

到達の定義は従来どおり2つ併記する:
  - 本来の到達: セグメント中の全フレームでボールが一度でもエリア内（弾道含む）。
  - 弾道を除いた到達: 最初のシュートより前のフレームのボール、または最初の
    シュート自体がエリア内（シュートなしは全フレーム）。
  主指標表の「エリア深度到達率」は縦位置のみ（ay >= halfL-16.5）の別指標。

留保（診断で定量化する）:
  セットプレーイベントの直前には、停止球の間ボールがセットプレーの地点へ置かれた
  フレームが含まれる（コーナーアーク等）。定義どおりイベント直前までを残すが、
  「ファイナルサード／エリア／ポケット／中央／エリア深度への到達が、その置かれた
  フレームで初めて成立した局面」の数を diagnostics.dead_ball_placement_check に出す。

母数: .fmlens 9試合（2029-08-26〜2029-10-24）。ノジマ保持局面を上記で分割した
  オープンプレー局面のうちファイナルサード到達局面が主母数。相手は対照。
出力: t07-open-play-recount-2026-12-10.json と、数字の変わる図2〜図4の再生成
  （unresolved-reports-2026-12-10/visuals/U-07-fig2/3/4.png を上書き）。
  図1は仮説の概念図で数字を含まないため再生成しない。
再実行: python3 t07-open-play-recount-2026-12-10.py（9試合の解析に数分）
"""
import bisect, collections, csv, json, math, pathlib, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
import build_cross_ledger as B  # noqa: E402  angle保持版（受け手の向きに必要）
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("LP", BASE / "long-possession-analysis.py")
LP = _ilu.module_from_spec(_spec); _spec.loader.exec_module(LP)

SHOT, PASS, CROSS = LP.SHOT_TYPES, LP.PASS_TYPES, LP.CROSS_TYPES
FK_BIT, CORNER_BIT = 16, 64
LANES = ("中央", "ハーフスペース", "ワイド")
LANES5 = ("左ワイド", "左ハーフスペース", "中央", "右ハーフスペース", "右ワイド")
METHODS = ("パス", "クロス", "コーナーキック", "運び・その他", "シュートの弾道")
LANE_RANK = {"中央": 0, "ハーフスペース": 1, "ワイド": 2}

DEFINITION = (
    "セットプレーで局面を切る方式。保持局面（seq_indices）の中に自チームのコーナーキック"
    "（flags bit6=64）またはFK（flags bit4=16、FK直接シュート含む）のイベントが現れた時点で"
    "局面を分割し、セットプレーイベントより前の部分だけをオープンプレー局面として残す。"
    "セットプレーから始まる部分（配球・流れ・こぼれ球を含み、次の保持交代＝相手のpossessionが現れるまで。"
    "possession=Noneが2秒を超えて seq_indices が局面を切っただけの継続局面も含む）は母数から除外し、"
    "局面の最初からセットプレーの場合は局面ごと除外する。相手側の対照集計にも同じ方式を適用する。"
    "スローイン・GK配球・キックオフは除外対象に含めない（ユーザーの言うセットプレーはコーナーとFK）。"
    "自陣・ミドルサードのFKでも同じく切り、その後の保持は次の保持交代まで母数に入らない。"
    "ファイナルサード到達・入口レーン・シュート/xG帰属は分割後セグメントで再計算する"
    "（xGはシュート1本ごとに累積xGの段差を対応付けた合計）。")


def lane_of(lx):
    return ("中央" if abs(lx) <= 9.16 else
            "ハーフスペース" if abs(lx) <= 20.16 else "ワイド")


def lane5_of(lx):
    ln = lane_of(lx)
    return "中央" if ln == "中央" else ("左" if lx > 0 else "右") + ln


def pct(n, d):
    return round(100 * n / d, 1) if d else None


def med(xs, nd=2):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), nd) if xs else None


def in_box(lx, ay, halfL):
    return ay >= halfL - 16.5 and abs(lx) <= 20.16


def region_of(lx, ay, halfL):
    if not in_box(lx, ay, halfL):
        return None
    return "ポケット" if abs(lx) > 9.16 else "中央エリア"


# ------------------------------------------------------------ 分割ロジック（再利用可）
def split_open_play(a, b, team_events):
    """保持局面 [a, b]（フレーム番号、両端含む）をセットプレーで切る。

    team_events: そのチームのイベント（'_i' にフレーム番号を持つもの、時刻順）。
    戻り値 dict:
      open_b    オープンプレー部分の最終フレーム（セットプレーがなければ b）。
                局面の最初からセットプレーなら a-1（＝残る部分なし）。
      setpiece  最初のセットプレーイベント（なければ None）
      kind      'コーナー' / 'FK' / None
    コーナー = flags bit6、FK = flags bit4（直接シュート含む）。両ビットが立てば
    コーナーを優先する（実データでは未発生。診断で確認する）。
    """
    sp = next((e for e in team_events
               if a <= e["_i"] <= b and (e["flags"] & (CORNER_BIT | FK_BIT))), None)
    if sp is None:
        return dict(open_b=b, setpiece=None, kind=None)
    return dict(open_b=sp["_i"] - 1, setpiece=sp,
                kind="コーナー" if (sp["flags"] & CORNER_BIT) else "FK")


def setpiece_exclusion_intervals(frames, team, team_events):
    """自チームの各セットプレーについて、除外区間 [イベント, 次の保持交代の直前] を作る。

    保持交代 = 相手の possession が1フレームでも現れること。前後半の境界でも終わる。
    seq_indices の None 2秒超による切断は保持交代ではないので、こぼれ球を拾い直した
    継続局面はこの区間の中に入る。戻り値は時刻順の (lo, hi, kind, event) のリスト
    （重なりはそのまま残し、判定側で最初の区間を採る）。
    """
    opp = "away" if team == "home" else "home"
    out = []
    for e in team_events:
        if not (e["flags"] & (CORNER_BIT | FK_BIT)):
            continue
        i = e["_i"]
        hi = i
        while (hi + 1 < len(frames) and frames[hi + 1]["per"] == frames[i]["per"]
               and frames[hi + 1]["poss"] != opp):
            hi += 1
        out.append((i, hi, "コーナー" if (e["flags"] & CORNER_BIT) else "FK", e))
    return out


def apply_setpiece_split(a, b, intervals):
    """保持局面 [a,b] に除外区間を適用する。

    局面の開始が除外区間の中なら局面ごと除外（セットプレー直後・こぼれ球の継続局面、
    または局面の最初からセットプレー）。区間が局面の途中で始まればその直前で切る。
    """
    for lo, hi, kind, e in intervals:
        if lo <= a <= hi:
            return dict(open_b=a - 1, setpiece=e, kind=kind,
                        cut_type=("局面の最初からセットプレー" if lo == a else
                                  "セットプレー後の継続局面（保持交代なし）"),
                        interval=[lo, hi])
        if a < lo <= b:
            return dict(open_b=lo - 1, setpiece=e, kind=kind,
                        cut_type="局面内のセットプレーで切断", interval=[lo, hi])
    return dict(open_b=b, setpiece=None, kind=None, cut_type=None, interval=None)


def assign_shot_xg(frames, events, team):
    """累積xGの段差をシュートへ1対1で帰属させる。診断も返す。"""
    key = "hxg" if team == "home" else "axg"
    steps = [(i, frames[i][key] - frames[i - 1][key])
             for i in range(1, len(frames)) if abs(frames[i][key] - frames[i - 1][key]) > 1e-9]
    shots = sorted((e for e in events if e["team"] == team and e["eventType"] in SHOT),
                   key=lambda e: e["_i"])
    diag = dict(shots=len(shots), xg_steps=len(steps), matched=0,
                delay_frames=[], step_before_shot=0, unmatched_steps=0,
                late_over_4s=0, late_over_4s_xg=0.0)
    for e in shots:
        e["_xg"] = 0.0
    if len(steps) == len(shots):
        pairs = list(zip(shots, steps))          # 時刻順の1対1
    else:                                        # 本数が合わない場合の貪欲対応
        pairs, used = [], set()
        for i, v in steps:
            cand = [e for e in shots if e["_i"] <= i and id(e) not in used]
            if cand:
                e = cand[-1]; used.add(id(e)); pairs.append((e, (i, v)))
            else:
                diag["unmatched_steps"] += 1
    for e, (i, v) in pairs:
        e["_xg"] = round(v, 4)
        diag["matched"] += 1
        diag["delay_frames"].append(i - e["_i"])
        if i < e["_i"]:
            diag["step_before_shot"] += 1
        if i - e["_i"] > 16:
            diag["late_over_4s"] += 1
            diag["late_over_4s_xg"] = round(diag["late_over_4s_xg"] + v, 4)
    return diag


# ------------------------------------------------------------ セグメントの特徴量
class Match:
    """1試合分のフレーム・イベント・座標変換を束ねる。"""

    def __init__(self, m):
        self.m = m
        self.frames, self.events = LP.prepare_frames(m)   # ノジマ基準座標
        self.noj = m["nojima"]
        self.opp = "away" if self.noj == "home" else "home"
        self.by_tick = {f["tick"]: i for i, f in enumerate(self.frames)}
        self.dts = [f["dt"] for f in self.frames]
        self.beleza = "ベレーザ" in m["opponent"]
        for e in self.events:
            e["_i"] = self.by_tick.get(e["tick"])
        self.events = sorted((e for e in self.events if e["_i"] is not None),
                             key=lambda e: (e["_i"], e["tick"]))
        self.xg_diag = {t: assign_shot_xg(self.frames, self.events, t)
                        for t in ("home", "away")}
        # raw（選手位置・angle）。LP.prepare_frames の後で ORIENT を張り直す
        raw, _ = B.parse(m["path"])
        self.raw = [f for f in raw if f["period"] < 3]
        B.ORIENT.clear()
        for period in (1, 2):
            ys = [p[5] for f in self.raw[::200] if f["period"] == period
                  for p in f["players"] if p[0] == 0 and p[4]]
            if ys:
                B.ORIENT[period] = -1 if sum(ys) / len(ys) > 0 else 1
        self.raw_by_tick = {f["tick"]: f for f in self.raw}
        self.sign = 1 if self.noj == "home" else -1

    def conv(self, period, x, y):
        """生座標 -> ノジマ攻撃方向基準。"""
        lx, ay = B.norm(period, x, y)
        return self.sign * lx, self.sign * ay

    def atk(self, team, period, x, y):
        """生座標 -> そのチームの攻撃方向基準。"""
        lx, ay = self.conv(period, x, y)
        s = 1 if team == self.noj else -1
        return s * lx, s * ay

    def team_events(self, team):
        return [e for e in self.events if e["team"] == team]


def segment_row(M, team, a, b, seq_id, cut_kind=None, seq_b=None):
    """セグメント [a,b] の特徴量。ファイナルサードへ届かなければ ft=False で返す。"""
    frames = M.frames
    sgn = 1 if team == M.noj else -1
    halfL = frames[a]["halfL"]
    coords = [(sgn * frames[k]["blx"], sgn * frames[k]["bay"]) for k in range(a, b + 1)]
    ev = [e for e in M.events if e["team"] == team and a <= e["_i"] <= b]
    shots = [e for e in ev if e["eventType"] in SHOT]
    xkey = "hxg" if team == "home" else "axg"
    j4 = min(bisect.bisect_left(M.dts, frames[b]["dt"] + 16), len(frames) - 1)
    if cut_kind:                       # 切り取った場合はセットプレー直前で頭打ち
        j4 = b
    row = dict(
        match=f'{M.m["date"]} {M.m["opponent"]}', date=M.m["date"],
        opponent=M.m["opponent"], beleza=M.beleza, team=team, seq_id=seq_id,
        a=a, b=b, cut_kind=cut_kind,
        dur_s=round((frames[b]["dt"] - frames[a]["dt"]) / 4, 2),
        minute=round(frames[a]["dt"] / 240, 1), halfL=halfL,
        n_events=len(ev), shots=len(shots),
        shot_frames=[e["_i"] for e in shots],
        xg=round(sum(e.get("_xg", 0.0) for e in shots), 4),
        xg_cumulative_window=round(max(0.0, frames[j4][xkey] - frames[a][xkey]), 4),
        crosses=sum(1 for e in ev if e["eventType"] in CROSS),
        passes=sum(1 for e in ev if e["eventType"] in PASS),
    )
    entry_rel = next((i for i, (_, ay) in enumerate(coords) if ay > halfL / 3), None)
    # 従来母数（enrich の arrive_ft かつ ft_lm["0"]）と同じ適格条件を残す。
    # 後半開始直後に displayTick が巻き戻る局面（9試合でノジマ1・相手2）は
    # 入口の displayTick が局面終了より大きく、従来も母数外だった。
    row["ft"] = bool(entry_rel is not None
                     and frames[a + entry_rel]["dt"] <= frames[seq_b if seq_b is not None else b]["dt"])
    row["clock_anomaly"] = bool(entry_rel is not None and not row["ft"])
    if not row["ft"]:
        entry_rel = None
    if entry_rel is None:
        return row
    entry_k = a + entry_rel
    elx, eay = coords[entry_rel]
    row.update(entry_k=entry_k, entry_lx=elx, entry_ay=eay,
               lane=lane_of(elx), lane5=lane5_of(elx),
               entry_side="左" if elx > 0 else "右")
    after = coords[entry_rel:]
    min_abs = min(abs(x) for x, _ in after)
    row.update(
        inward=LANE_RANK[lane_of(min_abs)] < LANE_RANK[row["lane"]],
        central_reach=min_abs <= 9.16,
        box_depth_reach=max(y for _, y in after) >= halfL - 16.5,
    )
    # エリア／ポケット（本来の定義＝弾道含む、セグメント全体）
    regs = [region_of(x, y, halfL) for x, y in coords]
    pocket_entries = sum(1 for i, r in enumerate(regs)
                         if r == "ポケット" and (i == 0 or regs[i - 1] != "ポケット"))
    dwell = sum(min(frames[a + i + 1]["dt"] - frames[a + i]["dt"], 8) / 4
                for i, r in enumerate(regs) if r == "ポケット" and i < len(regs) - 1)
    box_rel = next((i for i, r in enumerate(regs) if r is not None), None)
    row.update(
        box=box_rel is not None, box_k=(a + box_rel) if box_rel is not None else None,
        pocket=pocket_entries > 0, pocket_entries=pocket_entries,
        pocket_left=any(r == "ポケット" and coords[i][0] > 0 for i, r in enumerate(regs)),
        pocket_right=any(r == "ポケット" and coords[i][0] < 0 for i, r in enumerate(regs)),
        central_box=any(r == "中央エリア" for r in regs),
        first_box_region=regs[box_rel] if box_rel is not None else None,
        pocket_dwell_s=round(dwell, 2),
    )
    # 弾道を除いた到達（最初のシュートより前、または最初のシュート自体がエリア内）
    fs = shots[0] if shots else None
    end_rel = (fs["_i"] - a) if fs else len(coords)
    fs_box = fs_pocket = False
    if fs:
        slx, say = M.atk(team, frames[fs["_i"]]["per"], fs["lat"], fs["lon"])
        fs_box = in_box(slx, say, halfL)
        fs_pocket = fs_box and abs(slx) > 9.16
    row.update(
        box_excl_flight=any(r is not None for r in regs[:end_rel]) or fs_box,
        pocket_excl_flight=any(r == "ポケット" for r in regs[:end_rel]) or fs_pocket,
        first_shot_in_box=fs_box if fs else None,
    )
    # 入口後の最初の供給イベント（パス／クロス／シュート。-0.3秒の許容は従来どおり）
    entry_dt = frames[entry_k]["dt"]
    first, cross_any = None, False
    for e in ev:
        el = (frames[e["_i"]]["dt"] - entry_dt) / 4
        if el < -0.3:
            continue
        if e["eventType"] in CROSS:
            cross_any = True
        if first is None and e["eventType"] in SHOT + PASS + CROSS:
            kind = ("クロス" if e["eventType"] in CROSS else
                    "シュート" if e["eventType"] in SHOT else "パス")
            first = (kind, el, e)
    row.update(
        first_kind=first[0] if first else "供給イベントなし",
        first_el_s=round(first[1], 2) if first else None,
        immediate_cross=bool(first and first[0] == "クロス" and first[1] <= 5.0),
        delayed_cross=bool(first and first[0] == "クロス" and first[1] > 5.0),
        cross_any=cross_any,
        _first_event=first[2] if first else None,
    )
    return row


def add_receiver_features(M, row):
    """入口時点のハーフスペース受け手と、出口の作られ方（ノジマのみ）。"""
    frames, noj, opp = M.frames, M.noj, M.opp
    a, b, entry_k, halfL = row["a"], row["b"], row["entry_k"], row["halfL"]
    ef = frames[entry_k]
    rf = M.raw_by_tick.get(ef["tick"])
    if rf is None:
        row["receiver_missing"] = True
        return row

    def facing_fwd(period, ang):
        if ang is None or ang >= 361:
            return None
        s = B.ORIENT.get(period, -1 if period == 1 else 1)
        vy = s * math.cos(math.radians(ang))
        if noj != "home":
            vy = -vy
        return math.degrees(math.acos(max(-1.0, min(1.0, vy)))) <= 45

    gk_slot = 0 if noj == "home" else 18
    mates, opps = [], []
    for p in rf["players"]:
        if not p[4]:
            continue
        lx, ay = M.conv(rf["period"], p[3], p[5])
        rec = dict(pid=p[1], slot=p[0], lx=lx, ay=ay,
                   fwd=facing_fwd(rf["period"], p[6] if len(p) > 6 else 361))
        (mates if p[2] == noj else opps).append(rec)
    ball = (ef["blx"], ef["bay"])
    mates.sort(key=lambda r: math.hypot(r["lx"] - ball[0], r["ay"] - ball[1]))
    carrier_pid = mates[0]["pid"] if mates else None

    def hs_receivers(slack):
        out = []
        for r in mates:
            if r["slot"] == gk_slot or r["pid"] == carrier_pid:
                continue
            if 9.16 < abs(r["lx"]) <= 20.16 and r["ay"] > halfL / 3 - slack:
                nd = min((math.hypot(o["lx"] - r["lx"], o["ay"] - r["ay"]) for o in opps),
                         default=None)
                out.append(dict(pid=r["pid"], lx=r["lx"], ay=r["ay"],
                                nearest_opp=nd, fwd=r["fwd"]))
        return out

    hs0, hs5 = hs_receivers(0), hs_receivers(5)

    def hs_reached(k_from, k_to):
        return any(9.16 < abs(frames[k]["blx"]) <= 20.16 and frames[k]["bay"] > halfL / 3
                   for k in range(k_from, min(k_to, b) + 1))

    k5 = entry_k
    while k5 + 1 <= b and frames[k5 + 1]["dt"] - ef["dt"] <= 20:
        k5 += 1
    hs_pids = {r["pid"] for r in hs0}
    first_pass_to_hs = None
    for e in M.events:
        if e["team"] == noj and entry_k <= e["_i"] <= k5 and e["eventType"] in PASS:
            first_pass_to_hs = (e["receiverId"] in hs_pids) if hs_pids else False
            break
    k_pre = entry_k
    while k_pre - 1 >= a and frames[entry_k]["dt"] - frames[k_pre - 1]["dt"] <= 20:
        k_pre -= 1
    crossed_by_pass = False
    for e in M.events:
        if (e["team"] == noj and max(a, entry_k - 40) <= e["_i"] <= entry_k
                and e["eventType"] in PASS + CROSS and e["traj"]):
            _, eay = M.conv(ef["per"], e["traj"][-1][0], e["traj"][-1][1])
            if eay > halfL / 3:
                crossed_by_pass = True

    def band_n(team_list, gk):
        return sum(1 for r in team_list
                   if 9.16 < abs(r["lx"]) <= 20.16 and abs(r["ay"] - halfL / 3) <= 10
                   and r["slot"] != gk)

    row.update(
        hs_present=len(hs0) > 0, hs_n=len(hs0), hs5_present=len(hs5) > 0,
        hs_open=any(r["nearest_opp"] is not None and r["nearest_opp"] >= 3 for r in hs0),
        hs_fwd=any(r["fwd"] for r in hs0 if r["fwd"] is not None),
        hs_in_5s=hs_reached(entry_k, k5), hs_in_phase=hs_reached(entry_k, b),
        first_pass_to_hs=first_pass_to_hs,
        pre_lane=lane_of(frames[k_pre]["blx"]),
        pre_seconds=round((frames[entry_k]["dt"] - frames[k_pre]["dt"]) / 4, 2),
        crossed_by_pass=crossed_by_pass,
        band_opp_hs=band_n(opps, 0 if opp == "home" else 18),
        band_mate_hs=band_n(mates, gk_slot),
    )
    return row


def add_box_entry_features(M, row):
    """最初のエリア進入の仕方・選手・進入先（ノジマのみ）。"""
    if not row.get("box"):
        return row
    frames, noj = M.frames, M.noj
    bf = frames[row["box_k"]]
    row["box_region"] = ("左ポケット" if bf["blx"] > 9.16 else
                         "右ポケット" if bf["blx"] < -9.16 else "中央エリア")
    row["seconds_to_box"] = max(0.0, (bf["dt"] - frames[row["entry_k"]]["dt"]) / 4)
    row["box_blx"], row["box_bay"] = bf["blx"], bf["bay"]
    active = [e for e in M.events
              if e["team"] == noj
              and e["tick"] <= bf["tick"] <= e["completionTick"]
              and e["completionTick"] > e["tick"]
              and e["eventType"] in PASS + CROSS + SHOT]
    e = max(active, key=lambda e: e["tick"]) if active else None
    row["box_event_flags"] = e["flags"] if e else None
    # 供給が局面開始前に蹴られていた分（従来集計も制限していなかった。診断用）
    row["box_event_started_before_segment"] = bool(e and e["_i"] < row["a"])
    if e is None:
        row["method"] = "運び・その他"
        rf = M.raw_by_tick.get(bf["tick"])
        best = None
        if rf is not None:
            for p in rf["players"]:
                if not p[4] or p[2] != noj:
                    continue
                lx, ay = M.conv(rf["period"], p[3], p[5])
                d = math.hypot(lx - bf["blx"], ay - bf["bay"])
                if best is None or d < best[1]:
                    best = (p[1], d)
        row["player_pid"] = best[0] if best else None
        row["carrier_dist_m"] = round(best[1], 2) if best else None
        row["supplier_pid"] = None
    elif e["eventType"] in SHOT:
        row["method"] = "シュートの弾道"
        row["player_pid"] = None
        row["supplier_pid"] = e["playerId"]
    else:
        if e["eventType"] in CROSS:
            row["method"] = "コーナーキック" if (e["flags"] & CORNER_BIT) else "クロス"
        else:
            row["method"] = "パス"
        row["supplier_pid"] = e["playerId"]
        row["player_pid"] = e["receiverId"] if e["receiverSlot"] != 255 else None
        row["no_receiver"] = e["receiverSlot"] == 255
    return row


def first_cross_detail(M, row, id2name_ledger):
    e = row.get("_first_event")
    if not e or row["first_kind"] != "クロス":
        return None
    frames = M.frames
    k, f, halfL = e["_i"], frames[e["_i"]], row["halfL"]
    klx, kay = M.conv(f["per"], e["lat"], e["lon"])
    elx, eay = (M.conv(f["per"], e["traj"][-1][0], e["traj"][-1][1])
                if e["traj"] else (klx, kay))
    ei = row["entry_k"]
    seg = frames[min(ei, k):max(ei, k) + 1]
    corner, fk = bool(e["flags"] & CORNER_BIT), bool(e["flags"] & FK_BIT)
    kick_lane = lane_of(klx)
    cat = ("セットプレー（コーナー／FK）" if (corner or fk) else
           "入口の後にボールが大外へ出てからクロス" if kick_lane == "ワイド" else
           "ハーフスペース／中央から直接クロス判定")
    return dict(
        date=row["date"], opponent=row["opponent"], minute=round(f["dt"] / 240, 1),
        entry_lane=row["lane"], entry_lane5=row["lane5"], entry_lx=row["entry_lx"],
        entry_depth_m=round(halfL - row["entry_ay"], 1),
        sec_after_entry=row["first_el_s"], immediate=row["first_el_s"] <= 5.0,
        event_type=e["eventType"], flags=e["flags"], corner=corner, fk=fk,
        player=id2name_ledger.get(e["playerId"], ""),
        kick_lane=kick_lane, kick_lane5=lane5_of(klx), kick_lx=round(klx, 2),
        kick_width_m=round(abs(klx), 2), kick_depth_m=round(halfL - kay, 1),
        kick_in_box=in_box(klx, kay, halfL),
        kick_third=("ファイナルサード" if kay > halfL / 3 else
                    "ミドルサード" if kay >= -halfL / 3 else "自陣サード"),
        end_lx=round(elx, 2), end_depth_m=round(halfL - eay, 1),
        end_in_box=bool(eay >= halfL - 16.5 and abs(elx) <= 20.16),
        dist_m=round(math.hypot(elx - klx, eay - kay), 1),
        completed=e["receiverSlot"] != 255,
        max_abs_lx_entry_to_kick=max((abs(x["blx"]) for x in seg), default=None),
        ball_lx_at_kick_frame=f["blx"], category=cat)


# ------------------------------------------------------------ 全試合の処理
ledger_rows = list(csv.DictReader(
    (BASE / "data/2029-30/cross-ledger/cross-ledger.csv").open(encoding="utf-8")))
id2name_ledger = {int(r["player_id"]): r["player"] for r in ledger_rows if r["player"]}

rows = {"old": {"ノジマ": [], "相手": []}, "new": {"ノジマ": [], "相手": []}}
seq_records = {"ノジマ": [], "相手": []}     # 全保持局面（分割の記録）
shot_records, cross_records = [], []
id2name = {}
xg_diags, placement_checks = [], []
goal_check = collections.Counter()

for m in B.collect_matches():
    M = Match(m)
    frames = M.frames
    if m["date"] == "2029-10-24":
        slot_names = B.player_names()
        for f in M.raw:
            for p in f["players"]:
                if p[2] == M.noj and p[0] in slot_names:
                    id2name[p[1]] = slot_names[p[0]]
    for t, d in M.xg_diag.items():
        xg_diags.append(dict(date=m["date"], team="ノジマ" if t == M.noj else "相手",
                             shots=d["shots"], xg_steps=d["xg_steps"],
                             matched=d["matched"], unmatched_steps=d["unmatched_steps"],
                             step_before_shot=d["step_before_shot"],
                             delay_frames_max=max(d["delay_frames"], default=None),
                             delay_frames_median=med(d["delay_frames"], 1),
                             late_over_4s=d["late_over_4s"],
                             late_over_4s_xg=d["late_over_4s_xg"]))
    # シュート種別1＝得点かの確認（得点の段差と種別1の本数）
    for t, gk in (("home", "hg"), ("away", "ag")):
        goal_check["goals_steps"] += sum(
            1 for i in range(1, len(frames)) if frames[i][gk] != frames[i - 1][gk])
        goal_check["type1_shots"] += sum(
            1 for e in M.events if e["team"] == t and e["eventType"] == 1)

    seqs_by_team, intervals_by_team = {}, {}
    for label, team in (("ノジマ", M.noj), ("相手", M.opp)):
        sgn = 1 if team == M.noj else -1
        tev = M.team_events(team)
        intervals = setpiece_exclusion_intervals(frames, team, tev)
        intervals_by_team[team] = intervals
        lst = []
        for n, (a, b) in enumerate(LP.seq_indices(frames, team)):
            sid = f'{m["date"]}-{label}-{n}'
            sp = apply_setpiece_split(a, b, intervals)
            rec = dict(seq_id=sid, date=m["date"], opponent=m["opponent"],
                       beleza=M.beleza, label=label, team=team, a=a, b=b,
                       open_b=sp["open_b"], cut_kind=sp["kind"],
                       cut_type=sp["cut_type"], exclusion_interval=sp["interval"],
                       sp_frame=sp["setpiece"]["_i"] if sp["setpiece"] else None,
                       sp_event_type=sp["setpiece"]["eventType"] if sp["setpiece"] else None,
                       sp_flags=sp["setpiece"]["flags"] if sp["setpiece"] else None,
                       n_setpieces_in_seq=sum(
                           1 for e in tev if a <= e["_i"] <= b
                           and e["flags"] & (CORNER_BIT | FK_BIT)))
            if sp["setpiece"]:
                k = sp["setpiece"]["_i"]
                lx, ay = sgn * frames[k]["blx"], sgn * frames[k]["bay"]
                halfL = frames[a]["halfL"]
                rec.update(
                    sp_lx=round(lx, 2), sp_ay=round(ay, 2),
                    sp_third=("ファイナルサード" if ay > halfL / 3 else
                              "ミドルサード" if ay >= -halfL / 3 else "自陣サード"),
                    sp_minute=round(frames[k]["dt"] / 240, 1),
                    excluded_seconds=round((frames[b]["dt"] - frames[max(k, a)]["dt"]) / 4, 1),
                    seconds_from_setpiece_to_seq_start=round((frames[a]["dt"] - frames[k]["dt"]) / 4, 1),
                    open_seconds=(round((frames[sp["open_b"]]["dt"] - frames[a]["dt"]) / 4, 1)
                                  if sp["open_b"] >= a else 0.0),
                    sp_direct_shot=sp["setpiece"]["eventType"] in SHOT)
            lst.append(rec)
            seq_records[label].append(rec)

            for ver, (sa, sb, cut) in (("old", (a, b, None)),
                                       ("new", (a, sp["open_b"], sp["kind"]))):
                if sb < sa:
                    rec[f"{ver}_ft"] = False
                    continue
                r = segment_row(M, team, sa, sb, sid, cut if ver == "new" else None, seq_b=b)
                rec[f"{ver}_ft"] = r["ft"]
                rec[f"{ver}_lane"] = r.get("lane")
                if not r["ft"]:
                    continue
                if label == "ノジマ":
                    add_receiver_features(M, r)
                    add_box_entry_features(M, r)
                    r["first_cross"] = first_cross_detail(M, r, id2name_ledger)
                r.pop("_first_event", None)
                rows[ver][label].append(r)

            # 停止球の置き直しフレームで初めて到達が成立していないか
            if sp["setpiece"] and sp["open_b"] >= a and sp["cut_type"] == "局面内のセットプレーで切断":
                k = sp["setpiece"]["_i"]
                spot = (frames[k]["blx"], frames[k]["bay"])
                j = sp["open_b"]
                while j >= a and (frames[j]["blx"], frames[j]["bay"]) == spot:
                    j -= 1
                placed_from = j + 1
                if placed_from <= sp["open_b"]:
                    halfL = frames[a]["halfL"]

                    def feats(lo, hi):
                        cs = [(sgn * frames[t]["blx"], sgn * frames[t]["bay"])
                              for t in range(lo, hi + 1)]
                        return dict(
                            ft=any(y > halfL / 3 for _, y in cs),
                            box=any(in_box(x, y, halfL) for x, y in cs),
                            pocket=any(region_of(x, y, halfL) == "ポケット" for x, y in cs),
                            central=any(abs(x) <= 9.16 and y > halfL / 3 for x, y in cs),
                            box_depth=any(y >= halfL - 16.5 for _, y in cs))
                    before = feats(a, placed_from - 1) if placed_from > a else dict.fromkeys(
                        ("ft", "box", "pocket", "central", "box_depth"), False)
                    whole = feats(a, sp["open_b"])
                    placement_checks.append(dict(
                        seq_id=sid, label=label, kind=sp["kind"],
                        placed_frames=sp["open_b"] - placed_from + 1,
                        only_by_placement={kk: bool(whole[kk] and not before[kk])
                                           for kk in whole},
                        open_events_before_sp=sum(1 for e in tev
                                                  if a <= e["_i"] <= sp["open_b"])))
        seqs_by_team[team] = lst

    # シュート・クロスの帰属（旧15秒ラベルと、新しい分割での扱い）
    setpieces = []
    for e in M.events:
        if e["flags"] & CORNER_BIT:
            setpieces.append((e["_i"], e["team"], "コーナー"))
        elif e["flags"] & FK_BIT and e["eventType"] not in SHOT:
            setpieces.append((e["_i"], e["team"], "FK"))
    for e in M.events:
        if e["eventType"] not in SHOT + CROSS:
            continue
        i, team = e["_i"], e["team"]
        label = "ノジマ" if team == M.noj else "相手"
        sgn = 1 if team == M.noj else -1
        f = frames[i]
        halfL = f["halfL"]
        lx, ay = M.atk(team, f["per"], e["lat"], e["lon"])
        seq = next((s for s in seqs_by_team[team] if s["a"] <= i <= s["b"]), None)
        gap_iv = next(((lo, hi, kk) for lo, hi, kk, _ in intervals_by_team[team]
                       if lo <= i <= hi), None)
        if seq is None and gap_iv:
            status, reason = "セットプレー以降（除外）", gap_iv[2]
        elif seq is None:
            status, reason = "保持局面の外", None
        elif i <= seq["open_b"]:
            status, reason = "オープンプレー", None
        else:
            status, reason = "セットプレー以降（除外）", seq["cut_kind"]
        if e["flags"] & FK_BIT and e["eventType"] in SHOT:
            old_play = "FK直接"
        else:
            prior = [(j, kk) for j, t, kk in setpieces
                     if t == team and 0 <= i - j <= 60 and frames[j]["per"] == f["per"]]
            old_play = (max(prior)[1] + "流れ") if prior else "オープンプレー"
        base = dict(
            date=m["date"], opponent=m["opponent"], beleza=M.beleza, team=label,
            minute=round(f["dt"] / 240, 1), type=e["eventType"], flags=e["flags"],
            lx=round(lx, 2), ay=round(ay, 2), dist_goal_line=round(halfL - ay, 2),
            lane=lane_of(lx), lane5=lane5_of(lx), in_box=in_box(lx, ay, halfL),
            old_play_15s=old_play, new_status=status, excluded_reason=reason,
            seq_id=seq["seq_id"] if seq else None,
            seq_old_ft=bool(seq and seq.get("old_ft")),
            seq_new_ft=bool(seq and seq.get("new_ft")),
            seconds_since_setpiece=(
                round((f["dt"] - frames[seq["sp_frame"]]["dt"]) / 4, 1)
                if seq and seq["sp_frame"] is not None and status.startswith("セット")
                else round((f["dt"] - frames[gap_iv[0]]["dt"]) / 4, 1)
                if gap_iv and status.startswith("セット") else None),
            player=id2name_ledger.get(e["playerId"], ""),
            completed=e["receiverSlot"] != 255)
        if e["eventType"] in CROSS:
            cross_records.append(base)
            continue
        base.update(xg=e.get("_xg", 0.0), goal=e["eventType"] == 1, frame=i)
        for ver, (lo, hi) in (("old", (seq["a"], seq["b"]) if seq else (None, None)),
                              ("new", (seq["a"], seq["open_b"]) if seq and seq["open_b"] >= seq["a"]
                               else (None, None))):
            if lo is None or not (lo <= i <= hi):
                base[f"{ver}_in_segment"] = False
                continue
            def bb(k):
                return in_box(sgn * frames[k]["blx"], sgn * frames[k]["bay"], halfL)
            before = [k for k in range(lo, i) if bb(k)]
            at_after = [k for k in range(i, hi + 1) if bb(k)]
            base.update(
                **{f"{ver}_in_segment": True,
                   f"{ver}_box_any": bool(before or at_after),
                   f"{ver}_box_before_shot": bool(before),
                   f"{ver}_box_only_from_shot_frame": bool(at_after and not before),
                   f"{ver}_first_box_rel_s": (round((frames[(before or at_after)[0]]["dt"]
                                                     - f["dt"]) / 4, 2)
                                              if (before or at_after) else None)})
        shot_records.append(base)

# 選手名の解決（浦和戦のメンバー表。従来集計と同一）
for ver in rows:
    for r in rows[ver]["ノジマ"]:
        if r.get("box"):
            r["player"] = ("シュート（選手進入なし）" if r["method"] == "シュートの弾道" else
                           "受け手なし（未完了等）" if r.get("player_pid") is None else
                           id2name.get(r["player_pid"], "未同定"))
            r["supplier"] = (id2name.get(r["supplier_pid"], "未同定")
                             if r.get("supplier_pid") else None)


# ------------------------------------------------------------ 集計
def agg_basic(rs):
    n = len(rs)
    inward_den = [r for r in rs if r["lane"] != "中央"]
    return dict(
        n=n, shot_phases=sum(r["shots"] > 0 for r in rs),
        shots=sum(r["shots"] for r in rs),
        shot_pct=pct(sum(r["shots"] > 0 for r in rs), n),
        xg_total=round(sum(r["xg"] for r in rs), 3),
        xg_per=round(sum(r["xg"] for r in rs) / n, 4) if n else None,
        xg_cumulative_window_total=round(sum(r["xg_cumulative_window"] for r in rs), 3),
        inward_n=len(inward_den),
        inward_phases=sum(r["inward"] for r in inward_den),
        inward_pct=pct(sum(r["inward"] for r in inward_den), len(inward_den)),
        central_reach_phases=sum(r["central_reach"] for r in rs),
        central_reach_pct=pct(sum(r["central_reach"] for r in rs), n),
        box_depth_phases=sum(r["box_depth_reach"] for r in rs),
        box_depth_reach_pct=pct(sum(r["box_depth_reach"] for r in rs), n),
        box_phases=sum(r["box"] for r in rs), box_rate_pct=pct(sum(r["box"] for r in rs), n),
        box_excl_flight_phases=sum(r["box_excl_flight"] for r in rs),
        box_excl_flight_pct=pct(sum(r["box_excl_flight"] for r in rs), n))


def agg_receiver(rs):
    n = len(rs)
    d = agg_basic(rs)
    d.update(
        hs_present_n=sum(r["hs_present"] for r in rs),
        hs_present_pct=pct(sum(r["hs_present"] for r in rs), n),
        hs5_present_n=sum(r["hs5_present"] for r in rs),
        hs5_present_pct=pct(sum(r["hs5_present"] for r in rs), n),
        hs_open_n=sum(r["hs_open"] for r in rs), hs_open_pct=pct(sum(r["hs_open"] for r in rs), n),
        hs_fwd_n=sum(r["hs_fwd"] for r in rs), hs_fwd_pct=pct(sum(r["hs_fwd"] for r in rs), n),
        hs_in_5s_n=sum(r["hs_in_5s"] for r in rs), hs_in_5s_pct=pct(sum(r["hs_in_5s"] for r in rs), n),
        hs_in_phase_n=sum(r["hs_in_phase"] for r in rs),
        hs_in_phase_pct=pct(sum(r["hs_in_phase"] for r in rs), n))
    return d


def exit_agg(rs):
    return dict(
        n=len(rs), agg=agg_receiver(rs),
        pre_lane_5s={ln: sum(r["pre_lane"] == ln for r in rs) for ln in LANES},
        pre_lane_5s_pct={ln: pct(sum(r["pre_lane"] == ln for r in rs), len(rs)) for ln in LANES},
        crossed_by_pass_n=sum(r["crossed_by_pass"] for r in rs),
        crossed_by_pass_pct=pct(sum(r["crossed_by_pass"] for r in rs), len(rs)),
        band_opp_hs_median=med([r["band_opp_hs"] for r in rs], 1),
        band_mate_hs_median=med([r["band_mate_hs"] for r in rs], 1),
        band_opp_hs_mean=round(statistics.mean([r["band_opp_hs"] for r in rs]), 2) if rs else None,
        band_mate_hs_mean=round(statistics.mean([r["band_mate_hs"] for r in rs]), 2) if rs else None,
        hs_present_pct=pct(sum(r["hs_present"] for r in rs), len(rs)))


def phase_agg(rs):
    n = len(rs)
    return dict(n=n, shot_phases=sum(r["shots"] > 0 for r in rs),
                shots=sum(r["shots"] for r in rs),
                shot_pct=pct(sum(r["shots"] > 0 for r in rs), n),
                xg_total=round(sum(r["xg"] for r in rs), 3),
                xg_per=round(sum(r["xg"] for r in rs) / n, 4) if n else None)


def pocket_tables(rs):
    box = [r for r in rs if r["box"]]
    pocket = [r for r in rs if r["pocket"]]
    nb = [r for r in rs if not r["beleza"]]
    box_nb = [r for r in nb if r["box"]]
    pocket_nb = [r for r in nb if r["pocket"]]
    per_match = []
    for date in sorted({r["date"] for r in rs}):
        ms = [r for r in rs if r["date"] == date]
        per_match.append(dict(match=ms[0]["match"], ft_phases=len(ms),
                              box=sum(r["box"] for r in ms),
                              pocket_phases=sum(r["pocket"] for r in ms),
                              pocket_entries=sum(r["pocket_entries"] for r in ms),
                              central_box_phases=sum(r["central_box"] for r in ms),
                              shots=sum(r["shots"] for r in ms),
                              xg_total=round(sum(r["xg"] for r in ms), 3)))
    return dict(
        ft_phases=phase_agg(rs), box_phases=phase_agg(box),
        pocket_phases=phase_agg(pocket),
        box_without_pocket=phase_agg([r for r in box if not r["pocket"]]),
        central_box_only=phase_agg([r for r in box if r["central_box"] and not r["pocket"]]),
        no_box=phase_agg([r for r in rs if not r["box"]]),
        box_excl_flight=phase_agg([r for r in rs if r["box_excl_flight"]]),
        no_box_excl_flight=phase_agg([r for r in rs if not r["box_excl_flight"]]),
        pocket_excl_flight=phase_agg([r for r in rs if r["pocket_excl_flight"]]),
        pocket_only_by_shot_flight=sum(r["pocket"] and not r["pocket_excl_flight"] for r in rs),
        box_only_by_shot_flight=sum(r["box"] and not r["box_excl_flight"] for r in rs),
        pocket_share_of_ft_pct=pct(len(pocket), len(rs)),
        pocket_share_of_box_pct=pct(len(pocket), len(box)),
        pocket_excl_flight_share_of_ft_pct=pct(sum(r["pocket_excl_flight"] for r in rs), len(rs)),
        pocket_excl_flight_share_of_box_excl_flight_pct=pct(
            sum(r["pocket_excl_flight"] for r in rs), sum(r["box_excl_flight"] for r in rs)),
        pocket_entries_total=sum(r["pocket_entries"] for r in rs),
        pocket_entries_per_ft_phase=round(sum(r["pocket_entries"] for r in rs) / len(rs), 3) if rs else None,
        pocket_entries_per_pocket_phase=(round(sum(r["pocket_entries"] for r in pocket) / len(pocket), 3)
                                         if pocket else None),
        pocket_left_phases=sum(r["pocket_left"] for r in rs),
        pocket_right_phases=sum(r["pocket_right"] for r in rs),
        pocket_both_sides_phases=sum(r["pocket_left"] and r["pocket_right"] for r in rs),
        first_box_via_pocket=sum(r["first_box_region"] == "ポケット" for r in rs),
        first_box_via_central=sum(r["first_box_region"] == "中央エリア" for r in rs),
        pocket_dwell_s_total=round(sum(r["pocket_dwell_s"] for r in rs), 1),
        pocket_dwell_s_per_pocket_phase=(round(sum(r["pocket_dwell_s"] for r in pocket) / len(pocket), 2)
                                         if pocket else None),
        no_beleza=dict(ft=phase_agg(nb), box=phase_agg(box_nb), pocket=phase_agg(pocket_nb),
                       box_without_pocket=phase_agg([r for r in box_nb if not r["pocket"]]),
                       pocket_share_of_box_pct=pct(len(pocket_nb), len(box_nb)),
                       pocket_share_of_ft_pct=pct(len(pocket_nb), len(nb))),
        per_match=per_match)


def box_entry_tables(rs):
    box = [r for r in rs if r["box"]]

    def lane_agg(lane, key="lane"):
        sub = [r for r in rs if r[key] == lane]
        bs = [r for r in sub if r["box"]]
        nb = [r for r in sub if not r["beleza"]]
        controlled = [r for r in bs if r["method"] != "シュートの弾道"
                      and r.get("player_pid") is not None]
        return dict(
            ft_phases=len(sub), box_phases=len(bs),
            share_of_box_pct=pct(len(bs), len(box)),
            box_rate_pct=pct(len(bs), len(sub)),
            box_rate_no_beleza_pct=pct(sum(r["box"] for r in nb), len(nb)),
            ft_no_beleza=len(nb), box_no_beleza=sum(r["box"] for r in nb),
            xg_per_ft_no_beleza=round(sum(r["xg"] for r in nb) / len(nb), 4) if nb else None,
            box_excl_flight_phases=sum(r["box_excl_flight"] for r in sub),
            box_excl_flight_rate_pct=pct(sum(r["box_excl_flight"] for r in sub), len(sub)),
            depth_only_rate_pct=pct(sum(r["box_depth_reach"] for r in sub), len(sub)),
            methods={mm: dict(n=sum(r["method"] == mm for r in bs),
                              pct=pct(sum(r["method"] == mm for r in bs), len(bs)))
                     for mm in METHODS},
            no_receiver_supply_n=sum(bool(r.get("no_receiver")) for r in bs),
            no_receiver_by_method={mm: sum(r["method"] == mm and bool(r.get("no_receiver"))
                                           for r in bs) for mm in METHODS},
            controlled_entry_n=len(controlled),
            controlled_entry_pct=pct(len(controlled), len(bs)),
            box_regions={g: dict(n=sum(r["box_region"] == g for r in bs),
                                 pct=pct(sum(r["box_region"] == g for r in bs), len(bs)))
                         for g in ("左ポケット", "中央エリア", "右ポケット")},
            median_seconds_to_box=med([r["seconds_to_box"] for r in bs], 1),
            within_5s_pct=pct(sum(r["seconds_to_box"] <= 5 for r in bs), len(bs)),
            xg_per_ft=round(sum(r["xg"] for r in sub) / len(sub), 4) if sub else None,
            xg_total=round(sum(r["xg"] for r in sub), 3),
            xg_share_pct=pct(round(sum(r["xg"] for r in sub), 4),
                             round(sum(r["xg"] for r in rs), 4)) if rs else None,
            xg_total_box=round(sum(r["xg"] for r in bs), 3),
            shot_phases_ft=sum(r["shots"] > 0 for r in sub),
            shot_pct_of_ft=pct(sum(r["shots"] > 0 for r in sub), len(sub)),
            shot_phases_box=sum(r["shots"] > 0 for r in bs),
            shot_pct_of_box=pct(sum(r["shots"] > 0 for r in bs), len(bs)),
            shots_box=sum(r["shots"] for r in bs),
            xg_per_box=round(sum(r["xg"] for r in bs) / len(bs), 4) if bs else None,
            entry_sides={sd: dict(ft=sum(r["entry_side"] == sd for r in sub),
                                  box=sum(r["entry_side"] == sd for r in bs))
                         for sd in ("左", "右")},
            players=collections.Counter(r["player"] for r in bs).most_common())

    players = []
    for name, n in collections.Counter(r["player"] for r in box).most_common():
        sub = [r for r in box if r["player"] == name]
        players.append(dict(
            player=name, n=n, share_pct=pct(n, len(box)),
            by_lane={ln: sum(r["lane"] == ln for r in sub) for ln in LANES},
            by_lane5={ln: sum(r["lane5"] == ln for r in sub) for ln in LANES5},
            by_method={mm: sum(r["method"] == mm for r in sub) for mm in METHODS
                       if sum(r["method"] == mm for r in sub)},
            by_region={g: sum(r["box_region"] == g for r in sub)
                       for g in ("左ポケット", "中央エリア", "右ポケット")}))
    suppliers = []
    for name, n in collections.Counter(r["supplier"] for r in box if r.get("supplier")).most_common():
        sub = [r for r in box if r.get("supplier") == name]
        suppliers.append(dict(
            player=name, n=n,
            by_method={mm: sum(r["method"] == mm for r in sub) for mm in METHODS
                       if sum(r["method"] == mm for r in sub)},
            by_lane={ln: sum(r["lane"] == ln for r in sub) for ln in LANES},
            no_receiver_n=sum(bool(r.get("no_receiver")) for r in sub)))
    carry = [r for r in box if r["method"] == "運び・その他"]
    return dict(
        ft_phases=len(rs), box_phases=len(box), box_rate_pct=pct(len(box), len(rs)),
        by_lane={ln: lane_agg(ln) for ln in LANES},
        by_lane5={ln: lane_agg(ln, "lane5") for ln in LANES5},
        methods_all={mm: dict(n=sum(r["method"] == mm for r in box),
                              pct=pct(sum(r["method"] == mm for r in box), len(box)))
                     for mm in METHODS},
        no_receiver_supply_n=sum(bool(r.get("no_receiver")) for r in box),
        no_receiver_by_method={mm: sum(r["method"] == mm and bool(r.get("no_receiver"))
                                       for r in box) for mm in METHODS},
        shot_flight_entry_n=sum(r["method"] == "シュートの弾道" for r in box),
        controlled_entry_n=sum(r["method"] != "シュートの弾道"
                               and r.get("player_pid") is not None for r in box),
        players=players, suppliers=suppliers,
        suppliers_simple=collections.Counter(
            r["supplier"] for r in box if r.get("supplier")).most_common(),
        carry_carrier_dist_m=dict(
            n=len(carry),
            median=med([r["carrier_dist_m"] for r in carry if r.get("carrier_dist_m") is not None]),
            over_3m=sum((r.get("carrier_dist_m") or 0) > 3 for r in carry)),
        entry_points=[dict(lane=r["lane"], lane5=r["lane5"], method=r["method"],
                           blx=r["box_blx"], date=r["date"],
                           depth_from_goalline=round(r["halfL"] - r["box_bay"], 2))
                      for r in box])


def first_play_tables(rs):
    def agg(sub):
        n = len(sub)
        return dict(
            n=n,
            first_kind={kk: sum(r["first_kind"] == kk for r in sub)
                        for kk in ("パス", "クロス", "シュート", "供給イベントなし")},
            first_kind_pct={kk: pct(sum(r["first_kind"] == kk for r in sub), n)
                            for kk in ("パス", "クロス", "シュート", "供給イベントなし")},
            immediate_cross_n=sum(r["immediate_cross"] for r in sub),
            immediate_cross_pct=pct(sum(r["immediate_cross"] for r in sub), n),
            delayed_cross_n=sum(r["delayed_cross"] for r in sub),
            delayed_cross_pct=pct(sum(r["delayed_cross"] for r in sub), n),
            cross_any_n=sum(r["cross_any"] for r in sub),
            cross_any_pct=pct(sum(r["cross_any"] for r in sub), n),
            shot_pct=pct(sum(r["shots"] > 0 for r in sub), n),
            xg_per=round(sum(r["xg"] for r in sub) / n, 4) if n else None,
            median_first_el_s=med([r["first_el_s"] for r in sub], 2))
    detail = [r["first_cross"] for r in rs if r.get("first_cross")]
    summary = {}
    for ln in LANES:
        ds = [d for d in detail if d["entry_lane"] == ln]
        summary[ln] = dict(
            n=len(ds),
            by_category=dict(collections.Counter(d["category"] for d in ds)),
            by_kick_lane=dict(collections.Counter(d["kick_lane"] for d in ds)),
            by_event_type={str(k): v for k, v in
                           collections.Counter(d["event_type"] for d in ds).items()},
            immediate=sum(d["immediate"] for d in ds),
            immediate_by_category=dict(collections.Counter(
                d["category"] for d in ds if d["immediate"])),
            sec_median=med([d["sec_after_entry"] for d in ds], 1),
            sec_range=[min((d["sec_after_entry"] for d in ds), default=None),
                       max((d["sec_after_entry"] for d in ds), default=None)],
            kick_width_median=med([d["kick_width_m"] for d in ds], 1),
            kick_depth_median=med([d["kick_depth_m"] for d in ds], 1),
            kick_in_box_n=sum(d["kick_in_box"] for d in ds))
    return dict(
        all=agg(rs),
        by_lane={ln: agg([r for r in rs if r["lane"] == ln]) for ln in LANES},
        by_lane5={ln: agg([r for r in rs if r["lane5"] == ln]) for ln in LANES5},
        by_lane_no_beleza={ln: agg([r for r in rs if r["lane"] == ln and not r["beleza"]])
                           for ln in LANES},
        all_no_beleza=agg([r for r in rs if not r["beleza"]]),
        first_cross_audit=dict(
            summary=summary,
            inner_entry_detail=[d for d in detail if d["entry_lane"] in ("中央", "ハーフスペース")],
            all_first_cross_detail=detail))


def nojima_tables(rs):
    non_hs = [r for r in rs if r["lane"] != "ハーフスペース"]
    present = [r for r in non_hs if r["hs_present"]]
    fp = [r for r in present if r["first_pass_to_hs"] is not None]
    return dict(
        denominator_n=len(rs),
        main_indicators=dict(
            all=agg_basic(rs),
            by_lane={ln: agg_basic([r for r in rs if r["lane"] == ln]) for ln in LANES},
            by_lane5={ln: agg_basic([r for r in rs if r["lane5"] == ln]) for ln in LANES5},
            all_no_beleza=agg_basic([r for r in rs if not r["beleza"]]),
            by_lane_no_beleza={ln: agg_basic([r for r in rs if r["lane"] == ln and not r["beleza"]])
                               for ln in LANES},
            by_lane5_no_beleza={ln: agg_basic([r for r in rs if r["lane5"] == ln and not r["beleza"]])
                                for ln in LANES5},
            beleza_only=dict(all=agg_basic([r for r in rs if r["beleza"]]),
                             by_lane={ln: agg_basic([r for r in rs if r["lane"] == ln and r["beleza"]])
                                      for ln in LANES})),
        receiver_split=dict(
            by_lane={ln: agg_receiver([r for r in rs if r["lane"] == ln]) for ln in LANES},
            non_hs_entry=dict(
                agg=agg_receiver(non_hs), n=len(non_hs),
                hs_absent_n=sum(not r["hs_present"] for r in non_hs),
                hs_absent_pct=pct(sum(not r["hs_present"] for r in non_hs), len(non_hs)),
                hs_present_n=len(present),
                hs_present_reached_5s_n=sum(r["hs_in_5s"] for r in present),
                hs_present_reached_5s_pct=pct(sum(r["hs_in_5s"] for r in present), len(non_hs)),
                hs_present_but_not_reached_5s_n=sum(not r["hs_in_5s"] for r in present),
                hs_present_but_not_reached_5s_pct=pct(sum(not r["hs_in_5s"] for r in present),
                                                      len(non_hs)),
                hs_present_and_open_n=sum(r["hs_open"] for r in present),
                hs_present_and_open_pct_of_present=pct(sum(r["hs_open"] for r in present),
                                                       len(present)),
                hs_present_and_fwd_n=sum(r["hs_fwd"] for r in present),
                hs_present_and_fwd_pct_of_present=pct(sum(r["hs_fwd"] for r in present),
                                                      len(present)),
                hs_absent_but_reached_5s_n=sum(r["hs_in_5s"] for r in non_hs
                                               if not r["hs_present"]),
                hs_in_phase_n=sum(r["hs_in_phase"] for r in non_hs),
                hs_in_phase_pct=pct(sum(r["hs_in_phase"] for r in non_hs), len(non_hs)),
                hs5_present_n=sum(r["hs5_present"] for r in non_hs),
                first_pass_to_hs=dict(
                    phases_with_pass_in_5s=len(fp),
                    to_hs_receiver_n=sum(bool(r["first_pass_to_hs"]) for r in fp),
                    to_hs_receiver_pct=pct(sum(bool(r["first_pass_to_hs"]) for r in fp), len(fp)),
                    not_to_hs_n=sum(r["first_pass_to_hs"] is False for r in fp),
                    no_pass_in_5s_n=sum(r["first_pass_to_hs"] is None for r in present)),
                by_entry_lane={ln: agg_receiver([r for r in non_hs if r["lane"] == ln])
                               for ln in ("中央", "ワイド")}),
            hs_entry_lane_phases=agg_receiver([r for r in rs if r["lane"] == "ハーフスペース"]),
            no_beleza_non_hs=dict(
                n=sum(not r["beleza"] for r in non_hs),
                hs_absent_n=sum(not r["hs_present"] for r in non_hs if not r["beleza"]),
                hs_present_reached_5s_n=sum(r["hs_present"] and r["hs_in_5s"]
                                            for r in non_hs if not r["beleza"]),
                hs_present_but_not_reached_5s_n=sum(r["hs_present"] and not r["hs_in_5s"]
                                                    for r in non_hs if not r["beleza"]))),
        buildup_exit=dict(
            wide_exit=exit_agg([r for r in rs if r["lane"] == "ワイド"]),
            hs_exit=exit_agg([r for r in rs if r["lane"] == "ハーフスペース"]),
            central_exit=exit_agg([r for r in rs if r["lane"] == "中央"]),
            by_lane5={ln: exit_agg([r for r in rs if r["lane5"] == ln]) for ln in LANES5},
            no_beleza={ln: exit_agg([r for r in rs if r["lane"] == ln and not r["beleza"]])
                       for ln in LANES}),
        pocket=pocket_tables(rs),
        box_entry=box_entry_tables(rs),
        first_play=first_play_tables(rs))


def shot_summary(sub):
    out = [r for r in sub if not r["in_box"]]
    return dict(
        n=len(sub), in_box=sum(r["in_box"] for r in sub), outside=len(out),
        outside_pct=pct(len(out), len(sub)),
        xg_total=round(sum(r["xg"] for r in sub), 3),
        xg_outside=round(sum(r["xg"] for r in out), 3),
        goals=sum(r["goal"] for r in sub), goals_outside=sum(r["goal"] for r in out),
        outside_by_lane=dict(collections.Counter(r["lane"] for r in out)),
        outside_by_type={str(k): v for k, v in collections.Counter(r["type"] for r in out).items()},
        outside_dist_goal_line_m=sorted(r["dist_goal_line"] for r in out),
        outside_dist_range_m=[min((r["dist_goal_line"] for r in out), default=None),
                              max((r["dist_goal_line"] for r in out), default=None)],
        outside_max_abs_lx=max((abs(r["lx"]) for r in out), default=None),
        by_old_play_15s={p: dict(n=len(v), outside=sum(not r["in_box"] for r in v),
                                 xg_total=round(sum(r["xg"] for r in v), 3))
                         for p, v in sorted(_group(sub, "old_play_15s").items())})


def _group(rs, k):
    d = collections.defaultdict(list)
    for r in rs:
        d[r[k]].append(r)
    return d


def shot_audit(label, ft_rows_new, ft_rows_old):
    sub = [r for r in shot_records if r["team"] == label]
    open_s = [r for r in sub if r["new_status"] == "オープンプレー"]
    excl = [r for r in sub if r["new_status"].startswith("セット")]
    outside_open = [r for r in open_s if not r["in_box"]]

    def excl_bucket(r):
        if r["old_play_15s"] == "FK直接":
            return "FK直接"
        s = r["seconds_since_setpiece"]
        return f'{r["excluded_reason"]}以降（{"15秒以内" if s is not None and s <= 15 else "15秒超"}）'

    def phase_block(rs):
        no = [r for r in rs if not r["box_excl_flight"]]
        yes = [r for r in rs if r["box_excl_flight"]]
        return dict(
            n=len(rs), no_box_original=sum(not r["box"] for r in rs),
            no_box_original_shots=sum(r["shots"] for r in rs if not r["box"]),
            box_original=sum(r["box"] for r in rs),
            no_box_excl_flight=len(no), box_excl_flight=len(yes),
            no_box_excl_flight_shot_phases=sum(r["shots"] > 0 for r in no),
            no_box_excl_flight_shot_phase_pct=pct(sum(r["shots"] > 0 for r in no), len(no)),
            no_box_excl_flight_shots=sum(r["shots"] for r in no),
            no_box_excl_flight_xg_total=round(sum(r["xg"] for r in no), 3),
            no_box_excl_flight_xg_per=round(sum(r["xg"] for r in no) / len(no), 4) if no else None,
            box_excl_flight_shot_phases=sum(r["shots"] > 0 for r in yes),
            box_excl_flight_shot_phase_pct=pct(sum(r["shots"] > 0 for r in yes), len(yes)),
            box_excl_flight_shots=sum(r["shots"] for r in yes),
            box_excl_flight_xg_total=round(sum(r["xg"] for r in yes), 3),
            box_excl_flight_xg_per=round(sum(r["xg"] for r in yes) / len(yes), 4) if yes else None,
            xg_share_no_box_excl_flight_pct=pct(round(sum(r["xg"] for r in no), 4),
                                                round(sum(r["xg"] for r in rs), 4)) if rs else None,
            pocket_original=sum(r["pocket"] for r in rs),
            pocket_excl_flight=sum(r["pocket_excl_flight"] for r in rs),
            pocket_only_by_shot_flight=sum(r["pocket"] and not r["pocket_excl_flight"] for r in rs),
            shots_total=sum(r["shots"] for r in rs),
            xg_total=round(sum(r["xg"] for r in rs), 3))

    return dict(
        all_shots=shot_summary(sub),
        open_play_primary=shot_summary(open_s),
        open_play_in_ft_phases=shot_summary([r for r in open_s if r["seq_new_ft"]]),
        open_play_outside_classification=dict(
            total=len(outside_open),
            not_in_ft_phase=sum(not r["seq_new_ft"] for r in outside_open),
            ft_box_before_shot=sum(r["seq_new_ft"] and bool(r.get("new_box_before_shot"))
                                   for r in outside_open),
            ft_box_only_from_shot_flight=sum(
                r["seq_new_ft"] and bool(r.get("new_box_only_from_shot_frame"))
                for r in outside_open),
            ft_no_box_at_all=sum(r["seq_new_ft"] and not r.get("new_box_any")
                                 for r in outside_open)),
        open_play_outside_scenes=outside_open,
        excluded_setpiece=dict(
            summary=shot_summary(excl),
            by_bucket={kk: dict(n=len(v), outside=sum(not r["in_box"] for r in v),
                                xg_total=round(sum(r["xg"] for r in v), 3),
                                goals=sum(r["goal"] for r in v))
                       for kk, v in sorted(_group(
                           [dict(r, _b=excl_bucket(r)) for r in excl], "_b").items())},
            by_old_play_15s={p: dict(n=len(v), outside=sum(not r["in_box"] for r in v))
                             for p, v in sorted(_group(excl, "old_play_15s").items())},
            scenes=excl),
        shots_outside_any_phase=[r for r in sub if r["new_status"] == "保持局面の外"],
        cross_tab_old15s_x_new={
            f"{p} / {s}": len([r for r in sub if r["old_play_15s"] == p and r["new_status"] == s])
            for p in sorted({r["old_play_15s"] for r in sub})
            for s in sorted({r["new_status"] for r in sub})
            if [r for r in sub if r["old_play_15s"] == p and r["new_status"] == s]},
        phases_new_open_play=phase_block(ft_rows_new),
        phases_old_with_setpieces=phase_block(ft_rows_old),
        phases_new_no_beleza=phase_block([r for r in ft_rows_new if not r["beleza"]]))


def cross_tables(label):
    sub = [r for r in cross_records if r["team"] == label]

    def dist(rs):
        return dict(n=len(rs),
                    by_kick_lane={ln: sum(r["lane"] == ln for r in rs) for ln in LANES},
                    by_kick_lane_pct={ln: pct(sum(r["lane"] == ln for r in rs), len(rs))
                                      for ln in LANES},
                    by_event_type={str(k): v for k, v in
                                   collections.Counter(r["type"] for r in rs).items()},
                    kick_in_box_n=sum(r["in_box"] for r in rs),
                    hs_kick_in_box_n=sum(r["lane"] == "ハーフスペース" and r["in_box"] for r in rs),
                    hs_kick_depth_median_m=med([r["dist_goal_line"] for r in rs
                                                if r["lane"] == "ハーフスペース"], 1),
                    completed_n=sum(r["completed"] for r in rs))
    return dict(
        note=("全クロスイベント（種別12/13/15/16）を分割後の扱いで分けたもの。"
              "オープンプレー＝切り取ったセグメント内、除外＝コーナー／FKの配球と"
              "その後の保持（次の保持交代まで）。旧クロス台帳の「オープンプレー200本」は"
              "コーナーフラグの有無による分類で、FK供給とセットプレー後の保持を含むため別物。"),
        all=dist(sub),
        open_play=dist([r for r in sub if r["new_status"] == "オープンプレー"]),
        open_play_in_ft_phases=dist([r for r in sub if r["new_status"] == "オープンプレー"
                                    and r["seq_new_ft"]]),
        excluded=dist([r for r in sub if r["new_status"].startswith("セット")]),
        excluded_by_reason={kk: dist([r for r in sub if r["excluded_reason"] == kk])
                            for kk in ("コーナー", "FK")},
        setpiece_delivery_itself=dist([r for r in sub if r["flags"] & (CORNER_BIT | FK_BIT)]),
        outside_any_phase=dist([r for r in sub if r["new_status"] == "保持局面の外"]))


new_noj, old_noj = rows["new"]["ノジマ"], rows["old"]["ノジマ"]
T_new, T_old = nojima_tables(new_noj), nojima_tables(old_noj)
SA = {label: shot_audit(label, rows["new"][label], rows["old"][label])
      for label in ("ノジマ", "相手")}


# ------------------------------------------------------------ 旧→新 対応表
def correspondence():
    out = []

    def add(table, metric, old, new, note=None):
        d = dict(table=table, metric=metric, old_with_setpieces=old, new_open_play=new)
        if isinstance(old, (int, float)) and isinstance(new, (int, float)):
            d["diff"] = round(new - old, 4)
        if note:
            d["note"] = note
        out.append(d)

    add("母数", "ファイナルサード到達局面（ノジマ）", len(old_noj), len(new_noj))
    add("母数", "ファイナルサード到達局面（相手・対照）",
        len(rows["old"]["相手"]), len(rows["new"]["相手"]))
    add("母数", "ベレーザ除外の到達局面（ノジマ）",
        sum(not r["beleza"] for r in old_noj), sum(not r["beleza"] for r in new_noj))
    for ln in ("全体",) + LANES:
        o = T_old["main_indicators"]["all" if ln == "全体" else "by_lane"]
        n = T_new["main_indicators"]["all" if ln == "全体" else "by_lane"]
        if ln != "全体":
            o, n = o[ln], n[ln]
        for k, jp in (("n", "局面数"), ("shot_pct", "シュート到達率%"),
                      ("xg_per", "xG／局面"), ("xg_total", "xG合計"),
                      ("inward_pct", "内側化率%"), ("central_reach_pct", "中央到達率%"),
                      ("box_depth_reach_pct", "エリア深度到達率%（縦位置のみ）"),
                      ("box_rate_pct", "エリア到達率%（本来の定義）")):
            add(f"主指標（{ln}）", jp, o[k], n[k])
    for ln in LANES:
        o = T_old["main_indicators"]["by_lane_no_beleza"][ln]
        n = T_new["main_indicators"]["by_lane_no_beleza"][ln]
        for k, jp in (("n", "局面数"), ("shot_pct", "シュート到達率%"), ("xg_per", "xG／局面")):
            add(f"主指標・ベレーザ除外（{ln}）", jp, o[k], n[k])
    o, n = (T_old["receiver_split"]["non_hs_entry"], T_new["receiver_split"]["non_hs_entry"])
    for k, jp in (("n", "ハーフスペース入口でなかった局面"),
                  ("hs_absent_n", "受け手不在"), ("hs_absent_pct", "受け手不在%"),
                  ("hs_present_reached_5s_n", "受け手あり・5秒以内に到達"),
                  ("hs_present_reached_5s_pct", "受け手あり・5秒以内に到達%"),
                  ("hs_present_but_not_reached_5s_n", "受け手あり・5秒以内未到達"),
                  ("hs_present_but_not_reached_5s_pct", "受け手あり・5秒以内未到達%"),
                  ("hs_present_n", "受け手あり計"),
                  ("hs_present_and_open_n", "うち3m以上空いた受け手あり"),
                  ("hs_present_and_fwd_n", "うち前向きの受け手あり"),
                  ("hs_in_phase_pct", "局面全体でハーフスペース到達%")):
        add("受け手の切り分け", jp, o[k], n[k])
    add("受け手の切り分け", "5秒以内のパスがあった局面（受け手あり）",
        o["first_pass_to_hs"]["phases_with_pass_in_5s"],
        n["first_pass_to_hs"]["phases_with_pass_in_5s"])
    add("受け手の切り分け", "うちその受け手へのパス",
        o["first_pass_to_hs"]["to_hs_receiver_n"], n["first_pass_to_hs"]["to_hs_receiver_n"])
    for key, jp_lane in (("wide_exit", "ワイド出口"), ("hs_exit", "ハーフスペース出口")):
        o, n = T_old["buildup_exit"][key], T_new["buildup_exit"][key]
        add(f"ビルドアップの出口（{jp_lane}）", "局面数", o["n"], n["n"])
        for ln in LANES:
            add(f"ビルドアップの出口（{jp_lane}）", f"5秒前のレーン={ln}（局面／%）",
                [o["pre_lane_5s"][ln], o["pre_lane_5s_pct"][ln]],
                [n["pre_lane_5s"][ln], n["pre_lane_5s_pct"][ln]])
        for k, jp in (("crossed_by_pass_pct", "パスでラインを越えた%"),
                      ("band_opp_hs_median", "帯の相手人数（中央値）"),
                      ("band_mate_hs_median", "帯の自軍人数（中央値）")):
            add(f"ビルドアップの出口（{jp_lane}）", jp, o[k], n[k])
    o, n = T_old["pocket"], T_new["pocket"]
    for k, jp in (("ft_phases", "ファイナルサード到達"), ("box_phases", "エリア到達あり"),
                  ("pocket_phases", "ポケット進入あり"),
                  ("box_without_pocket", "エリア到達・ポケットなし（中央のみ）"),
                  ("no_box", "エリア到達なし"),
                  ("box_excl_flight", "弾道を除くエリア到達あり"),
                  ("no_box_excl_flight", "弾道を除くエリア到達なし")):
        for kk, jj in (("n", "局面数"), ("shot_pct", "シュート到達率%"), ("xg_per", "xG／局面")):
            add(f"ポケット（{jp}）", jj, o[k][kk], n[k][kk])
    for k, jp in (("pocket_share_of_ft_pct", "ポケット／到達局面%"),
                  ("pocket_share_of_box_pct", "ポケット／エリア到達%"),
                  ("pocket_entries_total", "ポケット進入回数"),
                  ("first_box_via_pocket", "最初の到達がポケット経由"),
                  ("first_box_via_central", "最初の到達が中央直接"),
                  ("pocket_left_phases", "左ポケット局面"),
                  ("pocket_right_phases", "右ポケット局面"),
                  ("pocket_both_sides_phases", "両ポケット局面"),
                  ("pocket_dwell_s_total", "ポケット滞在合計秒"),
                  ("pocket_dwell_s_per_pocket_phase", "ポケット滞在秒／進入局面"),
                  ("pocket_only_by_shot_flight", "弾道だけのポケット進入局面")):
        add("ポケット", jp, o[k], n[k])
    add("ポケット", "ベレーザ除外・ポケット／エリア到達%",
        o["no_beleza"]["pocket_share_of_box_pct"], n["no_beleza"]["pocket_share_of_box_pct"])
    add("ポケット", "ベレーザ除外・ポケット局面のxG／局面",
        o["no_beleza"]["pocket"]["xg_per"], n["no_beleza"]["pocket"]["xg_per"])
    for label in ("ノジマ", "相手"):
        a = SA[label]
        add(f"シュート監査（{label}）", "シュート総数 → オープンプレーのみ",
            a["all_shots"]["n"], a["open_play_primary"]["n"],
            "旧は全シュート、新は分割後のオープンプレー部分のみ。除外分は shot_audit.excluded_setpiece")
        for k, jp in (("in_box", "エリア内"), ("outside", "エリア外"),
                      ("outside_pct", "エリア外%"), ("xg_total", "xG合計"),
                      ("goals", "得点（種別1）")):
            add(f"シュート監査（{label}）", jp, a["all_shots"][k], a["open_play_primary"][k])
        o2, n2 = a["phases_old_with_setpieces"], a["phases_new_open_play"]
        for k, jp in (("n", "ファイナルサード到達局面"),
                      ("no_box_original", "エリア到達なし（弾道含む定義）"),
                      ("no_box_original_shots", "その局面のシュート"),
                      ("no_box_excl_flight", "弾道を除く到達なし局面"),
                      ("no_box_excl_flight_shot_phases", "うちシュートのあった局面"),
                      ("no_box_excl_flight_shots", "うちシュート本数"),
                      ("no_box_excl_flight_xg_total", "うちxG合計"),
                      ("box_excl_flight", "弾道を除く到達あり局面"),
                      ("box_excl_flight_xg_per", "到達ありのxG／局面"),
                      ("pocket_original", "ポケット進入局面"),
                      ("pocket_excl_flight", "弾道を除くポケット進入局面")):
            add(f"シュート監査・局面（{label}）", jp, o2[k], n2[k])
    for key, lanes, jp_t in (("by_lane", LANES, "エリア到達の入口別（3レーン）"),
                             ("by_lane5", LANES5, "エリア到達の入口別（5レーン）")):
        for ln in lanes:
            o, n = T_old["box_entry"][key][ln], T_new["box_entry"][key][ln]
            for k, jp in (("ft_phases", "入口の局面"), ("box_phases", "エリア到達"),
                          ("share_of_box_pct", "到達に占める割合%"),
                          ("box_rate_pct", "エリア到達率%"),
                          ("box_rate_no_beleza_pct", "エリア到達率%（ベレーザ除外）"),
                          ("xg_per_ft", "xG／入口局面"), ("xg_per_box", "xG／到達局面"),
                          ("shot_pct_of_box", "到達局面のシュート率%"),
                          ("xg_total", "xG合計"), ("xg_share_pct", "xGシェア%"),
                          ("median_seconds_to_box", "入口から進入まで中央値秒"),
                          ("controlled_entry_pct", "受け手・保持者のいた進入%")):
                add(f"{jp_t}（{ln}）", jp, o[k], n[k])
            for mm in METHODS:
                add(f"{jp_t}（{ln}）", f"進入の仕方={mm}（局面／%）",
                    [o["methods"][mm]["n"], o["methods"][mm]["pct"]],
                    [n["methods"][mm]["n"], n["methods"][mm]["pct"]])
            for g in ("左ポケット", "中央エリア", "右ポケット"):
                add(f"{jp_t}（{ln}）", f"最初の進入先={g}（局面／%）",
                    [o["box_regions"][g]["n"], o["box_regions"][g]["pct"]],
                    [n["box_regions"][g]["n"], n["box_regions"][g]["pct"]])
    add("エリア到達", "受け手なしの供給で入った局面",
        T_old["box_entry"]["no_receiver_supply_n"], T_new["box_entry"]["no_receiver_supply_n"])
    add("エリア到達", "シュート弾道で入った局面",
        T_old["box_entry"]["shot_flight_entry_n"], T_new["box_entry"]["shot_flight_entry_n"])
    old_players = {p["player"]: p["n"] for p in T_old["box_entry"]["players"]}
    new_players = {p["player"]: p["n"] for p in T_new["box_entry"]["players"]}
    for name in sorted(set(old_players) | set(new_players),
                       key=lambda x: -old_players.get(x, 0)):
        add("エリアへ進入した選手", name, old_players.get(name, 0), new_players.get(name, 0))
    old_sup = {p["player"]: p["n"] for p in T_old["box_entry"]["suppliers"]}
    new_sup = {p["player"]: p["n"] for p in T_new["box_entry"]["suppliers"]}
    for name in sorted(set(old_sup) | set(new_sup), key=lambda x: -old_sup.get(x, 0)):
        add("エリアへ入れた供給側", name, old_sup.get(name, 0), new_sup.get(name, 0))
    for ln in ("全体",) + LANES:
        o = T_old["first_play"]["all" if ln == "全体" else "by_lane"]
        n = T_new["first_play"]["all" if ln == "全体" else "by_lane"]
        if ln != "全体":
            o, n = o[ln], n[ln]
        add(f"最初のプレー（{ln}）", "局面数", o["n"], n["n"],
            "入口レーンを実フレームに統一したため、旧の公表値（中央97／ハーフスペース149）とは1局面違う"
            if ln in ("中央", "ハーフスペース") else None)
        for kk in ("パス", "クロス", "シュート", "供給イベントなし"):
            add(f"最初のプレー（{ln}）", f"最初={kk}", o["first_kind"][kk], n["first_kind"][kk])
        for k, jp in (("immediate_cross_pct", "即クロス率%"),
                      ("immediate_cross_n", "即クロス局面"),
                      ("cross_any_pct", "その後のクロス到達率%")):
            add(f"最初のプレー（{ln}）", jp, o[k], n[k])
    for ln in LANES:
        o = T_old["first_play"]["first_cross_audit"]["summary"][ln]
        n = T_new["first_play"]["first_cross_audit"]["summary"][ln]
        add(f"内側入口クロス監査（{ln}入口）", "最初のプレーがクロスの局面", o["n"], n["n"])
        for cat in ("入口の後にボールが大外へ出てからクロス",
                    "ハーフスペース／中央から直接クロス判定",
                    "セットプレー（コーナー／FK）"):
            add(f"内側入口クロス監査（{ln}入口）", cat,
                o["by_category"].get(cat, 0), n["by_category"].get(cat, 0))
        add(f"内側入口クロス監査（{ln}入口）", "うち即クロス（5秒以内）",
            o["immediate"], n["immediate"])
    return out


# ------------------------------------------------------------ 診断
def split_diagnostics(label):
    recs = seq_records[label]
    cut = [r for r in recs if r["cut_kind"]]
    old_ft = [r for r in recs if r.get("old_ft")]
    return dict(
        possession_seqs=len(recs),
        seqs_with_setpiece=len(cut),
        by_kind=dict(collections.Counter(r["cut_kind"] for r in cut)),
        setpiece_event_types={str(k): v for k, v in
                              collections.Counter(r["sp_event_type"] for r in cut).items()},
        setpieces_total_in_seqs=sum(r["n_setpieces_in_seq"] for r in recs),
        seqs_with_multiple_setpieces=sum(r["n_setpieces_in_seq"] > 1 for r in recs),
        both_bits=sum(1 for r in cut if (r["sp_flags"] or 0) & CORNER_BIT
                      and (r["sp_flags"] or 0) & FK_BIT),
        excluded_whole_seq=sum(r["open_b"] < r["a"] for r in cut),
        by_cut_type=dict(collections.Counter(r["cut_type"] for r in cut)),
        cut_type_x_kind=dict(collections.Counter(
            f'{r["cut_type"]}・{r["cut_kind"]}' for r in cut)),
        continuation_seqs_old_ft=sum(
            r["cut_type"] == "セットプレー後の継続局面（保持交代なし）" and bool(r.get("old_ft"))
            for r in cut),
        truncated=sum(r["open_b"] >= r["a"] for r in cut),
        fk_direct_shot_cuts=sum(bool(r.get("sp_direct_shot")) for r in cut),
        setpiece_third=dict(collections.Counter(
            f'{r["cut_kind"]}・{r["sp_third"]}' for r in cut)),
        excluded_seconds=dict(
            total=round(sum(r["excluded_seconds"] for r in cut), 1),
            median=med([r["excluded_seconds"] for r in cut], 1),
            max=max((r["excluded_seconds"] for r in cut), default=None),
            over_30s=sum(r["excluded_seconds"] > 30 for r in cut),
            note="セットプレーイベントから保持局面の終了まで。長いものは自陣FKの後のビルドアップ等を含む"),
        old_ft_seqs=len(old_ft),
        old_ft_transition=dict(
            kept_as_ft=sum(bool(r.get("new_ft")) for r in old_ft),
            kept_but_no_longer_ft=sum(not r.get("new_ft") and r["open_b"] >= r["a"] for r in old_ft),
            excluded_whole_seq=sum(r["open_b"] < r["a"] for r in old_ft),
            excluded_whole_by_cut_type=dict(collections.Counter(
                r["cut_type"] for r in old_ft if r["open_b"] < r["a"])),
            cut_among_old_ft=sum(bool(r["cut_kind"]) for r in old_ft),
            cut_and_kept_as_ft=sum(bool(r["cut_kind"]) and bool(r.get("new_ft")) for r in old_ft),
            by_cut_kind=dict(collections.Counter(r["cut_kind"] for r in old_ft if r["cut_kind"])),
            lost_by_old_lane=dict(collections.Counter(
                r["old_lane"] for r in old_ft if not r.get("new_ft"))),
            lane_changed_among_kept=sum(r["old_lane"] != r.get("new_lane")
                                        for r in old_ft if r.get("new_ft"))),
        new_ft_not_in_old=sum(bool(r.get("new_ft")) and not r.get("old_ft") for r in recs),
        cut_records=cut)


published = dict(
    note=("公表済みの旧値（enrich の累積xG差分方式、セットプレー込み）との照合。"
          "局面数・到達・受け手は再計算の旧と一致するはずで、xGだけ帰属方式の差が出うる。"),
    ft_phases=646, lanes=dict(中央=96, ハーフスペース=150, ワイド=400),
    xg_total_enrich=12.532, xg_per_enrich=0.0194,
    xg_method_effect=dict(
        note=("xGの帰属方式の変更はセットプレー除外とは別の訂正である。従来の enrich 方式"
              "（局面開始から終了後4秒までの累積xG差分）は、累積xGへの登録が4秒より遅れた"
              "シュートを取りこぼしていた（ノジマでは登録遅れ4秒超が23本・xG 2.026分、"
              "最大16秒。タイプ4のシュートに多い）。未分割のままシュート単位の帰属に変えるだけで"
              "xG合計は12.532→14.039になる。レーン別の順序にも効いており、特に"
              "「左ハーフスペースに割増しはない（公表 xG／入口局面 左HS 0.0142 < 左ワイド 0.0157）」は"
              "未分割・シュート単位では左HS 0.0205 > 左ワイド 0.0187 と逆転する。"
              "旧→新の対応表は方式を揃えた再計算の旧を基準にし、公表値との差はここに分けて示す"),
        published_xg_per_entry_lane=dict(中央=0.0340, ハーフスペース=0.0219, ワイド=0.0150),
        published_xg_per_entry_lane5=dict(左ワイド=0.0157, 左ハーフスペース=0.0142,
                                          中央=0.0340, 右ハーフスペース=0.0296, 右ワイド=0.0144),
        published_xg_per_box_lane=dict(中央=0.0604, ハーフスペース=0.0373, ワイド=0.0244),
        published_xg_per_entry_no_beleza=dict(中央=0.0429, ハーフスペース=0.0276, ワイド=0.0161)),
    box_phases=387, pocket_phases=358,
    receiver=dict(absent=200, reached_5s=117, not_reached_5s=179),
    first_play_total=dict(パス=403, クロス=87, シュート=8, 供給イベントなし=148),
    first_cross_setpieces=15,
    recomputed_old=dict(
        ft_phases=len(old_noj),
        lanes={ln: sum(r["lane"] == ln for r in old_noj) for ln in LANES},
        xg_total_shot_attributed=round(sum(r["xg"] for r in old_noj), 3),
        xg_total_cumulative_window=round(sum(r["xg_cumulative_window"] for r in old_noj), 3),
        xg_per_shot_attributed=round(sum(r["xg"] for r in old_noj) / len(old_noj), 4),
        shots=sum(r["shots"] for r in old_noj),
        box_phases=sum(r["box"] for r in old_noj),
        pocket_phases=sum(r["pocket"] for r in old_noj),
        receiver=dict(
            absent=T_old["receiver_split"]["non_hs_entry"]["hs_absent_n"],
            reached_5s=T_old["receiver_split"]["non_hs_entry"]["hs_present_reached_5s_n"],
            not_reached_5s=T_old["receiver_split"]["non_hs_entry"]["hs_present_but_not_reached_5s_n"]),
        first_play_total=T_old["first_play"]["all"]["first_kind"],
        first_cross_setpieces=sum(
            v["by_category"].get("セットプレー（コーナー／FK）", 0)
            for v in T_old["first_play"]["first_cross_audit"]["summary"].values()),
        opponent_ft_phases=len(rows["old"]["相手"])))

out = dict(
    title="T-07（旧U-07）オープンプレーのみの数え直し（2026-12-10）",
    definition=DEFINITION,
    definition_details=dict(
        setpiece="コーナーキック flags bit6(64)／FK flags bit4(16、直接シュート含む)。イベント種別は問わない（ショートコーナー・自陣FKのパスも含む）",
        not_excluded="スローイン・GK配球・キックオフは除外対象に含めない",
        segment="保持局面の開始から、最初のセットプレーイベントの1フレーム前まで。セットプレー以降は次の保持交代（相手のpossessionが現れるまで。前後半境界でも終了）まで除外し、None 2秒超で切れただけの継続局面も局面ごと除外する",
        entry="ボールが初めて bay > halfL/3 になったフレーム（全表で統一。旧「最初のプレー」表の1局面ずれは解消）",
        xg="シュート1本ごとにチーム累積xGの段差を時刻順に1対1で帰属させ、セグメント内のシュートを合計。従来の累積差分方式は xg_cumulative_window として対照併記（セットプレー直前で頭打ち）",
        box="本来の到達＝全フレームのボール（弾道含む）。弾道を除いた到達も併記。エリア深度は縦位置のみの別指標",
        pocket="ハーフスペース（9.16<|lx|<=20.16）かつペナルティエリア内",
        old_in_correspondence="未分割の局面に同じ再計算（入口統一・シュート単位xG）を適用した値。公表値との差は diagnostics.reproduction_and_xg_method",
        beleza="ベレーザ除外は日テレ・東京ヴェルディベレーザとの2試合（2029-09-16カップ、2029-10-20）を除く（従来どおり）"),
    denominator=dict(
        matches=9,
        nojima_open_play_ft_phases=len(new_noj),
        nojima_old_ft_phases=len(old_noj),
        opponent_open_play_ft_phases=len(rows["new"]["相手"]),
        opponent_old_ft_phases=len(rows["old"]["相手"]),
        nojima_lanes={ln: sum(r["lane"] == ln for r in new_noj) for ln in LANES},
        nojima_lanes5={ln: sum(r["lane5"] == ln for r in new_noj) for ln in LANES5}),
    nojima=T_new,
    opponent=dict(
        main_indicators=dict(
            all=agg_basic(rows["new"]["相手"]),
            by_lane={ln: agg_basic([r for r in rows["new"]["相手"] if r["lane"] == ln])
                     for ln in LANES},
            by_lane5={ln: agg_basic([r for r in rows["new"]["相手"] if r["lane5"] == ln])
                      for ln in LANES5}),
        pocket=pocket_tables(rows["new"]["相手"])),
    shot_audit=SA,
    crosses={label: cross_tables(label) for label in ("ノジマ", "相手")},
    old_vs_new=correspondence(),
    old_tables_reference=dict(
        note="未分割（セットプレー込み）の再計算表。対応表の旧の出所。レポート本文の主数字には使わない",
        nojima={k: v for k, v in T_old.items() if k != "box_entry"},
        nojima_box_entry={k: v for k, v in T_old["box_entry"].items() if k != "entry_points"}),
    diagnostics=dict(
        split_nojima=split_diagnostics("ノジマ"),
        split_opponent=split_diagnostics("相手"),
        dead_ball_placement_check=dict(
            note=("セットプレー直前の「ボールがセットプレー地点に置かれたフレーム」だけで"
                  "到達が初めて成立した局面の数。定義どおりイベント直前まで残しているため、"
                  "ここが大きい指標は停止球の置き直しに汚染されている"),
            cut_seqs_checked=len(placement_checks),
            by_label_kind={f"{lb}・{kk}": dict(
                n=len(v),
                placed_frames_median=med([c["placed_frames"] for c in v], 1),
                only_by_placement={f: sum(c["only_by_placement"][f] for c in v)
                                   for f in ("ft", "box", "pocket", "central", "box_depth")},
                no_own_events_before_setpiece=sum(c["open_events_before_sp"] == 0 for c in v))
                for (lb, kk), v in sorted(_group(
                    [dict(c, _k=(c["label"], c["kind"])) for c in placement_checks],
                    "_k").items())},
            records=[c for c in placement_checks if any(c["only_by_placement"].values())]),
        xg_attribution=xg_diags,
        goal_type_check=dict(goal_check,
                             note="得点の段差の数とシュート種別1の本数。一致すれば種別1＝得点として読める"),
        reproduction_and_xg_method=published,
        new_segment_setpiece_leak_check=dict(
            box_entry_events_with_setpiece_flags=sum(
                1 for r in new_noj if r.get("box")
                and (r.get("box_event_flags") or 0) & (CORNER_BIT | FK_BIT)),
            first_cross_setpieces=sum(
                v["by_category"].get("セットプレー（コーナー／FK）", 0)
                for v in T_new["first_play"]["first_cross_audit"]["summary"].values()),
            corner_method_entries=T_new["box_entry"]["methods_all"]["コーナーキック"]["n"],
            open_shots_with_fk_bit=sum(1 for r in shot_records
                                       if r["new_status"] == "オープンプレー"
                                       and r["flags"] & FK_BIT))),
    figures=dict(
        fig1="仮説の概念図（数字なし）のため再生成しない",
        fig2="受け手の切り分け（再生成）", fig3="エリア到達の入口別4面（再生成）",
        fig4="最初のエリア進入点のピッチ図（再生成）"))

(BASE / "t07-open-play-recount-2026-12-10.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


# ------------------------------------------------------------ 図2〜図4
def make_figures():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    plt.rcParams["font.family"] = "Noto Sans CJK JP"
    plt.rcParams["axes.unicode_minus"] = False
    VIS = BASE / "unresolved-reports-2026-12-10/visuals"
    NAVY, STEEL, GOLD, RED, GREEN = "#0B2535", "#8597B2", "#C49363", "#D64541", "#3E7C59"
    n_ft, n_box = len(new_noj), T_new["box_entry"]["box_phases"]
    scope = "オープンプレーのみ（コーナー／FKから次の保持交代までを除外）"

    # 図2 受け手の切り分け
    r = T_new["receiver_split"]["non_hs_entry"]
    vals = [r["hs_absent_n"], r["hs_present_reached_5s_n"],
            r["hs_present_but_not_reached_5s_n"]]
    pcts = [r["hs_absent_pct"], r["hs_present_reached_5s_pct"],
            r["hs_present_but_not_reached_5s_pct"]]
    labels = ["受け手不在", "受け手あり・5秒内に到達", "受け手あり・5秒内未到達"]
    fig, ax = plt.subplots(figsize=(8.6, 4.8))
    ax.bar([f"{a}\n{v}局面（{p}%）" for a, v, p in zip(labels, vals, pcts)], vals,
           color=[STEEL, GOLD, NAVY])
    for i, v in enumerate(vals):
        ax.text(i, v + max(vals) * .015, str(v), ha="center", fontsize=12, fontweight="bold")
    ax.set_ylim(0, max(vals) * 1.16); ax.set_ylabel("局面数")
    ax.set_title(f"T-07: ハーフスペース入口でなかった{r['n']}局面の入口時点の内訳\n"
                 f"分母：ファイナルサード到達{n_ft}局面のうち{r['n']}局面／{scope}",
                 fontsize=12, fontweight="bold", color=NAVY)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(VIS / "U-07-fig2.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # 図3 エリア到達の入口別（4面）
    d = T_new["box_entry"]
    SHORT = ["左\nワイド", "左ハーフ\nスペース", "中央", "右ハーフ\nスペース", "右\nワイド"]
    COL5 = [STEEL, GOLD, NAVY, GOLD, STEEL]
    fig, axes = plt.subplots(2, 2, figsize=(12, 8.6))
    fig.suptitle("崩しの入口別に見るペナルティエリア到達（9試合・オープンプレーのみ）\n"
                 f"分母：ファイナルサードへ入った{n_ft}局面／うちエリア到達{n_box}局面"
                 "（コーナー／FKから次の保持交代までを除外）",
                 fontsize=13.5, fontweight="bold", color=NAVY)
    ax = axes[0][0]
    ft = [d["by_lane5"][l]["ft_phases"] for l in LANES5]
    bx = [d["by_lane5"][l]["box_phases"] for l in LANES5]
    ax.bar(SHORT, ft, color="#D9DEE6", label="入口の局面数")
    ax.bar(SHORT, bx, color=COL5, label="うちエリア到達")
    for i, l in enumerate(LANES5):
        ax.text(i, ft[i] + 5, f'{bx[i]}/{ft[i]}\n到達率{d["by_lane5"][l]["box_rate_pct"]}%',
                ha="center", fontsize=9, fontweight="bold")
    ax.set_ylim(0, max(ft) * 1.25); ax.set_ylabel("局面数")
    ax.set_title("① 入口の本数とエリア到達率", fontsize=11, fontweight="bold")
    ax.legend(fontsize=8, frameon=False, loc="upper center", bbox_to_anchor=(.5, -.14), ncol=2)
    ax.spines[["top", "right"]].set_visible(False)

    ax = axes[0][1]
    x, w = range(5), 0.38
    v1 = [d["by_lane5"][l]["xg_per_ft"] for l in LANES5]
    v2 = [d["by_lane5"][l]["xg_per_box"] for l in LANES5]
    ax.bar([i - w / 2 for i in x], v1, w, color=STEEL, label="入口1局面あたりxG")
    ax.bar([i + w / 2 for i in x], v2, w, color=NAVY, label="エリア到達1局面あたりxG")
    for i in x:
        ax.text(i - w / 2, v1[i] + .0015, f"{v1[i]:.3f}", ha="center", fontsize=8)
        ax.text(i + w / 2, v2[i] + .0015, f"{v2[i]:.3f}", ha="center", fontsize=8,
                fontweight="bold")
    ax.set_xticks(list(x)); ax.set_xticklabels(SHORT, fontsize=9)
    ax.set_ylim(0, max(v2) * 1.22); ax.set_ylabel("xG／局面")
    ax.set_title("② 入口レーン別のxG／局面", fontsize=11, fontweight="bold")
    ax.legend(fontsize=8, frameon=False); ax.spines[["top", "right"]].set_visible(False)

    ax = axes[1][0]
    lanes = list(LANES)
    methods = [("パス", NAVY), ("クロス", GOLD), ("運び・その他", GREEN),
               ("シュートの弾道", RED)]
    left = [0.0, 0.0, 0.0]
    for mm, c in methods:
        vals = [d["by_lane"][l]["methods"][mm]["pct"] or 0 for l in lanes]
        ax.barh([f'{l}\n({d["by_lane"][l]["box_phases"]}局面)' for l in lanes],
                vals, left=left, color=c, label=mm)
        for i, v in enumerate(vals):
            if v >= 8:
                ax.text(left[i] + v / 2, i, f"{v:.0f}%", ha="center", va="center",
                        color="white", fontsize=9, fontweight="bold")
        left = [a2 + b2 for a2, b2 in zip(left, vals)]
    ax.invert_yaxis(); ax.set_xlim(0, 100); ax.set_xlabel("最初のエリア進入の仕方（%）")
    ax.set_title("③ 最初のエリア進入の仕方（コーナーは母数外）",
                 fontsize=11, fontweight="bold")
    ax.legend(fontsize=8, frameon=False, ncol=4, loc="lower center", bbox_to_anchor=(.5, -.42))
    ax.spines[["top", "right"]].set_visible(False)

    ax = axes[1][1]
    ps = [p for p in d["players"] if p["player"] not in
          ("受け手なし（未完了等）", "シュート（選手進入なし）")][:8][::-1]
    names = [p["player"].split()[-1] for p in ps]
    for ln, c in [("中央", NAVY), ("ハーフスペース", GOLD), ("ワイド", STEEL)]:
        vals = [p["by_lane"][ln] for p in ps]
        starts = [sum(p["by_lane"][k] for k in LANES if LANES.index(k) < LANES.index(ln))
                  for p in ps]
        ax.barh(names, vals, left=starts, color=c, label=f"{ln}入口")
    for i, p in enumerate(ps):
        ax.text(p["n"] + .6, i, str(p["n"]), va="center", fontsize=9, fontweight="bold")
    ax.set_xlim(0, max(p["n"] for p in ps) * 1.18)
    ax.set_xlabel("受け手・保持者としてエリアへ入った局面数")
    ax.set_title("④ 進入した選手（上位8人）", fontsize=11, fontweight="bold")
    ax.text(0, -0.30, f'※{n_box}局面中{d["no_receiver_supply_n"]}局面は受け手なしの供給'
                      f'（未完了クロス等）、{d["shot_flight_entry_n"]}局面はシュート弾道',
            transform=ax.transAxes, fontsize=8.5, color=RED)
    ax.legend(fontsize=8, frameon=False, ncol=3, loc="lower center", bbox_to_anchor=(.5, -.42))
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(rect=[0, .02, 1, .93])
    fig.savefig(VIS / "U-07-fig3.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # 図4 ピッチ図
    fig, ax = plt.subplots(figsize=(8.5, 5.4))
    ax.set_facecolor("#EAF0E9")
    ax.add_patch(Rectangle((-34, 0), 68, 24, fill=False, lw=1.5, color=NAVY))
    ax.add_patch(Rectangle((-20.16, 0), 40.32, 16.5, fill=False, lw=2, color=NAVY))
    ax.add_patch(Rectangle((-9.16, 0), 18.32, 5.5, fill=False, lw=1.2, color=NAVY))
    for x in (-20.16, -9.16, 9.16, 20.16):
        ax.plot([x, x], [0, 24], color=STEEL, lw=1, ls="--", alpha=.7)
    ax.add_patch(Rectangle((-3.66, -1.2), 7.32, 1.2, fill=False, lw=2, color=NAVY))
    for ln, c in [("ワイド", STEEL), ("ハーフスペース", GOLD), ("中央", NAVY)]:
        pts = [p for p in d["entry_points"] if p["lane"] == ln]
        ax.scatter([-p["blx"] for p in pts], [p["depth_from_goalline"] for p in pts],
                   s=26, c=c, alpha=.72, edgecolors="white", linewidths=.4,
                   label=f'{ln}入口（{len(pts)}局面）')
    ax.text(-14.6, 18.5, "左ポケット", ha="center", fontsize=10, color=NAVY)
    ax.text(0, 18.5, "中央", ha="center", fontsize=10, color=NAVY)
    ax.text(14.6, 18.5, "右ポケット", ha="center", fontsize=10, color=NAVY)
    ax.set_xlim(-35, 35); ax.set_ylim(25, -3)
    ax.set_xticks([]); ax.set_ylabel("ゴールラインからの距離（m）")
    ax.set_title(f"最初のエリア進入点（点1つ＝1局面、全{n_box}局面・オープンプレーのみ）\n"
                 f"分母：ファイナルサード到達{n_ft}局面のうちエリア到達{n_box}局面／色＝崩しの入口レーン",
                 fontsize=12, fontweight="bold", color=NAVY)
    ax.legend(fontsize=9, frameon=True, loc="lower center", bbox_to_anchor=(.5, -.14), ncol=3)
    ax.spines[["top", "right", "bottom"]].set_visible(False)
    fig.tight_layout(); fig.savefig(VIS / "U-07-fig4.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


make_figures()
print("母数 ノジマ old", len(old_noj), "-> new", len(new_noj),
      {ln: sum(r["lane"] == ln for r in new_noj) for ln in LANES},
      "| 相手 old", len(rows["old"]["相手"]), "-> new", len(rows["new"]["相手"]))
print("再現チェック", json.dumps(published["recomputed_old"], ensure_ascii=False))
print("漏れチェック", out["diagnostics"]["new_segment_setpiece_leak_check"])
print("分割（ノジマ）", json.dumps({k: v for k, v in
      out["diagnostics"]["split_nojima"].items() if k != "cut_records"}, ensure_ascii=False))
print("停止球の置き直し", json.dumps(
    out["diagnostics"]["dead_ball_placement_check"]["by_label_kind"], ensure_ascii=False))
for c in out["old_vs_new"]:
    print(f'{c["table"]} | {c["metric"]} | {c["old_with_setpieces"]} -> {c["new_open_play"]}')

#!/usr/bin/env python3
"""T-12 残り（相手層／セカンドボール保持／頻度差の配置vs選択）2026-12-11夜 Q-005。

====================================================================
定義・分母（結果を見る前に固定。ここが正本で、結果を見てから動かさない）
====================================================================
母数: 既存明細 t12-long-central-why-2026-12-11.json の288本をそのまま使う
（9試合、保持局面の最初のイベントがGKパス種別7・8・10・11。ノジマ128本・
相手160本。30m以上はノジマ73/128本・相手59/160本）。接触の分類は
t12-gk-success-failure-reasons-2026-12-11.json（完了+1フレーム、FORMAT第9節19項）
を (side, date, tick) で結合し、帯別本数を機械照合する。守り切った直後の層は
daytime-t12-t16-2026-12-11.json のノジマ128行の defended を結合する（相手側に
同じ層は定義されていないため、相手に推測で付けない）。局面途中でGKへ戻して
蹴った分と種別24クリアは母数の外（両軍同条件）。セットプレーの再開イベントは
セカンドボールのイベント列から既存明細の時点で除外済み（スローイン・FK・
コーナー）。27.2.0の境界と相手GKの利き足は回答待ちのため層にしない。
座標は蹴ったチーム基準（lx+ = そのチームの左、ay+ = 攻撃方向、第9節18項）。
時間は90分制。決定C維持（記録と検証のみ、TI-07の試行提案はしない）。

(1) 相手層: 両軍を同じ物差しで並べる。
  - 距離帯は既存の4帯（30m未満／30〜40m／40〜50m／50m以上。距離=軌跡の弦）。
    第9節16項どおり帯ごとに前進成分・横成分の中央値と宛先レーン内訳を併記。
  - 宛先レーン = 軌跡終点のレーン（中央 |lx|<=9.16／ハーフスペース <=20.16／
    ワイド）。第9節17項のとおり未完了側の終点は未実現の行き先・投影が混ざる
    ため「奪われた場所」と読まない。
  - フリー受領 = 接触分類「フリーで受けた（相手4m超）」（完了+1フレームで
    接触点まで最寄り相手が4m超、受け手の記録あり）。割合は2つの分母を常に
    併記する: 主=その帯・層の全配球、補助=完了した配球だけ。
  - 50m以上・中央の本数（TI-07の判定指標の片方）は全配球分母と50m以上分母の
    両方で出す。
  - 頻度差（30m以上の割合の差）の内訳は、帯ごとの割合差（30〜40／40〜50／
    50m以上の各帯シェア差の合計=全体差）と、30m以上の宛先レーン別シェア差で
    会計的に分ける（因果の配分ではない）。

(2) セカンドボール保持: 既存明細の物差しをそのまま全層へ通す（新しい境界を
    作らない）。イベント列 = 蹴った後、完了時刻-1秒から+30秒までのボール
    イベント（シュート1-5・パス7/8/10/11・クロス12/13/15/16・クリア等24、
    再開除外、同じピリオド）。接触直前の相手接触を拾うため-1秒から始める。
  - 主窓 = 完了から10秒（感度5秒）。
  - 「保持を続けた側（代理）」= 窓の中でどちらかが先に2本連続でボール
    イベントを記録したか（既存 after10.established）。どちらも2本連続が
    無ければ「どちらも2本連続なし」として分母に残す（落とさない）。
  - 最初のイベントのチーム（先に触った側の代理）、窓内に蹴った側のイベントが
    1本でもあるか、も併記する。ボールイベントはタッチそのものではない
    （ヘディングの競り合いで触っただけではイベントにならないことがある）ため、
    「先に触った」は代理と明記する。
  - 層は事前に固定する: (a) 30m以上全部、(b) 距離帯別、(c) 競り合い・こぼれ層
    = 30m以上のうちフリー受領とピッチ外を除いた分（接触で争い・こぼれ・
    未完了があった球）、(d) 未完了層 = 30m以上で受け手の記録なし、
    (e) 50m以上・中央、(f) 最初のイベントが相手側だった分（相手が先に触った
    後の取り返しを見る層。分母はその層の本数）。
  - 直接完了した球では受け手の次のプレーが通常イベント列の先頭に来るため、
    (a) の数字は直接の成否を多く含む。セカンドボールとして読む主層は
    (c)(d)(f) で、(a) は全体像として置く。

(3) 頻度差の配置vs選択: 「前向き90度以内＋GKより10m以上前」のつなぎ先を、
    既存値（守り切った直後のノジマ: 長く蹴った6/38本・短く出した13/27本。
    daytime-slot-audit-scrutiny-2026-12-11.py）の定義のまま両軍288本へ通す。
  - 候補 = 蹴ったフレームでGK本人から30m未満の味方フィールド選手。
  - 条件 = 最寄り相手3m以上（フリー）かつ GKと味方を結ぶ線分の内側10〜90%で
    相手まで2m超（コース非遮断）かつ 身体の向き（fmlens angleの機械集計）が
    相手ゴール中央へ90度以内 かつ 味方の ay が軌跡始点の ay +10m以上。
    1人でもいれば「つなぎ先あり」。
  - 既存値の母数の確認を先に行う: ノジマ守り切った直後65本（30m以上38本・
    30m未満27本）で 6/38・13/27 を再現できなければ集計を止める（assert）。
  - 主判定 = つなぎ先の有無で分けたときの30m以上の割合（両軍）。補助に
    40m以上（30〜40mはフリーなSBへの斜めの球が主で、競り合い球ではないため）
    と50m以上・中央も同じ切り方で出す。
  - 差の分け方（会計、因果ではない）: ノジマの層別割合を相手のつなぎ先あり
    割合で重み付けし直した標準化値と、その逆を出す。「配置で説明される分」は
    標準化で縮んだ分までを指し、残りを選択・指示・能力・相手のプレスのどれか
    一つに決めない。つなぎ先の有無自体が相手のプレスと自軍の配置の合成で
    あることも明記する。
  - 小さいセルは本数を必ず併記し、割合だけを引用しない。Wilson 95%区間を
    主セルに付ける。

追加列（talk-prepの欠け。既存JSONは壊さず本束の明細に足す）:
  蹴ったフレームから、つなぎ先候補全員の身体の向き（ゴール中央への角度）・
  位置・最寄り相手・コース余裕、スコア状態（蹴ったチーム基準: リード／同点／
  ビハインド、フレームの goals）、プレス強度の代理3つ（GKへの最寄り相手距離、
  GKから15m以内の相手人数、相手フィールド選手のうち最も自陣ゴール側にいる
  選手の ay = 相手前線の高さの代理。値が小さいほど深く来ている）。
  スコア・プレスの層別は記述のみ（プレスはGKへの最寄り相手10m未満／10m以上で
  事前固定。結果を見て境界を動かさない）。

出力: t12-remaining-2026-12-11.json（明細288行＋表）/ -fig1.png
再実行: python3 t12-remaining-2026-12-11.py
"""
import collections, importlib.util, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as FM  # noqa: E402

_spec = importlib.util.spec_from_file_location("LC", BASE / "t12-long-central-why-2026-12-11.py")
LC = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(LC)
B = LC.B

OUT = BASE / "t12-remaining-2026-12-11.json"
SIDES = ["ノジマ", "相手"]
BANDS = ["30m未満", "30〜40m", "40〜50m", "50m以上"]
LANES = ["中央", "ハーフスペース", "ワイド"]
FREE = "フリーで受けた（相手4m超）"
OUT_PITCH = "ピッチ外"
EXPECTED = {"ノジマ": {"30m未満": 55, "30〜40m": 15, "40〜50m": 16, "50m以上": 42},
            "相手": {"30m未満": 101, "30〜40m": 8, "40〜50m": 14, "50m以上": 37}}


def med(xs, nd=2):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), nd) if xs else None


def rate(k, n):
    """分母つきの割合＋Wilson 95%区間。"""
    if not n:
        return dict(k=k, n=n, pct=None, wilson95=None)
    p, z = k / n, 1.959964
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return dict(k=k, n=n, pct=round(100 * p, 1),
                wilson95=[round(100 * max(0.0, c - h), 1), round(100 * min(1.0, c + h), 1)])


def angle_between(u, v):
    if u is None or math.hypot(*v) < 1e-9:
        return None
    c = (u[0] * v[0] + u[1] * v[1]) / math.hypot(*v)
    return round(math.degrees(math.acos(max(-1.0, min(1.0, c)))), 1)


# ---------------------------------------------------------------- 明細の結合
src = json.loads((BASE / "t12-long-central-why-2026-12-11.json").read_text(encoding="utf-8"))
reasons = {(r["side"], r["date"], r["tick"]): r for r in json.loads(
    (BASE / "t12-gk-success-failure-reasons-2026-12-11.json").read_text(encoding="utf-8"))["rows"]}
day = json.loads((BASE / "daytime-t12-t16-2026-12-11.json").read_text(encoding="utf-8"))
defended = {(r["date"], r["tick"]): r["defended"] for r in day["T-12（旧U-12）"]["rows"]}

rows = []
for r in src["rows"]:
    s = reasons[(r["side"], r["date"], r["tick"])]
    assert s["band"] == r["band"] and s["dist"] == r["dist"]
    rows.append(dict(
        side=r["side"], team=r["team"], date=r["date"], opponent=r["opponent"],
        tick=r["tick"], minute=r["minute"], type=r["type"], flags=r["flags"],
        beleza=r["beleza"], dist=r["dist"], band=r["band"], fwd=r["fwd"], lat=r["lat"],
        start_lx=r["start_lx"], start_ay=r["start_ay"], end_lx=r["end_lx"], end_ay=r["end_ay"],
        end_lane=r["end_lane"], end_third=r["end_third"],
        receiver_recorded=r["receiver_recorded"], completion_tick=r["completion_tick"],
        contact_reason=s["reason"], contact=s["contact"], d_opp_at_contact=s["d_opp"],
        free_reception=s["reason"] == FREE,
        central50=bool(r["dist"] >= 50 and r["end_lane"] == "中央"),
        defended=defended.get((r["date"], r["tick"])) if r["side"] == "ノジマ" else None,
        events_after=r["events_after"], after5=r["after5"], after10=r["after10"],
        df_free5_at_kick=r["df_free5_at_kick"], halfL=r["halfL"],
    ))
BASELINE_DATES = {"2029-08-26","2029-09-01","2029-09-16","2029-09-22","2029-09-26","2029-10-07","2029-10-13","2029-10-20","2029-10-24"}  # Q-147当日分: 門は既存9試合分の部分集合で再現（Q-132と同形）
rows_b = [r for r in rows if r["date"] in BASELINE_DATES]
assert len(rows_b) == 288
for side in SIDES:
    for b in BANDS:
        assert sum(r["side"] == side and r["band"] == b for r in rows_b) == EXPECTED[side][b], (side, b)
assert sum(r["side"] == "ノジマ" and r["defended"] for r in rows_b) == 65

# ------------------------------------------------- 元フレームから追加列（蹴った瞬間）
by_date = collections.defaultdict(list)
for r in rows:
    by_date[r["date"]].append(r)

for m in B.collect_matches():
    if m["date"] not in by_date:
        continue
    frames, _events = B.parse(m["path"])
    frames = [f for f in frames if f["period"] < 3]
    B.ORIENT.clear()
    for period in (1, 2):
        ys = [p[5] for f in frames[::200] if f["period"] == period
              for p in f["players"] if p[0] == 0 and p[4]]
        if ys:
            B.ORIENT[period] = -1 if sum(ys) / len(ys) > 0 else 1
    by_tick = {f["tick"]: f for f in frames}

    for r in by_date[m["date"]]:
        team = r["team"]
        sign = 1 if team == "home" else -1
        f = by_tick[r["tick"]]
        per = f["period"]
        s_orient = B.ORIENT.get(per, -1 if per == 1 else 1)
        halfL = r["halfL"]
        P = []
        for p in f["players"]:
            if not p[4]:
                continue
            lx, ay = B.norm(per, p[3], p[5])
            ang = p[6] if len(p) > 6 else 361
            vec = None
            if ang is not None and ang < 361:
                th = math.radians(ang)
                vec = (sign * (-s_orient * math.sin(th)), sign * (s_orient * math.cos(th)))
            ev_slot = p[0] - (18 if p[2] == "away" else 0)
            P.append(dict(slot=p[0], ev_slot=ev_slot, pid=p[1], team=p[2],
                          own=p[2] == team, gk=ev_slot == 0,
                          lx=round(sign * lx, 2), ay=round(sign * ay, 2), angle=ang, _vec=vec))
        assert len(P) == 22, (r["date"], r["tick"], len(P))
        gk = next(p for p in P if p["own"] and p["gk"])
        opps = [p for p in P if not p["own"] and not p["gk"]]
        mates = [p for p in P if p["own"] and not p["gk"]]

        cands = []
        for p in mates:
            vx, vy = p["lx"] - gk["lx"], p["ay"] - gk["ay"]
            dist = math.hypot(vx, vy)
            if dist >= 30:
                continue
            nearest = min(math.hypot(p["lx"] - o["lx"], p["ay"] - o["ay"]) for o in opps)
            ds = []
            for o in opps:
                t = ((o["lx"] - gk["lx"]) * vx + (o["ay"] - gk["ay"]) * vy) / dist ** 2 if dist else 0
                if 0.1 <= t <= 0.9:
                    ds.append(math.hypot(o["lx"] - (gk["lx"] + t * vx),
                                         o["ay"] - (gk["ay"] + t * vy)))
            clearance = min(ds) if ds else 99.0
            facing = angle_between(p["_vec"], (0 - p["lx"], halfL - p["ay"]))
            cands.append(dict(
                pid=p["pid"], ev_slot=p["ev_slot"], lx=p["lx"], ay=p["ay"],
                lane=FM.lane_of(p["lx"]), dist_from_gk=round(dist, 2),
                ay_rel_start=round(p["ay"] - r["start_ay"], 2),
                nearest_opp_m=round(nearest, 2), course_clearance_m=round(clearance, 2),
                facing_goal_deg=facing, angle_raw=p["angle"],
                free=nearest >= 3, course_open=clearance > 2,
                outlet=bool(nearest >= 3 and clearance > 2 and facing is not None
                            and facing <= 90 and p["ay"] >= r["start_ay"] + 10)))
        r["outlet_candidates_within30"] = cands
        r["outlet_forward90_10m"] = any(c["outlet"] for c in cands)
        r["outlet_n"] = sum(c["outlet"] for c in cands)
        r["free_open_n"] = sum(c["free"] and c["course_open"] for c in cands)
        r["gk_at_kick"] = dict(lx=gk["lx"], ay=gk["ay"], pid=gk["pid"])
        # プレス強度の代理（事前固定の3つ）
        r["press_nearest_opp_to_gk_m"] = round(min(
            math.hypot(gk["lx"] - o["lx"], gk["ay"] - o["ay"]) for o in opps), 2)
        r["press_opp_within15m_of_gk"] = sum(
            math.hypot(gk["lx"] - o["lx"], gk["ay"] - o["ay"]) <= 15 for o in opps)
        r["press_deepest_opp_ay"] = round(min(o["ay"] for o in opps), 2)
        # スコア状態（蹴ったチーム基準）
        own_g, opp_g = f[team]["goals"], f["away" if team == "home" else "home"]["goals"]
        r["score_own"], r["score_opp"] = own_g, opp_g
        r["score_state"] = "リード" if own_g > opp_g else "ビハインド" if own_g < opp_g else "同点"
        r["period"] = per

# 既存値の再現（母数確認。合わなければ止める）
dl = [r for r in rows_b if r["side"] == "ノジマ" and r["defended"] and r["dist"] >= 30]
ds_ = [r for r in rows_b if r["side"] == "ノジマ" and r["defended"] and r["dist"] < 30]
repro = dict(defended_long=rate(sum(r["outlet_forward90_10m"] for r in dl), len(dl)),
             defended_short=rate(sum(r["outlet_forward90_10m"] for r in ds_), len(ds_)))
assert (repro["defended_long"]["k"], repro["defended_long"]["n"]) == (6, 38), repro
assert (repro["defended_short"]["k"], repro["defended_short"]["n"]) == (13, 27), repro

# ---------------------------------------------------------------- 表
def cell(xs):
    done = [r for r in xs if r["receiver_recorded"]]
    return dict(
        n=len(xs), completed=rate(len(done), len(xs)),
        free_reception_all=rate(sum(r["free_reception"] for r in xs), len(xs)),
        free_reception_of_completed=rate(sum(r["free_reception"] for r in done), len(done)),
        fwd_median=med([r["fwd"] for r in xs]), lat_median=med([r["lat"] for r in xs]),
        dist_median=med([r["dist"] for r in xs]),
        lanes={ln: sum(r["end_lane"] == ln for r in xs) for ln in LANES},
        reasons=dict(collections.Counter(r["contact_reason"] for r in xs).most_common()))


tables = {}

# (1) 相手層
layer = {}
for side in SIDES:
    all_s = [r for r in rows if r["side"] == side]
    layer[side] = dict(
        all=cell(all_s),
        long30=rate(sum(r["dist"] >= 30 for r in all_s), len(all_s)),
        long40=rate(sum(r["dist"] >= 40 for r in all_s), len(all_s)),
        central50_all=rate(sum(r["central50"] for r in all_s), len(all_s)),
        central50_of_50plus=rate(sum(r["central50"] for r in all_s),
                                 sum(r["dist"] >= 50 for r in all_s)),
        bands={b: dict(share_of_all=rate(sum(r["band"] == b for r in all_s), len(all_s)),
                       **cell([r for r in all_s if r["band"] == b])) for b in BANDS},
        band_x_lane={b: {ln: cell([r for r in all_s if r["band"] == b and r["end_lane"] == ln])
                         for ln in LANES} for b in BANDS},
        long30_lanes={ln: rate(sum(r["dist"] >= 30 and r["end_lane"] == ln for r in all_s),
                               len(all_s)) for ln in LANES},
        score={k: dict(n=sum(r["score_state"] == k for r in all_s),
                       long30=rate(sum(r["score_state"] == k and r["dist"] >= 30 for r in all_s),
                                   sum(r["score_state"] == k for r in all_s)))
               for k in ("リード", "同点", "ビハインド")},
        press=dict(
            nearest_opp_median=med([r["press_nearest_opp_to_gk_m"] for r in all_s]),
            opp_within15_median=med([r["press_opp_within15m_of_gk"] for r in all_s]),
            deepest_opp_ay_median=med([r["press_deepest_opp_ay"] for r in all_s]),
            near10=dict(
                n=sum(r["press_nearest_opp_to_gk_m"] < 10 for r in all_s),
                long30=rate(sum(r["press_nearest_opp_to_gk_m"] < 10 and r["dist"] >= 30
                                for r in all_s),
                            sum(r["press_nearest_opp_to_gk_m"] < 10 for r in all_s))),
            far10=dict(
                n=sum(r["press_nearest_opp_to_gk_m"] >= 10 for r in all_s),
                long30=rate(sum(r["press_nearest_opp_to_gk_m"] >= 10 and r["dist"] >= 30
                                for r in all_s),
                            sum(r["press_nearest_opp_to_gk_m"] >= 10 for r in all_s)))),
    )
diff = dict(
    long30_pp=round(layer["ノジマ"]["long30"]["pct"] - layer["相手"]["long30"]["pct"], 1),
    by_band_pp={b: round(100 * (EXPECTED["ノジマ"][b] / 128 - EXPECTED["相手"][b] / 160), 1)
                for b in BANDS[1:]},
    by_long30_lane_pp={ln: round(layer["ノジマ"]["long30_lanes"][ln]["pct"]
                                 - layer["相手"]["long30_lanes"][ln]["pct"], 1) for ln in LANES},
)
tables["opponent_layer"] = dict(sides=layer, frequency_diff=diff)

# (2) セカンドボール保持
def second_ball(xs):
    def est(win):
        c = collections.Counter(r[win]["established"] for r in xs)
        return dict(own=rate(c.get("蹴った側", 0), len(xs)),
                    opp=rate(c.get("相手側", 0), len(xs)),
                    neither=rate(c.get("どちらも2本連続なし", 0), len(xs)))
    first = [r["events_after"][0]["own"] if r["events_after"] else None for r in xs]
    return dict(
        n=len(xs),
        first_event_own=rate(sum(x is True for x in first), len(xs)),
        first_event_opp=rate(sum(x is False for x in first), len(xs)),
        no_event_30s=sum(x is None for x in first),
        established10=est("after10"), established5=est("after5"),
        own_event_within10=rate(sum(r["after10"]["own_event"] for r in xs), len(xs)),
        own_event_within5=rate(sum(r["after5"]["own_event"] for r in xs), len(xs)),
        completed=rate(sum(r["receiver_recorded"] for r in xs), len(xs)))


sb = {}
for side in SIDES:
    a = [r for r in rows if r["side"] == side]
    long30 = [r for r in a if r["dist"] >= 30]
    contest = [r for r in long30 if not r["free_reception"] and r["contact_reason"] != OUT_PITCH]
    sb[side] = dict(
        a_long30_all=second_ball(long30),
        b_bands={b: second_ball([r for r in a if r["band"] == b]) for b in BANDS[1:]},
        c_contest_loose=second_ball(contest),
        c_contest_loose_reasons=dict(collections.Counter(
            r["contact_reason"] for r in contest).most_common()),
        d_incomplete30=second_ball([r for r in long30 if not r["receiver_recorded"]]),
        e_central50=second_ball([r for r in a if r["central50"]]),
        f_opp_first30=second_ball([r for r in long30
                                   if r["events_after"] and not r["events_after"][0]["own"]]),
        f_own_first30=second_ball([r for r in long30
                                   if r["events_after"] and r["events_after"][0]["own"]]),
        short30_reference=second_ball([r for r in a if r["dist"] < 30]),
    )
tables["second_ball"] = sb

# (3) 配置vs選択
def outlet_table(xs, pred):
    yes = [r for r in xs if r["outlet_forward90_10m"]]
    no = [r for r in xs if not r["outlet_forward90_10m"]]
    return dict(all=rate(sum(pred(r) for r in xs), len(xs)),
                outlet_yes=rate(sum(pred(r) for r in yes), len(yes)),
                outlet_no=rate(sum(pred(r) for r in no), len(no)))


PREDS = {"long30": lambda r: r["dist"] >= 30, "long40": lambda r: r["dist"] >= 40,
         "central50": lambda r: r["central50"]}
cfg = {}
for side in SIDES:
    a = [r for r in rows if r["side"] == side]
    cfg[side] = dict(
        outlet_presence=rate(sum(r["outlet_forward90_10m"] for r in a), len(a)),
        outlet_n_median=med([r["outlet_n"] for r in a]),
        free_open_n_median=med([r["free_open_n"] for r in a]),
        **{k: outlet_table(a, p) for k, p in PREDS.items()},
        by_band_outlet={b: rate(sum(r["outlet_forward90_10m"] for r in a if r["band"] == b),
                                sum(r["band"] == b for r in a)) for b in BANDS},
    )
# ノジマの層（守り切った直後／それ以外）
for name, xs in (("defended", [r for r in rows if r["side"] == "ノジマ" and r["defended"]]),
                 ("other", [r for r in rows if r["side"] == "ノジマ" and not r["defended"]])):
    cfg[f"ノジマ_{name}"] = dict(
        outlet_presence=rate(sum(r["outlet_forward90_10m"] for r in xs), len(xs)),
        **{k: outlet_table(xs, p) for k, p in PREDS.items()})


def standardize(key):
    """層別割合×相手側のつなぎ先あり割合（会計。因果の配分ではない）。"""
    out = {}
    for side, other in (("ノジマ", "相手"), ("相手", "ノジマ")):
        w = cfg[other]["outlet_presence"]["k"] / cfg[other]["outlet_presence"]["n"]
        t = cfg[side][key]
        py = t["outlet_yes"]["k"] / t["outlet_yes"]["n"] if t["outlet_yes"]["n"] else None
        pn = t["outlet_no"]["k"] / t["outlet_no"]["n"] if t["outlet_no"]["n"] else None
        out[f"{side}_at_{other}_outlet_share_pct"] = (
            round(100 * (w * py + (1 - w) * pn), 1) if py is not None and pn is not None else None)
    out["observed_pct"] = {s: cfg[s][key]["all"]["pct"] for s in SIDES}
    out["observed_diff_pp"] = round(cfg["ノジマ"][key]["all"]["pct"] - cfg["相手"][key]["all"]["pct"], 1)
    std = out["ノジマ_at_相手_outlet_share_pct"]
    out["diff_after_standardizing_nojima_pp"] = (
        round(std - cfg["相手"][key]["all"]["pct"], 1) if std is not None else None)
    return out


cfg["standardization"] = {k: standardize(k) for k in PREDS}
# 診断（結果が予想と逆向きだったため追加した記述のみ。境界を作って判定には使わない）:
# つなぎ先の有無が蹴る状況（GKの始点の高さ・プレス）とどう重なるか。
cfg["diagnostic_situation_by_outlet"] = {
    side: {lab: dict(
        n=len(xs), start_ay_median=med([r["start_ay"] for r in xs]),
        gk_ay_median=med([r["gk_at_kick"]["ay"] for r in xs]),
        press_nearest_median=med([r["press_nearest_opp_to_gk_m"] for r in xs]),
        deepest_opp_ay_median=med([r["press_deepest_opp_ay"] for r in xs]),
        bands=dict(collections.Counter(r["band"] for r in xs)),
        score=dict(collections.Counter(r["score_state"] for r in xs)))
        for lab, xs in (("outlet_yes", [r for r in rows if r["side"] == side
                                        and r["outlet_forward90_10m"]]),
                        ("outlet_no", [r for r in rows if r["side"] == side
                                       and not r["outlet_forward90_10m"]]))}
    for side in SIDES}
tables["configuration_vs_choice"] = cfg

result = dict(
    definitions="スクリプト冒頭（t12-remaining-2026-12-11.py）が正本。母数288本（ノジマ128・相手160）、"
                "フリー受領=完了+1フレームで相手4m超、セカンドボール主窓10秒・2本連続の代理、"
                "つなぎ先=30m未満・相手3m以上・コース2m超・前向き90度以内・GKより10m以上前",
    reproduction=dict(existing_6of38_13of27=repro,
                      note="既存値の母数はノジマ守り切った直後65本（30m以上38・30m未満27）で、全128本ではない"),
    diagnostics=dict(
        rows=len(rows),
        angle_missing_candidates=sum(c["facing_goal_deg"] is None for r in rows
                                     for c in r["outlet_candidates_within30"]),
        candidates_total=sum(len(r["outlet_candidates_within30"]) for r in rows),
        no_event_30s=sum(not r["events_after"] for r in rows),
        opponent_matches=sorted({r["date"] for r in rows if r["side"] == "相手"}),
        note="相手は9試合合算でリーグ平均ではない。27.2.0境界・相手GK利き足は未確認のため層にしていない"),
    tables=tables, rows=rows)
OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(dict(reproduction=repro, diff=diff,
                      diagnostics=result["diagnostics"]), ensure_ascii=False, indent=1))
for side in SIDES:
    print(side, "outlet", cfg[side]["outlet_presence"], "long30", cfg[side]["long30"])
print("std", json.dumps(cfg["standardization"], ensure_ascii=False))
for side in SIDES:
    for k in ("a_long30_all", "c_contest_loose", "d_incomplete30", "e_central50", "f_opp_first30"):
        print(side, k, json.dumps(sb[side][k], ensure_ascii=False))

# ---------------------------------------------------------------- 図
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "Noto Sans CJK JP"
plt.rcParams["axes.unicode_minus"] = False
NAVY, TEAL, RED, GREY, GOLD = "#14365e", "#0e7c7b", "#c2504a", "#9aa3ad", "#e0a100"

fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.2))
fig.suptitle("T-12 GK配球の残り: 相手層／配置vs選択／セカンドボール（9試合、ノジマ128本・相手160本）",
             fontsize=13, fontweight="bold")

ax = axes[0]
x = range(len(BANDS))
for i, (side, col) in enumerate((("ノジマ", NAVY), ("相手", TEAL))):
    vals = [layer[side]["bands"][b]["share_of_all"]["pct"] for b in BANDS]
    ns = [layer[side]["bands"][b]["n"] for b in BANDS]
    bars = ax.bar([v + (i - 0.5) * 0.38 for v in x], vals, 0.38, label=side, color=col)
    for bar, v, n in zip(bars, vals, ns):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 1.2, f"{n}本\n{v}%", ha="center", fontsize=8)
ax.set_xticks(list(x)); ax.set_xticklabels(BANDS, fontsize=9)
ax.set_ylabel("全配球に占める割合（%）"); ax.set_ylim(0, 78); ax.legend(frameon=False)
ax.set_title("距離帯の内訳（頻度差はどこに出るか）", fontsize=11)
ax.spines[["top", "right"]].set_visible(False)

ax = axes[1]
labels, vals, cols, notes = [], [], [], []
for side, col in (("ノジマ", NAVY), ("相手", TEAL)):
    for lab, key in (("つなぎ先あり", "outlet_yes"), ("つなぎ先なし", "outlet_no")):
        t = cfg[side]["long30"][key]
        labels.append(f"{side}\n{lab}"); vals.append(t["pct"] or 0)
        cols.append(col if key == "outlet_yes" else GREY)
        notes.append(f"{t['k']}/{t['n']}本\n{t['pct']}%")
bars = ax.bar(range(4), vals, 0.62, color=cols)
for bar, v, n in zip(bars, vals, notes):
    ax.text(bar.get_x() + bar.get_width() / 2, v + 1.5, n, ha="center", fontsize=8.5)
ax.set_xticks(range(4)); ax.set_xticklabels(labels, fontsize=9)
ax.set_ylabel("30m以上へ蹴った割合（%）"); ax.set_ylim(0, 92)
ax.set_title("前向き90度以内＋GKより10m以上前の\nつなぎ先の有無で分ける", fontsize=11)
ax.spines[["top", "right"]].set_visible(False)

ax = axes[2]
cats = [("競り合い・こぼれ層\n（30m以上、フリー受領と\nピッチ外を除く）", "c_contest_loose"),
        ("未完了層\n（30m以上・受け手なし）", "d_incomplete30"),
        ("50m以上・中央", "e_central50")]
y = []
ticklabels = []
pos = 0
for lab, key in cats:
    for side in SIDES:
        t = sb[side][key]
        own = t["established10"]["own"]; opp = t["established10"]["opp"]
        nei = t["established10"]["neither"]
        ax.barh(pos, own["pct"], 0.58, color=NAVY if side == "ノジマ" else TEAL)
        ax.barh(pos, nei["pct"], 0.58, left=own["pct"], color="#d7dce2")
        ax.barh(pos, opp["pct"], 0.58, left=own["pct"] + nei["pct"], color=RED)
        ax.text(101.5, pos, f"蹴った側{own['k']}／どちらも{nei['k']}／相手{opp['k']}（{t['n']}本）",
                va="center", fontsize=8)
        y.append(pos); ticklabels.append(f"{lab}\n{side}" if side == "ノジマ" else side)
        pos += 1
    pos += 0.6
ax.set_yticks(y); ax.set_yticklabels(ticklabels, fontsize=8.5)
ax.invert_yaxis(); ax.set_xlim(0, 168); ax.set_xticks([0, 25, 50, 75, 100])
ax.set_xlabel("完了から10秒で先に2本連続のボールイベントを記録した側（%）", fontsize=9)
ax.set_title("セカンドボール保持（代理）", fontsize=11)
ax.spines[["top", "right"]].set_visible(False)

fig.text(0.01, 0.01, "物差し: 距離=軌跡の弦（未完了側の終点は投影が混ざる、FORMAT第9節17項）／接触=完了+1フレーム（第9節19項）／"
                     "身体の向きはfmlens angleの機械集計／相手は9試合合算でリーグ平均ではない／決定C維持",
         fontsize=8, color="#444444")
fig.tight_layout(rect=(0, 0.045, 1, 0.93))
fig.savefig(BASE / "t12-remaining-2026-12-11-fig1.png", dpi=180)
print("wrote", OUT.name, "t12-remaining-2026-12-11-fig1.png")

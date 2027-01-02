#!/usr/bin/env python3
"""T-12続き: GKからパスが成功した理由・成功しなかった理由の割合（2026-12-11）。

ユーザー指示「どうしてGKからパス成功したか、どうして成功しなかったか、
それぞれ理由を調べて、割合をグラフにして」。

母数は正本 t12-long-central-why-2026-12-11.json の288本（9試合、ノジマ128=
30m未満55/30〜40m15/40〜50m16/50m以上42、相手160=101/8/14/37）をそのまま使い、
帯別本数・完了本数を機械照合してから生フレームへ再接続する。物差しは
FORMAT.md 第9節13・16・17・18（lx+ = 蹴ったチームの左、ay+ = 攻撃方向。
距離帯には前進/横成分と宛先レーンを併記、種別10の終点は投影が混ざる）。

瞬間は t12-50m-contest-2026-12-11.py の校正をそのまま全288本へ拡張する:
主測定は完了フレーム+1（表示遅れは約1フレームで、+2のボールは接触の後に
逸れた後）。短い球でも同じ校正が成り立つかは、帯別に完了+0〜+3の
「受け手→ボール」「最寄り相手→ボール」「ボール→軌跡終点」「ボールの高さ」
を測って診断に出し、+0/+2版の分類を感度として明細に持つ。正本の
ball_at_completion（+2）とは全288本で一致を機械確認する。
50m以上の79本は既存 t12-50m-contest の分類と本単位で不一致0を確認する
（成功は既存「通った」を理由3区分へ割るだけ、失敗は既存分類と同一）。

受け手代理は50m版と同一: 通った球は記録の受け手、通らなかった球は接触点に
一番近い味方（GK除く）。最寄り相手もGK除く。

「理由」の定義（集計前に固定。優先順位つき排他分類、合計は288本に一致）:
ここで言う理由は因果の証明ではなく、接触直前フレームで観測できる形の分類
である。「フリーだったから通った」は、相手が届かない距離で受けた形だった、
という観測までを指す。なぜフリーになれたか（配置・指示・相手のプレス）は
この分類では測っていない。

境界は50m版の2m/4mを成功側にも対称に使う。根拠は50m版と同一で、同じ
ボールを競る2人は接触点からおおむね1m前後に入り、フレーム間隔0.25秒と
表示遅れ補正の残り誤差を見て甘い側の2mを「体が入っている」の境界に置く。
4mは2歩以上離れた場所で、その瞬間にボールへ体を入れられない距離。
成功側で「フリー」を相手4m超に置くのはこの裏返しで、接触の瞬間に
競り合いへ参加できる相手がいなかった、という意味である。2〜4mは灰色として
分け、二分に押し込まない。感度としてフリー境界3m/5m版も出す。

成功（受け手の記録あり。距離は一番近い相手から接触点まで）:
  S1 フリーで受けた: 相手が4m超（競り合い自体が起きていない）。
  S2 相手は近くにいたが届かなかった: 相手が2m超4m以内（1歩遠かった）。
  S3 付かれていたが収めた: 相手が2m以内（競り合い・マーク付きで通った）。
  「大外で競争なし」「手前で迎えに行けた」は上の3区分と重なる概念なので
  排他分類には並べず、補助内訳として宛先レーン（中央/ハーフスペース/
  ワイド）・リード（蹴った瞬間の受け手→終点、前方向成分が負=終点が本人の
  手前）・相手距離の中央値を分類ごとに併記する。

失敗（50m版の分類をそのまま全帯へ。距離は受け手代理から接触点まで）:
  F1 ピッチ外: 種別11、または接触点がピッチの外（50m版の「その他」）。
  F2 途中で切られた（代理）: 正本 ball_progress<0.90（完了+2の実ボールが
     弦の90%未満で止まった。種別10の終点は投影が混ざるため代理と明記。
     40m級でも終点の4m以上手前であり、受け手の競り合い以前の話になる）。
  F3 競り合い成立したが負けた: 受け手代理が2m以内。
  F4 近くまでは来たが体は入っていない: 2m超4m以内。
  F5 競り合いすら届いていない: 4m超（受け手がボールの手前に残ったか
     先にいたかは補助で確認する）。
  F3は「場にはいたが記録上通らなかった」までで、ヘディングの競り合い
  そのものに負けたのか触ったが収まらなかったのかは分けられない。

ノジマと相手の違いが「理由の質」か「配分（どの帯に入る頻度）」かは、
帯別成功率を相手の帯配分で重み付けし直す標準化（およびその逆）で見る。
帯は粗い4帯で、帯の中の宛先・前進成分の違いは標準化では消えない。

出力: t12-gk-success-failure-reasons-2026-12-11.json / -fig1.png / -fig2.png / -fig3.png
再実行: python3 t12-gk-success-failure-reasons-2026-12-11.py（--figures-only で図だけ）
"""
import bisect, collections, importlib.util, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))

# 50m版（校正・分類・パーサー・描画設定）をそのまま再利用する
_spec = importlib.util.spec_from_file_location("CT", BASE / "t12-50m-contest-2026-12-11.py")
CT = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(CT)
LC, B = CT.LC, CT.B
# --- Q-205 乙群読み替え (Q-132/Q-147の前例): 門は既存9試合分の部分集合で旧件数を再現する ---
BASELINE_DATES = {"2029-08-26", "2029-09-01", "2029-09-16", "2029-09-22", "2029-09-26",
                  "2029-10-07", "2029-10-13", "2029-10-20", "2029-10-24"}
SENDAI_DATE = "2029-10-27"
def _base(rows):
    return [r for r in rows if r["date"] in BASELINE_DATES]


OUT = BASE / "night-q205-t12-reasons-2026-12-14.json"
SIDES = ["ノジマ", "相手"]
BANDS = ["30m未満", "30〜40m", "40〜50m", "50m以上"]
S1, S2, S3 = ("フリーで受けた（相手4m超）", "相手は近くにいたが届かなかった（2〜4m）",
              "付かれていたが収めた（相手2m以内）")
F3, F4, F5, F2, F1 = ("競り合い成立したが負けた", "近くまでは来たが体は入っていない",
                      "競り合いすら届いていない", "途中で切られた（代理）", "ピッチ外")
SUCCESS, FAILURE = [S1, S2, S3], [F3, F4, F5, F2, F1]
CATS = SUCCESS + FAILURE
SHORT = {S1: "フリーで受けた", S2: "相手が1歩遠かった", S3: "付かれていたが収めた",
         F3: "競り合い成立・負け", F4: "近くまで（2〜4m）", F5: "届いていない（4m超）",
         F2: "途中で切られた", F1: "ピッチ外"}
COLORS = {S1: "#0e7c7b", S2: "#57b8a2", S3: "#14365e",
          F3: "#e0a100", F4: "#7c5cbf", F5: "#c2504a", F2: "#6b7280", F1: "#222222"}
EXPECTED = {"ノジマ": {"30m未満": (55, 55), "30〜40m": (15, 15), "40〜50m": (16, 11),
                       "50m以上": (42, 6)},
            "相手": {"30m未満": (101, 101), "30〜40m": (8, 8), "40〜50m": (14, 8),
                     "50m以上": (37, 9)}}


def med(xs, nd=2):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), nd) if xs else None


def pct(n, d, nd=1):
    return round(100 * n / d, nd) if d else None


def reason(r, d_own, d_opp, contact, free_m=4.0):
    """排他分類。失敗側は50m版 CT.classify と同一の優先順位（ピッチ外→途中→距離）。"""
    if r["receiver_recorded"]:
        if d_opp <= 2.0:
            return S3
        return S2 if d_opp <= free_m else S1
    bx, by = contact
    if r["type"] == 11 or abs(bx) > CT.HALF_W + 0.5 or abs(by) > CT.HALF_L + 0.5:
        return F1
    if (r["ball_progress"] or 1) < 0.90:
        return F2
    if d_own <= 2.0:
        return F3
    return F4 if d_own <= 4.0 else F5


def extract():
    src = json.loads((BASE / "night-q205-t12-long-central-2026-12-14.json").read_text(encoding="utf-8"))
    rec = json.loads((BASE / "night-q205-t12-receivers-2026-12-14.json").read_text(encoding="utf-8"))
    id2name = {int(k): v for k, v in rec["nojima_id2name"].items()}
    profiles = rec["role_profiles"]
    rows = [dict(r) for r in src["rows"]]
    # 正本との機械照合（帯別本数・完了）
    assert len(_base(rows)) == 288 and len(rows) == 329, len(rows)
    for s in SIDES:
        for b in BANDS:
            xs = [r for r in _base(rows) if r["side"] == s and r["band"] == b]
            assert (len(xs), sum(r["receiver_recorded"] for r in xs)) == EXPECTED[s][b], (s, b)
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
        ticks = [f["tick"] for f in frames]
        by_tick = {f["tick"]: i for i, f in enumerate(frames)}
        noj = m["nojima"]

        for r in by_date[m["date"]]:
            team = r["team"]
            sign = 1 if team == "home" else -1
            i = by_tick[r["tick"]]; per = frames[i]["period"]
            j0 = bisect.bisect_right(ticks, r["completion_tick"]) - 1 if r["completion_tick"] else i
            j0 = max(i, min(j0, len(frames) - 1))

            def clamp(k):
                k = max(i, min(k, len(frames) - 1))
                while k > i and frames[k]["period"] != per:
                    k -= 1
                return k

            j0, j1, j2 = clamp(j0), clamp(j0 + 1), clamp(j0 + 2)

            def ball(k):
                lx, ay = B.norm(frames[k]["period"], frames[k]["ballX"] / 100,
                                frames[k]["ballY"] / 100)
                return [round(sign * lx, 2), round(sign * ay, 2)]

            def players(k):
                out = []
                for p in frames[k]["players"]:
                    if not p[4]:
                        continue
                    lx, ay = B.norm(frames[k]["period"], p[3], p[5])
                    t = p[2]
                    ev_slot = p[0] - (18 if t == "away" else 0)
                    prof = profiles.get(f"{m['date']} {t}", {}).get(str(ev_slot), {})
                    out.append(dict(slot=ev_slot, pid=p[1], team=t, own=(t == team),
                                    gk=(ev_slot == 0),
                                    name=id2name.get(p[1]) if t == noj else None,
                                    role=prof.get("role"), line=prof.get("line"),
                                    lx=round(sign * lx, 2), ay=round(sign * ay, 2),
                                    speed=round(p[7] / 100, 2) if len(p) > 7 else None))
                return out

            def measure(k):
                bx, by = ball(k); P = players(k)
                for p in P:
                    p["d_ball"] = round(math.hypot(p["lx"] - bx, p["ay"] - by), 2)
                own = sorted([p for p in P if p["own"] and not p["gk"]], key=lambda p: p["d_ball"])
                opp = sorted([p for p in P if not p["own"] and not p["gk"]], key=lambda p: p["d_ball"])
                recv = (next(p for p in P if p["own"] and p["slot"] == r["receiver_slot"])
                        if r["receiver_recorded"] else own[0])
                return bx, by, P, own, opp, recv

            assert ball(j2) == r["ball_at_completion"], (r["date"], r["tick"])  # 正本（+2）と一致
            r["period"] = per
            r["offsets"] = {}
            for o in (0, 1, 2, 3):
                k = clamp(j0 + o)
                ox, oy, _P, _own, opp, recv = measure(k)
                r["offsets"][str(o)] = dict(
                    ball=[ox, oy], ball_z=round(frames[k]["ballZ"] / 100, 2),
                    d_receiver=recv["d_ball"], d_opp=opp[0]["d_ball"],
                    ball_to_endpoint=round(math.hypot(ox - r["end_lx"], oy - r["end_ay"]), 2))
            bx, by, P, own, opp, recv = measure(j1)
            assert len(P) == 22, (r["date"], r["tick"], len(P))
            r["contact"] = [bx, by]
            r["ball_z_contact"] = r["offsets"]["1"]["ball_z"]
            r["receiver"] = recv
            r["nearest_opp"] = opp[0]
            r["second_opp_d"] = opp[1]["d_ball"]
            r["d_receiver"] = recv["d_ball"]
            r["d_opp"] = opp[0]["d_ball"]
            r["d_opp_to_receiver"] = round(math.hypot(opp[0]["lx"] - recv["lx"],
                                                      opp[0]["ay"] - recv["ay"]), 2)
            r["receiver_ay_rel"] = round(recv["ay"] - by, 2)   # 負=ボールの手前（自陣側）
            r["receiver_lx_rel"] = round(recv["lx"] - bx, 2)
            r["opp_ay_rel"] = round(opp[0]["ay"] - by, 2)
            r["own_within5"] = sum(p["d_ball"] <= 5 for p in own)
            r["opp_within5"] = sum(p["d_ball"] <= 5 for p in opp)
            r["own_within10"] = sum(p["d_ball"] <= 10 for p in own)
            r["opp_within10"] = sum(p["d_ball"] <= 10 for p in opp)
            kick_slot = (r.get("nearest_own_to_endpoint_at_kick") or {}).get("slot")
            aimed = next((p for p in P if p["own"] and p["slot"] == kick_slot), None)
            r["d_aimed"] = aimed["d_ball"] if aimed else None
            r["receiver_is_aimed"] = bool(aimed and aimed["slot"] == recv["slot"])
            r["reason"] = reason(r, r["d_receiver"], r["d_opp"], r["contact"])
            for o in ("0", "2"):
                q = r["offsets"][o]
                r[f"reason_plus{o}"] = reason(r, q["d_receiver"], q["d_opp"], q["ball"])
            r["reason_free3"] = reason(r, r["d_receiver"], r["d_opp"], r["contact"], free_m=3.0)
            r["reason_free5"] = reason(r, r["d_receiver"], r["d_opp"], r["contact"], free_m=5.0)
        print(m["date"], len(by_date[m["date"]]), flush=True)

    # 50m以上の既存分類と本単位で照合（成功は「通った」の細分、失敗は同一名）
    old = json.loads((BASE / "t12-50m-contest-2026-12-11.json").read_text(encoding="utf-8"))["rows"]
    oldmap = {(r["date"], r["tick"], r["side"]): r for r in old}
    mism, dist_mism = [], []
    for r in rows:
        if r["band"] != "50m以上":
            continue
        if r["date"] not in BASELINE_DATES:
            r["contest50_category"] = None  # 仙台分は50m-contest正本(9試合79本)の対象外
            continue
        o = oldmap[(r["date"], r["tick"], r["side"])]
        r["contest50_category"] = o["category"]
        mine = "通った" if r["reason"] in SUCCESS else r["reason"]
        if mine != o["category"]:
            mism.append((r["date"], r["tick"], r["side"], mine, o["category"]))
        if (r["contact"], r["d_receiver"], r["d_opp"]) != (o["contact"], o["d_receiver"], o["d_opp"]):
            dist_mism.append((r["date"], r["tick"], r["side"]))
    assert len(oldmap) == 79 and not mism and not dist_mism, (mism, dist_mism)
    diag = dict(
        n=len(rows), n_baseline=len(_base(rows)), contest50_mismatches=len(mism), contest50_distance_mismatches=len(dist_mism),
        ball_plus2_matches_source=len(_base(rows)),
        frame_calibration_by_band={
            b: {o: {k: med([r["offsets"][o][k] for r in rows if r["band"] == b])
                    for k in ("ball_z", "d_receiver", "d_opp", "ball_to_endpoint")}
                for o in ("0", "1", "2", "3")} for b in BANDS},
        frame_calibration_success_by_band={
            b: {o: {k: med([r["offsets"][o][k] for r in rows
                            if r["band"] == b and r["receiver_recorded"]])
                    for k in ("ball_z", "d_receiver", "d_opp", "ball_to_endpoint")}
                for o in ("0", "1", "2", "3")} for b in BANDS},
        frame_calibration_failure_by_band={
            b: {o: {k: med([r["offsets"][o][k] for r in rows
                            if r["band"] == b and not r["receiver_recorded"]])
                    for k in ("ball_z", "d_receiver", "d_opp", "ball_to_endpoint")}
                for o in ("0", "1", "2", "3")} for b in BANDS if b in ("40〜50m", "50m以上")},
        sensitivity_changed={
            k: {s: sum(r[k] != r["reason"] for r in rows if r["side"] == s) for s in SIDES}
            for k in ("reason_plus0", "reason_plus2", "reason_free3", "reason_free5")},
        sensitivity_counts={
            k: {s: dict(collections.Counter(SHORT[r[k]] for r in rows if r["side"] == s))
                for s in SIDES} for k in ("reason_plus0", "reason_plus2",
                                          "reason_free3", "reason_free5")},
        receiver_is_aimed_failures={
            s: [sum(r["receiver_is_aimed"] for r in rows
                    if r["side"] == s and not r["receiver_recorded"]),
                sum(1 for r in rows if r["side"] == s and not r["receiver_recorded"])]
            for s in SIDES},
        success_receiver_far_from_contact={
            s: sum(r["d_receiver"] > 2 for r in rows
                   if r["side"] == s and r["receiver_recorded"]) for s in SIDES},
    )
    return rows, diag


def cell(xs):
    n = len(xs)
    c = collections.Counter(r["reason"] for r in xs)
    succ = sum(c[k] for k in SUCCESS)
    return dict(n=n, success=succ, failure=n - succ, success_pct=pct(succ, n),
                counts={k: c.get(k, 0) for k in CATS},
                pct_of_all={k: pct(c.get(k, 0), n) for k in CATS},
                pct_of_success={k: pct(c.get(k, 0), succ) for k in SUCCESS},
                pct_of_failure={k: pct(c.get(k, 0), n - succ) for k in FAILURE},
                fwd_med=med([r["fwd"] for r in xs], 1), lat_med=med([abs(r["lat"]) for r in xs], 1),
                lanes=dict(collections.Counter(r["end_lane5"] for r in xs)),
                d_opp_med=med([r["d_opp"] for r in xs]),
                d_receiver_med=med([r["d_receiver"] for r in xs]))


def aux(xs):
    return dict(
        n=len(xs), d_opp_med=med([r["d_opp"] for r in xs]),
        d_opp_range=[min((r["d_opp"] for r in xs), default=None),
                     max((r["d_opp"] for r in xs), default=None)],
        d_receiver_med=med([r["d_receiver"] for r in xs]),
        receiver_ay_rel_med=med([r["receiver_ay_rel"] for r in xs]),
        receiver_behind_ball=sum(r["receiver_ay_rel"] < 0 for r in xs),
        lanes3=dict(collections.Counter(r["end_lane"] for r in xs)),
        lanes5=dict(collections.Counter(r["end_lane5"] for r in xs)),
        central=sum(r["central"] for r in xs),
        lead_med=med([r["lead"] for r in xs], 1), lead_fwd_med=med([r["lead_fwd"] for r in xs], 1),
        lead_fwd_negative=sum((r["lead_fwd"] or 0) < 0 for r in xs),
        fwd_med=med([r["fwd"] for r in xs], 1), lat_med=med([abs(r["lat"]) for r in xs], 1),
        dist_med=med([r["dist"] for r in xs], 1),
        ball_z_med=med([r["ball_z_contact"] for r in xs]),
        max_height_med=med([r["max_height"] for r in xs]),
        flight_med=med([r["flight_sec"] for r in xs]),
        own10_med=med([r["own_within10"] for r in xs], 1),
        opp10_med=med([r["opp_within10"] for r in xs], 1),
        opp_over_8m=sum(r["d_opp"] > 8 for r in xs),
        types=dict(collections.Counter(str(r["type"]) for r in xs)),
        ball_progress_med=med([r["ball_progress"] for r in xs], 3),
        d_aimed_med=med([r["d_aimed"] for r in xs]),
        receivers=dict(collections.Counter(r["receiver"]["name"] or r["receiver"]["role"] or "?"
                                           for r in xs).most_common(6)))


def summarize(rows):
    S = {}
    for s in SIDES + ["両軍"]:
        xs = rows if s == "両軍" else [r for r in rows if r["side"] == s]
        S[s] = dict(all=cell(xs),
                    bands={b: cell([r for r in xs if r["band"] == b]) for b in BANDS},
                    by_reason={k: aux([r for r in xs if r["reason"] == k]) for k in CATS},
                    by_reason_band={b: {k: aux([r for r in xs
                                                if r["band"] == b and r["reason"] == k])
                                        for k in CATS} for b in BANDS})
    # 機械検証: 合計・帯別は全行で内部整合、旧件数288の再現は既存9試合分の部分集合で確認する
    assert sum(S["両軍"]["all"]["counts"].values()) == S["両軍"]["all"]["n"]
    _brows = _base(rows)
    assert len(_brows) == 288
    for s in SIDES:
        assert sum(S[s]["bands"][b]["n"] for b in BANDS) == S[s]["all"]["n"]
        for b in BANDS:
            d = S[s]["bands"][b]
            assert sum(d["counts"].values()) == d["n"]
            xs = [r for r in _brows if r["side"] == s and r["band"] == b]
            assert (len(xs), sum(r["receiver_recorded"] for r in xs)) == EXPECTED[s][b], (s, b)
    for r in rows:
        assert (r["reason"] in SUCCESS) == bool(r["receiver_recorded"])
    # 配分か質か: 帯別成功率 × 相手の帯配分（標準化）
    rates = {s: {b: S[s]["bands"][b]["success"] / S[s]["bands"][b]["n"] for b in BANDS}
             for s in SIDES}
    weights = {s: {b: S[s]["bands"][b]["n"] / S[s]["all"]["n"] for b in BANDS} for s in SIDES}
    std = {}
    for s, w in (("ノジマ", "相手"), ("相手", "ノジマ")):
        std[f"{s}の帯別成功率×{w}の帯配分"] = round(
            100 * sum(rates[s][b] * weights[w][b] for b in BANDS), 1)
    S["standardization"] = dict(
        band_success_pct={s: {b: round(100 * rates[s][b], 1) for b in BANDS} for s in SIDES},
        band_share_pct={s: {b: round(100 * weights[s][b], 1) for b in BANDS} for s in SIDES},
        overall_success_pct={s: S[s]["all"]["success_pct"] for s in SIDES},
        standardized=std,
        long40_share_pct={s: pct(sum(S[s]["bands"][b]["n"] for b in ("40〜50m", "50m以上")),
                                 S[s]["all"]["n"]) for s in SIDES},
        under40={s: cell([r for r in rows if r["side"] == s
                          and r["band"] in ("30m未満", "30〜40m")]) for s in SIDES},
        over40={s: cell([r for r in rows if r["side"] == s
                         and r["band"] in ("40〜50m", "50m以上")]) for s in SIDES})
    return S


# ---------------- 図 ----------------
NAVY, TEAL, RED, GREY = LC.NAVY, LC.TEAL, LC.RED, LC.GREY


def stack(ax, items, cats, denom="n", label_min=4.5):
    """items = [(ラベル, cell, 太字か)] を上から横積み上げ100%で描く。"""
    ys = []
    y = 0.0
    for lab, d, bold in items:
        if lab is None:
            y += 0.55
            continue
        total = sum(d["counts"][k] for k in cats)
        left = 0.0
        for k in cats:
            n = d["counts"][k]
            if not n or not total:
                continue
            w = 100 * n / total
            ax.barh(y, w, left=left, height=0.72 if bold else 0.62, color=COLORS[k],
                    edgecolor="white", lw=1.2)
            if w >= label_min:
                ax.text(left + w / 2, y, f"{n}\n{w:.0f}%" if w >= 9 else f"{n}",
                        ha="center", va="center", fontsize=9.5 if w >= 9 else 9,
                        color="white", weight="bold", linespacing=0.95)
            left += w
        ys.append((y, lab, bold))
        y += 1.0
    ax.set_yticks([a for a, _, _ in ys])
    ax.set_yticklabels([b for _, b, _ in ys], fontsize=11)
    for t, (_, _, bold) in zip(ax.get_yticklabels(), ys):
        if bold:
            t.set_weight("bold"); t.set_color(NAVY)
    ax.invert_yaxis()
    ax.set_xlim(0, 100); ax.set_xticks(range(0, 101, 10))
    ax.set_xlabel("割合（%）　数字は本数と割合", fontsize=11)
    ax.grid(axis="x", color="#e5e7eb", lw=0.8); ax.set_axisbelow(True)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    return ys


def legend_handles(cats):
    from matplotlib.patches import Patch
    return [Patch(color=COLORS[k], label=k) for k in cats]


def band_items(S, suffix=""):
    items = []
    for si, s in enumerate(SIDES):
        if si:
            items.append((None, None, False))
        d = S[s]["all"]
        items.append((f"{s} 全体（{d['n']}本・成功{d['success']}本 {d['success_pct']}%）", d, True))
        for b in BANDS:
            d = S[s]["bands"][b]
            items.append((f"　{b}（{d['n']}本・成功{d['success']}本 {d['success_pct']}%）", d, False))
    return items


def figures(data):
    plt = LC.setup_plt()
    S = data["summary"]

    # 図1: 成功理由と失敗理由を1枚で（分母=その行の全本数）
    fig, ax = plt.subplots(figsize=(14.5, 8.6))
    stack(ax, band_items(S), CATS)
    fig.suptitle("GKからのパス288本: 成功した形と成功しなかった形（距離帯別）",
                 fontsize=16, color=NAVY, weight="bold", x=0.015, ha="left", y=0.985)
    fig.text(0.015, 0.945, "緑・紺＝成功（相手が接触点から何mにいたか）　黄・紫・赤・灰・黒＝失敗"
                           "（受け手代理が接触点から何mにいたか）／接触直前フレーム（完了+1）で実測、9試合",
             fontsize=10.5, color=GREY)
    fig.legend(handles=legend_handles(CATS), frameon=False, fontsize=10.5,
               loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.005))
    fig.tight_layout(rect=(0, 0.07, 1, 0.93))
    fig.savefig(BASE / "t12-gk-success-failure-reasons-2026-12-11-fig1.png", dpi=170,
                bbox_inches="tight")
    plt.close(fig)

    # 図2: 成功だけ / 失敗だけの内訳
    fig, axes = plt.subplots(1, 2, figsize=(15.5, 8.4), gridspec_kw=dict(width_ratios=[1.15, 1]))
    items = []
    for si, s in enumerate(SIDES):
        if si:
            items.append((None, None, False))
        d = S[s]["all"]
        items.append((f"{s} 全体（成功{d['success']}本）", d, True))
        for b in BANDS:
            d = S[s]["bands"][b]
            items.append((f"　{b}（成功{d['success']}/{d['n']}本）", d, False))
    stack(axes[0], items, SUCCESS, label_min=5)
    axes[0].set_title("成功した球だけの内訳\n（分母＝成功本数）", fontsize=13.5,
                      color=NAVY, weight="bold")
    items = []
    for si, s in enumerate(SIDES):
        if si:
            items.append((None, None, False))
        d = S[s]["all"]
        items.append((f"{s} 全体（失敗{d['failure']}本）", d, True))
        for b in ("40〜50m", "50m以上"):
            d = S[s]["bands"][b]
            items.append((f"　{b}（失敗{d['failure']}/{d['n']}本）", d, False))
    stack(axes[1], items, FAILURE, label_min=5)
    axes[1].set_title("失敗した球だけの内訳\n（分母＝失敗本数。40m未満は両軍とも失敗0本）",
                      fontsize=13.5, color=NAVY, weight="bold")
    fig.suptitle("成功の理由と失敗の理由は、距離帯で入れ替わる", fontsize=16,
                 color=NAVY, weight="bold", x=0.02, ha="left")
    fig.legend(handles=legend_handles(CATS), frameon=False, fontsize=10.5,
               loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.005))
    fig.tight_layout(rect=(0, 0.07, 1, 0.94))
    fig.savefig(BASE / "t12-gk-success-failure-reasons-2026-12-11-fig2.png", dpi=170,
                bbox_inches="tight")
    plt.close(fig)

    # 図3: 違いは配分か質か（帯配分 / 帯別成功率 / 標準化）
    stz = S["standardization"]
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 6.2),
                             gridspec_kw=dict(width_ratios=[1, 1.25, 1]))
    band_colors = {"30m未満": "#0e7c7b", "30〜40m": "#57b8a2",
                   "40〜50m": "#e0a100", "50m以上": "#c2504a"}
    for j, s in enumerate(SIDES):
        left = 0
        for b in BANDS:
            d = S[s]["bands"][b]; w = stz["band_share_pct"][s][b]
            axes[0].barh(j, w, left=left, height=0.55, color=band_colors[b],
                         edgecolor="white", lw=1.2)
            lab = f"{b}\n{d['n']}本 {w:.0f}%" if w >= 18 else f"{d['n']}本\n{w:.0f}%"
            axes[0].text(left + w / 2, j, lab, ha="center", va="center",
                         fontsize=9.5 if w >= 18 else 8.5, color="white", weight="bold")
            left += w
    axes[0].set_yticks([0, 1]); axes[0].invert_yaxis()
    axes[0].set_yticklabels([f"ノジマ\n128本", "相手\n160本"], fontsize=11)
    axes[0].set_xlim(0, 100); axes[0].set_xlabel("GKパス全体に占める割合（%）", fontsize=10.5)
    axes[0].set_title("① 配分: どの帯に蹴っているか", fontsize=13, color=NAVY, weight="bold")
    from matplotlib.patches import Patch as _P
    axes[0].legend(handles=[_P(color=band_colors[b], label=b) for b in BANDS],
                   frameon=False, fontsize=9.5, loc="upper center", ncol=4,
                   bbox_to_anchor=(0.5, -0.14), handlelength=1.0, columnspacing=0.8)

    x = range(len(BANDS))
    for j, (s, col) in enumerate((("ノジマ", NAVY), ("相手", RED))):
        vals = [stz["band_success_pct"][s][b] for b in BANDS]
        axes[1].bar([i + (j - 0.5) * 0.38 for i in x], vals, width=0.38, color=col, label=s)
        for i, b in enumerate(BANDS):
            d = S[s]["bands"][b]
            axes[1].text(i + (j - 0.5) * 0.38, vals[i] + 2,
                         f"{vals[i]:.0f}%\n{d['success']}/{d['n']}", ha="center", fontsize=9.5)
    axes[1].set_xticks(list(x)); axes[1].set_xticklabels(BANDS, fontsize=11)
    axes[1].set_ylim(0, 122); axes[1].set_ylabel("成功率（%）", fontsize=10.5)
    axes[1].legend(frameon=False, fontsize=11, loc="upper right", bbox_to_anchor=(1.0, 0.78))
    axes[1].set_title("② 質: 同じ帯の中の成功率", fontsize=13, color=NAVY, weight="bold")

    labs = ["ノジマ\n実際", "ノジマの成功率\n×相手の配分", "相手の成功率\n×ノジマの配分", "相手\n実際"]
    vals = [stz["overall_success_pct"]["ノジマ"],
            stz["standardized"]["ノジマの帯別成功率×相手の帯配分"],
            stz["standardized"]["相手の帯別成功率×ノジマの帯配分"],
            stz["overall_success_pct"]["相手"]]
    axes[2].bar(range(4), vals, width=0.62, color=[NAVY, "#7ea6cf", "#e2a19d", RED])
    for i, v in enumerate(vals):
        axes[2].text(i, v + 1.5, f"{v}%", ha="center", fontsize=11, weight="bold", color=NAVY)
    axes[2].set_xticks(range(4)); axes[2].set_xticklabels(labs, fontsize=9.5)
    axes[2].set_ylim(0, 100); axes[2].set_ylabel("全体の成功率（%）", fontsize=10.5)
    axes[2].set_title("③ 配分を入れ替えると（標準化）", fontsize=13, color=NAVY, weight="bold")
    for ax in axes:
        ax.grid(axis="y" if ax is not axes[0] else "x", color="#e5e7eb", lw=0.8)
        ax.set_axisbelow(True)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
    fig.suptitle("ノジマと相手の差は、理由の質より「どの帯に入る頻度」", fontsize=16,
                 color=NAVY, weight="bold", x=0.015, ha="left")
    fig.text(0.015, 0.005, "相手は9試合の複数チームの合算。帯は粗い4帯で、帯の中の宛先・前進成分の違いは標準化では消えない。"
                           "標準化は「配分だけ替えたら」の計算上の目安で、指示を変えたときの予測ではない。",
             fontsize=10, color=GREY)
    fig.tight_layout(rect=(0, 0.05, 1, 0.92))
    fig.savefig(BASE / "t12-gk-success-failure-reasons-2026-12-11-fig3.png", dpi=170,
                bbox_inches="tight")
    plt.close(fig)


KEEP = ["side", "team", "date", "opponent", "tick", "minute", "period", "type", "flags",
        "receiver_recorded", "receiver_slot", "completion_tick", "dist", "band", "fwd", "lat",
        "start_lx", "start_ay", "end_lx", "end_ay", "end_lane", "end_lane5", "end_third",
        "central", "ball_progress", "ball_at_completion", "lead", "lead_fwd", "lead_lat",
        "flight_sec", "max_height", "height_class", "contact", "ball_z_contact", "offsets",
        "receiver", "nearest_opp", "second_opp_d", "d_receiver", "d_opp",
        "d_opp_to_receiver", "receiver_ay_rel", "receiver_lx_rel", "opp_ay_rel",
        "own_within5", "opp_within5", "own_within10", "opp_within10", "d_aimed",
        "receiver_is_aimed", "reason", "reason_plus0", "reason_plus2", "reason_free3",
        "reason_free5", "contest50_category"]


def main():
    if "--figures-only" in sys.argv:
        data = json.loads(OUT.read_text(encoding="utf-8"))
        data["summary"] = summarize(data["rows"])
        OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    else:
        rows, diag = extract()
        rows = [{k: r.get(k) for k in KEEP} for r in rows]
        data = dict(definitions="スクリプト冒頭のdocstringが正（FORMAT.md第9節13・16・17・18、"
                                "接触直前=完了+1の校正と2m/4m境界はt12-50m-contestと同一）",
                    diagnostics=diag, summary=summarize(rows), rows=rows)
        OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    pass  # Q-205 figures disabled
    S = data["summary"]
    print(json.dumps(data["diagnostics"], ensure_ascii=False, indent=1))
    for s in SIDES + ["両軍"]:
        for lab, d in [("全体", S[s]["all"])] + [(b, S[s]["bands"][b]) for b in BANDS]:
            print(s, lab, f"n={d['n']} 成功{d['success']}({d['success_pct']}%) 失敗{d['failure']}",
                  {SHORT[k]: (v, d["pct_of_all"][k]) for k, v in d["counts"].items() if v},
                  "成功内", {SHORT[k]: v for k, v in d["pct_of_success"].items()},
                  "失敗内", {SHORT[k]: v for k, v in d["pct_of_failure"].items()},
                  "前進", d["fwd_med"], "横", d["lat_med"], d["lanes"])
        print(s, "分類別補助")
        for k in CATS:
            a = S[s]["by_reason"][k]
            if a["n"]:
                print(" ", SHORT[k], json.dumps(a, ensure_ascii=False))
    print("標準化", json.dumps({k: v for k, v in S["standardization"].items()
                                if k not in ("under40", "over40")}, ensure_ascii=False, indent=1))
    for k in ("under40", "over40"):
        for s in SIDES:
            d = S["standardization"][k][s]
            print(k, s, d["n"], d["success"], d["success_pct"],
                  {SHORT[c]: v for c, v in d["counts"].items() if v},
                  "前進", d["fwd_med"], "横", d["lat_med"], d["lanes"])


if __name__ == "__main__":
    main()

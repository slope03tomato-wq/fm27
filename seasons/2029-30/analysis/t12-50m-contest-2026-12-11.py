#!/usr/bin/env python3
"""T-12続き: 50m以上のGK配球は「競り合えている」のか「競り合いすら届いていない」のか（2026-12-11）。

ユーザー指示「50mのパスが出た時、競り合えているの？それともそもそも競り合いすら
届いていないの？ピッチ図で見てみたい」。

母数は正本 t12-long-central-why-2026-12-11.json（9試合288本）のうち軌跡の弦50m以上
79本（ノジマ42本・完了6本、相手37本・完了9本）をそのまま使い、本数・完了・中央の
内訳を機械照合してから生フレームへ再接続する。物差しは FORMAT.md 第9節13・16・17・18
（lx+ = 蹴ったチームの左、ay+ = 攻撃方向。描画は攻撃↑で画面x = -lx、左は画面左）。

瞬間の定義（ここが一番大事なので、分類の前にフレームずれを校正した）:
フレーム間隔は0.25秒。完了フレーム（completionTick 以前で最後のフレーム）+0〜+3で
「同じフレームのボールと選手」を測ると、接触の直前は+1フレームだった:
- ボールの高さの中央値（79本）: +0で5.52m、+1で2.91m、+2で2.14m、+3で2.89m
  （+2以降は競り合いの後、跳ねた・逸れたボール）。
- 通った15本の記録の受け手からボールまで: +0で2.50m、+1で1.00m、+2で0.95m、+3で3.30m。
- 接触で終わった種別8の21本で最寄り相手からボールまで: +0で2.53m、+1で0.56m、
  +2で1.62m、+3で3.89m。実ボールから軌跡終点までも+1が最短（種別7で1.00m・
  種別8で0.56m。+2では1.57m・1.75m）。
つまり表示の遅れは約2フレームではなく約1フレームで、実際の接触は+1と+2の間、
+2のボールはすでにヘディング等で逸れた後である（正本の ball_at_completion は
+2なので、接触点としては1〜2mずれる。本測定では照合だけして主測定には使わない）。
主測定は+1フレームの実ボール（接触点の近似）と同フレームの全選手。ボールはまだ
中央値2.91mの高さで落下中であり、水平位置は真の接触点から1m前後手前でありうる。
感度として+2フレーム版（正本の測り方）も併記するが、+2は「負けた後にボールが
離れた」分を含むので、競り合い成立を少なく数える方向にずれる。
軌跡終点は種別10で未実現の行き先・投影が混ざる（第9節17）ため接触点には使わない。

受け手代理: 通った球は記録の受け手。通らなかった球は狙った受け手が記録されて
いないため、+1フレームで接触点に一番近い味方（GK除く）。これは「味方で一番
近い人」なので、届いていない判定は甘くなる方向の代理である（その人でも離れて
いれば、狙った本人はもっと遠いか同じ人）。一方で狙った本人とは限らないため、
蹴った瞬間に軌跡終点へ一番近かった味方（狙い代理）が接触点から何mだったかも
測り、分類が何本変わるかを併記する。最寄り相手もGK除く。

分類（優先順位つき、合計は79本に一致させる）。距離はすべて接触点までの水平距離:
  1 通った: 受け手の記録あり。
  2 途中で切られた（代理）: 通らず、接触点が弦の90%未満（正本 ball_progress<0.90。
    終点の10%以上手前でボールが止まった。種別10の終点は投影が混ざるため断定は
    しないが、90%未満は50m級で5m以上手前であり、受け手の競り合い以前の話になる）。
  3 競り合い成立したが負けた: 受け手代理が接触点から2m以内。
  4 近くまでは来たが体は入っていない: 2m超4m以内。
  5 競り合いすら届いていない: 4m超。
  6 その他（ピッチ外等）: 接触点がピッチの外。
閾値の根拠: 同じボールを跳んで競る2人は落下点からおおむね1m前後に入る。
フレーム間隔0.25秒とボール表示遅れの補正の残り誤差を見て、物理的には甘い側の
2mを「成立」の境界に置いた。4mは2歩以上離れた場所で、その瞬間にボールへ体を
入れることはできない距離。2〜4mを灰色として分け、成立/不成立の二分に無理に
押し込まない。感度として成立の境界2m/3m、+2フレーム版、狙い代理版を併記する。

出力: t12-50m-contest-2026-12-11.json / -fig1.png / -fig2.png / -fig3.png
再実行: python3 t12-50m-contest-2026-12-11.py（--figures-only で図だけ）
"""
import bisect, collections, importlib.util, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as FM  # noqa: E402

# 正本スクリプトのパーサー（speed保持版）と描画の色・フォント設定を再利用する
_spec = importlib.util.spec_from_file_location("LC", BASE / "t12-long-central-why-2026-12-11.py")
LC = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(LC)
B = LC.B

OUT = BASE / "t12-50m-contest-2026-12-11.json"
SIDES = ["ノジマ", "相手"]
CATS = ["通った", "競り合い成立したが負けた", "近くまでは来たが体は入っていない",
        "競り合いすら届いていない", "途中で切られた（代理）", "その他（ピッチ外等）"]
CAT_SHORT = {"通った": "通った", "競り合い成立したが負けた": "競り合い成立・負け",
             "近くまでは来たが体は入っていない": "近くまで（2〜4m）",
             "競り合いすら届いていない": "届いていない（4m超）",
             "途中で切られた（代理）": "途中で切られた", "その他（ピッチ外等）": "その他"}
HALF_W, HALF_L = 34.3125, 50.325


def med(xs, nd=2):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), nd) if xs else None


def classify(r, d_own, contest_m=2.0):
    if r["receiver_recorded"]:
        return "通った"
    bx, by = r["contact"]
    if abs(bx) > HALF_W + 0.5 or abs(by) > HALF_L + 0.5:
        return "その他（ピッチ外等）"
    if (r["ball_progress"] or 1) < 0.90:
        return "途中で切られた（代理）"
    if d_own <= contest_m:
        return "競り合い成立したが負けた"
    if d_own <= 4.0:
        return "近くまでは来たが体は入っていない"
    return "競り合いすら届いていない"


def extract():
    src = json.loads((BASE / "t12-long-central-why-2026-12-11.json").read_text(encoding="utf-8"))
    rec = json.loads((BASE / "t12-receivers-by-distance-2026-12-11.json").read_text(encoding="utf-8"))
    id2name = {int(k): v for k, v in rec["nojima_id2name"].items()}
    profiles = rec["role_profiles"]
    rows = [dict(r) for r in src["rows"] if r["band"] == "50m以上"]
    # 正本との機械照合（本数・完了・中央）
    exp = {"ノジマ": (42, 6, 29, 5), "相手": (37, 9, 26, 5)}
    for s in SIDES:
        xs = [r for r in rows if r["side"] == s]
        cen = [r for r in xs if r["central"]]
        assert (len(xs), sum(r["receiver_recorded"] for r in xs), len(cen),
                sum(r["receiver_recorded"] for r in cen)) == exp[s], s
    assert len(rows) == 79
    by_date = collections.defaultdict(list)
    for r in rows:
        by_date[r["date"]].append(r)
    diag = collections.Counter()
    ball_z = collections.defaultdict(list)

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
            team = r["team"]; dfn = "away" if team == "home" else "home"
            sign = 1 if team == "home" else -1
            i = by_tick[r["tick"]]; per = frames[i]["period"]
            j0 = bisect.bisect_right(ticks, r["completion_tick"]) - 1 if r["completion_tick"] else i
            j0 = max(i, min(j0, len(frames) - 1))
            while j0 > i and frames[j0]["period"] != per:
                j0 -= 1
            j2 = max(i, min(j0 + 2, len(frames) - 1))
            while j2 > i and frames[j2]["period"] != per:
                j2 -= 1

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
                    name = id2name.get(p[1]) if t == noj else None
                    out.append(dict(frame_slot=p[0], slot=ev_slot, pid=p[1], team=t,
                                    own=(t == team), gk=(ev_slot == 0), name=name,
                                    role=prof.get("role"), line=prof.get("line"),
                                    lx=round(sign * lx, 2), ay=round(sign * ay, 2),
                                    speed=round(p[7] / 100, 2) if len(p) > 7 else None))
                return out

            j1 = max(i, min(j0 + 1, len(frames) - 1))
            while j1 > i and frames[j1]["period"] != per:
                j1 -= 1
            assert ball(j2) == r["ball_at_completion"], (r["date"], r["tick"])  # 正本（+2）と一致
            r["contact"] = ball(j1)
            r["ball_frames"] = {str(o): ball(max(0, min(j0 + o, len(frames) - 1)))
                                for o in (-2, -1, 0, 1, 2, 3, 4)}
            r["ball_z"] = {str(o): round(frames[max(0, min(j0 + o, len(frames) - 1))]["ballZ"] / 100, 2)
                           for o in (-2, -1, 0, 1, 2, 3, 4)}
            for o, z in r["ball_z"].items():
                ball_z[o].append(z)
            r["period"] = per
            r["frame_gap_sec"] = round((frames[j0]["displayTick"] - frames[max(i, j0 - 1)]["displayTick"]) / 4, 2)
            bx, by = r["contact"]

            def measure(P):
                for p in P:
                    p["d_ball"] = round(math.hypot(p["lx"] - bx, p["ay"] - by), 2)
                own = sorted([p for p in P if p["own"] and not p["gk"]], key=lambda p: p["d_ball"])
                opp = sorted([p for p in P if not p["own"] and not p["gk"]], key=lambda p: p["d_ball"])
                if r["receiver_recorded"]:
                    recv = next(p for p in P if p["own"] and p["slot"] == r["receiver_slot"])
                else:
                    recv = own[0]
                kick_slot = (r.get("nearest_own_to_endpoint_at_kick") or {}).get("slot")
                aimed = next((p for p in P if p["own"] and p["slot"] == kick_slot), None)
                return dict(receiver=recv, nearest_opp=opp[0], second_opp=opp[1],
                            nearest_own=own[0], second_own=own[1], aimed=aimed,
                            own_within5=sum(p["d_ball"] <= 5 for p in own),
                            opp_within5=sum(p["d_ball"] <= 5 for p in opp),
                            own_within10=sum(p["d_ball"] <= 10 for p in own),
                            opp_within10=sum(p["d_ball"] <= 10 for p in opp))

            P0, P2, Pk = players(j1), players(j2), players(i)
            # フレームずれの校正: 完了フレーム+0〜+3で「同じフレームのボールと選手」を測る
            r["offsets"] = {}
            for o in (0, 1, 2, 3):
                k = max(i, min(j0 + o, len(frames) - 1))
                while k > i and frames[k]["period"] != per:
                    k -= 1
                ox, oy = ball(k); P = players(k)
                for q in P:
                    q["d_ball"] = round(math.hypot(q["lx"] - ox, q["ay"] - oy), 2)
                own = sorted([q for q in P if q["own"] and not q["gk"]], key=lambda q: q["d_ball"])
                opp = sorted([q for q in P if not q["own"] and not q["gk"]], key=lambda q: q["d_ball"])
                recv = (next(q for q in P if q["own"] and q["slot"] == r["receiver_slot"])
                        if r["receiver_recorded"] else own[0])
                r["offsets"][str(o)] = dict(ball=[ox, oy], ball_z=r["ball_z"][str(o)],
                    d_receiver=recv["d_ball"], receiver_slot=recv["slot"],
                    d_opp=opp[0]["d_ball"], opp_slot=opp[0]["slot"],
                    ball_to_endpoint=round(math.hypot(ox - r["end_lx"], oy - r["end_ay"]), 2),
                    players=P)
            assert len(P0) == 22, (r["date"], r["tick"], len(P0))
            r["players_contact"] = P0
            r["players_kick"] = Pk
            a = measure(P0)
            r["at_contact"] = a
            r["d_receiver"] = a["receiver"]["d_ball"]
            r["d_opp"] = a["nearest_opp"]["d_ball"]
            r["d_diff"] = round(r["d_receiver"] - r["d_opp"], 2)  # 正 = 相手の方が近い
            r["d_receiver_plus2"] = r["offsets"]["2"]["d_receiver"]
            r["d_opp_plus2"] = r["offsets"]["2"]["d_opp"]
            r["d_aimed"] = a["aimed"]["d_ball"] if a["aimed"] else None
            r["receiver_is_aimed"] = bool(a["aimed"] and a["aimed"]["slot"] == a["receiver"]["slot"])
            r["receiver_same_as_source_proxy"] = (
                a["receiver"]["slot"] == r["target"]["slot"])
            diag["receiver_same_as_source_proxy"] += r["receiver_same_as_source_proxy"]
            diag["receiver_is_aimed"] += r["receiver_is_aimed"]
            r["contact_to_endpoint"] = round(math.hypot(bx - r["end_lx"], by - r["end_ay"]), 2)
            r["category"] = classify(r, r["d_receiver"])
            r["category_3m"] = classify(r, r["d_receiver"], contest_m=3.0)
            r["category_plus2"] = classify(r, r["d_receiver_plus2"])
            r["category_aimed"] = classify(r, r["d_aimed"]) if r["d_aimed"] is not None else None
            # 途中で切られた球でも「その場所で競れていたか」は別に持つ
            r["contest_at_contact"] = ("2m以内" if r["d_receiver"] <= 2 else
                                       "2〜4m" if r["d_receiver"] <= 4 else "4m超")
            # 描画の機械検算用: ノジマ左WB Kitahara / 右SB Shimabukuro の lx 符号
            # （蹴ったチーム基準なので、相手の球では符号が反転する）
            for p in Pk:
                if p["name"] in ("Shuka Kitahara", "Namie Shimabukuro"):
                    nojima_lx = p["lx"] if r["side"] == "ノジマ" else -p["lx"]
                    diag[f"signcheck {p['name'].split()[-1]} n"] += 1
                    diag[f"signcheck {p['name'].split()[-1]} expected"] += (
                        nojima_lx > 0 if "Kitahara" in p["name"] else nojima_lx < 0)
        print(m["date"], len(by_date[m["date"]]), flush=True)

    diagnostics = dict(diag)
    diagnostics["ball_z_median_by_offset"] = {o: med(v) for o, v in sorted(ball_z.items(), key=lambda kv: int(kv[0]))}
    diagnostics["contact_to_endpoint_median_by_type"] = {
        str(t): med([r["contact_to_endpoint"] for r in rows if r["type"] == t])
        for t in sorted({r["type"] for r in rows})}
    diagnostics["n_by_type"] = dict(collections.Counter(str(r["type"]) for r in rows))
    diagnostics["frame_offset_calibration"] = {
        lab: {o: {k: med([r["offsets"][o][k] for r in xs])
                  for k in ("ball_z", "d_receiver", "d_opp", "ball_to_endpoint")}
              for o in "0123"}
        for lab, xs in (("通った種別7", [r for r in rows if r["type"] == 7]),
                        ("接触で終わった種別8", [r for r in rows if r["type"] == 8]),
                        ("種別10", [r for r in rows if r["type"] == 10]),
                        ("全79本", rows))}
    for r in rows:
        for o in r["offsets"].values():
            o.pop("players", None)
    return rows, diagnostics


def dist_stats(xs):
    if not xs:
        return dict(n=0)
    q = lambda vs, f: round(sorted(vs)[min(len(vs) - 1, int(f * len(vs)))], 2)
    out = dict(n=len(xs), completed=sum(r["receiver_recorded"] for r in xs),
               categories={c: sum(r["category"] == c for r in xs) for c in CATS},
               fwd_med=med([r["fwd"] for r in xs], 1), lat_med=med([r["lat"] for r in xs], 1),
               end_lane=dict(collections.Counter(r["end_lane5"] for r in xs).most_common()))
    assert sum(out["categories"].values()) == len(xs)
    for key in ("d_receiver", "d_opp", "d_diff", "d_aimed"):
        vs = [r[key] for r in xs if r[key] is not None]
        out[key] = dict(median=med(vs), q1=q(vs, 0.25), q3=q(vs, 0.75),
                        min=min(vs), max=max(vs)) if vs else None
    out["opp_closer"] = sum(r["d_diff"] > 0 for r in xs)
    out["receiver_within2"] = sum(r["d_receiver"] <= 2 for r in xs)
    out["receiver_within3"] = sum(r["d_receiver"] <= 3 for r in xs)
    out["opp_within2"] = sum(r["d_opp"] <= 2 for r in xs)
    out["own5_med"] = med([r["at_contact"]["own_within5"] for r in xs], 1)
    out["opp5_med"] = med([r["at_contact"]["opp_within5"] for r in xs], 1)
    out["receiver_ay_rel_med"] = med([r["at_contact"]["receiver"]["ay"] - r["contact"][1] for r in xs])
    out["opp_ay_rel_med"] = med([r["at_contact"]["nearest_opp"]["ay"] - r["contact"][1] for r in xs])
    out["receiver_behind_ball"] = sum(r["at_contact"]["receiver"]["ay"] < r["contact"][1] for r in xs)
    out["own10_med"] = med([r["at_contact"]["own_within10"] for r in xs], 1)
    out["opp10_med"] = med([r["at_contact"]["opp_within10"] for r in xs], 1)
    return out


def summarize(rows):
    out = {}
    for side in SIDES + ["両軍"]:
        xs0 = rows if side == "両軍" else [r for r in rows if r["side"] == side]
        out[side] = dict(
            all=dist_stats(xs0),
            central=dist_stats([r for r in xs0 if r["central"]]),
            noncentral=dist_stats([r for r in xs0 if not r["central"]]),
            failures=dist_stats([r for r in xs0 if not r["receiver_recorded"]]),
            failures_reached=dist_stats([r for r in xs0 if not r["receiver_recorded"]
                                         and r["category"] not in ("途中で切られた（代理）",
                                                                   "その他（ピッチ外等）")]),
            completed=dist_stats([r for r in xs0 if r["receiver_recorded"]]),
            by_category={c: dist_stats([r for r in xs0 if r["category"] == c]) for c in CATS},
            sensitivity={
                "成立の境界3m": {c: sum(r["category_3m"] == c for r in xs0) for c in CATS},
                "+2フレーム（正本の測り方、競り合いの後）":
                    {c: sum(r["category_plus2"] == c for r in xs0) for c in CATS},
                "狙い代理（蹴った瞬間に終点へ最寄りの味方）":
                    {c: sum(r["category_aimed"] == c for r in xs0) for c in CATS},
                "分類が変わる本数": dict(
                    境界3m=sum(r["category_3m"] != r["category"] for r in xs0),
                    プラス2フレーム=sum(r["category_plus2"] != r["category"] for r in xs0),
                    狙い代理=sum(r["category_aimed"] != r["category"] for r in xs0)),
            })
    return out


# ---------------------------------------------------------------- 図
NAVY, GREY = "#14365e", "#6b7280"
CAT_COLOR = {"通った": "#0e7c7b", "競り合い成立したが負けた": "#e08a00",
             "近くまでは来たが体は入っていない": "#7c5cbf",
             "競り合いすら届いていない": "#c2504a",
             "途中で切られた（代理）": "#5b7a99", "その他（ピッチ外等）": "#999999"}


def draw_pitch(ax, labels=True):
    """攻撃↑の縦ピッチ。画面x = -lx なので lx+（蹴ったチームの左）が画面左（第9節18）。"""
    from matplotlib.patches import Circle, Rectangle
    ax.set_facecolor("#f2f6f0")
    ax.add_patch(Rectangle((-HALF_W, -HALF_L), 2 * HALF_W, 2 * HALF_L,
                           fill=False, ec="#8aa58a", lw=1.6))
    ax.plot([-HALF_W, HALF_W], [0, 0], color="#8aa58a", lw=1.1)
    ax.add_patch(Circle((0, 0), 9.15, fill=False, ec="#8aa58a", lw=1.1))
    for sgn in (1, -1):
        ax.add_patch(Rectangle((-20.16, sgn * HALF_L - (16.5 if sgn > 0 else 0)), 40.32, 16.5,
                               fill=False, ec="#8aa58a", lw=1.1))
        ax.add_patch(Rectangle((-9.16, sgn * HALF_L - (5.5 if sgn > 0 else 0)), 18.32, 5.5,
                               fill=False, ec="#8aa58a", lw=1.0))
        ax.plot([-3.66, 3.66], [sgn * HALF_L] * 2, color=NAVY, lw=3.2, solid_capstyle="butt")
    ax.set_xlim(-38, 38); ax.set_ylim(-55, 57); ax.set_aspect("equal"); ax.axis("off")
    if labels:
        ax.text(-HALF_W, 53.5, "左", fontsize=13, weight="bold", color=NAVY, ha="center")
        ax.text(HALF_W, 53.5, "右", fontsize=13, weight="bold", color=NAVY, ha="center")
        ax.annotate("", xy=(36.5, 34), xytext=(36.5, 14),
                    arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=2))
        ax.text(36.5, 10, "攻\n撃\n方\n向", fontsize=10, color=NAVY, ha="center", va="top")


def figures(data):
    plt = LC.setup_plt()
    from matplotlib.lines import Line2D
    from matplotlib.patches import Circle
    rows, S = data["rows"], data["summary"]

    # ---- 図1: 全79本のピッチ図
    fig, axes = plt.subplots(1, 2, figsize=(14.5, 10.5), gridspec_kw=dict(wspace=0.08))
    for ax, side in zip(axes, SIDES):
        xs = [r for r in rows if r["side"] == side]
        draw_pitch(ax)
        for r in xs:
            c = CAT_COLOR[r["category"]]
            bx, by = r["contact"]
            ax.plot([-r["start_lx"], -bx], [r["start_ay"], by], color=c, lw=1.0,
                    alpha=0.30, zorder=2)
            if r["category"] == "途中で切られた（代理）":
                ax.plot([-bx, -r["end_lx"]], [by, r["end_ay"]], color=c, lw=1.0,
                        ls=(0, (2, 2)), alpha=0.55, zorder=2)
            recv, opp = r["at_contact"]["receiver"], r["at_contact"]["nearest_opp"]
            ax.plot([-bx, -recv["lx"]], [by, recv["ay"]], color=c, lw=1.4, alpha=0.85, zorder=3)
            ax.scatter([-opp["lx"]], [opp["ay"]], s=52, marker="x", color="#333333",
                       linewidths=1.6, zorder=4)
            ax.scatter([-recv["lx"]], [recv["ay"]], s=110, facecolors="none",
                       edgecolors=c, linewidths=2.0, zorder=5)
            ax.scatter([-bx], [by], s=58, color=c, edgecolors="white", linewidths=1.0, zorder=6)
        counts = S[side]["all"]["categories"]
        txt = "\n".join(f"{CAT_SHORT[c]}　{counts[c]}本" for c in CATS if counts[c])
        ax.text(-36.5, -53.5, txt, fontsize=11.5, va="bottom", color="#222222",
                bbox=dict(boxstyle="round,pad=0.45", fc="white", ec="#c9ced6", alpha=0.92))
        ax.set_title(f"{'ノジマのGK' if side == 'ノジマ' else '相手のGK（対照）'}"
                     f"　50m以上 {len(xs)}本（完了{sum(r['receiver_recorded'] for r in xs)}本）",
                     fontsize=15, color=NAVY, weight="bold", pad=10)
    handles = [Line2D([], [], marker="o", ls="-", color=CAT_COLOR[c], lw=2,
                      label=f"{c}（ノジマ{S['ノジマ']['all']['categories'][c]}・"
                            f"相手{S['相手']['all']['categories'][c]}）", markersize=9)
               for c in CATS if S["両軍"]["all"]["categories"][c]]
    handles += [Line2D([], [], marker="o", ls="", mfc="none", mec="#333333", mew=2,
                       label="○ 受け手代理", markersize=11),
                Line2D([], [], marker="x", ls="", color="#333333", mew=2,
                       label="× 一番近い相手", markersize=10),
                Line2D([], [], marker="o", ls="", color="#333333",
                       label="● 接触点（接触直前フレームの実ボール）", markersize=8)]
    fig.legend(handles=handles, frameon=False, fontsize=11.5, loc="lower center",
               bbox_to_anchor=(0.5, -0.035), ncol=2)
    fig.suptitle("50m以上のGK配球 全79本 — 受け手がボールに届いていたか（9試合、攻撃↑・左は画面左）",
                 fontsize=16.5, color=NAVY, weight="bold")
    fig.text(0.5, -0.085, "薄い線=GKから接触点までの弦、破線=途中で切られた球の軌跡終点までの残り（種別10の終点は投影が混ざる）。"
                          "受け手代理=通った球は記録の受け手、通らなかった球は接触点に一番近い味方。\n"
                          "成立=受け手が接触点から2m以内、近くまで=2〜4m、届いていない=4m超、途中で切られた=接触点が弦の90%未満。"
                          "ピッチ全体では2mは点1つ分なので、距離そのものは図2で見る。",
             ha="center", fontsize=10.5, color=GREY)
    fig.savefig(BASE / "t12-50m-contest-2026-12-11-fig1.png", dpi=175, bbox_inches="tight")
    plt.close(fig)

    # ---- 図2: 接触点を原点にそろえた拡大散布 + 距離の対比
    fig, axes = plt.subplots(1, 3, figsize=(17.5, 7.2), gridspec_kw=dict(wspace=0.20))
    for ax, side in zip(axes[:2], SIDES):
        xs = [r for r in rows if r["side"] == side]
        for rad, ls in ((2, "-"), (4, "--"), (8, ":")):
            ax.add_patch(Circle((0, 0), rad, fill=False, ec="#9aa5b1", lw=1.2, ls=ls))
            ax.text(rad * 0.72, rad * 0.72, f"{rad}m", fontsize=10, color=GREY)
        ax.axhline(0, color="#d1d5db", lw=0.9); ax.axvline(0, color="#d1d5db", lw=0.9)
        for r in xs:
            c = CAT_COLOR[r["category"]]; bx, by = r["contact"]
            recv, opp = r["at_contact"]["receiver"], r["at_contact"]["nearest_opp"]
            rx, ry = -(recv["lx"] - bx), recv["ay"] - by
            ox, oy = -(opp["lx"] - bx), opp["ay"] - by
            ax.plot([rx, ox], [ry, oy], color=c, lw=0.8, alpha=0.35, zorder=2)
            ax.scatter([ox], [oy], s=62, marker="x", color="#333333", linewidths=1.7, zorder=4)
            ax.scatter([rx], [ry], s=120, color=c, edgecolors="white", linewidths=1.1, zorder=5)
        ax.scatter([0], [0], s=190, marker="*", color=NAVY, edgecolors="white", zorder=6)
        ax.set_xlim(-13, 13); ax.set_ylim(-13, 13); ax.set_aspect("equal")
        ax.set_xticks(range(-12, 13, 4)); ax.set_yticks(range(-12, 13, 4))
        ax.tick_params(labelsize=10)
        ax.set_xlabel("← 左　　　　接触点からの横位置（m）　　　　右 →", fontsize=11)
        ax.set_ylabel("接触点からの縦位置（m、上=攻撃方向）", fontsize=11)
        far = [r for r in xs if r["d_receiver"] > 13]
        note = f"\n（枠外: 受け手{far[0]['d_receiver']:.1f}mの1本）" if far else ""
        ax.set_title(f"{side} {len(xs)}本{note}", fontsize=14, color=NAVY, weight="bold")
        ax.spines[["top", "right"]].set_visible(False); ax.grid(alpha=0.14)
    ax = axes[2]
    for r in rows:
        ax.scatter(min(r["d_receiver"], 13), min(r["d_opp"], 13), s=105,
                   color=CAT_COLOR[r["category"]],
                   marker="o" if r["side"] == "ノジマ" else "s",
                   edgecolors="white", linewidths=1.0, alpha=0.92, zorder=4)
    ax.plot([0, 13], [0, 13], color=NAVY, ls="--", lw=1.2)
    ax.axvline(2, color="#e08a00", lw=1.4); ax.axvline(4, color="#c2504a", lw=1.4, ls="--")
    ax.text(1.0, 12.9, "成立\n2m以内", ha="center", fontsize=10.5, color="#9a6200", weight="bold")
    ax.text(3.0, 12.9, "近く\nまで", ha="center", fontsize=10.5, color="#7c5cbf", weight="bold")
    ax.text(8.5, 12.9, "届いていない（4m超）", ha="center", fontsize=11, color="#c2504a", weight="bold")
    ax.text(12.7, 8.6, "対角線より下\n＝相手の方が近い", ha="right", fontsize=10.5, color=NAVY)
    ax.set_xlim(0, 13.4); ax.set_ylim(0, 14.6)
    ax.text(2.27, 13.0, "相手17.8m", fontsize=9, color=GREY, ha="left")
    ax.tick_params(labelsize=10)
    ax.set_xlabel("受け手代理から接触点まで（m、13mで打ち切り）", fontsize=11.5)
    ax.set_ylabel("一番近い相手から接触点まで（m）", fontsize=11.5)
    ax.set_title("両軍79本（○ノジマ42・□相手37）", fontsize=14, color=NAVY, weight="bold")
    ax.spines[["top", "right"]].set_visible(False); ax.grid(alpha=0.16)
    handles = [Line2D([], [], marker="o", ls="", color=CAT_COLOR[c], markersize=10,
                      label=f"{CAT_SHORT[c]}（ノジマ{S['ノジマ']['all']['categories'][c]}・"
                            f"相手{S['相手']['all']['categories'][c]}）")
               for c in CATS if S["両軍"]["all"]["categories"][c]]
    handles.append(Line2D([], [], marker="x", ls="", color="#333333", mew=2, markersize=10,
                          label="× 一番近い相手（線は同じ1本の受け手と相手）"))
    fig.legend(handles=handles, frameon=False, fontsize=11.5, loc="lower center",
               bbox_to_anchor=(0.5, -0.045), ncol=3)
    fig.suptitle("接触の瞬間、受け手と相手はボールからどこにいたか（★=接触点、攻撃↑・左は画面左）",
                 fontsize=16.5, color=NAVY, weight="bold")
    fig.text(0.5, -0.105, "接触直前フレーム（完了+1、ボールは中央値2.91mの高さで落下中）。受け手代理は通らなかった球では接触点に一番近い味方なので、"
                           "「届いていない」は味方全員がそれ以上離れていたという読みになる。\n"
                           "途中で切られた球の○は切られた場所に一番近かった味方で、狙った前線の選手ではない（ノジマの狙い代理は中央値12.0m先）。",
             ha="center", fontsize=10.5, color=GREY)
    fig.savefig(BASE / "t12-50m-contest-2026-12-11-fig2.png", dpi=175, bbox_inches="tight")
    plt.close(fig)

    # ---- 図3: 代表シーン（ノジマ4本、全22人 + 接触点の拡大）
    scenes = [("2029-09-26", 22.0, "競り合い成立したが負けた"),
              ("2029-10-20", 84.2, "競り合いすら届いていない"),
              ("2029-09-16", 44.4, "途中で切られた（代理）"),
              ("2029-10-24", 42.7, "通った")]
    short = {"2029-09-26": "セレッソ大阪", "2029-10-20": "ベレーザ",
             "2029-09-16": "ベレーザ（カップ）", "2029-10-24": "浦和"}
    fig, axes = plt.subplots(2, 4, figsize=(19.5, 15.5),
                             gridspec_kw=dict(wspace=0.07, hspace=0.10,
                                              height_ratios=[2.55, 1.0]))
    for col, (date, minute, cat) in enumerate(scenes):
        ax = axes[0][col]
        r = next(x for x in rows if x["side"] == "ノジマ" and x["date"] == date
                 and abs(x["minute"] - minute) < 0.05)
        assert r["category"] == cat, (date, minute, r["category"])
        draw_pitch(ax)
        bx, by = r["contact"]
        ax.plot([-r["start_lx"], -bx], [r["start_ay"], by], color=NAVY, lw=1.6, alpha=0.75, zorder=3)
        ax.plot([-bx, -r["end_lx"]], [by, r["end_ay"]], color=NAVY, lw=1.3, ls=(0, (2, 2)),
                alpha=0.7, zorder=3)
        ax.scatter([-r["end_lx"]], [r["end_ay"]], s=70, marker="D", facecolors="none",
                   edgecolors=NAVY, linewidths=1.6, zorder=4)
        recv, opp = r["at_contact"]["receiver"], r["at_contact"]["nearest_opp"]
        for p in r["players_contact"]:
            is_recv = p["own"] and p["slot"] == recv["slot"]
            is_opp = not p["own"] and p["slot"] == opp["slot"]
            ax.scatter([-p["lx"]], [p["ay"]], s=210 if (is_recv or is_opp) else 105,
                       color="#0e7c7b" if p["own"] else "#c2504a",
                       edgecolors=NAVY if (is_recv or is_opp) else "white",
                       linewidths=2.4 if (is_recv or is_opp) else 1.0, zorder=6)
            label = (p["name"].split()[-1].replace("ł","l") if p["name"] else
                     "GK" if p["gk"] else
                     {"DF列": "DF", "中盤列": "MF", "前線列": "FW"}.get(p["line"], "?") + str(p["slot"]))
            ax.text(-p["lx"] + 1.1, p["ay"] + 0.7, label, fontsize=8.2, zorder=7,
                    weight="bold" if (is_recv or is_opp) else "normal",
                    color=NAVY if (is_recv or is_opp) else "#333333")
        ax.scatter([-bx], [by], s=260, marker="*", color="#f2b705", edgecolors=NAVY,
                   linewidths=1.2, zorder=8)
        # 拡大（接触点±9m）
        ins = axes[1][col]
        ins.set_facecolor("#eef4ea")
        for rad in (2, 4):
            ins.add_patch(Circle((-bx, by), rad, fill=False, ec="#9aa5b1", lw=1.1,
                                 ls="-" if rad == 2 else "--"))
            ins.text(-bx + rad * 0.72, by + rad * 0.72, f"{rad}m", fontsize=8.5, color=GREY)
        for p in r["players_contact"]:
            if math.hypot(p["lx"] - bx, p["ay"] - by) <= 12:
                ins.scatter([-p["lx"]], [p["ay"]], s=120,
                            color="#0e7c7b" if p["own"] else "#c2504a",
                            edgecolors="white", linewidths=1.0, zorder=5)
                if (p["own"] and p["slot"] == recv["slot"]) or (not p["own"] and p["slot"] == opp["slot"]):
                    lab = p["name"].split()[-1].replace("ł","l") if p["name"] else "相手"
                    ins.text(-p["lx"] + 0.4, p["ay"] + 0.4, lab, fontsize=9, weight="bold",
                             color=NAVY, zorder=7)
        ins.scatter([-bx], [by], s=220, marker="*", color="#f2b705", edgecolors=NAVY, zorder=8)
        ins.set_xlim(-bx - 9.5, -bx + 9.5); ins.set_ylim(by - 9.5, by + 9.5)
        ins.set_aspect("equal"); ins.set_xticks([]); ins.set_yticks([])
        for sp in ins.spines.values():
            sp.set_color(NAVY); sp.set_linewidth(1.4)
        ins.set_title("接触点の拡大 ±9.5m（攻撃↑）", fontsize=11, color=NAVY)
        recv_name = recv["name"].split()[-1].replace("ł","l") if recv["name"] else recv["role"]
        ax.set_title(f"{CAT_SHORT[cat]}\n{r['date']} {short[date]}\n"
                     f"{r['minute']:.0f}分ごろ・弦{r['dist']:.0f}m・前進{r['fwd']:.0f}m\n"
                     f"{recv_name} {r['d_receiver']:.1f}m／相手 {r['d_opp']:.1f}m"
                     + (f"／弦の{r['ball_progress']*100:.0f}%で停止" if "途中" in cat else ""),
                     fontsize=12.5, color=NAVY, weight="bold", pad=10)
    fig.suptitle("代表シーン4本（ノジマ、接触直前フレームの全22人。青緑=ノジマ、赤=相手、★=ボール、◇=軌跡終点、攻撃↑・左は画面左）",
                 fontsize=16, color=NAVY, weight="bold")
    fig.text(0.5, -0.005, "相手選手のラベルは実背番号ではなく、試合内の平均位置の並び（DF/MF/FW）+スロット番号。"
                           "太い輪郭が受け手代理と一番近い相手。時刻はイベントの分（90分制の通し分）。",
             ha="center", fontsize=10.5, color=GREY)
    fig.savefig(BASE / "t12-50m-contest-2026-12-11-fig3.png", dpi=175, bbox_inches="tight")
    plt.close(fig)


KEEP = ["side", "team", "date", "opponent", "tick", "minute", "period", "type", "flags",
        "receiver_recorded", "receiver_slot", "completion_tick", "dist", "band", "fwd", "lat",
        "start_lx", "start_ay", "end_lx", "end_ay", "end_lane", "end_lane5", "end_third",
        "central", "ball_progress", "ball_at_completion", "flight_sec", "max_height",
        "contact", "ball_frames", "ball_z", "offsets", "players_contact", "players_kick",
        "at_contact", "d_receiver", "d_opp", "d_diff", "d_receiver_plus2", "d_opp_plus2",
        "d_aimed", "receiver_is_aimed", "receiver_same_as_source_proxy",
        "contact_to_endpoint", "category", "category_3m", "category_plus2",
        "category_aimed", "contest_at_contact", "target",
        "nearest_own_to_endpoint_at_kick", "nearest_opp_to_endpoint_at_kick", "next_ball"]


def main():
    if "--figures-only" in sys.argv:
        data = json.loads(OUT.read_text(encoding="utf-8"))
        data["summary"] = summarize(data["rows"])
        OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    else:
        rows, diag = extract()
        rows = [{k: r.get(k) for k in KEEP} for r in rows]
        data = dict(definitions="スクリプト冒頭のdocstringが正（FORMAT.md第9節13・16・17・18。"
                                "接触直前フレーム=完了+1の校正を含む）",
                    diagnostics=diag, summary=summarize(rows), rows=rows)
        OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    figures(data)
    print(json.dumps(data["diagnostics"], ensure_ascii=False, indent=1))
    for side in SIDES + ["両軍"]:
        for k in ("all", "central", "noncentral", "failures", "failures_reached", "completed"):
            d = data["summary"][side][k]
            print(side, k, d["n"], d["categories"],
                  "drec", d["d_receiver"], "dopp_med", (d["d_opp"] or {}).get("median"),
                  "diff_med", (d["d_diff"] or {}).get("median"), "opp_closer", d["opp_closer"],
                  "5m圏", d["own5_med"], d["opp5_med"], "10m圏", d["own10_med"], d["opp10_med"])
        print(side, "感度", json.dumps(data["summary"][side]["sensitivity"], ensure_ascii=False))
        print(side, "分類別", {c: (v["n"], (v["d_receiver"] or {}).get("median"),
                                   (v["d_opp"] or {}).get("median"), (v["d_aimed"] or {}).get("median"),
                                   v["opp_closer"], v["own10_med"], v["opp10_med"])
                               for c, v in data["summary"][side]["by_category"].items() if v["n"]})


if __name__ == "__main__":
    main()

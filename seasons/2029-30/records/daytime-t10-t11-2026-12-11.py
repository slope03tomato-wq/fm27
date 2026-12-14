#!/usr/bin/env python3
"""T-10（旧U-10）仮説D 身体の向き集計 ＋ T-11（旧U-11）コーナーこぼれ回収明細
（2026-12-11 日中作業、ノエル担当B）

物差し: FORMAT.md 第9節（2026-12-11固定）＋ fmlens_metrics.py。
  xGはシュート単位帰属のみ（assign_shot_xg）。種別24の完了tickを着地に使わない
  （landing_frame）。回収は「蹴った後の最初のボールイベント」が主。
  旧JSONのxGは、数え直した新値と併記する場合にだけ旧値として明示する。

T-10 母数（切り方を変えない。FORMAT第9節7）:
  winger-brake-sb-acceleration-analysis.py と同一。9試合、ノジマの完了パス
  （種別7、スローイン flags8 なし）のうち受け手が Tomoe で到達 lx < -20.16m
  （右ワイド）＝331回。次行動は受領（完了tickのフレーム）後15秒窓
  （保持が相手へ移った時点で打ち切り）内の受け手の最初のパス試行
  （7/8/10/11）／クロス（12/13/15/16）／シュート（1〜5）。方向はパス前進量
  +2m超=前向き、-2m未満=後ろ向き、それ以外=横向き。戻し完了＝次行動が
  後ろ向き／横向きの完了パス。対照として Viklund 左ワイド受領（lx>+20.16）も
  同じ切り方で数える。
  身体の向き: angle（fmlens facing direction）を受領フレームで読み、
  ノジマ攻撃方向（+ay）との角度で 前向き45度以内／横向き45度超135度以内／
  後ろ向き135度超（angle-recheck-2026-12-10 の既存3区分と同一）。
  あわせて身体の向きベクトルの横成分で「中央側（内側）を向く成分があるか」を
  記録する（右ワイドでは +lx 側、左ワイドでは -lx 側）。
  パスの来た方向: 受領したパスの前進量 +2m超=前へ進むパス、-2m未満=後ろへ
  戻るパス、それ以外=横のパス。保持時間は受領から次行動まで（次行動なしは除く）。
  セットプレー感度: 母数は旧切り方のまま主とし、除外区間方式
  （setpiece_exclusion_intervals: コーナー／FKから次の保持交代まで）に
  受領フレームが入る回を除いた数字を感度として併記する。

T-11 母数と定義（コーナーそのものが対象のためセットプレー除外の例外）:
  press-and-corner-analysis.py と同一。flags64 のイベント全種別、
  自軍49本／相手42本（鏡像）。弾道の高さは旧方式（蹴ったフレーム〜完了tick）を
  再現確認にだけ使い、主は新物差し（蹴った次フレーム〜 landing_frame の着地、
  ロー<0.6m／ミドル0.6〜1.8m／ハイ>1.8m）。監査（2026-12-11）ではコーナー91本の
  高さ分類は旧新で不変だった。
  こぼれ回収の連鎖（本集計で定義）:
    E1 = コーナーを蹴った後の最初のボールイベント（シュート1〜5／パス7,8,10,11／
         クロス12,13,15,16／種別24、同一ピリオド、コーナーから30秒以内）。
         空中戦（28／29）等の接触イベントは含まないので、E1は「第一接触」
         そのものではなく「最初に記録されたボールイベント」である。
    E1が守備側のパス／クロス／種別24（クリア等）の本を「こぼれ発生」とし、
         その着地（軌跡終点、着地時刻は landing_frame）と、
         E2 = E1の後の最初のボールイベント（E1から30秒以内）のチームを回収者とする
         （FORMAT第9節3の主物差し）。ピッチ外着地の後の再開も含むため、
         ピッチ内着地に絞った数字を併記する。
    第二波シュート = E1が守備側イベントだった本で、コーナーから30秒以内に
         攻撃側シュートがあった本。窓の数字は重複がありうる集中場所の指標で
         因果ではない。
    エリア手前10m帯（アーク付近の数値定義）= 攻撃側基準でゴールラインから
         16.5m超26.5m以内、|lx|<=20.16m。エリア内は現行定義
         （ゴールライン外も含む、fmlens_metrics.in_box）。
  セットプレーはアシスタント委任継続が前提。設定変更を結論にしない。

出力: daytime-t10-t11-2026-12-11.json ＋ 図2点（-fig1.png / -fig2.png）
"""
import collections, json, math, pathlib, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
sys.path.insert(0, str(BASE))
import build_cross_ledger as B  # noqa: E402
import fmlens_metrics as M  # noqa: E402

BELEZA = M.BELEZA_DATES
FACING = ("前向き", "横向き", "後ろ向き")


def pct(k, n):
    return round(100 * k / n, 1) if n else None


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 2) if xs else None


def wilson(k, n, z=1.96):
    if not n:
        return [None, None]
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(100 * max(0, c - h), 1), round(100 * min(1, c + h), 1)]


def rate(k, n):
    return dict(k=k, n=n, pct=pct(k, n), wilson95_pct=wilson(k, n))


def fisher(a, b, c, d):
    """2x2 [[a,b],[c,d]] の両側 Fisher 正確検定 p 値。"""
    n = a + b + c + d; r1, c1 = a + b, a + c
    def prob(x):
        return (math.comb(c1, x) * math.comb(n - c1, r1 - x)) / math.comb(n, r1)
    lo, hi = max(0, r1 - (n - c1)), min(r1, c1)
    p0 = prob(a)
    return round(sum(prob(x) for x in range(lo, hi + 1) if prob(x) <= p0 * 1.0000001), 4)


def facing_class(deg):
    if deg is None:
        return "不明"
    return "前向き" if deg <= 45 else "横向き" if deg <= 135 else "後ろ向き"


def type_class(t):
    return ("シュート" if t in M.SHOT_TYPES else "パス" if t in M.PASS_TYPES
            else "クロス" if t in M.CROSS_TYPES else "クリア等（種別24）")


# ------------------------------------------------------------------ 試合抽出
def extract(match, id2name):
    frames, events = B.parse(match["path"])
    frames = [f for f in frames if f["period"] < 3]
    B.ORIENT.clear()
    for period in (1, 2):
        ys = [p[5] for f in frames[::200] if f["period"] == period
              for p in f["players"] if p[0] == 0 and p[4]]
        if ys:
            B.ORIENT[period] = -1 if sum(ys) / len(ys) > 0 else 1
    orient = dict(B.ORIENT)
    halfL = frames[-1]["halfL"] or 50.325
    halfW = frames[-1]["halfW"] or 34.3125
    nojima = match["nojima"]
    opp = "away" if nojima == "home" else "home"
    by_tick = {f["tick"]: i for i, f in enumerate(frames)}
    slot_names = B.player_names() if match["date"] == "2029-10-24" else {}

    def to_nojima(period, x, y):
        lx, ay = B.norm(period, x, y)
        s = 1 if nojima == "home" else -1
        return s * lx, s * ay

    def facing_vec(period, ang):
        """angle（ファイル座標 0度=+y・時計回り）→ ノジマ基準 (vx, vy)。"""
        if ang is None or ang >= 361:
            return None
        s = orient.get(period, -1 if period == 1 else 1)
        t = 1 if nojima == "home" else -1
        return (t * -s * math.sin(math.radians(ang)),
                t * s * math.cos(math.radians(ang)))

    for f in frames:
        f["_ball"] = to_nojima(f["period"], f["ballX"] / 100, f["ballY"] / 100)
        pos = {}
        for p in f["players"]:
            if p[4]:
                pos[p[1]] = (*to_nojima(f["period"], p[3], p[5]), p[2],
                             p[6] if len(p) > 6 else 361, p[0])
            if slot_names and p[0] in slot_names and p[1]:
                id2name[p[1]] = slot_names[p[0]]
        f["_pos"] = pos

    rows = []
    for e in events:
        if e["tick"] not in by_tick:
            continue
        f = frames[by_tick[e["tick"]]]
        sign = 1 if e["team"] == "home" else -1
        lx, ay = B.norm(f["period"], e["lat"], e["lon"]); lx, ay = sign * lx, sign * ay
        if e["traj"]:
            elx, eay = B.norm(f["period"], e["traj"][-1][0], e["traj"][-1][1])
            elx, eay = sign * elx, sign * eay
        else:
            elx, eay = lx, ay
        if e["team"] != nojima:
            lx, ay, elx, eay = -lx, -ay, -elx, -eay
        rows.append(dict(
            date=match["date"], opponent=match["opponent"],
            beleza=match["date"] in BELEZA, team=e["team"],
            side="ノジマ" if e["team"] == nojima else "相手",
            type=e["eventType"], flags=e["flags"], tick=e["tick"],
            comp=e["completionTick"], disp=f["displayTick"], period=f["period"],
            pid=e["playerId"], rid=e["receiverId"], slot=e["playerSlot"],
            receiver_slot=e["receiverSlot"], lx=lx, ay=ay, elx=elx, eay=eay,
            halfL=halfL, halfW=halfW, frame_idx=by_tick[e["tick"]]))
    rows.sort(key=lambda r: (r["tick"], r["type"]))
    for r in rows:
        r["player"] = id2name.get(r["pid"], "")
        r["receiver"] = id2name.get(r["rid"], "")
    diag = {t: M.assign_shot_xg(frames, rows, t) for t in ("home", "away")}
    for d in diag.values():
        d.pop("delay_frames", None)
    return dict(frames=frames, rows=rows, nojima=nojima, opp=opp, by_tick=by_tick,
                halfL=halfL, halfW=halfW, facing_vec=facing_vec, xg_diag=diag,
                date=match["date"], opponent=match["opponent"])


# ------------------------------------------------------------------ T-10
def receptions(ctx, receiver_suffix, wide_test, inner_sign):
    frames, rows, nojima, opp = ctx["frames"], ctx["rows"], ctx["nojima"], ctx["opp"]
    by_tick = ctx["by_tick"]
    noj = [r for r in rows if r["team"] == nojima]
    by_pid = collections.defaultdict(list)
    for r in noj:
        by_pid[r["pid"]].append(r)
    shots = [r for r in noj if r["type"] in M.SHOT_TYPES]
    intervals = M.setpiece_exclusion_intervals(
        frames, nojima, noj, per_key="period", poss_key="possession",
        idx_key="frame_idx")

    def window_end(start_i):
        sf = frames[start_i]; j, loss_i = start_i, None
        while (j + 1 < len(frames) and frames[j + 1]["period"] == sf["period"]
               and frames[j + 1]["displayTick"] - sf["displayTick"] <= 60):
            j += 1
            if frames[j]["possession"] == opp:
                loss_i = j; break
        return (loss_i if loss_i is not None else j), loss_i

    out = []
    for r in noj:
        if not (r["type"] == 7 and not (r["flags"] & M.THROW_BIT)
                and r["receiver"].endswith(receiver_suffix) and wide_test(r["elx"])):
            continue
        si = by_tick.get(r["comp"], r["frame_idx"])
        sf = frames[si]
        end_i, loss_i = window_end(si)
        ef = frames[end_i]
        recv = sf["_pos"].get(r["rid"])
        base = (recv[0], recv[1]) if recv else (r["elx"], r["eay"])
        d_opp = min((math.hypot(v[0] - base[0], v[1] - base[1])
                     for v in sf["_pos"].values() if v[2] == opp), default=None)
        vec = ctx["facing_vec"](sf["period"], recv[3]) if recv else None
        deg = (round(math.degrees(math.acos(max(-1.0, min(1.0, vec[1])))), 1)
               if vec else None)
        # 蹴った瞬間の向き（感度）
        kf = frames[r["frame_idx"]]
        krecv = kf["_pos"].get(r["rid"])
        kvec = ctx["facing_vec"](kf["period"], krecv[3]) if krecv else None
        kdeg = (round(math.degrees(math.acos(max(-1.0, min(1.0, kvec[1])))), 1)
                if kvec else None)
        nxt = None
        for s in by_pid.get(r["rid"], []):
            if s["tick"] <= r["comp"]:
                continue
            if s["tick"] > ef["tick"]:
                break
            if (s["type"] in M.PASS_TYPES + M.CROSS_TYPES + M.SHOT_TYPES
                    and not (s["flags"] & M.THROW_BIT)):
                nxt = s; break
        if nxt is None:
            act = "喪失（受け手の次行動なし）" if loss_i is not None else "保持継続（15秒以内に次行動なし）"
            move_end = end_i
        elif nxt["type"] in M.CROSS_TYPES:
            act, move_end = "クロス", nxt["frame_idx"]
        elif nxt["type"] in M.SHOT_TYPES:
            act, move_end = "シュート", nxt["frame_idx"]
        else:
            g = nxt["eay"] - nxt["ay"]
            act = "前向きパス" if g > 2 else "後ろ向きパス" if g < -2 else "横向きパス"
            move_end = nxt["frame_idx"]
        ays = [frames[k]["_pos"][r["rid"]][1] for k in range(si, move_end + 1)
               if r["rid"] in frames[k]["_pos"]]
        gain_in = r["eay"] - r["ay"]
        out.append(dict(
            date=r["date"], opponent=r["opponent"], beleza=r["beleza"],
            minute=round(sf["displayTick"] / 240, 1),
            sender=r["player"], lx=round(r["elx"], 2), ay=round(r["eay"], 2),
            third=M.third_of(r["eay"], r["halfL"]),
            facing_deg=deg, facing=facing_class(deg),
            facing_kick_deg=kdeg, facing_kick=facing_class(kdeg),
            inner_component=(round(inner_sign * vec[0], 3) if vec else None),
            facing_inner=(bool(inner_sign * vec[0] > 0) if vec else None),
            nearest_opp_m=round(d_opp, 2) if d_opp is not None else None,
            incoming=("前へ進むパス" if gain_in > 2 else
                      "後ろへ戻るパス" if gain_in < -2 else "横のパス"),
            incoming_gain_m=round(gain_in, 2),
            incoming_dist_m=round(math.hypot(r["elx"] - r["lx"], r["eay"] - r["ay"]), 2),
            next_action=act,
            return_completed=bool(act in ("後ろ向きパス", "横向きパス") and nxt
                                  and nxt["type"] == 7 and not (nxt["flags"] & M.THROW_BIT)),
            hold_sec=(round((frames[move_end]["displayTick"] - sf["displayTick"]) / 4, 2)
                      if nxt else None),
            carry_max_gain_m=(round(max(ays) - ays[0], 2) if ays else None),
            shot15=any(r["comp"] < s["tick"] <= ef["tick"] for s in shots),
            loss15=loss_i is not None,
            in_setpiece_interval=any(lo <= si <= hi for lo, hi, _, _ in intervals),
            pass_flags=r["flags"]))
    return out


def t10_block(rs):
    n = len(rs)
    if not n:
        return dict(n=0)
    nxt = collections.Counter(r["next_action"] for r in rs)
    fwd = sum(r["next_action"] in ("前向きパス", "クロス", "シュート") for r in rs)
    back = sum(r["next_action"] in ("後ろ向きパス", "横向きパス") for r in rs)
    return dict(
        n=n, next_action=dict(nxt.most_common()),
        forward_pass=rate(nxt.get("前向きパス", 0), n),
        back_pass=rate(nxt.get("後ろ向きパス", 0), n),
        forward_group=rate(fwd, n), return_attempt=rate(back, n),
        return_completed=rate(sum(r["return_completed"] for r in rs), n),
        no_next=rate(n - fwd - back, n),
        hold_median_sec=med([r["hold_sec"] for r in rs]),
        carry_max_gain_median_m=med([r["carry_max_gain_m"] for r in rs]),
        carry_ge5m=rate(sum((r["carry_max_gain_m"] or -99) >= 5 for r in rs), n),
        cross=rate(nxt.get("クロス", 0), n),
        nearest_opp_median_m=med([r["nearest_opp_m"] for r in rs]),
        open_ge5_pct=pct(sum((r["nearest_opp_m"] or 0) >= 5 for r in rs), n),
        shot15=rate(sum(r["shot15"] for r in rs), n),
        loss15=rate(sum(r["loss15"] for r in rs), n))


def t10_summary(rs, label):
    by_f = {c: t10_block([r for r in rs if r["facing"] == c]) for c in FACING}
    # 主対照: 前向きで受けた回と後ろ向きで受けた回で、戻し試行／前進系の差
    def contrast(key):
        a = [r for r in rs if r["facing"] == "前向き"]
        b = [r for r in rs if r["facing"] == "後ろ向き"]
        ka = sum(key(r) for r in a); kb = sum(key(r) for r in b)
        return dict(forward_facing=rate(ka, len(a)), back_facing=rate(kb, len(b)),
                    fisher_p=fisher(ka, len(a) - ka, kb, len(b) - kb)
                    if a and b else None)
    return dict(
        label=label, n=len(rs),
        angle_coverage=rate(sum(r["facing_deg"] is not None for r in rs), len(rs)),
        facing_dist={c: rate(sum(r["facing"] == c for r in rs), len(rs)) for c in FACING},
        facing_deg_median=med([r["facing_deg"] for r in rs]),
        by_facing=by_f,
        contrast_return_attempt=contrast(
            lambda r: r["next_action"] in ("後ろ向きパス", "横向きパス")),
        contrast_forward_group=contrast(
            lambda r: r["next_action"] in ("前向きパス", "クロス", "シュート")),
        contrast_back_pass=contrast(lambda r: r["next_action"] == "後ろ向きパス"),
        facing_by_next={
            a: dict(n=sum(r["next_action"] == a for r in rs),
                    facing={c: sum(r["next_action"] == a and r["facing"] == c for r in rs)
                            for c in FACING},
                    facing_deg_median=med([r["facing_deg"] for r in rs
                                           if r["next_action"] == a]),
                    hold_median_sec=med([r["hold_sec"] for r in rs
                                         if r["next_action"] == a]))
            for a in sorted({r["next_action"] for r in rs})},
        inner_facing={
            c: rate(sum(bool(r["facing_inner"]) for r in rs if r["facing"] == c),
                    sum(r["facing"] == c for r in rs)) for c in FACING},
        lateral_inner_vs_touchline=dict(
            inner=t10_block([r for r in rs if r["facing"] == "横向き" and r["facing_inner"]]),
            touchline=t10_block([r for r in rs if r["facing"] == "横向き"
                                 and r["facing_inner"] is False])),
        by_incoming={
            k: dict(n=sum(r["incoming"] == k for r in rs),
                    facing={c: sum(r["incoming"] == k and r["facing"] == c for r in rs)
                            for c in FACING},
                    block=t10_block([r for r in rs if r["incoming"] == k]))
            for k in ("前へ進むパス", "横のパス", "後ろへ戻るパス")},
        by_third_x_facing={
            t: {c: t10_block([r for r in rs if r["third"] == t and r["facing"] == c])
                for c in FACING}
            for t in ("ファイナルサード", "ミドルサード", "自陣サード")},
        by_openness_x_facing={
            k: {c: t10_block([r for r in sub if r["facing"] == c]) for c in FACING}
            for k, sub in (("最寄り相手5m以上", [r for r in rs if (r["nearest_opp_m"] or 0) >= 5]),
                           ("最寄り相手5m未満", [r for r in rs if (r["nearest_opp_m"] or 99) < 5]))},
        kick_frame_sensitivity={
            c: t10_block([r for r in rs if r["facing_kick"] == c]) for c in FACING})


# ------------------------------------------------------------------ T-11
def zone_atk(lx, ay, halfL, halfW):
    """攻撃側基準の位置区分（ゴールライン外もエリア内に数える現行定義を先に判定）。"""
    if abs(lx) > halfW or ay < -halfL:
        return "ピッチ外（サイド／自陣ゴール側）"
    if M.in_box(lx, ay, halfL):
        return "ペナルティエリア内"
    if ay > halfL:
        return "ピッチ外（ゴールライン外・エリア幅の外）"
    if halfL - 26.5 <= ay < halfL - 16.5 and abs(lx) <= 20.16:
        return "エリア手前10m帯"
    if ay > halfL / 3:
        return "それ以外のファイナルサード"
    return "ミドルサード以遠"


def corners(ctx):
    frames, rows, by_tick = ctx["frames"], ctx["rows"], ctx["by_tick"]
    halfL, halfW = ctx["halfL"], ctx["halfW"]
    ball = [r for r in rows if r["type"] in M.BALL_TYPES]
    out = []
    for c in rows:
        if not (c["flags"] & M.CORNER_BIT):
            continue
        atk_raw = c["team"]
        sgn = 1 if atk_raw == ctx["nojima"] else -1  # ノジマ基準→攻撃側基準
        i = c["frame_idx"]; f = frames[i]
        comp_i = by_tick.get(c["comp"], i)
        old_h = max(frames[j]["ballZ"] / 100 for j in range(i, max(i, comp_i) + 1))
        land_i, land_d, land_how = M.landing_frame(frames, c, by_tick)
        new_h = M.max_height(frames, c, land_i)

        def counts(frame):
            box = collections.Counter(); band = collections.Counter()
            for v in frame["_pos"].values():
                px, py = sgn * v[0], sgn * v[1]
                rel = "攻撃側" if v[2] == atk_raw else "守備側"
                if M.in_box(px, py, halfL):
                    box[rel] += 1
                    if v[4] not in (0, 18):
                        box[rel + "GK除く"] += 1
                elif halfL - 26.5 <= py < halfL - 16.5 and abs(px) <= 20.16:
                    band[rel] += 1
            return box, band

        box0, band0 = counts(f)
        after = [r for r in ball if r["tick"] > c["tick"] and r["period"] == c["period"]
                 and 0 < r["disp"] - c["disp"] <= 120]
        e1 = after[0] if after else None
        atk_shots = [r for r in after if r["team"] == atk_raw and r["type"] in M.SHOT_TYPES]
        s15 = [r for r in atk_shots if r["disp"] - c["disp"] <= 60]
        # 得点増分（旧方式と同じ窓の最後のフレーム）
        def goals_within(delta):
            j = i
            while (j + 1 < len(frames) and frames[j + 1]["period"] == f["period"]
                   and frames[j + 1]["displayTick"] - f["displayTick"] <= delta):
                j += 1
            return frames[j][atk_raw]["goals"] - f[atk_raw]["goals"]

        rec = dict(
            date=c["date"], opponent=c["opponent"], beleza=c["beleza"],
            team=c["side"], minute=round(c["disp"] / 240, 1), type=c["type"],
            kind="直接" if c["type"] in M.CROSS_TYPES else "ショート等",
            kicker=c["player"] or None, side_lx=round(sgn * c["lx"], 1),
            height_old=M.height_class(old_h), height=M.height_class(new_h),
            max_h_m=round(new_h, 2), landing_how=land_how,
            land_lx=round(sgn * c["elx"], 1), land_ay=round(sgn * c["eay"], 1),
            land_in_box=M.in_box(sgn * c["elx"], sgn * c["eay"], halfL),
            completed=c["receiver_slot"] != 255,
            box_atk=box0["攻撃側"], box_def=box0["守備側"],
            box_def_ex_gk=box0["守備側GK除く"],
            band_atk_at_kick=band0["攻撃側"], band_def_at_kick=band0["守備側"],
            shot15=len(s15), shot30=len(atk_shots),
            xg15_shot_unit=M.shots_xg(s15), xg30_shot_unit=M.shots_xg(atk_shots),
            goal15=goals_within(60), goal30=goals_within(120),
            atk_shots_detail=[dict(sec=round((s["disp"] - c["disp"]) / 4, 2),
                                   xg_shot_unit=s.get("_xg"), type=s["type"],
                                   lx=round(sgn * s["lx"], 1), ay=round(sgn * s["ay"], 1))
                              for s in atk_shots],
            e1=None, spill=None, second_wave_shot=False)
        if e1:
            rel1 = "攻撃側" if e1["team"] == atk_raw else "守備側"
            _, band1 = counts(frames[e1["frame_idx"]])
            rec["e1"] = dict(
                rel=rel1, type=e1["type"], type_class=type_class(e1["type"]),
                sec=round((e1["disp"] - c["disp"]) / 4, 2),
                player=e1["player"] or None,
                lx=round(sgn * e1["lx"], 1), ay=round(sgn * e1["ay"], 1),
                zone=zone_atk(sgn * e1["lx"], sgn * e1["ay"], halfL, halfW),
                band_atk=band1["攻撃側"], band_def=band1["守備側"],
                completed_receiver=e1["receiver_slot"] != 255,
                flags=e1["flags"])
            rec["second_wave_shot"] = bool(
                rel1 == "守備側" and any(s["tick"] > e1["tick"] for s in atk_shots))
            if rel1 == "守備側" and e1["type"] not in M.SHOT_TYPES:
                li, ld, how = M.landing_frame(frames, e1, by_tick)
                elx, eay = sgn * e1["elx"], sgn * e1["eay"]
                e2 = M.first_ball_event(ball, e1["tick"], e1["period"], e1["disp"],
                                        within_sec=30)
                rec["spill"] = dict(
                    clear_type_class=type_class(e1["type"]),
                    land_lx=round(elx, 1), land_ay=round(eay, 1),
                    land_zone=zone_atk(elx, eay, halfL, halfW),
                    land_in_pitch=bool(abs(elx) <= halfW and -halfL <= eay <= halfL),
                    goal_line_dist_m=round(halfL - eay, 1),
                    clear_dist_m=round(math.hypot(e1["elx"] - e1["lx"],
                                                  e1["eay"] - e1["ay"]), 1),
                    landing_how=how,
                    recovery=None if not e2 else dict(
                        rel="攻撃側" if e2["team"] == atk_raw else "守備側",
                        type_class=type_class(e2["type"]), type=e2["type"],
                        sec_from_e1=round((e2["disp"] - e1["disp"]) / 4, 2),
                        sec_from_corner=round((e2["disp"] - c["disp"]) / 4, 2),
                        player=e2["player"] or None,
                        lx=round(sgn * e2["lx"], 1), ay=round(sgn * e2["ay"], 1),
                        zone=zone_atk(sgn * e2["lx"], sgn * e2["ay"], halfL, halfW),
                        restart=bool(e2["flags"] & (M.THROW_BIT | M.CORNER_BIT | M.FK_BIT)),
                        flags=e2["flags"]))
        out.append(rec)
    return out


def t11_block(rs):
    n = len(rs)
    if not n:
        return dict(n=0)
    spills = [r for r in rs if r["spill"]]
    inp = [r for r in spills if r["spill"]["land_in_pitch"]]
    def rec_rate(sub):
        got = [r for r in sub if r["spill"]["recovery"]]
        return dict(n=len(sub), with_recovery_event=len(got),
                    attacker_recovered=rate(
                        sum(r["spill"]["recovery"]["rel"] == "攻撃側" for r in got),
                        len(got)),
                    restart_n=sum(r["spill"]["recovery"]["restart"] for r in got))
    return dict(
        n=n, completed=rate(sum(r["completed"] for r in rs), n),
        land_in_box=sum(r["land_in_box"] for r in rs),
        height=dict(collections.Counter(r["height"] for r in rs)),
        kind=dict(collections.Counter(r["kind"] for r in rs)),
        shot15_n=sum(r["shot15"] for r in rs),
        shot_any15=rate(sum(r["shot15"] > 0 for r in rs), n),
        shot30_n=sum(r["shot30"] for r in rs),
        xg15_shot_unit=round(sum(r["xg15_shot_unit"] for r in rs), 4),
        xg30_shot_unit=round(sum(r["xg30_shot_unit"] for r in rs), 4),
        goal15=sum(r["goal15"] for r in rs), goal30=sum(r["goal30"] for r in rs),
        e1_rel=dict(collections.Counter(r["e1"]["rel"] if r["e1"] else "30秒以内にボールイベントなし"
                                        for r in rs)),
        e1_detail=dict(collections.Counter(
            f"{r['e1']['rel']}・{r['e1']['type_class']}" if r["e1"] else "なし"
            for r in rs).most_common()),
        e1_sec_median=med([r["e1"]["sec"] for r in rs if r["e1"]]),
        direct_shot_e1=sum(bool(r["e1"] and r["e1"]["rel"] == "攻撃側"
                                and r["e1"]["type_class"] == "シュート") for r in rs),
        second_wave_shot=rate(sum(r["second_wave_shot"] for r in rs), n),
        spill_n=len(spills),
        spill_land_zone=dict(collections.Counter(
            r["spill"]["land_zone"] for r in spills).most_common()),
        spill_goal_line_dist_median_m=med(
            [r["spill"]["goal_line_dist_m"] for r in spills]),
        spill_clear_dist_median_m=med([r["spill"]["clear_dist_m"] for r in spills]),
        spill_recovery_all=rec_rate(spills),
        spill_recovery_in_pitch=rec_rate(inp),
        spill_recovery_by_zone={
            z: rec_rate([r for r in spills if r["spill"]["land_zone"] == z])
            for z in sorted({r["spill"]["land_zone"] for r in spills})},
        spill_by_e1_type={
            k: dict(block_n=len(sub),
                    land_zone=dict(collections.Counter(
                        r["spill"]["land_zone"] for r in sub).most_common()),
                    goal_line_dist_median_m=med(
                        [r["spill"]["goal_line_dist_m"] for r in sub]),
                    recovery=rec_rate(sub),
                    recovery_in_pitch=rec_rate(
                        [r for r in sub if r["spill"]["land_in_pitch"]]),
                    second_wave_shot_n=sum(r["second_wave_shot"] for r in sub))
            for k, sub in sorted(collections.defaultdict(list, {
                k: [r for r in spills if r["spill"]["clear_type_class"] == k]
                for k in {r["spill"]["clear_type_class"] for r in spills}}).items())},
        spill_e1_completed_receiver_n=sum(
            bool(r["e1"] and r["e1"].get("completed_receiver")) for r in spills),
        second_wave_timing=dict(
            corners_with_shot_after_def_e1_le15s=sum(
                bool(r["second_wave_shot"] and any(
                    s["sec"] <= 15 for s in r["atk_shots_detail"])) for r in rs),
            corners_with_shot_after_def_e1_15_30s_only=sum(
                bool(r["second_wave_shot"] and not any(
                    s["sec"] <= 15 for s in r["atk_shots_detail"])) for r in rs),
            recovered_and_shot30=sum(
                bool(r["spill"] and r["spill"]["recovery"]
                     and r["spill"]["recovery"]["rel"] == "攻撃側"
                     and r["shot30"] > 0) for r in rs),
            attacker_recovered_n=sum(
                bool(r["spill"] and r["spill"]["recovery"]
                     and r["spill"]["recovery"]["rel"] == "攻撃側") for r in rs)),
        band_atk_at_kick=dict(median=med([r["band_atk_at_kick"] for r in rs]),
                              dist=dict(sorted(collections.Counter(
                                  r["band_atk_at_kick"] for r in rs).items()))),
        band_atk_at_e1_median=med([r["e1"]["band_atk"] for r in rs if r["e1"]]),
        box_atk_median=med([r["box_atk"] for r in rs]),
        box_def_ex_gk_median=med([r["box_def_ex_gk"] for r in rs]))


# ------------------------------------------------------------------ 図
def figures(t10, own, opp):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for fnt in font_manager.findSystemFonts():
        if "NotoSansCJK" in fnt or "NotoSerifCJK" in fnt:
            font_manager.fontManager.addfont(fnt)
    plt.rcParams["font.family"] = ["Noto Sans CJK JP", "Noto Serif CJK JP", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    # 図1: T-10 向き×次行動
    cats = [("前向きパス", "#1b7a43"), ("クロス", "#57a773"), ("シュート", "#a8d5ba"),
            ("横向きパス", "#e0b34c"), ("後ろ向きパス", "#c1553b"),
            ("次行動なし", "#9aa0a6")]
    fig, ax = plt.subplots(figsize=(9.2, 4.6))
    labels = []
    for yi, c in enumerate(FACING):
        b = t10["by_facing"][c]; n = b["n"]; left = 0
        labels.append(f"{c}\n{n}回")
        for name, col in cats:
            k = (b["no_next"]["k"] if name == "次行動なし"
                 else b["next_action"].get(name, 0))
            w = 100 * k / n if n else 0
            ax.barh(yi, w, left=left, color=col, edgecolor="white",
                    label=name if yi == 0 else None)
            if w >= 6:
                ax.text(left + w / 2, yi, f"{k}\n{w:.1f}%", ha="center",
                        va="center", fontsize=8.5, color="white")
            left += w
    ax.set_yticks(range(len(FACING)), labels); ax.invert_yaxis()
    ax.set_xlim(0, 100); ax.set_xlabel("次行動の割合（%）")
    ax.set_title("T-10（旧U-10）Tomoe右ワイド受領331回：受領時の身体の向き×次行動\n"
                 "前向き=攻撃方向と45度以内／横向き=45度超135度以内／後ろ向き=135度超",
                 fontsize=11, loc="left")
    ax.legend(ncol=6, loc="upper center", bbox_to_anchor=(.5, -.16), fontsize=9,
              frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(BASE / "daytime-t10-t11-2026-12-11-fig1.png", dpi=180)
    plt.close(fig)

    # 図2: T-11 コーナーの連鎖（自軍／相手）
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 4.8),
                             gridspec_kw=dict(width_ratios=[1.25, 1]))
    for ax, (name, b, col) in zip(axes, [("ノジマ", own, "#2456a6"),
                                         ("相手・直接のみ（鏡像）", opp, "#8a8f98")]):
        spill = b["spill_n"]; inp = b["spill_recovery_in_pitch"]
        steps = [("コーナー", b["n"]), ("E1が守備側の\nパス／クリア等", spill),
                 ("こぼれが\nピッチ内着地", inp["n"]),
                 ("攻撃側が回収\n（次のボールイベント）",
                  inp["attacker_recovered"]["k"]),
                 ("第二波シュート\n（30秒以内）", b["second_wave_shot"]["k"])]
        ax.barh(range(len(steps)), [v for _, v in steps], color=col)
        for yi, (_, v) in enumerate(steps):
            ax.text(v + .6, yi, f"{v}本", va="center", fontsize=10)
        ax.set_yticks(range(len(steps)), [k for k, _ in steps], fontsize=9)
        ax.invert_yaxis(); ax.set_xlim(0, max(own["n"], opp["n"]) * 1.22)
        ax.set_title(f"{name} {b['n']}本", fontsize=11, loc="left")
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle("T-11（旧U-11）コーナー後の連鎖：こぼれ発生→ピッチ内着地→回収→第二波\n"
                 "E1=コーナー後の最初のボールイベント（空中戦等の接触は含まない）",
                 fontsize=11, x=.02, ha="left")
    fig.tight_layout(rect=(0, 0, 1, .88))
    fig.savefig(BASE / "daytime-t10-t11-2026-12-11-fig2.png", dpi=180)
    plt.close(fig)


def main():
    matches = B.collect_matches()
    ordered = sorted(matches, key=lambda m: m["date"] != "2029-10-24")
    id2name, tom, vik, cor, diags = {}, [], [], [], []
    for m in ordered:
        ctx = extract(m, id2name)
        tom += receptions(ctx, "Tomoe", lambda lx: lx < -20.16, +1)
        vik += receptions(ctx, "Viklund", lambda lx: lx > 20.16, -1)
        cor += corners(ctx)
        diags.append(dict(date=ctx["date"], opponent=ctx["opponent"],
                          xg_diag=ctx["xg_diag"]))
        print(m["date"], "tom", len(tom), "vik", len(vik), "corners", len(cor),
              flush=True)
        del ctx
    own = [r for r in cor if r["team"] == "ノジマ"]
    opp = [r for r in cor if r["team"] == "相手"]
    nxt = collections.Counter(r["next_action"] for r in tom)
    out = dict(
        scope=dict(matches=9, dates=sorted(m["date"] for m in matches),
                   beleza_dates=sorted(BELEZA), xg_diagnostics=diags),
        reproduction=dict(
            t10=dict(n=len(tom), expected_n=331, next_action=dict(nxt.most_common()),
                     expected=dict(後ろ向きパス=104, 横向きパス=26, 前向きパス=82,
                                   クロス=42, 次行動なし=75, 戻し完了=122,
                                   保持時間中央値秒=3.0, 最寄り相手中央値m=6.77,
                                   **{"5m以上空き%": 67.4}),
                     return_completed=sum(r["return_completed"] for r in tom),
                     hold_median_sec=med([r["hold_sec"] for r in tom]),
                     hold_n=sum(r["hold_sec"] is not None for r in tom),
                     nearest_opp_median_m=med([r["nearest_opp_m"] for r in tom]),
                     open_ge5_pct=pct(sum((r["nearest_opp_m"] or 0) >= 5 for r in tom),
                                      len(tom)),
                     by_third=dict(collections.Counter(r["third"] for r in tom))),
            t11=dict(own_n=len(own), opp_n=len(opp), expected=dict(
                        own=49, opp=42, own_completed=6, opp_completed=15,
                        own_shot15=9, own_shot30=10, own_goal15=2,
                        own_middle_ball_old=7, own_high_old=42, own_land_in_box=49,
                        opp_shot15=7, opp_shot30=9, opp_land_in_box=30),
                     own_completed=sum(r["completed"] for r in own),
                     opp_completed=sum(r["completed"] for r in opp),
                     own_shot15=sum(r["shot15"] for r in own),
                     own_shot30=sum(r["shot30"] for r in own),
                     own_goal15=sum(r["goal15"] for r in own),
                     own_height_old=dict(collections.Counter(r["height_old"] for r in own)),
                     own_height_new=dict(collections.Counter(r["height"] for r in own)),
                     height_changed_n=sum(r["height"] != r["height_old"] for r in cor),
                     own_land_in_box=sum(r["land_in_box"] for r in own),
                     opp_shot15=sum(r["shot15"] for r in opp),
                     opp_shot30=sum(r["shot30"] for r in opp),
                     opp_land_in_box=sum(r["land_in_box"] for r in opp),
                     old_vs_new_xg=dict(
                         note="旧値は累積xG窓差分（phenomenon-10-recheck.json）。"
                              "FORMAT第9節8により新値（シュート単位帰属）と併記する場合のみ引用可",
                         own_15=dict(old=0.720, new=round(sum(r["xg15_shot_unit"] for r in own), 4)),
                         own_30=dict(old=0.836, new=round(sum(r["xg30_shot_unit"] for r in own), 4)),
                         opp_15=dict(old=1.188, new=round(sum(r["xg15_shot_unit"] for r in opp), 4)),
                         opp_30=dict(old=1.557, new=round(sum(r["xg30_shot_unit"] for r in opp), 4))))),
        t10_tomoe=t10_summary(tom, "Tomoe右ワイド受領"),
        t10_tomoe_excl_beleza=t10_summary([r for r in tom if not r["beleza"]],
                                          "Tomoe右ワイド受領（ベレーザ2試合除外）"),
        t10_tomoe_setpiece_sensitivity=dict(
            in_interval_n=sum(r["in_setpiece_interval"] for r in tom),
            summary=t10_summary([r for r in tom if not r["in_setpiece_interval"]],
                                "Tomoe右ワイド受領（セットプレー除外区間を除く）")),
        t10_viklund_contrast=t10_summary(vik, "Viklund左ワイド受領（対照）"),
        t10_detail=tom,
        t11=dict(
            own=t11_block(own), opp=t11_block(opp),
            own_direct=t11_block([r for r in own if r["kind"] == "直接"]),
            opp_direct=t11_block([r for r in opp if r["kind"] == "直接"]),
            opp_short=t11_block([r for r in opp if r["kind"] != "直接"]),
            own_excl_beleza=t11_block([r for r in own if not r["beleza"]]),
            opp_excl_beleza=t11_block([r for r in opp if not r["beleza"]]),
            own_by_height={h: t11_block([r for r in own if r["height"] == h])
                           for h in sorted({r["height"] for r in own})},
            opp_by_height={h: t11_block([r for r in opp if r["height"] == h])
                           for h in sorted({r["height"] for r in opp})},
            own_by_kicker={k: t11_block([r for r in own if r["kicker"] == k])
                           for k in sorted({r["kicker"] for r in own if r["kicker"]})},
            own_by_band_atk_at_kick={
                str(k): t11_block([r for r in own if r["band_atk_at_kick"] == k])
                for k in sorted({r["band_atk_at_kick"] for r in own})},
            own_middle_ball_detail=[r for r in own if r["height"] == "ミドルボール"],
            detail=cor))
    (BASE / "daytime-t10-t11-2026-12-11.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1))
    figures(out["t10_tomoe"], out["t11"]["own"], out["t11"]["opp_direct"])
    print(json.dumps(out["reproduction"], ensure_ascii=False, indent=1))
    print("T10 facing", json.dumps(out["t10_tomoe"]["facing_dist"], ensure_ascii=False))
    print("T11 own", json.dumps(out["t11"]["own"], ensure_ascii=False))
    print("T11 opp", json.dumps(out["t11"]["opp"], ensure_ascii=False))


if __name__ == "__main__":
    main()

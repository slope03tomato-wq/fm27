#!/usr/bin/env python3
"""優先順位3「ウインガーブレーキ／SB加速器」深掘り（2026-12-09）。

問い（型8段: 現象を条件付き仮説へ言い換え、役割前提・母数・定義を先に固定）:
  右W・Tomoeは前進を止めているのか（ブレーキ）、戻した後に中央／反対側へ
  展開する作り直しの起点なのか。右SB・Shimabukuroは前進を生んでいるのか。
  右ハーフスペース・Sasaiの位置と寄せが、Tomoeの次行動を決めているのか。
  左（IF・Viklund／DL位置WB・Kitahara／Hazekawa）は対照としてのみ使う。

前提（今季固定のプレーモデル、モデル自体は検証しない）:
  Tomoe=右W、Shimabukuro=右SB、Sasai=右ハーフスペース（主戦場固定）。
  Viklundは放出前提のため、左の後任基準への含意を最後に分けて書く。

定義（集計前に固定。既存 kitahara-hazekawa-viklund-analysis.py と同一基盤を再利用）:
  対象: 取得済み .fmlens 9試合、ノジマのみ。既存の「8試合・151本」と
    「9試合・157本」を混ぜない。本書は9試合を主母数とし、ベレーザ2試合
    （2029-09-16カップ、2029-10-20）を除いた7試合を感度として併記する。
  完了パス=種別7かつスローイン(flags bit3)なし。パス試行=種別7/8/10/11。
    クロス=種別12/13/15/16、コーナー(flags bit6)除外。シュート=種別1〜5。
  5レーン: ペナルティエリア幅40.32m基準。中央 |lx|<=9.16m、
    ハーフスペース 9.16<|lx|<=20.16m、ワイド |lx|>20.16m。lx+が左、lx-が右。
    3サードは ay と halfL/3 で分ける（ay+が相手ゴール方向）。
  受領: 完了パスの到達位置。保持時間=受領フレームから受け手の次行動
    （最初のパス試行／クロス／シュート）までの秒（displayTick 4tick=1秒）。
    次行動なし（喪失／15秒保持継続）は保持時間の中央値から分けて数える。
  次行動の方向: パス前進量 +2m超=前向き、-2m未満=後ろ向き、それ以外=横向き。
    「戻し」=次行動が後ろ向きパスまたは横向きパス（内側／後方への受け渡し）。
  オープンな受領: 受領フレームで受け手の最寄り相手5m以上（感度3m以内）。
  内側の受け手が「受けられる位置」（主判定、受領フレームで判定）:
    候補が出場中、Tomoeとの距離30m以内、前進量（候補ay-Tomoe ay）-2m以上、
    候補の最寄り相手3m以上、Tomoe→候補の線分の内側（両端2m除く）から
    1.5m以内に相手がいない。左の対照はViklund受領時のHazekawaで同条件。
  戻した後の展開: 戻しパス完了時点から15秒（感度10秒／30秒）、同一ピリオド、
    保持が相手へ移った時点で打ち切る。数えるのは、シュート本数、xG増分、
    ファイナルサード中央／ハーフスペースへの到達（完了パス到達位置または
    シュート位置が ay>halfL/3 かつ |lx|<=20.16m）、左ハーフスペース／
    左ワイドへの到達（到達 lx>9.16m）、右ワイドへの再到達、到達までの秒。
    時間窓指標は重複計上があり得るため、因果ではなく集中場所の指標。
  プログレッシブパス（Wyscout式）: 前進量が自陣ハーフ内30m以上／
    ハーフ跨ぎ15m以上／相手ハーフ内10m以上。
  弾道: ローボール最高点0.6m未満／ミドルボール0.6〜1.8m／ハイボール1.8m超。
  スコア状態: 受領フレーム時点の得点差（リード／同点／ビハインド）。
出力: 同フォルダ winger-brake-sb-acceleration-analysis.json と標準出力の要約。
"""
import bisect, collections, csv, importlib.util, json, math, pathlib, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "data/2029-30/cross-ledger"))
import build_cross_ledger as B  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "kitahara", BASE / "kitahara-hazekawa-viklund-analysis.py")
K = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(K)

BELEZA_DATES = {"2029-09-16", "2029-10-20"}


def pct(n, d):
    return round(100 * n / d, 1) if d else None


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 2) if xs else None


def q(xs, p):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    return round(xs[min(len(xs) - 1, int(p * len(xs)))], 2)


def third_of(ay, halfL):
    return "ファイナルサード" if ay > halfL / 3 else \
        "自陣サード" if ay < -halfL / 3 else "ミドルサード"


def lane_side(lx):
    if lx > 20.16:
        return "左ワイド"
    if lx > 9.16:
        return "左ハーフスペース"
    if lx < -20.16:
        return "右ワイド"
    if lx < -9.16:
        return "右ハーフスペース"
    return "中央"


def enrich_match(rows, frames, nojima, opponent):
    """受領フレームの全選手位置・スコア・展開追跡用の索引を付ける。"""
    opp = "away" if nojima == "home" else "home"
    by_tick = {f["tick"]: i for i, f in enumerate(frames)}
    for r in rows:
        r["opponent"] = opponent
        r["beleza"] = r["date"] in BELEZA_DATES
        if not K.is_completed(r):
            continue
        si = by_tick.get(r["comp"], r["frame_idx"])
        sf = frames[si]
        r["_recv_i"] = si
        r["_recv_disp"] = sf["displayTick"]
        r["_recv_pos_all"] = dict(sf["_pos"])
        r["_score_diff"] = sf[nojima]["goals"] - sf[opp]["goals"]
        r["_minute"] = round(sf["displayTick"] / 240, 1)
    return by_tick


def candidate_at_reception(r, cand_pid):
    """受領フレームで内側候補が受けられる位置か（主判定は冒頭の定義）。"""
    pos = r.get("_recv_pos_all") or {}
    cand = pos.get(cand_pid)
    base = r.get("recv_pos")
    if not cand or not base:
        return None
    dist = math.hypot(cand[0] - base[0], cand[1] - base[1])
    fwd = cand[1] - base[1]
    opps = [v for v in pos.values() if v[2] != cand[2]]
    nearest_opp = min((math.hypot(v[0] - cand[0], v[1] - cand[1])
                       for v in opps), default=None)
    vx, vy = cand[0] - base[0], cand[1] - base[1]
    L2 = vx * vx + vy * vy
    lane_min = None
    if L2 > 0:
        L = math.sqrt(L2)
        for v in opps:
            t = ((v[0] - base[0]) * vx + (v[1] - base[1]) * vy) / L2
            if 2 / L <= t <= 1 - 2 / L:
                d = abs((v[0] - base[0]) * vy - (v[1] - base[1]) * vx) / L
                lane_min = d if lane_min is None else min(lane_min, d)
    ok = (dist <= 30 and fwd >= -2
          and (nearest_opp is None or nearest_opp >= 3.0)
          and (lane_min is None or lane_min >= 1.5))
    return dict(ok=ok, dist=round(dist, 2), fwd=round(fwd, 2),
                cand_lx=round(cand[0], 2), cand_ay=round(cand[1], 2),
                nearest_opp_m=round(nearest_opp, 2)
                if nearest_opp is not None else None,
                lane_min_m=round(lane_min, 2) if lane_min is not None else None)


class MatchCtx:
    def __init__(self, rows, frames, nojima):
        self.rows = rows
        self.frames = frames
        self.nojima = nojima
        self.opp = "away" if nojima == "home" else "home"
        self.completed = [r for r in rows if K.is_completed(r)]
        self.by_tick_pid = {(r["tick"], r["pid"]): r for r in rows}
        self.sorted_rows = sorted(rows, key=lambda r: r["tick"])
        self.sorted_ticks = [r["tick"] for r in self.sorted_rows]
        self._cache = {}

    def outcome(self, start_row, window_sec):
        key = (start_row["tick"], start_row["pid"], window_sec)
        if key in self._cache:
            return self._cache[key]
        result = self._outcome(start_row, window_sec)
        self._cache[key] = result
        return result

    def _outcome(self, start_row, window_sec):
        """start_row（完了パス）の受領完了から window 秒の展開。"""
        si = start_row["_recv_i"]
        sf = self.frames[si]
        end_i, loss = si, False
        j = si
        while j + 1 < len(self.frames) \
                and self.frames[j + 1]["period"] == sf["period"] \
                and self.frames[j + 1]["displayTick"] - sf["displayTick"] \
                <= window_sec * 4:
            j += 1
            if self.frames[j]["possession"] == self.opp:
                loss = True
                break
        end_i = j
        ef = self.frames[end_i]
        lo = bisect.bisect_right(self.sorted_ticks, start_row["comp"])
        hi = bisect.bisect_right(self.sorted_ticks, ef["tick"])
        evs = [r for r in self.sorted_rows[lo:hi]
               if r["period"] == sf["period"]]
        shots = [r for r in evs if r["type"] in K.SHOT_TYPES]
        comp = [r for r in evs if K.is_completed(r)]
        crosses = [r for r in evs if r["type"] in K.CROSS_TYPES
                   and not r.get("cross_corner")]
        halfL = start_row["halfL"]
        arrivals = [(r["elx"], r["eay"], r) for r in comp] + \
                   [(s["lx"], s["ay"], s) for s in shots]
        central = [(lx, ay, r) for lx, ay, r in arrivals
                   if ay > halfL / 3 and abs(lx) <= 20.16]
        left = [(lx, ay, r) for lx, ay, r in arrivals if lx > 9.16]
        right_wide_again = [(lx, ay, r) for lx, ay, r in arrivals
                            if lx < -20.16]
        first_central_sec = None
        if central:
            first = min(central, key=lambda t: t[2]["tick"])[2]
            fi = first.get("_recv_i", first["frame_idx"])
            first_central_sec = round(
                (self.frames[fi]["displayTick"] - sf["displayTick"]) / 4, 2)
        return dict(
            shot_n=len(shots),
            xg=round(max(0.0, ef[self.nojima]["xg"] - sf[self.nojima]["xg"]), 3),
            loss=loss,
            completed_passes=len(comp),
            crosses=len(crosses),
            reached_final_central_hs=bool(central),
            reached_left=bool(left),
            reached_right_wide_again=bool(right_wide_again),
            max_ay=round(max([ay for _, ay, _ in arrivals], default=start_row["eay"]), 2),
            first_central_sec=first_central_sec,
            receivers=[r["receiver"] or "未同定" for r in comp[:5]],
        )


def outcome_summary(pairs, label):
    """pairs: [(row, outcome_dict), ...]"""
    n = len(pairs)
    if not n:
        return dict(label=label, n=0)
    os_ = [o for _, o in pairs]
    return dict(
        label=label, n=n,
        shot_n=sum(o["shot_n"] for o in os_),
        shot_pct=pct(sum(o["shot_n"] > 0 for o in os_), n),
        xg_sum=round(sum(o["xg"] for o in os_), 3),
        xg_per=round(sum(o["xg"] for o in os_) / n, 4),
        loss_pct=pct(sum(o["loss"] for o in os_), n),
        final_central_hs_pct=pct(
            sum(o["reached_final_central_hs"] for o in os_), n),
        left_pct=pct(sum(o["reached_left"] for o in os_), n),
        right_wide_again_pct=pct(
            sum(o["reached_right_wide_again"] for o in os_), n),
        completed_passes_median=med([o["completed_passes"] for o in os_]),
        first_central_sec_median=med(
            [o["first_central_sec"] for o in os_]),
        max_ay_median_m=med([o["max_ay"] for o in os_]),
    )


def reception_block(rs, label):
    n = len(rs)
    if not n:
        return dict(label=label, n=0)
    nxt = collections.Counter(r["next_action"] for r in rs)
    holds = [r.get("move_sec") for r in rs
             if not r["next_action"].startswith(("喪失", "保持継続"))]
    return dict(
        label=label, n=n,
        senders=dict(collections.Counter(
            r["player"] or "未同定" for r in rs).most_common(6)),
        end_third=dict(collections.Counter(
            third_of(r["eay"], r["halfL"]) for r in rs)),
        end_lane=dict(collections.Counter(lane_side(r["elx"]) for r in rs)),
        nearest_opp_median_m=med([r["nearest_opp_m"] for r in rs]),
        open_ge5_pct=pct(sum((r["nearest_opp_m"] or 0) >= 5 for r in rs), n),
        close_le3_pct=pct(sum((r["nearest_opp_m"] or 99) <= 3 for r in rs), n),
        nearest_mate_excl_sender_median_m=med(
            [r["nearest_mate_excl_sender_m"] for r in rs]),
        next_action=dict(nxt.most_common()),
        next_back_pct=pct(nxt.get("後ろ向きパス", 0), n),
        next_lateral_pct=pct(nxt.get("横向きパス", 0), n),
        next_forward_pct=pct(nxt.get("前向きパス", 0), n),
        next_cross_pct=pct(nxt.get("クロス", 0), n),
        next_back_or_loss_pct=pct(
            sum(v for k, v in nxt.items()
                if k.startswith(("後ろ向き", "喪失"))), n),
        hold_sec_median=med(holds), hold_sec_q25=q(holds, .25),
        hold_sec_q75=q(holds, .75), hold_n=len(holds),
        move_ay_max_gain_median_m=med(
            [r.get("move_ay_max_gain") for r in rs]),
        move_lx_end_change_median_m=med(
            [r.get("move_lx_end_change") for r in rs]),
        passed_nearest_opp_pct=pct(
            sum(bool(r.get("passed_nearest_opp")) for r in rs), n),
        shot15_pct=pct(sum(r["shot15"] for r in rs), n),
        xg15_per=round(sum(r["xg15"] for r in rs) / n, 4),
        loss15_pct=pct(sum(r["loss15"] for r in rs), n),
    )


def main():
    matches = B.collect_matches()
    id2name = {}
    ordered = sorted(matches, key=lambda m: m["date"] != "2029-10-24")
    all_rows, match_stats = [], []
    minutes_frames = collections.Counter()
    for m in ordered:
        rows, stat, mf, nojima, goals, frames = K.extract_match(m, id2name)
        minutes_frames.update(mf)
        for r in rows:
            r["player"] = id2name.get(r["pid"], "")
            r["receiver"] = id2name.get(r["rid"], "")
        enrich_match(rows, frames, nojima, m["opponent"])
        ctx = MatchCtx(rows, frames, nojima)
        for r in rows:
            if K.is_completed(r):
                for w in (10, 15, 30):
                    r[f"_out{w}"] = ctx.outcome(r, w)
                # 受領フレーム全位置は対象ワイド受領だけ保持（メモリ対策）
                if not (r["receiver"].endswith(("Tomoe", "Viklund", "Hamada"))
                        and abs(r["elx"]) > 20.16):
                    r.pop("_recv_pos_all", None)
                r.pop("kick_pos", None)
        del ctx, frames
        all_rows += rows
        match_stats.append(dict(date=m["date"], opponent=m["opponent"],
                                nojima=nojima, beleza=m["date"] in BELEZA_DATES))
        print(m["date"], m["opponent"], "events", len(rows), flush=True)
    name2pid = {}
    for pid, name in id2name.items():
        name2pid.setdefault(name.split()[-1], pid)
    minutes = {id2name.get(pid, str(pid)): round(fr / 240, 1)
               for pid, fr in minutes_frames.items() if pid in id2name}

    completed = [r for r in all_rows if K.is_completed(r)]
    crosses_open = [r for r in all_rows if r["type"] in K.CROSS_TYPES
                    and not r.get("cross_corner")]

    def sender(name, pool=completed):
        return [r for r in pool if r["player"].endswith(name)]

    def receiver(name, pool=completed):
        return [r for r in pool if r["receiver"].endswith(name)]

    def outcomes(rs, window=15):
        return [(r, r[f"_out{window}"]) for r in rs]

    # ---- 母集団: ワイド受領 ----
    tom_rw = [r for r in receiver("Tomoe") if r["elx"] < -20.16]
    tom_all = receiver("Tomoe")
    tom_not_rw = [r for r in tom_all if r["elx"] >= -20.16]
    vik_lw = [r for r in receiver("Viklund") if r["elx"] > 20.16]
    ham_rw = [r for r in receiver("Hamada") if r["elx"] < -20.16]
    ham_lw = [r for r in receiver("Hamada") if r["elx"] > 20.16]

    # 内側候補・SB支援位置を受領フレームで付与
    def attach(rs, inner_name, sb_name):
        ipid, spid = name2pid.get(inner_name), name2pid.get(sb_name)
        for r in rs:
            r["_inner"] = candidate_at_reception(r, ipid)
            pos = (r.get("_recv_pos_all") or {}).get(spid)
            base = r.get("recv_pos")
            r["_sb"] = None if not pos or not base else dict(
                dist=round(math.hypot(pos[0] - base[0], pos[1] - base[1]), 2),
                fwd=round(pos[1] - base[1], 2), lx=round(pos[0], 2),
                ay=round(pos[1], 2))
    attach(tom_rw, "Sasai", "Shimabukuro")
    attach(vik_lw, "Hazekawa", "Kitahara")
    attach(ham_rw, "Sasai", "Shimabukuro")

    def inner_split(rs, label):
        avail = [r for r in rs if r.get("_inner") and r["_inner"]["ok"]]
        notav = [r for r in rs if r.get("_inner") and not r["_inner"]["ok"]]
        off = [r for r in rs if not r.get("_inner")]
        return dict(
            label=label, n=len(rs),
            inner_on_pitch_n=len(avail) + len(notav),
            inner_available=reception_block(avail, label + " 内側が受けられる位置"),
            inner_not_available=reception_block(notav, label + " 内側が受けられない位置"),
            inner_off_n=len(off),
            inner_dist_median_m=med([r["_inner"]["dist"] for r in rs if r.get("_inner")]),
            inner_fwd_median_m=med([r["_inner"]["fwd"] for r in rs if r.get("_inner")]),
            inner_fwd_ge0_pct=pct(sum(r["_inner"]["fwd"] >= 0 for r in rs
                                      if r.get("_inner")),
                                  sum(1 for r in rs if r.get("_inner"))),
            inner_nearest_opp_median_m=med(
                [r["_inner"]["nearest_opp_m"] for r in rs if r.get("_inner")]),
            sb_dist_median_m=med([r["_sb"]["dist"] for r in rs if r.get("_sb")]),
            sb_fwd_median_m=med([r["_sb"]["fwd"] for r in rs if r.get("_sb")]),
            sb_ahead_pct=pct(sum(r["_sb"]["fwd"] >= 0 for r in rs if r.get("_sb")),
                             sum(1 for r in rs if r.get("_sb"))),
            sb_behind_within15_pct=pct(
                sum(-15 <= r["_sb"]["fwd"] < 0 for r in rs if r.get("_sb")),
                sum(1 for r in rs if r.get("_sb"))),
        )

    # ---- 戻しと、戻した後の展開 ----
    def return_rows(rs):
        """次行動が後ろ向き／横向きの完了パスである受領と、その戻しパス行。"""
        out = []
        for r in rs:
            ne = r.get("next_event")
            if r["next_action"] in ("後ろ向きパス", "横向きパス") and ne \
                    and K.is_completed(ne):
                # next_event は同一行オブジェクト（完了パス行そのもの）
                out.append((r, ne))
        return out

    def return_block(rs, label):
        pairs = return_rows(rs)
        back = [(r, ne) for r, ne in pairs if r["next_action"] == "後ろ向きパス"]
        lat = [(r, ne) for r, ne in pairs if r["next_action"] == "横向きパス"]
        def sub(ps, lab):
            return dict(
                label=lab, n=len(ps),
                return_receivers=dict(collections.Counter(
                    (ne["receiver"] or "未同定") for _, ne in ps).most_common()),
                return_gain_median_m=med([K.gain(ne) for _, ne in ps]),
                return_end_lane=dict(collections.Counter(
                    lane_side(ne["elx"]) for _, ne in ps)),
                return_end_third=dict(collections.Counter(
                    third_of(ne["eay"], ne["halfL"]) for _, ne in ps)),
                receiver_next_action=dict(collections.Counter(
                    ne["next_action"] for _, ne in ps).most_common()),
                after10=outcome_summary(
                    [(ne, ne["_out10"]) for _, ne in ps],
                    lab + " 戻し完了後10秒"),
                after15=outcome_summary(
                    [(ne, ne["_out15"]) for _, ne in ps],
                    lab + " 戻し完了後15秒"),
                after30=outcome_summary(
                    [(ne, ne["_out30"]) for _, ne in ps],
                    lab + " 戻し完了後30秒"),
            )
        by_receiver = {}
        for name in ("Sasai", "Shimabukuro", "Barreiros", "Hazekawa",
                     "Kitahara", "Sokołowska", "Tsutsui"):
            ps = [(r, ne) for r, ne in pairs if ne["receiver"].endswith(name)]
            if ps:
                by_receiver[name] = sub(ps, f"{label} 戻し先{name}")
        other = [(r, ne) for r, ne in pairs
                 if not any(ne["receiver"].endswith(x) for x in by_receiver)]
        if other:
            by_receiver["その他"] = sub(other, label + " 戻し先その他")
        return dict(label=label, reception_n=len(rs),
                    return_completed_n=len(pairs),
                    all_return=sub(pairs, label + " 戻し全体"),
                    back=sub(back, label + " 後ろ向き"),
                    lateral=sub(lat, label + " 横向き"),
                    by_receiver=by_receiver)

    # 次行動カテゴリ別の受領後展開（15秒／30秒）
    def next_action_outcomes(rs, label):
        out = {}
        for act in ("クロス", "前向きパス", "横向きパス", "後ろ向きパス",
                    "シュート"):
            sub = [r for r in rs if r["next_action"] == act]
            if sub:
                out[act] = dict(
                    reception=reception_block(sub, f"{label} 次={act}"),
                    after_reception15=outcome_summary(outcomes(sub, 15),
                                                      f"{label} 次={act} 受領後15秒"),
                    after_reception30=outcome_summary(outcomes(sub, 30),
                                                      f"{label} 次={act} 受領後30秒"))
        rest = [r for r in rs if r["next_action"].startswith(("喪失", "保持継続"))]
        if rest:
            out["次行動なし"] = dict(
                reception=reception_block(rest, label + " 次行動なし"),
                after_reception15=outcome_summary(outcomes(rest, 15),
                                                  label + " 次行動なし 受領後15秒"))
        return out

    # ---- 層別 ----
    def strata(rs, label):
        def blk(sub, lab):
            return dict(reception=reception_block(sub, lab),
                        after15=outcome_summary(outcomes(sub, 15), lab + " 受領後15秒"))
        return dict(
            by_third={t: blk([r for r in rs if third_of(r["eay"], r["halfL"]) == t],
                             f"{label} {t}受領")
                      for t in ("ファイナルサード", "ミドルサード", "自陣サード")},
            by_open=dict(
                open_ge5=blk([r for r in rs if (r["nearest_opp_m"] or 0) >= 5],
                             label + " オープン(最寄り相手5m以上)"),
                mid_3to5=blk([r for r in rs if 3 < (r["nearest_opp_m"] or 0) < 5],
                             label + " 最寄り相手3〜5m"),
                close_le3=blk([r for r in rs if (r["nearest_opp_m"] or 99) <= 3],
                              label + " 最寄り相手3m以内")),
            by_sender=dict(
                shimabukuro=blk([r for r in rs if r["player"].endswith("Shimabukuro")],
                                label + " Shimabukuroから"),
                others=blk([r for r in rs if not r["player"].endswith("Shimabukuro")],
                           label + " 他者から")),
            by_score=dict(
                leading=blk([r for r in rs if r["_score_diff"] > 0], label + " リード時"),
                drawing=blk([r for r in rs if r["_score_diff"] == 0], label + " 同点時"),
                trailing=blk([r for r in rs if r["_score_diff"] < 0], label + " ビハインド時")),
            by_period=dict(
                first=blk([r for r in rs if r["period"] == 1], label + " 前半"),
                second=blk([r for r in rs if r["period"] == 2], label + " 後半")),
        )

    # ---- SB加速器: Shimabukuro vs Kitahara ----
    def sb_block(name, wide_sign):
        sent = sender(name)
        prog = [r for r in sent if K.is_prog(r)]
        recv = receiver(name)
        wide_cross = [c for c in crosses_open if c["player"].endswith(name)
                      and (c["lx"] < -20.16 if wide_sign < 0 else c["lx"] > 20.16)]
        return dict(
            label=name, completed_n=len(sent),
            receivers=dict(collections.Counter(
                r["receiver"] or "未同定" for r in sent).most_common(8)),
            progressive_n=len(prog), progressive_pct=pct(len(prog), len(sent)),
            progressive_receivers=dict(collections.Counter(
                r["receiver"] or "未同定" for r in prog).most_common(6)),
            gain_median_m=med([K.gain(r) for r in sent]),
            gain_ge10_pct=pct(sum(K.gain(r) >= 10 for r in sent), len(sent)),
            back_pass_pct=pct(sum(K.gain(r) < -2 for r in sent), len(sent)),
            start_third=dict(collections.Counter(
                third_of(r["ay"], r["halfL"]) for r in sent)),
            start_lane=dict(collections.Counter(lane_side(r["lx"]) for r in sent)),
            end_third=dict(collections.Counter(
                third_of(r["eay"], r["halfL"]) for r in sent)),
            reception_carry=reception_block(recv, name + " 全受領"),
            wide_cross=K.cross_summary(wide_cross, name + " ワイドからのクロス"),
            after_pass15=outcome_summary(outcomes(sent, 15),
                                         name + " 完了パス受領後15秒"),
            progressive_after15=outcome_summary(outcomes(prog, 15),
                                                name + " プログレッシブ後15秒"),
        )

    def pair_block(sender_name, receiver_name):
        rs = [r for r in sender(sender_name)
              if r["receiver"].endswith(receiver_name)]
        return dict(
            label=f"{sender_name}→{receiver_name}", n=len(rs),
            progressive_n=sum(K.is_prog(r) for r in rs),
            progressive_pct=pct(sum(K.is_prog(r) for r in rs), len(rs)),
            gain_median_m=med([K.gain(r) for r in rs]),
            dist_median_m=med([math.hypot(r["elx"] - r["lx"],
                                          r["eay"] - r["ay"]) for r in rs]),
            end_lane=dict(collections.Counter(lane_side(r["elx"]) for r in rs)),
            end_third=dict(collections.Counter(
                third_of(r["eay"], r["halfL"]) for r in rs)),
            reception=reception_block(rs, f"{sender_name}→{receiver_name} 受領"),
            after15=outcome_summary(outcomes(rs, 15),
                                    f"{sender_name}→{receiver_name} 受領後15秒"),
            after30=outcome_summary(outcomes(rs, 30),
                                    f"{sender_name}→{receiver_name} 受領後30秒"),
        )

    # 漏斗: SB完了パス→W受領→次行動→戻し後
    def funnel(sb, w, wide_pred, inner):
        sent = sender(sb)
        to_w = [r for r in sent if r["receiver"].endswith(w)]
        wide = [r for r in to_w if wide_pred(r["elx"])]
        return dict(
            sb_completed_n=len(sent), sb_to_w_n=len(to_w),
            sb_to_w_pct=pct(len(to_w), len(sent)),
            w_wide_reception_n=len(wide),
            w_wide_next_action=dict(collections.Counter(
                r["next_action"] for r in wide).most_common()),
            sb_to_inner_n=sum(1 for r in sent if r["receiver"].endswith(inner)),
            w_to_inner_n=sum(1 for r in sender(w)
                             if r["receiver"].endswith(inner)),
            inner_to_w_n=sum(1 for r in sender(inner)
                             if r["receiver"].endswith(w)),
        )

    # ベレーザ除外感度（主要指標のみ再計算）
    def sensitivity(rs_all, label):
        def key(rs):
            rb = reception_block(rs, label)
            ret = return_block(rs, label)
            return dict(n=len(rs), hold_sec_median=rb.get("hold_sec_median"),
                        next_back_pct=rb.get("next_back_pct"),
                        next_cross_pct=rb.get("next_cross_pct"),
                        next_forward_pct=rb.get("next_forward_pct"),
                        shot15_pct=rb.get("shot15_pct"),
                        xg15_per=rb.get("xg15_per"),
                        return_n=ret["return_completed_n"],
                        after_return15=ret["all_return"]["after15"],
                        after_return30=ret["all_return"]["after30"])
        return dict(all9=key(rs_all),
                    excluding_beleza7=key([r for r in rs_all if not r["beleza"]]),
                    beleza_only2=key([r for r in rs_all if r["beleza"]]))

    # クロス（Tomoe右ワイド／Shimabukuro右ワイド／対照）
    def cross_block(name, pred, label):
        cs = [c for c in crosses_open if c["player"].endswith(name) and pred(c["lx"])]
        return K.cross_summary(cs, label)

    attr_path = pathlib.Path.home() / "workspace/user/files/player_attributes_fp_0_t3wh.csv"
    attributes = {}
    if attr_path.exists():
        with attr_path.open(encoding="utf-8-sig") as fh:
            for row in csv.DictReader(fh):
                attributes[row["選手名"]] = {k: row[k] for k in
                    ("年齢", "ポジション", "利き足", "加速力", "スピード", "クロス",
                     "ドリブル", "テクニック", "ファーストタッチ", "パス",
                     "決定力", "オフザボール", "運動量", "スタミナ", "強靭さ",
                     "視野", "判断力", "予測力") if k in row}

    out = dict(
        scope=dict(matches=len(match_stats), match_stats=match_stats,
                   beleza_dates=sorted(BELEZA_DATES),
                   nojima_completed_passes=len(completed),
                   nojima_open_crosses=len(crosses_open), minutes=minutes),
        funnel=dict(
            right=funnel("Shimabukuro", "Tomoe", lambda lx: lx < -20.16, "Sasai"),
            left=funnel("Kitahara", "Viklund", lambda lx: lx > 20.16, "Hazekawa")),
        wide_reception=dict(
            tomoe_right_wide=reception_block(tom_rw, "Tomoe右ワイド受領"),
            tomoe_all=reception_block(tom_all, "Tomoe全受領"),
            tomoe_not_right_wide=reception_block(tom_not_rw, "Tomoe右ワイド以外受領"),
            viklund_left_wide=reception_block(vik_lw, "Viklund左ワイド受領"),
            hamada_right_wide=reception_block(ham_rw, "Hamada右ワイド受領"),
            hamada_left_wide=reception_block(ham_lw, "Hamada左ワイド受領")),
        inner_and_sb_support=dict(
            tomoe_right_wide=inner_split(tom_rw, "Tomoe右ワイド受領（内側=Sasai）"),
            viklund_left_wide=inner_split(vik_lw, "Viklund左ワイド受領（内側=Hazekawa）"),
            hamada_right_wide=inner_split(ham_rw, "Hamada右ワイド受領（内側=Sasai）")),
        tomoe_strata=strata(tom_rw, "Tomoe右ワイド受領"),
        next_action_outcomes=dict(
            tomoe_right_wide=next_action_outcomes(tom_rw, "Tomoe右ワイド受領"),
            viklund_left_wide=next_action_outcomes(vik_lw, "Viklund左ワイド受領"),
            hamada_right_wide=next_action_outcomes(ham_rw, "Hamada右ワイド受領")),
        returns=dict(
            tomoe_right_wide=return_block(tom_rw, "Tomoe右ワイド受領"),
            viklund_left_wide=return_block(vik_lw, "Viklund左ワイド受領"),
            hamada_right_wide=return_block(ham_rw, "Hamada右ワイド受領")),
        sb=dict(shimabukuro=sb_block("Shimabukuro", -1),
                kitahara=sb_block("Kitahara", +1)),
        pairs=dict(
            shimabukuro_tomoe=pair_block("Shimabukuro", "Tomoe"),
            shimabukuro_sasai=pair_block("Shimabukuro", "Sasai"),
            tomoe_sasai=pair_block("Tomoe", "Sasai"),
            tomoe_shimabukuro=pair_block("Tomoe", "Shimabukuro"),
            sasai_tomoe=pair_block("Sasai", "Tomoe"),
            kitahara_viklund=pair_block("Kitahara", "Viklund"),
            kitahara_hazekawa=pair_block("Kitahara", "Hazekawa")),
        crosses=dict(
            tomoe_right_wide=cross_block("Tomoe", lambda lx: lx < -20.16,
                                         "Tomoe右ワイドからのクロス"),
            shimabukuro_right_wide=cross_block(
                "Shimabukuro", lambda lx: lx < -20.16,
                "Shimabukuro右ワイドからのクロス"),
            viklund_left_wide=cross_block("Viklund", lambda lx: lx > 20.16,
                                          "Viklund左ワイドからのクロス"),
            kitahara_left_wide=cross_block("Kitahara", lambda lx: lx > 20.16,
                                           "Kitahara左ワイドからのクロス"),
            hamada_right_wide=cross_block("Hamada", lambda lx: lx < -20.16,
                                          "Hamada右ワイドからのクロス")),
        sensitivity=dict(
            tomoe_right_wide=sensitivity(tom_rw, "Tomoe右ワイド受領"),
            viklund_left_wide=sensitivity(vik_lw, "Viklund左ワイド受領")),
        attributes_nojima_only=attributes,
    )
    (BASE / "winger-brake-sb-acceleration-analysis.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1, default=str),
        encoding="utf-8")
    # 要約だけ標準出力へ
    print(json.dumps(dict(
        scope=out["scope"], funnel=out["funnel"],
        tomoe_rw=out["wide_reception"]["tomoe_right_wide"],
        viklund_lw=out["wide_reception"]["viklund_left_wide"],
        hamada_rw=out["wide_reception"]["hamada_right_wide"],
        inner_tomoe={k: v for k, v in
                     out["inner_and_sb_support"]["tomoe_right_wide"].items()
                     if not isinstance(v, dict)},
        tomoe_returns=out["returns"]["tomoe_right_wide"]["all_return"],
        viklund_returns=out["returns"]["viklund_left_wide"]["all_return"],
        sb_shim={k: v for k, v in out["sb"]["shimabukuro"].items()
                 if not isinstance(v, dict)},
        sb_kit={k: v for k, v in out["sb"]["kitahara"].items()
                if not isinstance(v, dict)},
    ), ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""T-04 新主指標の集計（2026-12-12、ユーザー見解による主指標の置き換え）。

ユーザーの見解（2026-12-12）:
「ブロックのときは、カウンターのターゲットがいるというよりも、前線に
残してる選手が、相手全員に押し込まれすぎないようにけん制している、
という状態が好ましい。その結果上手くいくカウンターがあったらラッキー
だし、全く上手くいかなかったら問題だけども。とはいえ、カウンターより
も、セカンドボールを拾えているかの視点の方が大切だと思う」

主指標は次の3点に置き換える（旧主指標=ライン際アタッカーへの到達率は
副次へ降格し、本スクリプトでは扱わない。材料は t04-line-counter 側）:
  (1) けん制: 前線に残した選手がいる局面で、相手が全員押し込んでこないか。
      相手保持が自軍ディフェンシブサードへ進入した局面について、最深
      フレームで測る。守備側の最前線の選手（自ゴールから最も遠い
      フィールド選手）と相手の最終ライン（相手フィールド選手で自ゴール
      に2番目に近い選手。ライン際指標と同じ物差し）の関係で帯を分ける:
        帯A ライン際: 最前線の選手が相手ラインの5m以内（裏を含む）
        帯B 残しあり: 相手ハーフ側にいるがラインから5m超
        帯C 残しなし: 全員が自陣ハーフ側
      帯ごとに、相手の押し込み度合い（相手フィールド選手のうち守備側
      ディフェンシブサードにいる人数／相手ハーフより前にいる人数、
      相手ラインの高さ＝相手ラインと自ゴールとの距離、全員押し込み
      ＝相手フィールド選手全員が自陣ミドルサードより前にいる局面の割合）
      を比べる。鏡像（相手のブロック）も同じ物差し。
  (2) セカンドボール回収: 同じ局面群の中で、守備側のクリア（種別24、
      自軍ディフェンシブサード発）について、着地基準の回収（蹴った後の
      最初のボールイベントのチーム。FORMAT第9節2の主指標）と、その後の
      確保（回収した保持が5秒以上続くか、10秒以内に完了パスへつながる）
      を数える。あわせて局面内の空中戦（種別28/29、ディフェンシブ
      サード内）の勝敗も同じ分母の参考として出す。鏡像つき。
  (3) カウンター（副次）: 局面が守備側の奪回で終わった場合に、その後の
      保持で10秒以内にファイナルサード到達または15秒以内にシュートが
      あった割合。全く成立していない場合だけ問題として検出する。

分母: 相手のオープンプレー保持（保持表示の局面）が自軍ディフェンシブ
サードへ進入した局面。局面内に相手のCK（flags 64）／FK（flags 16）
イベントがある局面はセットプレー由来として除く。最深フレームはボール
がピッチ内にあるフレームの中で最も深い位置（ゴール裏で静止した
フレームを拾わない。2026-12-12の深さ再確認と同じ注意）。
座標は攻撃側視点（攻撃方向を+、守備側ゴールが+halfL）に統一し、
ノジマ守備と鏡像（相手守備）を同じ物差しで出す。
xGはシュート単位帰属（段差とシュートの時刻順1対1）のみ。
T-04はシーズン半分が終わるまで保留（判定しない）であり、本集計は
主指標の最初の数字と定点観測の基準値である。
出力: t04-main-indicators-2026-12-12.json / .md（本文は別途）。
記録と検証のみ。戦術設定変更の決定は含まない。
"""
import collections
import importlib.util
import json
import math
import pathlib
import statistics as st
import sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
import build_cross_ledger as B  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "recv", str(BASE / "t04-receive-turn-2026-12-12.py"))
RECV = importlib.util.module_from_spec(spec)
spec.loader.exec_module(RECV)
Match = RECV.Match

PASS_TYPES = (7, 8, 10, 11)
CROSS_TYPES = (12, 13, 15, 16)
SHOT_TYPES = (1, 2, 3, 4, 5)
BALL_TYPES = PASS_TYPES + CROSS_TYPES + SHOT_TYPES + (24,)
AERIAL = (28, 29)
FK_BIT, CORNER_BIT = 16, 64


def pct(k, n):
    return round(100 * k / n, 1) if n else None


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), 2) if xs else None


def outfield(M, frame_i, team, dirn):
    """(pid, y') のリスト。y' は攻撃側視点（攻撃方向+）。"""
    f = M.frames[frame_i]
    out = []
    for p in f["players"]:
        if not p[4] or p[2] != team or p[0] in (0, 18):
            continue
        lx, ay = M.conv(f["period"], p[3], p[5])
        out.append((p[1], dirn * ay))
    return out


def assign_shot_xg(M):
    """シュート単位帰属（段差とシュートの時刻順対応）。対応できない試合は None。"""
    xg = {}
    for team in ("home", "away"):
        steps = []
        for i in range(1, len(M.frames)):
            d = M.frames[i][team]["xg"] - M.frames[i - 1][team]["xg"]
            if abs(d) > 1e-9:
                steps.append((i, d))
        shots = sorted((e for e in M.events if e["team"] == team and e["type"] in SHOT_TYPES),
                       key=lambda e: e["frame"])
        if len(steps) != len(shots):
            return None
        for e, (i, v) in zip(shots, steps):
            xg[id(e)] = round(v, 4)
    return xg


def measure(M, atk, dfn, xgmap):
    """攻撃側 atk の保持が守備側 dfn のディフェンシブサードへ進入した局面を測る。"""
    dirn = 1 if atk == M.noj else -1
    halfL = M.halfL
    halfW = M.frames[-1].get("halfW") or 34.0
    rows = []
    scope = collections.Counter()
    for si, (a, b, team) in enumerate(M.segs):
        if team != atk:
            continue
        seg_evs = [e for e in M.events if a <= e["frame"] <= b and e["team"] == atk]
        if any(e["flags"] & (FK_BIT | CORNER_BIT) for e in seg_evs):
            scope["excluded_setpiece"] += 1
            continue
        # ピッチ内のフレームだけで最深位置を見る
        deep_i, deep_y = None, None
        for j in range(a, b + 1):
            f = M.frames[j]
            lx, ay = M.conv(f["period"], f["ballX"] / 100, f["ballY"] / 100)
            y = dirn * ay
            if abs(y) <= halfL + 1 and abs(dirn * lx) <= halfW + 1:
                if deep_y is None or y > deep_y:
                    deep_i, deep_y = j, y
        if deep_y is None or deep_y <= halfL / 3:
            scope["not_entered"] += 1
            continue
        scope["phases"] += 1
        # --- (1) けん制（最深フレーム） ---
        defs = outfield(M, deep_i, dfn, dirn)
        atks = outfield(M, deep_i, atk, dirn)
        if len(defs) < 5 or len(atks) < 5:
            scope["no_positions"] += 1
            continue
        front_d = min(y for _, y in defs)          # 守備側の最前線（自ゴールから最も遠い）
        a_sorted = sorted(y for _, y in atks)
        line_a = a_sorted[1]                        # 相手ライン（自ゴールに2番目に近い）
        gap = front_d - line_a                      # 小さいほど最前線がラインに近い/裏
        if gap <= 5:
            band = "A ライン際"
        elif front_d < 0:
            band = "B 残しあり"
        else:
            band = "C 残しなし"
        n_a_def3 = sum(y > halfL / 3 for _, y in atks)
        n_a_dhalf = sum(y > 0 for _, y in atks)
        all_in = bool(a_sorted[0] > -halfL / 3)     # 相手全員が自陣ミドルサードより前
        line_height_from_goal = round(halfL - line_a, 1)  # 小さいほどラインが高い（押し込んでいる）
        # --- (2) セカンドボール ---
        # クリアは保持表示を守備側へ切り替えるため、局面の区間内にあるもの
        # だけでなく、直後の守備側局面の最初のボールイベントであるもの
        # （その局面を終わらせたクリア）も同じ局面のクリアとして数える。
        clear_frames = set()
        for e in M.events:
            if e["team"] == dfn and e["type"] == 24 and a <= e["frame"] <= b:
                clear_frames.add(e["frame"])
        nxt_seg0 = M.segs[si + 1] if si + 1 < len(M.segs) else None
        if nxt_seg0 and nxt_seg0[2] == dfn:
            first_dfn_ball = next(
                (x for x in M.events
                 if x["team"] == dfn and x["type"] in BALL_TYPES
                 and nxt_seg0[0] <= x["frame"] <= nxt_seg0[1]), None)
            if first_dfn_ball is not None and first_dfn_ball["type"] == 24 \
                    and M.frames[first_dfn_ball["frame"]]["displayTick"] - M.frames[nxt_seg0[0]]["displayTick"] <= 40:
                clear_frames.add(first_dfn_ball["frame"])
        clears = []
        for e in M.events:
            if e["team"] != dfn or e["type"] != 24 or e["frame"] not in clear_frames:
                continue
            if dirn * e["ay"] <= halfL / 3:
                continue
            nxt = next((x for x in M.events
                        if x["frame"] > e["frame"] and x["type"] in BALL_TYPES
                        and M.frames[x["frame"]]["period"] == M.frames[e["frame"]]["period"]
                        and M.frames[x["frame"]]["displayTick"] - M.frames[e["frame"]]["displayTick"] <= 60),
                       None)
            recovered = bool(nxt and nxt["team"] == dfn)
            secured = False
            if recovered:
                segi = M.frame_seg[nxt["frame"]]
                s0, s1, steam = M.segs[segi]
                dur = (M.frames[s1]["displayTick"] - M.frames[s0]["displayTick"]) / 4
                has_pass = any(x["team"] == dfn and x["type"] == 7
                               and s0 <= x["frame"] <= s1
                               and M.frames[x["frame"]]["displayTick"] - M.frames[nxt["frame"]]["displayTick"] <= 40
                               for x in M.events)
                secured = bool(steam == dfn and (dur >= 5 or has_pass))
            clears.append(dict(recovered=recovered, secured=secured))
        aerials = [e for e in M.events
                   if a <= e["frame"] <= b and e["type"] in AERIAL and dirn * e["ay"] > halfL / 3]
        aer_d_win = sum(1 for e in aerials
                        if (e["type"] == 28 and e["team"] == dfn)
                        or (e["type"] == 29 and e["team"] == atk))
        # --- (3) カウンター（副次） ---
        nxt_seg = M.segs[si + 1] if si + 1 < len(M.segs) else None
        regained = bool(nxt_seg and nxt_seg[2] == dfn
                        and M.frames[nxt_seg[0]]["period"] == M.frames[a]["period"])
        counter = False
        counter_shot = False
        if regained:
            s0, s1, _ = nxt_seg
            start_dt = M.frames[s0]["displayTick"]
            for j in range(s0, s1 + 1):
                if M.frames[j]["displayTick"] - start_dt <= 40 and dirn * M.ball_ay(j) < -halfL / 3:
                    counter = True
                    break
            for e in M.events:
                if e["team"] == dfn and e["type"] in SHOT_TYPES and s0 <= e["frame"] <= s1 \
                        and M.frames[e["frame"]]["displayTick"] - start_dt <= 60:
                    counter = True
                    counter_shot = True
                    break
        shots = [e for e in seg_evs if e["type"] in SHOT_TYPES]
        rows.append(dict(
            date=M.date, opponent=M.opponent,
            minute=round(M.frames[a]["displayTick"] / 240, 1),
            deep_y=round(deep_y, 1),
            band=band, front_gap_m=round(gap, 1),
            front_y=round(front_d, 1), line_height_from_goal_m=line_height_from_goal,
            atk_in_def3=n_a_def3, atk_in_dhalf=n_a_dhalf, atk_all_in=all_in,
            clears=clears, aerial_n=len(aerials), aerial_d_win=aer_d_win,
            regained=regained, counter=counter, counter_shot=counter_shot,
            atk_shots=len(shots),
            atk_xg=(round(sum(xgmap.get(id(e), 0) for e in shots), 4) if xgmap else None)))
    return rows, scope


def agg_phases(rows):
    n = len(rows)
    if not n:
        return dict(n=0)
    return dict(
        n=n,
        atk_in_def3_median=med([r["atk_in_def3"] for r in rows]),
        atk_in_dhalf_median=med([r["atk_in_dhalf"] for r in rows]),
        line_height_from_goal_m_median=med([r["line_height_from_goal_m"] for r in rows]),
        atk_all_in_pct=pct(sum(r["atk_all_in"] for r in rows), n),
        deep_y_median=med([r["deep_y"] for r in rows]),
        front_gap_m_median=med([r["front_gap_m"] for r in rows]))


def agg_clears(rows):
    cl = [c for r in rows for c in r["clears"]]
    n = len(cl)
    rec = sum(c["recovered"] for c in cl)
    return dict(
        clear_n=n,
        recovered_n=rec, recovered_pct=pct(rec, n),
        secured_n=sum(c["secured"] for c in cl),
        secured_of_recovered_pct=pct(sum(c["secured"] for c in cl), rec),
        secured_of_all_pct=pct(sum(c["secured"] for c in cl), n),
        aerial_n=sum(r["aerial_n"] for r in rows),
        aerial_d_win_pct=pct(sum(r["aerial_d_win"] for r in rows), sum(r["aerial_n"] for r in rows)))


def agg_counter(rows):
    reg = [r for r in rows if r["regained"]]
    return dict(
        regained_n=len(reg), regained_pct=pct(len(reg), len(rows)),
        counter_pct=pct(sum(r["counter"] for r in reg), len(reg)),
        counter_shot_pct=pct(sum(r["counter_shot"] for r in reg), len(reg)),
        atk_shots=sum(r["atk_shots"] for r in rows),
        atk_xg=(round(sum(r["atk_xg"] for r in rows), 4)
                if rows and all(r["atk_xg"] is not None for r in rows) else None))


def by_band(rows):
    return {band: dict(phases=agg_phases([r for r in rows if r["band"] == band]),
                       clears=agg_clears([r for r in rows if r["band"] == band]),
                       counter=agg_counter([r for r in rows if r["band"] == band]))
            for band in ("A ライン際", "B 残しあり", "C 残しなし")}


def side_summary(rows):
    deep = [r for r in rows if r["deep_y"] > 33.5]
    return dict(phases=agg_phases(rows), by_band=by_band(rows),
                deep_only=dict(phases=agg_phases(deep), by_band=by_band(deep),
                               clears=agg_clears(deep), counter=agg_counter(deep)),
                clears=agg_clears(rows), counter=agg_counter(rows),
                per_match={d: dict(phases=agg_phases([r for r in rows if r["date"] == d]),
                                   clears=agg_clears([r for r in rows if r["date"] == d]),
                                   counter=agg_counter([r for r in rows if r["date"] == d]))
                           for d in sorted({r["date"] for r in rows})})


def main():
    result = {}
    for m in B.collect_matches():
        M = Match(m)
        xgmap = assign_shot_xg(M)
        nj, sc1 = measure(M, M.opp, M.noj, xgmap)   # ノジマが守備側
        op, sc2 = measure(M, M.noj, M.opp, xgmap)   # 鏡像: 相手が守備側
        result[m["date"]] = dict(opponent=m["opponent"], nojima_def=nj, opp_def=op,
                                 scope_nojima_def=dict(sc1), scope_opp_def=dict(sc2),
                                 xg_matched=xgmap is not None)
        print(m["date"], m["opponent"], "nojima_def", len(nj), "opp_def", len(op),
              "xg", xgmap is not None, flush=True)
    nj_all = [r for d in result.values() for r in d["nojima_def"]]
    op_all = [r for d in result.values() for r in d["opp_def"]]
    summary = dict(
        definitions=dict(
            denominator="攻撃側のオープンプレー保持が守備側ディフェンシブサードへ進入した局面（局面内に攻撃側CK/FKイベントがある局面はセットプレー由来として除外）。最深フレームはピッチ内フレームの最深位置",
            deterrence="最深フレームで、守備側の最前線の選手（自ゴールから最も遠いフィールド選手）と相手ライン（攻撃側フィールド選手で自ゴールに2番目に近い選手）の縦距離 gap で帯分け: A=gap<=5m（ライン際・裏を含む）／B=最前線が相手ハーフ側だが gap>5m／C=全員が自陣ハーフ側。押し込み度合い=攻撃側フィールド選手のうち守備側ディフェンシブサード内人数・相手ハーフより前の人数、相手ラインの高さ（相手ラインから守備側ゴールまでの距離。小さいほど高い）、全員押し込み=攻撃側フィールド選手の最小縦位置が自陣ミドルサードより前",
            second_ball="守備側のクリア（種別24、自軍ディフェンシブサード発。局面の区間内にあるものと、直後の守備側局面の最初のボールイベントとしてその局面を終わらせたものの合計）について、回収=蹴った後の最初のボールイベント（15秒以内）のチームが守備側、確保=回収した保持が5秒以上続くか10秒以内に完了パスへつながったもの。空中戦は局面内・ディフェンシブサード内の種別28/29で勝者をイベントのチーム（28）／相手（29）として守備側の勝ち割合",
            counter="局面が守備側の奪回で終わった場合、その保持で10秒以内にファイナルサード到達または15秒以内にシュート。副次指標で、全く成立しない場合だけ問題として検出する"),
        nojima_def=side_summary(nj_all),
        opp_def=side_summary(op_all),
        rows_nojima_def=nj_all, rows_opp_def=op_all,
        matches={d: dict(opponent=v["opponent"], scope_nojima_def=v["scope_nojima_def"],
                         scope_opp_def=v["scope_opp_def"], xg_matched=v["xg_matched"])
                 for d, v in result.items()})
    (BASE / "t04-main-indicators-2026-12-12.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(dict(nojima_def_phases=summary["nojima_def"]["phases"],
                          nojima_def_by_band={k: v["phases"] for k, v in summary["nojima_def"]["by_band"].items()},
                          nojima_def_clears=summary["nojima_def"]["clears"],
                          nojima_def_counter=summary["nojima_def"]["counter"],
                          opp_def_phases=summary["opp_def"]["phases"],
                          opp_def_by_band={k: v["phases"] for k, v in summary["opp_def"]["by_band"].items()},
                          opp_def_clears=summary["opp_def"]["clears"],
                          opp_def_counter=summary["opp_def"]["counter"]),
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

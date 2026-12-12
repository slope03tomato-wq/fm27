#!/usr/bin/env python3
"""T-04 新指標（2026-12-12、ユーザー提案）: ロングカウンター脅威の相対指標。

問い: ブロック守備でボールを奪ったとき、相手ディフェンスラインの近くに
いるアタッカーへ実際にパスを出せたか。出せたときカウンターになったか。
「候補がいないのは当然」という分母の作り直しであり、候補の有無という
絶対数ではなく、ラインとの距離という相対位置で比べる。

事前に固定する物差し（FORMAT.md 第9節への追加候補23項・未承認）:
- 相手ディフェンスライン L: 奪取フレームで、守備側フィールド選手
  （GK除く）の縦位置（攻撃側の攻撃方向を+）のうち、自ゴールに
  2番目に近い選手の位置。最も自ゴール寄りの1人だけが抜けている形を
  ラインと呼ばないための2番目採用。最大値（最も自ゴール寄り）も併記。
- ライン近接アタッカー: 奪取フレームで攻撃側フィールド選手のうち、
  gap = L - 縦位置 が -3m 以上（ラインの裏3mまで許す）で最小の選手。
  帯: 裏（gap<0）／0〜5m／5〜10m／10〜15m／15m超・なし。
- フリー: その選手への最寄り守備側選手までの距離3m以上（既存約束）。
- 母数: 保持表示の切り替わりで前の保持が相手、次の保持が自軍になった
  局面（F-05と同じ奪回）のうち、奪取フレームのボールが自陣ハーフ
  （攻撃側から見て縦位置<0）にあるもの。セットプレー明けは前の局面の
  最深到達で層別するだけで除外しない。
- 出せたか: 奪取後の自軍の最初の3つのボールイベント（シュート1-5／
  パス7・8・10・11／クロス12・13・15・16／種別24、スローイン起源を除く）
  のうち、そのアタッカーが受け手（完了パス・クロスの receiverId）か、
  未完了パスの軌跡終点が蹴ったフレームのアタッカー位置から5m以内。
- 下流: ライン突破=同じ局面内でボールの縦位置が奪取時点の L を超える、
  カウンター成立=奪取から10秒以内にファイナルサード到達または15秒
  以内にシュート、シュート=局面内の自軍シュート本数。
- 鏡像: 相手の奪回（相手の自陣ハーフ）でも同じ物差しを使う。

座標はノジマ基準（ay+ = ノジマ攻撃方向）。鏡像は攻撃側視点へ符号反転。
出力: t04-line-counter-2026-12-12.json / .md（本文は別途）。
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
THROW_BIT = 8
FREE_M = 3.0
ENDPOINT_M = 5.0


def pct(k, n):
    return round(100 * k / n, 1) if n else None


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), 2) if xs else None


def outfield_y(M, frame_i, team, dirn):
    """チームのフィールド選手の (pid, frame_slot, lx', ay') を攻撃側視点で。"""
    f = M.frames[frame_i]
    out = []
    for p in f["players"]:
        if not p[4] or p[2] != team or p[0] in (0, 18):
            continue
        lx, ay = M.conv(f["period"], p[3], p[5])
        out.append((p[1], p[0], dirn * lx, dirn * ay))
    return out


def nearest_def_m(M, frame_i, pid, def_team):
    f = M.frames[frame_i]
    me = None
    for p in f["players"]:
        if p[1] == pid and p[4]:
            me = M.conv(f["period"], p[3], p[5])
            break
    if me is None:
        return None
    ds = []
    for p in f["players"]:
        if not p[4] or p[2] != def_team or p[0] in (0, 18):
            continue
        lx, ay = M.conv(f["period"], p[3], p[5])
        ds.append(math.hypot(lx - me[0], ay - me[1]))
    return round(min(ds), 2) if ds else None


def band_of(gap):
    if gap is None:
        return "なし"
    if gap < 0:
        return "ラインの裏"
    if gap <= 5:
        return "0〜5m"
    if gap <= 10:
        return "5〜10m"
    if gap <= 15:
        return "10〜15m"
    return "15m超"


def measure_side(M, atk, dfn):
    """攻撃側 atk の奪回（自陣ハーフ）を同じ物差しで測る。"""
    dirn = 1 if atk == M.noj else -1
    halfL = M.halfL
    rows = []
    scope = collections.Counter()
    for si, (a, b, team) in enumerate(M.segs):
        if team != atk or si == 0:
            continue
        prev = M.segs[si - 1]
        if prev[2] != dfn:
            continue
        if M.frames[prev[0]]["period"] != M.frames[a]["period"]:
            continue
        scope["regains_all"] += 1
        ball_y = dirn * M.ball_ay(a)
        if ball_y >= 0:
            continue
        scope["regains_own_half"] += 1
        # 相手DFライン（奪取フレーム）
        defs = outfield_y(M, a, dfn, dirn)
        if len(defs) < 2:
            scope["no_def_line"] += 1
            continue
        ys = sorted((y for *_xy, y in [(p[2], p[3]) for p in defs]), reverse=True)
        line = ys[1]
        line_max = ys[0]
        # ライン近接アタッカー
        atks = outfield_y(M, a, atk, dirn)
        cand = None
        for pid, slot, lx, ay in atks:
            gap = line - ay
            if gap >= -3 and (cand is None or gap < cand["gap"]):
                cand = dict(pid=pid, slot=slot if atk == "home" else slot - 18,
                            lx=lx, ay=ay, gap=round(gap, 2))
        gap = cand["gap"] if cand else None
        band = band_of(gap if cand and gap <= 15 else None) if cand else "なし"
        if cand and gap > 15:
            band = "15m超"
        free_m = nearest_def_m(M, a, cand["pid"], dfn) if cand else None
        # 前の局面の最深到達（相手がどこまで崩しに来ていたか）
        prev_deep = min(dirn * M.ball_ay(j) for j in range(prev[0], prev[1] + 1))
        # 最初の3つのボールイベント
        seg_evs = [e for e in M.events
                   if a <= e["frame"] <= b and e["team"] == atk
                   and e["type"] in BALL_TYPES and not (e["flags"] & THROW_BIT)]
        first3 = seg_evs[:3]
        cand_pos = {}
        attempt = None
        for k, e in enumerate(first3):
            hit = False
            completed = False
            if cand:
                if e["type"] == 7 and e["rid"] == cand["pid"]:
                    hit, completed = True, True
                elif e["type"] in CROSS_TYPES and e["rid"] == cand["pid"]:
                    hit, completed = True, True
                elif e["type"] in (8, 10, 11) + CROSS_TYPES:
                    stt = None
                    for p in M.frames[e["frame"]]["players"]:
                        if p[1] == cand["pid"] and p[4]:
                            stt = M.conv(M.frames[e["frame"]]["period"], p[3], p[5])
                            break
                    if stt is not None:
                        d = math.hypot(dirn * e["elx"] - dirn * stt[0],
                                       dirn * e["eay"] - dirn * stt[1])
                        if d <= ENDPOINT_M:
                            hit = True
            if hit:
                attempt = dict(nth=k + 1, type=e["type"], completed=completed,
                               by_candidate_himself=(e["pid"] == cand["pid"]))
                break
        cand_is_first_actor = bool(cand and first3 and first3[0]["pid"] == cand["pid"])
        # 下流
        start_dt = M.frames[a]["displayTick"]
        max_y_seg = max(dirn * M.ball_ay(j) for j in range(a, b + 1))
        max_y_10s = max((dirn * M.ball_ay(j) for j in range(a, b + 1)
                         if M.frames[j]["displayTick"] <= start_dt + 40), default=None)
        shots = [e for e in seg_evs if e["type"] in SHOT_TYPES]
        shot_15s = any(M.frames[e["frame"]]["displayTick"] <= start_dt + 60 for e in shots)
        reach_final_10s = bool(max_y_10s is not None and max_y_10s > halfL / 3)
        first = first3[0] if first3 else None
        if attempt:
            first_kind = "ライン際へ出した"
        elif first is None:
            first_kind = "配球なし"
        elif first["type"] == 7:
            first_kind = "確保（他の味方へ完了）"
        elif first["type"] == 24:
            first_kind = "クリア"
        elif first["type"] in SHOT_TYPES:
            first_kind = "シュート"
        elif first["type"] in CROSS_TYPES:
            first_kind = "クロス（ライン際以外）"
        else:
            first_kind = "未完了パス"
        rows.append(dict(
            date=M.date, opponent=M.opponent,
            minute=round(start_dt / 240, 1),
            ball_ay=round(ball_y, 1),
            own_third=bool(ball_y < -halfL / 3),
            prev_deep_ay=round(prev_deep, 1),
            prev_deep_final_third=bool(prev_deep < -halfL / 3),
            line_ay=round(line, 1), line_max_ay=round(line_max, 1),
            cand_slot=cand["slot"] if cand else None,
            cand_gap_m=gap, cand_band=band,
            cand_free_m=free_m,
            cand_free=bool(free_m is not None and free_m >= FREE_M),
            cand_is_first_actor=cand_is_first_actor,
            attempt=attempt,
            attempt_in_first3=bool(attempt),
            attempt_completed=bool(attempt and attempt["completed"]),
            line_break=bool(max_y_seg > line),
            line_break_10s=bool(max_y_10s is not None and max_y_10s > line),
            reach_final_10s=reach_final_10s,
            counter=bool(reach_final_10s or shot_15s),
            shots=len(shots), shot_in_seg=bool(shots),
            first_kind=first_kind,
            seg_sec=round((M.frames[b]["displayTick"] - start_dt) / 4, 1)))
    return rows, scope


def agg(rows):
    n = len(rows)
    if not n:
        return dict(n=0)
    att = [r for r in rows if r["attempt_in_first3"]]
    return dict(
        n=n,
        attempt_n=len(att), attempt_pct=pct(len(att), n),
        attempt_completed_n=sum(r["attempt_completed"] for r in rows),
        attempt_completed_pct=pct(sum(r["attempt_completed"] for r in rows), n),
        line_break_pct=pct(sum(r["line_break"] for r in rows), n),
        counter_pct=pct(sum(r["counter"] for r in rows), n),
        shot_pct=pct(sum(r["shot_in_seg"] for r in rows), n),
        shots=sum(r["shots"] for r in rows),
        att_counter_pct=pct(sum(r["counter"] for r in att), len(att)),
        att_shot_pct=pct(sum(r["shot_in_seg"] for r in att), len(att)),
        noatt_counter_pct=pct(sum(r["counter"] for r in rows if not r["attempt_in_first3"]),
                              n - len(att)),
        gap_med=med([r["cand_gap_m"] for r in rows]),
        first_kind=dict(collections.Counter(r["first_kind"] for r in rows)))


def by_band(rows):
    out = {}
    for band in ("ラインの裏", "0〜5m", "5〜10m", "10〜15m", "15m超", "なし"):
        out[band] = agg([r for r in rows if r["cand_band"] == band])
    return out


def main():
    result = {}
    for m in B.collect_matches():
        M = Match(m)
        nj, sc1 = measure_side(M, M.noj, M.opp)
        op, sc2 = measure_side(M, M.opp, M.noj)
        result[m["date"]] = dict(opponent=m["opponent"], nojima=nj, opp=op,
                                 scope_nojima=dict(sc1), scope_opp=dict(sc2))
        print(m["date"], m["opponent"], "nojima", len(nj), "opp", len(op), flush=True)
    nj_all = [r for d in result.values() for r in d["nojima"]]
    op_all = [r for d in result.values() for r in d["opp"]]
    near = [r for r in nj_all if r["cand_band"] in ("ラインの裏", "0〜5m", "5〜10m", "10〜15m")]
    near_op = [r for r in op_all if r["cand_band"] in ("ラインの裏", "0〜5m", "5〜10m", "10〜15m")]
    summary = dict(
        definitions=dict(
            line="奪取フレームの守備側フィールド選手（GK除く）の縦位置で自ゴールに2番目に近い選手の位置（攻撃側視点）",
            candidate="奪取フレームで gap=L-縦位置 が -3m以上で最小の攻撃側フィールド選手。帯は裏/0〜5/5〜10/10〜15/15m超",
            denominator="保持が相手→自軍へ切り替わった局面のうち奪取時ボールが自陣ハーフ。F-05と同じ奪回の切り方",
            attempt="奪取後の最初の3つのボールイベントで候補が受け手、または未完了パスの軌跡終点が候補の5m以内",
            counter="奪取から10秒以内にファイナルサード到達、または15秒以内にシュート"),
        nojima=dict(all=agg(nj_all), by_band=by_band(nj_all),
                    near15=agg(near),
                    near15_free=agg([r for r in near if r["cand_free"]]),
                    near15_marked=agg([r for r in near if not r["cand_free"]]),
                    own_third=agg([r for r in nj_all if r["own_third"]]),
                    prev_deep=agg([r for r in nj_all if r["prev_deep_final_third"]]),
                    cand_slots=dict(collections.Counter(
                        str(r["cand_slot"]) for r in near))),
        opp=dict(all=agg(op_all), by_band=by_band(op_all), near15=agg(near_op)),
        rows_nojima=nj_all, rows_opp=op_all)
    (BASE / "t04-line-counter-2026-12-12.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(dict(nojima_all=summary["nojima"]["all"],
                          nojima_near15=summary["nojima"]["near15"],
                          opp_all=summary["opp"]["all"],
                          opp_near15=summary["opp"]["near15"]),
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Shimabukuroの追い越し（オーバーラップ）と、Tomoe経由のゴール接続（2026-12-12）

ユーザー問い: 「崩しで、Shimabukuroは、Tomoeを全く追い越していないんじゃない？
問題は、それでもTomoeからゴールにつながっているか？」

定義:
  局面 = フレームの保持（possession）がノジマで連続する区間（ピリオド内）。
    セットプレー除外区間（fmlens_metrics.setpiece_exclusion_intervals）にかかる
    局面は「セットプレー由来」として主集計から外し、件数だけ併記する。
  追い越し（オーバーラップ）: 崩し局面（ボールがファイナルサード ay>halfL/3 に
    あるフレームを含むノジマ保持局面）のうち、Tomoeが右ワイド（lx<-20.16m）に
    いるフレームで、Shimabukuroの縦位置差 d=ay_S-ay_T が -2m以下から +1m以上へ
    上がり、かつ越えたフレームで Shimabukuro が Tomoe より内側でない
    （lx_S <= lx_T+2m）場合に1回と数える。同じ局面で再び -2m以下へ戻ってから
    越え直した場合だけ追加で数える（揺れの二重計上を防ぐ）。
  左の鏡像: Viklundが左ワイド（lx>20.16m）、Kitaharaが lx_K >= lx_V-2m で
    同じ縦の交差をした回数。
  Tomoeタッチ: 局面内のノジマのボールイベント（種別1〜5,7,8,10,11,12,13,15,16,24）
    で出し手がTomoe、または完了パス（種別7）の受け手がTomoe。
  局面の結末: ファイナルサード到達（ボール ay>halfL/3）、エリア到達
    （ay>=halfL-16.5 かつ |lx|<=20.16）、シュート（種別1〜5、xGはシュート単位帰属）、
    ゴール（シュート種別1。浦和戦の得点シュートとフレームの goals 増加で照合済み。
    goals の増加はキックオフ再開後で局面が切れた後に記録されるため種別で判定）。
  座標はノジマ基準（lx+ = ノジマの左、ay+ = 攻撃方向）。T-10/パスマップと同一抽出。
"""
import collections, importlib.util, json, pathlib, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
sys.path.insert(0, str(BASE))
import build_cross_ledger as B  # noqa: E402
import fmlens_metrics as M  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "t10mod", BASE / "daytime-t10-t11-2026-12-11.py")
T10 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T10)

BALL = (1, 2, 3, 4, 5, 7, 8, 10, 11, 12, 13, 15, 16, 24)


def pct(k, n):
    return round(100 * k / n, 1) if n else None


def main():
    matches = B.collect_matches()
    ordered = sorted(matches, key=lambda m: m["date"] != "2029-10-24")
    id2name = {}
    out = {"matches": [], "overlap": {}, "phases": {}}
    agg = collections.Counter()
    left = collections.Counter()
    ph_with = collections.Counter(); ph_without = collections.Counter()
    ph_ft_with = collections.Counter(); ph_ft_without = collections.Counter()
    tomoe_pass_rows = []   # Tomoe完了パスの下流（局面結末まで）
    carry_rows = []
    goals_detail = []

    for m in ordered:
        ctx = T10.extract(m, id2name)
        frames, rows = ctx["frames"], ctx["rows"]
        nojima, opp = ctx["nojima"], ctx["opp"]
        halfL = ctx["halfL"]
        name2pid = {}
        for pid, nm in id2name.items():
            if nm:
                name2pid.setdefault(nm, pid)
        tomoe = name2pid.get("Moe Tomoe")
        shima = name2pid.get("Shimabukuro") or next(
            (p for n, p in name2pid.items() if "Shimabukuro" in n), None)
        kita = next((p for n, p in name2pid.items() if "Kitahara" in n), None)
        vik = next((p for n, p in name2pid.items() if "Viklund" in n), None)
        noj = [r for r in rows if r["team"] == nojima]
        intervals = M.setpiece_exclusion_intervals(
            frames, nojima, noj, per_key="period", poss_key="possession",
            idx_key="frame_idx")

        def in_sp(fi):
            return any(lo <= fi <= hi for lo, hi, _, _ in intervals)

        # ---- 局面分割（保持がノジマで連続する区間） ----
        segs = []
        i = 0
        while i < len(frames):
            if frames[i]["possession"] == nojima:
                j = i
                while (j + 1 < len(frames)
                       and frames[j + 1]["possession"] == nojima
                       and frames[j + 1]["period"] == frames[i]["period"]):
                    j += 1
                segs.append((i, j))
                i = j + 1
            else:
                i += 1

        rows_by_frame = collections.defaultdict(list)
        for r in rows:
            rows_by_frame[r["frame_idx"]].append(r)

        mstat = collections.Counter()
        for (a, b) in segs:
            seg_frames = frames[a:b + 1]
            sp = any(in_sp(k) for k in range(a, b + 1)) and in_sp(a)
            ball_ay = [f["_ball"][1] for f in seg_frames]
            ball_lx = [f["_ball"][0] for f in seg_frames]
            reached_ft = any(y > halfL / 3 for y in ball_ay)
            reached_area = any(y >= halfL - 16.5 and abs(x) <= 20.16
                               for x, y in zip(ball_lx, ball_ay))
            seg_rows = [r for k in range(a, b + 1) for r in rows_by_frame.get(k, [])]
            shots = [r for r in seg_rows if r["team"] == nojima and r["type"] in M.SHOT_TYPES]
            xg = round(sum(r.get("_xg", 0.0) for r in shots), 4)
            goal = any(r["type"] == 1 for r in shots)  # 種別1=ゴール（浦和戦79分台で照合）
            touches = [r for r in seg_rows if r["team"] == nojima and r["type"] in BALL
                       and (r["pid"] == tomoe or (r["type"] == 7 and r["rid"] == tomoe))]
            tomoe_touch = len(touches) > 0
            if sp:
                mstat["seg_sp"] += 1
                continue
            mstat["seg"] += 1
            tgt = ph_with if tomoe_touch else ph_without
            tgt["n"] += 1
            tgt["ft"] += reached_ft; tgt["area"] += reached_area
            tgt["shot_seg"] += bool(shots); tgt["shots"] += len(shots)
            tgt["xg"] = round(tgt["xg"] + xg, 3); tgt["goal"] += goal
            if goal:
                scorers = [r["player"] for r in shots]
                tomoe_in_goal = any(
                    r["pid"] == tomoe or (r["type"] == 7 and False) for r in seg_rows)
                last_pass = None
                if shots:
                    s0 = min(shots, key=lambda r: r["tick"])
                    prev = [r for r in seg_rows if r["type"] == 7
                            and r["team"] == nojima and r["tick"] < s0["tick"]]
                    if prev:
                        lp = max(prev, key=lambda r: r["tick"])
                        last_pass = lp["player"]
                goals_detail.append(dict(date=m["date"], opponent=m["opponent"],
                                         tomoe_touch=tomoe_touch,
                                         tomoe_events=len(touches),
                                         shooters=scorers, last_pass=last_pass))
            # 崩し局面（FT到達あり）だけの対照
            if reached_ft:
                t2 = ph_ft_with if tomoe_touch else ph_ft_without
                t2["n"] += 1; t2["area"] += reached_area
                t2["shot_seg"] += bool(shots); t2["shots"] += len(shots)
                t2["xg"] = round(t2["xg"] + xg, 3); t2["goal"] += goal

            # ---- 追い越し（崩し局面・右ワイド） ----
            if reached_ft and tomoe and shima:
                state = None  # None / 'behind' / 'ahead'
                cnt = 0
                ft_frames = 0; both = 0; ahead_frames = 0; wide_frames = 0
                holder_cnt = 0
                for k in range(a, b + 1):
                    f = frames[k]
                    if f["_ball"][1] <= halfL / 3:
                        continue
                    ft_frames += 1
                    pos = f["_pos"]
                    if tomoe not in pos or shima not in pos:
                        continue
                    both += 1
                    lx_t, ay_t = pos[tomoe][0], pos[tomoe][1]
                    lx_s, ay_s = pos[shima][0], pos[shima][1]
                    if lx_t >= -20.16:
                        continue
                    wide_frames += 1
                    d = ay_s - ay_t
                    if d >= 1:
                        ahead_frames += 1
                    if state is None or state == "behind":
                        if d <= -2:
                            state = "behind"
                        elif d >= 1 and state == "behind" and lx_s <= lx_t + 2:
                            cnt += 1; state = "ahead"
                            if f.get("holderSlot") == pos[tomoe][4]:
                                holder_cnt += 1
                    elif state == "ahead" and d <= -2:
                        state = "behind"
                if wide_frames:
                    agg["opp_seg"] += 1
                    agg["events"] += cnt
                    agg["seg_with"] += bool(cnt)
                    agg["wide_frames"] += wide_frames
                    agg["ahead_frames"] += ahead_frames
                    agg["holder_events"] += holder_cnt
            # ---- 左の鏡像 ----
            if reached_ft and vik and kita:
                state = None; cnt = 0; wide_frames = 0; ahead_frames = 0
                for k in range(a, b + 1):
                    f = frames[k]
                    if f["_ball"][1] <= halfL / 3:
                        continue
                    pos = f["_pos"]
                    if vik not in pos or kita not in pos:
                        continue
                    lx_v, ay_v = pos[vik][0], pos[vik][1]
                    lx_k, ay_k = pos[kita][0], pos[kita][1]
                    if lx_v <= 20.16:
                        continue
                    wide_frames += 1
                    d = ay_k - ay_v
                    if d >= 1:
                        ahead_frames += 1
                    if state is None or state == "behind":
                        if d <= -2:
                            state = "behind"
                        elif d >= 1 and state == "behind" and lx_k >= lx_v - 2:
                            cnt += 1; state = "ahead"
                    elif state == "ahead" and d <= -2:
                        state = "behind"
                if wide_frames:
                    left["opp_seg"] += 1; left["events"] += cnt
                    left["seg_with"] += bool(cnt)
                    left["wide_frames"] += wide_frames
                    left["ahead_frames"] += ahead_frames

        # Tomoe完了パス→その局面の結末（シュート/ゴールまで広げた下流）
        seg_of_frame = {}
        for idx, (a, b) in enumerate(segs):
            for k in range(a, b + 1):
                seg_of_frame[k] = (a, b)
        for r in noj:
            if r["type"] == 7 and r["pid"] == tomoe and not in_sp(r["frame_idx"]):
                a, b = seg_of_frame.get(r["frame_idx"], (r["frame_idx"], r["frame_idx"]))
                seg_rows = [x for k in range(a, b + 1) for x in rows_by_frame.get(k, [])
                            if x["team"] == nojima]
                shots = [x for x in seg_rows if x["type"] in M.SHOT_TYPES
                         and x["tick"] >= r["tick"]]
                goal = any(x["type"] == 1 for x in shots)
                gain = r["eay"] - r["ay"]
                tomoe_pass_rows.append(dict(
                    receiver=r["receiver"],
                    direction="前" if gain > 2 else "後ろ" if gain < -2 else "横",
                    shot=bool(shots), goal=goal,
                    xg=round(sum(x.get("_xg", 0.0) for x in shots), 4)))
        out["matches"].append(dict(date=m["date"], opponent=m["opponent"],
                                   segs=mstat["seg"], segs_sp=mstat["seg_sp"]))

    def summ(c):
        return dict(n=c["n"], ft=pct(c["ft"], c["n"]), area=pct(c["area"], c["n"]),
                    shot_seg=pct(c["shot_seg"], c["n"]), shots=c["shots"],
                    xg=c["xg"], xg_per=round(c["xg"] / c["n"], 4) if c["n"] else None,
                    goals=c["goal"])
    out["overlap"]["right_shimabukuro_over_tomoe"] = dict(
        opp_segments=agg["opp_seg"], events=agg["events"],
        segments_with_event=agg["seg_with"],
        pct_segments_with=pct(agg["seg_with"], agg["opp_seg"]),
        events_per_segment=round(agg["events"] / agg["opp_seg"], 3) if agg["opp_seg"] else None,
        ahead_frame_share=pct(agg["ahead_frames"], agg["wide_frames"]),
        events_while_tomoe_holding=agg["holder_events"])
    out["overlap"]["left_kitahara_over_viklund"] = dict(
        opp_segments=left["opp_seg"], events=left["events"],
        segments_with_event=left["seg_with"],
        pct_segments_with=pct(left["seg_with"], left["opp_seg"]),
        events_per_segment=round(left["events"] / left["opp_seg"], 3) if left["opp_seg"] else None,
        ahead_frame_share=pct(left["ahead_frames"], left["wide_frames"]))
    out["phases"]["all_with_tomoe_touch"] = summ(ph_with)
    out["phases"]["all_without_tomoe_touch"] = summ(ph_without)
    out["phases"]["ft_with_tomoe_touch"] = dict(
        n=ph_ft_with["n"], area=pct(ph_ft_with["area"], ph_ft_with["n"]),
        shot_seg=pct(ph_ft_with["shot_seg"], ph_ft_with["n"]),
        shots=ph_ft_with["shots"], xg=ph_ft_with["xg"],
        xg_per=round(ph_ft_with["xg"] / ph_ft_with["n"], 4) if ph_ft_with["n"] else None,
        goals=ph_ft_with["goal"])
    out["phases"]["ft_without_tomoe_touch"] = dict(
        n=ph_ft_without["n"], area=pct(ph_ft_without["area"], ph_ft_without["n"]),
        shot_seg=pct(ph_ft_without["shot_seg"], ph_ft_without["n"]),
        shots=ph_ft_without["shots"], xg=ph_ft_without["xg"],
        xg_per=round(ph_ft_without["xg"] / ph_ft_without["n"], 4) if ph_ft_without["n"] else None,
        goals=ph_ft_without["goal"])
    out["goals_detail"] = goals_detail
    by_dir = {}
    for d in ("前", "横", "後ろ"):
        rows_d = [r for r in tomoe_pass_rows if r["direction"] == d]
        by_dir[d] = dict(n=len(rows_d), shot=pct(sum(r["shot"] for r in rows_d), len(rows_d)),
                         goals=sum(r["goal"] for r in rows_d),
                         xg=round(sum(r["xg"] for r in rows_d), 3))
    out["tomoe_completed_pass_to_phase_end"] = dict(
        total=len(tomoe_pass_rows),
        shot=pct(sum(r["shot"] for r in tomoe_pass_rows), len(tomoe_pass_rows)),
        goals=sum(r["goal"] for r in tomoe_pass_rows), by_direction=by_dir)
    (BASE / "t10-overlap-tomoe-goal-link-2026-12-12.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

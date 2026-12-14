#!/usr/bin/env python3
"""T-07監査（2026-12-10）: 「ペナルティエリア到達でしかシュートを打っていないのか」

背景: ポケット集計（t07-pocket-entry-analysis-2026-12-10.py）で、ファイナルサード
到達646局面のうちペナルティエリア到達なし259局面はシュート0・xG 0だった。
ユーザー指摘: エリア到達しないで打つパターンがあるはず（だいぶ少ないとは思う）。

検証:
 1. 全9試合の全シュート（種別1-5、両チーム）をシュート地点（イベント座標）で
    エリア内／外に直接分ける。オープンプレー／セットプレー流れも分ける。
 2. エリア外シュートが646局面の集計でどう分類されたかを場面単位で特定する。
    到達判定は「局面中の全フレームでボールが一度でもエリア内にあったか」であり、
    シュート後の弾道フレーム（保持Noneが8フレーム以内なら局面継続）も含む。
    そこで各シュートについて、エリア内のボールがシュート前からあったのか、
    弾道で初めて入ったのか、最後まで入らなかったのかを分ける。
 3. 弾道を除いた到達定義（最初のシュートより前のフレームのみ、シュートなし局面は
    全フレーム）で646局面を数え直す。ポケット進入への弾道の混入も確認する。

セットプレーの同定:
  コーナー = flags bit6（コーナーアーク位置で既知）。FK = flags bit4 候補
  （全件が相手陣、直接シュート3本を含む）。本スクリプトで、イベント直前3秒の
  ボール移動量を通常イベントと比べ、停止球であることを検証してから使う。
  セットプレー流れ = 同チームのコーナー／FK配球から15秒以内のシュート。
出力: t07-shot-location-audit-2026-12-10.json
"""
import collections, json, math, pathlib, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "data/2029-30/cross-ledger"))
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("LP", BASE / "long-possession-analysis.py")
LP = _ilu.module_from_spec(_spec); _spec.loader.exec_module(LP)
import build_cross_ledger as B  # noqa: E402

SHOT = (1, 2, 3, 4, 5)
FK_BIT, CORNER_BIT = 16, 64


def in_box(lx, ay, halfL):
    return ay >= halfL - 16.5 and abs(lx) <= 20.16


def lane(lx):
    d = abs(lx)
    return "中央" if d <= 9.16 else "ハーフスペース" if d <= 20.16 else "ワイド"


all_shots, fk_diag, normal_diag = [], [], []
phase_rows = {"ノジマ": [], "相手": []}
ft_counts = collections.Counter()

for m in B.collect_matches():
    frames, events = LP.prepare_frames(m)   # framesはノジマ基準座標
    noj = m["nojima"]; opp = "away" if noj == "home" else "home"
    by_tick = {f["tick"]: i for i, f in enumerate(frames)}
    halfL = frames[-1]["halfL"]

    def atk_coords(e, f):
        """イベント座標 -> イベントチームの攻撃方向基準。"""
        lx, ay = B.norm(f["per"], e["lat"], e["lon"])
        sg = 1 if e["team"] == "home" else -1
        return sg * lx, sg * ay

    # --- FK bit4 の停止球検証（直前3秒=12フレームのボール移動量） ---
    for e in events:
        i = by_tick.get(e["tick"])
        if i is None or i < 12 or e["eventType"] not in (1,2,3,4,5,7,8,10,11,12,13,15,16):
            continue
        move = sum(math.hypot(frames[k+1]["blx"]-frames[k]["blx"],
                              frames[k+1]["bay"]-frames[k]["bay"])
                   for k in range(i-12, i))
        if e["flags"] & FK_BIT:
            fk_diag.append(round(move, 2))
        elif not e["flags"] & (CORNER_BIT | 8 | 32):
            normal_diag.append(round(move, 2))

    setpieces = []   # (frame_idx, team, kind)
    for e in events:
        i = by_tick.get(e["tick"])
        if i is None:
            continue
        if e["flags"] & CORNER_BIT:
            setpieces.append((i, e["team"], "コーナー"))
        elif e["flags"] & FK_BIT and e["eventType"] not in SHOT:
            setpieces.append((i, e["team"], "FK"))

    seqs = {}
    for label, team in (("ノジマ", noj), ("相手", opp)):
        sgn = 1 if team == noj else -1   # ノジマ基準 -> チーム攻撃基準
        lst = []
        # 母数はポケット集計と完全一致させるため enrich の arrive_ft をそのまま使う
        for (a, b), es in zip(LP.seq_indices(frames, team),
                              LP.enrich(m, frames, events, team)):
            arrive = bool(es["arrive_ft"] and es["ft_lm"].get("0"))
            lst.append(dict(a=a, b=b, arrive_ft=arrive, sgn=sgn, shots=[],
                            xg=es["xg_seq"], enrich_shots=es["shots"]))
            if arrive:
                ft_counts[label] += 1
        seqs[team] = lst

    for e in events:
        if e["eventType"] not in SHOT:
            continue
        i = by_tick.get(e["tick"])
        label = "ノジマ" if e["team"] == noj else "相手"
        if i is None:
            all_shots.append(dict(date=m["date"], team=label, type=e["eventType"],
                                  tick_missing=True))
            continue
        f = frames[i]
        lx, ay = atk_coords(e, f)
        sgn = 1 if e["team"] == noj else -1
        # セットプレー分類
        if e["flags"] & FK_BIT:
            play = "FK直接"
        else:
            prior = [(j, k) for j, t, k in setpieces
                     if t == e["team"] and 0 <= i - j <= 60
                     and frames[j]["per"] == f["per"]]
            play = (max(prior)[1] + "流れ") if prior else "オープンプレー"
        seq = next((s for s in seqs[e["team"]] if s["a"] <= i <= s["b"]), None)
        row = dict(
            date=m["date"], opponent=m["opponent"], team=label,
            minute=round(f["dt"] / 240, 1), type=e["eventType"], flags=e["flags"],
            play=play, lx=round(lx, 2), ay=round(ay, 2),
            dist_goal_line=round(halfL - ay, 2), lane=lane(lx),
            shot_in_box=in_box(lx, ay, halfL),
            ball_at_tick=[round(sgn*f["blx"], 2), round(sgn*f["bay"], 2)],
            poss_at_shot=f["poss"], frame=i,
            in_phase=seq is not None,
            phase_arrive_ft=bool(seq and seq["arrive_ft"]),
        )
        if seq:
            a, b = seq["a"], seq["b"]
            def ball_box(k):
                return in_box(sgn*frames[k]["blx"], sgn*frames[k]["bay"], halfL)
            def ball_pocket(k):
                x, y = sgn*frames[k]["blx"], sgn*frames[k]["bay"]
                return in_box(x, y, halfL) and abs(x) > 9.16
            before = [k for k in range(a, i) if ball_box(k)]
            at_after = [k for k in range(i, b+1) if ball_box(k)]
            row.update(
                phase_box_any=bool(before or at_after),
                box_before_shot=bool(before),
                box_only_from_shot_frame=bool(at_after and not before),
                first_box_rel_s=(round(((before or at_after)[0] - i) / 4, 2)
                                 if (before or at_after) else None),
                pocket_before_shot=any(ball_pocket(k) for k in range(a, i)),
                pocket_any=any(ball_pocket(k) for k in range(a, b+1)),
                phase_frames_after_shot=b - i,
                poss_after_shot=collections.Counter(
                    str(frames[k]["poss"]) for k in range(i, b+1)).most_common(2),
            )
            seq["shots"].append(row)
        all_shots.append(row)

    # --- 局面単位（弾道を除いた到達で数え直し） ---
    for label, team in (("ノジマ", noj), ("相手", opp)):
        sgn = 1 if team == noj else -1
        for s in seqs[team]:
            if not s["arrive_ft"]:
                continue
            a, b = s["a"], s["b"]
            fs = min(s["shots"], key=lambda r: r["frame"], default=None)
            first_shot = fs["frame"] if fs else None
            end_excl = first_shot if first_shot is not None else b + 1
            # キック時点までの到達: シュート前フレームのボール、または
            # 最初のシュート自体がエリア内（速いパスで前フレームが外でも到達済み）
            fs_pocket = bool(fs and fs["shot_in_box"] and abs(fs["lx"]) > 9.16)
            def bb(k, fn=in_box):
                return fn(sgn*frames[k]["blx"], sgn*frames[k]["bay"], halfL)
            phase_rows[label].append(dict(
                date=m["date"], shots=len(s["shots"]),
                box_any_original=any(bb(k) for k in range(a, b+1)),
                xg=s["xg"], enrich_shots=s["enrich_shots"],
                box_excl_shot_flight=any(bb(k) for k in range(a, end_excl))
                                     or bool(fs and fs["shot_in_box"]),
                pocket_any_original=any(bb(k) and abs(frames[k]["blx"]) > 9.16
                                        for k in range(a, b+1)),
                pocket_excl_shot_flight=any(bb(k) and abs(frames[k]["blx"]) > 9.16
                                            for k in range(a, end_excl)) or fs_pocket,
                shot_outside_box=sum(1 for r in s["shots"] if not r["shot_in_box"]),
            ))


def summ(rows):
    return dict(n=len(rows),
                in_box=sum(r["shot_in_box"] for r in rows),
                outside=sum(not r["shot_in_box"] for r in rows),
                outside_pct=round(100*sum(not r["shot_in_box"] for r in rows)/len(rows), 1) if rows else None,
                by_play={p: dict(n=len(v), outside=sum(not r["shot_in_box"] for r in v))
                         for p, v in sorted(_group(rows, "play").items())},
                by_type_outside=dict(collections.Counter(
                    r["type"] for r in rows if not r["shot_in_box"])),
                outside_dist_goal_line=sorted(r["dist_goal_line"] for r in rows
                                              if not r["shot_in_box"]))


def _group(rows, k):
    d = collections.defaultdict(list)
    for r in rows:
        d[r[k]].append(r)
    return d


out = dict(
    fk_bit4_stoppage_check=dict(
        fk_events=len(fk_diag), fk_ball_move_prev3s_median_m=statistics.median(fk_diag) if fk_diag else None,
        fk_ball_move_prev3s_max_m=max(fk_diag) if fk_diag else None,
        fk_stopped_under1m=sum(1 for x in fk_diag if x < 1),
        normal_stopped_under1m_pct=round(100*sum(1 for x in normal_diag if x < 1)/len(normal_diag),1) if normal_diag else None,
        normal_median_m=statistics.median(normal_diag) if normal_diag else None),
    ft_phases=dict(ft_counts),
    tick_missing_shots=sum(1 for r in all_shots if r.get("tick_missing")),
)
for label in ("ノジマ", "相手"):
    rows = [r for r in all_shots if r["team"] == label and not r.get("tick_missing")]
    outside = [r for r in rows if not r["shot_in_box"]]
    out[label] = dict(
        shots=summ(rows),
        outside_classification=dict(
            total=len(outside),
            not_in_any_phase=sum(1 for r in outside if not r["in_phase"]),
            phase_but_not_ft=sum(1 for r in outside if r["in_phase"] and not r["phase_arrive_ft"]),
            ft_box_before_shot=sum(1 for r in outside if r["phase_arrive_ft"] and r.get("box_before_shot")),
            ft_box_only_from_shot_flight=sum(1 for r in outside if r["phase_arrive_ft"] and r.get("box_only_from_shot_frame")),
            ft_no_box_at_all=sum(1 for r in outside if r["phase_arrive_ft"] and not r.get("phase_box_any")),
        ),
        outside_scenes=outside,
        inside_scenes_count=sum(r["shot_in_box"] for r in rows),
        phases=dict(
            n=len(phase_rows[label]),
            no_box_original=sum(1 for r in phase_rows[label] if not r["box_any_original"]),
            no_box_original_shots=sum(r["shots"] for r in phase_rows[label] if not r["box_any_original"]),
            no_box_excl_flight=sum(1 for r in phase_rows[label] if not r["box_excl_shot_flight"]),
            no_box_excl_flight_shot_phases=sum(1 for r in phase_rows[label]
                                               if not r["box_excl_shot_flight"] and r["shots"]),
            no_box_excl_flight_shots=sum(r["shots"] for r in phase_rows[label]
                                         if not r["box_excl_shot_flight"]),
            pocket_original=sum(r["pocket_any_original"] for r in phase_rows[label]),
            pocket_excl_flight=sum(r["pocket_excl_shot_flight"] for r in phase_rows[label]),
            pocket_only_by_shot_flight=sum(1 for r in phase_rows[label]
                                           if r["pocket_any_original"] and not r["pocket_excl_shot_flight"]),
            no_box_excl_flight_xg_total=round(sum(r["xg"] for r in phase_rows[label]
                                                  if not r["box_excl_shot_flight"]), 3),
            box_excl_flight_xg_total=round(sum(r["xg"] for r in phase_rows[label]
                                               if r["box_excl_shot_flight"]), 3),
            enrich_shots_total=sum(r["enrich_shots"] for r in phase_rows[label]),
        ),
    )
(BASE / "t07-shot-location-audit-2026-12-10.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
for label in ("ノジマ", "相手"):
    d = {k: v for k, v in out[label].items() if k != "outside_scenes"}
    print(label, json.dumps(d, ensure_ascii=False))
print("fk_check", out["fk_bit4_stoppage_check"], "ft", out["ft_phases"],
      "tick_missing", out["tick_missing_shots"])
print("\n--- ノジマ エリア外シュート場面 ---")
for r in out["ノジマ"]["outside_scenes"]:
    print(json.dumps(r, ensure_ascii=False))
print("\n--- 相手 エリア外シュート場面 ---")
for r in out["相手"]["outside_scenes"]:
    print(json.dumps({k: r[k] for k in ("date","minute","type","play","lx","ay","dist_goal_line","lane","in_phase","phase_arrive_ft") if k in r} |
                     {k: r.get(k) for k in ("phase_box_any","box_before_shot","box_only_from_shot_frame","first_box_rel_s")},
                     ensure_ascii=False))

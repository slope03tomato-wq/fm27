#!/usr/bin/env python3
"""パスマップ: Tomoeのパス（誰に・どんなパスか）＋チーム全体のパスネットワーク
（2026-12-12、ユーザー指示「誰にどんなパスを出したか、Tomoeとチームメンバーの
パスマップを作って」。T-10の文脈）

物差し（既存と同一に揃える）:
  - 対象: fmlens 9試合、ノジマのパス試行＝種別7/8/10/11（スローイン flags8 除外）。
    完了＝種別7、未完了＝8/10/11（FORMAT第9節・fmlens_metrics の同一性確認どおり）。
  - オープンプレーに絞る: 蹴ったフレームがセットプレー除外区間
    （setpiece_exclusion_intervals: コーナー/FKから次の保持交代まで）に入る試行は除く。
  - 方向: パス前進量（終点ay−始点ay、ノジマ攻撃方向基準）で +2m超=前、-2m未満=後ろ、
    それ以外=横（T-10の物差しと同一）。
  - 距離帯: ショート<15m／ミドル15〜30m／ロング>30m（共通サッカー言語の定義）。
    距離は始点→軌跡終点の直線距離。未完了の種別10は終点が未実現の行き先
    （FORMAT第9節）なので、未完了分の方向・距離・受け手は「記録上の受け手と
    行き先」として読み、完了分とは混ぜない。
  - レーン: 5レーン（中央 |lx|<=9.16m、ハーフスペース 9.16<|lx|<=20.16m、
    ワイド |lx|>20.16m。lx+ がノジマ基準の左）。
  - 下流（Tomoeの完了パスのみ）: 完了フレームから15秒窓（保持が相手へ移った
    時点で打ち切り、T-10の窓と同じ）で、ボールがファイナルサード
    （ay > halfL/3）へ到達したか、ノジマのシュート（種別1〜5）があったか。
  - 選手名: 浦和戦の台本JSONから作る選手ID→名前（既存集計と同一の同定）。
    同定できない選手は「不明（未同定）」として分母に残す。

出力: passmap-tomoe-team-2026-12-12.json ＋ 図5点（fig1〜fig5.png）
"""
import collections, importlib.util, itertools, json, math, pathlib, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
sys.path.insert(0, str(BASE))
import build_cross_ledger as B  # noqa: E402
import fmlens_metrics as M  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "t10mod", BASE / "daytime-t10-t11-2026-12-11.py")
T10 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T10)  # extract() を再利用（T-10と同一の抽出）

UNKNOWN = "不明（未同定）"


def pct(k, n):
    return round(100 * k / n, 1) if n else None


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 2) if xs else None


def lane5(lx):
    a = abs(lx)
    if a <= 9.16:
        return "中央"
    side = "左" if lx > 0 else "右"
    return f"{side}ハーフスペース" if a <= 20.16 else f"{side}ワイド"


def direction(gain):
    return "前" if gain > 2 else "後ろ" if gain < -2 else "横"


def dist_band(d):
    return "ショート" if d < 15 else "ミドル" if d <= 30 else "ロング"


def name(s):
    return s if s else UNKNOWN


def main():
    matches = B.collect_matches()
    ordered = sorted(matches, key=lambda m: m["date"] != "2029-10-24")
    id2name = {}
    all_passes = []          # ノジマ全員の試行（オープンプレー）
    tomoe_detail = []        # Tomoeの完了パスの下流つき明細
    per_match = []
    for m in ordered:
        ctx = T10.extract(m, id2name)
        frames, rows = ctx["frames"], ctx["rows"]
        nojima, opp = ctx["nojima"], ctx["opp"]
        by_tick = ctx["by_tick"]
        noj = [r for r in rows if r["team"] == nojima]
        intervals = M.setpiece_exclusion_intervals(
            frames, nojima, noj, per_key="period", poss_key="possession",
            idx_key="frame_idx")
        shots = [r for r in noj if r["type"] in M.SHOT_TYPES]

        def in_sp(fi):
            return any(lo <= fi <= hi for lo, hi, _, _ in intervals)

        def downstream(comp_tick):
            """完了フレームから15秒窓（保持交代で打ち切り）の到達とシュート。"""
            si = by_tick.get(comp_tick)
            if si is None:
                return dict(reached_ft=None, shot=None)
            sf = frames[si]
            j, loss = si, False
            while (j + 1 < len(frames) and frames[j + 1]["period"] == sf["period"]
                   and frames[j + 1]["displayTick"] - sf["displayTick"] <= 60):
                j += 1
                if frames[j]["possession"] == opp:
                    loss = True
                    break
            end_tick = frames[j]["tick"]
            reached = any(frames[k]["_ball"][1] > frames[k]["halfL"] / 3
                          for k in range(si, j + 1))
            shot = any(comp_tick < s["tick"] <= end_tick for s in shots)
            return dict(reached_ft=bool(reached), shot=bool(shot), loss=loss)

        n_match = 0
        for r in noj:
            if r["type"] not in M.PASS_TYPES or (r["flags"] & M.THROW_BIT):
                continue
            if in_sp(r["frame_idx"]):
                continue
            gain = r["eay"] - r["ay"]
            dist = math.hypot(r["elx"] - r["lx"], r["eay"] - r["ay"])
            rec = dict(
                date=r["date"], opponent=r["opponent"],
                sender=name(r["player"]), receiver=name(r["receiver"]),
                completed=bool(r["type"] == 7), type=r["type"],
                direction=direction(gain), gain_m=round(gain, 2),
                dist_m=round(dist, 2), dist_band=dist_band(dist),
                start_lane=lane5(r["lx"]), end_lane=lane5(r["elx"]),
                start_third=M.third_of(r["ay"], r["halfL"]),
                lx=round(r["lx"], 2), ay=round(r["ay"], 2),
                elx=round(r["elx"], 2), eay=round(r["eay"], 2))
            all_passes.append(rec)
            n_match += 1
            if r["player"].endswith("Tomoe") and r["type"] == 7:
                d = downstream(r["comp"])
                tomoe_detail.append({**rec, **d})
        per_match.append(dict(date=m["date"], opponent=m["opponent"],
                              passes=n_match))
        print(m["date"], "passes", n_match, "tomoe_completed_detail",
              len(tomoe_detail), flush=True)
        del ctx

    # ---------------- Tomoe: 受け手別 ----------------
    tom = [p for p in all_passes if p["sender"].endswith("Tomoe")]
    tom_c = [p for p in tom if p["completed"]]
    by_recv = {}
    for recv, ps in itertools.groupby(
            sorted(tom, key=lambda p: p["receiver"]), key=lambda p: p["receiver"]):
        ps = list(ps)
        comp = [p for p in ps if p["completed"]]
        det = [d for d in tomoe_detail if d["receiver"] == recv]
        by_recv[recv] = dict(
            attempts=len(ps), completed=len(comp),
            success_pct=pct(len(comp), len(ps)),
            dir_completed=dict(collections.Counter(p["direction"] for p in comp)),
            dir_attempts=dict(collections.Counter(p["direction"] for p in ps)),
            dist_band_completed=dict(collections.Counter(p["dist_band"] for p in comp)),
            dist_median_m=med([p["dist_m"] for p in comp]),
            gain_median_m=med([p["gain_m"] for p in comp]),
            start_lanes=dict(collections.Counter(p["start_lane"] for p in comp)),
            end_lanes=dict(collections.Counter(p["end_lane"] for p in comp)),
            downstream=dict(
                n=len(det),
                reached_ft=rate(sum(1 for d in det if d["reached_ft"]), len(det)),
                shot=rate(sum(1 for d in det if d["shot"]), len(det)))
            if det else dict(n=0, reached_ft=None, shot=None))
    # Tomoeへのパス（完了、出し手別）
    to_tomoe = collections.Counter(
        p["sender"] for p in all_passes
        if p["completed"] and p["receiver"].endswith("Tomoe"))
    # Tomoe全体の形
    tomoe_summary = dict(
        attempts=len(tom), completed=len(tom_c),
        success_pct=pct(len(tom_c), len(tom)),
        dir_completed=dict(collections.Counter(p["direction"] for p in tom_c)),
        dir_attempts=dict(collections.Counter(p["direction"] for p in tom)),
        dist_band_completed=dict(collections.Counter(p["dist_band"] for p in tom_c)),
        start_lane_completed=dict(collections.Counter(p["start_lane"] for p in tom_c)),
        end_lane_completed=dict(collections.Counter(p["end_lane"] for p in tom_c)),
        start_third_completed=dict(collections.Counter(p["start_third"] for p in tom_c)),
        downstream_all=dict(
            n=len(tomoe_detail),
            reached_ft=rate(sum(1 for d in tomoe_detail if d["reached_ft"]),
                            len(tomoe_detail)),
            shot=rate(sum(1 for d in tomoe_detail if d["shot"]), len(tomoe_detail))),
        crosses_reference=None)  # 後段で入れる

    # ---------------- チーム全体 ----------------
    comp_all = [p for p in all_passes if p["completed"]]
    matrix = collections.Counter((p["sender"], p["receiver"]) for p in comp_all)
    senders = collections.Counter(p["sender"] for p in comp_all)
    receivers = collections.Counter(p["receiver"] for p in comp_all)
    attempts_by = collections.Counter(p["sender"] for p in all_passes)
    players = sorted({p["sender"] for p in all_passes} |
                     {p["receiver"] for p in all_passes},
                     key=lambda s: -senders.get(s, 0))
    team = dict(
        attempts=len(all_passes), completed=len(comp_all),
        success_pct=pct(len(comp_all), len(all_passes)),
        dir_completed=dict(collections.Counter(p["direction"] for p in comp_all)),
        players=[dict(name=pl,
                      attempts=attempts_by.get(pl, 0),
                      completed=senders.get(pl, 0),
                      success_pct=pct(senders.get(pl, 0), attempts_by.get(pl, 0)),
                      received=receivers.get(pl, 0),
                      top_receivers=[dict(name=r, n=n) for r, n in
                                     collections.Counter(
                                         {k[1]: v for k, v in matrix.items()
                                          if k[0] == pl}).most_common(3)],
                      top_senders=[dict(name=s, n=n) for s, n in
                                   collections.Counter(
                                       {k[0]: v for k, v in matrix.items()
                                        if k[1] == pl}).most_common(3)])
                 for pl in players],
        matrix={f"{s}→{r}": n for (s, r), n in matrix.most_common()},
        top_pairs=[dict(pair=f"{s}→{r}", n=n)
                   for (s, r), n in matrix.most_common(20)],
        avg_start={pl: dict(lx=med([p["lx"] for p in comp_all if p["sender"] == pl]),
                            ay=med([p["ay"] for p in comp_all if p["sender"] == pl]))
                   for pl in players})

    out = dict(
        scope=dict(matches=9, per_match=per_match,
                   definition=("ノジマのパス試行（種別7/8/10/11、スローイン除外、"
                               "セットプレー除外区間を除くオープンプレー）。"
                               "完了=種別7。方向は前進量±2m（T-10と同一）。"
                               "距離帯はショート<15m/ミドル15-30m/ロング>30m。")),
        tomoe=dict(summary=tomoe_summary, by_receiver=by_recv,
                   passes_to_tomoe=dict(to_tomoe.most_common()),
                   detail=tomoe_detail),
        team=team,
        all_completed=[p for p in comp_all])
    (BASE / "passmap-tomoe-team-2026-12-12.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("attempts", len(all_passes), "completed", len(comp_all),
          "tomoe attempts", len(tom), "tomoe completed", len(tom_c))


def rate(k, n):
    return dict(k=k, n=n, pct=pct(k, n)) if n else None


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""FORMAT.md第9節15〜17項の関数移行（2026-12-11承認束7、Q-010）の照合。

やり方: 原典の測定スクリプト3本をそのまま読み、移行した定義の箇所だけを
fmlens_metrics.py の関数へ文字列差し替えして（差し替え箇所は各1件である
ことを assert）再実行し、既存JSONと全件比べる。抽出・集計の残りは原典の
ままなので、不一致0件なら「関数の移行で数字が1つも動いていない」ことを
意味する。既存JSONは上書きしない（再実行の出力は /tmp）。

- 15 起点側分母: t20-origin-denominator-2026-12-11.py の予測部品の手前
  まで（抽出・再現照合・分母・被覆）を再実行し、denominators 全表
  （主743本／対照2,320本、種類別・チーム別・試合チーム別）・diagnostics・
  sensitivity・coverage_of_426・records_main 743本の全フィールドを照合。
  予測モデルと図は定義関数の下流なので回さない。
- 16 GK配球: t12-30-40m-audit-2026-12-11.py を全実行し、出力JSON全体
  （all_rows 807件・帯別表等）を照合。あわせて gk_band_table が既存の
  population_by_band の必須併記分と合うことも確かめる。
- 17 軌跡終点: trajectory-endpoint-audit-2026-12-11.py を全実行し、
  出力JSON全体（11,535件の種別別集計等）を照合。traj_end_meaning の
  分類が第9節17の実測（10/15/24だけ3m超がまとまって出る）と合うことも
  既存JSONで確かめる。

使い方: python3 fmlens_metrics_migration_check-2026-12-11.py [15|16|17 ...]
引数なしで全部。9試合の .fmlens を3回読むため数分かかる。
"""
import collections
import contextlib
import io
import json
import pathlib
import re
import sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as FM  # noqa: E402

BAD = []


def patch(src, old, new, label):
    assert src.count(old) == 1, f"{label}: 差し替え箇所が{src.count(old)}件（1件のはず）"
    return src.replace(old, new)


def drop_def(src, name, replacement):
    """def name(...) から次の空行2つ＋定義の手前までを replacement へ替える。"""
    pat = re.compile(rf"\ndef {name}\(.*?\n(?=\ndef |\nclass |\n[A-Za-z_])", re.S)
    out, n = pat.subn("\n" + replacement + "\n", src, count=1)
    assert n == 1, f"def {name} が見つからない"
    return out


def run(src, filename):
    g = {"__file__": str(BASE / filename), "__name__": "migration_check"}
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(compile(src, filename + "(移行関数へ差し替え)", "exec"), g)
    return g, buf.getvalue()


def compare(label, new, old, path=""):
    """入れ子を全件比べ、不一致を BAD へ（数値は等号。-0.0 == 0.0）。"""
    if isinstance(old, dict) and isinstance(new, dict):
        if set(new) != set(old):
            BAD.append(f"{label}{path}: キー差 {sorted(set(new) ^ set(old))[:6]}")
        for k in set(new) & set(old):
            compare(label, new[k], old[k], f"{path}.{k}")
    elif isinstance(old, list) and isinstance(new, list):
        if len(new) != len(old):
            BAD.append(f"{label}{path}: 件数 {len(new)} != {len(old)}")
        for i, (a, b) in enumerate(zip(new, old)):
            compare(label, a, b, f"{path}[{i}]")
    elif new != old:
        BAD.append(f"{label}{path}: {new!r} != {old!r}")


def check15():
    src = (BASE / "t20-origin-denominator-2026-12-11.py").read_text(encoding="utf-8")
    src, sep, _ = src.partition(
        "\n# ---------------------------------------------------------------- 予測の部品\n")
    assert sep
    src = patch(src, "from fmlens_metrics import goal_angle_deg  # noqa: E402\n",
                "from fmlens_metrics import goal_angle_deg  # noqa: E402\n"
                "import fmlens_metrics as FM  # noqa: E402\n", "15 import")
    src = patch(src, "DEPTH_MAX, CAND_W, DEF_W = 40.0, 6.0, 3.0\n"
                     'OUT4 = ("エリア到達・受け手あり", "エリア到達・受け手なし", '
                     '"手前で味方に通った", "手前未完了")\n',
                "DEPTH_MAX, CAND_W, DEF_W = (FM.ORIGIN_DEPTH_MAX, FM.ORIGIN_CAND_W,\n"
                "                            FM.ORIGIN_DEF_W)\n"
                "OUT4 = FM.OUTCOME4\n", "15 固定値")
    src = drop_def(src, "ray_box", "ray_box = FM.ray_box")
    src = patch(src,
                "            stops = [x for x in (k_box, first_shot) if x is not None]\n"
                "            stop = min(stops) if stops else ob + 1\n",
                "            stop = FM.pre_entry_stop(k_box, first_shot, ob)\n",
                "15 打ち切り")
    src = patch(src,
                "                    if d >= 0.5:\n"
                "                        direction = ((tx - klx) / d, (ty - kay) / d, None)\n",
                "                    _cd = FM.chord_direction(klx, kay, tx, ty)\n"
                "                    direction = (_cd[0], _cd[1], None) if _cd else None\n",
                "15 弦の方向")
    src = patch(src,
                "                        vx, vy = s[\"lx\"] - klx, s[\"ay\"] - kay\n"
                "                        t = vx * dx + vy * dy\n"
                "                        perp = abs(vx * dy - vy * dx)\n",
                "                        t, perp = FM.ray_projection(klx, kay, dx, dy,\n"
                "                                                    s[\"lx\"], s[\"ay\"])\n",
                "15 味方の射影")
    src = patch(src,
                "                        vx, vy = p[\"lx\"] - klx, p[\"ay\"] - kay\n"
                "                        t = vx * dx + vy * dy\n"
                "                        r[\"_defs_ray\"].append(dict(pid=p[\"pid\"], t_m=round(t, 2),\n"
                "                                                   perp_m=round(abs(vx * dy - vy * dx), 2)))\n",
                "                        t, perp = FM.ray_projection(klx, kay, dx, dy,\n"
                "                                                    p[\"lx\"], p[\"ay\"])\n"
                "                        r[\"_defs_ray\"].append(dict(pid=p[\"pid\"], t_m=round(t, 2),\n"
                "                                                   perp_m=round(perp, 2)))\n",
                "15 守備者の射影")
    src = patch(src,
                "                    cand = [s for s in r[\"_mates_ray\"]\n"
                "                            if 3 <= s[\"t_m\"] <= t_out + 5 and s[\"perp_m\"] <= CAND_W]\n"
                "                    cand.sort(key=lambda s: (s[\"perp_m\"], s[\"t_m\"]))\n"
                "                    on_ray = [s for s in r[\"_defs_ray\"] if 2 <= s[\"t_m\"] <= t_in]\n",
                "                    cand = FM.origin_candidates(r[\"_mates_ray\"], t_out, CAND_W)\n"
                "                    on_ray = FM.defenders_toward_box(r[\"_defs_ray\"], t_in)\n",
                "15 候補と守備者")
    src = patch(src,
                "                comp_k = M.by_tick.get(e[\"completionTick\"])\n"
                "                if comp_k is None or not (0 < e[\"completionTick\"] - e[\"tick\"] <= 32):\n"
                "                    diag[\"完了フレーム異常（8秒までで代用）\"] += 1\n"
                "                    comp_k = i\n"
                "                    while (comp_k + 1 < len(F) and comp_k + 1 <= i + 32\n"
                "                           and F[comp_k + 1][\"per\"] == F[i][\"per\"]):\n"
                "                        comp_k += 1\n",
                "                comp_k, _ab = FM.supply_flight_end(\n"
                "                    i, M.by_tick.get(e[\"completionTick\"]), e[\"completionTick\"],\n"
                "                    e[\"tick\"], len(F), lambda k: F[k][\"per\"])\n"
                "                if _ab:\n"
                "                    diag[\"完了フレーム異常（8秒までで代用）\"] += 1\n",
                "15 飛行の終わり")
    src = patch(src,
                "                r[\"outcome4\"] = (OUT4[0] if r[\"reached_box\"] and r[\"has_receiver\"] else\n"
                "                                 OUT4[1] if r[\"reached_box\"] else\n"
                "                                 OUT4[2] if r[\"has_receiver\"] else OUT4[3])\n",
                "                r[\"outcome4\"] = FM.outcome4(r[\"reached_box\"], r[\"has_receiver\"])\n",
                "15 結末4区分")
    src = patch(src,
                "outside = [r for r in supplies if not r[\"kick_in_box\"]]\n"
                "D0 = [r for r in outside if r[\"kick_depth_m\"] <= DEPTH_MAX]          # 対照（起点のみ）\n"
                "D1 = [r for r in D0 if r[\"ray_hits_box\"]]                             # 主（狙い代理）\n",
                "_den = FM.origin_denominators(supplies, DEPTH_MAX)\n"
                "outside, D0, D1 = _den[\"outside\"], _den[\"control\"], _den[\"main\"]\n",
                "15 分母")
    g, log = run(src, "t20-origin-denominator-2026-12-11.py")
    old = json.loads((BASE / "t20-origin-denominator-2026-12-11.json")
                     .read_text(encoding="utf-8"))
    supplies, D0, D1, summ, by = g["supplies"], g["D0"], g["D1"], g["summ"], g["by"]
    denominators = dict(
        対照_起点のみ=summ(D0), 主_狙い代理=summ(D1),
        主_種類別=by(D1, lambda r: r["kind"], ["パス", "クロス"]),
        対照_種類別=by(D0, lambda r: r["kind"], ["パス", "クロス"]),
        主_チーム別=by(D1, lambda r: r["team"], ["ノジマ", "相手"]),
        対照_チーム別=by(D0, lambda r: r["team"], ["ノジマ", "相手"]),
        主_試合チーム別={f"{d}・{t}": summ([r for r in D1
                                            if r["date"] == d and r["team"] == t])
                         for d in sorted({r["date"] for r in D1})
                         for t in ("ノジマ", "相手")})
    diagnostics = dict(
        g["diag"], at_risk_supplies=len(supplies),
        kick_in_box=sum(r["kick_in_box"] for r in supplies),
        direction_unknown_D0=sum(not r["direction_known"] for r in D0),
        frame_direction_unknown_D0=sum(r["direction_lag_frames"] is None for r in D0),
        traj_end_in_box_D1=sum(bool(r["traj_end_in_box"]) for r in D1),
        traj_end_in_box_D0=sum(bool(r["traj_end_in_box"]) for r in D0),
        direction_lag_D0=dict(collections.Counter(
            str(r["direction_lag_frames"]) for r in D0)),
        ray_misses_D0=sum(r["direction_known"] and not r["ray_hits_box"] for r in D0),
        reached_only_beyond_goalline_D1=sum(
            r["reached_only_beyond_goalline"] for r in D1),
        crosses_D0_not_aimed=sum(r["kind"] == "クロス" and not r["ray_hits_box"]
                                 for r in D0),
        crosses_D0=sum(r["kind"] == "クロス" for r in D0))
    fields = list(old["records_main"][0])
    compare("15 denominators", denominators, old["denominators"])
    compare("15 diagnostics", diagnostics, old["diagnostics"])
    compare("15 sensitivity", {k: summ(v) for k, v in g["SENS"].items()},
            old["sensitivity"])
    compare("15 coverage", dict(g["coverage"]),
            old["reproduction"]["coverage_of_426"])
    compare("15 records_main", [{k: r.get(k) for k in fields} for r in D1],
            old["records_main"])
    print(f"15 起点側分母: 土台{len(supplies)}本・対照{len(D0)}本・主{len(D1)}本、"
          f"denominators全表・diagnostics・感度3版・被覆426・"
          f"records_main {len(D1)}本×{len(fields)}フィールドを照合"
          f"（原典の再現照合: {[l for l in log.splitlines() if 'REPRO' in l]}）")


def check16():
    src = (BASE / "t12-30-40m-audit-2026-12-11.py").read_text(encoding="utf-8")
    src = patch(src, 'BANDS = ["30m未満", "30〜40m", "40〜50m", "50m以上"]\n',
                "BANDS = list(FM.GK_BANDS)\n", "16 帯")
    src = drop_def(src, "band_of", "band_of = FM.gk_distance_band")
    src = patch(src,
                "                r.update(dist=round(dist, 2), band=band_of(dist),\n"
                "                         fwd=round(eay - say, 2), lat=round(abs(elx - slx), 2),\n"
                "                         start_lx=round(slx, 2), start_ay=round(say, 2),\n"
                "                         end_lx=round(elx, 2), end_ay=round(eay, 2),\n"
                "                         end_lane=FM.lane_of(elx), end_third=FM.third_of(eay, M.halfL),\n",
                "                r.update(FM.gk_distribution_metrics((slx, say), (elx, eay),\n"
                "                                                     M.halfL),\n"
                "                         start_lx=round(slx, 2), start_ay=round(say, 2),\n"
                "                         end_lx=round(elx, 2), end_ay=round(eay, 2),\n",
                "16 配球の量")
    out_path = "/tmp/fmlens-migration-t12.json"
    src = patch(src, '(BASE / "t12-30-40m-audit-2026-12-11.json")',
                f'pathlib.Path("{out_path}")', "16 出力先")
    run(src, "t12-30-40m-audit-2026-12-11.py")
    new = json.loads(pathlib.Path(out_path).read_text(encoding="utf-8"))
    old = json.loads((BASE / "t12-30-40m-audit-2026-12-11.json")
                     .read_text(encoding="utf-8"))
    compare("16 JSON全体", new, old)
    # gk_band_table（必須併記分の最小形）が既存の帯別表と合うか
    pop = [r for r in old["all_rows"] if r["in_population"]]
    table = FM.gk_band_table(pop)
    for b, v in table.items():
        o = old["population_by_band"][b]
        compare(f"16 gk_band_table {b}", v,
                {k: o[k] for k in ("n", "completed", "dist_med", "fwd_med",
                                   "lat_med", "end_lane", "end_third")})
    print(f"16 GK配球: 出力JSON全体（all_rows {len(old['all_rows'])}件・帯別"
          f"{ {b: v['n'] for b, v in old['population_by_band'].items()} }・"
          f"30〜40m {len(old['target_rows'])}本明細等）と gk_band_table を照合")


def check17():
    src = (BASE / "trajectory-endpoint-audit-2026-12-11.py").read_text(encoding="utf-8")
    src = patch(src, "sys.path.insert(0, str(BASE))\n",
                "sys.path.insert(0, str(BASE))\nimport fmlens_metrics as FM  # noqa: E402\n",
                "17 import")
    src = drop_def(src, "seg_dist", "seg_dist = FM.seg_dist")
    src = patch(src,
                "        comp = M.by_tick.get(e[\"completionTick\"])\n"
                "        comp_ok = comp is not None and 0 < e[\"completionTick\"] - e[\"tick\"] <= 32 and F[comp][\"per\"] == per\n"
                "        j = comp if comp_ok else i\n"
                "        if not comp_ok:\n"
                "            while j + 1 < len(F) and F[j+1][\"per\"] == per and F[j+1][\"dt\"] - F[i][\"dt\"] <= 32:\n"
                "                j += 1\n"
                "        start = M.conv(per, e[\"traj\"][0][0], e[\"traj\"][0][1])\n"
                "        end = M.conv(per, e[\"traj\"][-1][0], e[\"traj\"][-1][1])\n"
                "        j_comp = j\n"
                "        if comp_ok:  # ボール表示の1〜2フレーム遅れの補正\n"
                "            while j < min(j_comp + 4, len(F)-1) and F[j+1][\"per\"] == per:\n"
                "                j += 1\n",
                "        j, j_comp, comp_ok = FM.trajectory_endpoint_window(\n"
                "            i, M.by_tick.get(e[\"completionTick\"]), e[\"completionTick\"],\n"
                "            e[\"tick\"], len(F), lambda k: F[k][\"per\"], lambda k: F[k][\"dt\"])\n"
                "        start = M.conv(per, e[\"traj\"][0][0], e[\"traj\"][0][1])\n"
                "        end = M.conv(per, e[\"traj\"][-1][0], e[\"traj\"][-1][1])\n",
                "17 照合窓")
    src = patch(src,
                "        cands = [(seg_dist(end, ball[k], ball[k+1]), k) for k in range(len(ball)-1)]\n"
                "        (min_d, closest, _t), k_min = min(cands, key=lambda x: x[0][0])\n"
                "        ball_c = ball[:max(2, j_comp - i + 1)]\n"
                "        min_d_comp = min(seg_dist(end, ball_c[k], ball_c[k+1])[0]\n"
                "                         for k in range(len(ball_c)-1))\n"
                "        vx, vy = end[0]-start[0], end[1]-start[1]\n"
                "        L = math.hypot(vx, vy)\n"
                "        b_end = closest\n"
                "        prog = ((b_end[0]-start[0])*vx + (b_end[1]-start[1])*vy) / (L*L) if L else None\n"
                "        lat = abs((b_end[0]-start[0])*vy - (b_end[1]-start[1])*vx) / L if L else None\n",
                "        ball_c = ball[:max(2, j_comp - i + 1)]\n"
                "        _g = FM.trajectory_endpoint_geometry(ball, ball_c, start, end)\n"
                "        min_d, closest, k_min = (_g[\"min_ball_dist_m\"], _g[\"closest\"],\n"
                "                                 _g[\"k_min\"])\n"
                "        min_d_comp, L = _g[\"min_dist_at_completion_m\"], _g[\"chord_m\"]\n"
                "        prog, lat = _g[\"progress\"], _g[\"lateral_m\"]\n",
                "17 幾何")
    out_path = "/tmp/fmlens-migration-traj.json"
    src = patch(src, 'path = BASE / "trajectory-endpoint-audit-2026-12-11.json"',
                f'path = pathlib.Path("{out_path}")', "17 出力先")
    run(src, "trajectory-endpoint-audit-2026-12-11.py")
    new = json.loads(pathlib.Path(out_path).read_text(encoding="utf-8"))
    old = json.loads((BASE / "trajectory-endpoint-audit-2026-12-11.json")
                     .read_text(encoding="utf-8"))
    compare("17 JSON全体", new, old)
    # 分類と実測の整合: 3m超がまとまって出るのは 10/15/24 だけか
    far = {int(t): (v["over_3m"], v["n"]) for t, v in old["by_type"].items()}
    for t, (o, n) in sorted(far.items()):
        mixed = FM.traj_end_meaning(t).startswith("未実現")
        if mixed != (t in FM.TRAJ_END_MIXED_TYPES):
            BAD.append(f"17 分類 種別{t}")
        if mixed and o == 0:
            BAD.append(f"17 種別{t}は混ざりの分類なのに3m超0件")
        if not mixed and n and o / n > 0.05:
            BAD.append(f"17 種別{t}は実現近似の分類なのに3m超 {o}/{n}")
    print(f"17 軌跡終点: 出力JSON全体（{old['structure']['n']}件・種別別"
          f"{len(old['by_type'])}種別等）を照合。3m超は "
          + "、".join(f"種別{t} {o}/{n}" for t, (o, n) in sorted(far.items()) if o))


if __name__ == "__main__":
    todo = sys.argv[1:] or ["15", "16", "17"]
    for k in todo:
        {"15": check15, "16": check16, "17": check17}[k]()
    if BAD:
        print(f"不一致 {len(BAD)}件")
        for b in BAD[:30]:
            print(" -", b)
        sys.exit(1)
    print("不一致 0件")

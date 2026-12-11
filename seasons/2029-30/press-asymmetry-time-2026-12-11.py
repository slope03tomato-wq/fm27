#!/usr/bin/env python3
"""Q-047 75〜84分の後方の非対称 (2026-12-11夜, ノエル)

問い: Q-027 (night-zone-scan-2026-12-11) の自陣サード起点・完了パスの
10秒以内喪失の非対称 (ノジマ229/1,171本19.6% 対 相手509/1,699本30.0%) に
時間帯層を足し、F-13の芯75〜84分 (被xG1.078/90で全帯最重) で非対称自体が
弱るのか、保たれたまま抜けた先だけが重いのかを切り分ける
(night-cross-check-2026-12-11 組2の未測定の穴)。

事前の置き方 (結果を見る前に固定した部分):
- 再抽出しない。Q-027のパス行明細9,778行 (minute列あり) の完了・遷移先あり
  のみを使い、スコア状態と交代は substitutions-canonical-2026-12-11.json
  (得点時刻・交代投入明細) から結合する。露出 (実時間) はF-13再検証JSON。
- 時間帯はF-13と揃える: 15分帯 (0〜15/15〜30/30〜45/45〜60/60〜75/75分以降)
  ＋芯75〜84分・84分以降。84分は相手交代の空白から置いた事後の境であり、
  帯自体がF-13由来の事後である。発見標本 (同じ9試合) の切り直しなので
  判定はせず、層の記述と母数まで。
- 非対称の差 = 相手の喪失率 − ノジマの喪失率 (ポイント。正=相手の後方保持が
  続かない向き)。ファイナルサード側 (と参考にミドルサード) を同じ帯で併記。
- 分母は帯ごとに明記。両側どちらか50本未満のセルは small=True とし判定に
  使わない。10秒窓は同じ保持局面のパス同士で重なるため、パスの本数は
  独立な観測数ではない (信頼区間は出さず、試合を1つ抜いた幅で代用する)。
- 感度: ベレーザ除外 / スコア状態 (ノジマ基準、パス時点) / 交代後か
  (出し手が交代投入選手か、プレス側の投入人数、プレス側の直近交代から
  5分以内か) / 試合別と試合を1つ抜いた幅 / 構成 (起点の縦位置・パス長・
  最寄り相手距離・サードの動き)。決定C維持 (記録と検証のみ)。
"""
import json
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIDES = ["ノジマ", "相手"]
BANDS15 = [("0〜15分", 0, 15), ("15〜30分", 15, 30), ("30〜45分", 30, 45),
           ("45〜60分", 45, 60), ("60〜75分", 60, 75), ("75分以降", 75, 999)]
CORE = [("75分より前", 0, 75), ("75〜84分", 75, 84), ("84分以降", 84, 999),
        ("75分以降", 75, 999)]
THIRDS = ["自陣サード", "ミドルサード", "ファイナルサード"]


def band_of(m, bands):
    for name, a, b in bands:
        if a <= m < b:
            return name
    return None


def load_rows():
    zone = json.loads((HERE / "night-zone-scan-2026-12-11.json").read_text())
    subs = json.loads((HERE / "substitutions-canonical-2026-12-11.json").read_text())
    rows = []
    for p in zone["passes"]:
        if not (p["completed"] and p.get("third1")):
            continue
        m = subs["matches"][p["date"]]
        t = p["minute"]
        diff = sum(1 if g["team"] == "ノジマ" else -1
                   for g in m["goals"] if g["minute"] <= t)
        score = "リード" if diff > 0 else "ビハインド" if diff < 0 else "同点"
        other = "相手" if p["side"] == "ノジマ" else "ノジマ"
        own, press = m["teams"][p["side"]], m["teams"][other]
        own_sub_pids = {e["pid"] for e in own["entries"]}
        last_press = [w["minute"] for w in press["windows"] if w["minute"] <= t]
        r = dict(p)
        r.update(
            band15=band_of(t, BANDS15),
            epoch="75分より前" if t < 75 else "75〜84分" if t < 84 else "84分以降",
            score_nojima=score, score_diff_nojima=diff,
            passer_is_sub=p["passer_id"] in own_sub_pids,
            receiver_is_sub=p["receiver_id"] in own_sub_pids,
            own_subs_entered=sum(e["minute"] <= t for e in own["entries"]),
            pressing_subs_entered=sum(e["minute"] <= t for e in press["entries"]),
            min_since_pressing_sub=round(t - max(last_press), 1) if last_press else None,
        )
        rows.append(r)
    return rows, zone


def cell(rows):
    n, k = len(rows), sum(r["loss_10s"] for r in rows)
    return {"n": n, "loss": k, "pct": round(100 * k / n, 1) if n else None}


def contrast(rows):
    """両軍のセルと非対称の差 (相手−ノジマ)。"""
    c = {s: cell([r for r in rows if r["side"] == s]) for s in SIDES}
    c["diff_pp_opp_minus_nojima"] = (
        round(c["相手"]["pct"] - c["ノジマ"]["pct"], 1)
        if c["相手"]["n"] and c["ノジマ"]["n"] else None)
    c["small"] = min(c[s]["n"] for s in SIDES) < 50
    return c


def table(rows, third, bands, key=None):
    out = {}
    for name, a, b in bands:
        out[name] = contrast([r for r in rows if r["third0"] == third
                              and a <= r["minute"] < b])
    return out


def main():
    rows, zone = load_rows()
    f13 = json.loads((HERE / "recheck-2026-12-11-night-f13.json").read_text())
    exposure = {k: v["actual_minutes"]
                for k, v in f13["tables"]["bands15"]["opp"].items()}
    exposure.update({k: v["actual_minutes"]
                     for k, v in f13["tables"]["core"]["opp"].items()
                     if k in ("75〜84分", "84分以降")})
    exposure["75分より前"] = round(sum(
        exposure[b] for b in ("0〜15分", "15〜30分", "30〜45分", "45〜60分",
                              "60〜75分")), 1)

    own = [r for r in rows if r["third0"] == "自陣サード"]
    checks = {
        "Q-027再現_自陣サード全体": contrast(own),
        "期待": "ノジマ229/1,171本19.6% 対 相手509/1,699本30.0% (差+10.4)",
        "完了_遷移先あり行数": len(rows),
        "minute欠け": sum(r["minute"] is None for r in rows),
    }

    tables = {th: {"bands15": table(rows, th, BANDS15),
                   "core": table(rows, th, CORE),
                   "core_no_beleza": table([r for r in rows if not r["beleza"]],
                                           th, CORE),
                   "bands15_no_beleza": table([r for r in rows if not r["beleza"]],
                                              th, BANDS15)}
              for th in THIRDS}

    # 量: 完了パスの実時間あたり (F-13の露出。45〜60分帯の実時間の膨らみ込み)
    volume = {}
    for th in THIRDS:
        volume[th] = {}
        for name, a, b in BANDS15 + [c for c in CORE if c[0] != "75分以降"]:
            mins = exposure[name]
            volume[th][name] = {"actual_minutes": mins} | {
                s: {"n": (n := sum(r["side"] == s and r["third0"] == th
                                   and a <= r["minute"] < b for r in rows)),
                    "per90": round(90 * n / mins, 1)} for s in SIDES}

    epochs = [("75分より前", 0, 75), ("75〜84分", 75, 84),
              ("84分以降", 84, 999), ("75分以降", 75, 999)]

    def by_epoch(subset_rows, groups):
        return {g: {name: contrast([r for r in subset_rows[g]
                                    if a <= r["minute"] < b])
                    for name, a, b in epochs} for g in groups}

    score_sens = by_epoch(
        {s: [r for r in own if r["score_nojima"] == s]
         for s in ("リード", "同点", "ビハインド")},
        ("リード", "同点", "ビハインド"))

    sub_sens = {
        "出し手": by_epoch(
            {"先発": [r for r in own if not r["passer_is_sub"]],
             "交代投入": [r for r in own if r["passer_is_sub"]]},
            ("先発", "交代投入")),
        "プレス側の投入人数": by_epoch(
            {"0〜2人": [r for r in own if r["pressing_subs_entered"] <= 2],
             "3人以上": [r for r in own if r["pressing_subs_entered"] >= 3]},
            ("0〜2人", "3人以上")),
        "プレス側の直近交代から": by_epoch(
            {"5分以内": [r for r in own if r["min_since_pressing_sub"] is not None
                         and r["min_since_pressing_sub"] <= 5],
             "5分超または交代前": [r for r in own
                                    if r["min_since_pressing_sub"] is None
                                    or r["min_since_pressing_sub"] > 5]},
            ("5分以内", "5分超または交代前")),
    }

    score_no_beleza = by_epoch(
        {s: [r for r in own if not r["beleza"] and r["score_nojima"] == s]
         for s in ("リード", "同点")}, ("リード", "同点"))
    # 事後感度: 75分の境だけの絵か (境を70分・80分へずらす)
    boundary = {}
    for cut in (70, 75, 80):
        boundary[f"{cut}分境"] = {
            "前": contrast([r for r in own if r["minute"] < cut]),
            "以降": contrast([r for r in own if r["minute"] >= cut])}

    dates = sorted({r["date"] for r in rows})
    per_match = {}
    for d in dates:
        rr = [r for r in own if r["date"] == d]
        per_match[d] = {"opponent": rr[0]["opponent"], "beleza": rr[0]["beleza"]} | {
            name: contrast([r for r in rr if a <= r["minute"] < b])
            for name, a, b in epochs}
    lomo = {}
    for name, a, b in epochs:
        vals = {}
        for d in dates:
            c = contrast([r for r in own if r["date"] != d and a <= r["minute"] < b])
            vals[d] = c["diff_pp_opp_minus_nojima"]
        lomo[name] = {"diff_range": [min(vals.values()), max(vals.values())],
                      "by_dropped_match": vals}

    composition = {}
    for name, a, b in epochs:
        composition[name] = {}
        for s in SIDES:
            rr = [r for r in own if r["side"] == s and a <= r["minute"] < b]
            composition[name][s] = {
                "n": len(rr),
                "起点縦位置ay0中央値m": round(statistics.median(r["ay0"] for r in rr), 1),
                "パス長中央値m": round(statistics.median(r["pass_m"] for r in rr), 1),
                "最寄り相手中央値m": round(statistics.median(r["nearest_def_m"] for r in rr), 1),
                "最寄り相手6m以内": f"{sum(r['nearest_def_m']<=6 for r in rr)}/{len(rr)}本",
                "前のサードへ": f"{sum(r['third_move']=='前のサードへ' for r in rr)}/{len(rr)}本",
                "スコア内訳_ノジマ基準": {x: sum(r["score_nojima"] == x for r in rr)
                                          for x in ("リード", "同点", "ビハインド")},
                "出し手が交代投入": f"{sum(r['passer_is_sub'] for r in rr)}/{len(rr)}本",
                "プレス側投入人数中央値": statistics.median(
                    r["pressing_subs_entered"] for r in rr),
            }

    out = {
        "title": "Q-047 75〜84分の後方の非対称: Q-027のパス明細に時間帯層を足す",
        "definitions": {
            "source": "night-zone-scan-2026-12-11.json passes 9,778行 (minute列あり、"
                      "再抽出なし) の完了・遷移先あり。スコアと交代は "
                      "substitutions-canonical-2026-12-11.json、露出はF-13再検証JSON",
            "metric": "自陣サード起点の完了パスの10秒以内喪失 (保持表示の交代、"
                      "FORMAT第9節3の補助物差し)。差=相手−ノジマ (ポイント)",
            "bands": "F-13と同じ15分帯＋芯75〜84分・84分以降。84分は事後の境、"
                     "帯自体がF-13由来の事後。同じ9試合の発見標本の切り直しで、"
                     "判定でなく層の記述と母数まで",
            "small": "両側どちらか50本未満のセルは small=True。判定に使わない",
            "dependence": "10秒窓は同じ保持局面のパス同士で重なり、本数は独立な"
                          "観測数ではない。信頼区間は出さず試合を1つ抜いた幅を併記",
            "score": "ノジマ基準、パス時点 (得点時刻<=パス時刻)。ビハインドは"
                     "2029-10-20ベレーザ戦のみという交絡はF-14と同じ",
            "subs": "出し手が交代投入選手か / プレス側 (相手パスのときはノジマ) の"
                    "投入済み人数 / プレス側の直近交代機会からの分",
        },
        "checks": checks, "tables": tables, "volume_per90": volume,
        "score_sensitivity_own_third": score_sens,
        "score_sensitivity_no_beleza_own_third": score_no_beleza,
        "boundary_sensitivity_posthoc_own_third": boundary,
        "substitution_sensitivity_own_third": sub_sens,
        "per_match_own_third": per_match, "leave_one_match_out_own_third": lomo,
        "composition_own_third": composition,
        "rows": rows,
    }
    (HERE / "press-asymmetry-time-2026-12-11.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1))
    make_figure(tables)
    print(json.dumps({k: out[k] for k in out if k != "rows"},
                     ensure_ascii=False, indent=1))


def make_figure(tables):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
        if Path(p).exists():
            font_manager.fontManager.addfont(p)
            plt.rcParams["font.family"] = "Noto Sans CJK JP"
    # 表示帯: 15分帯の75分以降を芯2帯に割った7帯
    labels = ["0〜15分", "15〜30分", "30〜45分", "45〜60分", "60〜75分",
              "75〜84分", "84分以降"]
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.6), sharey=False)
    for ax, th, title in ((axes[0], "自陣サード",
                           "自陣サード起点: 完了パスの10秒以内喪失"),
                          (axes[1], "ファイナルサード",
                           "ファイナルサード起点 (併記)")):
        cells = [tables[th]["bands15"][b] if b in tables[th]["bands15"]
                 else tables[th]["core"][b] for b in labels]
        x = range(len(labels))
        for s, col, mk in (("ノジマ", "#0b6e4f", "o"), ("相手", "#b03a2e", "s")):
            ax.plot(x, [c[s]["pct"] for c in cells], marker=mk, color=col,
                    lw=2, label=s)
            for i, c in enumerate(cells):
                ax.annotate(f"{c[s]['pct']:.1f}\n{c[s]['loss']}/{c[s]['n']}",
                            (i, c[s]["pct"]), textcoords="offset points",
                            xytext=(0, 10 if s == "相手" else -26),
                            ha="center", fontsize=7.5, color=col)
        ax.axvspan(4.5, 5.5, color="#f2c14e", alpha=0.25)
        ax.text(5, ax.get_ylim()[1], " F-13の芯", fontsize=8, va="top")
        ax.set_xticks(list(x)); ax.set_xticklabels(labels, fontsize=9)
        ax.set_title(title, fontsize=11); ax.grid(alpha=0.25); ax.legend(fontsize=9)
        ax.set_ylabel("10秒以内喪失 (%)")
        lo = min(c[s]["pct"] for c in cells for s in SIDES)
        hi = max(c[s]["pct"] for c in cells for s in SIDES)
        ax.set_ylim(lo - 9, hi + 9)
    fig.suptitle("後方の非対称は合算では75分以降に消える (9試合・オープンプレー・"
                 "発見標本の切り直し、判定なし)", fontsize=12)
    fig.tight_layout()
    fig.savefig(HERE / "press-asymmetry-time-2026-12-11.png", dpi=170)


if __name__ == "__main__":
    main()

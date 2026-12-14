#!/usr/bin/env python3
"""項目5・6 現象タイトル構成化に伴う再検証（2026-12-09）。
既存 wide-to-central-and-regain-distribution-analysis.py の extract() を再利用し、
仮説判定に必要な追加層別のみを計算する。定義は既存スクリプト冒頭docstringと同一。
出力: phenomenon-05-06-recheck.json（同フォルダ）
"""
import collections, importlib.util, json, pathlib, statistics, sys
BASE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    "wc", BASE / "wide-to-central-and-regain-distribution-analysis.py")
wc = importlib.util.module_from_spec(spec); spec.loader.exec_module(wc)
B = wc.B

def rr(rows, hit="shot"):
    return wc.rate_row(rows, hit)
def grp(rows, fn, hit="shot"):
    g = collections.defaultdict(list)
    for r in rows: g[str(fn(r))].append(r)
    return {k: rr(v, hit) for k, v in sorted(g.items())}
def med(rows, k):
    v = [r[k] for r in rows if r.get(k) is not None]
    return round(statistics.median(v), 2) if v else None
def share(rows, fn):
    return dict(n=len(rows), hit=sum(1 for r in rows if fn(r)),
                rate_pct=wc.pct(sum(1 for r in rows if fn(r)), len(rows)))

def main():
    entries, regains, ft_passes, all_shots = [], [], [], []
    for m in B.collect_matches():
        e, r, p, s = wc.extract(m)
        entries += e; regains += r; ft_passes += p; all_shots += s
        print(m["date"], m["opponent"], len(e), len(r))
    out = {"note": "定義は wide-to-central-and-regain-distribution-analysis.py 冒頭docstringと同一。9試合、ベレーザ除外は感度。"}

    # ---------- 項目5 ----------
    wf = [r for r in regains if r["first_dir"]]
    def aybin(r):
        a = r["regain_ay"]
        return "ay<-42" if a < -42 else "-42〜-17" if a < -17 else "-17〜0" if a < 0 else "0〜17" if a <= 17 else "17<ay"
    def score(r): return "リード" if r["score_diff"] > 0 else "同点" if r["score_diff"] == 0 else "ビハインド"
    p5 = {}
    for label, rows in [("全9試合", wf), ("ベレーザ除外7試合", [r for r in wf if not r["beleza"]])]:
        p5[label] = dict(
            by_aybin_x_dir={b: grp([r for r in rows if aybin(r) == b], lambda r: r["first_dir"])
                            for b in ["ay<-42", "-42〜-17", "-17〜0", "0〜17", "17<ay"]},
            by_lane_x_dir={l: grp([r for r in rows if r["regain_lane"] == l], lambda r: r["first_dir"])
                           for l in ["ワイド", "ハーフスペース", "中央"]},
            by_score_x_dir={s: grp([r for r in rows if score(r) == s], lambda r: r["first_dir"])
                            for s in ["リード", "同点", "ビハインド"]},
            by_dir_detail={d: dict(
                n=len([r for r in rows if r["first_dir"] == d]),
                shot=rr([r for r in rows if r["first_dir"] == d]),
                xg_per_poss=round(sum(r["xg"] for r in rows if r["first_dir"] == d) /
                                  max(1, len([r for r in rows if r["first_dir"] == d])), 3),
                median_regain_ay=med([r for r in rows if r["first_dir"] == d], "regain_ay"),
                median_opp_ahead=med([r for r in rows if r["first_dir"] == d], "opp_ahead"),
                median_mate_ahead=med([r for r in rows if r["first_dir"] == d], "mate_ahead"),
                median_dur_sec=med([r for r in rows if r["first_dir"] == d], "dur_sec"),
                median_sec_to_first=med([r for r in rows if r["first_dir"] == d], "sec_to_first"),
                first_completed=share([r for r in rows if r["first_dir"] == d], lambda r: r["first_completed"]),
                first_widens=share([r for r in rows if r["first_dir"] == d], lambda r: r["first_widens"]),
                first_centralizes=share([r for r in rows if r["first_dir"] == d], lambda r: r["first_centralizes"]),
                first_end_lane=dict(collections.Counter(r["first_end_lane"] for r in rows if r["first_dir"] == d)),
                reached_ft=share([r for r in rows if r["first_dir"] == d], lambda r: r["reached_ft"]),
                shot15=rr([r for r in rows if r["first_dir"] == d], "shot15"),
            ) for d in ["後ろ", "横", "前"]},
            back_second_dir_shot=grp([r for r in rows if r["first_dir"] == "後ろ" and r["second_dir"]],
                                     lambda r: r["second_dir"]),
            back_widens_shot=grp([r for r in rows if r["first_dir"] == "後ろ"],
                                 lambda r: "幅を開く(5m超外側)" if r["first_widens"] else "幅を開かない"),
            fwd_widens_shot=grp([r for r in rows if r["first_dir"] == "前"],
                                lambda r: "幅を開く(5m超外側)" if r["first_widens"] else "幅を開かない"),
        )
    p5["試合別_後ろ対前"] = {
        f'{d}': {dir_: rr([r for r in wf if r["date"] == d and r["first_dir"] == dir_])
                 for dir_ in ["後ろ", "前"]}
        for d in sorted({r["date"] for r in wf})}
    p5["1本目なし"] = rr([r for r in regains if not r["first_dir"]])
    p5["奪取全体"] = rr(regains)
    out["phenomenon05"] = p5

    # ---------- 項目6 ----------
    cent = [r for r in entries if r["centralize"]]
    p6 = {}
    for label, rows in [("全9試合", entries), ("ベレーザ除外7試合", [r for r in entries if not r["beleza"]])]:
        p6[label] = dict(
            entries=len(rows),
            shot_any_in_poss=share(rows, lambda r: r["shot"]),
            shot_after_entry=share(rows, lambda r: r["shot_after_entry"]),
            by_lane_started={l: {k: rr([r for r in rows if r["entry_lane"] == l and
                                        r["started_in_ft"] == (k == "開始時到達済み")], "shot_after_entry")
                                 for k in ["運んで入った", "開始時到達済み"]}
                             for l in ["ワイド", "ハーフスペース", "中央"]},
            by_lane_from_regain={l: grp([r for r in rows if r["entry_lane"] == l],
                                        lambda r: "奪取起点" if r["entry_from_regain"] else "その他起点",
                                        "shot_after_entry")
                                 for l in ["ワイド", "ハーフスペース", "中央"]},
            by_lane_score={l: grp([r for r in rows if r["entry_lane"] == l], score, "shot_after_entry")
                           for l in ["ワイド", "ハーフスペース", "中央"]},
            by_lane_detail={l: dict(
                n=len([r for r in rows if r["entry_lane"] == l]),
                median_entry_ay=med([r for r in rows if r["entry_lane"] == l], "entry_ay"),
                median_abs_entry_lx=round(statistics.median(
                    [abs(r["entry_lx"]) for r in rows if r["entry_lane"] == l]), 2),
                median_dur_sec=med([r for r in rows if r["entry_lane"] == l], "dur_sec"),
                xg_per_entry=round(sum(r["xg"] for r in rows if r["entry_lane"] == l) /
                                   max(1, len([r for r in rows if r["entry_lane"] == l])), 3),
                xg_per_shot_poss=round(sum(r["xg"] for r in rows if r["entry_lane"] == l and r["shot_after_entry"]) /
                                       max(1, sum(1 for r in rows if r["entry_lane"] == l and r["shot_after_entry"])), 3),
                central_shot=share([r for r in rows if r["entry_lane"] == l],
                                   lambda r: r["first_shot_lane"] == "中央"),
                median_sec_to_central_shot=med([r for r in rows if r["entry_lane"] == l and
                                                r["first_shot_lane"] == "中央"], "sec_entry_to_shot"),
                median_passes_to_central_shot=med([r for r in rows if r["entry_lane"] == l and
                                                   r["first_shot_lane"] == "中央"], "passes_entry_to_shot"),
            ) for l in ["ワイド", "ハーフスペース", "中央"]},
        )
    p6["中央化手段別xG"] = {m: dict(n=len([r for r in cent if r["centralize"]["means"] == m]),
                                   xg=round(sum(r["xg"] for r in cent if r["centralize"]["means"] == m), 2),
                                   median_sec=med([r for r in cent if r["centralize"]["means"] == m],
                                                  "sec_entry_to_shot"))
                            for m in sorted({r["centralize"]["means"] for r in cent})}
    p6["FT発パス開始レーン別"] = {
        l: dict(n=len([r for r in ft_passes if r["start_lane"] == l]),
                end_lane=dict(collections.Counter(r["end_lane"] for r in ft_passes if r["start_lane"] == l)),
                lateral_ge10=share([r for r in ft_passes if r["start_lane"] == l],
                                   lambda r: r["lateral_m"] >= 10),
                lateral_ge15=share([r for r in ft_passes if r["start_lane"] == l],
                                   lambda r: r["lateral_m"] >= 15))
        for l in ["ワイド", "ハーフスペース", "中央"]}
    p6["全シュート"] = dict(total=len(all_shots),
                            lane=dict(collections.Counter(r["lane"] for r in all_shots)))
    out["phenomenon06"] = p6
    dest = BASE / "phenomenon-05-06-recheck.json"
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print("wrote", dest)
    print(json.dumps(out, ensure_ascii=False, indent=1)[:12000])

if __name__ == "__main__":
    main()

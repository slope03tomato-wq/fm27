#!/usr/bin/env python3
"""Q-1262 F-05レポート修正のための再集計（2026-12-20夜ルーティン）。

目的は3つで、定義はすべて既存の正本のまま変えない:
1. U-05 §2（向き×方向表）へ「パス成功率」を足すための集計。
   成功の定義: 1本目のイベント種別が7（完了パス）であること。
   クロス（種別12/13/15/16）は種別7にならないため成功に数えない。
   既存集計 phenomenon-05／wide-to-central-and-regain-distribution と同じ
   物差し（first_completed = (type == 7)）。スローインは1本目の母数から
   既存定義どおり除外済み。
2. 即時／非即時の分離集計。物差しは「最初のボールイベントから1本目まで
   の秒数」= sec_to_first - wait_to_first_ball_s。線引きは結果（シュート
   率・xG）を見る前に、時間分布だけから固定する（本スクリプトは分布を
   先に出力し、閾値は分布の形から決めた値を定数として置く）。
3. プレゼン版の図（パスの方向）の材料。

抽出は bundle-a-f05-new3-2026-12-18.py の extract をそのまま使い、
出力項目に first_type／first_completed を足すだけ（抽出条件は不変）。
再現ゲート: 発見標本 854/713/141・後ろ181横102前430、新規3試合
302/244/58、主範囲（ay<=0・向き判明）発見581／新規187 を assert する。
"""
import collections, importlib.util, inspect, json, pathlib, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


BA = _load("bundle_a_f05", BASE / "bundle-a-f05-new3-2026-12-18.py")

# extract のソースへ first_type / first_completed の2項目だけを足す
_src = inspect.getsource(BA.extract)
_old = 'first_is_cross=bool(first and first["type"] in M.CROSS_TYPES),'
_new = (_old + '\n            first_type=first["type"] if first else None,'
        '\n            first_completed=bool(first and first["type"] == 7),')
assert _old in _src
exec(compile(_src.replace(_old, _new), "extract_patched", "exec"), BA.__dict__)
extract = BA.extract
D, B = BA.D, BA.B

BASELINE = {"2029-08-26", "2029-09-01", "2029-09-16", "2029-09-22",
            "2029-09-26", "2029-10-07", "2029-10-13", "2029-10-20",
            "2029-10-24"}
NEW3 = {"2029-10-27", "2029-10-31", "2029-11-03"}


def pct(n, d):
    return round(100 * n / d, 1) if d else None


def seg_full(r):
    """局面全体（窓なし）の結果。U-05 §2表の物差し。"""
    sh = r["shots"]
    return dict(has_shot=bool(sh), shots_n=len(sh),
                xg=round(sum(x["xg"] for x in sh), 4))


def seg_win(r, w=30):
    sh = [x for x in r["shots"] if x["sec"] <= w]
    return dict(has_shot=bool(sh), shots_n=len(sh),
                xg=round(sum(x["xg"] for x in sh), 4))


def table_by(rows, keyfn):
    groups = collections.defaultdict(list)
    for r in rows:
        groups[keyfn(r)].append(r)
    out = {}
    for k, v in sorted(groups.items(), key=lambda kv: str(kv[0])):
        comp = sum(r["first_completed"] for r in v if r["first_dir"])
        n_first = sum(1 for r in v if r["first_dir"])
        full = [seg_full(r) for r in v]
        out[str(k)] = dict(
            n=len(v), n_with_first=n_first,
            pass_completed=comp,
            pass_success_pct=pct(comp, n_first),
            shot_seg_pct=pct(sum(f["has_shot"] for f in full), len(v)),
            shots_n=sum(f["shots_n"] for f in full),
            xg_sum=round(sum(f["xg"] for f in full), 3),
            xg_per_seg=round(sum(f["xg"] for f in full) / len(v), 4) if v else None,
            xg_per_shot=round(sum(f["xg"] for f in full) / sum(f["shots_n"] for f in full), 3)
            if sum(f["shots_n"] for f in full) else None,
            reached_ft_pct=pct(sum(r["reached_ft"] for r in v), len(v)))
    return out


def win_table(rows, w=30):
    groups = collections.defaultdict(list)
    for r in rows:
        groups[r["bundle"]].append(r)
    out = {}
    for k, v in groups.items():
        ms = [seg_win(r, w) for r in v]
        comp = sum(r["first_completed"] for r in v)
        out[k] = dict(n=len(v), pass_completed=comp,
                      pass_success_pct=pct(comp, len(v)),
                      shot_seg_pct=pct(sum(m["has_shot"] for m in ms), len(v)),
                      shot_segs=int(sum(m["has_shot"] for m in ms)),
                      shots_n=sum(m["shots_n"] for m in ms),
                      xg_sum=round(sum(m["xg"] for m in ms), 3),
                      xg_per_seg=round(sum(m["xg"] for m in ms) / len(v), 4))
    return out


def main():
    rows = []
    for m in sorted(B.collect_matches(), key=lambda m: m["date"]):
        d = D.load(m, {})
        rows += extract(d, d["nojima"], "ノジマ")
        print(m["date"], m["opponent"], flush=True)
    base = [r for r in rows if r["date"] in BASELINE]
    new = [r for r in rows if r["date"] in NEW3]
    wf = [r for r in base if r["first_dir"]]
    assert (len(base), len(wf), len(base) - len(wf)) == (854, 713, 141)
    assert dict(collections.Counter(r["first_dir"] for r in wf)) == \
        {"後ろ": 181, "横": 102, "前": 430}
    assert (len(new), sum(1 for r in new if r["first_dir"])) == (302, 244)
    main_base = [r for r in wf if r["regain_ay"] <= 0 and r["winner_facing"] != "不明"]
    main_new = [r for r in new if r["first_dir"] and r["regain_ay"] <= 0
                and r["winner_facing"] != "不明"]
    assert len(main_base) == 581 and len(main_new) == 187, (len(main_base), len(main_new))

    out = {"definition": {
        "pass_success": "1本目のイベント種別が7（完了パス）。クロスは種別7に"
                        "ならないため成功に数えない（phenomenon-05と同一）",
        "immediacy_measure": "最初のボールイベントから1本目までの秒数 "
                             "(sec_to_first - wait_to_first_ball_s)"}}

    # --- 1. §2表（向き×方向、局面全体）+ パス成功率: 発見標本 ---
    out["sec2_facing_x_dir"] = table_by(
        wf, lambda r: (r["winner_facing"], r["first_dir"]))
    out["sec2_no_first_ref"] = table_by(
        [r for r in base if not r["first_dir"]], lambda r: "1本目なし")
    out["sec2_dir_totals"] = table_by(wf, lambda r: r["first_dir"])

    # --- 2. 即時/非即時: まず時間分布だけを出す（結果は見ない） ---
    def gap(r):
        if r["sec_to_first"] is None or r["wait_to_first_ball_s"] is None:
            return None
        return round(r["sec_to_first"] - r["wait_to_first_ball_s"], 2)

    for label, pop in (("発見標本・主範囲581", main_base),
                       ("新規3試合・主範囲187", main_new)):
        gs = sorted(g for g in (gap(r) for r in pop) if g is not None)
        out.setdefault("gap_distribution", {})[label] = dict(
            n=len(gs), min=gs[0], max=gs[-1],
            p25=gs[len(gs) // 4], median=statistics.median(gs),
            p75=gs[3 * len(gs) // 4], p90=gs[int(len(gs) * 0.9)],
            le_1s=pct(sum(g <= 1 for g in gs), len(gs)),
            le_2s=pct(sum(g <= 2 for g in gs), len(gs)),
            le_3s=pct(sum(g <= 3 for g in gs), len(gs)),
            le_5s=pct(sum(g <= 5 for g in gs), len(gs)),
            le_10s=pct(sum(g <= 10 for g in gs), len(gs)),
            hist={b: sum(g <= g2 for g in gs) for b, g2 in
                  (("〜0.5秒", 0.5), ("〜1秒", 1), ("〜2秒", 2), ("〜3秒", 3),
                   ("〜5秒", 5), ("〜10秒", 10), ("10秒超", 1e9))})
    (BASE / "f05-q1262-recalc-2026-12-20.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out["gap_distribution"], ensure_ascii=False, indent=1))
    print("GAP-DISTRIBUTION-ONLY (threshold not yet applied)")


if __name__ == "__main__":
    main()

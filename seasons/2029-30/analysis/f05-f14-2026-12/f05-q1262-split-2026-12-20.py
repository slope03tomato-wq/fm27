#!/usr/bin/env python3
"""Q-1262 第2段: 即時／非即時の分離集計と図の材料（2026-12-20）。

線引きの固定（結果を見る前に、時間分布だけで決めた）:
- 物差しは「最初のボールイベントから1本目までの秒数」
  (sec_to_first - wait_to_first_ball_s)。
- 分布（f05-q1262-recalc-2026-12-20.py の出力）: 発見標本・主範囲581局面
  では中央値・75%点とも0秒、2秒以内に95.0%が収まり、それを超える裾は
  疎（3秒超17局面・10秒超7局面）。新規3試合・主範囲187局面でも2秒以内
  95.2%と同形。
- よって **即時 = 2秒以内／非即時 = 2秒超** と固定する。この固定の後に
  初めて結果（シュート率・xG）を区分別に集計する。
"""
import collections, importlib.util, inspect, json, pathlib, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


BA = _load("bundle_a_f05", BASE / "bundle-a-f05-new3-2026-12-18.py")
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
THRESH = 2.0


def pct(n, d):
    return round(100 * n / d, 1) if d else None


def agg(rows, w=30):
    if not rows:
        return dict(n=0)
    if w is None:
        ms = [(bool(r["shots"]), sum(x["xg"] for x in r["shots"]),
               len(r["shots"])) for r in rows]
    else:
        ms = [(bool([x for x in r["shots"] if x["sec"] <= w]),
               sum(x["xg"] for x in r["shots"] if x["sec"] <= w),
               len([x for x in r["shots"] if x["sec"] <= w])) for r in rows]
    comp = sum(r["first_completed"] for r in rows)
    return dict(n=len(rows), pass_completed=comp,
                pass_success_pct=pct(comp, len(rows)),
                shot_segs=int(sum(a for a, _, _ in ms)),
                shot_seg_pct=pct(sum(a for a, _, _ in ms), len(rows)),
                shots_n=sum(c for _, _, c in ms),
                xg_sum=round(sum(b for _, b, _ in ms), 3),
                xg_per_seg=round(sum(b for _, b, _ in ms) / len(rows), 4))


def gap(r):
    if r["sec_to_first"] is None or r["wait_to_first_ball_s"] is None:
        return None
    return round(r["sec_to_first"] - r["wait_to_first_ball_s"], 2)


def split_table(main):
    out = {}
    for imm_label, pred in (("即時（2秒以内）", lambda g: g is not None and g <= THRESH),
                            ("非即時（2秒超）", lambda g: g is not None and g > THRESH)):
        sub = [r for r in main if pred(gap(r))]
        out[imm_label] = dict(
            total=agg(sub), total_full=agg(sub, None),
            by_bundle={b: agg([r for r in sub if r["bundle"] == b])
                       for b in ("確保（後ろ・横）", "前")},
            by_bundle_full={b: agg([r for r in sub if r["bundle"] == b], None)
                            for b in ("確保（後ろ・横）", "前")},
            by_dir={d: agg([r for r in sub if r["first_dir"] == d])
                    for d in ("後ろ", "横", "前")})
    out["全体"] = dict(total=agg(main), total_full=agg(main, None),
                       by_bundle={b: agg([r for r in main if r["bundle"] == b])
                                  for b in ("確保（後ろ・横）", "前")},
                       by_dir={d: agg([r for r in main if r["first_dir"] == d])
                               for d in ("後ろ", "横", "前")})
    return out


def main():
    rows = []
    for m in sorted(B.collect_matches(), key=lambda m: m["date"]):
        d = D.load(m, {})
        rows += extract(d, d["nojima"], "ノジマ")
        print(m["date"], flush=True)
    base = [r for r in rows if r["date"] in BASELINE]
    new = [r for r in rows if r["date"] in NEW3]
    wf = [r for r in base if r["first_dir"]]
    assert (len(base), len(wf)) == (854, 713)
    assert (len(new), sum(1 for r in new if r["first_dir"])) == (302, 244)
    main_base = [r for r in wf if r["regain_ay"] <= 0 and r["winner_facing"] != "不明"]
    main_new = [r for r in new if r["first_dir"] and r["regain_ay"] <= 0
                and r["winner_facing"] != "不明"]
    assert (len(main_base), len(main_new)) == (581, 187)
    out = dict(threshold_s=THRESH,
               measure="sec_to_first - wait_to_first_ball_s",
               discovery_main=split_table(main_base),
               new3_main=split_table(main_new))
    (BASE / "f05-q1262-split-2026-12-20.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

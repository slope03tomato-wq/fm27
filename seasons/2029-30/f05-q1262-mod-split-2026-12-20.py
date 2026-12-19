#!/usr/bin/env python3
"""Q-1262 物差し注記の内訳: 新規3試合を mod適用の有無で分けた主表（2026-12-20）。

新規3試合のうちセレッソ戦（2029-11-03、実施2026-12-15）だけが
RealFootball 1.1.0 適用下で、仙台・千葉はバニラ。反転がバニラ2試合
だけでも出るかを確認するため、bundle-a-f05-new3-2026-12-18.json の
局面明細（保存済み）を、同スクリプトの raw / standardized で再集計する
（抽出の再実行なし。標準化の畳み方は同スクリプトの事前固定どおり）。
"""
import importlib.util, json, pathlib, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
s = importlib.util.spec_from_file_location("ba", BASE / "bundle-a-f05-new3-2026-12-18.py")
ba = importlib.util.module_from_spec(s)
s.loader.exec_module(ba)

segs = json.loads((BASE / "bundle-a-f05-new3-2026-12-18.json").read_text(encoding="utf-8"))["segments"]
out = {}
for label, dates in (("仙台+千葉（バニラ2試合）", {"2029-10-27", "2029-10-31"}),
                     ("セレッソのみ（RealFootball適用）", {"2029-11-03"})):
    rows = [r for r in segs if r["date"] in dates]
    wf = [r for r in rows if r["first_dir"]]
    main = [r for r in wf if r["regain_ay"] <= 0 and r["winner_facing"] != "不明"]
    std = ba.standardized(main, 30)
    std.pop("_covered", None)
    out[label] = dict(regains=len(rows), main_n=len(main),
                      raw_30s={b: ba.raw([r for r in main if r["bundle"] == b], 30)
                               for b in ("確保（後ろ・横）", "前")},
                      standardized_30s=std)
(BASE / "f05-q1262-mod-split-2026-12-20.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=1))

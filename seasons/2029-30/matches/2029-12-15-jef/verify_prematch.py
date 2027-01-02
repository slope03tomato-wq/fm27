#!/usr/bin/env python3
"""検証ゲート: 提出前に実行し、不合格なら共有しない。"""
import pathlib, re, sys, xml.etree.ElementTree as ET
base = pathlib.Path(__file__).resolve().parent
def read(n):
    p = base / n
    return p.read_text(encoding="utf-8") if p.exists() else ""
checks = []
def check(name, ok, detail=""):
    checks.append((name, bool(ok), detail))

pres = read("jef-2029-12-15-presentation.md")
script = read("jef-2029-12-15-script.md")
claim = read("jef-claim-ledger.md"); data = read("jef-data-ledger.md")
asset = read("jef-asset-ledger.md"); prio = read("jef-priority-b-judgment.md")
fmt = read("prematch-presentation-format.md")

for n,t in [("presentation",pres),("script",script),("claim-ledger",claim),("data-ledger",data),("asset-ledger",asset),("priority-b",prio)]:
    check(f"file:{n}", len(t)>0, f"{len(t.encode())}B")

slides = re.findall(r"^## スライド(\d+)", pres, re.M)
check("slides:19", slides == [str(i) for i in range(1,20)], ",".join(slides))
check("match-info", "皇后杯5回戦" in pres and "中立地" in pres and "クラシエカップ" not in pres)
forbidden = ["補足実測","定型図表","別分母","分母＝","残り候補の筆頭","セーブ抽出","fmlens","測定なし","未確定","同定未了","推測で置かない","判定は検証ポイントで"]
body = pres
script_body = script.split("## 付録A")[0]
hits = [w for w in forbidden if w in body or w in script_body]
check("forbidden-words:0", not hits, ",".join(hits))
check("potential-ability:absent", "潜在能力" not in pres and "潜在能力" not in script_body)
claim_ids = sorted(set(re.findall(r"\bC\d\d\b", claim)))
check("claim-ids", claim_ids == [f"C{i:02d}" for i in range(1,14)], ",".join(claim_ids))
check("claim-ids-in-presentation", all(f"主張{c}" in pres for c in claim_ids))
data_ids = sorted(set(re.findall(r"\bD\d\d\b", data)))
check("data-ids", data_ids == [f"D{i:02d}" for i in range(1,19)], ",".join(data_ids))
check("evidence-table", "付録G" in script and all(c in script.split("付録G")[1] for c in claim_ids))
check("priority-b-rows", all(f"| U{i} |" in prio for i in range(1,9)))
check("layout-spec", "レイアウト数値仕様" in fmt and "図の数値仕様" in fmt)
svgs = sorted(base.glob("*.svg"))
bad=[]
for s in svgs:
    try: ET.parse(s)
    except Exception as e: bad.append(s.name)
    t=s.read_text(encoding="utf-8",errors="ignore")
    if any(w in t for w in forbidden): bad.append(s.name+":forbidden")
check("svg-xml", not bad and len(svgs)>=8, f"{len(svgs)} files "+",".join(bad))
check("confidence-present", pres.count("自信度")>=6, str(pres.count("自信度")))

failed=[c for c in checks if not c[1]]
lines=["# 千葉戦 検証ゲート結果（2027-01-02）","",
 f"判定: {'合格' if not failed else '不合格'}（{len(checks)-len(failed)}/{len(checks)}項目）","",
 "| 項目 | 判定 | 詳細 |","|---|---|---|"]
for n,ok,d in checks:
    lines.append(f"| {n} | {'合格' if ok else '不合格'} | {d} |")
lines += ["","残る部分合格（統括側の実物が必要）: 19枚レンダリング目視突合、実ロゴ差込、選手写真差込、戦術指示の正式名称・現在設定値のゲーム画面照合、締め生成画の生成・保存。"]
(base/"jef-verification-gate-result.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
print("\n".join(lines))
sys.exit(1 if failed else 0)

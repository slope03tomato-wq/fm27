# ナレッジシート経験値の関連度検索（ECC Instincts再現、2026-12-15。スクリプト名は据え置き）
# 使い方:
#   python3 experience-stock-search.py --items T-12,TI-07 --phases ビルドアップ,GK配球 \
#       --players Kitahara,Iwasaki,Otake --zones 自陣,ミドルサード --keywords GK配球,フリー受領,50m
# ルール（正本 templates/knowledge-sheet.md 第4節）:
#   - 信頼度0.7以上だけを思い出し対象にする（未満は候補から外し、件数だけ報告する）
#   - 関連度 = 項目一致×3 + 選手一致×2 + 局面一致×2 + ゾーン一致×1.5 + キーワード一致×1
#     （キーワードは部分一致も0.5で数える）。同点は信頼度の高い順
#   - 出力は関連度順に最大6件
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
WEIGHTS = {"items": 3.0, "players": 2.0, "phases": 2.0, "zones": 1.5, "keywords": 1.0}

def split(s):
    return [x.strip() for x in (s or "").split(",") if x.strip()]

def score(entry, query):
    t = entry["triggers"]
    total, detail = 0.0, {}
    for field, w in WEIGHTS.items():
        q = query.get(field, [])
        if not q:
            continue
        hits = 0.0
        for qv in q:
            if field == "keywords":
                if any(qv in kw or kw in qv for kw in t["keywords"]):
                    hits += 1.0
                elif any(qv in entry["title"] or qv in entry["body"] for _ in [0]):
                    hits += 0.5
            elif qv in t[field]:
                hits += 1.0
        if hits:
            detail[field] = hits
            total += hits * w
    return total, detail

def main():
    ap = argparse.ArgumentParser()
    for f in WEIGHTS:
        ap.add_argument(f"--{f}", default="")
    ap.add_argument("--min-confidence", type=float, default=0.7)
    ap.add_argument("--max", type=int, default=6)
    a = ap.parse_args()
    query = {f: split(getattr(a, f)) for f in WEIGHTS}
    with open(os.path.join(HERE, "experience-stock.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    entries = data["entries"]
    eligible = [e for e in entries if e["confidence"] >= a.min_confidence and e["status"] != "失効"]
    excluded_low = [e for e in entries if e["confidence"] < a.min_confidence]
    ranked = []
    for e in eligible:
        s, d = score(e, query)
        if s > 0:
            ranked.append((s, e["confidence"], e, d))
    ranked.sort(key=lambda x: (-x[0], -x[1], x[2]["id"]))
    print(f"登録 {len(entries)}件 / 思い出し対象（信頼度>={a.min_confidence}・有効） {len(eligible)}件"
          f" / 信頼度未満で除外 {len(excluded_low)}件 / 関連ヒット {len(ranked)}件 → 上位{a.max}件")
    for i, (s, c, e, d) in enumerate(ranked[:a.max], 1):
        det = "・".join(f"{k}×{v:g}" for k, v in d.items())
        print(f"{i}. [{e['id']}] 関連度{s:g} 信頼度{c:.2f} {e['title']}（一致: {det}）")
    if len(ranked) > a.max:
        rest = "、".join(f"{e['id']}({s:g})" for s, c, e, d in ranked[a.max:])
        print(f"   6件の外: {rest}")

if __name__ == "__main__":
    main()

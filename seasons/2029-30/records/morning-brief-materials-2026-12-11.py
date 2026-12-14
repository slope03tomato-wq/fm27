#!/usr/bin/env python3
"""06時連絡の骨格材料を機械集計する（Q-098）。

定義（事前固定）:
- 「今夜」= 2026-12-11 22:00 JST 以降に queue.json の done_at が入った件。
  22:00前の完了は数えない。継続件（Q-009等）の巡回は完了件数に入らない
  （release で戻るため）。この限界は本文に明記する。
- 優先順位別は queue.json の priority そのまま。月曜確認の件は行を作らない。
- 索引増減は analysis-data-index.json の今夜の audit 記録と現在の実数から。
  audit に数字が無い所は推測で埋めず、記録文をそのまま引く。
- 未検証考察の更新一覧は、今夜完了件の題名・詳細・結果に現れる F-/T-/TI- 番号で
  機械的に束ねたもの。判定が動いたかどうかはこの集計では決めない
  （各測定文書と承認束が正）。番号に触れない完了件は別枠に件数だけ出す。
- 成果品リンクは queue の result 文字列から files/ パスを抽出し、
  実在確認したものだけリンクにする。実在しない表記は欠けとして列挙する。

05:00 凍結後に再実行すれば数字が更新される。承認束自体は触らない。
決定C維持（戦術設定変更の試行・採用は含めない）。
"""
import json, re
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path

FILES = Path(__file__).resolve().parent
JST = timezone(timedelta(hours=9))
NIGHT_START = datetime(2026, 12, 11, 22, 0, tzinfo=JST)
SKIP = {"Q-025"}  # 月曜確認の件。今夜の連絡に行を作らない
PRI = {1: "①2D試合分析・新たな課題発見", 2: "②資料準備・データストック",
       3: "③自チームのパフォーマンス分析", 4: "④同リーグ他チームのスカウティング",
       5: "⑤資料整合確認", 6: "⑥補強分析", 7: "⑦トレンド・議論収集"}

def parse(s):
    try: return datetime.fromisoformat(s)
    except Exception: return None

def main():
    now = datetime.now(JST)
    q = json.loads((FILES / "continuous-background/queue.json").read_text())
    items = [i for i in q["items"] if i["id"] not in SKIP]
    done = [i for i in items if i["status"] == "done" and parse(i.get("done_at") or "")
            and parse(i["done_at"]) >= NIGHT_START]
    done.sort(key=lambda i: i["done_at"])
    before = [i for i in items if i["status"] == "done" and i not in done]
    rest = [i for i in items if i["status"] != "done"]
    by_pri = Counter(i["priority"] for i in done)

    idx = json.loads((FILES / "analysis-data-index.json").read_text())
    audits = [(k, v) for k, v in idx.items() if k.startswith("audit_2026_12_11_night")]

    # 未検証番号ごとの束ね
    by_id, no_id = defaultdict(list), []
    for i in done:
        ids = sorted(set(re.findall(r"\b(?:TI|F|T)-\d{2}\b", i["title"] + " " + (i.get("detail") or "") + " " + (i.get("result") or ""))))
        if ids:
            for x in ids: by_id[x].append(i)
        else: no_id.append(i)

    # 成果品パス抽出: files/xxx.md/.py/.json/.png 形式を展開
    links, missing = {}, []
    for i in done:
        for tok in re.findall(r"files/[A-Za-z0-9_./\-]+", i.get("result") or ""):
            tok = tok.rstrip("。、）)")
            paths = []
            tok = tok.rstrip("/")
            m = re.match(r"^(files/.+?)(\.[a-z]+)((?:/(?:\.[a-z]+|-[A-Za-z0-9\-]+\.[a-z]+))+)$", tok)
            if m:
                paths = [m.group(1) + m.group(2)] + [m.group(1) + e for e in m.group(3).split("/") if e]
            elif "/-" in tok or tok.endswith("/"):
                paths = [tok]
            else:
                paths = [tok]
            for p in paths:
                rel = p[len("files/"):]
                if (FILES / rel).exists(): links.setdefault(i["id"], []).append(rel)
                else: missing.append((i["id"], p))

    L = []
    A = L.append
    A("# 06時連絡の骨格材料（2026-12-11夜・機械集計）\n")
    A(f"集計時点: {now:%Y-%m-%d %H:%M} JST。生成は `morning-brief-materials-2026-12-11.py`"
      "（05:00凍結後に再実行すれば数字が更新される）。承認束自体は触っていない。"
      "**決定C維持**（戦術設定変更の試行・採用はどの件にも含めていない。記録と検証のみ）。\n")
    A("## 0. 05:00以降に埋める空欄（この材料では埋めない）\n")
    for s in ["プッシュ最終再集計（`push_plan.py` 最終実行1回の件数・容量・分割・未分類）",
              "使用量1行（06:00の `queue.py check` 1回。開始21%・天井28%・当日累計目標31%との判定）",
              "キュー完了件数・優先順位別実績の最終値と予測との差（下表を再実行で置き換える）",
              "変更ファイル一覧と議事録照合、`work-time-estimates.md` への今夜分の記録"]:
        A(f"- [ ] {s}")
    A("\n## 1. 今夜の完了件数\n")
    A(f"- **今夜（2026-12-11 22:00 JST以降に完了記録）: {len(done)}件**"
      f"（22:00前の完了{len(before)}件は数えていない）。")
    A("- 限界: 継続件の巡回（データストック索引の第1〜6巡等）は release で戻るため"
      "完了件数に入らない。件数は「閉じたキュー件数」であって作業量そのものではない。"
      "1件の大きさも均一でない（生フレーム再抽出つきの集計と文面案1枚が同じ1件）。")
    A("\n| 優先順位 | 完了 | 件 |\n|---|---|---|")
    for p in sorted(PRI):
        ids = "・".join(i["id"] for i in done if i["priority"] == p) or "—"
        A(f"| {PRI[p]} | {by_pri.get(p,0)}件 | {ids} |")
    A(f"\n残り（月曜確認の件を除く）: " + "、".join(
        f"{s} {n}件" for s, n in sorted(Counter(i['status'] for i in rest).items())) + "。\n")
    A("| 状態 | 件 | 題名 |\n|---|---|---|")
    for i in sorted(rest, key=lambda x: (x["status"], x["priority"], x["seq"])):
        A(f"| {i['status']} | {i['id']} P{i['priority']} | {i['title']} |")

    A("\n## 2. データストック索引の増減\n")
    A(f"- 現在: 未解決{len(idx['items'])}件、共通基盤{len(idx['common'])}項"
      "（`analysis-data-index.json` の実数）。")
    A("- 今夜の巡回記録（audit）の件数記述をそのまま引く。数字の無い巡は推測で埋めない:\n")
    for k, v in audits:
        bits = []
        if "before" in v: bits.append(f"前 {v['before']}")
        if "dedicated_row_detail" in v:
            bits.append(f"行明細{v['dedicated_row_detail']}件／表・集計のみ{v.get('table_or_aggregate_only')}件")
        for f in ("counts", "counts_unchanged"):
            if f in v: bits.append(str(v[f]))
        added = len(v.get("added", [])) + len(v.get("added_common", [])) + \
            sum(len(x) for x in v.get("added_items", {}).values())
        if added: bits.append(f"追加{added}束/項")
        A(f"- `{k}`: " + ("。".join(bits) if bits else "（件数記述なし）"))
    A("\n読み方: 行明細の欠けは今夜の早い巡でほぼ閉じ、残りは約束で出さない1件のみ。"
      "後半の増分は項目の欠け埋めでなく共通基盤（後方・クリア・クロス分母等の新規束）。"
      "索引が増えたことは判定が進んだことを意味しない。")

    A("\n## 3. 未検証項目の考察更新一覧（番号で機械的に束ねたもの）\n")
    A("判定・支持度が動いたかどうかはここでは決めない。各測定文書と承認束が正で、"
      "未承認の候補・提案を確定と読まない。1件が複数番号に触れる場合は両方に出る。\n")
    A("| 番号 | 触れた完了件 | 件名（短縮） |\n|---|---|---|")
    for x in sorted(by_id, key=lambda s: (s.split('-')[0], s)):
        A(f"| {x} | {len(by_id[x])}件 | " + "<br>".join(
            f"{i['id']} {i['title'][:44]}" for i in by_id[x]) + " |")
    A(f"\n番号に触れない完了件は{len(no_id)}件（基盤・再生・整合・材料・手順等）。"
      "番号表に無いことは無関係を意味しない（後方の量と変換の連なりは番号の外で育った）。")

    A("\nキューの短い結果文字列だけでは番号表が薄くなるため、索引側で"
      "「2026-12-11夜」の記述が入った未解決項目も機械的に並べる"
      "（状態文は索引が正。ここは冒頭だけ）:\n")
    A("| 番号 | 重要度 | 索引の状態（冒頭） |\n|---|---|---|")
    touched=[]
    for k,v in idx["items"].items():
        if "2026-12-11夜" in json.dumps(v,ensure_ascii=False):
            touched.append(k)
            A(f"| {k} | {v.get('imp','')} | {str(v.get('status',''))[:90]} |")
    A(f"\n今夜の記述が入った項目: {len(touched)}/{len(idx['items'])}件"
      f"（{'・'.join(touched)}）。入っていない項目が「触っていない」証明ではない"
      "（共通基盤側の束で材料が増えた項目がある）。")
    A("\n## 4. 成果品リンク一覧（完了件の結果文字列から抽出・実在確認済み）\n")
    A("提出でまず開くもの: [一枚図](night-summary-2026-12-11.png) ／ "
      "[場面再生の入口](night-scenes-2026-12-11.html) ／ "
      "[データストック索引](analysis-data-index.md)（実在は下の機械確認に含む）。\n")
    A("| 件 | 題名 | 成果品 |\n|---|---|---|")
    for i in done:
        ls = sorted(set(links.get(i["id"], [])))
        A(f"| {i['id']} | {i['title'][:50]} | " +
          (" ".join(f"[{Path(p).name}]({p})" for p in ls) if ls else "（結果文字列にパスなし）") + " |")
    total = sum(len(set(v)) for v in links.values())
    A(f"\n実在確認できた成果品パス: {total}件。結果文字列にパスが無い完了件: "
      f"{sum(1 for i in done if not links.get(i['id']))}件（束・手順・材料が別文書へ統合された件を含む。"
      "無いことと成果が無いことは別）。")
    if missing:
        A("\n実在しなかった表記（略記・統合先の可能性。05:00照合で確認）:\n")
        for cid, p in missing: A(f"- {cid}: `{p}`")
    else:
        A("\n実在しなかった表記: 0件。")

    A("\n## 5. 連絡の芯（数字は各文書が正。ここは並びだけ）\n")
    for s in [
        "手前で量と陣地を稼ぐ形は本物だが、稼ぎの大半は通常の作り直しに溶ける。変換は薄いが相手より薄くない。",
        "後方の非対称は全時間帯合算では固く、終盤はほぼ0の近辺（符号に意味を置かない）。中身は奪取でなく未完了パスとクリア等の量。",
        "浅いクリアの価値はプレスの成果でなくクロスが届いた後のこぼれ。クロス全体の分母ではシュートはほぼ完了クロスから。",
        "布陣は設定記録そのものが取れ、律速はOI当て先1点。指示の中身とコンディション値は未読でユーザー判断。",
        "仙台1試合で再判定に届く項目は0件。介入の見返りを測った項目は無く、現行が最適という証明でもない（決定Cの根拠はここ）。",
    ]: A(f"- {s}")
    A("\n言ってはいけない言い方は `night-wording-consistency-2026-12-11.md` と "
      "`night-cross-check-2-2026-12-11.md` を正とする（この材料に写して二重化しない）。")
    out = FILES / "morning-brief-materials-2026-12-11.md"
    out.write_text("\n".join(L) + "\n")
    print(f"done={len(done)} by_pri={dict(sorted(by_pri.items()))} rest={len(rest)} "
          f"common={len(idx['common'])} ids={len(by_id)} links={total} missing={len(missing)}")

if __name__ == "__main__":
    main()

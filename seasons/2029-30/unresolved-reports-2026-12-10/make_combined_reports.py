#!/usr/bin/env python3
"""未解決項目レポートの統合HTML/PDFを、現行MD正本の読み取り専用描画で生成する。

2026-12-11 夜ルーティン決定3・承認束17で新規作成。

- `make_unresolved_reports.py` は絶対に再実行しない（手作業で一体統合された
  正本が、T-12母数訂正を含めて巻き戻るため）。本スクリプトはMDを一切書き換えず、
  読み取り専用で束ねて描画するだけである。
- 対象の正は `index.md` の現行表（2026-12-11会議時点: 17件、A7・B8・C2）。
  表を機械的に読み、実ファイルと照合する（件数をコードに固定しない）。
  索引に無いMD（卒業済みのU-06/U-07/U-08/U-15、index.md自体、
  visualization-check-MUSE.md等）は統合に入れず、生成物冒頭に明記する。
  卒業済み項目の結論の正本は索引の卒業記録と各 resolved-*.md を参照。
- 体裁（CSS）は `make_individual_pdfs.py` の CSS 定数をASTで読み取って流用する
  （importすると個別PDF生成が走るため、実行せず定数だけを取り出す。二重実装回避）。
- 画像は単一ファイルHTMLの約束どおり base64 埋め込み。参照先が実在しなければ
  生成を失敗させる（欠けた図のまま出さない）。
- 入力の凍結: 2026-12-11 22:00会議時点の正本が対象で、同夜の測定成果は入れない
  （個別レポート本体への一体統合は06:00承認の後、という会議決定2が前提。
  本スクリプト自体は実行時点のMDをそのまま描画するので、再実行時は
  「今の正本でよいか」を実行者が確認すること）。

使い方: PYTHONPATH=~/.local/lib/python3.12/site-packages python3 make_combined_reports.py
  （このVMの通常python3はuser site無効で、markdown／weasyprintは上記にある。
  2026-12-11実測: markdown 3.11.4・weasyprint 70.0）
出力:   unresolved-reports-2026-12-10.html / .pdf （既存を置き換える。重複を作らない）
"""
import ast
import base64
import html as html_mod
import mimetypes
import pathlib
import re
import time
from collections import Counter

import markdown
from weasyprint import HTML

BASE = pathlib.Path(__file__).resolve().parent
OUT_HTML = BASE / "unresolved-reports-2026-12-10.html"
OUT_PDF = BASE / "unresolved-reports-2026-12-10.pdf"

# --- CSS: make_individual_pdfs.py の定数を実行せずに取り出す ---
def load_css() -> str:
    tree = ast.parse((BASE / "make_individual_pdfs.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "CSS" for t in node.targets
        ):
            return ast.literal_eval(node.value)
    raise SystemExit("make_individual_pdfs.py に CSS 定数が見つからない")

EXTRA_CSS = """
section.report { page-break-before: always; }
.cover-note { color: #44586a; font-size: 9.8pt; }
@media screen { body { max-width: 920px; margin: 0 auto; padding: 24px 18px; } }
"""

# --- 索引の現行表を読む: | ID | 分類 | 区分 | 現象 | 重要度 | [X.md](X.md) | ---
ROW = re.compile(
    r"^\|\s*(?P<id>[FT]-\d+(?:（旧U-\d+）)?)\s*\|.*\|\s*(?P<rank>[ABC])\s*\|"
    r"\s*\[(?P<file>[\w.-]+\.md)\]\((?P=file)\)\s*\|\s*$"
)

def read_index():
    items = []
    for line in (BASE / "index.md").read_text(encoding="utf-8").splitlines():
        m = ROW.match(line)
        if m:
            items.append(m.groupdict())
    if not items:
        raise SystemExit("index.md の現行表から1件も読めなかった（表の形が変わった可能性）")
    files = [i["file"] for i in items]
    if len(files) != len(set(files)):
        raise SystemExit(f"索引に重複ファイルがある: {files}")
    missing = [f for f in files if not (BASE / f).is_file()]
    if missing:
        raise SystemExit(f"索引にあるが実物が無い: {missing}")
    return items

IMG = re.compile(r'(!\[[^\]]*\]\()([^)\s]+)(\))')

def embed_images(md_text: str, source: str, seen: list) -> str:
    def repl(m):
        rel = m.group(2)
        if rel.startswith(("http://", "https://", "data:")):
            return m.group(0)
        path = (BASE / rel).resolve()
        if not path.is_file():
            raise SystemExit(f"{source}: 画像参照が実在しない: {rel}")
        mime = mimetypes.guess_type(path.name)[0] or "image/png"
        seen.append((source, rel, path.stat().st_size))
        b64 = base64.b64encode(path.read_bytes()).decode()
        return f"{m.group(1)}data:{mime};base64,{b64}{m.group(3)}"
    return IMG.sub(repl, md_text)

def main():
    t0 = time.time()
    items = read_index()
    ranks = Counter(i["rank"] for i in items)
    included = {i["file"] for i in items}
    excluded = sorted(p.name for p in BASE.glob("*.md") if p.name not in included)
    print(f"索引の現行件数: {len(items)}件 "
          f"(A{ranks['A']}・B{ranks['B']}・C{ranks['C']}) / 実物照合OK")
    print(f"統合に入れないMD: {excluded}")

    seen_images = []
    toc_rows = "\n".join(
        f'<tr><td>{html_mod.escape(i["id"])}</td><td>{i["rank"]}</td>'
        f'<td><a href="#{pathlib.Path(i["file"]).stem}">{i["file"]}</a></td></tr>'
        for i in items
    )
    cover = f"""<h1>未解決項目レポート（統合版）</h1>
<p>未解決項目シートの現行{len(items)}件（重要度 A{ranks['A']}・B{ranks['B']}・C{ranks['C']}）の
個別レポートを、索引 <code>index.md</code> の現行表の順に束ねたもの。
いずれも未解決の推論であり、シーズン中の戦術判断の根拠には使わない。決定C維持。</p>
<p class="cover-note">入力は2026-12-11 22:00会議時点で凍結したMD正本
（同夜の測定成果は未収載。個別レポート本体への一体統合は承認の後）。
索引に無いMDは統合に入れていない: {html_mod.escape('、'.join(excluded))}。
このうち卒業済み項目（T-06=U-06、T-07=U-07、T-08=U-08、F-15=U-15）は結論済み資料として
個別ファイルに残し、結論の正本は索引の卒業記録と各 resolved-*.md を参照する。
生成は <code>make_combined_reports.py</code>（MD読み取り専用の描画。
<code>make_unresolved_reports.py</code> の再実行は正本が巻き戻るため禁止）。</p>
<table><thead><tr><th>ID</th><th>重要度</th><th>レポート</th></tr></thead>
<tbody>{toc_rows}</tbody></table>"""

    sections = []
    for i in items:
        md_text = (BASE / i["file"]).read_text(encoding="utf-8")
        md_text = embed_images(md_text, i["file"], seen_images)
        body = markdown.markdown(md_text, extensions=["tables", "sane_lists"])
        sections.append(
            f'<section class="report" id="{pathlib.Path(i["file"]).stem}">{body}</section>'
        )

    doc = (f"<!DOCTYPE html><html lang='ja'><head><meta charset='utf-8'>"
           f"<title>未解決項目レポート（統合版）</title>"
           f"<style>{load_css()}{EXTRA_CSS}</style></head><body>"
           f"{cover}{''.join(sections)}</body></html>")
    OUT_HTML.write_text(doc, encoding="utf-8")
    t_html = time.time() - t0
    print(f"HTML: {OUT_HTML.name} {OUT_HTML.stat().st_size:,} bytes / {t_html:.1f}秒")
    print(f"埋め込み画像: {len(seen_images)}件（全件実在確認済み、"
          f"元PNG合計 {sum(s for _,_,s in seen_images):,} bytes）")
    for src, rel, size in seen_images:
        print(f"  img {src} -> {rel} ({size:,} B)")

    t1 = time.time()
    HTML(string=doc, base_url=str(BASE)).write_pdf(str(OUT_PDF))
    print(f"PDF: {OUT_PDF.name} {OUT_PDF.stat().st_size:,} bytes / "
          f"描画 {time.time()-t1:.1f}秒 / 合計 {time.time()-t0:.1f}秒")

if __name__ == "__main__":
    main()

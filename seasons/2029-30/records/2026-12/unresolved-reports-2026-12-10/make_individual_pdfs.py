#!/usr/bin/env python3
"""未検証レポート U-01〜U-19 を個別PDF化する（ユーザー指示 2026-12-10）。

未検証リスト自体はMDのまま。各レポート単体のPDFを pdf/ 配下へ出力する。
体裁はWEリーグ風（深ネイビー #0B2535／スチールブルー #8597B2／ミュートゴールド #C49363）、
印刷向けに白背景。図は visuals/ のPNGをそのまま埋め込む。
"""
import pathlib
import sys

import markdown
from weasyprint import HTML

BASE = pathlib.Path(__file__).resolve().parent
OUT = BASE / "pdf"
OUT.mkdir(exist_ok=True)

CSS = """
@page {
  size: A4;
  margin: 18mm 16mm 20mm 16mm;
  @bottom-center { content: "未検証レポート " counter(page) " / " counter(pages);
                   font-size: 8pt; color: #8597B2; }
}
body { font-family: "Noto Sans CJK JP", sans-serif; color: #1a2a36; font-size: 10.5pt; line-height: 1.65; }
h1 { color: #0B2535; font-size: 17pt; line-height: 1.4; border-bottom: 3px solid #C49363; padding-bottom: 6px; }
h2 { color: #0B2535; font-size: 13pt; border-left: 5px solid #C49363; padding-left: 8px; margin-top: 1.2em; }
h3 { color: #0B2535; font-size: 11.5pt; }
table { border-collapse: collapse; width: 100%; margin: 0.8em 0; font-size: 9.8pt; }
th { background: #0B2535; color: #EAF0F5; padding: 5px 8px; text-align: left; }
td { border-bottom: 1px solid #8597B2; padding: 5px 8px; vertical-align: top; }
img { max-width: 100%; }
strong { color: #0B2535; }
"""

IDS = [f"U-{i:02d}" for i in range(1, 20) if i != 3] + ["T-20", "T-21", "F-22"]  # U-03は削除済み。T-20/T-21/F-22は旧U番号のない新規項目（T-21・F-22は2026-12-11追加）
if len(sys.argv) > 1:  # 例: python3 make_individual_pdfs.py U-12 T-21 （変更分だけ再生成し、他担当のPDFを触らない）
    IDS = sys.argv[1:]

for uid in IDS:
    md_text = (BASE / f"{uid}.md").read_text(encoding="utf-8")
    body = markdown.markdown(md_text, extensions=["tables", "sane_lists"])
    html = (f"<!DOCTYPE html><html lang='ja'><head><meta charset='utf-8'>"
            f"<style>{CSS}</style></head><body>{body}</body></html>")
    out_path = OUT / f"{uid}.pdf"
    HTML(string=html, base_url=str(BASE)).write_pdf(str(out_path))
    print(f"{uid}: {out_path.name} {out_path.stat().st_size} bytes")

print("done:", len(IDS))

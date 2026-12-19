#!/usr/bin/env python3
"""Q-1263: 未解決・保留14件のプレゼン版MDをPDF化する（U-05版と同じ体裁）。
実行: /tmp/pdfvenv/bin/python build-presentations-pdf-2026-12-20.py
"""
import pathlib
import markdown
from weasyprint import HTML

BASE = pathlib.Path(__file__).resolve().parent

ITEMS = [
    ("U-12", "T-12"), ("U-09", "T-09"), ("U-11", "T-11"), ("U-13", "F-13"),
    ("U-14", "F-14"), ("U-17", "T-17"), ("U-18", "T-18"), ("U-19", "T-19"),
    ("T-21", "T-21"), ("T-22", "T-22"), ("U-01", "T-01"), ("U-02", "T-02"),
    ("U-04", "T-04"), ("U-16", "T-16"),
]

CSS_TMPL = """
@page {
  size: A4;
  margin: 18mm 16mm 20mm 16mm;
  @bottom-center { content: "__LABEL__ プレゼン版 " counter(page) " / " counter(pages);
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

for stem, label in ITEMS:
    src = BASE / f"{stem}-presentation-2026-12-20.md"
    out = BASE / "pdf" / f"{stem}-presentation-2026-12-20.pdf"
    html = markdown.markdown(src.read_text(encoding="utf-8"),
                             extensions=["tables", "sane_lists"])
    doc = (f"<html><head><meta charset='utf-8'><style>{CSS_TMPL.replace("__LABEL__", label)}</style>"
           f"</head><body>{html}</body></html>")
    out.parent.mkdir(exist_ok=True)
    HTML(string=doc, base_url=str(BASE)).write_pdf(str(out))
    print(out.name, out.stat().st_size)
print("done", len(ITEMS))

#!/usr/bin/env python3
"""Q-1262: U-05プレゼン版MDをPDF化する（make_individual_pdfs.py と同じ体裁）。
実行には weasyprint と markdown の入った venv を使う:
  /tmp/pdfvenv/bin/python build-u05-presentation-pdf-2026-12-20.py
"""
import pathlib
import markdown
from weasyprint import HTML

BASE = pathlib.Path(__file__).resolve().parent
SRC = BASE / "U-05-presentation-2026-12-20.md"
OUT = BASE / "pdf" / "U-05-presentation-2026-12-20.pdf"

CSS = """
@page {
  size: A4;
  margin: 18mm 16mm 20mm 16mm;
  @bottom-center { content: "F-05 プレゼン版 " counter(page) " / " counter(pages);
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

html = markdown.markdown(SRC.read_text(encoding="utf-8"),
                         extensions=["tables", "sane_lists"])
doc = f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{html}</body></html>"
OUT.parent.mkdir(exist_ok=True)
HTML(string=doc, base_url=str(BASE)).write_pdf(str(OUT))
print(OUT)

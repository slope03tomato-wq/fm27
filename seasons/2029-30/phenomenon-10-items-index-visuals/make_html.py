#!/usr/bin/env python3
"""索引mdを画像埋め込み単体HTMLへ変換する。外部参照は作らない
（資料HTMLへの相対リンクのみ）。"""
import base64, html, re, pathlib
base = pathlib.Path.home() / "workspace/goals/fm27-tactics-and-recruitment/files"
name = "phenomenon-10-items-index-2026-12-09"
md = (base / f"{name}.md").read_text(encoding="utf-8")

def inline(s):
    s = html.escape(s)
    s = re.sub(r'\[([^\]]+)\]\(([^)]+\.html)\)', r'<a href="\2">\1</a>', s)
    s = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    return s

out, lines, i, in_list = [], md.splitlines(), 0, False
def close_list():
    global in_list
    if in_list:
        out.append("</ul>"); in_list = False
title = lines[0].lstrip("# ").strip()
while i < len(lines):
    line = lines[i].rstrip()
    m = re.match(r'!\[([^]]*)\]\(([^)]+)\)', line)
    if m:
        close_list()
        rel = m.group(2).removeprefix("sandbox://workspace/goals/fm27-tactics-and-recruitment/files/")
        b64 = base64.b64encode((base / rel).read_bytes()).decode()
        out.append(f'<figure><img alt="{html.escape(m.group(1))}" src="data:image/png;base64,{b64}"></figure>')
        i += 1; continue
    if line.startswith("|") and i + 1 < len(lines) and re.match(r'^[\s:|-]+$', lines[i + 1].strip().strip("|")):
        close_list()
        headers = [c.strip() for c in line.strip().strip("|").split("|")]
        out.append('<div class="twrap"><table><thead><tr>' + "".join(f"<th>{inline(h)}</th>" for h in headers) + "</tr></thead><tbody>")
        i += 2
        while i < len(lines) and lines[i].strip().startswith("|"):
            cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
            out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in cells) + "</tr>"); i += 1
        out.append("</tbody></table></div>"); continue
    if not line.strip():
        close_list(); i += 1; continue
    hm = re.match(r'^(#{1,4})\s+(.*)', line)
    if hm:
        close_list(); lvl = len(hm.group(1))
        out.append(f"<h{lvl}>{inline(hm.group(2))}</h{lvl}>"); i += 1; continue
    if line.startswith("> "):
        close_list(); out.append(f"<blockquote>{inline(line[2:])}</blockquote>"); i += 1; continue
    lm = re.match(r'^\s*(?:[-*]|\d+\.)\s+(.*)', line)
    if lm:
        if not in_list:
            out.append("<ul>"); in_list = True
        out.append(f"<li>{inline(lm.group(1))}</li>"); i += 1; continue
    close_list(); out.append(f"<p>{inline(line)}</p>"); i += 1
close_list()
doc = f"""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<style>body{{font-family:sans-serif;max-width:1100px;margin:0 auto;padding:24px;line-height:1.7;color:#0B2535;background:#faf8f4}}h1{{color:#0B2535;border-bottom:3px solid #C49363;padding-bottom:8px}}h2{{color:#0B2535;border-bottom:1px solid #8597B2;padding-bottom:4px}}img{{max-width:100%;height:auto;display:block;margin:16px 0;border:1px solid #8597B2}}.twrap{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:13px}}th,td{{border:1px solid #8597B2;padding:6px;vertical-align:top}}th{{background:#0B2535;color:#fff}}blockquote{{border-left:4px solid #C49363;margin-left:0;padding-left:12px;color:#333}}code{{background:#eee;padding:1px 4px}}a{{color:#0B2535;font-weight:bold}}</style></head><body>{''.join(out)}</body></html>"""
dest = base / f"{name}.html"; dest.write_text(doc, encoding="utf-8")
print(dest, len(doc), "images", doc.count("data:image/png"),
      "external", doc.count("http://") + doc.count("https://"),
      "links", doc.count('href="'))

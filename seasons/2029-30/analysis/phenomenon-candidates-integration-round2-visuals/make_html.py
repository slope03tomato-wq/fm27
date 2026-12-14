#!/usr/bin/env python3
"""phenomenon-candidates-integration-round2.md を画像埋め込み単体HTML（外部参照なし）に変換する。再実行: python3 make_html.py"""
import base64, html, re, pathlib
base = pathlib.Path(__file__).resolve().parent.parent
md = (base / "phenomenon-candidates-integration-round2.md").read_text(encoding="utf-8")
title = md.splitlines()[0].removeprefix("# ").strip()
def inline(s):
    s = html.escape(s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return s
out, lines, i, in_list = [], md.splitlines(), 0, False
def close_list():
    global in_list
    if in_list: out.append("</ul>"); in_list = False
while i < len(lines):
    line = lines[i].rstrip()
    stripped = line[2:] if line.startswith("> ") else line
    m = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", line)
    if m:
        close_list()
        rel = m.group(2).removeprefix("sandbox://workspace/goals/fm27-tactics-and-recruitment/files/")
        b64 = base64.b64encode((base / rel).read_bytes()).decode()
        out.append(f'<figure><img alt="{html.escape(m.group(1))}" src="data:image/png;base64,{b64}"></figure>')
        i += 1; continue
    nxt = lines[i+1][2:] if i+1 < len(lines) and lines[i+1].startswith("> ") else (lines[i+1] if i+1 < len(lines) else "")
    if stripped.startswith("|") and re.match(r"^\|[\s:|-]+\|$", nxt.strip()):
        close_list()
        headers = [c.strip() for c in stripped.strip("|").split("|")]
        out.append("<table><thead><tr>" + "".join(f"<th>{inline(h)}</th>" for h in headers) + "</tr></thead><tbody>")
        i += 2
        while i < len(lines):
            row = lines[i][2:] if lines[i].startswith("> ") else lines[i]
            if not row.strip().startswith("|"): break
            cells = [c.strip() for c in row.strip().strip("|").split("|")]
            out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in cells) + "</tr>"); i += 1
        out.append("</tbody></table>"); continue
    if not line.strip() or line.strip() == ">":
        close_list(); i += 1; continue
    hm = re.match(r"^(#{1,4})\s+(.*)", line)
    if hm:
        close_list(); lvl = len(hm.group(1))
        out.append(f"<h{lvl}>{inline(hm.group(2))}</h{lvl}>"); i += 1; continue
    if line.startswith("> "):
        close_list(); out.append(f"<blockquote>{inline(line[2:])}</blockquote>"); i += 1; continue
    lm = re.match(r"^\s*(?:[-*]|\d+\.)\s+(.*)", line)
    if lm:
        if not in_list: out.append("<ul>"); in_list = True
        out.append(f"<li>{inline(lm.group(1))}</li>"); i += 1; continue
    close_list(); out.append(f"<p>{inline(line)}</p>"); i += 1
close_list()
doc = f"""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<style>body{{font-family:sans-serif;max-width:960px;margin:0 auto;padding:24px;line-height:1.7;color:#0B2535;background:#faf8f4}}
h1{{background:#0B2535;color:#fff;padding:20px;border-bottom:4px solid #C49363;font-size:24px}}
h2{{border-bottom:2px solid #C49363;padding-bottom:4px}}img{{max-width:100%;height:auto;display:block;margin:16px 0;border:1px solid #8597B2}}
table{{border-collapse:collapse;width:100%;font-size:14px;margin:12px 0}}th{{background:#0B2535;color:#fff}}
th,td{{border:1px solid #8597B2;padding:6px;text-align:left;vertical-align:top}}
blockquote{{border-left:4px solid #C49363;margin-left:0;padding-left:12px;color:#333}}
code{{background:#eee;padding:1px 4px}}</style></head><body>{''.join(out)}</body></html>"""
dest = base / "phenomenon-candidates-integration-round2.html"
dest.write_text(doc, encoding="utf-8")
print(dest, len(doc), "images:", doc.count("data:image/png"), "external refs:", len(re.findall(r'(?:src|href)="https?://', doc)))

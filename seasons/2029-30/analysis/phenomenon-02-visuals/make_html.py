import base64, html, re, pathlib
base = pathlib.Path.home()/"workspace/goals/fm27-tactics-and-recruitment/files"
md = (base/"phenomenon-02-kitahara-touch-and-progression.md").read_text(encoding="utf-8")
# fix md image paths to sandbox absolute for app preview
def repl(m):
    alt, path = m.group(1), m.group(2)
    if path.startswith("sandbox://"): return m.group(0)
    return f"![{alt}](sandbox://workspace/goals/fm27-tactics-and-recruitment/files/{path})"
md_fixed = re.sub(r'!\[([^\]]*)\]\(([^)]+)\)', repl, md)
(base/"phenomenon-02-kitahara-touch-and-progression.md").write_text(md_fixed, encoding="utf-8")
mirror = pathlib.Path.home()/"workspace/goals/fm27-tactics-and-recruitment/github-export/fm27/seasons/2029-30/analysis/phenomenon-02-kitahara-touch-and-progression.md"
if mirror.exists(): mirror.write_text(md_fixed, encoding="utf-8")

def inline(s):
    s = html.escape(s)
    s = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    return s

out=[]; lines=md_fixed.splitlines(); i=0; in_list=False; in_table=False
def close_list():
    global in_list
    if in_list: out.append("</ul>"); in_list=False
while i < len(lines):
    line=lines[i].rstrip()
    m=re.match(r'!\[([^\]]*)\]\(([^)]+)\)', line)
    if m:
        close_list()
        rel=m.group(2).removeprefix("sandbox://workspace/goals/fm27-tactics-and-recruitment/files/"); p=base/rel
        b64=base64.b64encode(p.read_bytes()).decode()
        out.append(f'<figure><img alt="{html.escape(m.group(1))}" src="data:image/png;base64,{b64}"></figure>')
        i+=1; continue
    if line.startswith("|") and i+1<len(lines) and re.match(r'^\|[\s:|-]+\|$', lines[i+1].strip()):
        close_list()
        headers=[c.strip() for c in line.strip("|").split("|")]
        out.append("<table><thead><tr>"+"".join(f"<th>{inline(h)}</th>" for h in headers)+"</tr></thead><tbody>")
        i+=2
        while i<len(lines) and lines[i].strip().startswith("|"):
            cells=[c.strip() for c in lines[i].strip().strip("|").split("|")]
            out.append("<tr>"+"".join(f"<td>{inline(c)}</td>" for c in cells)+"</tr>"); i+=1
        out.append("</tbody></table>"); continue
    if not line.strip():
        close_list(); i+=1; continue
    hm=re.match(r'^(#{1,4})\s+(.*)', line)
    if hm:
        close_list(); lvl=len(hm.group(1)); out.append(f"<h{lvl}>{inline(hm.group(2))}</h{lvl}>"); i+=1; continue
    if line.startswith("> "):
        close_list(); out.append(f"<blockquote>{inline(line[2:])}</blockquote>"); i+=1; continue
    lm=re.match(r'^\s*(?:[-*]|\d+\.)\s+(.*)', line)
    if lm:
        if not in_list: out.append("<ul>"); in_list=True
        out.append(f"<li>{inline(lm.group(1))}</li>"); i+=1; continue
    close_list(); out.append(f"<p>{inline(line)}</p>"); i+=1
close_list()
doc=f"""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>現象：Kitaharaが触れた保持局面ではシュート率が低いが、前進するパスは多い</title>
<style>body{{font-family:sans-serif;max-width:960px;margin:0 auto;padding:24px;line-height:1.7;color:#0B2535;background:#faf8f4}}img{{max-width:100%;height:auto;display:block;margin:16px 0;border:1px solid #8597B2}}table{{border-collapse:collapse;width:100%;font-size:14px}}th,td{{border:1px solid #8597B2;padding:6px}}blockquote{{border-left:4px solid #C49363;margin-left:0;padding-left:12px;color:#333}}code{{background:#eee;padding:1px 4px}}</style></head><body>{''.join(out)}</body></html>"""
dest=base/"phenomenon-02-kitahara-touch-and-progression.html"
dest.write_text(doc, encoding="utf-8")
print(dest, len(doc), doc.count("data:image/png"))

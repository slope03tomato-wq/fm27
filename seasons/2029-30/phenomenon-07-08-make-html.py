#!/usr/bin/env python3
"""現象07・08 md -> 画像埋め込み単体HTML（外部参照0）。"""
import base64, html, re
from pathlib import Path
HERE=Path(__file__).parent
CSS="""body{font-family:'Noto Sans CJK JP',sans-serif;background:#F4F1EC;color:#0B2535;max-width:980px;margin:0 auto;padding:28px 20px 60px;line-height:1.75}
h1{font-size:26px;line-height:1.4;border-bottom:4px solid #C49363;padding-bottom:12px}
h2{font-size:21px;margin-top:36px;border-left:6px solid #0B2535;padding-left:10px}
h3{font-size:17px;margin-top:26px;color:#0B2535}
blockquote{background:#fff;border-left:5px solid #8597B2;margin:14px 0;padding:10px 16px}
table{border-collapse:collapse;width:100%;margin:14px 0;background:#fff;font-size:14px}
th{background:#0B2535;color:#fff;padding:8px;text-align:left}td{border:1px solid #D8DEE6;padding:8px;vertical-align:top}
img{max-width:100%;height:auto;display:block;margin:16px auto;border:1px solid #D8DEE6}
code{background:#E8EDF3;padding:1px 5px;border-radius:3px;font-size:13px}"""
def inline(s):
    s=html.escape(s)
    s=re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',s)
    s=re.sub(r'`([^`]+)`',r'<code>\1</code>',s)
    return s
def convert(md_name,html_name):
    lines=(HERE/md_name).read_text().splitlines(); out=[]; i=0; in_ul=False; in_ol=False
    def close_lists():
        nonlocal in_ul,in_ol
        if in_ul: out.append('</ul>'); in_ul=False
        if in_ol: out.append('</ol>'); in_ol=False
    while i<len(lines):
        ln=lines[i]
        m=re.match(r'!\[([^\]]*)\]\(sandbox://workspace/goals/fm27-tactics-and-recruitment/files/(.+)\)',ln)
        if m:
            close_lists(); p=HERE/m.group(2)
            b64=base64.b64encode(p.read_bytes()).decode()
            out.append(f'<img alt="{html.escape(m.group(1))}" src="data:image/png;base64,{b64}">'); i+=1; continue
        if ln.startswith('|') and i+1<len(lines) and re.match(r'\|[\s:|-]+\|',lines[i+1]):
            close_lists(); head=[c.strip() for c in ln.strip('|').split('|')]
            out.append('<table><tr>'+''.join(f'<th>{inline(c)}</th>' for c in head)+'</tr>'); i+=2
            while i<len(lines) and lines[i].startswith('|'):
                cells=[c.strip() for c in lines[i].strip('|').split('|')]
                out.append('<tr>'+''.join(f'<td>{inline(c)}</td>' for c in cells)+'</tr>'); i+=1
            out.append('</table>'); continue
        if ln.startswith('# '): close_lists(); out.append(f'<h1>{inline(ln[2:])}</h1>')
        elif ln.startswith('## '): close_lists(); out.append(f'<h2>{inline(ln[3:])}</h2>')
        elif ln.startswith('### '): close_lists(); out.append(f'<h3>{inline(ln[4:])}</h3>')
        elif ln.startswith('> '): close_lists(); out.append(f'<blockquote>{inline(ln[2:])}</blockquote>')
        elif re.match(r'- ',ln):
            if in_ol: out.append('</ol>'); in_ol=False
            if not in_ul: out.append('<ul>'); in_ul=True
            out.append(f'<li>{inline(ln[2:])}</li>')
        elif re.match(r'\d+\. ',ln):
            if in_ul: out.append('</ul>'); in_ul=False
            if not in_ol: out.append('<ol>'); in_ol=True
            out.append(f'<li>{inline(re.sub(r"^[0-9]+[.] ","",ln))}</li>')
        elif ln.strip()=='' : close_lists()
        else: close_lists(); out.append(f'<p>{inline(ln)}</p>')
        i+=1
    close_lists()
    title=lines[0].lstrip('# ')
    doc=f'<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title><style>{CSS}</style></head><body>'+"\n".join(out)+'</body></html>'
    (HERE/html_name).write_text(doc); print(html_name,len(doc))
convert('phenomenon-07-sasai-load-concentration.md','phenomenon-07-sasai-load-concentration.html')
convert('phenomenon-08-press-forces-long-ball.md','phenomenon-08-press-forces-long-ball.html')

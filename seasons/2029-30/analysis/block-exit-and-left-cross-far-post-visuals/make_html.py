#!/usr/bin/env python3
"""本文MDの画像参照を base64 埋め込みして単一HTMLを作る汎用スクリプト。

- 入力: ../block-exit-and-left-cross-far-post-analysis-2026-12-09.md （本文MD自体は編集しない）
- 出力: ../block-exit-and-left-cross-far-post-analysis-2026-12-09.html
- 画像参照の解決: 相対パスはMDのあるフォルダ基準。
  sandbox://workspace/... 形式は ~/workspace/... として解決する。
- 画像が見つからない場合は警告を出し、代替テキストの注記を入れて続行する。
再実行: python3 make_html.py
"""
import base64
import html
import mimetypes
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
BASE = HERE.parent
MD_PATH = BASE / "block-exit-and-left-cross-far-post-analysis-2026-12-09.md"
HTML_PATH = BASE / "block-exit-and-left-cross-far-post-analysis-2026-12-09.html"
WORKSPACE = pathlib.Path.home() / "workspace"


def resolve_image(ref: str) -> pathlib.Path:
    ref = ref.strip().strip("<>")
    if ref.startswith("sandbox://workspace/"):
        return WORKSPACE / ref[len("sandbox://workspace/"):]
    if ref.startswith("sandbox://"):
        return WORKSPACE / ref[len("sandbox://"):]
    p = pathlib.Path(ref).expanduser()
    if p.is_absolute():
        return p
    return (BASE / p).resolve()


def inline(s: str) -> str:
    s = html.escape(s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)",
               r'<a href="\2">\1</a>', s)
    return s


def convert(md: str) -> tuple[str, str, int]:
    title = "block-exit-and-left-cross-far-post-analysis-2026-12-09"
    out: list[str] = []
    lines = md.splitlines()
    i = 0
    in_list = False
    images = 0

    def close_list():
        nonlocal in_list
        if in_list:
            out.append("</ul>")
            in_list = False

    while i < len(lines):
        line = lines[i].rstrip()
        m = re.match(r"!\[([^\]]*)\]\(([^)]+)\)\s*$", line.strip())
        if m:
            close_list()
            alt, ref = m.group(1), m.group(2)
            p = resolve_image(ref)
            if p.is_file():
                mime = mimetypes.guess_type(p.name)[0] or "image/png"
                b64 = base64.b64encode(p.read_bytes()).decode()
                out.append(
                    f'<figure><img alt="{html.escape(alt)}" '
                    f'src="data:{mime};base64,{b64}">'
                    + (f"<figcaption>{inline(alt)}</figcaption>" if alt else "")
                    + "</figure>")
                images += 1
            else:
                print(f"warning: image not found: {ref} -> {p}", file=sys.stderr)
                out.append(f'<figure><figcaption>[画像なし: {inline(alt or ref)}]'
                           "</figcaption></figure>")
            i += 1
            continue
        if (line.startswith("|") and i + 1 < len(lines)
                and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip())):
            close_list()
            headers = [c.strip() for c in line.strip("|").split("|")]
            out.append("<table><thead><tr>"
                       + "".join(f"<th>{inline(h)}</th>" for h in headers)
                       + "</tr></thead><tbody>")
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in cells)
                           + "</tr>")
                i += 1
            out.append("</tbody></table>")
            continue
        if not line.strip():
            close_list()
            i += 1
            continue
        hm = re.match(r"^(#{1,4})\s+(.*)", line)
        if hm:
            close_list()
            lvl = len(hm.group(1))
            if lvl == 1 and title.startswith("kitahara-"):
                title = hm.group(2)
            out.append(f"<h{lvl}>{inline(hm.group(2))}</h{lvl}>")
            i += 1
            continue
        if line.startswith("> "):
            close_list()
            out.append(f"<blockquote>{inline(line[2:])}</blockquote>")
            i += 1
            continue
        lm = re.match(r"^\s*(?:[-*]|\d+\.)\s+(.*)", line)
        if lm:
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{inline(lm.group(1))}</li>")
            i += 1
            continue
        close_list()
        out.append(f"<p>{inline(line)}</p>")
        i += 1
    close_list()
    return title, "".join(out), images


def main() -> None:
    md = MD_PATH.read_text(encoding="utf-8")
    title, body, images = convert(md)
    doc = f"""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<style>body{{font-family:sans-serif;max-width:960px;margin:0 auto;padding:24px;
line-height:1.7;color:#0B2535;background:#faf8f4}}
img{{max-width:100%;height:auto;display:block;margin:16px 0;border:1px solid #8597B2}}
figcaption{{font-size:13px;color:#5b6b78;margin-top:-8px}}
table{{border-collapse:collapse;width:100%;font-size:14px}}
th,td{{border:1px solid #8597B2;padding:6px}}
blockquote{{border-left:4px solid #C49363;margin-left:0;padding-left:12px;color:#333}}
code{{background:#eee;padding:1px 4px}}</style></head><body>{body}</body></html>"""
    HTML_PATH.write_text(doc, encoding="utf-8")
    print(HTML_PATH, len(doc), f"embedded images: {images}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""413明細JSON 6件の転送方式テスト（2026-12-12、ユーザー指示「やり方を試してみて」）。

方式A: 行境界でバイト分割（各チャンク <= LIMIT バイト、UTF-8として妥当）→ 連結で復元
方式B: gzip(level9) → base64(76桁折返し) のテキスト化 → 復号で復元
方式C: minify（indent除去）単独のサイズ実測のみ
いずれも復元後に SHA-256 が原典と完全一致することを assert する。
原典ファイルは一切変更しない。作業物は /tmp/large-json-test/ に置く。
"""
import base64
import gzip
import hashlib
import json
import os
import sys

BASE = os.path.expanduser("~/workspace/goals/fm27-tactics-and-recruitment/files")
WORK = "/tmp/large-json-test"
LIMIT = 3_000_000  # 既存コミット分割の目安 3.4MB より安全側

FILES = {
    "press-asymmetry-time": "press-asymmetry-time-2026-12-11.json",
    "night-phenomena-scan": "night-phenomena-scan-2026-12-11.json",
    "night-zone-scan": "night-zone-scan-2026-12-11.json",
    "recheck-t02": "recheck-2026-12-11-night-t02.json",
    "oi-effect-pilot": "oi-effect-pilot-2026-12-11.json",
    "right-sb-downstream": "right-sb-downstream-2026-12-11.json",
}


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def split_lines(data: bytes, limit: int):
    """改行境界で貪欲に詰める。各チャンクは妥当な UTF-8 テキスト。"""
    chunks, cur = [], b""
    for line in data.splitlines(keepends=True):
        if len(cur) + len(line) > limit and cur:
            chunks.append(cur)
            cur = b""
        cur += line
    if cur:
        chunks.append(cur)
    return chunks


def main():
    os.makedirs(WORK, exist_ok=True)
    results = {}
    for name, fn in FILES.items():
        data = open(os.path.join(BASE, fn), "rb").read()
        orig_sha = sha(data)

        # 方式A: 分割→連結
        chunks = split_lines(data, LIMIT)
        for c in chunks:
            c.decode("utf-8")  # UTF-8妥当性（push_files要件）
        joined = b"".join(chunks)
        assert sha(joined) == orig_sha, f"{name}: split roundtrip mismatch"

        # 方式B: gzip→base64→復号
        gz = gzip.compress(data, compresslevel=9)
        b64 = base64.encodebytes(gz)  # 76桁改行入り
        back = gzip.decompress(base64.b64decode(b64))
        assert sha(back) == orig_sha, f"{name}: gz-b64 roundtrip mismatch"

        # 方式C: minify 実測
        obj = json.loads(data)
        mini = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()
        assert json.loads(mini) == obj

        results[name] = {
            "file": fn,
            "orig_bytes": len(data),
            "sha256": orig_sha,
            "split_chunks": len(chunks),
            "split_max_chunk": max(len(c) for c in chunks),
            "gz_bytes": len(gz),
            "gz_b64_bytes": len(b64),
            "minified_bytes": len(mini),
            "roundtrip": "OK (split / gz-b64 both sha256 match)",
        }
        print(f"{name}: orig={len(data)} split={len(chunks)} chunks "
              f"(max {max(len(c) for c in chunks)}) gz={len(gz)} "
              f"gz+b64={len(b64)} minified={len(mini)} roundtrip OK")

    out = os.path.join(WORK, "results.json")
    with open(out, "w") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)
    print("WROTE", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""GitHub収載の .json.gz.b64 から明細JSON原典を復元する（2026-12-12承認束の方式B用）。

使い方:
    python3 large-json-restore.py <file.json.gz.b64> [-o <out.json>] [--sha <sha256>]

base64復号 → gzip展開 → （--sha を渡せば）SHA-256 照合まで行う。
原典が完全一致しない場合は終了コード 1 で失敗する。
"""
import argparse
import base64
import gzip
import hashlib
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("-o", "--out")
    ap.add_argument("--sha")
    a = ap.parse_args()

    text = open(a.src, "rb").read()
    data = gzip.decompress(base64.b64decode(text))
    digest = hashlib.sha256(data).hexdigest()
    if a.sha and digest != a.sha:
        print(f"SHA MISMATCH: got {digest}, expected {a.sha}", file=sys.stderr)
        return 1
    out = a.out or a.src.replace(".json.gz.b64", ".json")
    with open(out, "wb") as f:
        f.write(data)
    print(f"restored {out}: {len(data)} bytes sha256={digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

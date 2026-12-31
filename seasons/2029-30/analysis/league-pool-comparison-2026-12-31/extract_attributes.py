#!/usr/bin/env python3
"""Q-1405: スカウトリスト記載選手の全能力値をセーブから抽出する。
使い方: extract_attributes.py <save.fm> <pool_csv(uid列あり)> <out.csv>
"""
import fmsave, csv, sys, ast

save_path, pool_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
with open(pool_path, encoding="utf-8-sig", newline="") as f:
    pool = {r["player_uid"] for r in csv.DictReader(f)}
print("pool size:", len(pool))

s = fmsave.open(save_path)
rows = []
attr_keys = None
for p in s.players():
    if str(p.uid) not in pool:
        continue
    a = p.attributes
    fields = [f for f in dir(a) if not f.startswith("_") and not callable(getattr(a, f))]
    attrs = {k: getattr(a, k) for k in fields}
    if attr_keys is None:
        attr_keys = sorted(attrs.keys())
        print("attribute keys:", attr_keys)
    po = p.positions
    if isinstance(po, str):
        import re
        pos = {k: int(v) for k, v in re.findall(r"(\w+)=(\d+)", po)}
    else:
        pfields = [f for f in dir(po) if not f.startswith("_") and not callable(getattr(po, f))]
        pos = {k: getattr(po, k) for k in pfields}
    row = {"player_uid": p.uid, "player_name": p.name, "club_name": p.club_name,
           "ca": p.ability, "positions": pos}
    for k in attr_keys:
        row[k] = attrs.get(k)
    rows.append(row)

with open(out_path, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["player_uid", "player_name", "club_name", "ca", "positions"] + attr_keys)
    w.writeheader()
    for r in rows:
        r = dict(r); r["positions"] = str(r["positions"])
        w.writerow(r)
print("wrote", len(rows), "rows ->", out_path)

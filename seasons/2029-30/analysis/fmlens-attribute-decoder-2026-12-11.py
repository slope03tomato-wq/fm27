#!/usr/bin/env python3
"""Q-020 検算と明細生成（2026-12-11）。

fmlens_metadata.py のデコード結果を、(1) 浦和戦の既存スロット→名前対応
（matches/2029-10-24-urawa/fmlens-analysis.json lineup）、(2) フレーム側の
スロット→選手ID（既存パーサ build_cross_ledger.parse）、(3) ノジマ今季
能力値CSV（FP16人・GK2人）と突き合わせ、JEF杯戦18枠の明細と一緒に
fmlens-attribute-decoder-2026-12-11.json へ出す。

能力値の生値はおおむね1〜100で、ゲーム表示値（1〜20）は round(生値/5)
という仮説をCSV全項目で検算する（分母つき）。CA/PA・身長も併記する。
"""
import csv
import importlib.util
import json
import pathlib
import unicodedata

import fmlens_metadata as fm

BASE = pathlib.Path(__file__).resolve().parent
FMLENS = sorted((BASE / "data/2029-30/fmlens").glob("*.fmlens"))

JP2EN = {
    "加速力": "Acceleration", "スピード": "Pace", "ジャンプ力": "Jumping Reach",
    "強靭さ": "Strength", "スタミナ": "Stamina", "基礎体力": "Natural Fitness",
    "予測力": "Anticipation", "判断力": "Decisions", "集中力": "Concentration",
    "ポジショニング": "Positioning", "タックル": "Tackling", "マーキング": "Marking",
    "パス": "Passing", "テクニック": "Technique", "ファーストタッチ": "First Touch",
    "クロス": "Crossing", "決定力": "Finishing", "オフザボール": "Off The Ball",
    "積極性": "Aggression", "度胸": "Bravery", "冷静さ": "Composure",
    "チームワーク": "Teamwork", "運動量": "Work Rate", "視野": "Vision",
    "ドリブル": "Dribbling", "ロングシュート": "Long Shots", "ヘディング": "Heading",
    "リーダーシップ": "Leadership", "パンチング": "Punching", "反射神経": "Reflexes",
    "飛び出し": "Rushing Out", "スローイング": "Throwing", "ハンドリング": "Handling",
    "キック": "Kicking", "1対1": "One On Ones", "空中戦の高さ": "Aerial Reach",
    "支配力": "Command Of Area", "コミュニケーション": "Communication",
    "奇抜さ": "Eccentricity",
}


def _norm(name):
    name = name.replace("ł", "l").replace("Ł", "L")
    return "".join(c for c in unicodedata.normalize("NFKD", name)
                   if not unicodedata.combining(c)).lower()


def _int(v):
    return int(v) if v not in (None, "") else None


def display(raw):
    return max(1, min(20, round(raw / 5)))


def flat_attrs(player):
    out = {}
    for group in ("technical", "mental", "physical", "goalkeeping"):
        out.update((player.get("attributes") or {}).get(group) or {})
    return out


def frame_slot_ids(path):
    """既存フレームパーサで スロット→選手ID を取る（メタデータと独立の経路）。"""
    spec = importlib.util.spec_from_file_location(
        "build_cross_ledger", BASE / "data/2029-30/cross-ledger/build_cross_ledger.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    frames, _ = mod.parse(str(path))
    seen = {}
    for f in frames:
        for p in f["players"]:
            seen.setdefault(p[0], set()).add(p[1])
    return {s: sorted(v) for s, v in seen.items()}, len(frames)


def main():
    matches = {}
    for p in FMLENS:
        timeline = fm.read_metadata_timeline(p)
        meta = [m for m in timeline if m["players"]][-1]
        matches[p.name[:10]] = dict(
            file=p.name, structure=meta["structure"],
            revisions=[(m["revision"], len(m["players"])) for m in timeline],
            home=meta["home"]["name"], away=meta["away"]["name"],
            matchDate=meta["matchDate"],
            competition=(meta["competition"] or {}).get("name"),
            players=len(meta["players"]),
            withAttributes=sum(1 for x in meta["players"] if x["attributes"]),
            withProfile=sum(1 for x in meta["players"] if x["profile"]),
            meta=meta)

    # (1) 浦和戦: 既存lineup（旧extract環境で作られた正）との名前・背番号・チーム一致
    lineup = json.loads((BASE / "matches/2029-10-24-urawa/fmlens-analysis.json")
                        .read_text())["lineup"]
    urawa = {p["slot"]: p for p in matches["2029-10-24"]["meta"]["players"]}
    lineup_check = []
    for row in lineup:
        p = urawa.get(row["slot"])
        lineup_check.append(dict(
            slot=row["slot"], expected=row["name"],
            decoded=p["displayName"] if p else None,
            nameOk=bool(p and p["displayName"] == row["name"]),
            shirtOk=bool(p and p["shirtNumber"] == row["shirtNumber"]),
            teamOk=bool(p and p["team"] == row["team"]),
            positionExpected=row.get("metadataPosition"),
            positionDecoded=p["position"] if p else None))

    # (2) フレーム側スロット→ID（浦和戦・JEF杯戦）
    frame_checks = {}
    for date in ("2029-10-24", "2029-10-13"):
        path = BASE / "data/2029-30/fmlens" / matches[date]["file"]
        slot_ids, nframes = frame_slot_ids(path)
        rows = []
        for p in matches[date]["meta"]["players"]:
            ids = slot_ids.get(p["slot"], [])
            rows.append(dict(slot=p["slot"], name=p["displayName"],
                             metadataPlayerId=p["playerId"], framePlayerIds=ids,
                             ok=ids == [p["playerId"]]))
        frame_checks[date] = dict(frames=nframes, rows=rows,
                                  ok=sum(r["ok"] for r in rows), total=len(rows))

    # (3) ノジマ能力値CSV（選手ごとに手元の最新試合のメタデータで検算）
    latest_by_name = {}
    for date in sorted(matches):
        for p in matches[date]["meta"]["players"]:
            latest_by_name[_norm(p["displayName"])] = (date, p)
    csv_rows, attr_total, attr_ok = [], 0, 0
    for name in ("player_attributes_fp_0_t3wh.csv", "player_attributes_gk_1_e6xi.csv"):
        with open(BASE / "data/2029-30/csv" / name, encoding="utf-8-sig") as fh:
            for row in csv.DictReader(fh):
                date, p = latest_by_name.get(_norm(row["選手名"]), (None, None))
                entry = dict(name=row["選手名"], csv=name, fmlensDate=date,
                             found=p is not None)
                if p:
                    attrs = flat_attrs(p)
                    checks = {}
                    for jp, en in JP2EN.items():
                        if row.get(jp) in (None, "") or en not in attrs:
                            continue
                        want, raw = int(row[jp]), attrs[en]
                        checks[en] = dict(csv=want, raw=raw, display=display(raw),
                                          ok=display(raw) == want)
                    entry.update(
                        attributes=checks,
                        attrOk=sum(c["ok"] for c in checks.values()),
                        attrTotal=len(checks),
                        mismatches={k: v for k, v in checks.items() if not v["ok"]},
                        csvCA=_int(row["CA"]), csvPA=_int(row["PA"]),
                        fmlensCA=p["profile"]["currentAbility"],
                        fmlensPA=p["profile"]["potentialAbility"],
                        csvHeight=_int(row["身長"]),
                        fmlensHeight=p["profile"]["heightCm"])
                    attr_total += entry["attrTotal"]
                    attr_ok += entry["attrOk"]
                csv_rows.append(entry)

    # JEF杯戦18枠（アウェイ）。同定済み6人はシート5節のID一致組
    known6 = {"Wakana Onishi", "Makoto Hasuwa", "Uno Shiragaki", "Sanne Lekven",
              "Miku Shimizu", "Miku Kojima"}
    jef = []
    for p in sorted(matches["2029-10-13"]["meta"]["players"], key=lambda x: x["slot"]):
        if p["team"] != "away":
            continue
        attrs = flat_attrs(p)
        jef.append(dict(
            frameSlot=p["slot"], teamSlot=p["slot"] - 18, name=p["displayName"],
            playerId=p["playerId"], uid=p["uid"], shirtNumber=p["shirtNumber"],
            position=p["position"],
            inPossession=(p["inPossession"] or {}).get("position"),
            inPossessionRole=(p["inPossession"] or {}).get("roleAbbreviation"),
            outOfPossession=(p["outOfPossession"] or {}).get("position"),
            previouslyIdentified=p["displayName"] in known6,
            profile={k: (p["profile"] or {}).get(k) for k in
                     ("currentAbility", "potentialAbility", "heightCm",
                      "dateOfBirth", "weeklyWage", "currentReputation")},
            attributesRaw=attrs,
            attributesDisplay={k: display(v) for k, v in attrs.items()
                               if k not in ("Left Foot", "Right Foot")},
            feet={k: attrs.get(k) for k in ("Left Foot", "Right Foot")},
            positionFamiliarities=p["positionFamiliarities"],
            traits=(p["attributes"] or {}).get("traits")))

    # 異常レコード census（PA>200。記録時点で壊れている組）と、昨季CSVとのID照合
    uniq = {}
    for date in sorted(matches):
        for x in matches[date]["meta"]["players"]:
            uniq[(x["uid"], x["displayName"])] = (date, x)
    anomalies = [dict(name=k[1], uid=k[0], lastSeen=d,
                      dateOfBirth=(x["profile"] or {}).get("dateOfBirth"),
                      currentAbility=(x["profile"] or {}).get("currentAbility"),
                      potentialAbility=(x["profile"] or {}).get("potentialAbility"),
                      heightCm=(x["profile"] or {}).get("heightCm"),
                      zeroAttributes=sum(1 for v in flat_attrs(x).values() if v == 0),
                      attributes=len(flat_attrs(x)))
                 for k, (d, x) in uniq.items()
                 if ((x["profile"] or {}).get("potentialAbility") or 0) > 200]
    last_season = {}
    for f in sorted((BASE / "data/2029-30/csv").glob("fmsh_base_*.csv")):
        with open(f, encoding="utf-8-sig") as fh:
            for row in csv.DictReader(fh):
                if row.get("Player id"):
                    last_season[int(row["Player id"])] = row
    for p in jef:
        row = last_season.get(p["playerId"])
        p["lastSeasonCsv"] = (dict(club=row["Club"], CA=_int(row["CA"]),
                                   PA=_int(row["PA"]), position=row["Position"])
                              if row else None)

    out = dict(
        definition="メタデータレコード1/5の最新リビジョン。表示値=round(生値/5)を1〜20に丸め。"
                   "検算相手は浦和戦既存lineup・フレーム側ID・ノジマ能力値CSV。",
        matches={d: {k: v for k, v in m.items() if k != "meta"}
                 for d, m in matches.items()},
        urawaLineupCheck=dict(
            total=len(lineup_check),
            nameOk=sum(r["nameOk"] for r in lineup_check),
            shirtOk=sum(r["shirtOk"] for r in lineup_check),
            teamOk=sum(r["teamOk"] for r in lineup_check),
            positionOk=sum(r["positionExpected"] == r["positionDecoded"]
                           for r in lineup_check),
            rows=lineup_check),
        frameIdChecks=frame_checks,
        csvAttributeCheck=dict(players=len(csv_rows),
                               found=sum(r["found"] for r in csv_rows),
                               attrOk=attr_ok, attrTotal=attr_total, rows=csv_rows),
        anomalyCensus=dict(uniquePlayers=len(uniq), anomalies=anomalies),
        jefCup20291013=jef)
    dest = BASE / "fmlens-attribute-decoder-2026-12-11.json"
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(json.dumps({k: out[k] for k in ("urawaLineupCheck",)}, ensure_ascii=False)[:300])
    print("frame", {d: (v["ok"], v["total"], v["frames"]) for d, v in frame_checks.items()})
    print("csv players", out["csvAttributeCheck"]["found"], "/", len(csv_rows),
          "attrs", attr_ok, "/", attr_total)
    for r in csv_rows:
        if not r["found"]:
            print(" NOT FOUND", r["name"])
        else:
            print(f" {r['name']:22s} {r['fmlensDate']} attr {r['attrOk']}/{r['attrTotal']}"
                  f" CA csv{r['csvCA']}/fm{r['fmlensCA']} PA csv{r['csvPA']}/fm{r['fmlensPA']}"
                  f" H {r['csvHeight']}/{r['fmlensHeight']} mismatch={r['mismatches']}")
    print("anomalies", len(anomalies), "/", len(uniq),
          [a["name"] for a in anomalies])
    print("\nJEF 18枠:")
    for p in jef:
        a = p["attributesDisplay"]
        print(f" team{p['teamSlot']:2d} frame{p['frameSlot']} #{p['shirtNumber']} "
              f"{p['name']:22s} pos={p['position']} in={p['inPossession']}/{p['inPossessionRole']} "
              f"out={p['outOfPossession']} CA{p['profile']['currentAbility']}/PA{p['profile']['potentialAbility']} "
              f"{p['profile']['heightCm']}cm {p['profile']['dateOfBirth']} "
              f"Pace{a.get('Pace')} Acc{a.get('Acceleration')} known={p['previouslyIdentified']} "
              f"lastSeason={p['lastSeasonCsv']}")


if __name__ == "__main__":
    main()

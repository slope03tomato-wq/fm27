#!/usr/bin/env python3
"""Q-022 自チーム適性監査の明細JSONと図を生成する（2026-12-11夜、ミエル）。

適性 = .fmlens メタデータの positionFamiliarities（15種、1〜20）。
fmlens_metadata.py（Q-020復旧）で手元9試合を読み、ノジマ枠（club uid
2000228393）の選手を集める。異常レコード（門: PA>200）は適性も壊れている
（正常155人は値域1〜20・登録ポジション適性20が155/155、異常10人は0〜255級）
ため、適性を null として未確認に置く（生の異常値はJSONに残さない）。

現行布陣の枠（保持時/非保持時ポジションと役割）はゲーム内2029-10-24戦術画面
data/2029-30/images/Football_Manager_27_2026_12_07_22_47_33_5_dhik.png の
右パネル（選択欄2列）とピッチ図から手で写したもの。fmlens の
inPossession/outOfPossession アサインメントは9試合全員空なので使えない。
役割名からポジションを推測せず、画面の選択欄（DF(L)等）を枠とする。
"""
import json
import pathlib
import sys

F = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(F))
from fmlens_metadata import latest_metadata, POSITION_LABELS  # noqa: E402

NOJIMA_UID = 2000228393

# 2029-10-24画面: (選手, 保持時枠, 保持時役割, 非保持時枠, 非保持時役割)
XI = [
    ("Uruha Iwasaki", "GK", "GK", "GK", "GK"),
    ("Namie Shimabukuro", "DR", "SB", "DR", "SB"),
    ("Daria Sokołowska", "DC", "CB", "DC", "CB"),
    ("Riko Tsutsui", "DC", "CB", "DC", "CB"),
    ("Shuka Kitahara", "DL", "WB", "DL", "SB"),
    ("Patrícia Barreiros", "DM", "DLP", "DM", "DM"),
    ("Yuna Hazekawa", "MC", "MPM", "MC", "CM"),
    ("Yua Sasai", "MC", "AP", "MC", "CM"),
    ("Moe Tomoe", "AMR", "W", "AMR", "W"),
    ("Emma Viklund", "AML", "IF", "AML", "W"),
    ("Mayu Otake", "ST", "CFD", "AMC", "AM"),
]
# 同画面の控え表示（枠ではなく控え欄の表示ポジション）
BENCH_LABEL = {"Momoka Ikeda": "GK", "Aki Kiryu": "WB(R)", "Sakurako Ohashi": "DF(C)",
               "Nonoka Nagao": "DF(L)", "Momo Nakao": "MF(C)",
               "Yurara Hamada": "AM(R)", "Miho Kamogawa": "AM(C)"}


def collect():
    noj, everyone = {}, {}
    for fp in sorted((F / "data/2029-30/fmlens").glob("*.fmlens")):
        m = latest_metadata(fp)
        side = "home" if m["home"]["uid"] == NOJIMA_UID else "away"
        assert m[side]["uid"] == NOJIMA_UID, fp
        for p in m["players"]:
            everyone[p["playerId"]] = p
            if p["team"] == side:
                noj.setdefault(p["playerId"], []).append((fp.name[:10], p))
    return noj, everyone


def main():
    noj, everyone = collect()
    anomaly = {pid for pid, p in everyone.items()
               if ((p["profile"] or {}).get("potentialAbility") or 0) > 200}
    normal = [p for pid, p in everyone.items() if pid not in anomaly]
    checks = {
        "matches": 9, "uniquePlayersAllTeams": len(everyone),
        "anomalyPlayers": len(anomaly),
        "normalFamiliarityRange": [min(v for p in normal for v in p["positionFamiliarities"].values()),
                                    max(v for p in normal for v in p["positionFamiliarities"].values())],
        "normalRegisteredPositionIs20": f"{sum(p['positionFamiliarities'].get(p['position']) == 20 for p in normal)}/{len(normal)}",
        "assignmentsNonNull": sum(bool(p["inPossession"] or p["outOfPossession"]) for p in everyone.values()),
    }
    players = []
    for pid, rows in noj.items():
        last = rows[-1][1]
        bad = pid in anomaly
        versions = {json.dumps(p["positionFamiliarities"], sort_keys=True) for _, p in rows}
        players.append({
            "name": last["displayName"], "shirt": last["shirtNumber"],
            "playerId": pid, "matchesInSquad": len(rows),
            "firstMatch": rows[0][0], "lastMatch": rows[-1][0],
            "registeredPosition": None if bad else last["position"],
            "familiarities": None if bad else last["positionFamiliarities"],
            "familiarityVersionsAcrossMatches": len(versions),
            "anomalyRecord": bad,
            "benchLabel2029_10_24": BENCH_LABEL.get(last["displayName"]),
        })
    players.sort(key=lambda p: p["shirt"] or 99)
    by = {p["name"]: p for p in players}
    xi = []
    for name, ip, irole, op, orole in XI:
        fam = by[name]["familiarities"]
        xi.append({"name": name, "inPossessionSlot": ip, "inPossessionRole": irole,
                   "inPossessionFamiliarity": fam[ip] if fam else None,
                   "outOfPossessionSlot": op, "outOfPossessionRole": orole,
                   "outOfPossessionFamiliarity": fam[op] if fam else None})
    out = {"definition": "適性=positionFamiliarities 1-20（.fmlensメタデータ、9試合、"
                         "選手入り最後のリビジョン）。枠=2029-10-24戦術画面の選択欄。"
                         "異常レコード(PA>200)は適性null=未確認。",
           "checks": checks, "startingXI_2029_10_24": xi,
           "positionLabels": POSITION_LABELS, "players": players}
    (F / "squad-suitability-audit-2026-12-11.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(checks, ensure_ascii=False))
    print(len(players), "nojima players")
    figure(players, xi)


def figure(players, xi):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    plt.rcParams["font.family"] = "Noto Sans CJK JP"
    cols = ["GK", "DL", "DC", "DR", "WBL", "WBR", "DM", "ML", "MC", "MR",
            "AML", "AMC", "AMR", "ST"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 7.2),
                                   gridspec_kw={"width_ratios": [1, 1.55]})
    # 左: 先発11人の枠適性（保持時=非保持時、Otakeだけ枠が動く）
    names = [r["name"].split()[-1].replace("ł","l") for r in xi][::-1]
    vals = [r["inPossessionFamiliarity"] for r in xi][::-1]
    slots = [f'{r["inPossessionSlot"]}({r["inPossessionRole"]})' +
             (f'→{r["outOfPossessionSlot"]}({r["outOfPossessionRole"]})'
              if r["inPossessionSlot"] != r["outOfPossessionSlot"] else "")
             for r in xi][::-1]
    for i, (v, s) in enumerate(zip(vals, slots)):
        if v is None:
            ax1.barh(i, 20, color="none", edgecolor="#888", hatch="///")
            ax1.text(10, i, "未確認（異常レコード）", ha="center", va="center", fontsize=10)
        else:
            ax1.barh(i, v, color="#1a7a4a" if v == 20 else "#e0a100")
            ax1.text(v - 0.3, i, str(v), ha="right", va="center",
                     color="white", fontweight="bold")
        ax1.text(20.4, i, s, va="center", fontsize=9, color="#444")
    ax1.axvline(16, color="#c0392b", ls="--", lw=1.2)
    ax1.text(16, len(xi) - 0.25, "16=前線はかなり失う帯", color="#c0392b", fontsize=9, ha="center")
    ax1.set_yticks(range(len(names)), names)
    ax1.set_xlim(0, 27); ax1.set_xticks([0, 8, 16, 18, 20])
    ax1.set_title("先発11人の枠適性（2029-10-24画面）\n非保持で枠が動くのはOtakeだけ", fontsize=12)
    ax1.set_xlabel("ポジション適性（1〜20）")
    # 右: 全20人ヒートマップ
    def band(v):
        return 0 if v is None else 1 if v <= 7 else 2 if v <= 13 else 3 if v <= 16 else 4 if v <= 19 else 5
    grid = [[band(p["familiarities"][c] if p["familiarities"] else None) for c in cols]
            for p in players]
    cmap = ListedColormap(["#cccccc", "#f2f2f2", "#f6d8a8", "#e0a100", "#7fc48f", "#1a7a4a"])
    ax2.imshow(grid, cmap=cmap, vmin=0, vmax=5, aspect="auto")
    for i, p in enumerate(players):
        for j, c in enumerate(cols):
            if p["familiarities"] and p["familiarities"][c] > 1:
                v = p["familiarities"][c]
                ax2.text(j, i, v, ha="center", va="center", fontsize=9,
                         color="white" if v == 20 else "#222",
                         fontweight="bold" if v >= 17 else "normal")
        if not p["familiarities"]:
            ax2.text(len(cols) / 2 - 0.5, i, "未確認（異常レコード）", ha="center", va="center", fontsize=10)
    ax2.set_xticks(range(len(cols)), cols)
    ax2.set_yticks(range(len(players)),
                   [f'#{p["shirt"]} ' + p["name"].split()[-1].replace("ł","l") for p in players], fontsize=10)
    ax2.set_title("ノジマ20人の適性15種のうち14種（SWは全員1で省略、空欄=1）", fontsize=12)
    fig.suptitle("自チーム適性監査（Q-022、2026-12-11）  物差しはFMPortugal要約・27.2.0前の構造のみ",
                 fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(F / "squad-suitability-audit-2026-12-11.png", dpi=150)
    print("png ok")


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""リーグのデータへ、固定軸グラフと全チーム指標一覧を差し込む（論点4）。
ユーザーが読む前提の可視化はリーグ側に寄せる。グラフは両リーグで軸範囲を統一（誇張防止）、
拾う項目も両リーグ共通の固定セット。観察テキストには触らない（VISUALSブロックだけ差し替える）。
"""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
BASE = "/home/hatch/workspace/fm-saves/exports"
D = json.load(open(f"{BASE}/team-profiles.json"))
FIGDIR = f"{BASE}/team-profiles/figs"; os.makedirs(FIGDIR, exist_ok=True)
for f in font_manager.findSystemFonts():
    if "NotoSansCJK" in f or "NotoSansJP" in f:
        font_manager.fontManager.addfont(f)
plt.rcParams["font.family"] = "Noto Sans CJK JP"
plt.rcParams["axes.unicode_minus"] = False
SHORT = {"日テレ・東京ヴェルディベレーザ":"ベレーザ","三菱重工浦和レッズレディース":"浦和","INAC神戸レオネッサ":"INAC神戸","ジェフ千葉レディース":"千葉","ちふれASエルフェン埼玉":"エルフェン","マイナビ仙台レディース":"仙台","セレッソ大阪ヤンマーレディース":"C大阪","サンフレッチェ広島レジーナ":"広島","AC長野パルセイロ・レディース":"長野","アルビレックス新潟レディース":"新潟","RB大宮アルディージャWOMEN":"大宮","ノジマステラ神奈川相模原":"ノジマ",
"川崎フロンターレ":"川崎","FC東京":"FC東京","ガンバ大阪":"G大阪","FC町田ゼルビア":"町田","横浜Fマリノス":"横浜FM","水戸ホーリーホック":"水戸","セレッソ大阪":"C大阪","鹿島アントラーズ":"鹿島","Vファーレン長崎":"長崎","ヴィッセル神戸":"神戸","京都サンガFC":"京都","浦和レッドダイヤモンズ":"浦和","清水エスパルス":"清水","ファジアーノ岡山":"岡山","ジェフユナイテッド市原千葉":"千葉","名古屋グランパスエイト":"名古屋","サンフレッチェ広島":"広島","柏レイソル":"柏","東京ヴェルディ1969":"東京V","アビスパ福岡":"福岡"}
C1, C2, MEAN = "#3a7ca5", "#c96f2e", "#888888"

def bars(ax, items, xlim, title, mean=None, color=C1, fmt="{:.2f}"):
    items = sorted(items, key=lambda x: x[1])
    ax.barh([i[0] for i in items], [i[1] for i in items], color=color, height=0.68)
    ax.set_xlim(*xlim); ax.set_title(title, fontsize=11, loc="left")
    ax.tick_params(labelsize=9)
    for i, (_, v) in enumerate(items):
        ax.text(v + (xlim[1]-xlim[0]) * 0.012, i, fmt.format(v), va="center", fontsize=8.5)
    if mean is not None:
        ax.axvline(mean, color=MEAN, lw=1, ls="--")
    ax.spines[["top", "right"]].set_visible(False)

def save(fig, name):
    fig.tight_layout(); fig.savefig(f"{FIGDIR}/{name}", dpi=150); plt.close(fig)

for lg, b in D.items():
    teams = b["teams"]; ls = b["league_stats"]; low = lg.lower()
    H = 0.40 * len(teams) + 1.4
    pm = {t: teams[t]["stats"]["per_match"] for t in teams}
    rt = {t: teams[t]["stats"]["rates"] for t in teams}
    # 1. CA平均
    fig, ax = plt.subplots(figsize=(8, H))
    bars(ax, [(SHORT[t], teams[t]["ca"]) for t in teams], (75, 132), f"{lg} CA平均（FP平均）", mean=b["league_ca"], fmt="{:.1f}")
    save(fig, f"{low}-ca.png")
    # 2. 得点とxG
    fig, axes = plt.subplots(1, 2, figsize=(9.5, H), sharey=True)
    order = sorted(teams, key=lambda t: pm[t]["goals"])
    for ax, key, title in [(axes[0], "goals", "得点/試合"), (axes[1], "expected_goals", "xG/試合")]:
        items = [(SHORT[t], pm[t][key]) for t in order]
        ax.barh([i[0] for i in items], [i[1] for i in items], color=C1, height=0.68)
        ax.set_xlim(0, 2.6); ax.set_title(title, fontsize=11, loc="left"); ax.tick_params(labelsize=9)
        ax.axvline(ls["per_match"][key], color=MEAN, lw=1, ls="--")
        for i, (_, v) in enumerate(items): ax.text(v + 0.03, i, f"{v:.2f}", va="center", fontsize=8.5)
        ax.spines[["top", "right"]].set_visible(False)
    save(fig, f"{low}-attack.png")
    # 3. 失点
    fig, ax = plt.subplots(figsize=(8, H))
    bars(ax, [(SHORT[t], pm[t]["goals_allowed"]) for t in teams], (0, 2.6), f"{lg} 失点/試合", mean=ls["per_match"]["goals_allowed"])
    save(fig, f"{low}-defense.png")
    # 4. 得点−xG（シーズン合計）
    fig, ax = plt.subplots(figsize=(8, H))
    items = sorted([(SHORT[t], rt[t]["得点−xG"]) for t in teams], key=lambda x: x[1])
    ax.barh([i[0] for i in items], [i[1] for i in items],
            color=[C2 if v < 0 else C1 for _, v in items], height=0.68)
    ax.set_xlim(-12, 12); ax.set_title(f"{lg} 得点−xG（シーズン合計）", fontsize=11, loc="left")
    ax.axvline(0, color="#444444", lw=0.8); ax.tick_params(labelsize=9)
    for i, (_, v) in enumerate(items):
        ax.text(v + (0.3 if v >= 0 else -0.3), i, f"{v:+.2f}", va="center", ha="left" if v >= 0 else "right", fontsize=8.5)
    ax.spines[["top", "right"]].set_visible(False)
    save(fig, f"{low}-gmxg.png")
    # 5. スタイル（パス成功率／プレス試行）
    fig, axes = plt.subplots(1, 2, figsize=(9.5, H), sharey=True)
    order = sorted(teams, key=lambda t: rt[t]["パス成功率"])
    for ax, vals, xlim, title, mean, fmt in [
            (axes[0], [(SHORT[t], rt[t]["パス成功率"]) for t in order], (84, 93), "パス成功率（%）", ls["rates"]["パス成功率"], "{:.1f}"),
            (axes[1], [(SHORT[t], pm[t]["pressures_attempted"]) for t in order], (30, 80), "プレス試行/試合", ls["per_match"]["pressures_attempted"], "{:.1f}")]:
        ax.barh([i[0] for i in vals], [i[1] for i in vals], color=C1, height=0.68)
        ax.set_xlim(*xlim); ax.set_title(title, fontsize=11, loc="left"); ax.tick_params(labelsize=9)
        ax.axvline(mean, color=MEAN, lw=1, ls="--")
        for i, (_, v) in enumerate(vals): ax.text(v + (xlim[1]-xlim[0]) * 0.012, i, fmt.format(v), va="center", fontsize=8.5)
        ax.spines[["top", "right"]].set_visible(False)
    save(fig, f"{low}-style.png")
    # 6. 決定機創出
    fig, ax = plt.subplots(figsize=(8, H))
    bars(ax, [(SHORT[t], pm[t]["clear_cut_chances_created"]) for t in teams], (0, 4.5), f"{lg} 決定機創出/試合", mean=ls["per_match"]["clear_cut_chances_created"])
    save(fig, f"{low}-chances.png")

    # 全チーム指標一覧＋図のブロックをリーグシートへ差し込む
    rows = ["", "<!-- VISUALS:BEGIN -->", "## 全チーム指標一覧", "",
            "| チーム | CA | 得点 | 失点 | xG | 得点−xG | パス成功率 | プレス試行 | 決定機 |", "|---|---|---|---|---|---|---|---|---|"]
    for t in sorted(teams, key=lambda t: -teams[t]["ca"]):
        rows.append(f"| {t} | {teams[t]['ca']} | {pm[t]['goals']} | {pm[t]['goals_allowed']} | {pm[t]['expected_goals']} | {rt[t]['得点−xG']:+.2f} | {rt[t]['パス成功率']}% | {pm[t]['pressures_attempted']} | {pm[t]['clear_cut_chances_created']} |")
    rows += ["", "## グラフ（軸は両リーグ共通で固定）", "",
             f"![CA平均](figs/{low}-ca.png)", "",
             f"![得点とxG](figs/{low}-attack.png)", "",
             f"![失点](figs/{low}-defense.png)", "",
             f"![得点−xG](figs/{low}-gmxg.png)", "",
             f"![パス成功率とプレス試行](figs/{low}-style.png)", "",
             f"![決定機創出](figs/{low}-chances.png)", "",
             "※ 破線はリーグ平均。得点−xGだけシーズン合計で、対象試合数はリーグで異なる（WE 10試合分／J1 28試合分）ため、絶対値の単純比較には使わない。",
             "<!-- VISUALS:END -->"]
    path = f"{BASE}/team-profiles/{low}-league-analysis.md"
    txt = open(path, encoding="utf-8").read()
    if "<!-- VISUALS:BEGIN -->" in txt:
        pre = txt[:txt.index("<!-- VISUALS:BEGIN -->")].rstrip()
        post = txt[txt.index("<!-- VISUALS:END -->") + len("<!-- VISUALS:END -->"):]
        txt = pre + "\n" + "\n".join(rows[1:-1]) + post
    else:
        marker = "## リーグ全体の観察（推論ループの入力）"
        txt = txt.replace(marker, "\n".join(rows) + "\n\n" + marker)
    open(path, "w", encoding="utf-8").write(txt)
    print(lg, "figs + table inserted")
print("done")

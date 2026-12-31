# -*- coding: utf-8 -*-
"""各チームのデータを機械可読形式（固定キー・固定順）で生成する。
論点4（2026-12-31ユーザー決定）: チームシートはAIが読み込む前提の構造化テキスト。図は入れない。
2部構成（観察の部＋知見の追記欄）は維持。追記欄は team-findings-store.json からマージ。
特徴づけは team-characterizations-draft.md（検証済み）から取り込む。
"""
import json, os
BASE = "/home/hatch/workspace/fm-saves/exports"
D = json.load(open(f"{BASE}/team-profiles.json"))
STORE = json.load(open(f"{BASE}/team-findings-store.json"))
OUT = f"{BASE}/team-profiles"
JP = {"corners":"コーナー","crossing":"クロス","dribbling":"ドリブル","finishing":"決定力","first_touch":"トラップ","free_kick_taking":"フリーキック","heading":"ヘディング","long_shots":"ロングシュート","long_throws":"ロングスロー","marking":"マーキング","passing":"パス","penalty_taking":"PK","tackling":"タックル","technique":"テクニック","aggression":"積極性","anticipation":"予測力","bravery":"勇敢さ","composure":"冷静さ","concentration":"集中力","decisions":"判断力","determination":"決断力","flair":"ひらめき","leadership":"リーダーシップ","off_the_ball":"オフザボール","positioning":"ポジショニング","teamwork":"チームワーク","vision":"視野","work_rate":"運動量","acceleration":"加速","agility":"敏捷性","balance":"バランス","jumping_reach":"ジャンプ到達点","natural_fitness":"天然の体力","pace":"ペース","stamina":"スタミナ","strength":"強さ"}
ABIL_ORDER = list(JP.keys())  # 固定順（36項目）
SLUG = {"日テレ・東京ヴェルディベレーザ":"beleza","三菱重工浦和レッズレディース":"urawa","INAC神戸レオネッサ":"inac","ジェフ千葉レディース":"jef","ちふれASエルフェン埼玉":"elfen","マイナビ仙台レディース":"sendai","セレッソ大阪ヤンマーレディース":"cerezo","サンフレッチェ広島レジーナ":"regina","AC長野パルセイロ・レディース":"nagano","アルビレックス新潟レディース":"albirex","RB大宮アルディージャWOMEN":"omiya","ノジマステラ神奈川相模原":"nojima",
"川崎フロンターレ":"kawasaki","FC東京":"fc-tokyo","ガンバ大阪":"gamba","FC町田ゼルビア":"machida","横浜Fマリノス":"yokohama-fm","水戸ホーリーホック":"mito","セレッソ大阪":"cerezo","鹿島アントラーズ":"kashima","Vファーレン長崎":"nagasaki","ヴィッセル神戸":"vissel","京都サンガFC":"kyoto","浦和レッドダイヤモンズ":"urawa","清水エスパルス":"shimizu","ファジアーノ岡山":"okayama","ジェフユナイテッド市原千葉":"jef-united","名古屋グランパスエイト":"nagoya","サンフレッチェ広島":"hiroshima","柏レイソル":"kashiwa","東京ヴェルディ1969":"verdy","アビスパ福岡":"fukuoka"}
SK = [("goals","得点"),("expected_goals","xG"),("shots","シュート"),("shots_on_target","枠内シュート"),("shots_outside_box","枠外シュート"),("assists","アシスト"),("expected_assists","xA"),("key_passes","キーパス"),("clear_cut_chances_created","決定機創出"),("passes_attempted","パス試行"),("passes_completed","パス成功"),("progressive_passes","プログレッシブパス"),("crosses_attempted","クロス試行"),("crosses_completed","クロス成功"),("dribbles","ドリブル成功"),("tackles_completed","タックル成功"),("interceptions","インターセプト"),("pressures_attempted","プレス試行"),("pressures_completed","プレス成功"),("fouls_made","ファウル"),("aerial_challenges_attempted","空中戦試行"),("distance_km","走行距離km"),("high_intensity_sprints","高強度スプリント"),("goals_allowed","失点"),("clearances","クリア")]
RK = ["パス成功率","クロス成功率","枠内率","プレス成功率","xG/シュート","得点−xG","枠外シュート率"]

# 特徴づけの下書き（検証済み）をリーグ×チーム名で取り込む
CHARS = {}
_cur_lg, _cur_team, _buf = None, None, []
def _flush():
    if _cur_lg and _cur_team and _buf:
        CHARS[(_cur_lg, _cur_team)] = " ".join(x.strip() for x in _buf if x.strip())
for line in open(f"{BASE}/team-characterizations-draft.md", encoding="utf-8"):
    s = line.rstrip("\n")
    if s in ("# WE", "# J1"): _flush(); _cur_lg, _cur_team, _buf = s[2:], None, []
    elif s.startswith("## "):
        _flush(); name = s[3:].strip()
        _cur_team = None if name == "リーグ全体の観察" else name; _buf = []
    elif _cur_team: _buf.append(s)
_flush()
missing = []
for lg, b in D.items():
    ldir = os.path.join(OUT, lg.lower()); os.makedirs(ldir, exist_ok=True)
    n = b["n_teams"]; ls = b["league_stats"]; teams = b["teams"]
    matches = round(ls["minutes"] / 990 / n)
    ca_rank = {t: i + 1 for i, t in enumerate(sorted(teams, key=lambda t: -teams[t]["ca"]))}
    for t, d in teams.items():
        s = d["stats"]; sr = d["stat_rank"]
        if (lg, t) not in CHARS: missing.append((lg, t))
        L = [f"# {t} 各チームのデータ（{lg}）", "",
             f"team: {SLUG[t]}", f"team_name: {t}", f"league: {lg}", "",
             "## 観察の部（一次データから再生成する。手で書き換えない）", "",
             f"ca_mean: {d['ca']} (rank {ca_rank[t]}/{n})",
             f"fp_count: {d['n_fp']}",
             f"sample: リーグ戦 {matches}試合分の選手スタッツ総量（GK含む）。能力値はFP平均（GK除外）",
             "", "ability (value / league_avg / dev / rank):"]
        for a in ABIL_ORDER:
            L.append(f"  {a} ({JP[a]}): {d['attr'][a]} / {b['league_attr_mean'][a]} / {d['attr_dev'][a]:+.2f} / {d['attr_rank'][a]}/{n}")
        L += ["", "stats_per_match (value / league_avg / rank):"]
        for k, jp in SK:
            L.append(f"  {k} ({jp}): {s['per_match'][k]} / {ls['per_match'][k]} / {sr[k]}/{n}")
        L += ["", "rates (value / league_avg / rank):"]
        for k in RK:
            L.append(f"  {k}: {s['rates'][k]} / {ls['rates'][k]} / {sr[k]}/{n}")
        L += ["", "characterization （特徴づけ）:", f"  {CHARS.get((lg, t), '（未登録）')}",
              "", "## 知見の追記欄（測定済みのみ）"]
        entries = []
        for item_key, es in STORE.get(lg, {}).get(SLUG[t], {}).items():
            for e in es: entries.append((e["date"], e["seed"], e.get("item_label", item_key), e["text"]))
        if entries:
            for date, seed, label, text in sorted(entries):
                L += [f"> **測定知見（{seed}・{date}）** 項目: {label}", f"> {text}", ""]
        else:
            L += ["（まだ追記なし。測定済みの知見だけが、タネIDと日付つきでここに追記される。追記の原データは別ストア team-findings-store.json にあり、再生成でも消えない）"]
        open(os.path.join(ldir, SLUG[t] + ".md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("team sheets generated:", sum(len(b["teams"]) for b in D.values()), "| characterization missing:", missing)

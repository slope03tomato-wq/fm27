# -*- coding: utf-8 -*-
"""team-profiles.json からリーグのデータとチーム別シートの数値部を生成する。"""
import json, os
D = json.load(open("/home/hatch/workspace/fm-saves/exports/team-profiles.json"))
STORE = json.load(open("/home/hatch/workspace/fm-saves/exports/team-findings-store.json"))
OUT = "/home/hatch/workspace/fm-saves/exports/team-profiles"
JP = {"corners":"コーナー","crossing":"クロス","dribbling":"ドリブル","finishing":"決定力","first_touch":"トラップ","free_kick_taking":"フリーキック","heading":"ヘディング","long_shots":"ロングシュート","long_throws":"ロングスロー","marking":"マーキング","passing":"パス","penalty_taking":"PK","tackling":"タックル","technique":"テクニック","aggression":"積極性","anticipation":"予測力","bravery":"勇敢さ","composure":"冷静さ","concentration":"集中力","decisions":"判断力","determination":"決断力","flair":"ひらめき","leadership":"リーダーシップ","off_the_ball":"オフザボール","positioning":"ポジショニング","teamwork":"チームワーク","vision":"視野","work_rate":"運動量","acceleration":"加速","agility":"敏捷性","balance":"バランス","jumping_reach":"ジャンプ到達点","natural_fitness":"天然の体力","pace":"ペース","stamina":"スタミナ","strength":"強さ"}
SLUG = {"日テレ・東京ヴェルディベレーザ":"beleza","三菱重工浦和レッズレディース":"urawa","INAC神戸レオネッサ":"inac","ジェフ千葉レディース":"jef","ちふれASエルフェン埼玉":"elfen","マイナビ仙台レディース":"sendai","セレッソ大阪ヤンマーレディース":"cerezo","サンフレッチェ広島レジーナ":"regina","AC長野パルセイロ・レディース":"nagano","アルビレックス新潟レディース":"albirex","RB大宮アルディージャWOMEN":"omiya","ノジマステラ神奈川相模原":"nojima",
"川崎フロンターレ":"kawasaki","FC東京":"fc-tokyo","ガンバ大阪":"gamba","FC町田ゼルビア":"machida","横浜Fマリノス":"yokohama-fm","水戸ホーリーホック":"mito","セレッソ大阪":"cerezo","鹿島アントラーズ":"kashima","Vファーレン長崎":"nagasaki","ヴィッセル神戸":"vissel","京都サンガFC":"kyoto","浦和レッドダイヤモンズ":"urawa","清水エスパルス":"shimizu","ファジアーノ岡山":"okayama","ジェフユナイテッド市原千葉":"jef-united","名古屋グランパスエイト":"nagoya","サンフレッチェ広島":"hiroshima","柏レイソル":"kashiwa","東京ヴェルディ1969":"verdy","アビスパ福岡":"fukuoka"}
SK = [("goals","得点"),("expected_goals","xG"),("shots","シュート"),("shots_on_target","枠内シュート"),("shots_outside_box","枠外シュート"),("assists","アシスト"),("expected_assists","xA"),("key_passes","キーパス"),("clear_cut_chances_created","決定機創出"),("passes_attempted","パス試行"),("passes_completed","パス成功"),("progressive_passes","プログレッシブパス"),("crosses_attempted","クロス試行"),("crosses_completed","クロス成功"),("dribbles","ドリブル成功"),("tackles_completed","タックル成功"),("interceptions","インターセプト"),("pressures_attempted","プレス試行"),("pressures_completed","プレス成功"),("fouls_made","ファウル"),("aerial_challenges_attempted","空中戦試行"),("distance_km","走行距離km"),("high_intensity_sprints","高強度スプリント"),("goals_allowed","失点"),("clearances","クリア")]
RK = ["パス成功率","クロス成功率","枠内率","プレス成功率","xG/シュート","得点−xG","枠外シュート率"]
for lg, b in D.items():
    ldir = os.path.join(OUT, lg.lower()); os.makedirs(ldir, exist_ok=True)
    n = b["n_teams"]; ls = b["league_stats"]
    matches = round(ls["minutes"] / 990 / n)
    teams = b["teams"]
    ca_rank = {t: i + 1 for i, t in enumerate(sorted(teams, key=lambda t: -teams[t]["ca"]))}
    # 各チームのデータ
    for t, d in teams.items():
        s = d["stats"]; sr = d["stat_rank"]
        L = [f"# {t} 各チームのデータ（{lg}）", "", "## 観察の部（一次データから再生成する。手で書き換えない）", "",
             f"一次データ: 能力値プール FP {d['n_fp']}人（CA平均 {d['ca']}、リーグ{n}チーム中 {ca_rank[t]}位）／スタッツはリーグ戦 {matches}試合分の選手スタッツ総量。",
             "", "## 特徴", "<!--CHARACTERIZATION-->", "",
             "## 能力値（FP平均、対リーグ平均）", "| 項目 | チーム | リーグ平均 | 差 | 順位 |", "|---|---|---|---|---|"]
        for a in sorted(d["attr"], key=lambda a: -abs(d["attr_dev"][a])):
            L.append(f"| {JP[a]} | {d['attr'][a]} | {b['league_attr_mean'][a]} | {d['attr_dev'][a]:+.2f} | {d['attr_rank'][a]}/{n} |")
        L += ["", "## スタッツ（チーム/試合、対リーグ平均）", "| 項目 | チーム | リーグ平均 | 順位 |", "|---|---|---|---|"]
        for k, jp in SK:
            L.append(f"| {jp} | {s['per_match'][k]} | {ls['per_match'][k]} | {sr[k]}/{n} |")
        for k in RK:
            L.append(f"| {k} | {s['rates'][k]} | {ls['rates'][k]} | {sr[k]}/{n} |")
        L += ["", "※ 能力値はプール内FPの平均（GK除外）。スタッツはGKを含む全選手の総量をチーム総出場分で換算。標本の前提はリーグのデータ参照。",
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
    # リーグシート骨格
    L = [f"# {lg} リーグのデータ", "",
         f"対象: {lg} {n}チーム。一次データ = 両セーブから抽出した選手能力値とリーグ戦選手スタッツ。集計方法と前提はスキル fm27-team-profiling 参照。",
         f"リーグ全体: FP {sum(d['n_fp'] for d in teams.values())}人、CA平均 {b['league_ca']}、スタッツは {matches}試合分。",
         "", "## チーム一覧（CA平均順）", "| チーム | FP人数 | CA平均 | 得点 | xG | 失点 | パス成功率 | シート |", "|---|---|---|---|---|---|---|---|"]
    for t in sorted(teams, key=lambda t: -teams[t]["ca"]):
        d = teams[t]; s = d["stats"]
        L.append(f"| {t} | {d['n_fp']} | {d['ca']} | {s['per_match']['goals']} | {s['per_match']['expected_goals']} | {s['per_match']['goals_allowed']} | {s['rates']['パス成功率']}% | [{SLUG[t]}.md]({lg.lower()}/{SLUG[t]}.md) |")
    L += ["", "## リーグ全体の観察（推論ループの入力）", "<!--LEAGUE-OBSERVATIONS-->", ""]
    open(os.path.join(OUT, lg.lower() + "-league-analysis.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("sheets generated:", sum(len(b['teams']) for b in D.values()), "teams")

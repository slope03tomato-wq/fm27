#!/usr/bin/env python3
"""スタッツ信頼性表（2026-12-11）を stats-reliability-2026-12-11.json から生成する。

分布の数値はすべて JSON から機械的に引く（手書きしない）。
出力: .md / .html / fig1-3.png（PDFはChromiumでHTMLから別途生成）。
"""
import json, html, pathlib, re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = pathlib.Path(__file__).resolve().parent
D = json.loads((BASE / "stats-reliability-2026-12-11.json").read_text())
G = D["groups"]
SHORT = {"gk": "GK", "def": "CB中心", "wing": "SB/WB", "dm": "DM",
         "b2b": "M(C)中心", "amc": "AM(C)", "att": "ST+ワイドAM"}
NAVY, GOLD, STEEL = "#0B2535", "#C49363", "#8597B2"
LV = {"g": ("🟢 早く信じられる", "#1E7A4C", "#E6F2EA"),
      "a": ("🟡 中くらい", "#9A6B00", "#FBF3DE"),
      "r": ("🔴 1季では信じない", "#B03A2E", "#FBEAE7")}

for f in font_manager.findSystemFonts():
    if "NotoSansCJK" in f:
        font_manager.fontManager.addfont(f)
plt.rcParams["font.family"] = "Noto Sans CJK JP"
plt.rcParams["axes.unicode_minus"] = False

def col(g, c):
    assert c in G[g]["columns"], (g, c)
    v = G[g]["columns"][c]
    assert "suspect" not in v, (g, c)
    return v

def dist(specs, dec):
    out = []
    for spec in specs:
        g, c = spec[0], spec[1]
        note = spec[2] if len(spec) > 2 else ""
        v = col(g, c)
        f = lambda x: f"{x:.{dec}f}"
        out.append(f"{SHORT[g]}{note}(n{v['n']}) {f(v['median'])} "
                   f"[{f(v['q25'])}–{f(v['q75'])}] ({f(v['min'])}–{f(v['max'])})")
    return out

# (節, 名前, 段階, 説明, 信頼できるまで, [(群,列[,注])], 小数, 今分かっていること)
R = [
("攻撃：量は早く、結果は遅い","シュート数／90","g","90分あたり何本打つか。決定機に顔を出す回数そのもの。",
"270〜450分で傾向、630〜900分で実用（再現性 r0.82〜0.89）",
[("att","Shots /90"),("amc","Shots /90"),("b2b","Shots /90")],2,
"前線評価の土台。得点より先に見る。ただし「打てる形に置かれているか」＝チームと役割の産物でもあるので、移籍先で同じ供給があるかは別問題。300分でも『よく打つ選手か』の当たりは付く。"),
("攻撃：量は早く、結果は遅い","npxG／90（PK除くxG）","g","打ったシュートの地点・形から見た『普通なら何点入るか』。PKを除くのでキッカー補正が要らない。",
"600〜900分で実用（r0.73〜0.84）",
[("att","Non-Penalty xG /90"),("amc","Non-Penalty xG /90"),("b2b","Non-Penalty xG /90"),("wing","Non-Penalty xG /90"),("def","Non-Penalty xG /90")],2,
"シュート数に質を足した本命。得点が少なくてもnpxGが高ければ『届いてはいる』。FMのxGモデル自体の癖は残るので、絶対値より同ポジション内の位置で見る。"),
("攻撃：量は早く、結果は遅い","xG／90（PK込み）","a","上のPK込み版。PKキッカーは1本で約0.75前後が乗る。",
"600〜900分が目安だがPKの有無で跳ねる",
[("att","xG /90"),("b2b","xG /90"),("wing","xG /90"),("def","xG /90")],2,
"比較にはnpxGを優先し、こちらは『PKを蹴る選手か』の確認用。ノジマでPKを蹴らない選手のxG込み評価は水増しになる。"),
("攻撃：量は早く、結果は遅い","xG／シュート（1本の質）","a","平均してどれだけ良い地点で打っているか。",
"シュート数十本では粗い。1季（前線のシュート中央値31本）でようやく傾向",
[("att","xG per Shot or Header"),("def","xG per Shot or Header")],2,
"『無理打ちが多いか、エリア内で待てるか』の型を見る材料。高い＝上手いとは限らず、供給が良いチームの置き方でも上がる。シュート数と必ずセットで読む。"),
("攻撃：量は早く、結果は遅い","得点／90","r","実際に決めた数。いちばん分かりやすく、いちばん運が混ざる。",
"2,000〜3,000分でも中程度（FW内 r0.32）。WEリーグ1季の中央値は2,250分",
[("att","Goals /90"),("amc","Goals /90"),("def","Goals /90")],2,
"1季の得点王争いは『届いた量＋上振れ』の合計。買うなら得点ではなくnpxGとシュート数で買い、得点は答え合わせに回す。逆にnpxGが高いのに得点が少ない選手は安く買える候補。"),
("攻撃：量は早く、結果は遅い","決定率・得点−xG（決定力）","r","打ったうち何%決めたか／xGより何点多く決めたか。いわゆる決定力。",
"数百シュート・複数シーズン（r0.02〜0.10＝ほぼ再現しない）",
[("amc","Conversion Rate %","・決定率%"),("b2b","Conversion Rate %","・決定率%"),("att","Over xG / Under xG per 90","・得点−xG/90")],2,
"実サッカーでは1季の上振れはほぼ運で、翌季は平均へ戻る。FMには決定力の能力値が実在するので実サッカーより本物が混ざるはずだが、前線1季31シュートでは能力と運を分けられない。決定力は能力値・スカウトで見て、スタッツでは見ない。なお前線群の決定率列（Shots Converted to Goals）は全員0の書き出しバグのため使わず、得点−xG／90で代用した。"),
("攻撃：量は早く、結果は遅い","枠内率（シュート精度）","r","打ったうち枠に飛んだ割合。",
"前線1季シュート中央値31本では誤差±8.9ポイント級。1季の順位付けには粗い",
[("att","Shots on Target %"),("amc","Shots on Target %"),("b2b","Shots on Target %")],1,
"60%と45%の差が誤差の範囲に収まってしまう分母。遠くから打つ選手ほど下がるので、地点の悪さと精度の悪さも混ざる。補助情報止まり。"),
("攻撃：量は早く、結果は遅い","オフサイド／90","r","裏を狙って引っかかった回数。",
"回数自体が少なく1季でも粗い",
[("att","Offsides /90")],2,
"『裏を狙う型かどうか』の匂い程度。多い＝悪いではなく、ライン裏への意識と出し手のタイミングの合作。採用の足切りには使わない。"),

("創造とパス：供給の量が本命","キーパス／90","g","味方のシュートに直接つながったパス。決定機の供給回数。",
"700〜1,200分（r0.80）",
[("amc","Key Passes /90"),("att","Key Passes /90"),("b2b","Key Passes /90"),("wing","Key Passes /90"),("dm","Key Passes /90"),("def","Key Passes /90")],2,
"アシストの代わりに見る本命。セットプレーキッカーは水増しされるので、流れの中かFK・CKかは能力値と役割で当たりを付ける。"),
("創造とパス：供給の量が本命","xA／90（期待アシスト）","a","出したパスが『普通なら何アシストになるか』。供給の量×質。",
"900〜1,500分",
[("amc","xA /90"),("att","xA /90"),("b2b","xA /90"),("wing","xA /90"),("def","xA /90")],2,
"キーパスより質が見えるが、大きな決定機1本で跳ねるぶん落ち着くのは少し遅い。キーパスと両方高ければ本物寄り、片方だけ突出したら平均へ引き戻して読む。"),
("創造とパス：供給の量が本命","アシスト／90","r","味方が決めて初めて付く数字。出し手半分、決め手半分。",
"1季では不安定（r0.31〜0.35）",
[("att","Assists /90"),("amc","Assists /90")],2,
"決め手の上振れ・下振れをそのまま背負う。『アシスト王』を買うのではなくキーパス／xAで買い、アシストが多いのにxAが低い選手は割高を疑う。"),
("創造とパス：供給の量が本命","パス成功率","g","出したパスが味方に届いた割合。分母が桁違いに大きい。",
"約300パス（450〜800分）で実用（r0.824）。CB1季1,725本なら誤差±0.6ポイント",
[("def","Pass Completion %"),("wing","Pass Completion %"),("dm","Pass Completion %"),("b2b","Pass Completion %"),("amc","Pass Completion %"),("gk","Pass Completion %")],1,
"いちばん早く信じられる率。ただし『安全なパスしか出さない』でも上がるので、プログレッシブパスとセットで読む。GKは長く蹴るチームかどうかで大きく動き、GK同士でも戦術差が先に立つ。"),
("創造とパス：供給の量が本命","パス数／90（関与量）","g","90分に何本パスを出すか。チームの回しの中でどれだけ触るか。",
"量の指標で数百分から傾向が見える",
[("def","Passes Attempted /90","・試行"),("wing","Passes Attempted /90","・試行"),("amc","Passes Attempted /90","・試行"),("dm","Passes Completed /90","・完了"),("gk","Passes Completed /90","・完了")],1,
"本人の能力よりチームの保持率と役割を映す鏡。『上手いか』ではなく『どう使われていたか』を読む数字。DMとGKは試行／90の列が無い群のため完了数で示した（試行と直接比べない）。"),
("創造とパス：供給の量が本命","プログレッシブパス／90","g","ボールを大きく前へ進めたパス。ビルドアップと前進の貢献。",
"600〜1,000分（r0.81）",
[("def","Progressive Passes /90"),("wing","Progressive Passes /90"),("dm","Progressive Passes /90"),("amc","Progressive Passes /90"),("gk","Progressive Passes /90")],2,
"CB・SB・DMの『運べるか』を見る本命で、パス成功率の安全運転を見抜く相方。保持率の低いチームでは機会自体が少ないので、チーム事情を一枚挟んで読む。"),
("創造とパス：供給の量が本命","ロスト／90（ボール喪失）","a","90分に何回ボールを失うか。",
"量の指標だが関与量に強く依存。1,000分前後から",
[("wing","Possession Lost /90"),("dm","Possession Lost /90"),("amc","Possession Lost /90"),("gk","Possession Lost /90")],2,
"よく触る選手・難しい場所で受ける選手ほど増える。単独で『雑』と判定せず、パス数やキーパスとの比で読む。中央で失うかどうかはこの数字では分からない（場所は2Dの領分）。"),

("運ぶ・サイド：試行は信じ、率は疑う","ドリブル成功数／90","g","抜き去った回数。FMの列は成功数で、試行数ではない。",
"実サッカーの試行数は450〜800分（r0.89）。成功数はそのぶん少し割引いて600〜1,000分",
[("att","Dribbles Made /90"),("amc","Dribbles Made /90"),("wing","Dribbles Made /90")],2,
"『仕掛ける選手か』は早く分かる。ただし成功数だけでは何回失ったかが見えないので、ロストと並べる。成功率そのものは実サッカーで r0.21 とほぼ再現しないため、本表でも率では評価しない。"),
("運ぶ・サイド：試行は信じ、率は疑う","クロス数／90","a","90分に何本上げるか。サイドの使い方の型。",
"量の指標で数百分から傾向、ただし戦術が変われば消える",
[("wing","Crosses Attempted /90"),("att","Crosses Attempted /90")],2,
"本人の武器というより前チームの設計図。ノジマで同じ本数を上げさせるかはこちらの戦術次第なので、『クロスを上げる習慣と足があるか』の確認に使う。"),
("運ぶ・サイド：試行は信じ、率は疑う","クロス成功率","r","上げたクロスが味方に合った割合。",
"最低80〜100本、信頼は150本以上。SB/WB1季の中央値は47本（誤差±5.4ポイント）",
[("wing","Crosses Completed %"),("att","Crosses Completed %"),("amc","Crosses Completed %"),("b2b","Crosses Completed %")],1,
"WEリーグの1季では分母が信頼線の1/3ほどしかない。受け手の人数と動きでも決まるので、クロスの質は能力値（クロス・テクニック）とキーパス／xAで見る。率の順位表でSBを選ばない。"),

("守備：数えるほど戦術が混ざる","タックル成功数／90","a","奪いに行って取れた回数。",
"630〜1,200分（r0.64〜0.82、研究で幅がある）",
[("dm","Tackles Won /90"),("b2b","Tackles Won /90"),("wing","Tackles Won /90"),("def","Tackles Won /90")],2,
"多い＝守備が上手い、ではない。ボールを持たれるチーム・飛び込む役割ほど増え、位置取りで先に消す選手は少なく出る。『戦う量』として読み、質は能力値と映像（2D）で。"),
("守備：数えるほど戦術が混ざる","タックル成功率","r","行ったタックルのうち取れた割合。",
"ほぼ再現しない（r0.09）。CB1季28回では誤差±9.4ポイント",
[("def","Tackles Won %"),("wing","Tackles Won %"),("dm","Tackles Won %"),("b2b","Tackles Won %")],1,
"分母が小さく、無理な場面で飛び込む選手ほど下がる逆転も起きる。採用基準から外してよい項目。"),
("守備：数えるほど戦術が混ざる","インターセプト／90","a","相手のパスを途中で読んで切った回数。",
"1,000〜1,500分（r0.71、戦術依存が強い）",
[("def","Interceptions /90"),("dm","Balls Intercepted /90"),("b2b","Balls Intercepted /90"),("att","Interceptions /90")],2,
"読みの良さと『相手がそこへ出してくる形』の合作。ブロックの設計が違えば数字は移らない。群ごとに書き出し列名が違う（Interceptions／Balls Intercepted）ため、群をまたいだ絶対値比較は控えめに。バグ疑いの派生列（Interceptions + Recoveries、Balls Recovered）は除外済み。"),
("守備：数えるほど戦術が混ざる","プレス試行／90","a","ボール保持者へ寄せた回数。",
"量の指標だがチームのプレス設計がほぼ決める。1,000分前後",
[("b2b","Pressures Attempted /90"),("dm","Pressures Attempted /90"),("def","Pressures Attempted /90")],2,
"『走って寄せる習慣があるか』の確認用。ハイプレスのチームから来た選手が高く出るのは当然で、ノジマの強度に耐えるかは運動量・スタミナの能力値と併せて見る。"),
("守備：数えるほど戦術が混ざる","クリア／90","a","危険地帯から蹴り出した回数。",
"量の指標だが押し込まれる時間の長さで決まる",
[("def","Clearances /90")],2,
"多いCBは『よく守った』より『よく押し込まれた』可能性が先。ビルドアップを担わせたいCBでは、クリアの多さはむしろ蹴ってしまう癖の疑いとして、パス成功率と並べて読む。"),
("守備：数えるほど戦術が混ざる","空中戦勝率（ヘディング）","a","競ったヘディングのうち勝った割合。身体の勝負で、率の中では再現する方。",
"80〜120回（r0.47〜0.75）。CB1季の中央値は66回（誤差±5.7ポイント）で、1季だと少し足りない",
[("def","Headers Won %"),("dm","Headers Won %"),("b2b","Headers Won %"),("wing","Headers Won %"),("att","Headers Won %")],1,
"率では例外的に使えるが、WEリーグ1季は信頼線に届かない群が多い。2季分足すか、ジャンプ到達点・強さの能力値で裏を取る。競る相手の質でも動く。"),
("守備：数えるほど戦術が混ざる","デュエル勝率","a","地上の競り合い全体で勝った割合。",
"直接の研究値は手持ちに無く、空中戦とタックル成功率の間と見る",
[("def","Duels Won %"),("dm","Duels Won % (no foul)","・ファウル除く")],1,
"定義が群で少し違ううえ、競りに行く場面の選び方で動く。補助情報として、能力値の強さ・バランスと食い違うときだけ掘る。"),
("守備：数えるほど戦術が混ざる","被ドリブル突破／90","r","1対1で抜かれた回数。",
"回数が少なく、狙われる回数自体が相手次第",
[("def","Dribbled Past /90"),("dm","Dribbled Past /90"),("wing","Dribbled Past /90"),("b2b","Dribbled Past /90")],2,
"相手が仕掛けてこない選手は0に近くなる。SBの1対1は能力値（タックル・加速力・敏捷性）と対面の質で見る方が確か。"),
("守備：数えるほど戦術が混ざる","エラー／ミス／90","r","失点や決定機につながる類のミスの記録。",
"稀な出来事で1季では数回。順位付け不能",
[("def","Errors /90"),("dm","Defensive Errors /90"),("wing","Defensive Errors /90"),("gk","Mistakes /90","・ミス")],2,
"1回の大ミスで数字が跳ねる。『ミスが多い選手』は集中力・判断力の能力値とスカウトレポートの領分で、スタッツのミス数は事件の記録として読む。"),
("守備：数えるほど戦術が混ざる","ファウル／90","a","犯したファウルの回数。荒さと戦う量の混合物。",
"量の指標で1,000分前後から型は見える",
[("dm","Fouls /90"),("b2b","Fouls /90"),("wing","Fouls /90"),("def","Fouls /90")],2,
"カードリスクの当たりにはなる。ただし止めるべき場面で止める選手も増えるので、多さ自体を欠点にしない。"),

("総合と身体","評価点（レーティング）","a","FMが試合ごとに出す総合点の平均。全部入りだが、得点と結果に引っ張られる。",
"1,200〜1,800分で中程度（r0.50前後）",
[("gk","Rating"),("def","Rating"),("wing","Rating"),("dm","Rating"),("b2b","Rating"),("amc","Rating"),("att","Rating")],2,
"当たりを付ける入口としては便利だが、勝つチーム・得点に絡む役割ほど高く出る。6.9と7.0の差に採用の可否を乗せない。分布の幅自体が狭い（四分位で0.2前後）ことも表から分かる。"),
("総合と身体","走行距離／90（km）","g","90分でどれだけ走るか。",
"身体と役割の量で、数百分から型は安定する",
[("b2b","Distance /90"),("dm","Distance /90"),("amc","Distance /90"),("wing","Distance /90")],2,
"途中出場が多い選手は短時間全力で水増しされやすい。フル出場の選手同士で比べ、スタミナ・運動量の能力値と食い違うかを見る。"),
("総合と身体","スプリント／90","a","高速で走った回数。",
"量の指標だが展開と役割で揺れる。1,000分前後",
[("wing","Sprints /90"),("amc","Sprints /90")],2,
"裏を狙う・上下動する役割ほど増える。速さそのものはペース・加速力の能力値が正で、こちらは『速さを実際に使う型か』の確認。"),

("GK：1季の分母がとにかく小さい","セーブ率","r","枠内シュートのうち止めた割合。",
"枠内250本でも r0.405。手持ちGK1季の被シュート中央値は109本（誤差±4.4ポイント）",
[("gk","Save %")],1,
"打たれるシュートの質（真正面か隅か）を区別しない。強い守備の後ろでは簡単なシュートが増えて上がりもする。1季のセーブ率順位でGKを選ばない。"),
("GK：1季の分母がとにかく小さい","xG Saved／90（期待より防いだ分）","a","打たれたシュートの質から見て、普通のGKより何点多く防いだか。実サッカーのPSxG系に当たる考え方。",
"セーブ率よりは良いが、1季109本ではまだ粗い。複数季でようやく",
[("gk","xG Saved /90"),("gk","Expected Goals Prevented (xGP)","・xGP")],2,
"GKスタッツでは本命だが、それでも1季単独で順位付けしない。能力値（反射神経・1対1・ポジショニング）とスカウトを主、これは裏取り。マイナスが大きい選手を『危ない匂い』として掘る使い方が安全。"),
("GK：1季の分母がとにかく小さい","失点／試合・無失点率","r","チームの守備全体の結果をGK1人の欄に書いたもの。",
"本人の力としては1季では分けられない",
[("gk","Goals Conceded per Game","・失点/試合"),("gk","Clean Sheets %","・無失点%"),("gk","Shots Faced /90","・被シュート/90")],2,
"被シュート／90と並べて『どれだけ忙しいチームだったか』を読むための数字。無失点の多いGKは、たいてい強いチームのGK。"),
("GK：1季の分母がとにかく小さい","GKのパス成功率・パス数","a","配球の正確さと量。ビルドアップの起点になれるか。",
"パス自体の分母は大きいが、短くつなぐか長く蹴るかの戦術で別物になる",
[("gk","Pass Completion %","・成功率%"),("gk","Passes Completed /90","・完了/90")],1,
"成功率92%前後の群と大きく下の選手が混ざるのは、ほぼチームの蹴り方の差。ノジマで短くつなぐなら、キック・パス・冷静さの能力値を主にして、これは『前チームでつないでいた経験』の確認に使う。"),
]

INTRO = """## 結論（先に）

**出場時間の足切りは、採用可否の門にしない。** 昨シーズンの出場が全くなくても、安くてすごく評判が良ければ補強すべきである（T-08の解決、2026-12-11ユーザー権限。記録は `resolved-t08-conclusion-2026-12-11.md`）。時間で切ると、いちばん安く買えるはずの「まだ出ていない良い選手」を機械的に捨てることになる。

そのうえで**スタッツをもとに採用を考えるときは、項目ごとに信頼できるまでの時間がまるで違う**ので、本表で運用する。要点は一行で言える。**「何回やるか」（量）は早く信じられ、「何回うまくいったか」（率と結果）は1季ではほぼ信じられない。** シュート数・キーパス・プログレッシブパス・パス成功率は数百〜1,000分で実用になる一方、決定率・タックル成功率・クロス成功率・セーブ率は、WEリーグ1季（出場中央値2,250分）の分母では誤差の方が選手の差より大きい。

## 使い方

1. **出場ゼロ・少時間の選手**は、スタッツではなく評判（スカウト）・能力値・価格で判断する。安くて評判が良ければ取る。スタッツが無いことは減点理由にしない。
2. **スタッツを使うときは時間（率なら試行数）に応じて重みを変える。** 本表の「信頼できるまで」に届いていない数字は、順位表の根拠にせず「匂い」として扱う。300分ならシュート数とパス成功率の傾向までは読めるが、得点・決定率・セーブ率は何も言っていないに等しい。
3. **突出した値は平均へ引き戻して読む。** 短い時間で飛び抜けた数字は、本人の力と上振れの合計で、上振れの分は次に消える。簡易な目安として、見かけの値とポジション中央値を「出場分 ÷（出場分＋本表の目安分）」の重みで混ぜると感覚が合う（例：300分で目安900分の項目なら、見かけの突出は1/4だけ信じる）。これは門にする数式ではなく、読み方の物差しである。
4. **率は分母を必ず併記する。** 「クロス成功率30%」ではなく「47本で30%（誤差±5ポイント級）」。分母の無い率は候補表に載せない。
5. **FMでは能力値が見える。** 実サッカーの研究は「能力が見えない世界でスタッツから能力を推す」話なので、決定力・1対1・クロスの質のように能力値が直接あるものは、スタッツで二重に推さず能力値とスカウトを主にする。スタッツの出番は、型と役割の確認（よく届くか、運ぶか、寄せるか）と、能力値の割に数字が食い違う選手の発見である。
6. **チームと役割を一枚挟む。** 量の数字は前チームの保持率・プレス設計・供給を映す。移れば数字は設計ごと変わるので、「ノジマの形でも同じ量が出るか」を別に問う。

再現性 r の読み方：同じ選手の数字が次の期間にもどれだけ残るかの目安で、1.0なら完全一致、0なら無関係。0.8前後は「かなり本人の型」、0.5前後は「半分ほど残る」、0.3以下は「ほぼその季の出来事」と読めばよい。
"""

LIMITS = """## 測れる範囲と限界

- 分布は**昨季WEリーグ161人、全員1,000分以上**（下限フィルタ済みで控え選手を含まない）。つまり本表の中央値は「ある程度出ていた選手たちの中での真ん中」で、出場の少ない選手をこの中央値と比べるときは母集団が違うことを意識する。
- ポジションは書き出し時の分類で実際の起用位置ではない。**wing群はSB/WB**（ウインガーではない）、**AM(C)は4人のみ**で四分位は参考値、CB中心33人・SB/WB32人・DM24人・M(C)中心14人・ST+ワイドAM41人・GK13人。
- Season列が空欄で大会範囲は不明（出場13〜43試合）。今季（2029-30）のシーズン通算選手スタッツCSVは手持ちに無いため、分布は昨季のみで作った。
- バグ疑い列は除外した：派生列の Interceptions + Recoveries／Balls Recovered（/90が非現実的）、および前線・M(C)群で全員0だった Shots Converted to Goals。
- 信頼時間の研究値は実サッカー（主に欧州男子リーグ）のもので、WEリーグやFMのマッチエンジンで測り直した値ではない。FMは能力値が結果を引っ張るぶん、決定率のような項目でも実サッカーより本物が混ざるはずだが、分母の小ささ（前線1季31シュート等）はゲームでも同じなので、段階分けはそのまま使える。研究の直接値が無い項目はと明記した。
- 誤差の±は、手持ちの分母中央値と中央値の率から計算した標準誤差の級（「真の値がこのくらいずれていても不思議でない」幅）である。

## 出典

- StatsBomb Blog Archive「Shots and Key Passes are Better than Goals and Assists」 https://blogarchive.statsbomb.com/articles/soccer/shots-and-key-passes-are-better-than-goals-and-assists/
- StatsBomb Blog Archive「Thinking About Finishing Skill」 https://blogarchive.statsbomb.com/articles/soccer/thinking-about-finishing-skill/
- StatsBomb Blog Archive「Assessing Key Passes」 https://blogarchive.statsbomb.com/articles/soccer/assessing-key-passes/
- Trainor のGK期待値モデル（PSxG系。セーブ率より被シュートの質で見る考え方。直接URLは未確認のため名称のみ）
- StatPair「Early-Season Football Stats」 https://statpair.com/blog/early-season-football-stats-signal-vs-noise-data-study
- Quant Edge Syndicate「Which football stats actually mean anything」（プレミアリーグの持続性） https://quant-edge-syndicate.netlify.app/analysis/which-football-stats-persist/
- SportRxiv 954「Year-to-Year Metric Stability in Elite Football」 https://sportrxiv.org/index.php/server/preprint/view/954 （DOI: https://doi.org/10.51224/SportRxiv.954 ）
- Marc Lamberts「Introducing xDanger」 https://marclamberts.medium.com/introducing-xdanger-one-ecosystem-for-shot-models-possession-value-models-and-ratings-a00f51663a1d
- 分布と分母：`stats-reliability-2026-12-11.json`（昨季WEリーグ161人、元CSVは fmsh_base_*.csv）
"""

def figs():
    items = [("パス成功率（約300パス）",450,800,"g"),("ドリブル試行",450,800,"g"),
             ("シュート数/90（傾向270–450）",630,900,"g"),("npxG/90",600,900,"g"),
             ("プログレッシブパス",600,1000,"g"),("キーパス",700,1200,"g"),
             ("タックル数",630,1200,"a"),("xA（推定）",900,1500,"a"),
             ("インターセプト",1000,1500,"a"),("評価点（中程度まで）",1200,1800,"a"),
             ("得点/90（でも中程度）",2000,3000,"r"),("アシスト（1季不安定）",2250,3400,"r"),
             ("決定率・得点−xG（複数季）",3000,3400,"r")]
    fig, ax = plt.subplots(figsize=(11,5.2))
    for i,(n,a,b,lv) in enumerate(items[::-1]):
        ax.barh(i, b-a, left=a, height=.58, color=LV[lv][1], alpha=.85)
        ax.text(b+40, i, f"{a:,}–{b:,}分" if b<3400 else f"{a:,}分〜", va="center", fontsize=9, color=NAVY)
    ax.set_yticks(range(len(items))); ax.set_yticklabels([x[0] for x in items[::-1]], fontsize=10)
    ax.axvline(300, color=GOLD, lw=2, ls="--"); ax.axvline(2250, color=NAVY, lw=2)
    ax.text(320, len(items)-.15, "旧・最低300分案", color="#8A6535", fontsize=9, fontweight="bold")
    ax.text(2270, len(items)-.15, "WEリーグ1季の中央値2,250分", color=NAVY, fontsize=9, fontweight="bold")
    ax.set_xlim(0,4000); ax.set_ylim(-.7, len(items)+.3)
    ax.set_xlabel("出場分（棒＝実用になるまでの目安の幅。赤はその先も中程度以下）")
    ax.set_title("図1　スタッツが信頼できるまでの時間：300分は門にならず、1季でも足りない項目がある",
                 fontsize=12, color=NAVY, fontweight="bold", loc="left")
    ax.grid(axis="x", color="#D8DEE6"); ax.set_axisbelow(True)
    for s in ("top","right","left"): ax.spines[s].set_visible(False)
    fig.tight_layout(); fig.savefig(BASE/"stats-reliability-table-2026-12-11-fig1.png", dpi=180); plt.close(fig)

    rows = [("CB パス成功率\n1,725本",0.6,"g"),("GK セーブ率\n被シュート109本",4.4,"r"),
            ("SB/WB クロス成功率\n47本",5.4,"r"),("CB 空中戦勝率\n66回",5.7,"a"),
            ("前線 枠内率\nシュート31本",8.9,"r"),("CB タックル成功率\n28回",9.4,"r")]
    fig, ax = plt.subplots(figsize=(11,4.4))
    for i,(n,e,lv) in enumerate(rows):
        ax.barh(i, e, height=.58, color=LV[lv][1], alpha=.85)
        ax.text(e+.15, i, f"±{e}ポイント", va="center", fontsize=10, color=NAVY, fontweight="bold")
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([x[0] for x in rows], fontsize=10)
    ax.invert_yaxis(); ax.set_xlim(0,12)
    ax.set_xlabel("1季（中央値の選手）の分母で生じる誤差の級（標準誤差、ポイント）")
    ax.set_title("図2　率の正体は分母：パスだけ桁が違い、他は1季でも選手の差より誤差が大きい",
                 fontsize=12, color=NAVY, fontweight="bold", loc="left")
    ax.grid(axis="x", color="#D8DEE6"); ax.set_axisbelow(True)
    for s in ("top","right","left"): ax.spines[s].set_visible(False)
    fig.tight_layout(); fig.savefig(BASE/"stats-reliability-table-2026-12-11-fig2.png", dpi=180); plt.close(fig)

    panels = [("パス成功率（%）","Pass Completion %",["def","wing","dm","b2b","amc","gk"]),
              ("プログレッシブパス/90","Progressive Passes /90",["def","wing","dm","amc"]),
              ("キーパス/90","Key Passes /90",["def","wing","dm","b2b","amc","att"]),
              ("評価点","Rating",["gk","def","wing","dm","b2b","amc","att"])]
    fig, axes = plt.subplots(2,2, figsize=(11,7))
    for ax,(title,c,gs) in zip(axes.flat, panels):
        for i,g in enumerate(gs):
            v = col(g,c)
            ax.plot([v["min"],v["max"]],[i,i], color=STEEL, lw=2, solid_capstyle="round")
            ax.plot([v["q25"],v["q75"]],[i,i], color=NAVY, lw=8, solid_capstyle="round", alpha=.9)
            ax.plot(v["median"], i, "o", color=GOLD, ms=9, mec=NAVY, mew=1.2, zorder=5)
            ax.text(v["median"], i-.32, "中央"+f"{v['median']:.2f}".rstrip("0").rstrip("."), fontsize=8.5, color=NAVY, ha="center")
        ax.set_yticks(range(len(gs)))
        ax.set_yticklabels([f"{SHORT[g]}(n{G[g]['players']})" for g in gs], fontsize=9.5)
        ax.invert_yaxis(); ax.set_title(title, fontsize=11, color=NAVY, fontweight="bold", loc="left")
        ax.grid(axis="x", color="#D8DEE6"); ax.set_axisbelow(True)
        for s in ("top","right","left"): ax.spines[s].set_visible(False)
    fig.suptitle("図3　昨季WEリーグの分布（金＝中央値、紺＝四分位、細線＝範囲。全員1,000分以上、AM(C)は4人）",
                 fontsize=12, color=NAVY, fontweight="bold", x=.02, ha="left")
    fig.tight_layout(rect=(0,0,1,.95))
    fig.savefig(BASE/"stats-reliability-table-2026-12-11-fig3.png", dpi=180); plt.close(fig)

def sections():
    out = {}
    for r in R: out.setdefault(r[0], []).append(r)
    return out

def make_md():
    s = ["# スタッツ信頼性表：何分見れば信じられるか（2026-12-11）\n",
         "補強候補のスタッツを読むための別表。分布は昨季WEリーグ161人（全員1,000分以上、ポジション別7群、`stats-reliability-2026-12-11.json`）、信頼時間は実サッカー研究と手持ち分母の計算による。分布の表記は「群(n) 中央値 [第1四分位–第3四分位] (最小–最大)」。\n",
         INTRO,
         "![図1 信頼できるまでの時間](stats-reliability-table-2026-12-11-fig1.png)\n",
         "![図2 分母と誤差](stats-reliability-table-2026-12-11-fig2.png)\n",
         "![図3 ポジション別分布](stats-reliability-table-2026-12-11-fig3.png)\n",
         "## 本表\n",
         "段階：🟢 早く信じられる（数百〜1,000分級で実用）／🟡 中くらい（1,000分超・複数材料と併せて）／🔴 1季では信じない（順位付けや足切りに使わない）。\n"]
    for sec, rows in sections().items():
        s.append(f"### {sec}\n")
        s.append("| スタッツ | 段階 | 説明 | 信頼できるまで | 中央値と分布（昨季・ポジション別） | 今分かっていること（注意・FMでの使い方） |")
        s.append("|---|---|---|---|---|---|")
        for _,name,lv,desc,trust,specs,dec,know in rows:
            d = "<br>".join(dist(specs,dec))
            s.append(f"| **{name}** | {LV[lv][0]} | {desc} | {trust} | {d} | {know} |")
        s.append("")
    s.append(LIMITS)
    (BASE/"stats-reliability-table-2026-12-11.md").write_text("\n".join(s))

def inline(x):
    x = html.escape(x)
    x = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", x)
    x = re.sub(r"`(.+?)`", r"<code>\1</code>", x)
    x = re.sub(r"(https?://[^\s）]+)", r'<a href="\1">\1</a>', x)
    return x

def md_lite(t):
    out, in_ul, in_ol = [], False, False
    for line in t.strip().split("\n"):
        line = line.rstrip()
        is_ul, is_ol = line.startswith("- "), bool(re.match(r"\d+\. ", line))
        if in_ul and not is_ul: out.append("</ul>"); in_ul=False
        if in_ol and not is_ol: out.append("</ol>"); in_ol=False
        if not line: continue
        if line.startswith("## "): out.append(f"<h2>{inline(line[3:])}</h2>")
        elif is_ul:
            if not in_ul: out.append("<ul>"); in_ul=True
            out.append(f"<li>{inline(line[2:])}</li>")
        elif is_ol:
            if not in_ol: out.append("<ol>"); in_ol=True
            out.append(f"<li>{inline(re.sub(r'^[0-9]+[.] ','',line))}</li>")
        else: out.append(f"<p>{inline(line)}</p>")
    if in_ul: out.append("</ul>")
    if in_ol: out.append("</ol>")
    return "\n".join(out)

CSS = """
@page { size: A4 landscape; margin: 12mm 11mm; }
* { box-sizing: border-box; }
body { font-family: "Noto Sans CJK JP", sans-serif; color:#1a2a36; font-size:10.5pt; line-height:1.62; margin:0; }
header { background:#0B2535; color:#EAF0F5; padding:18px 22px; border-bottom:5px solid #C49363; }
header h1 { margin:0 0 6px; font-size:19pt; line-height:1.35; }
header p { margin:0; color:#C7D2DE; font-size:9.5pt; }
h2 { color:#0B2535; font-size:13.5pt; border-left:6px solid #C49363; padding-left:9px; margin:1.15em 0 .45em; }
h3 { color:#fff; background:#0B2535; font-size:11.5pt; padding:5px 12px; margin:1em 0 0; }
p, li { margin:.35em 0; } code { background:#EEF2F6; padding:0 4px; font-size:9pt; }
img { width:100%; margin:8px 0; }
table { border-collapse:collapse; width:100%; font-size:8.7pt; line-height:1.5; }
th { background:#243E52; color:#EAF0F5; padding:5px 7px; text-align:left; }
td { border-bottom:1px solid #C3CDD8; padding:6px 7px; vertical-align:top; }
tr { break-inside: avoid; }
.badge { display:inline-block; color:#fff; border-radius:9px; padding:1px 8px; font-weight:bold; font-size:8.3pt; }
.dist { white-space:nowrap; font-size:8.4pt; }
a { color:#24506E; word-break:break-all; }
"""

def make_html():
    parts = ['<!doctype html><html lang="ja"><head><meta charset="utf-8">'
             '<title>スタッツ信頼性表（2026-12-11）</title><style>' + CSS + '</style></head><body>'
             '<header><h1>スタッツ信頼性表：何分見れば信じられるか</h1>'
             '<p>FM27 ノジマステラ 補強運用の別表（2026-12-11）｜分布＝昨季WEリーグ161人・全員1,000分以上・ポジション別7群｜'
             '表記＝群(n) 中央値 [第1四分位–第3四分位] (最小–最大)</p></header>']
    parts.append(md_lite(INTRO))
    for i in (1,2,3):
        parts.append(f'<img src="stats-reliability-table-2026-12-11-fig{i}.png">')
    parts.append("<h2>本表</h2><p>段階：<b>早く信じられる</b>＝数百〜1,000分級で実用／<b>中くらい</b>＝1,000分超・複数材料と併せて／<b>1季では信じない</b>＝順位付けや足切りに使わない。</p>")
    for sec, rows in sections().items():
        parts.append(f"<h3>{html.escape(sec)}</h3><table><tr>"
                     "<th style='width:11%'>スタッツ</th><th style='width:9%'>段階</th>"
                     "<th style='width:15%'>説明</th><th style='width:14%'>信頼できるまで</th>"
                     "<th style='width:23%'>中央値と分布（昨季・ポジション別）</th>"
                     "<th>今分かっていること（注意・FMでの使い方）</th></tr>")
        for _,name,lv,desc,trust,specs,dec,know in rows:
            label, color, bg = LV[lv]
            d = "<br>".join(f"<span class='dist'>{html.escape(x)}</span>" for x in dist(specs,dec))
            parts.append(f"<tr style='background:{bg}'><td><strong>{html.escape(name)}</strong></td>"
                         f"<td><span class='badge' style='background:{color}'>{label[2:]}</span></td>"
                         f"<td>{inline(desc)}</td><td>{inline(trust)}</td><td>{d}</td><td>{inline(know)}</td></tr>")
        parts.append("</table>")
    parts.append(md_lite(LIMITS))
    parts.append("</body></html>")
    (BASE/"stats-reliability-table-2026-12-11.html").write_text("\n".join(parts))

if __name__ == "__main__":
    figs(); make_md(); make_html()
    from collections import Counter
    print(len(R), "rows", Counter(r[2] for r in R), {k: len(v) for k,v in sections().items()})

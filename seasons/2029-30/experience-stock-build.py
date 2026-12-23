# ナレッジシート生成スクリプト（2026-12-15。旧名 experience-stock-build.py は動作維持のため据え置き）
# entries が正本データ。experience-stock.json と templates/knowledge-sheet.md の登録表を
# ここから生成する（手で二重に書かない）。実行: python3 experience-stock-build.py
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))

# フィールド: id / title / confidence / basis（信頼度の根拠）/ triggers{phases,zones,players,items,keywords}
#             / body（要点1〜3行）/ source（正本パス）/ status（有効/進化済み/失効）/ evolved_to（進化先）
E = []
def add(**kw): E.append(kw)

add(id="EXP-01", title="「出せなかった」より先に「前を向いて受けられる形があったか」を数える",
    confidence=0.85, basis="解決済み（T-06卒業）。9試合・angle取得率100%、ベレーザ鏡像対照あり。向きはキック瞬間の値という留保つき",
    triggers=dict(phases=["ビルドアップ"], zones=["ミドルサード", "ディフェンシブサード"], players=["Hazekawa", "Sasai"], items=["T-06", "T-17", "VP-01"], keywords=["前向き受け手", "未選択", "選択肢の存在", "ビルドアップ第1段"]),
    body="第1段が向きまで含めて成立していた未選択場面は左0回・右2回だけだった。選ばれなかった場面の不足は判断でなく形の少なさで説明できる。推論では選択の是非より先に、選択肢の存在を数える。",
    source="resolved-t06-conclusion-2026-12-10.md", status="進化済み", evolved_to="VP-01（観点カタログ）")

add(id="EXP-02", title="ファイナルサードの入口レーンは操作対象として薄い（到達率は横並び）",
    confidence=0.82, basis="解決済み（T-07卒業）。オープンプレー616局面の数え直し。ただし9試合・小母数で相手依存の留保あり",
    triggers=dict(phases=["ビルドアップ", "崩し"], zones=["ファイナルサード"], players=[], items=["T-07", "T-20"], keywords=["入口レーン", "エリア到達率", "付け替えの見返り"]),
    body="入口が中央でもハーフスペースでもワイドでもエリア到達率は51.6/55.1/57.8%と横並び。入口の付け替え単独の見返りは誤差の範囲で、価値の分岐は入口より先（届くか・届いた先でどう入れたか）にある。",
    source="resolved-t07-conclusion-2026-12-10.md", status="有効", evolved_to="")

add(id="EXP-03", title="エリア到達そのものは入口の選び方に依らず起きている",
    confidence=0.78, basis="解決済み（T-20卒業、ユーザー決定）。土台はT-07の実測で、本項目自身は到達後の価値の残りを未決着のまま閉じた",
    triggers=dict(phases=["崩し"], zones=["ファイナルサード", "ペナルティエリア"], players=[], items=["T-20", "T-07"], keywords=["エリア到達", "進入方法", "到達は課題でない"]),
    body="オープンプレー616局面でエリア到達342局面。到達できていないこと自体を問題にする材料はない。「入り方で価値が決まるか」の残りは決着しておらず、必要になれば新項目として立て直す。",
    source="resolved-t20-conclusion-2026-12-12.md", status="有効", evolved_to="")

add(id="EXP-04", title="走って前向きの進入は価値が高い（観察・未決着）",
    confidence=0.55, basis="T-20の観察として残置。両軍合算261局面で差は大きいが、項目と一緒に閉じられ確認用の新規母数を待たない扱い。今後の判定には使わない",
    triggers=dict(phases=["崩し"], zones=["ペナルティエリア"], players=[], items=["T-20"], keywords=["走って前向き", "進入の価値", "リード長"]),
    body="走って前向きの進入はxG/局面0.1039対 前向きでない0.0208。中程度のリード3〜14m×前向きが芯という小仮説も未確認のまま。信頼度が低く、思い出し対象にしない（記録としてのみ保持）。",
    source="resolved-t20-conclusion-2026-12-12.md", status="有効", evolved_to="")

add(id="EXP-05", title="保持の継続時間には再開の待ち時間が混ざる",
    confidence=0.88, basis="解決済み（F-15卒業・限定形）。87局面の経路分解と再現確認済み。FORMAT第9節12項へ物差しとして反映済み",
    triggers=dict(phases=["非保持", "ブロック"], zones=["ファイナルサード"], players=[], items=["F-15", "F-13", "T-21", "VP-04"], keywords=["継続時間", "待ち時間", "スローイン再開", "守らされる"]),
    body="相手ファイナルサード開始87局面の継続の72.2%は再開（スローイン/コーナー/FK）の待ち時間だった。継続時間を読むときは「最初のボールイベントからの長さ」を併記する。重さは再開より流れの中（奪取・こぼれ）に寄る。窓固定の起点でも同じ混ざりが出る（F-05再検証では代替・確保107局面は1本目まで中央値25.0秒）。起点（保持表示開始／最初のボールイベント）を測定前に固定し、感度を併記する。",
    source="resolved-f15-conclusion-2026-12-11.md", status="進化済み", evolved_to="FORMAT.md第9節12項")

add(id="EXP-06", title="スタッツは「量」は早く、「率と結果」は1季でも信じない",
    confidence=0.80, basis="解決済み（T-08）の別表。実サッカー研究と昨季WEリーグ161人の分布の突き合わせ。信頼時間は実サッカーの研究値でFMで測り直した値ではない",
    triggers=dict(phases=[], zones=[], players=[], items=["T-08", "T-19"], keywords=["スタッツ信頼度", "補強評価", "出場時間", "率の分母"]),
    body="シュート数/90やパス成功率は数百試行で傾向が読めるが、決定率・得点−xG・アシスト・成功率系は1季では誤差が選手差より大きい。時間の役割は門でなく重み。率は分母を必ず併記する。",
    source="stats-reliability-table-2026-12-11.md（結論の正本は resolved-t08-conclusion-2026-12-11.md）", status="進化済み", evolved_to="SK-12")

add(id="EXP-07", title="出場時間の足切りを補強採用の門にしない",
    confidence=0.90, basis="ユーザー権限で解決した運用決定（T-08）。実測でなく決定事項のため、根拠の強さでなく決定の確定度として高く置く",
    triggers=dict(phases=[], zones=[], players=[], items=["T-08"], keywords=["補強", "足切り", "出場ゼロ", "評判と価格"]),
    body="昨季出場ゼロでも安くて評判が良ければ補強する。スタッツが無いことは減点にしない。スタッツを使うときはEXP-06の項目別の重みで運用する。",
    source="resolved-t08-conclusion-2026-12-11.md", status="進化済み", evolved_to="SK-12")

add(id="EXP-08", title="Tomoeの戻しは「前に受け手がいない形」の帰結",
    confidence=0.83, basis="解決済み（T-10卒業、ユーザー決定＋実測）。崩し377局面の追い越し実測と9試合パスマップ。介入の見返りは未測定",
    triggers=dict(phases=["崩し"], zones=["右ワイド", "ファイナルサード"], players=["Tomoe", "Shimabukuro", "Sasai"], items=["T-10", "VP-01"], keywords=["戻し", "追い越し", "前に受け手がいない", "右サイド"]),
    body="崩しでShimabukuroがTomoeを追い越すのは377局面で7回・保持時は0回。戻しの主因は相手SBの能力差でなく、前に出せる受け手がいない形。戻した局面のゴールは0本で、前へ出せた局面からゴールが生まれている。",
    source="resolved-t10-conclusion-2026-12-12.md", status="有効", evolved_to="")

add(id="EXP-09", title="「戻し」は選手名でなくパスの方向で数える",
    confidence=0.86, basis="T-10解決時の定義確定。前進量±2mで方向を分け、Sasaiへの並行パスも戻しに数える扱いをユーザーが確認済み",
    triggers=dict(phases=["崩し", "ビルドアップ"], zones=[], players=["Tomoe"], items=["T-10"], keywords=["戻しの定義", "方向で数える", "並行パス"]),
    body="行き先の選手名でなく、前進量（+2m超=前／±2m=横／−2m未満=後ろ、後ろ＋横=戻し試行）で数える。定義を先に固定しないと、同じ現象でも本数が変わる。",
    source="resolved-t10-conclusion-2026-12-12.md", status="有効", evolved_to="")

add(id="EXP-10", title="分母の置き方が結論を作る（深い守備局面では全員戻っていて当然）",
    confidence=0.85, basis="T-04書き換えの経緯。ユーザーの指摘で旧分母（相手が自陣エリア内へ入った局面）が棄却され、深さで揃えた鏡像で再測定した",
    triggers=dict(phases=["攻撃トランジション", "ブロック"], zones=["ディフェンシブサード"], players=[], items=["T-04", "VP-02"], keywords=["分母の置き方", "相対指標", "深さ標準化", "相手の最終ライン", "種類の混入", "直接とショート"]),
    body="「カウンターの受け手がいない」は、分母を深い守備局面に置けば自明に出る。測るなら相手の最終ラインとの相対位置など、分母の自明さを外した指標にする。深さ標準化後も約40ポイント差が残った部分だけが設計差として残った。分母の中の種類の混入でも差は作られる（T-11: コーナー完了率の旧差は相手ショートコーナー12本＝全て完了の混入で、直接のみでは12.2%対10.0%と消えた）。比較の前に種類を揃える。",
    source="unresolved-reports-2026-12-10/U-04.md（2026-12-12書き換え版）", status="進化済み", evolved_to="VP-02／FORMAT.md第9節23項")

add(id="EXP-11", title="後ろ向き受領でもターンは起きる。向きは致命的でなく進み方の種類を変える",
    confidence=0.75, basis="T-04書き換え時の広い母数測定（奪回後の完了パス615局面、候補受領7局面の実測5/7）。寄せの近さで揃えた比較は未実施",
    triggers=dict(phases=["攻撃トランジション", "ビルドアップ"], zones=[], players=["Otake"], items=["T-04"], keywords=["後ろ向き受領", "ターン", "方向付けコントロール", "蹴った瞬間の向き"]),
    body="後ろ向き受領でも前進59.1%・ファイナルサード到達73.9%。受け手はボールの飛行中に向きを作り直す。蹴った瞬間の向きだけで受け手の可否を判定しない。",
    source="t04-receive-turn-2026-12-12.md（索引: analysis-data-index.md T-04節）", status="有効", evolved_to="")

add(id="EXP-12", title="集計の左右は lx+＝左で正しい。壊れるのは描画の側",
    confidence=0.95, basis="根本精査で複数系統の独立検算（公称配置×実位置150/155、キックオフ68/68、シュート149/149等）が全て同方向。反証側の候補は決定的に棄却された",
    triggers=dict(phases=[], zones=[], players=["Kitahara", "Shimabukuro"], items=["VP-06"], keywords=["左右", "座標", "lx", "描画の鏡像", "図の点検"]),
    body="集計座標の左右は確定。ただし図は鏡像になりうる（実座標図4系統＋模式図2系統で発見・修正済み）。図を出す前に既知選手（左WB Kitahara lx>0／右SB Shimabukuro lx<0）で機械検算する。",
    source="coordinate-left-right-audit-2026-12-11.md（約束はFORMAT.md第9節18項）", status="進化済み", evolved_to="FORMAT.md第9節18項／assets/pitch.py・pitch.js共通関数")

add(id="EXP-13", title="GK配球は距離そのものでなく「宛先が切り替わる境目」で顔が変わる",
    confidence=0.82, basis="T-12の9試合明細（ノジマ128／相手160局面）で距離帯×受け手・前進成分を実測。FORMAT第9節16項として併記ルール化済み",
    triggers=dict(phases=["ビルドアップ", "GK配球"], zones=["ディフェンシブサード", "ミドルサード"], players=["Iwasaki", "Kitahara", "Shimabukuro"], items=["T-12", "TI-07"], keywords=["GK配球", "距離帯", "斜めの配球", "宛先レーン", "前進成分"]),
    body="30〜40mは左SBへの斜めの配球（前進中央値20m・横28.5m）でほぼ通る。40m超は中央の競り合い球に切り替わる。距離帯を出すときは前進成分と宛先レーンを必ず併記し、距離だけで崖を語らない。",
    source="unresolved-reports-2026-12-10/U-12.md／t12-receivers-by-distance-2026-12-11.md", status="有効", evolved_to="")

add(id="EXP-14", title="50m以上のGK配球は、中央でも中央以外でもほぼ残らない（崖は40〜50mとの間）",
    confidence=0.72, basis="仙台分を足した10試合合算での掘り直し（2026-12-15）。両軍で同じ形。ただし合算は同書で初めて足したもので、T-12本体の再判定（追加3試合）には未到達のため中程度に置く",
    triggers=dict(phases=["ビルドアップ", "GK配球"], zones=["ミドルサード", "ファイナルサード"], players=["Iwasaki", "Otake"], items=["T-12", "TI-07", "VP-06"], keywords=["50m以上", "崖", "フリー受領ゼロ", "孤立", "FMの癖"]),
    body="ノジマ50m以上は成功7/46本（15.2%）、フリー受領0/46本。中央以外でも完了2/16本（12.5%）で「中央だけがダメ」は格下げ。40〜50mは付かれても収めて成功13/18本（72.2%）が残る別の帯。両軍共通の崖はFMの癖の候補も残る。",
    source="~/workspace/proactivity/2d-analysis-2026-12-15.md（材料: night-q205-t12-*.json）", status="有効", evolved_to="")

add(id="EXP-15", title="フリー受領割合の全体差は、帯の中の差より構成（距離の寄り）の差",
    confidence=0.74, basis="10試合合算の帯別分解（2026-12-15）。短い帯では両軍ほぼ同値。40〜50m帯だけ未分離で分母も小さい",
    triggers=dict(phases=["GK配球", "ビルドアップ"], zones=[], players=["Iwasaki"], items=["T-12", "VP-02"], keywords=["フリー受領", "構成差", "帯別に揃える", "仙台分52.9対50.0"]),
    body="30m未満は両軍フリー100%、30〜40mも82.4%対80.0%と並ぶ。全体差（55.2%対68.5%）は短い帯の占める割合の差で説明できる。仙台分の52.9%対50.0%の互角も、相手が長い球に寄った試合の見かけとして読む。",
    source="~/workspace/proactivity/2d-analysis-2026-12-15.md", status="進化済み", evolved_to="SK-13")

add(id="EXP-16", title="広がりは奪取の瞬間でなく、保持を続けた先に現れる",
    confidence=0.78, basis="ボロノイ全10試合の集計（1秒サンプリング）。傍証レイヤーであり、未解決項目の分母とは混ぜていない。保持表示の登録遅れ（中央値1.75秒）の留保つき",
    triggers=dict(phases=["保持", "攻撃トランジション"], zones=[], players=[], items=["F-05", "VP-03"], keywords=["ボロノイ", "支配面積", "保持継続", "奪回直後"]),
    body="支配面積シェアは奪回直後44.5%→保持7〜15秒54.4%→30秒超72.6%と単調に上がる。奪回直後のチームはまだブロックの形。失った直後は60.2%と広いまま残るが、それだけで危険とは言えない（守備トランジションの被シュートは厚くない）。",
    source="voronoi-all-matches/voronoi-analysis-deep-2026-12-13.md", status="進化済み", evolved_to="SK-23")

add(id="EXP-17", title="Sasaiの周りは保持が続いても開かない（窮屈さは構造的）",
    confidence=0.76, basis="ボロノイ全10試合で再現（保持30秒超でも122m²・先発最小クラス）。ユーザーの「キープ時間が短い」観察と整合。傍証レイヤー",
    triggers=dict(phases=["保持", "崩し"], zones=["右ハーフスペース", "ライン間"], players=["Sasai"], items=["T-02", "VP-03"], keywords=["ボロノイ", "支配面積", "ライン間", "キープ時間"]),
    body="Sasaiの支配面積は局面によらず先発最小クラスで、保持が長く続いても開かない。空間の狭さは局面のせいでなく受け位置そのものの性質として読むのが現時点では妥当。",
    source="voronoi-all-matches/voronoi-analysis-deep-2026-12-13.md", status="有効", evolved_to="")

add(id="EXP-18", title="DM枠は非保持で最も縮む（個人でなく枠の形）。ただし疲労への因果は未検証",
    confidence=0.73, basis="ボロノイ全10試合で非保持/保持比0.17〜0.65と全試合再現。交代で入るNakaoでも同水準（比0.36）で再現したため「個人」でなく「DM枠の形」へ読み替え（2026-12-15、F-13 v2棚卸し）。面積→疲労の因果は未検証のため、形の事実としてのみこの信頼度",
    triggers=dict(phases=["非保持", "ブロック"], zones=["ミドルサード"], players=["Barreiros", "Nakao"], items=["F-13"], keywords=["ボロノイ", "支配面積", "ブロックの底", "DMの縮小", "DM枠", "枠の形"]),
    body="Barreirosの面積は保持301m²→非保持91m²と全選手最大の落差で、全10試合で再現する。一方で保持30秒超では先発最大級（479m²）に広がる両極端の選手。交代で入るNakaoでも保持266.6m²→非保持95.2m²（比0.36、試合別0.23〜0.48）と同水準で、個人の性質でなくDM枠の形として読む。疲労との接続は別項目（EXP-19）として低く置く。",
    source="voronoi-all-matches/voronoi-analysis-deep-2026-12-13.md", status="進化済み", evolved_to="SK-23")

add(id="EXP-19", title="Barreirosの面積の縮小がDMの早期疲労の原因かもしれない（仮説のみ）",
    confidence=0.40, basis="傍証の接続のみ。因果の測定は無く、F-13側でも疲労の絵は3方向とも出ていない。思い出し対象にしない",
    triggers=dict(phases=["非保持"], zones=[], players=["Barreiros"], items=["F-13"], keywords=["疲労", "面積と疲労", "因果未検証"]),
    body="「密集した守備の形で走らされる量が多いから疲れる」という仮説としてのみ保持する。面積の事実（EXP-18）と混ぜて語らない。",
    source="voronoi-all-matches/voronoi-analysis-2026-12-13.md", status="有効", evolved_to="")

add(id="EXP-20", title="長く持たれたときの面積低下は「支配された」でなく「ブロックが沈んだ」形",
    confidence=0.75, basis="ボロノイ全10試合。相手保持30秒超でシェア33.0%・縦21.9m。現戦術（ローライン＋コンパクト）の意図と整合する読みで、傍証レイヤー",
    triggers=dict(phases=["非保持", "ブロック"], zones=["ディフェンシブサード"], players=[], items=["F-13", "VP-08"], keywords=["ボロノイ", "ブロックの沈み", "コンパクト", "ローライン"]),
    body="相手保持が30秒を超えるとノジマは深くコンパクトに沈む。面積シェアの低下だけを「押されている」証拠にしない。面積は良し悪しでなく形の事実として読む。",
    source="voronoi-all-matches/voronoi-analysis-deep-2026-12-13.md", status="進化済み", evolved_to="SK-23")

add(id="EXP-21", title="Shimabukuroは全局面で幅を保つ（右SB受領の追い風）",
    confidence=0.71, basis="ボロノイ全10試合で非保持/保持比0.76〜1.43と最も安定。T-22本体の測定とは別の傍証",
    triggers=dict(phases=["保持", "非保持"], zones=["右ワイド"], players=["Shimabukuro"], items=["T-22"], keywords=["ボロノイ", "幅の担保", "右SB"]),
    body="右サイドの幅は局面によらずShimabukuroが一人で担保している形。T-22（右SBのミドルサード受領で前へ届く）の追い風としてのみ使う。",
    source="voronoi-all-matches/voronoi-analysis-deep-2026-12-13.md", status="有効", evolved_to="")

add(id="EXP-22", title="Otakeの孤立は全10試合で一貫している",
    confidence=0.72, basis="ボロノイ全10試合で全局面最小（保持80〜123m²）。T-18本体（判断点1,553回）とは別の傍証レイヤー",
    triggers=dict(phases=["保持", "崩し"], zones=["ファイナルサード"], players=["Otake"], items=["T-18"], keywords=["ボロノイ", "孤立", "最前線", "受け手に選ばれにくい"]),
    body="Otakeの支配面積は全局面で最小クラスが全10試合続く。T-18（開いている場面自体が少ない）と同じ方向の傍証として置き、本体の分母には混ぜない。",
    source="voronoi-all-matches/voronoi-analysis-deep-2026-12-13.md", status="有効", evolved_to="")

add(id="EXP-23", title="「受け手がいた」こと自体は両軍共通。差はその先（移行と到達後の価値）に出る",
    confidence=0.70, basis="仙台戦1試合の鏡像切り出し（ノジマ起点35／相手28局面）。1試合の実測のため上限をこの値に置く",
    triggers=dict(phases=["ビルドアップ", "保持"], zones=["ミドルサード"], players=[], items=["VP-01", "VP-08"], keywords=["鏡像", "受け手の存在", "内側への移行", "起点あたりxG"]),
    body="仙台戦では前向きの内側受け手ありはノジマ28/35（80%）対相手21/28（75%）とほぼ同じ。差は内側への移行（37%対11%）と起点あたりxG（0.0203対0.0006）に出た。受け手の有無だけで自軍の強み・弱みを語らない。",
    source="matches/2029-10-27-sendai/postmatch-review-noel-sheet-2026-12-13.md", status="有効", evolved_to="")

add(id="EXP-24", title="セーフティ接続のある奪取局面から得点が生まれた（仙台戦の形）",
    confidence=0.65, basis="仙台戦1試合（奪取105局面・セーフティ接続37、得点2本とも同形）。分母はあるが独立観測は1試合のみのため思い出し対象にしない",
    triggers=dict(phases=["攻撃トランジション"], zones=[], players=["Viklund", "Sasai"], items=["F-05"], keywords=["セーフティ接続", "奪取直後", "A-1第4段"]),
    body="仙台戦の得点2本はどちらも奪取→セーフティ接続→手前側の線から進入→本人が打った形。ただしF-05の方向の分母とは別軸の観察で、再判定の材料にはしない。",
    source="matches/2029-10-27-sendai/postmatch-review-noel-sheet-2026-12-13.md", status="有効", evolved_to="")

add(id="EXP-25", title="ゼロや極端な結果が出たら、まず定義と集計の仕組みを疑う",
    confidence=0.87, basis="複数回の実例で再現した方法の教訓（xG累積差分の取りこぼし、保持表示の登録遅れ中央値1.75秒、着地判定の誤り等）。FORMAT第9節1〜3項へ反映済み",
    triggers=dict(phases=[], zones=[], players=[], items=["VP-06", "VP-07"], keywords=["定義を疑う", "xG帰属", "登録遅れ", "極端な結果", "ユーザーの違和感"]),
    body="ユーザーの「あるはずだ」「おかしくないか」は、データと定義を点検する合図。xGはシュート単位帰属のみ、回収は着地後の最初のボールイベントで数える。極端な数字は提出前に定義側から点検する。",
    source="analysis-data-index.md §1（FORMAT.md第9節1〜3項）", status="進化済み", evolved_to="FORMAT.md第9節／fmlens_metrics.py")

add(id="EXP-26", title="局面数が多くても独立な観測は1試合だけ、ということがある",
    confidence=0.84, basis="F-14の実例で確定した読み方。VP-02へ進化済み。当初のビハインド86局面は全てベレーザ戦＝実質1観測。2026-12-14の仙台分反映で99局面・実質2試合／2相手（進捗99/200）へ時点更新",
    triggers=dict(phases=["非保持"], zones=[], players=[], items=["F-14", "VP-02"], keywords=["独立観測", "局面数と試合数", "相手依存", "スコア状態"]),
    body="分母の局面数と並べて、試合数・相手数・選手数を必ず併記する。1試合に集中した局面の山は、1つの観測として扱い、支持度を動かさない。",
    source="unresolved-reports-2026-12-10/U-14.md／football-analysis-perspectives.md VP-02", status="進化済み", evolved_to="VP-02（観点カタログ）")

add(id="EXP-27", title="GKの利き足が斜め配球の左右の偏りを作るかもしれない（未分離）",
    confidence=0.58, basis="右利きGK5人では30〜40mの配球が左16・右2と偏るが、左利きGKの標本が0で、FMの既定（左CB経由等）と分離できていない",
    triggers=dict(phases=["GK配球", "ビルドアップ"], zones=[], players=["Iwasaki"], items=["T-12", "VP-06"], keywords=["利き足", "左への斜め", "右利きGK", "未分離"]),
    body="Iwasaki（右20/左5）の30〜40m配球は左に寄る。利き足説とエンジン既定説は未分離のため、思い出し対象にせず、相手GKの利き足確認が進んだら再評価する。",
    source="unresolved-reports-2026-12-10/U-12.md（T-12左右・Kitahara調査）", status="有効", evolved_to="")

# --- 2026-12-15 A-1 v2書き換え時の棚卸しで追加（未解決レポート11本から） ---
add(id="EXP-28", title="相手の交代はFMではほぼ固定の時計で、終盤の山は交代直後でなく交代の空白に立つ",
    confidence=0.72, basis="9試合の実測で再現。ただし交代・疲労・時間は分離不能のため上限を抑える",
    triggers=dict(phases=["非保持"], zones=[], players=[], items=["F-13"], keywords=["交代の時計", "交代の空白", "FMのAI交代"]),
    body="相手の交代28回は46.9〜70.6分に19回、84.3〜89.4分に9回で、70.6〜84.3分は9試合を通して0回。被シュートの山の芯75〜84分はその空白に立ち、相手の交代から5分以内（60〜84分で1/70局面）が最も静かだった。",
    source="unresolved-reports-2026-12-10/U-13.md（F-13）§2", status="有効", evolved_to="")

add(id="EXP-29", title="1本の軽さと時間あたりの重さは別々に読む（終盤は1本が軽くても時間あたり被xGが最重になりうる）",
    confidence=0.74, basis="2026-12-11夜の再検証（Q-037＋Q-041）で、分母・帯のずらし・1試合抜きの感度でも残った。ただし9試合の母数",
    triggers=dict(phases=["非保持"], zones=[], players=[], items=["F-13"], keywords=["実時間あたり", "xG/本とxG/時間の分離", "終盤"]),
    body="オープンプレー被シュートは75分より前4.15本/90→75分以降8.86本/90、芯の75〜84分は12.22本/90。xG/本は0.113→0.075と軽くなるが、時間あたり被xGは0.469→0.665/90と重くなる。「軽いから守り切れている」とは書けない。",
    source="unresolved-reports-2026-12-10/U-13.md（F-13）§2再検証（正本は recheck-2026-12-11-night-f13.md）", status="進化済み", evolved_to="SK-24")

add(id="EXP-30", title="右SB到達の値打ちは、届いた後の質でなく届く頻度の側に寄る（発見標本の記述）",
    confidence=0.60, basis="発見標本のみの記述で、判定は新規分待ちのため思い出し対象にしない水準",
    triggers=dict(phases=["ビルドアップ"], zones=["右ワイド"], players=["Shimabukuro"], items=["T-22"], keywords=["下流", "到達後の質", "届く頻度"]),
    body="到達143回のエリア到達58.7%・シュート12.6%は、他の味方の到達1,150回（エリア59.4%・シュート11.4%）とほぼ同じ。到達後の厚さは主張しない。",
    source="unresolved-reports-2026-12-10/T-22.md §2（正本は right-sb-downstream-2026-12-11.md）", status="有効", evolved_to="")

add(id="EXP-31", title="窓を固定すると確保の優位は消え、差は60秒以降とセットプレー経路に残る",
    confidence=0.70, basis="9試合・主範囲581局面・18層標準化で実施済みの実測。ただし卒業判定は新規分待ちで、総価値は未分離のため中程度",
    triggers=dict(phases=["攻撃トランジション"], zones=[], players=[], items=["F-05", "VP-03"], keywords=["窓固定", "同一局面シュート率", "60秒以降", "セットプレー経路"]),
    body="同一局面シュート率は保持の長さの産物を含む。主窓30秒では確保3.5%対前4.7%で優位なし、差の本体は60秒以降とセットプレー経路にある。確保が得だという読みは窓を固定すると支えられない。",
    source="unresolved-reports-2026-12-10/U-05.md §2／f05-window-fixed-2026-12-11.md", status="進化済み", evolved_to="SK-25")

add(id="EXP-32", title="条件文は満たす割合が高すぎると何も選り分けない（判別力を先に出す）",
    confidence=0.80, basis="セーフティ条件が親セル50局面中47局面＝94.0%を満たし格下げの直接理由になった実測。T-12でも緩い条件のつなぎ先が38/38・27/27で同じ型が再現",
    triggers=dict(phases=[], zones=[], players=[], items=["F-05", "T-12"], keywords=["判別力", "条件の満たす割合", "セーフティ条件", "つなぎ先"]),
    body="原則の条件文や「受け手あり」の二値を作ったら、まず満たす割合を出す。高すぎれば物差しとして機能していないので、連続量（最寄り相手の距離）へ替える。",
    source="unresolved-reports-2026-12-10/U-05.md §2／U-12.md §2", status="進化済み", evolved_to="SK-14")

add(id="EXP-33", title="セルのxG合計は少数局面に集中し、順位は1〜2局面で動く",
    confidence=0.75, basis="横102局面のxGは上位3局面で55.8%、上位局面抜きの感度まで実測済み",
    triggers=dict(phases=["攻撃トランジション"], zones=[], players=[], items=["F-05", "VP-02"], keywords=["上位局面の集中", "セルの脆さ", "1局面抜き感度"]),
    body="セル単位の順位は材料にせず束で比べる。上位局面を抜いた値を併記してから差を読む。",
    source="unresolved-reports-2026-12-10/U-05.md §2", status="進化済み", evolved_to="SK-15")

add(id="EXP-34", title="番号の系統が2つある場所では、片方だけが静かに消える",
    confidence=0.90, basis="全121本のスクリプト監査で確定した事実。イベント側のチーム内番号とフレーム側の通し番号の取り違えで、母数がホーム6試合80局面→9試合128局面に訂正された",
    triggers=dict(phases=[], zones=[], players=[], items=["T-12", "VP-06", "VP-07"], keywords=["スロット番号", "チーム内番号", "通し番号", "片側だけ件数が細い"]),
    body="「ある試合だけ0件」「片側だけ件数が細い」はサッカーの発見である前に番号の取り違えを疑う。定数は自前で定義せず共有モジュールから借りる。",
    source="daytime-slot-audit-scrutiny-2026-12-11.md／unresolved-reports-2026-12-10/U-12.md §1", status="進化済み", evolved_to="SK-16")

add(id="EXP-35", title="2つの記録量が完全に一致したら、独立した証拠として数えない",
    confidence=0.85, basis="T-12の母数内288局面で回収と完了が局面単位で完全一致し、未完了率も種別とほぼ同一であることを実測で確認",
    triggers=dict(phases=[], zones=[], players=[], items=["T-12"], keywords=["回収と完了", "未完了率と種別", "独立証拠", "言い換え"]),
    body="未完了率は種別の言い換えであり、実質の証拠は「次のボールイベントのチーム」に置く。一致する量を2つの証拠として数えない。",
    source="unresolved-reports-2026-12-10/U-12.md §1・§3仮説F", status="進化済み", evolved_to="SK-17")

add(id="EXP-36", title="GK頻度の差は、つなぎ先の有無では説明できない（仮説Kはこの形では不支持）",
    confidence=0.60, basis="実測で頻度差はつなぎ先なし層でむしろ拡大（61.8%対32.6%）。ただし状況未調整で、残りは選択・指示・能力・状況の混ざりとして未分離のため低め。思い出し対象にしない",
    triggers=dict(phases=["ビルドアップ", "GK配球"], zones=[], players=["Iwasaki"], items=["T-12", "TI-07"], keywords=["頻度の差", "つなぎ先では消えない", "不支持"]),
    body="EXP-13／15（宛先の境目・構成の差）では頻度そのものは説明できない。形が効いていたのは守り切った直後65本の層だけだった。",
    source="t12-remaining-2026-12-11.md／unresolved-reports-2026-12-10/U-12.md §2", status="有効", evolved_to="")

add(id="EXP-37", title="初球だけ見ると「短く出して結局長く蹴る」移行を見かけの改善と拾う",
    confidence=0.65, basis="1回集計。自陣サードから40m以上を蹴った局面は46.9%対48.1%とほぼ並ぶ。因果・介入の見返りは未測定のため中程度。思い出し対象にしない",
    triggers=dict(phases=["ビルドアップ", "GK配球"], zones=[], players=["Iwasaki"], items=["T-12", "TI-07"], keywords=["蹴り直し", "初球だけの指標", "見かけの改善"]),
    body="GK配球の指標は初球だけでなく、自陣サードからの蹴り直しを併記する。",
    source="gk-short-then-long-2026-12-11.md／unresolved-reports-2026-12-10/U-12.md §2", status="有効", evolved_to="")

add(id="EXP-38", title="パスの量と決定機（xG）は別々に判定する。量が本物でもxGは逆転しうる",
    confidence=0.74, basis="9試合・スコア／時間帯／相手の単独標準化を経たが、同時調整不可・セットプレー除外版未集計のため上限を抑える",
    triggers=dict(phases=["保持", "ビルドアップ"], zones=[], players=["Hazekawa"], items=["T-17"], keywords=["量とxGの分離", "同点で逆転", "指標ごとに判定"]),
    body="完了パスは3状態すべてで100〜132本/90低い一方、同点のxGは不在1.80対両名1.03と逆転。被xGも不在の方が低い。「抜けると攻守とも崩れる」形ではない。",
    source="unresolved-reports-2026-12-10/U-17.md §2", status="進化済み", evolved_to="SK-26")

add(id="EXP-39", title="再配分の会計は、編成分の置き方（本人の置き場所）で結論が動く",
    confidence=0.68, basis="1回の内訳測定で置き方により−16〜+9本/90、本人分だけで19ポイント動くことを実測。方法依存の教訓として強いが、再現確認は1系統のみのため思い出し対象外の帯",
    triggers=dict(phases=[], zones=[], players=["Hazekawa", "Kiryu"], items=["T-17", "T-19"], keywords=["再配分", "編成分", "会計の置き方", "同選手内"]),
    body="「再配分はほぼ完了」とは置き方次第で言えない。どの置き方でも差の大半は同選手内で、未完了パスは同数＝奪われるのでなく出す回数が減る。",
    source="t17-t19-breakdown-2026-12-11.md（U-17.md／U-19.md §2に統合済み）", status="有効", evolved_to="")

add(id="EXP-40", title="中央の第1段受け手は、選ばれるか以前に「空いて近い瞬間」自体が稀",
    confidence=0.80, basis="本体集計の判断点1,553回、ベレーザ除外でも同形、局面単位への畳み直しでも距離の読みが残った。再検証2で判定は動かず材料併記",
    triggers=dict(phases=["崩し"], zones=["ファイナルサード中央", "ペナルティエリア"], players=["Otake"], items=["T-18", "VP-01"], keywords=["フリー＋コース非遮断", "空いた場面の稀さ", "エリア内3回"]),
    body="ファイナルサード中央の判断点1,553回中フリー＋コース非遮断は115回（7.4%）、エリア内では622回中3回のみ。「空いているのに出していない」が常態ではない。EXP-22（ボロノイ傍証の孤立）とは別レイヤーの本体側の裏付け。",
    source="unresolved-reports-2026-12-10/U-18.md §2、t18-otake-not-chosen-2026-12-11.py/.json", status="有効", evolved_to="")

add(id="EXP-41", title="受け手の選ばれ方は、空き方より出し手からの距離でほぼ単調に分かれる",
    confidence=0.78, basis="判断点1,553回の距離帯別で単調、選ばれた側13.0m対選ばれなかった側21.16m。局面単位の再検証2でも残った。ただし1選手・9試合",
    triggers=dict(phases=["崩し", "保持"], zones=[], players=["Otake"], items=["T-18", "VP-01"], keywords=["距離で分かれる", "15m未満", "近い出し手"]),
    body="距離帯別の選択は15m未満313回で31回→25〜30m445回で2回と単調に低下する。問いは「回数を増やす」から「近い出し手と付かれていない瞬間をどう作るか」へ移る。",
    source="unresolved-reports-2026-12-10/U-18.md §2、recheck-2-2026-12-11-night.md", status="進化済み", evolved_to="SK-27")

add(id="EXP-42", title="受領の取り分（シェア）はチームの回りが悪いほど上がりうる。必ず/90と対で読む",
    confidence=0.80, basis="2026-12-12承認B-4で判定条件として事前固定された物差し＋T-19実測で運用。EXP-06の個別形だが、シェア指標固有の罠として独立登録",
    triggers=dict(phases=["保持"], zones=[], players=["Kiryu", "Hazekawa"], items=["T-19", "T-17"], keywords=["取り分", "シェア", "/90と対", "再配分含み"]),
    body="Kiryuの取り分13.6%は、チーム完了パスが悪い区間（362.0/90）の中で出ており、ハブ不在の再配分含み。単独で「Hazekawa並み」と読まない。",
    source="unresolved-reports-2026-12-10/U-19.md §1・§5", status="進化済み", evolved_to="SK-28")

add(id="EXP-43", title="同じ区間を共有する2項目では、同じ数字を独立した根拠にしない",
    confidence=0.85, basis="T-17／T-19が同一区間を共有する実例で運用が明記された方法の教訓。EXP-26（独立観測）の項目間版",
    triggers=dict(phases=[], zones=[], players=["Hazekawa", "Kiryu"], items=["T-17", "T-19", "VP-02"], keywords=["区間の共有", "二重計上", "独立した根拠にしない"]),
    body="Kiryuの取り分の約70%はHazekawa不在区間と重なる。片方の数字をもう片方の裏付けに使うと、独立観測を水増しする。",
    source="unresolved-reports-2026-12-10/U-17.md §4論点2、U-19.md §4", status="進化済み", evolved_to="SK-17")

add(id="EXP-44", title="距離の境界で切る前に、完了・未完了で先に分ける（「ロング」は出口と蹴らせた球の混ぜ物）",
    confidence=0.75, basis="9試合・相手GKロング131本の内訳付けを実施済み。ワイド48本が完了25本＝距離中央値38.7mと未完了23本＝58.9mの2群だった実測。ただし項目自体は未解決で再現待ちのため0.7台",
    triggers=dict(phases=["GK配球", "プレス"], zones=["ワイド"], players=[], items=["T-09", "T-12"], keywords=["距離境界", "完了で先に分ける", "出口と蹴らせたロングボール"]),
    body="「30m超」のような距離の境界は、ビルドアップの出口（短めで通る球）と蹴らせた本当のロングボール（長くて競り合いになる球）を同じ母数に入れる。GK配球の集計では距離だけでなく完了・未完了で先に分ける。EXP-13（宛先レーンと前進成分の併記）とは別軸。",
    source="unresolved-reports-2026-12-10/U-09.md §1・§4論点3", status="進化済み", evolved_to="SK-29")

add(id="EXP-45", title="入口の発生率でなく、同一局面の下流の重さで損を測る",
    confidence=0.74, basis="完了25本の同一局面を最後まで追い、対照306局面と比べた実測。ただし25本の記述で再現待ちのため中程度",
    triggers=dict(phases=["プレス", "ビルドアップ"], zones=[], players=[], items=["T-09"], keywords=["下流", "機会費用", "xG/局面", "損の置き場所"]),
    body="ワイド出口の完了率は52.1%と高くても、下流はシュート2本・xG0.056で対照より軽く、重要度は発生率でなく下流の重さで下がった。優先順位は発生率でなく損失の大きさで決める。",
    source="unresolved-reports-2026-12-10/U-09.md §2下流・§4重要度見直し", status="進化済み", evolved_to="SK-30")

add(id="EXP-46", title="窓を広げて伸びないことは「続きがない」証拠にならない（続きが速く起きていれば増分は小さい）",
    confidence=0.80, basis="自軍コーナー49本の明細で訂正が確定し、ユーザー承認済み。第二波7本のうち6本が15秒以内だった実測。方法の教訓として複数項目へ転用できる",
    triggers=dict(phases=["セットプレー", "第2波"], zones=[], players=[], items=["T-11", "VP-04"], keywords=["窓の増分", "第二波", "続きは明細で追う"]),
    body="「30秒まで広げてもxGが微増しかしない」ことから「第二波はほぼ存在しない」と推論したのは誤りだった。実際は第二波が15秒以内に速く起きていたため増分が小さかった。窓の増分でなく、イベントの連鎖（E1→E2→シュート）を明細で追って初めて続きの有無が分かる。",
    source="unresolved-reports-2026-12-10/U-11.md §2訂正1", status="進化済み", evolved_to="SK-18")

add(id="EXP-47", title="ずれる物差しは、直せなければ比較の両側に同じずれを当てる／位置を揃えても状況が重なる層が無ければ判定できない",
    confidence=0.70, basis="基準線測定Q-004を実施済み。E2起点の物差しを両側で揃える設計は確定したが、判定自体は「できず」に終わったため下限の0.70",
    triggers=dict(phases=["セットプレー", "崩し"], zones=[], players=[], items=["T-11"], keywords=["基準線", "標準化", "起点の物差し", "状況の重なり"]),
    body="E2は拾った瞬間ではない（中央値3.75秒・11.5mのずれ）が、基準線側にも同じ取り方を当てることで相殺できる。距離帯×レーンで開始位置を揃えても、相手人数が違う層や基準線0局面の層が残れば判定はできない。「支持されず」と書かず「重なり待ち」とする。",
    source="unresolved-reports-2026-12-10/U-11.md §1・§2（正本は t11-baseline-2026-12-11.md 第5・6節）", status="進化済み", evolved_to="SK-31")

add(id="EXP-48", title="代償と見返りは同じ試行分母で並べる（喪失回数分母は代償の主判定だけに残す）",
    confidence=0.80, basis="実測の結論でなく、2026-12-11にユーザー確定した測定設計であるため、EXP-07と同様に「決定・設計の確定度」として置く。見返りと代償の実測自体は未実施",
    triggers=dict(phases=["ビルドアップ"], zones=["中央レーン"], players=[], items=["T-21", "T-18"], keywords=["見返りと代償", "試行1回あたり", "代償だけ見ない"]),
    body="喪失回数を分母にすると通った分が見えず「代償だけ見て中央をさらに避ける」失敗形を再生産する。代償の重さの主判定は喪失回数のまま残し、交換の比較だけ両辺を「中央へ入れた試行」1回あたり（主分母は局面内最初の試行）に揃える。",
    source="unresolved-reports-2026-12-10/T-21.md §1分母の揃え方・§4失敗形", status="進化済み", evolved_to="SK-19")

add(id="EXP-49", title="差の置き場所は鏡像の水準で決める（中央が悪いのではなく、中央以外が良いのかもしれない）",
    confidence=0.62, basis="発見標本9試合のみで未分離。中央のxG/回は両軍で近い（0.0039対0.0047）一方、中央以外だけが違うという水準の置き場所の観察。判定には使わず記録として保持する水準",
    triggers=dict(phases=["守備トランジション"], zones=["中央", "中央以外"], players=[], items=["T-21"], keywords=["鏡像", "水準の置き場所", "強みの裏面"]),
    body="自軍内の差（中央3.5%対中央以外0.9%）だけ見ると「中央が危ない」に読めるが、鏡像と水準を並べると「中央は普通で、中央以外で打たれにくいのが自軍の形」とも読める。差を見たら、どちらの側が動いているかを鏡像の水準で置き直す。",
    source="unresolved-reports-2026-12-10/T-21.md §2鏡像の読み", status="有効", evolved_to="")

add(id="EXP-50", title="期待値の式にリスクを混ぜない（xVは成功確率×ゾーン価値だけ。リスクは別項目の並記）",
    confidence=0.90, basis="2026-12-15ユーザー決定そのもの（会議室案の「−被カウンターリスク」項を式から外すと明示）。決定・設計の確定度として置く",
    triggers=dict(phases=["保持", "攻撃"], zones=[], players=[], items=[], keywords=["xV", "期待値", "プレー選択", "被カウンターリスク"]),
    body="プレー選択の期待値 xV は成功確率×到達ゾーンの価値だけで付ける。ロスト時の被カウンターリスクは値に混ぜず、必要なら別項目として並記する。指標を設計するときは「混ぜると1つの数字で判定できて便利」という理由で別概念を式に入れない。",
    source="play-selection-xv-design-2026-12-15.md §1／football-language.md 第4節（2026-12-15ユーザー決定）", status="進化済み", evolved_to="SK-32")
add(id="EXP-51", title="xVの初回一周算定: 選び損ないは平均では小さく、クロスはモデル構造上ほぼ常に候補負けする",
    confidence=0.65, basis="全10試合・判断時点11,108件（ノジマ5,339／相手5,769）の初回算定。成功確率とゾーン価値の両方を同じ10試合で推定した初回版であり、モデル依存の読みとして信頼度は低めに置く",
    triggers=dict(phases=["保持", "崩し"], zones=[], players=[], items=[], keywords=["xV", "選び損ない", "プレー選択", "クロス"]),
    body="xV（成功確率×ゾーン価値）で全プレーを数えると、1プレー平均は互角、選び損ない平均の絶対量は小さい。クロスは両チームとも「最善候補が上にあった割合」が100%になるが、これはクロスの成功確率の低さと候補評価の構造の現れであり、『クロスは常に悪い選択』の根拠にはしない。選手別の選び損ないは局面の難しさと未分離で、個人の判断の断定に使わない。数値設定は xV v1.1（係数調整版、2026-12-15）: 係数0.325622（=3÷9.21314。v1.0の総xV 92.13137÷10試合の平均）を掛け、1試合の全選手総xVが平均3（実測3.0002、試合ごとの範囲2.648〜3.294）になる物差し。v1.1の値では1プレー平均はノジマ0.00267・相手0.00273、選び損ない平均はノジマ0.00173・相手0.00144。係数は順位・比率を変えない。",
    source="play-xv-analysis-2026-12-15.md §3・§5（2026-12-15算定）", status="有効", evolved_to="")

add(id="EXP-52", title="レストディフェンスは人数でなく、ロストした場所で読む",
    confidence=0.65, basis="全10試合・ロスト880件の初回測定。鏡像（相手のロスト）未実施で、差の分類はボールの位置と交絡していることを確認済みのため、初回観察として低めに置く",
    triggers=dict(phases=["守備トランジション"], zones=[], players=[], items=[], keywords=["レストディフェンス", "ボールロスト", "カウンター被弾", "後方人数"]),
    body="ロスト880件の97.0%でボール後方3人以上（中央値8人）残っており、人数の分類は天井に張り付く。下流の重さ（被xG/件）は人数よりロスト位置が分ける（自陣サード0.0068＞ミドルサード0.0035＞ファイナルサード0.0002、総量の中心はミドルサード）。差（後方人数−相手残留）はボールの位置の代理にほぼなるため、サード別に層別せずに読まない。",
    source="rest-defense-measurement-2026-12-15.md §3・§4（2026-12-15測定）", status="有効", evolved_to="")

add(id="EXP-53", title="集計の前に「測れる／代理指標のみ／ほぼ測れない」を仕分ける",
    confidence=0.85, basis="fmlensの記録項目（全フレームの位置・speed・angle・ボールイベント・xG・保持表示）の実地確認に基づく方法論の確定事項。辞書全931項目へ分類を実施した",
    triggers=dict(phases=[], zones=[], players=[], items=[], keywords=["定量化", "代理指標", "測定可能性", "弾道", "推定表記"]),
    body="fmlens 2Dに入っているのは位置・速さ・身体の向き・イベント・xGまでで、高さ（弾道）・使う部位・視線・意図は原理的に入っていない。全931項目の分類は測れる129件／代理指標のみ579件／ほぼ測れない223件。代理指標は「（推定）」と名前で分かる書き方をし、直接観測した事実のように書かない。新しい集計を始める前に、その項目がどの側にあるかを先に仕分ける。",
    source="quantifiability-classification-2026-12-15.md（2026-12-15分類）", status="進化済み", evolved_to="SK-20")

add(id="EXP-54", title="候補の列挙範囲が広い見積もりは上限寄りになる（xV選び損ない）",
    confidence=0.85, basis="解決済み（C-05卒業、2026-12-19ユーザー承認）。判断時点11,108件の再計算で主定義（開いたコースのみ）へ替えると選び損ないはノジマ−42%・相手−57%へ減り、全感度で同じ向き。両軍差そのものは結論の外",
    triggers=dict(phases=["崩し"], zones=["ファイナルサード", "ポケット"], players=["Viklund", "Tomoe", "Hamada", "Sasai"], items=["C-05"], keywords=["xV", "選び損ない", "上限寄り", "開いたコース", "候補列挙範囲"]),
    body="xV選び損ないの現行値（候補を全味方とシュートで数える）は上限寄りで、開いたコースに限ると約4〜6割小さい。膨らみは自陣・ミドル側にあり、残る実体はファイナルサードのポケット周辺に寄る。候補列挙型の集計では、列挙範囲の広さ自体が見積もりを膨らませることを先に点検する。",
    source="resolved-c05-conclusion-2026-12-19.md", status="進化済み", evolved_to="SK-21")

add(id="EXP-55", title="開始条件が広すぎる物差しは、拾いすぎの型を目視で特定してから締め直す（裏抜けランv2）",
    confidence=0.85, basis="解決済み（C-07卒業、2026-12-19ユーザー承認）。v1試行（仙台戦・開始両軍6,129件）→目視照合で遠方からの走りと再発火の拾いすぎを特定→v2（開始距離1.0〜7.0m＋再発火抑制）で開始855件・成立率19.9%/15.8%、全12試合でも成立率の帯14.5〜21.1%に収まり検算ゲート通過。外部の正解データとの照合ではない留保つき",
    triggers=dict(phases=["崩し"], zones=[], players=[], items=["C-07", "C-13", "C-29"], keywords=["裏抜けラン", "物差し", "開始条件", "再発火", "目視照合"]),
    body="裏抜けランはv2主定義（開始距離1.0〜7.0m＋再発火抑制）でのみ数え、v1条件での全試合集計はしない。開始条件が広すぎる物差しは、成立率の異常な低さと目視照合で拾いすぎの型（遠方・再発火）を特定してから条件を締め直す。v2でも中盤のライン付近の走りは少量混ざるため、選手評価には使わず存在の数え上げとして扱う。",
    source="resolved-c07-conclusion-2026-12-19.md", status="進化済み", evolved_to="SK-22")

add(id="EXP-56", title="GKの30m未満の配球は距離が成否を決める天井（全本完了・フリー）",
    confidence=0.80, basis="解決済み（C-25卒業、2026-12-19ユーザー承認）。全11試合・両軍で30m未満は全本完了・フリー（追加9試合156本を含む）。ただし段階3の明細行からの再集計であり、生データからの独立再生成ではない留保つき",
    triggers=dict(phases=["ビルドアップ"], zones=["ディフェンシブサード"], players=[], items=["C-25", "T-12"], keywords=["GK配球", "短い配球", "30m未満", "フリー受領", "天井"]),
    body="GKの30m未満の配球は、相手・試合によらず全本完了しフリーで受けられる。短い配球の成否は受け手の選び方より距離が決めている。GK配球の議論では30m未満を安全な土台として扱い、論点は30m以上の頻度と入り方に置く。崩れる試合が出たら相手のプレスの高さと分けて記録する。",
    source="resolved-c25-conclusion-2026-12-19.md", status="有効", evolved_to="")

# スキルストック（第7節の機械可読版）。実体ファイルがあるものだけ登録する。
# フィールド: id / name / does / trigger / source / status（有効/育成中/失効）
SK = []
def sadd(**kw): SK.append(kw)

sadd(id="SK-01", name="fm27試合分析スキル", does="FM27の試合をゲームモデルに照らして分析し、分母つき・範囲明示の所見と承認案の形で出す型", trigger="試合前・試合後の分析、未解決項目の検証設計を始めるとき", source="~/workspace/custom-skills/fm27_match_analysis/SKILL.md", status="有効")
sadd(id="SK-02", name="作業の7段階ループ", does="計画→テスト→実装→別視点レビュー→検証→記憶→改善を担当割り当てと完了条件つきで回す型。計画は plan-*.md として残す", trigger="まとまった作業を始めるとき全般（軽い作業は簡略形）", source="templates/work-loop-7steps.md", status="有効")
sadd(id="SK-03", name="ルチル独立判定の型（別コンテキストレビュアー）", does="結論を見せず問い・データ・定義だけを渡し、先に独立判定を書き切ってから突き合わせ盲点を拾う型。ミエルの再現性点検と対で使う", trigger="項目の判定に使う集計、または全体差・両軍差を主張する集計のとき（必須）。それ以外は任意", source="templates/work-loop-7steps.md 第4節／templates/rutil-sheet.md 1-4節（実地第1号: t12-rutil-independent-review-2026-12-15.md）", status="有効")
sadd(id="SK-04", name="ボロノイ読み込み手順", does=".fmlensから再生JSONを作り支配面積の集計と深掘りを約40秒/試合で回す。動画は作らない", trigger="新しい試合の.fmlensが届いたときの試合後作業、傍証づくり", source="voronoi-all-matches/voronoi_stats.py／voronoi-all-matches/voronoi_deep.py", status="有効")
sadd(id="SK-05", name="2Dアニメーション制作（形式v9）", does=".fmlensから形式v9（向き=両手、局面連動の陣形ライン、1080p、左列テキスト、ボロノイ任意）の再現MP4を作る", trigger="プレゼンの補足動画、図の左右や現象を実シーンで確かめるとき", source="tools/fmlens/make_replay_mp4.py（形式の正本: assets/animation-format.md）", status="有効")
sadd(id="SK-06", name="パスマップ作成", does="選手とチームのパス先・方向・前進量を集計しパスマップ図と読みを作る", trigger="特定選手の配球や戻しの多さを問われたとき", source="passmap-tomoe-team-2026-12-12.py／passmap-tomoe-team-figures-2026-12-12.py", status="育成中")
sadd(id="SK-07", name="OneDrive取り込み手順", does="OneDrive「動画/Captures」を全件取得→分類→登録→GitHubバックアップ確認→確認分だけ削除までを定型で回す", trigger="ユーザーが試合データや画面をOneDriveへ入れたと知らせたとき", source="small-tasks-procedures.md 第1節", status="有効")
sadd(id="SK-08", name="大きなJSONのgzip→base64格納と復元", does="大きな明細JSONをgzip→base64テキストとしてGitHubへ格納し、復元時に展開とSHA-256照合を行う", trigger="単体で直接置けない大きな明細を保存・復元するとき", source="continuous-background/large-json-restore.py（規則: continuous-background/push_plan.py 規則10）", status="有効")
sadd(id="SK-09", name="GitHubプッシュ経路（ssh.github.com:443）", does="ssh.github.com:443へCONNECTトンネル経由で接続し登録済み鍵でプッシュ、blob SHAで読み戻し照合する", trigger="承認済みのプッシュ束を実行するとき", source="git-work/ssh_connect_proxy.py（経緯: sendai-jef-intake-2026-12-12.md）", status="有効")
sadd(id="SK-10", name="fmlens集計の共通物差し", does="FORMAT第9節で固定した定義（xG帰属・着地・セットプレー除外・速度/向き境界）を共有モジュールで全集計に適用する", trigger=".fmlensの新規集計を作るとき、集計同士を突き合わせるとき", source="fmlens_metrics.py（定義の正本: FORMAT.md 第9節）", status="有効")
sadd(id="SK-11", name="作業キューの運用（queue.py）", does="ルーティンの作業キューを排他でclaim/completeし、使用量の実測・天井・ペースで着手を制御する", trigger="昼・夜ルーティンのバックグラウンド作業を回すとき", source="continuous-background/queue.py（運用の正本: continuous-background/README.md）", status="有効")

sadd(id="SK-12", name="補強評価の物差し（スタッツの重み付けと足切り禁止）", does="候補選手のスタッツを項目別の信頼時間で重み付けし（率は分母併記、率と結果は1季分では選手差として扱わない）、出場時間の足切りを採用の門にしない型", trigger="補強候補の評価・推薦度づけを始めるとき", source="templates/analysis-type-skills.md SK-12節（関連: stats-reliability-table-2026-12-11.md）", status="有効")
sadd(id="SK-13", name="全体差の帯別分解（構成差の点検）", does="全体差が出たら条件帯へ分解し、帯の中の差か構成の差かを切り分け、帯別に揃えても残る差だけを実差として扱う型", trigger="全体値の差を主張する集計を書くとき（両軍差ではSK-03と併用）", source="templates/analysis-type-skills.md SK-13節", status="有効")
sadd(id="SK-14", name="条件文の判別力チェック", does="二値条件を作ったら集計前に満たす割合を出し、高すぎる（目安9割前後）条件は連続量へ置き換えてから使う型", trigger="新しい条件文・二値指標を定義したとき全て", source="templates/analysis-type-skills.md SK-14節", status="有効")
sadd(id="SK-15", name="セルの集中度と上位局面抜き感度", does="セル別合計を比べる前に上位局面への集中度を出し、上位抜きの値を併記する。集中が高いセルの順位は材料にしない型", trigger="セル別の順位・優劣を主張しようとするとき", source="templates/analysis-type-skills.md SK-15節", status="有効")
sadd(id="SK-16", name="ID・番号系統の監査（片側だけ細い件数の点検）", does="件数の偏りが出たら発見として扱う前に番号系統の取り違えを疑って監査し、定数・ID対応は共有モジュールから借りる型", trigger="新規集計の初回結果で件数の偏りを見たとき、母数が想定と合わないとき", source="templates/analysis-type-skills.md SK-16節", status="有効")
sadd(id="SK-17", name="証拠の独立性チェック（一致・区間共有の二重計上回避）", does="完全に一致する2つの記録量は片方を言い換えとして数えず、区間を共有する2項目は重なり割合を出して裏付けに使わない型", trigger="複数の指標・項目を根拠として並べるとき", source="templates/analysis-type-skills.md SK-17節", status="有効")
sadd(id="SK-18", name="時間窓の増分でなくイベント連鎖で続きを追う", does="窓を広げても増えないことを続きが無い証拠にせず、続きの有無はイベント連鎖を明細で追って判定する型", trigger="第二波・継続・フォローアップの有無を時間窓の集計で判定しようとするとき", source="templates/analysis-type-skills.md SK-18節", status="有効")
sadd(id="SK-19", name="代償と見返りの同一試行分母", does="トレードオフのある選択は代償と見返りを同じ試行分母で並べ、喪失回数分母の値は代償の主判定だけに残す型", trigger="リスクと見返りの両方があるプレー選択・戦術選択の測定を設計するとき", source="templates/analysis-type-skills.md SK-19節", status="有効")
sadd(id="SK-20", name="測定可能性の事前仕分け", does="新規集計の前に項目を直接測れる／代理指標のみ／ほぼ測れないへ仕分けし、代理指標には（推定）と分かる表記を付ける型", trigger="新規の集計・指標・辞書項目の定量化を設計するとき全て", source="templates/analysis-type-skills.md SK-20節（関連: quantifiability-classification-2026-12-15.md）", status="有効")
sadd(id="SK-21", name="候補列挙型見積もりの上限点検", does="候補列挙型の見積もりは列挙範囲の広さが値を膨らませることを先に点検し、締めた主定義での感度を併記してから読む型", trigger="候補列挙型の集計を作ったとき、その値で両軍差・選手差を語ろうとするとき", source="templates/analysis-type-skills.md SK-21節", status="有効")
sadd(id="SK-22", name="物差しの締め直し手順（拾いすぎの型の特定）", does="検出条件が広すぎる物差しは成立率の異常と目視照合で拾いすぎの型を特定してから条件を締め直し、締めた主定義でのみ全件集計する型", trigger="新しい検出型の集計で件数・成立率が想定と大きくずれるとき", source="templates/analysis-type-skills.md SK-22節", status="有効")
sadd(id="SK-23", name="ボロノイ解釈の型（面積は形の事実として読む）", does="支配面積を良し悪しでなく形の事実として読み、時点を揃え、縮小・孤立は枠の形で再現するか確かめ、傍証として本体集計の分母に混ぜない型。SK-04（計算手順）とは独立の解釈スキル", trigger="SK-04で出した面積集計を解釈・報告するとき", source="templates/analysis-type-skills.md SK-23節", status="有効")
sadd(id="SK-24", name="率の二重読み（1件あたり／時間あたり）", does="頻度を読むとき1本あたりの重さ（xG/本）と時間あたりの重さ（xG/90）を分けて出し、片方だけで軽い／重いを書かない型", trigger="時間帯別・局面別の危険度／決定機の量を比較するとき", source="templates/analysis-type-skills.md SK-24節", status="有効")
sadd(id="SK-25", name="時間窓固定の読み方（同一局面率の解釈）", does="窓つき指標は保持の長さの産物を含むものとして読み、優位の主張前に窓固定の値を出し、差が残る場所を分けて書く型。SK-18と相互参照", trigger="保持継続・確保の価値を窓なし指標で比べようとするとき", source="templates/analysis-type-skills.md SK-25節", status="有効")
sadd(id="SK-26", name="量と質の分離判定（選手影響の評価）", does="選手の不在・起用の影響は量の指標と質の指標（xG・被xG）を別々に判定し、片方の悪化だけで攻守とも崩れると書かない型", trigger="特定選手への依存度・不在時の影響を測るとき", source="templates/analysis-type-skills.md SK-26節", status="有効")
sadd(id="SK-27", name="受け手の選択率を距離帯別に見る", does="選ばれない理由を問うとき空き方だけでなく出し手からの距離帯別に選択率を出し、単調な低下があるかを見る型（数値でなく測定の型）", trigger="特定の受け手が選ばれない理由を測るとき", source="templates/analysis-type-skills.md SK-27節", status="有効")
sadd(id="SK-28", name="シェア指標の対読み（取り分と/90）", does="取り分（シェア）は必ず絶対量（/90）と対で出し、チームの回りが悪い区間で上がったシェアを単独で読まない型。SK-12と相互参照", trigger="取り分・関与率・占有率の類を選手評価に使うとき", source="templates/analysis-type-skills.md SK-28節", status="有効")
sadd(id="SK-29", name="混合母数の先行分離（境界で切る前の内訳付け）", does="境界で母数を切る前に結果側の内訳で先に分け、性質の違う2群が混ざっていないか確かめる型", trigger="距離・時間などの境界つき集計を設計するとき", source="templates/analysis-type-skills.md SK-29節", status="有効")
sadd(id="SK-30", name="下流の重さでの優先順位づけ", does="問題の重要度を入口の発生率・完了率でなく、同一局面の下流の重さ（シュート本数・xG/局面）を対照と比べて付け直す型", trigger="複数の問題候補の優先順位を決めるとき", source="templates/analysis-type-skills.md SK-30節", status="有効")
sadd(id="SK-31", name="基準線のずれ相殺と「重なり待ち」判定", does="ずれる物差しは両側に同じ取り方を当てて相殺する設計にし、状況が重なる層が残らなければ支持されずでなく重なり待ちとして保持する型", trigger="基準線・対照群との比較測定を設計するとき、層別後に分母ゼロの層が残るとき", source="templates/analysis-type-skills.md SK-31節", status="有効")
sadd(id="SK-32", name="指標設計の原則（式に別概念を混ぜない）", does="指標の式には測る概念だけを入れ、別概念（被カウンターリスク等）は値に混ぜず別項目として並記する型", trigger="新しい指標・スコアを設計するとき、既存指標へ項の追加を検討するとき", source="templates/analysis-type-skills.md SK-32節", status="有効")

def main():
    data = {
        "title": "ナレッジシート（旧・経験値ストック／ECC Instincts再現）",
        "created": "2026-12-15",
        "canon_sheet": "templates/knowledge-sheet.md",
        "recall_rule": {"min_confidence": 0.7, "max_items": 6,
                        "note": "信頼度0.7以上だけを思い出し対象とし、関連度順に最大6件。検索は experience-stock-search.py"},
        "entries": E,
        "skills": SK,
    }
    with open(os.path.join(HERE, "experience-stock.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    # 登録表（md）を生成
    lines = []
    for e in E:
        t = e["triggers"]
        keys = "／".join(filter(None, [
            "局面:" + "・".join(t["phases"]) if t["phases"] else "",
            "ゾーン:" + "・".join(t["zones"]) if t["zones"] else "",
            "選手:" + "・".join(t["players"]) if t["players"] else "",
            "項目:" + "・".join(t["items"]) if t["items"] else "",
            "語:" + "・".join(t["keywords"]),
        ]))
        ev = f" →進化先: {e['evolved_to']}" if e.get("evolved_to") else ""
        lines.append(f"### {e['id']} {e['title']}\n\n"
                     f"- **信頼度**: {e['confidence']:.2f}（根拠: {e['basis']}）\n"
                     f"- **トリガー**: {keys}\n"
                     f"- **内容**: {e['body']}\n"
                     f"- **状態**: {e['status']}{ev}\n"
                     f"- **正本**: `{e['source']}`\n")
    with open(os.path.join(HERE, "experience-stock-table.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    from collections import Counter
    dist = Counter()
    for e in E:
        if e["confidence"] >= 0.9: dist["0.90-1.00"] += 1
        elif e["confidence"] >= 0.8: dist["0.80-0.89"] += 1
        elif e["confidence"] >= 0.7: dist["0.70-0.79"] += 1
        else: dist["0.70未満（思い出し対象外）"] += 1
    print("entries:", len(E))
    print("distribution:", dict(dist))
    print("recallable(>=0.7):", sum(1 for e in E if e["confidence"] >= 0.7))

if __name__ == "__main__":
    main()

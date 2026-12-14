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
    body="相手ファイナルサード開始87局面の継続の72.2%は再開（スローイン/コーナー/FK）の待ち時間だった。継続時間を読むときは「最初のボールイベントからの長さ」を併記する。重さは再開より流れの中（奪取・こぼれ）に寄る。",
    source="resolved-f15-conclusion-2026-12-11.md", status="進化済み", evolved_to="FORMAT.md第9節12項")

add(id="EXP-06", title="スタッツは「量」は早く、「率と結果」は1季でも信じない",
    confidence=0.80, basis="解決済み（T-08）の別表。実サッカー研究と昨季WEリーグ161人の分布の突き合わせ。信頼時間は実サッカーの研究値でFMで測り直した値ではない",
    triggers=dict(phases=[], zones=[], players=[], items=["T-08", "T-19"], keywords=["スタッツ信頼度", "補強評価", "出場時間", "率の分母"]),
    body="シュート数/90やパス成功率は数百試行で傾向が読めるが、決定率・得点−xG・アシスト・成功率系は1季では誤差が選手差より大きい。時間の役割は門でなく重み。率は分母を必ず併記する。",
    source="stats-reliability-table-2026-12-11.md（結論の正本は resolved-t08-conclusion-2026-12-11.md）", status="有効", evolved_to="")

add(id="EXP-07", title="出場時間の足切りを補強採用の門にしない",
    confidence=0.90, basis="ユーザー権限で解決した運用決定（T-08）。実測でなく決定事項のため、根拠の強さでなく決定の確定度として高く置く",
    triggers=dict(phases=[], zones=[], players=[], items=["T-08"], keywords=["補強", "足切り", "出場ゼロ", "評判と価格"]),
    body="昨季出場ゼロでも安くて評判が良ければ補強する。スタッツが無いことは減点にしない。スタッツを使うときはEXP-06の項目別の重みで運用する。",
    source="resolved-t08-conclusion-2026-12-11.md", status="有効", evolved_to="")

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
    triggers=dict(phases=["攻撃トランジション", "ブロック"], zones=["ディフェンシブサード"], players=[], items=["T-04", "VP-02"], keywords=["分母の置き方", "相対指標", "深さ標準化", "相手の最終ライン"]),
    body="「カウンターの受け手がいない」は、分母を深い守備局面に置けば自明に出る。測るなら相手の最終ラインとの相対位置など、分母の自明さを外した指標にする。深さ標準化後も約40ポイント差が残った部分だけが設計差として残った。",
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
    source="~/workspace/proactivity/2d-analysis-2026-12-15.md", status="有効", evolved_to="")

add(id="EXP-16", title="広がりは奪取の瞬間でなく、保持を続けた先に現れる",
    confidence=0.78, basis="ボロノイ全10試合の集計（1秒サンプリング）。傍証レイヤーであり、未解決項目の分母とは混ぜていない。保持表示の登録遅れ（中央値1.75秒）の留保つき",
    triggers=dict(phases=["保持", "攻撃トランジション"], zones=[], players=[], items=["F-05", "VP-03"], keywords=["ボロノイ", "支配面積", "保持継続", "奪回直後"]),
    body="支配面積シェアは奪回直後44.5%→保持7〜15秒54.4%→30秒超72.6%と単調に上がる。奪回直後のチームはまだブロックの形。失った直後は60.2%と広いまま残るが、それだけで危険とは言えない（守備トランジションの被シュートは厚くない）。",
    source="voronoi-all-matches/voronoi-analysis-deep-2026-12-13.md", status="有効", evolved_to="")

add(id="EXP-17", title="Sasaiの周りは保持が続いても開かない（窮屈さは構造的）",
    confidence=0.76, basis="ボロノイ全10試合で再現（保持30秒超でも122m²・先発最小クラス）。ユーザーの「キープ時間が短い」観察と整合。傍証レイヤー",
    triggers=dict(phases=["保持", "崩し"], zones=["右ハーフスペース", "ライン間"], players=["Sasai"], items=["T-02", "VP-03"], keywords=["ボロノイ", "支配面積", "ライン間", "キープ時間"]),
    body="Sasaiの支配面積は局面によらず先発最小クラスで、保持が長く続いても開かない。空間の狭さは局面のせいでなく受け位置そのものの性質として読むのが現時点では妥当。",
    source="voronoi-all-matches/voronoi-analysis-deep-2026-12-13.md", status="有効", evolved_to="")

add(id="EXP-18", title="Barreirosは非保持で最も縮む。ただし疲労への因果は未検証",
    confidence=0.73, basis="ボロノイ全10試合で非保持/保持比0.17〜0.65と全試合再現。面積→疲労の因果は未検証のため、形の事実としてのみこの信頼度",
    triggers=dict(phases=["非保持", "ブロック"], zones=["ミドルサード"], players=["Barreiros"], items=["F-13"], keywords=["ボロノイ", "支配面積", "ブロックの底", "DMの縮小"]),
    body="Barreirosの面積は保持301m²→非保持91m²と全選手最大の落差で、全10試合で再現する。一方で保持30秒超では先発最大級（479m²）に広がる両極端の選手。疲労との接続は別項目（EXP-19）として低く置く。",
    source="voronoi-all-matches/voronoi-analysis-deep-2026-12-13.md", status="有効", evolved_to="")

add(id="EXP-19", title="Barreirosの面積の縮小がDMの早期疲労の原因かもしれない（仮説のみ）",
    confidence=0.40, basis="傍証の接続のみ。因果の測定は無く、F-13側でも疲労の絵は3方向とも出ていない。思い出し対象にしない",
    triggers=dict(phases=["非保持"], zones=[], players=["Barreiros"], items=["F-13"], keywords=["疲労", "面積と疲労", "因果未検証"]),
    body="「密集した守備の形で走らされる量が多いから疲れる」という仮説としてのみ保持する。面積の事実（EXP-18）と混ぜて語らない。",
    source="voronoi-all-matches/voronoi-analysis-2026-12-13.md", status="有効", evolved_to="")

add(id="EXP-20", title="長く持たれたときの面積低下は「支配された」でなく「ブロックが沈んだ」形",
    confidence=0.75, basis="ボロノイ全10試合。相手保持30秒超でシェア33.0%・縦21.9m。現戦術（ローライン＋コンパクト）の意図と整合する読みで、傍証レイヤー",
    triggers=dict(phases=["非保持", "ブロック"], zones=["ディフェンシブサード"], players=[], items=["F-13", "VP-08"], keywords=["ボロノイ", "ブロックの沈み", "コンパクト", "ローライン"]),
    body="相手保持が30秒を超えるとノジマは深くコンパクトに沈む。面積シェアの低下だけを「押されている」証拠にしない。面積は良し悪しでなく形の事実として読む。",
    source="voronoi-all-matches/voronoi-analysis-deep-2026-12-13.md", status="有効", evolved_to="")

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
    confidence=0.84, basis="F-14の実例（ビハインド86局面が全てベレーザ戦＝実質1観測）で確定した読み方。VP-02へ進化済み",
    triggers=dict(phases=["非保持"], zones=[], players=[], items=["F-14", "VP-02"], keywords=["独立観測", "局面数と試合数", "相手依存", "スコア状態"]),
    body="分母の局面数と並べて、試合数・相手数・選手数を必ず併記する。1試合に集中した局面の山は、1つの観測として扱い、支持度を動かさない。",
    source="unresolved-reports-2026-12-10/U-14.md／football-analysis-perspectives.md VP-02", status="進化済み", evolved_to="VP-02（観点カタログ）")

add(id="EXP-27", title="GKの利き足が斜め配球の左右の偏りを作るかもしれない（未分離）",
    confidence=0.58, basis="右利きGK5人では30〜40mの配球が左16・右2と偏るが、左利きGKの標本が0で、FMの既定（左CB経由等）と分離できていない",
    triggers=dict(phases=["GK配球", "ビルドアップ"], zones=[], players=["Iwasaki"], items=["T-12", "VP-06"], keywords=["利き足", "左への斜め", "右利きGK", "未分離"]),
    body="Iwasaki（右20/左5）の30〜40m配球は左に寄る。利き足説とエンジン既定説は未分離のため、思い出し対象にせず、相手GKの利き足確認が進んだら再評価する。",
    source="unresolved-reports-2026-12-10/U-12.md（T-12左右・Kitahara調査）", status="有効", evolved_to="")

# スキルストック（第7節の機械可読版）。実体ファイルがあるものだけ登録する。
# フィールド: id / name / does / trigger / source / status（有効/育成中/失効）
SK = []
def sadd(**kw): SK.append(kw)

sadd(id="SK-01", name="fm27試合分析スキル", does="FM27の試合をゲームモデルに照らして分析し、分母つき・範囲明示の所見と承認案の形で出す型", trigger="試合前・試合後の分析、未解決項目の検証設計を始めるとき", source="~/workspace/custom-skills/fm27_match_analysis/SKILL.md", status="有効")
sadd(id="SK-02", name="作業の7段階ループ", does="計画→テスト→実装→別視点レビュー→検証→記憶→改善を担当割り当てと完了条件つきで回す型。計画は plan-*.md として残す", trigger="まとまった作業を始めるとき全般（軽い作業は簡略形）", source="templates/work-loop-7steps.md", status="有効")
sadd(id="SK-03", name="ルチル独立判定の型（別コンテキストレビュアー）", does="結論を見せず問い・データ・定義だけを渡し、先に独立判定を書き切ってから突き合わせ盲点を拾う型。ミエルの再現性点検と対で使う", trigger="項目の判定に使う集計、または全体差・両軍差を主張する集計のとき（必須）。それ以外は任意", source="templates/work-loop-7steps.md 第4節／templates/rutil-sheet.md 1-4節（実地第1号: t12-rutil-independent-review-2026-12-15.md）", status="有効")
sadd(id="SK-04", name="ボロノイ読み込み手順", does=".fmlensから再生JSONを作り支配面積の集計と深掘りを約40秒/試合で回す。動画は作らない", trigger="新しい試合の.fmlensが届いたときの試合後作業、傍証づくり", source="voronoi-all-matches/voronoi_stats.py／voronoi-all-matches/voronoi_deep.py", status="有効")
sadd(id="SK-05", name="2Dアニメーション制作（形式v9）", does=".fmlensから形式v9（向き=両手、局面連動の陣形ライン、1080p、左列テキスト、ボロノイ任意）の再現MP4を作る", trigger="プレゼンの補足動画、図の左右や現象を実シーンで確かめるとき", source="tools/fmlens/make_replay_mp4.py（形式の正本: assets/animation-format.md）", status="有効")
sadd(id="SK-06", name="パスマップ作成", does="選手とチームのパス先・方向・前進量を集計しパスマップ図と読みを作る", trigger="特定選手の配球や戻しの多さを問われたとき", source="passmap-tomoe-team-2026-12-12.py／passmap-tomoe-team-2026-12-12-figures.py", status="育成中")
sadd(id="SK-07", name="OneDrive取り込み手順", does="OneDrive「動画/Captures」を全件取得→分類→登録→GitHubバックアップ確認→確認分だけ削除までを定型で回す", trigger="ユーザーが試合データや画面をOneDriveへ入れたと知らせたとき", source="small-tasks-procedures.md 第1節", status="有効")
sadd(id="SK-08", name="大きなJSONのgzip→base64格納と復元", does="大きな明細JSONをgzip→base64テキストとしてGitHubへ格納し、復元時に展開とSHA-256照合を行う", trigger="単体で直接置けない大きな明細を保存・復元するとき", source="continuous-background/large-json-restore.py（規則: continuous-background/push_plan.py 規則10）", status="有効")
sadd(id="SK-09", name="GitHubプッシュ経路（ssh.github.com:443）", does="ssh.github.com:443へCONNECTトンネル経由で接続し登録済み鍵でプッシュ、blob SHAで読み戻し照合する", trigger="承認済みのプッシュ束を実行するとき", source="git-work/ssh_connect_proxy.py（経緯: sendai-jef-intake-2026-12-12.md）", status="有効")
sadd(id="SK-10", name="fmlens集計の共通物差し", does="FORMAT第9節で固定した定義（xG帰属・着地・セットプレー除外・速度/向き境界）を共有モジュールで全集計に適用する", trigger=".fmlensの新規集計を作るとき、集計同士を突き合わせるとき", source="fmlens_metrics.py（定義の正本: FORMAT.md 第9節）", status="有効")
sadd(id="SK-11", name="作業キューの運用（queue.py）", does="ルーティンの作業キューを排他でclaim/completeし、使用量の実測・天井・ペースで着手を制御する", trigger="昼・夜ルーティンのバックグラウンド作業を回すとき", source="continuous-background/queue.py（運用の正本: continuous-background/README.md）", status="有効")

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

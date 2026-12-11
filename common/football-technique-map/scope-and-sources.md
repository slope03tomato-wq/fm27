# 技術の範囲と境界の整理（boundary 担当ノート）

担当範囲: (1)ボールなしの個人の動き (2)認知・判断 (3)身体操作 (4)連携技術（2〜数人）。
対応ファイル: `boundary.json`（221ノード、level 0–6）。

## 結論（この資料の線引き）

| 区分 | 問いの形 | この資料で扱うか | 例 |
|---|---|---|---|
| 技術（technique / técnica） | **どう**実行するか | **含む（中心）** | リターンパスを走路の先へ置く、肩越しに確認してから反転する、重心を下げて制動する |
| 戦術（tactics / táctica） | **何を・どこで・いつ**選ぶか、チームをどう配置するか | 個人の選択の実行面だけ含み、**チーム構造は含まない** | 含む: ライン間に立つ位置取りの調整／含まない: 2-3-5の配置、プレス方式、守備ブロックの高さ |
| 身体能力（physical capacities / capacidades físicas） | 身体が**どれだけ**出せるか | **境界ノードとしてのみ**明示し、技術と混ぜない | 最高速度・筋力・持久力・繰り返しスプリント能力は `physical_capacity_boundary` の下に隔離 |
| 認知（perception & cognition） | 何を**見て・読み・決める**か | **含む**。ただし性格・動機づけ全般は含まない | スキャニング、予測、リスク判断／含まない: 自信の育て方、リーダーシップ論 |
| 戦略・準備（strategy / estrategia） | 試合前に何を**計画**したか | **含まない**（セットプレーは当日の実行の同期だけ） | 含まない: 相手別ゲームプラン、交代計画 |

要点は3つ。

1. **「速い」と「速く動ける方法」を分ける。** 加速の技術は前傾・脛の角度・一歩目の出し方という操作であり、最高速度の上限は能力である。同じ選手でも操作を変えれば変わるものが技術、トレーニングで容量自体を増やすものが能力、という判定基準を各定義文に入れた。
2. **「配置」と「配置を実現する動き」を分ける。** オーバーラップを置くかどうかはチーム戦術だが、保持者が守備者を固定した瞬間に走り出すタイミングは実行技術として含む。ローテーションも同様に、構造ではなく「空けた位置の補填」「時刻をそろえる」側だけを収録した。
3. **認知は技術の外側ではなく、技術の前段として含む。** スキャニング研究が示すように、受ける前の頭の動きは観察・測定・訓練できる行動であり、「センス」で済ませる領域ではない。ただし心理面のうち自信・動機・社会的関係は、プレー実行に直接つながる集中・冷静さ・コミュニケーションまでに限定した。

## 文献の分類例

### 1. イングランドFA: Four Corner Model

FAの育成モデルは選手を **Technical/Tactical（技術・戦術）／Physical（身体）／Psychological（心理）／Social（社会）** の4隅で見る。重要なのは、(a)技術と戦術をあえて同じ隅に入れ「ボールで何ができるか」と「いつどこで使うか」を切り離さないこと、(b)どの隅も単独では働かないと明記することである。本資料が認知とコミュニケーションを技術マップの中に置く根拠はここにある。一方でFAの心理・社会の隅は自信や人間関係まで広く、本資料はその全部は取り込んでいない。

- 出典: Player Development Project, "Understanding The FA Four Corner Model"（FAモデルの解説・限界の議論を含む二次資料。FA公式ページ自体は今回の検索では直接取得できなかったため、公式出典として断定しない）
  https://playerdevelopmentproject.com/understanding-the-fa-four-corner-model/

### 2. UEFA: Coaching Convention（能力ベースの指導者養成）

UEFAのディプロマ・シラバスは、選手育成の目標設定を technical / tactical / physical ability と psychological demands に分けて記述し、身体面は負荷・回復・フィットネステストを含む別建ての専門領域として扱う。つまり連盟の実務では「身体能力の管理」は技術指導とは別の職能であり、本資料が身体能力を境界ノードに隔離する扱いと整合する。

- 出典: UEFA Coaching Convention 2020, Syllabus of minimum content: UEFA Elite Youth A diploma
  https://editorial.uefa.com/resources/0267-11ec0827b73f-ad3556841fa3-1000/uefa_elite_youth_a_diploma_2020_en.pdf

### 3. スペイン語圏: técnica / táctica / estrategia と medios técnico-tácticos

スペイン語の指導用語は三層が比較的はっきりしている。

- **técnica** = どう実行するか（ボールを扱う動作の形）
- **táctica** = プレー中に何を・どこで・いつ決めるか
- **estrategia** = 試合前に計画したこと（セットプレーの設計など）

出典: EducaciónFísica.eu「Técnica, táctica y estrategia en el fútbol」
https://www.educacionfisica.eu/contenidos/tecnica-tactica-futbol.php

ただし実際のスペインの指導教材では、desmarque（マークを外す動き）、apoyo（サポート）、pared（ワンツー）、cobertura（カバー）、permuta（入れ替え）などは純粋な técnica でもチーム táctica でもなく、**medios técnico-tácticos（技術-戦術的手段）** として、個人／グループ／チーム、攻撃／守備に分けて分類されることが多い。本担当の(1)ボールなしの動きと(4)連携技術は、まさにこの「個人・グループの技術-戦術的手段」に相当する。したがって本資料の境界は、スペイン語圏の分類で言えば「medios técnico-tácticos のうち個人とグループまで、チーム（colectivos）の構造は除く」と言い換えられる。

- 出典: 「Medios técnico-tácticos」指導教材（個人: desmarque / apoyo / finta / pantalla、グループ: pared / relevo / permutaciones / desdoblamientos / cobertura の分類）
  https://es.scribd.com/doc/99449801/6-Medios-Tecnico-Tacticos
- 攻撃原則の英語解説（desmarque, apoyo, paredes, temporizaciones 等の定義の照合に使用）
  https://www.student-notes.net/key-offensive-soccer-principles-and-tactics/

**用語上の注意（正確さのため明記）**

- `desmarque de apoyo`（受けに来る・サポート）と `desmarque de ruptura`（ラインを越える突破）は対の基本区分として採用した。
- `desdoblamiento` は現代的な会話ではオーバーラップの意味で使われることもあるが、古典的な教材では「攻撃へ出た味方の背後を補い、理にかなった占拠と均衡を保つ動き」である。本資料では古典的定義で別ノードにし、オーバーラップには `doblada / doblar al poseedor` を当てた。統合時に混同しないこと。
- `temporización` は「タイミング一般」ではなく、意図してプレーを遅くし時間や相手の動きを得ること。走り出しの同期には `sincronización` を使った。
- `perfilación corporal / perfilarse` は受ける前の身体の向き作り。出典: https://castellonbase.com/el-perfil-y-su-importancia-como-lo-viven-los-alumnos-de-la-academia-ettep/
- 確立したスペイン語が確認できないノード（カバーシャドウから出る、脛の角度など74件）は `name_es: null` とし、造語で埋めていない。

### 4. 学術文献: 認知は測定できる行動である

- **スキャニング**: Jordetら（2020）はプレミアリーグ27選手・21試合・9,574回のボール保持を分析し、スキャニングを「ボールから一時的に顔を離して情報を集める能動的な頭の動き」と操作的に定義した。ポジション差（中央の選手ほど多い）と、スキャンが多いほどパス成功確率が上がる小さな正の関係が示されている。
  https://pmc.ncbi.nlm.nih.gov/articles/PMC7573254/
- **視線の実測**: Aksumら（2021）は11対11の実試合でモバイル・アイトラッキングを用い、スキャンの持続時間と含まれる情報（味方・相手の数）を測った。「見る回数」だけでなく「いつ・何が見えているか」が問題になる根拠。
  https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0244118
- **予測と判断**: Roca, Ford, McRobert & Williams（2013）は、熟練選手の予測・意思決定の正確さが、課題に応じた視覚探索と知識の使い方の差に支えられることを示した。視力そのものではなく、手がかりの拾い方と状況の確率の知識が差になる、という本資料の認知ツリーの組み立ての根拠。
  https://www.researchgate.net/publication/236087429_Perceptual-Cognitive_Skills_and_Their_Interaction_as_a_Function_of_Task_Constraints_in_Soccer

### 5. 学術文献: 身体操作（技術）と身体能力の境界

- **方向転換**: 方向転換（COD）のバイオメカニクスに関する系統的レビューは、速い方向転換の決定要因として接地時間の短さ、制動・推進力、体幹の傾き、重心の低さなどを挙げる。ここには「力の大きさ（能力）」と「重心高・体幹角度・接地の仕方（操作）」が混在しており、両者を分けて書く必要があることの直接の根拠である。また、あらかじめ決めた方向転換（COD）と、刺激に反応する敏捷性（agility）は文献上も区別されるため、本資料でも `change_of_direction` と `reactive_agility` を分けた。
  https://www.springermedizin.de/biomechanical-determinants-of-change-of-direction-performance-a-/51231118
- **繰り返しスプリント能力（RSA）**: Buchheitら（2010）はRSAをトレーニングで変える生理的・神経筋的な能力として扱う。走法の操作ではないため、境界ノード側に置いた。
  https://pubmed.ncbi.nlm.nih.gov/20224449/

### 6. FIFAについて（未確認の明示）

FIFA公式の「technical / tactical / physical / mental」的な四分類を今回の検索で公式ページ（trainingcentre.fifa.com 等）から直接確認できなかった。検索で当たった「FIFA Training Manual」系PDFは公式ドメイン外の二次・生成物とみられるため**出典として採用していない**。統合担当がFIFA分類を載せる場合は、公式URLを取り直してから追加すること。

## この資料が含むもの／含まないもの（担当範囲）

含む:
- ボールなしの個人の動き: desmarque（apoyo / ruptura / ダブルムーブメント）、ライン間・幅・深さ・ピン留め・身体の向き、スペースを作る動き（arrastre等）、タイミングとスピード変化、エリア内の動き、切り替えの個人の走り
- 認知・判断: スキャニング、視覚探索、手がかり、予測、状況・空間認識、意思決定（テンポ・リスク含む）、視野、コミュニケーション、集中・冷静さの操作
- 身体操作: 加速・減速・方向転換・反応的敏捷性・構え、ジャンプと着地、バランスと協調、身体接触の使い方、走りの経済性。加えて境界としての身体能力4件
- 連携技術: ワンツー（pared）、オーバーラップ／アンダーラップ、テイクオーバー（relevo）、サードマン、トライアングル、ローテーションの実行（permuta / desdoblamiento）、戻し・落とし・フリック、守備の受け渡し・カバー・挟み込み、同期、セットプレーの実行

含まない（他担当または範囲外）:
- ボール操作そのもの（パス・ドリブル・シュート・トラップ・ヘディングの動作）: 連携ノードでは「リターンの置き方」のような連携固有の実行面だけに触れ、キック動作には踏み込んでいない
- 守備の個人技術の本体（タックル、間合いの詰め方、身体の向きによる誘導）: 本担当は帰陣・受け渡し・カバーの連携面のみ
- GK技術
- チーム戦術構造（フォーメーション、ビルドアップ構造、プレス方式、ブロック、レストディフェンスの配置）
- 身体能力のトレーニング方法、栄養・回復、心理面の育成論、試合前の戦略・スカウティング

## FM能力値への対応づけの方針

- ボールなしの動き → Off The Ball を軸に Anticipation / Decisions、抜け出し系に Acceleration / Pace、ピン留め・競り合いに Strength
- 認知・判断 → Anticipation / Decisions / Vision / Composure / Concentration。スキャニングに直接対応するFM能力値は存在しないため、Anticipation+Decisions+Vision の複合として示した（単一能力への還元はしていない）
- 身体操作 → Agility / Balance / Acceleration / Jumping Reach。能力側ノードにのみ Pace / Strength / Stamina / Natural Fitness を主として当て、操作と能力の区別がFM側でも見えるようにした。ただしFMの Agility / Balance 自体が操作と能力の混合物である点は限界として残る
- 連携技術 → Teamwork を軸に Decisions / Off The Ball / Vision、実行の正確さに Passing / First Touch / Technique

## 出典の質についての注記

学術（Jordet 2020 / Aksum 2021 / Roca 2013 / CODレビュー / Buchheit 2010）とUEFAシラバスは一次・査読付き。スペイン語用語は指導教材・教育資料で照合した（RFEF公式用語集は今回取得できず）。連携技術の英語用語（one-two / overlap / underlap / third-man）の照合には指導者向け解説 https://www.drillpitch.com/article-combination-play-drills.html を使っており、これは連盟公式ではない。各ノードの `sources` は、そのノードの用語・概念の裏付けに使った資料であり、定義文そのものの引用ではない。

#!/usr/bin/env python3
"""fm27 サッカー技術マインドマップ全883ノードの読み（ひらがな）と
あいうえお順 sort_key を生成・検証するスクリプト（2026-12-11）。

使い方:
  生成:  /tmp/kana-venv/bin/python readings-2026-12-11.py
         （pykakasi が必要。football-technique-map.json を読み、
           readings-2026-12-11.json を同じフォルダに書く）
  検証:  python3 readings-2026-12-11.py --verify
         （pykakasi 不要。保存済み readings-2026-12-11.json と
           元JSONだけを使い、件数・文字種・sort_key の再計算一致・
           OVERRIDES 反映・行別件数・先頭/末尾を点検する）

読みの規則:
  - 読みはひらがなのみ。長音「ー」は保持する。カタカナはひらがな化する。
  - 記号（・／（）等）と空白は読みから除く。
  - 英字略語は一般的な呼び方に展開する:
    GK=じーけー, CB=しーびー, CF=しーえふ, CK=しーけー, FK=えふけー,
    PK=ぴーけー, W=だぶりゅー, K=けー。
  - 数字は自然な読みに展開する:
    1対1=いちたいいち, 2人=ふたり, 3人以上=さんにんいじょう,
    180度=ひゃくはちじゅうど, 6ヤード=ろくやーど。
    （本データに無いが今後出た場合の基準: 2対1=にたいいち,
      3人目=さんにんめ, 90分=きゅうじゅっぷん のように数量の自然な読み）
  - 機械読み（pykakasi）は全件目視点検し、サッカー用語として誤りの
    ものは下の OVERRIDES（node id -> 読み）で手直しする。例:
    受け方=うけかた（うけほうでない）, 個人技術=こじんぎじゅつ,
    弾く=はじく, 甲=こう（足の甲）, 守備者=しゅびしゃ,
    圧力下=あつりょくか, ライン間=らいんかん, 上角=じょうかく,
    落ち際=おちぎわ, 陰=かげ（カバーシャドウの陰）, 間を取る=まをとる。
  - 助詞のは・へ・を は表記かなのまま（わ・え・お に直さない）。

並び替え（sort_key）の規則:
  sort_key = 主キー + "|" + 副キー + "|" + node id
  Python の通常の文字列比較（sorted(key=lambda e: e["sort_key"])）で
  そのまま意図通り並ぶ単純な文字列である。
  - 主キー: 読みを1文字ずつ「清音・大書き」に寄せたもの。
      濁点・半濁点は取る（が->か, ぱ->は, づ->つ, ぢ->ち, ゔ->う）。
      小書きは大書きに寄せる（ゃ->や, ょ->よ, っ->つ, ぁ->あ 等）。
      長音「ー」は直前のかなの母音（あいうえお）に展開する
      （かー->かあ, じー->しい, すー->すう, けー->けえ, ごー->こお）。
      清音大書きだけなら Unicode コードポイント順がそのまま
      五十音順（あいうえお…わをん）になる。
  - 副キー: 各文字の種別を1桁で並べたもの。主キーが同じときだけ効く。
      0=清音大書き, 1=清音小書き, 2=濁音大書き, 3=濁音小書き,
      4=半濁音大書き, 5=半濁音小書き, 6=長音「ー」。
      つまり同じ音では 清音 < 濁音 < 半濁音、大書き < 小書き、
      長音は母音表記（かあ）の後（かー）に置く辞書式の扱い。
  - 区切りの "|" はひらがなよりコードポイントが小さいので、
    主キーが前方一致する場合は短い方が先に来る。
  - 同音・同名ノード（空中戦×2、クリア×2 等）は末尾の node id で
    安定化する（id の辞書順）。

行（あ行〜わ行）は主キーの1文字目が属する行で数える
（が はか行、ぱ はは行、っ始まりがあればた行、という具合）。
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "football-technique-map.json"
OUT = HERE / "readings-2026-12-11.json"

RULES_NOTE = (
    "読みはひらがなのみ（長音ーは保持、カタカナはひらがな化、記号・空白は除去、"
    "助詞のは・へ・を は表記かなのまま）。"
    "略語: GK=じーけー, CB=しーびー, CF=しーえふ, CK=しーけー, FK=えふけー, "
    "PK=ぴーけー, W=だぶりゅー, K=けー。"
    "数字: 1対1=いちたいいち, 2人=ふたり, 3人以上=さんにんいじょう, "
    "180度=ひゃくはちじゅうど, 6ヤード=ろくやーど（今後の基準: 2対1=にたいいち, "
    "3人目=さんにんめ, 90分=きゅうじゅっぷん）。"
    "機械読み(pykakasi)を全883件目視点検し、誤読は readings-2026-12-11.py の "
    "OVERRIDES で手直し（受け方=うけかた, 弾く=はじく, 甲=こう, 守備者=しゅびしゃ, "
    "圧力下=あつりょくか, ライン間=らいんかん, 上角=じょうかく 等）。"
    "sort_key = 主キー|副キー|node id。主キーは濁点・半濁点を除き小書きを大書きに寄せ、"
    "長音ーは直前母音に展開した清音大書き列（Unicode順=五十音順）。"
    "副キーは各文字の種別1桁（0清音大,1清音小,2濁音大,3濁音小,4半濁音大,5半濁音小,6長音）で、"
    "同音では清音<濁音<半濁音・大書き<小書き・長音は母音表記の後。"
    "同音同名は node id で安定化。Pythonの文字列比較でそのまま並ぶ。"
    "行別件数は主キー1文字目の行で数える。詳細は readings-2026-12-11.py 冒頭。"
)

# --- 英字・数字の展開（長いパターンから順に適用） ---
EXPANSIONS = [
    ("1対1", "いちたいいち"),
    ("2対1", "にたいいち"),
    ("180", "ひゃくはちじゅう"),
    ("3人目", "さんにんめ"),
    ("3人", "さんにん"),
    ("2人", "ふたり"),
    ("90分", "きゅうじゅっぷん"),
    ("6", "ろく"),
    ("GK", "じーけー"),
    ("CB", "しーびー"),
    ("CF", "しーえふ"),
    ("CK", "しーけー"),
    ("FK", "えふけー"),
    ("PK", "ぴーけー"),
    ("W", "だぶりゅー"),
    ("K", "けー"),
]

SYMBOLS = re.compile(r"[・／/（）()、,．.〜~\-－\s　]")  # 長音ーは残す

# --- 機械読みの手直し（全件目視点検の結果。node id -> 正しい読み） ---
OVERRIDES = {
    'defending': 'しゅびのこじんぎじゅつ',  # 守備の個人技術
    'control.body_orientation': 'からだのむきうけかた',  # 体の向き・受け方
    'def_marking': 'まーくのこじんぎじゅつ',  # マークの個人技術
    'finishing.mechanics': 'しゅーとのけりかた',  # シュートの蹴り方
    'gk_parrying': 'ぱりいんぐはじく',  # パリイング・弾く
    'passing.mechanics': 'ぱすのけりかたきっくどうさ',  # パスの蹴り方（キック動作）
    'passing.touch': 'たっちすうとてんぽ',  # タッチ数とテンポ
    'attack_cross_front': 'くろすのまえにはいる',  # クロスの前に入る
    'balance_under_contact': 'せっしょくかのばらんす',  # 接触下のバランス
    'between_lines': 'らいんかんにたつ',  # ライン間に立つ
    'control.aerial_mastery.keep_up_under_pressure': 'あつりょくかでうかせつづける',  # 圧力下で浮かせ続ける
    'control.body_orientation.side_on': 'よこむきでうける',  # 横向きで受ける
    'control.carrying.draw_defender': 'しゅびしゃをひきつけるはこび',  # 守備者を引きつける運び
    'control.decision.touch_count': 'たっちすうのせんたく',  # タッチ数の選択
    'control.dribbling.beat': 'ぬきかたげんりべつ',  # 抜き方（原理別）
    'control.receiving.oriented': 'ほうこうづけこんとろーる',  # 方向付けコントロール
    'control.receiving.under_pressure': 'あつりょくかのとらっぷ',  # 圧力下のトラップ
    'control.shielding.arm': 'うででのきょりづくり',  # 腕での距離作り
    'control.shielding.body_between': 'からだをあいだにいれる',  # 体を間に入れる
    'control.turning.against_defender': 'しゅびしゃをしてんにしたたーん',  # 守備者を支点にしたターン
    'decision_under_pressure': 'ぷれすかのはんだん',  # プレス下の判断
    'def_avoiding_foul': 'ふぁうるをさけるいりかた',  # ファウルを避ける入り方
    'def_block_second_ball': 'ぶろっくごのはんのう',  # ブロック後の反応
    'def_marking_cross': 'くろすじのまーく',  # クロス時のマーク
    'finishing.mechanics.plant_foot': 'しじきゃくのおきかた',  # 支持脚の置き方
    'finishing.preparation.follow_up': 'うったあとのつめ',  # 打った後の詰め
    'finishing.preparation.setup_touch': 'しゅーとのためのおきどころ',  # シュートのための置き所
    'finishing.target.through_legs': 'じーけーのあしのあいだ',  # GKの脚の間
    'finishing.target.top_corner': 'じょうかく',  # 上角
    'gk_catch_or_parry': 'つかむかはじくかのせんたく',  # 掴むか弾くかの選択
    'gk_cross_start': 'くろすじのしょきいち',  # クロス時の初期位置
    'gk_parry_wide': 'そとへはじく',  # 外へ弾く
    'holding_off_defender': 'しゅびしゃをはいごにとどめる',  # 守備者を背後に留める
    'late_arrival': 'おくれてはいるうごき',  # 遅れて入る動き
    'occupy_vacated_space': 'あいたすぺーすにはいる',  # 空いたスペースに入る
    'refocusing_after_error': 'みすのあとのきりかえ',  # ミスの後の切り替え
    'adjustment_steps': 'ちょうせいのちいさいすてっぷ',  # 調整の小さいステップ
    'aerial_restarts.heading.attacking.looping': 'るーぷぎみのへでぃんぐ',  # ループ気味のヘディング
    'blindside_positioning': 'しやがいにたつ',  # 視野外に立つ
    'control.dribbling.situations.retreating': 'こうたいするしゅびしゃあいて',  # 後退する守備者相手
    'control.dribbling.situations.set_defender': 'かまえたしゅびしゃあいて',  # 構えた守備者相手
    'control.receiving.under_pressure.blind_side': 'しかくからのぷれすか',  # 死角からのプレス下
    'control.receiving.under_pressure.tight': 'みっちゃくまーくかでうける',  # 密着マーク下で受ける
    'control.surfaces.foot.instep': 'こう',  # 甲
    'def_aerial_contact': 'くうちゅうでのしんたいのあてかた',  # 空中での身体の当て方
    'def_blocking_run': 'はしりこみをとめるしんたいのつかいかた',  # 走り込みを止める身体の使い方
    'def_foul_location': 'とめるばしょのえらびかた',  # 止める場所の選び方
    'def_goal_line_clearance': 'ごーるらいんじょうのくりあ',  # ゴールライン上のクリア
    'def_show_inside': 'うちへひらく',  # 内へ開く
    'def_slide_clear': 'はじきだすすらいでぃんぐ',  # 弾き出すスライディング
    'def_slide_safety': 'あんぜんないりかた',  # 安全な入り方
    'finishing.preparation.setup_touch.out_of_feet': 'あしもとからはなすおきどころ',  # 足元から離す置き所
    'finishing.situation.open_play.under_pressure': 'ぷれっしゃーかのしゅーと',  # プレッシャー下のシュート
    'finishing.technique.volley.dropping': 'おちぎわのぼれー',  # 落ち際のボレー
    'finishing.technique.volley.side_on': 'よこむきのぼれー',  # 横向きのボレー
    'gk_clear_outside': 'えりあがいのくりあ',  # エリア外のクリア
    'gk_intercept_outside': 'えりあがいでのだっしゅとほじ',  # エリア外での奪取と保持
    'gk_one_fist': 'かたこぶしのぱんち',  # 片拳のパンチ
    'gk_under_pressure': 'あつりょくかのあしもと',  # 圧力下の足元
    'pinning_defender': 'しゅびしゃをぴんどめする',  # 守備者をピン留めする
    'support_angle': 'さぽーとのかくどづくり',  # サポートの角度作り
    'aerial_restarts.set_pieces.penalty.placed.top_corner': 'じょうかくへのぴーけー',  # 上角へのPK
    'aerial_restarts.set_pieces.penalty.run_up.stutter': 'まをとるじょそう',  # 間を取る助走
    'control.receiving.by_ball.aerial.into_stride': 'はしりながらおろす',  # 走りながら下ろす
    'def_slide_recovery': 'すべったあとのおきあがり',  # 滑った後の起き上がり
    'def_stop_line': 'さがりどめるせん',  # 下がり止める線
    'finishing.situation.open_play.long_range.blind': 'しゅびしゃのかげからのみどる',  # 守備者の陰からのミドル
    'finishing.technique.curled.far_corner.top': 'ふぁーじょうかくへのかーぶ',  # ファー上角へのカーブ
    'finishing.technique.volley.side_on.far_post': 'ふぁーぽすとでのよこむきぼれー',  # ファーポストでの横向きボレー
    'aerial_restarts.set_pieces.free_kick.direct.curled_over_wall.top_corner': 'かべこしにじょうかくへ',  # 壁越しに上角へ
    'control.dribbling.beat.change_pace.stop_start.burst': 'きゅうていしごのばくはつてきかそく',  # 急停止後の爆発的加速
    'control.receiving.by_ball.aerial.drop.instep': 'こうでましたへおとす',  # 甲で真下へ落とす
    'def_cover_shadow_adjust': 'かげのびちょうせい',  # 陰の微調整
    'def_front_post_clear': 'にあでさきにさわる',  # ニアで先に触る
}

# --- sort_key 生成（pykakasi 不要・検証と共用） ---
_ROWS = {
    "あ行": "あいうえお", "か行": "かきくけこ", "さ行": "さしすせそ",
    "た行": "たちつてと", "な行": "なにぬねの", "は行": "はひふへほ",
    "ま行": "まみむめも", "や行": "やゆよ", "ら行": "らりるれろ",
    "わ行": "わをん",
}
_DAKUTEN = dict(zip("がぎぐげござじずぜぞだぢづでどばびぶべぼゔ",
                    "かきくけこさしすせそたちつてとはひふへほう"))
_HANDAKUTEN = dict(zip("ぱぴぷぺぽ", "はひふへほ"))
_SMALL = dict(zip("ぁぃぅぇぉゃゅょっゎ", "あいうえおやゆよつわ"))
_VOWEL = {}
for _row in ["あいうえお", "かきくけこ", "さしすせそ", "たちつてと", "なにぬねの",
             "はひふへほ", "まみむめも", "らりるれろ"]:
    for _c, _v in zip(_row, "あいうえお"):
        _VOWEL[_c] = _v
_VOWEL.update({"や": "あ", "ゆ": "う", "よ": "お", "わ": "あ", "を": "お"})


def _base(ch):
    """(清音大書き, 種別コード) を返す。長音ーはここでは扱わない。"""
    small = ch in _SMALL
    c = _SMALL.get(ch, ch)
    if c in _DAKUTEN:
        return _DAKUTEN[c], 3 if small else 2
    if c in _HANDAKUTEN:
        return _HANDAKUTEN[c], 5 if small else 4
    return c, 1 if small else 0


def sort_key(reading, node_id):
    primary, secondary, prev = [], [], None
    for ch in reading:
        if ch == "ー":
            if prev is None or prev not in _VOWEL:
                raise ValueError(f"長音の直前母音が決められない: {reading!r}")
            primary.append(_VOWEL[prev])
            secondary.append("6")
            # prev は変えない（ーーが続いても同じ母音）
        else:
            b, code = _base(ch)
            primary.append(b)
            secondary.append(str(code))
            prev = b
    return "".join(primary) + "|" + "".join(secondary) + "|" + node_id


def row_of(reading):
    first = sort_key(reading, "").split("|")[0][0]
    for name, chars in _ROWS.items():
        if first in chars:
            return name
    raise ValueError(f"行が決められない: {reading!r}")


# --- 生成（pykakasi 必要） ---
def generate():
    from pykakasi import kakasi  # 生成時のみ必要
    kks = kakasi()
    nodes = json.loads(SRC.read_text(encoding="utf-8"))["nodes"]
    readings = {}
    for n in nodes:
        if n["id"] in OVERRIDES:
            reading = OVERRIDES[n["id"]]
        else:
            s = n["name_ja"]
            for a, b in EXPANSIONS:
                s = s.replace(a, b)
            s = "".join(x["hira"] for x in kks.convert(s))
            reading = SYMBOLS.sub("", s)
        readings[n["id"]] = {
            "name_ja": n["name_ja"],
            "reading": reading,
            "sort_key": sort_key(reading, n["id"]),
        }
    OUT.write_text(json.dumps({"rules_note": RULES_NOTE, "readings": readings},
                              ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT} ({len(readings)}件, 手直し{len(OVERRIDES)}件)")


# --- 検証（pykakasi 不要。保存済みJSON＋OVERRIDES＋元JSONのみ） ---
def verify():
    nodes = json.loads(SRC.read_text(encoding="utf-8"))["nodes"]
    data = json.loads(OUT.read_text(encoding="utf-8"))
    readings = data["readings"]
    ids = [n["id"] for n in nodes]
    assert len(ids) == len(set(ids)), "元JSONにid重複"
    assert set(readings) == set(ids), (
        f"件数/id不一致: 元{len(ids)} 読み{len(readings)} "
        f"欠け{sorted(set(ids)-set(readings))[:5]} 余分{sorted(set(readings)-set(ids))[:5]}")
    ok = re.compile(r"^[ぁ-んー]+$")
    for n in nodes:
        e = readings[n["id"]]
        assert e["name_ja"] == n["name_ja"], f"name_ja不一致 {n['id']}"
        assert ok.match(e["reading"]), f"ひらがな＋ー以外 {n['id']}: {e['reading']!r}"
        assert e["sort_key"] == sort_key(e["reading"], n["id"]), f"sort_key再計算不一致 {n['id']}"
        if n["id"] in OVERRIDES:
            assert e["reading"] == OVERRIDES[n["id"]], f"手直し未反映 {n['id']}"
    assert set(OVERRIDES) <= set(ids), "OVERRIDESに存在しないid"
    ordered = sorted(readings.items(), key=lambda kv: kv[1]["sort_key"])
    assert len({e["sort_key"] for e in readings.values()}) == len(readings), "sort_key重複"
    from collections import Counter
    rows = Counter(row_of(e["reading"]) for e in readings.values())
    print(f"検証OK: {len(readings)}件全てに読みあり（ひらがな＋ーのみ）、"
          f"sort_key再計算一致・一意、手直し{len(OVERRIDES)}件反映済み")
    print("行別件数:", " ".join(f"{r}{rows.get(r,0)}" for r in _ROWS),
          f"合計{sum(rows.values())}")
    print("先頭10:")
    for i, e in ordered[:10]:
        print(f"  {e['reading']}  {e['name_ja']}  ({i})")
    print("末尾10:")
    for i, e in ordered[-10:]:
        print(f"  {e['reading']}  {e['name_ja']}  ({i})")


if __name__ == "__main__":
    if "--verify" in sys.argv:
        verify()
    else:
        generate()
        verify()

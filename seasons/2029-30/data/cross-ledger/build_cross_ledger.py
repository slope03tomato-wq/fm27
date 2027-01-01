#!/usr/bin/env python3
"""クロス判定台帳ビルダー。

既存の .fmlens（FMMatchLens）全試合からクロスを1本ずつ抽出し、
言語シート（files/templates/football-language.md）準拠の一般用語＋数値条件で記録する。
ABC / B-high のような造語は使わない。判定は結果でなく上げる瞬間の状況で記録する。

使い方:
  python3 build_cross_ledger.py            # 既知の置き場所から全試合を集めて台帳を再生成
  新試合の追加: .fmlens を files/data/2029-30/fmlens/ に置いて再実行するだけ。
    ファイル名は YYYY-MM-DD-... 形式。対戦相手・ノジマのホーム/アウェイが
    ファイル名から読めない場合は cross-ledger-matches.json に1行足す。
  曖昧場面の修正: cross-ledger-labels.csv に cross_id,label,note を書くと
    再生成後も保持され、確認待ちから外れる。

出力（このフォルダ）:
  cross-ledger.csv            全クロス明細（1行=1本）
  cross-ledger-summary.md     条件別集計と読み方
  cross-ledger-ambiguous.csv  確認待ち（曖昧場面のみ）
  cross-ledger.json           集計の機械可読版

2026-12-24 数え直し（Q-1311、再検証#33の指摘3点への対応）:
  - xGは累積差分（旧 xg_after20frames / xg_after15sec）を廃止し、
    fmlens_metrics.assign_shot_xg のシュート単位帰属に置換。帰属先は
    「同一保持局面内で、そのクロスの後に起きた自チームのシュート」で、
    各シュートは直近の先行クロス1本にだけ帰属させる（重複なし）。
    窓は局面全体（保持が相手に移るまで）で時間では打ち切らない
    （FORMAT.md 第9節1項・7項。窓の起点と長さは summary にも明記）。
  - 供給種別を flags で分離: コーナー（bit6）／フリーキック（bit4）／
    オープンプレー。オープンプレーの集計はフリーキックを含まない。
  - 到達点は種別で扱いを分ける（同第9節17項）: 種別12・13・16は軌跡終点を
    実現した場所の近似として使う。種別15は実ボールが終点の3m以内に
    来たかを照合窓（trajectory_endpoint_window/geometry）で確認し、
    来ていないものは「未実現」として到達点系の列に入れない。

2026-12-25 P4・P5測定実施（Q-1328、Q-1311で範囲外として残置した2件）:
  - P4: 弾道の最高点を正本の取り方へ是正。着地は fmlens_metrics.landing_frame
    （completionTick が有効ならそのフレーム、蹴ったtick以下・欠落・8秒超なら
    実軌跡の最接近フレーム）、最高点は fmlens_metrics.max_height
    （蹴った次フレームから着地まで）。旧方式は「蹴ったフレーム〜
    completionTickフレーム」の最大値で、直前プレーの残りの高さや
    着地後の再上昇を拾うことがあった。
  - P5: 到達時点（着地フレーム）のエリア内人数を box_teammates_end /
    box_opponents_end / box_opponents_excl_gk_end / box_diff_end に追加。
    物差しは蹴った時点と同一（エリア定義・GK含む/除くの両数え）。
    到達が確認できない行（種別15の未実現・未確認、軌跡なし）は測定不可
    として空欄にする（推測で埋めない）。

2026-12-25 巻き方向の測定実施（Q-1331）:
  - 全行に swing（インスイング／アウトスイング／ストレート／分類不可）、
    swing_dev_m（ゴール中央側への膨らみを正とした符号付き最大ずれ、m）、
    swing_reason（分類不可の理由）を追加。実ボールの軌跡（蹴ったフレーム〜
    着地フレーム）が弦（蹴った地点→着地点）から横へ膨らんだ最大量と向きで
    分類し、閾値は SWING_THRESHOLD_M = 0.50m。着地点が確認できない行は
    分類不可（P5の測定可否と同じ408行が分類対象）。軌跡のみの分類で、
    蹴り足の左右は判定しない。
  - 得点の帰属を集計専用に追加（CSV列にはしない）: フレームのチーム得点
    （goals累積）の増分を直前の自チームシュート（16フレーム以内）へ帰属
    させ、既存のクロス帰属でクロスへ配分。巻き方向×結果の集計に使う。

2027-01-02 形式2.18対応の移植（もふもふ修正版 build_cross_ledger_fixed.py から
パーサー部分だけを正本へ移植。台帳の測定・集計ロジックは正本のまま不変）:
  - 2.18: フレームヘッダの period 差分は matchPeriod（基準-1）になり、その後に
    executedStage 差分 varint が possession バイトの前に挟まる。旧パーサーは
    その先頭バイト（例: 200）を possession と誤読して KeyError: 200 で停止した。
    両方を消費し、matchPeriod は vendor の playingPeriod 対応で period へ写像する。
  - 2.15+: チーム統計ブロック（53bit）と選手統計ブロック（bit44、24bit）を
    読み飛ばす。2.16+ のレコード種別8（選手スカウト）も読み飛ばす。
"""
import collections, csv, hashlib, json, math, pathlib, struct, sys, zlib

BASE = pathlib.Path(__file__).resolve().parent
GOAL = BASE.parents[2]                      # files/
sys.path.insert(0, str(GOAL))
import fmlens_metrics as FM   # 測定定義の正本（FORMAT.md 第9節）。定義関数は複製しない
HOME = pathlib.Path.home()
SEARCH_DIRS = [
    GOAL / "data/2029-30/fmlens",
    HOME / "workspace/your_files/deleted-goal-files/fm27-tactics-and-recruitment/data/2029-30/fmlens",
    HOME / "workspace/user/files",
]
# ファイル名から読めない試合の上書き（日付キー）
MATCH_OVERRIDES = {
    "2029-10-20": dict(opponent="日テレ・東京ヴェルディベレーザ", nojima="away", score="1-3"),
    "2029-10-24": dict(opponent="三菱重工浦和レッズレディース", nojima="home", score="1-0"),
    "2029-08-26": dict(opponent="AC長野パルセイロ・レディース", nojima="home", score="3-0"),
    "2029-09-01": dict(opponent="アルビレックス新潟レディース", nojima="away", score="2-0"),
    "2029-09-16": dict(opponent="日テレ・東京ヴェルディベレーザ（カップ）", nojima="home", score="0-0"),
    "2029-09-22": dict(opponent="RB大宮アルディージャWOMEN", nojima="home", score="0-0"),
    "2029-09-26": dict(opponent="セレッソ大阪ヤンマーレディース", nojima="away", score="4-1"),
    "2029-10-07": dict(opponent="ちふれASエルフェン埼玉", nojima="home", score="1-0"),
    "2029-10-13": dict(opponent="ジェフユナイテッド市原・千葉レディース", nojima="home", score="1-1"),
}
MISSING_MATCHES = ["サンフレッチェ広島レジーナ戦 3-1（.fmlens未取得）",
                   "マイナビ仙台レディース戦 カップ 2-0（.fmlens未取得）"]

# ---------- fmlens 高速パーサ（FMLENS2 format 2.12、台帳に必要な項目のみ） ----------
class R:
    __slots__ = ("b", "o")
    def __init__(self, b): self.b = b; self.o = 0
    def byte(self): v = self.b[self.o]; self.o += 1; return v
    def sbyte(self): v = struct.unpack_from("<b", self.b, self.o)[0]; self.o += 1; return v
    def u16(self): v = struct.unpack_from("<H", self.b, self.o)[0]; self.o += 2; return v
    def i16(self): v = struct.unpack_from("<h", self.b, self.o)[0]; self.o += 2; return v
    def u32(self): v = struct.unpack_from("<I", self.b, self.o)[0]; self.o += 4; return v
    def i32(self): v = struct.unpack_from("<i", self.b, self.o)[0]; self.o += 4; return v
    def f32(self): v = struct.unpack_from("<f", self.b, self.o)[0]; self.o += 4; return v
    def bytes(self, n): v = self.b[self.o:self.o + n]; self.o += n; return v
    def varuint(self):
        r = s = 0
        while True:
            x = self.b[self.o]; self.o += 1; r |= (x & 0x7f) << s; s += 7
            if not (x & 0x80): return r
    def varint(self):
        raw = self.varuint(); return (raw >> 1) ^ -(raw & 1)
    def floatxor(self, prev):
        bits = struct.unpack("<I", struct.pack("<f", prev))[0] ^ self.varuint()
        return struct.unpack("<f", struct.pack("<I", bits & 0xffffffff))[0]
    def string(self):
        n = self.varuint(); return self.bytes(n).decode()
    @property
    def atEnd(self): return self.o >= len(self.b)

TEAM_FIELDS = ['goals','xg','possessionTime','shots','shotsOnTarget','shotsOffTarget','blockedShots',
 'clearCutChances','passes','passesCompleted','crosses','crossesCompleted','aerials','aerialsWon',
 'progressivePasses','finalThirdPasses','tacklesAttempted','tacklesWon','fouls','corners','offsides',
 'yellowCards','redCards','firstHalfShots','secondHalfShots']

def read_team(r, prev, minor=12):
    mask = r.varuint(); out = dict(prev) if prev else {k: 0 for k in TEAM_FIELDS}
    for bit, k in enumerate(TEAM_FIELDS):
        if mask >> bit & 1:
            out[k] = r.floatxor(out[k] if prev else 0) if k == 'xg' else (out[k] if prev else 0) + r.varint()
    if minor >= 15:
        # 2.15+: team statistics block follows (53-bit mask; bit0 floatxor, rest varint).
        # Ledger does not use it, but it must be consumed or the stream desyncs.
        smask = r.varuint()
        for bit in range(53):
            if smask >> bit & 1:
                r.varuint() if bit == 0 else r.varint()
    return out

def skip_player_fields(r, p, mask):
    """isOnPitch だけ拾い、他は読み飛ばす。"""
    has = lambda b: (mask >> b) & 1
    if has(0): r.varuint()                      # rating floatxor
    if has(1): r.byte()                         # isSubstitute
    if has(2): p[4] = r.byte() != 0             # isOnPitch
    for bit in range(3, 9):
        if has(bit): r.varint()
    if has(9): r.varuint()                      # xg
    if has(10): r.varuint()                     # xa
    for bit in range(11, 43):
        if bit == 36: continue                  # distanceM の有無フラグ自体は値を持たない
        if bit == 37 and has(36): r.varuint()   # distanceM floatxor
        if has(bit): r.varint()
    if has(43): r.varint()
    if has(44):
        # 2.15+: player statistics block (24-bit mask; bits0-2 floatxor, rest varint).
        smask = r.varuint()
        for bit in range(24):
            if smask >> bit & 1:
                r.varuint() if bit < 3 else r.varint()
    return p

COMPACT = ((1 << 44) - 1) & ~(1 << 36)
COMPACT_215 = ((1 << 45) - 1) & ~(1 << 36)   # 2.15+ adds bit44 (player statistics)
def read_full_player(r, minor=12):
    slot = r.varuint(); pid = r.varint(); team = 'away' if r.byte() == 1 else 'home'
    x = r.i16() / 100; y = r.i16() / 100; r.varuint(); r.varuint()
    p = [slot, pid, team, x, False, y]          # slot,pid,team,x,onpitch,y
    skip_player_fields(r, p, COMPACT_215 if minor >= 15 else COMPACT); r.varint()
    return p

def read_event(r):
    e = {}
    e['eventIndex'] = r.varint(); e['tick'] = r.varint(); e['lat'] = r.f32(); e['lon'] = r.f32()
    e['team'] = 'away' if r.byte() == 1 else 'home'
    e['playerSlot'] = r.varint(); e['playerId'] = r.varint()
    e['receiverSlot'] = r.varint(); e['receiverId'] = r.varint()
    e['eventType'] = r.varint(); e['flags'] = r.varint()
    e['sequenceIndex'] = r.varint(); e['completionTick'] = r.varint()
    n = r.varuint(); e['traj'] = [(r.f32(), r.f32()) for _ in range(n)]
    return e

def skip_tail(r, fn):
    r.varuint(); tail = r.varuint()
    return [fn(r) for _ in range(tail)]

def skip_momentum(r):
    r.f32(); r.varint(); r.varint(); r.varint()

def skip_rating(r, nplayers):
    if not r.byte(): return
    mm = r.varuint()
    if mm & 1: r.varuint()
    if mm & 2: r.byte()
    if mm & 4: r.byte()
    for _ in range(nplayers):
        mask = r.varuint(); has = lambda b: (mask >> b) & 1
        if has(0):
            changed = r.varuint()
            for i in range(36):
                if changed >> i & 1: r.byte()
        for bit in (1, 2):
            if has(bit): r.varint()
        for bit in (3, 4, 5):
            if has(bit): r.sbyte()
        for bit in (6, 7, 8):
            if has(bit): r.byte()
        if has(9): r.varint()
        if has(11): r.varuint()
        if has(13): r.varuint()
        for bit in (14, 15):
            if has(bit): r.sbyte()
        if has(16): r.varint()
        if has(18):
            r.varuint(); tail = r.varuint(); r.bytes(tail * 16)
        for bit in (19, 20, 21, 22):
            if has(bit): r.byte()

def skip_tactics(r):
    marker = r.byte()
    if marker in (0, 1): return
    if marker == 2: r.string(); return
    if marker == 3:
        n = r.varuint(); r.bytes(n); return
    raise ValueError(f'tactics marker {marker}')

def parse(path):
    b = pathlib.Path(path).read_bytes(); r = R(b)
    assert r.bytes(8) == b'FMLENS2\x00'
    r.u16(); minor = r.u16(); r.o = r.u32()
    frames = []; events = {}
    while not r.atEnd:
        rt = r.byte()
        if rt in (1, 5, 7, 3, 8):   # 8 = player scouting record (2.16+), skippable
            ln = r.u32(); r.u32(); r.bytes(ln)
        elif rt == 4:
            ln = r.u32(); r.u32(); r.bytes(ln); break
        elif rt == 2:
            tail = r.bytes(28); r.u32()
            hr = R(tail); hr.u32(); comp = hr.u16(); hr.i32(); hr.i32()
            fc = hr.u16(); ulen = hr.u32(); clen = hr.u32(); hr.u32()
            payload = r.bytes(clen)
            if comp == 1: payload = zlib.decompress(payload)
            assert len(payload) == ulen
            read_frames(payload, fc, frames, events, minor)
        else:
            raise ValueError(f'unknown record {rt}')
    return frames, sorted(events.values(), key=lambda e: (e['tick'], e['eventIndex']))

def _playing_period(match_period, prev_period, dtick):
    # Mirrors vendor matchPeriod.ts playingPeriod() for 2.18 matchPeriod values.
    if match_period is not None and 6 <= match_period <= 9: return match_period - 5
    if match_period in (0, 1): return 1
    if match_period in (2, 3): return match_period
    if prev_period is not None and 1 <= prev_period <= 4: return prev_period
    if dtick >= 105 * 240: return 4
    if dtick >= 45 * 240 or match_period in (4, 5): return 2
    return 1

def read_frames(payload, fc, frames, events, minor=12):
    r = R(payload); prev = None   # ブロック先頭はフルスナップショット（前ブロックから差分を継がない）
    for _ in range(fc):
        flags = r.byte(); roster = flags & 1; pitch = flags & 2
        seq = (prev['sequence'] if prev else 0) + r.varint()
        tick = (prev['tick'] if prev else 0) + r.varint()
        dtick = (prev['displayTick'] if prev else 0) + r.varint()
        cap = (prev['captured'] if prev else 0) + r.varint()
        match_period = executed_stage = None
        if minor >= 18:
            # 2.18: period delta is matchPeriod (base -1), followed by an
            # executedStage delta varint BEFORE the possession byte.
            # The old parser read that varint's first byte (e.g. 200) as
            # possession -> KeyError: 200. Consume both, map to playing period.
            raw = (prev['matchPeriod'] if prev and prev['matchPeriod'] is not None else -1) + r.varint()
            stage = (prev['executedStage'] if prev and prev['executedStage'] is not None else 0) + r.varint()
            match_period = None if raw == -1 else raw
            executed_stage = None if stage == 0 else stage
            period = _playing_period(match_period, prev['period'] if prev else None, dtick)
        else:
            period = (prev['period'] if prev else 0) + r.varint()
        poss_byte = r.byte()
        if poss_byte not in (0, 1, 2):
            raise ValueError(f'invalid possession marker {poss_byte} (minor={minor}, tick={tick})')
        poss = {0: None, 1: 'home', 2: 'away'}[poss_byte]
        holder = r.varuint()
        bx = (prev['ballX'] if prev else 0) + (r.varint() if flags & 4 else 0)
        by = (prev['ballY'] if prev else 0) + (r.varint() if flags & 8 else 0)
        bz = (prev['ballZ'] if prev else 0) + (r.varint() if flags & 16 else 0)
        hw = prev['halfW'] if prev else 0; hl = prev['halfL'] if prev else 0
        if pitch: hw = r.f32(); hl = r.f32()
        home = read_team(r, prev['home'] if prev else None, minor)
        away = read_team(r, prev['away'] if prev else None, minor)
        if roster:
            n = r.varuint(); players = [read_full_player(r, minor) for _ in range(n)]
        else:
            players = []
            for prior in prev['players']:
                qx = round(prior[3] * 100) + r.varint(); qy = round(prior[5] * 100) + r.varint()
                pf = r.byte()
                if pf & 4: r.varint()
                if pf & 8: r.varint()
                mask = r.varuint() if pf & 1 else 0
                p = list(prior); p[3] = qx / 100; p[5] = qy / 100
                skip_player_fields(r, p, mask)
                if pf & 2: r.varint()
                players.append(p)
        for e in skip_tail(r, read_event):
            events[e['eventIndex']] = e
        skip_tail(r, skip_momentum); skip_tail(r, skip_momentum)
        skip_rating(r, len(players)); skip_tactics(r)
        fr = dict(sequence=seq, tick=tick, displayTick=dtick, captured=cap, period=period,
                  matchPeriod=match_period, executedStage=executed_stage,
                  possession=poss, holderSlot=(holder - 1 if holder > 0 else None),
                  ballX=bx, ballY=by, ballZ=bz, halfW=hw, halfL=hl,
                  home=home, away=away, players=players)
        frames.append(fr); prev = fr

# ---------- 測定定義（言語シート準拠） ----------
def lane_of(d):   # d=中央線からの横距離(m)。境界は内側に含める
    return '中央' if d <= 9.16 else 'ハーフスペース' if d <= 20.16 else 'ワイド'
def zone_of(lx, ay, halfL):
    """lx: 攻撃側から見た横位置(+が左), ay: 中央から攻撃方向への縦位置(m)。"""
    third = 'ファイナルサード' if ay > halfL / 3 else '自陣サード' if ay < -halfL / 3 else 'ミドルサード'
    ln = lane_of(abs(lx))
    side = '左' if lx > 9.16 else '右' if lx < -9.16 else ''
    return third + (side + ln if ln != '中央' else ln)
def height_class(h):
    return 'ローボール' if h < 0.6 else 'ミドルボール' if h <= 1.8 else 'ハイボール'

# ---------- 巻き方向（Q-1331、2026-12-25ユーザー決定） ----------
# 実ボールの軌跡（蹴ったフレーム〜着地フレーム）が、蹴った地点→着地点の
# 弦から横へ膨らんだ最大量とその向きで分類する。ゴール中央側への膨らみが
# 閾値以上ならインスイング、反対側ならアウトスイング、未満ならストレート。
# 軌跡のみの分類であり、蹴り足の左右（利き足）は判定しない。
SWING_THRESHOLD_M = 0.50    # ストレートとの境界（最大ずれ量、m）
SWING_MIN_CHORD_M = 2.0     # これ未満の弦は分類不可（短すぎて曲がりを測れない）
SWING_REF_EPS_M = 0.05      # ゴール中央が弦からこの距離未満なら参照方向が定まらない

def swing_measure(K, L, pts, halfL):
    """弦 K->L に対する軌跡 pts の最大横ずれを測る。
    K・L・pts は攻撃側基準 (lx, ay)。ゴール中央は (0, halfL)。
    戻り値 (dev, dev_norm, sg):
      dev      … 符号付き最大ずれ（進行方向の左側が正、m）
      dev_norm … ゴール中央側への膨らみを正に直した符号付き最大ずれ（m）
      sg       … ゴール中央の弦からの符号付き距離（dev と同じ符号系、m）"""
    dx, dy = L[0] - K[0], L[1] - K[1]
    chord = math.hypot(dx, dy)
    if chord == 0: return 0.0, 0.0, 0.0
    dev = max(((dx * (P[1] - K[1]) - dy * (P[0] - K[0])) / chord for P in pts),
              key=abs)
    sg = (dx * (halfL - K[1]) - dy * (0.0 - K[0])) / chord
    return dev, (dev if sg >= 0 else -dev), sg
def dist_class(d):
    return 'ショートパス' if d < 15 else 'ミドルパス' if d <= 30 else 'ロングパス'

ORIENT = {}
def norm(period, x, y):
    """生座標 -> ホーム攻撃方向基準 (lx+ = ホーム左, ay+ = アウェイゴール方向)。
    方向は試合・ピリオドごとにホームGKの位置から判定する（ORIENT）。"""
    s = ORIENT.get(period, -1 if period == 1 else 1)
    return (-s * x, s * y)

def collect_matches():
    seen = {}
    for d in SEARCH_DIRS:
        if not d.exists(): continue
        for p in sorted(d.glob('*.fmlens')):
            sha = hashlib.sha256(p.read_bytes()).hexdigest()
            if sha not in seen: seen[sha] = p
    matches = []
    extra = {}
    reg = BASE / 'cross-ledger-matches.json'
    if reg.exists(): extra = json.loads(reg.read_text())
    for sha, p in seen.items():
        date = p.name[:10]
        meta = dict(MATCH_OVERRIDES.get(date, {})); meta.update(extra.get(date, {}))
        if 'opponent' not in meta:
            meta = dict(opponent=p.stem, nojima='home' if 'Nojima' in p.name.split('-vs-')[0] else 'away', score='')
        matches.append(dict(date=date, path=str(p), sha256=sha, **meta))
    return sorted(matches, key=lambda m: m['date'])

def player_names():
    """浦和戦台本JSONのスロット→名前と、選手ID→名前（他試合のノジマ選手同定用）。"""
    names = {}
    p = GOAL / 'matches/2029-10-24-urawa/fmlens-analysis.json'
    if p.exists():
        for pl in json.loads(p.read_text()).get('lineup', []):
            names[pl['slot']] = pl['name']
    return names

def extract(match, id2name):
    frames, events = parse(match['path'])
    frames = [f for f in frames if f['period'] < 3]
    # 攻撃方向の判定: ホームGK(slot0)の平均yがある側がホームの守るゴール
    ORIENT.clear()
    for period in (1, 2):
        ys = [p[5] for f in frames[::200] if f['period'] == period
              for p in f['players'] if p[0] == 0 and p[4]]
        if ys: ORIENT[period] = -1 if sum(ys) / len(ys) > 0 else 1
    by_tick = {f['tick']: i for i, f in enumerate(frames)}
    halfL = frames[-1]['halfL'] or 50.325
    nojima = match['nojima']
    # 正本 landing_frame / estimate_landing 用のノジマ基準ボール座標（_ball）。
    # 着地判定は端点との距離のみに依存するため、端点も同じ基準へ変換して渡す
    ns = 1 if nojima == 'home' else -1
    for f in frames:
        bx, by = norm(f['period'], f['ballX'] / 100, f['ballY'] / 100)
        f['_ball'] = (ns * bx, ns * by)
    landing_sources = collections.Counter()
    # 保持局面（possession が同一チームで続く区間。None は直前継続）
    seq_start = {}   # frame index -> (team, start displayTick, prev team, none-gap frames)
    cur_team, cur_start, prev_team, gap = None, None, None, 0
    for i, f in enumerate(frames):
        if f['possession'] is None:
            gap += 1
        elif f['possession'] != cur_team:
            prev_team, cur_team, cur_start = cur_team, f['possession'], f['displayTick']
            seq_start[i] = (cur_team, cur_start, prev_team, gap); gap = 0
        else:
            gap = 0
        f['_seq'] = (cur_team, cur_start, prev_team)
    # 保持局面の通し番号（xG帰属の単位。保持チーム×ピリオドが変わるたびに進める。
    # possession=None のフレームは直前の局面の継続として同じ番号を保つ）
    seq_id, cur_key = -1, None
    for f in frames:
        if f['possession'] is not None:
            key = (f['possession'], f['period'])
            if key != cur_key:
                cur_key = key; seq_id += 1
        f['_seqid'] = seq_id
    # シュート単位xG帰属（正本 fmlens_metrics.assign_shot_xg、累積差分は使わない）
    shot_rows = [dict(team=e['team'], type=e['eventType'], frame_idx=by_tick[e['tick']],
                      eventIndex=e['eventIndex'], seq=frames[by_tick[e['tick']]]['_seqid'])
                 for e in events if e['eventType'] in FM.SHOT_TYPES and e['tick'] in by_tick]
    xg_diag = {t: FM.assign_shot_xg(frames, shot_rows, t) for t in ('home', 'away')}
    # 得点の帰属（Q-1331、集計専用。CSV列にはしない）: フレームのチーム得点
    # （goals 累積）の増分を、その直前の自チームシュートへ帰属させる。
    # 実測では増分はシュートの2〜8フレーム後に登録された（窓は16フレーム）
    for s in shot_rows: s['_goal'] = 0
    for team in ('home', 'away'):
        tshots = sorted((s for s in shot_rows if s['team'] == team),
                        key=lambda s: s['frame_idx'])
        prev_g, last_shot, si = frames[0][team]['goals'], None, 0
        for gi in range(1, len(frames)):
            while si < len(tshots) and tshots[si]['frame_idx'] <= gi:
                last_shot = tshots[si]; si += 1
            g = frames[gi][team]['goals']
            if g > prev_g:
                if last_shot is not None and gi - last_shot['frame_idx'] <= 16:
                    last_shot['_goal'] += g - prev_g
                prev_g = g
    goals_check = dict(
        frame_goals=frames[-1]['home']['goals'] + frames[-1]['away']['goals'],
        attributed=sum(s['_goal'] for s in shot_rows))
    # 浦和戦で選手ID→名前を学習
    slot_names = player_names() if match['date'] == '2029-10-24' else {}
    rows = []
    cross_meta = []   # rows と平行（xG帰属用: フレーム番号・局面番号・攻撃チーム）
    crosses = [e for e in events if e['eventType'] in (12, 13, 15, 16) and e['tick'] in by_tick]
    for n, e in enumerate(crosses, 1):
        i = by_tick[e['tick']]; f = frames[i]; period = f['period']
        atk = e['team']; dfn = 'away' if atk == 'home' else 'home'
        sign = 1 if atk == 'home' else -1     # 攻撃側基準へ鏡像
        def ball_atk(k):   # フレーム k の実ボール位置（攻撃側基準）
            fk = frames[k]
            bx, by = norm(fk['period'], fk['ballX'] / 100, fk['ballY'] / 100)
            return (sign * bx, sign * by)
        lx, ay = norm(period, e['lat'], e['lon']); lx, ay = sign * lx, sign * ay
        if e['traj']:
            elx, eay = norm(period, e['traj'][-1][0], e['traj'][-1][1]); elx, eay = sign * elx, sign * eay
        else:
            elx, eay = lx, ay
        # 弾道の最高点（P4是正、Q-1328）: 正本 fmlens_metrics の取り方に統一。
        # 着地は landing_frame（completionTick が有効ならそのフレーム、蹴った
        # tick以下・欠落・8秒超なら実軌跡の最接近フレーム）、最高点は
        # max_height（蹴った次フレームから着地まで）。端点は _ball と同じ
        # ノジマ基準へ変換して渡す（着地判定は距離のみに依存する）
        conv = 1 if atk == nojima else -1
        rec = dict(frame_idx=i, type=e['eventType'], tick=e['tick'],
                   comp=e['completionTick'], elx=conv * elx, eay=conv * eay)
        land_i, _land_d, land_src = FM.landing_frame(frames, rec, by_tick)
        max_h = FM.max_height(frames, rec, land_i)
        landing_sources[land_src] += 1
        dist = math.hypot(elx - lx, eay - ay)
        corner = bool(e['flags'] & 64)
        # 供給種別（flags で分離。コーナーが最優先、次にフリーキック bit4）
        supply = 'コーナー' if corner else 'フリーキック' if e['flags'] & FM.FK_BIT else 'オープンプレー'
        # 到達点の扱い（FORMAT.md 第9節17項）: 種別15は未実現の行き先が混ざるため、
        # 実ボールが軌跡終点の3m以内に来たかを正本の照合窓・幾何で確認する
        end_status = '実現した場所の近似'
        if not e['traj']:
            end_status = '軌跡なし（供給点で代用）'
        elif FM.traj_end_meaning(e['eventType']) == '未実現の行き先または事後の投影が混ざる':
            j_end, j_comp, _ok = FM.trajectory_endpoint_window(
                i, by_tick.get(e['completionTick']), e['completionTick'], e['tick'],
                len(frames), lambda k: frames[k]['period'], lambda k: frames[k]['displayTick'])
            def ball_at(k):
                bx, by = norm(frames[k]['period'], frames[k]['ballX'] / 100, frames[k]['ballY'] / 100)
                return (sign * bx, sign * by)
            ball = [ball_at(k) for k in range(i, j_end + 1)]
            ball_comp = [ball_at(k) for k in range(i, j_comp + 1)]
            if len(ball) >= 2 and len(ball_comp) >= 2:
                geo = FM.trajectory_endpoint_geometry(ball, ball_comp, (lx, ay), (elx, eay))
                end_status = ('到達（実ボール3m以内を確認）' if geo['min_ball_dist_m'] <= 3.0
                              else '未実現（到達として数えない）')
            else:
                end_status = '未確認（照合窓不足）'
        end_unrealized = end_status.startswith('未実現')
        # 到達時点のエリア内人数（P5、Q-1328）: 着地フレームの選手位置を、
        # 蹴った時点と同じ物差し（エリア定義・相手はGK含む/除くの両数え）で数える。
        # 到達が確認できない行（種別15の未実現・未確認、軌跡なし）は測定不可
        # として空欄にする（推測で埋めない）
        box_end = None
        if end_status in ('実現した場所の近似', '到達（実ボール3m以内を確認）'):
            lf = frames[land_i]; lperiod = lf['period']
            ba = bd = bd_ex = 0
            for p in lf['players']:
                if not p[4]: continue
                plx, pay = norm(lperiod, p[3], p[5]); plx, pay = sign * plx, sign * pay
                if not (abs(plx) <= 20.16 and pay >= halfL - 16.5): continue
                if p[2] == atk: ba += 1
                elif p[2] == dfn:
                    bd += 1
                    if p[0] not in (0, 18): bd_ex += 1
            box_end = (ba, bd, bd_ex)
        # 巻き方向（Q-1331）: 実ボールの軌跡が弦（蹴った地点＝蹴ったフレームの
        # ボール位置 → 着地点＝着地フレームのボール位置）から横へ膨らんだ
        # 最大量と向きで分類する。着地点が確認できない行（種別15の未実現・
        # 未確認、軌跡なし）は分類不可とし、理由を swing_reason に記録する
        # （推測で埋めない）。分類できた行は swing_dev_m に、ゴール中央側への
        # 膨らみを正とした符号付き最大ずれ（m）を記録する
        swing, swing_dev, swing_reason = '分類不可', '', ''
        if end_status == '未実現（到達として数えない）':
            swing_reason = '未実現（着地点が確認できない）'
        elif end_status == '未確認（照合窓不足）':
            swing_reason = '未確認（照合窓不足）'
        elif end_status == '軌跡なし（供給点で代用）':
            swing_reason = '軌跡なし'
        elif frames[i]['period'] != frames[land_i]['period']:
            swing_reason = 'ピリオド跨ぎ'
        elif land_i - i + 1 < 3:
            swing_reason = '軌跡点不足（3点未満）'
        else:
            K, L = ball_atk(i), ball_atk(land_i)
            if math.hypot(L[0] - K[0], L[1] - K[1]) < SWING_MIN_CHORD_M:
                swing_reason = '弦が短い（2m未満）'
            else:
                pts = [ball_atk(k) for k in range(i, land_i + 1)]
                _dev, dev_norm, sg = swing_measure(K, L, pts, halfL)
                if abs(dev_norm) < SWING_THRESHOLD_M:
                    swing, swing_dev = 'ストレート', round(dev_norm, 2)
                elif abs(sg) < SWING_REF_EPS_M:
                    swing_reason = 'ゴール中央が弦上（参照方向が定まらない）'
                else:
                    swing = 'インスイング' if dev_norm > 0 else 'アウトスイング'
                    swing_dev = round(dev_norm, 2)
        # 局面: 保持局面開始からの経過（試合時計 displayTick 4tick=1秒）
        team_seq, start_dt, prev_team = f['_seq']
        elapsed = (f['displayTick'] - start_dt) / 4 if start_dt is not None else None
        if corner:
            phase = 'コーナーキック'
        elif elapsed is not None and elapsed <= 15 and prev_team == dfn:
            phase = '攻撃トランジション15秒以内'
        elif elapsed is not None and elapsed > 15:
            phase = '保持15秒以上'
        else:
            phase = '保持15秒以内（奪回直後でない）'
        # エリア内人数・相手密度（蹴った時点）
        box_atk = box_dfn = box_dfn_excl_gk = 0
        opp_near_end = {5: 0, 10: 0}; nearest_opp_end = nearest_opp_kicker = None
        for p in f['players']:
            if not p[4]: continue
            plx, pay = norm(period, p[3], p[5]); plx, pay = sign * plx, sign * pay
            in_box = abs(plx) <= 20.16 and pay >= halfL - 16.5
            is_gk = p[0] in (0, 18)
            if p[2] == atk and in_box: box_atk += 1
            if p[2] == dfn:
                if in_box:
                    box_dfn += 1
                    if not is_gk: box_dfn_excl_gk += 1
                d_end = math.hypot(plx - elx, pay - eay)
                d_kick = math.hypot(plx - lx, pay - ay)
                for rad in opp_near_end:
                    if d_end <= rad: opp_near_end[rad] += 1
                nearest_opp_end = d_end if nearest_opp_end is None else min(nearest_opp_end, d_end)
                nearest_opp_kicker = d_kick if nearest_opp_kicker is None else min(nearest_opp_kicker, d_kick)
        box_area = 40.32 * 16.5
        gslot = e['playerSlot'] + (18 if atk == 'away' else 0)
        rslot = None if e['receiverSlot'] == 255 else e['receiverSlot'] + (18 if atk == 'away' else 0)
        name = slot_names.get(gslot) or id2name.get(e['playerId']) or ''
        if match['date'] == '2029-10-24' and name:
            id2name[e['playerId']] = name
        rname = slot_names.get(rslot) or id2name.get(e['receiverId']) or '' if rslot is not None else ''
        # 曖昧判定（自動で断定せず確認待ちへ）
        amb = []
        if abs(max_h - 0.6) <= 0.05 or abs(max_h - 1.8) <= 0.05: amb.append('弾道境界付近')
        if min(abs(abs(lx) - 9.16), abs(abs(lx) - 20.16)) <= 0.3: amb.append('レーン境界付近')
        if abs(abs(ay) - halfL / 3) <= 0.5: amb.append('サード境界付近')
        if not e['traj']: amb.append('軌道なし')
        if e['completionTick'] <= e['tick']: amb.append('完了時刻なし')
        if elapsed is not None and 14 <= elapsed <= 16 and not corner: amb.append('局面15秒境界付近')
        if lane_of(abs(lx)) == '中央' and not corner: amb.append('中央レーンから（クロスか要確認）')
        if eay > halfL + 5 or abs(elx) > 39: amb.append('到達点がピッチ外')
        s = f['displayTick'] / 4
        rows.append(dict(
            cross_id=f"{match['date']}-{n:03d}", date=match['date'], opponent=match['opponent'],
            team='ノジマ' if atk == nojima else '相手',
            time=f"{int(s // 60)}:{int(s % 60):02d}", tick=e['tick'],
            player=name, player_id=e['playerId'], slot=gslot,
            receiver=rname, completed='完了' if rslot is not None else '未完了',
            corner='コーナー' if corner else 'オープンプレー',
            supply=supply,
            phase=phase, elapsed_sec='' if elapsed is None else round(elapsed, 1),
            zone=zone_of(lx, ay, halfL), depth_from_goalline_m=round(halfL - ay, 2),
            width_from_center_m=round(abs(lx), 2), lx=round(lx, 2), ay=round(ay, 2),
            end_zone='未実現' if end_unrealized else zone_of(elx, eay, halfL),
            end_lx=round(elx, 2), end_ay=round(eay, 2),
            end_in_box='未実現' if end_unrealized else
                       ('エリア内' if abs(elx) <= 20.16 and eay >= halfL - 16.5 else 'エリア外'),
            end_status=end_status,
            trajectory=height_class(max_h), max_height_m=round(max_h, 2),
            distance_class=dist_class(dist), distance_m=round(dist, 2),
            box_teammates=box_atk, box_opponents=box_dfn, box_opponents_excl_gk=box_dfn_excl_gk,
            box_diff=box_atk - box_dfn,
            box_teammates_end='' if box_end is None else box_end[0],
            box_opponents_end='' if box_end is None else box_end[1],
            box_opponents_excl_gk_end='' if box_end is None else box_end[2],
            box_diff_end='' if box_end is None else box_end[0] - box_end[1],
            swing=swing, swing_dev_m=swing_dev, swing_reason=swing_reason,
            opp_density_per100m2=round(box_dfn / box_area * 100, 2),
            opp_within5m_end='' if end_unrealized else opp_near_end[5],
            opp_within10m_end='' if end_unrealized else opp_near_end[10],
            nearest_opp_end_m='' if end_unrealized or nearest_opp_end is None else round(nearest_opp_end, 2),
            nearest_opp_kicker_m='' if nearest_opp_kicker is None else round(nearest_opp_kicker, 2),
            xg_attributed=0.0, attributed_shots=0,
            situation=(f"{phase}、エリア内味方{box_atk}人・相手{box_dfn}人、"
                       f"{height_class(max_h)}、{dist_class(dist)}"),
            ambiguous=';'.join(amb), label='', note='',
            event_type=e['eventType'], flags=e['flags'],
        ))
        cross_meta.append(dict(frame_i=i, seq=f['_seqid'], team=atk))
    # シュートの帰属: 同一保持局面・同一チームで、各シュートを直近の先行クロス
    # 1本にだけ帰属させる（重複なし）。窓は局面全体（保持が相手に移るまで）
    by_key = collections.defaultdict(list)
    for meta in cross_meta: by_key[(meta['seq'], meta['team'])].append(meta)
    for meta in cross_meta: meta['xg'] = 0.0; meta['n'] = 0; meta['goals'] = 0
    for s in sorted(shot_rows, key=lambda r: r['frame_idx']):
        cands = [m for m in by_key.get((s['seq'], s['team']), [])
                 if m['frame_i'] <= s['frame_idx']]
        if cands:
            m = max(cands, key=lambda m: m['frame_i'])
            m['xg'] += s['_xg']; m['n'] += 1; m['goals'] += s['_goal']
    for row, meta in zip(rows, cross_meta):
        row['xg_attributed'] = round(meta['xg'], 3)
        row['attributed_shots'] = meta['n']
        row['_goals'] = meta['goals']   # 集計専用（main で取り除いてからCSV化）
    last = frames[-1]
    stat = dict(home_crosses=last['home']['crosses'], away_crosses=last['away']['crosses'],
                frames=len(frames), halfL=halfL, landing_sources=dict(landing_sources),
                goals_check=goals_check,
                xg_diag={t: {k: v for k, v in xg_diag[t].items() if k != 'delay_frames'}
                         for t in ('home', 'away')})
    return rows, stat

def aggregate(rows, keyfn):
    g = collections.defaultdict(list)
    for r in rows: g[keyfn(r)].append(r)
    out = []
    for k in sorted(g, key=lambda k: -len(g[k])):
        v = g[k]
        out.append(dict(condition=k, crosses=len(v),
                        completed=sum(r['completed'] == '完了' for r in v),
                        completed_rate=round(sum(r['completed'] == '完了' for r in v) / len(v), 3),
                        xg_sum=round(sum(r['xg_attributed'] for r in v), 3),
                        xg_per_cross=round(sum(r['xg_attributed'] for r in v) / len(v), 4)))
    return out

def table_md(rows):
    if not rows: return '（なし）\n'
    head = '| 条件 | 本数 | 完了 | 完了率 | 帰属xG合計 | 1本あたり |\n|---|---:|---:|---:|---:|---:|\n'
    return head + ''.join(
        f"| {r['condition']} | {r['crosses']} | {r['completed']} | {r['completed_rate']:.1%} | "
        f"{r['xg_sum']:.3f} | {r['xg_per_cross']:.4f} |\n" for r in rows)

def main():
    labels = {}
    lf = BASE / 'cross-ledger-labels.csv'
    if lf.exists():
        for r in csv.DictReader(lf.open(encoding='utf-8')):
            if r.get('cross_id'): labels[r['cross_id']] = (r.get('label', ''), r.get('note', ''))
    matches = collect_matches()
    id2name = {}
    # 浦和戦を先に読んで選手ID→名前を学習してから全試合（日付順に並べ直す）
    ordered = sorted(matches, key=lambda m: m['date'] != '2029-10-24')
    all_rows, match_stats = [], []
    for m in ordered:
        rows, stat = extract(m, id2name)
        all_rows += rows
        match_stats.append(dict(date=m['date'], opponent=m['opponent'], score=m.get('score', ''),
                                nojima=m['nojima'], crosses_ledger=len(rows),
                                nojima_crosses=sum(r['team'] == 'ノジマ' for r in rows),
                                opp_crosses=sum(r['team'] == '相手' for r in rows),
                                teamstat_home=stat['home_crosses'], teamstat_away=stat['away_crosses'],
                                frames=stat['frames'], landing_sources=stat['landing_sources'],
                                goals_check=stat['goals_check'],
                                sha256=m['sha256'][:12],
                                xg_diag=stat['xg_diag']))
        print(m['date'], m['opponent'], 'crosses', len(rows), 'stat', stat['home_crosses'], stat['away_crosses'])
    # 名前が後から分かった行を補完
    for r in all_rows:
        if not r['player'] and r['player_id'] in id2name: r['player'] = id2name[r['player_id']]
        if r['cross_id'] in labels:
            r['label'], r['note'] = labels[r['cross_id']]
    all_rows.sort(key=lambda r: (r['date'], r['tick']))
    match_stats.sort(key=lambda m: m['date'])
    # 得点帰属（集計専用）は cross_id 引きにして行から取り除く（CSV列にしない）
    goals_by_id = {r['cross_id']: r.pop('_goals', 0) for r in all_rows}

    fields = list(all_rows[0].keys())
    with (BASE / 'cross-ledger.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=fields); w.writeheader(); w.writerows(all_rows)
    amb = [r for r in all_rows if r['ambiguous'] and not r['label']]
    with (BASE / 'cross-ledger-ambiguous.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=fields); w.writeheader(); w.writerows(amb)
    if not lf.exists():
        lf.write_text('cross_id,label,note\n', encoding='utf-8')

    nojima_open = [r for r in all_rows if r['team'] == 'ノジマ' and r['supply'] == 'オープンプレー']
    opp_open = [r for r in all_rows if r['team'] == '相手' and r['supply'] == 'オープンプレー']
    corners = [r for r in all_rows if r['supply'] == 'コーナー']
    fks = [r for r in all_rows if r['supply'] == 'フリーキック']
    nojima_fk = [r for r in fks if r['team'] == 'ノジマ']
    opp_fk = [r for r in fks if r['team'] == '相手']
    aggs = {
        'nojima_open_by_situation': aggregate(nojima_open, lambda r:
            f"{'攻撃トランジション15秒以内' if r['phase'].startswith('攻撃トランジション') else '保持'}・"
            f"エリア内味方{'3人以上' if r['box_teammates'] >= 3 else '2人以下'}・{r['trajectory']}"),
        'nojima_open_by_trajectory': aggregate(nojima_open, lambda r: r['trajectory']),
        'nojima_open_by_phase': aggregate(nojima_open, lambda r: r['phase']),
        'nojima_open_by_box_teammates': aggregate(nojima_open, lambda r:
            'エリア内味方3人以上' if r['box_teammates'] >= 3 else 'エリア内味方2人以下'),
        'nojima_open_by_box_diff': aggregate(nojima_open, lambda r:
            'エリア内人数 味方優位' if r['box_diff'] > 0 else 'エリア内人数 同数' if r['box_diff'] == 0 else 'エリア内人数 相手優位'),
        'nojima_open_by_box_diff_end': aggregate(
            [r for r in nojima_open if r['box_diff_end'] != ''], lambda r:
            '到達時点 人数 味方優位' if r['box_diff_end'] > 0 else '到達時点 人数 同数' if r['box_diff_end'] == 0 else '到達時点 人数 相手優位'),
        'nojima_open_by_zone_lane': aggregate(nojima_open, lambda r: lane_of(abs(r['lx']))),
        'nojima_open_by_player': aggregate([r for r in nojima_open if r['player']], lambda r: r['player']),
        'opp_open_by_trajectory': aggregate(opp_open, lambda r: r['trajectory']),
        'corners_by_team': aggregate(corners, lambda r: r['team']),
        'fk_by_team': aggregate(fks, lambda r: r['team']),
        'nojima_fk_by_trajectory': aggregate(nojima_fk, lambda r: r['trajectory']),
        'opp_fk_by_trajectory': aggregate(opp_fk, lambda r: r['trajectory']),
        'end_status_by_type': aggregate(all_rows, lambda r: f"種別{r['event_type']}・{r['end_status']}"),
        'swing_by_team_supply': aggregate(all_rows, lambda r: f"{r['team']}・{r['supply']}・{r['swing']}"),
        'swing_by_player': aggregate([r for r in all_rows if r['player']],
                                      lambda r: f"{r['player']}（{r['team']}）・{r['swing']}"),
        'swing_unclassified_reasons': aggregate(
            [r for r in all_rows if r['swing'] == '分類不可'], lambda r: r['swing_reason']),
    }
    def swing_result(rows_):
        return dict(crosses=len(rows_),
                    arrived_in_box=sum(r['end_in_box'] == 'エリア内' for r in rows_),
                    completed=sum(r['completed'] == '完了' for r in rows_),
                    attributed_shots=sum(r['attributed_shots'] for r in rows_),
                    attributed_goals=sum(goals_by_id.get(r['cross_id'], 0) for r in rows_),
                    xg_sum=round(sum(r['xg_attributed'] for r in rows_), 3))
    aggs['swing_results'] = {c: swing_result([r for r in all_rows if r['swing'] == c])
                             for c in ('インスイング', 'アウトスイング', 'ストレート', '分類不可')}
    (BASE / 'cross-ledger.json').write_text(json.dumps(
        dict(matches=match_stats, missing=MISSING_MATCHES, aggregates=aggs,
             totals=dict(crosses=len(all_rows), nojima_open=len(nojima_open),
                         opp_open=len(opp_open), corners=len(corners),
                         fk=len(fks), nojima_fk=len(nojima_fk), opp_fk=len(opp_fk),
                         ambiguous=len(amb),
                         box_end_measurable=sum(r['box_diff_end'] != '' for r in all_rows),
                         end_unrealized=sum(r['end_status'].startswith('未実現') for r in all_rows),
                         attributed_shots=sum(r['attributed_shots'] for r in all_rows),
                         attributed_goals=sum(goals_by_id.values()),
                         swing_classified=sum(r['swing'] != '分類不可' for r in all_rows),
                         swing_threshold_m=SWING_THRESHOLD_M,
                         xg_attributed_total=round(sum(r['xg_attributed'] for r in all_rows), 3))),
        ensure_ascii=False, indent=1), encoding='utf-8')

    md = []
    md.append('# クロス判定台帳（2029-30シーズン）\n')
    md.append('言語シート準拠：造語は使わず、一般用語＋数値条件で記録する。'
              '判定は結果でなく上げる瞬間の状況。コーナーとフリーキックは別集計。'
              'xGはシュート単位帰属（累積差分は使わない）。\n')
    md.append(f"対象 {len(match_stats)}試合、全クロス {len(all_rows)}本"
              f"（ノジマ・オープンプレー {len(nojima_open)}本、相手・オープンプレー {len(opp_open)}本、"
              f"コーナー {len(corners)}本、フリーキック {len(fks)}本"
              f"（ノジマ{len(nojima_fk)}本／相手{len(opp_fk)}本））。確認待ち {len(amb)}本。\n")
    fm_nojima = sum(m['teamstat_home'] if m['nojima'] == 'home' else m['teamstat_away'] for m in match_stats)
    fm_opp = sum(m['teamstat_away'] if m['nojima'] == 'home' else m['teamstat_home'] for m in match_stats)
    fm_total = fm_nojima + fm_opp
    n_matches = len(match_stats)
    md.append('\n## FMシリーズ定義との照合（2026-12-09）\n'
              'FMの公式マニュアルはクロス能力を「主に、ただし排他的でなく、ワイドな位置から得点位置へボールを入れる熟練度」と説明する。'
              '試合スタッツのクロス数については、コーナーやセットプレーの供給も含む広い数え方がコミュニティで確認されており、'
              'Opta式のオープンプレー中心の数え方とは一致しない。公式の統計定義そのものは確認できていないため、'
              'ここではゲーム内チームスタッツをFM定義の実数として照合する。\n\n'
              f"- FMゲーム内スタッツ合計：{fm_total}本（{n_matches}試合、両チーム合計{fm_total/n_matches:.1f}本/試合。"
              f"ノジマ{fm_nojima}本＝{fm_nojima/n_matches:.1f}本/試合、相手{fm_opp}本＝{fm_opp/n_matches:.1f}本/試合）。\n"
              f"- 台帳明細：{len(all_rows)}本（{len(all_rows)/n_matches:.1f}本/試合）。"
              f"FM実数の{len(all_rows)/fm_total:.1%}を明細化できており、台帳が数え過ぎているのではなく、"
              f"{fm_total-len(all_rows)}本（{(fm_total-len(all_rows))/fm_total:.1%}）を取りこぼしている。\n"
              f"- 内訳：オープンプレー{len(nojima_open)+len(opp_open)}本"
              f"（{(len(nojima_open)+len(opp_open))/n_matches:.1f}本/試合。ノジマ{len(nojima_open)}本＝{len(nojima_open)/n_matches:.1f}本/試合、"
              f"相手{len(opp_open)}本＝{len(opp_open)/n_matches:.1f}本/試合）、コーナー{len(corners)}本（{len(corners)/n_matches:.1f}本/試合）、"
              f"フリーキック供給{len(fks)}本（ノジマ{len(nojima_fk)}本／相手{len(opp_fk)}本）。"
              '「多い」と感じる主因は、FM定義がコーナー等のセットプレー供給を含むことと、ノジマのオープンプレー自体が多いことの両方。\n'
              f"- 差{fm_total-len(all_rows)}本はイベント種別12/13/15/16以外でFMがクロスに数えた分とみられる。"
              '明細化できない分は推測で補わず、FM実数と台帳明細を併記する。\n')
    md.append('\n## 対象試合と照合\n')
    md.append('| 日付 | 相手 | スコア(ノジマ) | 台帳本数 | ノジマ | 相手 | チームスタッツのクロス数(ホーム/アウェイ) |\n'
              '|---|---|---|---:|---:|---:|---|\n')
    for m in match_stats:
        md.append(f"| {m['date']} | {m['opponent']} | {m['score']} | {m['crosses_ledger']} | "
                  f"{m['nojima_crosses']} | {m['opp_crosses']} | {m['teamstat_home']}/{m['teamstat_away']} |\n")
    md.append('\nチームスタッツのクロス数との差（0〜4本）は、イベント種別12/13/15/16以外で数えられた分とみられ、台帳では推測で補わない。選手名は浦和戦の名簿と選手IDで同定できた分だけ記し、相手選手など同定できない分は空欄。\n')
    md.append('\n未取得の試合（推測で埋めない）：' + '、'.join(MISSING_MATCHES) + '\n')
    md.append('\n## ノジマ・オープンプレー：局面×エリア内人数×弾道\n')
    md.append(table_md(aggs['nojima_open_by_situation']))
    md.append('\n## ノジマ・オープンプレー：弾道別\n'); md.append(table_md(aggs['nojima_open_by_trajectory']))
    md.append('\n## ノジマ・オープンプレー：局面別\n'); md.append(table_md(aggs['nojima_open_by_phase']))
    md.append('\n## ノジマ・オープンプレー：エリア内味方人数別\n'); md.append(table_md(aggs['nojima_open_by_box_teammates']))
    md.append('\n## ノジマ・オープンプレー：エリア内人数差別（相手はGK含む）\n'); md.append(table_md(aggs['nojima_open_by_box_diff']))
    md.append('\n## ノジマ・オープンプレー：到達時点のエリア内人数差別（到達が測定できた行のみ）\n'); md.append(table_md(aggs['nojima_open_by_box_diff_end']))
    md.append('\n## ノジマ・オープンプレー：供給レーン別\n'); md.append(table_md(aggs['nojima_open_by_zone_lane']))
    md.append('\n## ノジマ・オープンプレー：選手別（名前が同定できた分）\n'); md.append(table_md(aggs['nojima_open_by_player']))
    md.append('\n## 相手・オープンプレー：弾道別（被クロス）\n'); md.append(table_md(aggs['opp_open_by_trajectory']))
    md.append('\n## コーナーキック（別集計）\n'); md.append(table_md(aggs['corners_by_team']))
    md.append('\n## フリーキック供給（別集計）\n'); md.append(table_md(aggs['fk_by_team']))
    md.append('\n### ノジマ・フリーキック：弾道別\n'); md.append(table_md(aggs['nojima_fk_by_trajectory']))
    md.append('\n### 相手・フリーキック：弾道別\n'); md.append(table_md(aggs['opp_fk_by_trajectory']))
    md.append('\n## 巻き方向：チーム×供給種別×巻き方向\n'); md.append(table_md(aggs['swing_by_team_supply']))
    md.append('\n## 巻き方向：供給選手別（名前が同定できた分のみ）\n'); md.append(table_md(aggs['swing_by_player']))
    md.append('\n## 巻き方向：分類不可の理由\n'); md.append(table_md(aggs['swing_unclassified_reasons']))
    md.append('\n## 巻き方向×結果（観察の提示。因果は主張しない）\n')
    md.append('| 巻き方向 | 本数 | エリア内到達 | 完了 | 帰属シュート | 得点 | 帰属xG合計 |\n'
              '|---|---:|---:|---:|---:|---:|---:|\n')
    for c in ('インスイング', 'アウトスイング', 'ストレート', '分類不可'):
        v = aggs['swing_results'][c]
        md.append(f"| {c} | {v['crosses']} | {v['arrived_in_box']} | {v['completed']} | "
                  f"{v['attributed_shots']} | {v['attributed_goals']} | {v['xg_sum']:.3f} |\n")
    md.append('\n## 到達点の扱い（種別別）\n'); md.append(table_md(aggs['end_status_by_type']))
    md.append('\n## 測定定義\n')
    md.append('- ゾーン：5レーン×3サード。中央 d≤9.16m、ハーフスペース 9.16<d≤20.16m、ワイド d>20.16m'
              '（d=中央線からの横距離、ペナルティエリア幅基準）。攻撃側基準で表記し、深さ（ゴールラインから）と幅（中央から）を数値併記。\n'
              '- 弾道：最高点は蹴った次フレームから着地まで（正本 fmlens_metrics の max_height。'
              '着地は landing_frame：completionTick が有効ならそのフレーム、蹴ったtick以下・欠落・8秒超なら実軌跡の最接近フレーム）。'
              '区分は ローボール0.6m未満／ミドルボール0.6〜1.8m／ハイボール1.8m超。'
              '距離：ショートパス15m未満／ミドルパス15〜30m／ロングパス30m超（供給点から到達点の直線距離）。\n'
              '- 局面：保持局面開始からの経過。奪回後15秒以内は攻撃トランジション15秒以内、それ以外は保持。\n'
              '- エリア内人数：蹴った時点と到達時点（着地フレーム）の両方のペナルティエリア内人数'
              '（相手はGK含む／除くを両方記録。到達時点は box_teammates_end 等の列）。'
              '到達が確認できない行（種別15の未実現・未確認、軌跡なし）は到達時点の人数を空欄にし、測定不可として数えない。'
              '相手密度：エリア内相手人数÷エリア面積×100（人/100m²）と、到達点5m/10m以内の相手人数、最寄り相手までの距離。\n'
              '- 供給種別：flags で分離する。コーナー（bit6）／フリーキック（bit4）／オープンプレー。'
              'オープンプレーの集計にフリーキック供給は含まない。\n'
              '- 帰属xG：シュート単位帰属（FORMAT.md 第9節1項。累積xGの差分は形を問わず使わない）。'
              '窓は保持局面全体で、起点はクロスのフレーム、終わりは保持が相手に移るまで（時間では打ち切らない。同第9節7項に基づき本台帳の主窓として固定）。'
              '同一局面内でクロスの後に起きた自チームのシュートのxGを、各シュートにつき直近の先行クロス1本にだけ帰属させる（重複なし）。'
              'クロスとシュートの因果ではなく、局面に紐づく実測の配分である。\n'
              '- 到達点：軌跡終点を使うが、意味は種別で切り替わる（同第9節17項）。種別12・13・16は実現した場所の近似。'
              '種別15は実ボールが終点の3m以内に来たかを確認し（照合窓は正本 trajectory_endpoint_window／geometry）、'
              '来ていない行は end_zone・end_in_box を「未実現」とし、到達点周辺の相手人数・距離も空欄にして到達として数えない。'
              '種別15の距離区分は未実現の行き先までの弦の長さであり、奪われた場所までの距離とは読まない。\n'
              '- 巻き方向：実ボールの軌跡（蹴ったフレームから着地フレームまで）が、蹴った地点（蹴ったフレームのボール位置）→'
              '着地点（着地フレームのボール位置）の弦から横へ膨らんだ最大量とその向きで分類する。'
              'ゴール中央（攻撃側基準で (0, ピッチ半長)）側への膨らみが最大0.50m以上ならインスイング、反対側ならアウトスイング、'
              '最大量が0.50m未満ならストレート。swing_dev_m はゴール中央側への膨らみを正とした符号付き最大ずれ（m）。'
              '着地点が確認できない行（種別15の未実現・未確認、軌跡なし）は分類不可とし、理由を swing_reason 列に記録する。'
              '軌跡のみの分類であり、蹴り足の左右（利き足）は判定しない。途中で相手などに当たって向きが変わった場合も、'
              '幾何の最大ずれとしてそのまま測る（純粋な「巻き」だけの分離はしない）。\n'
              '- 得点（巻き方向×結果の集計内のみ）：フレームのチーム得点（goals累積）の増分を、その直前の自チームシュート'
              '（16フレーム以内）へ帰属させ、さらに既存のクロス帰属でクロスへ配分した実測の配分であり、因果ではない。\n'
              '- 完了：受け手が記録されたクロス。結果であり、状況判定には使わない。\n'
              '- 確認待ち：弾道・レーン・サード境界付近、軌道なし、局面15秒境界付近、中央レーンから、到達点がピッチ外。'
              'cross-ledger-labels.csv に短いラベルを書くと保持され確認待ちから外れる。\n'
              '- 新試合の追加：.fmlens を files/data/2029-30/fmlens/ に置いて build_cross_ledger.py を再実行。'
              '相手名がファイル名から読めない場合は cross-ledger-matches.json に日付キーで足す。\n')
    (BASE / 'cross-ledger-summary.md').write_text(''.join(md), encoding='utf-8')
    print('total', len(all_rows), 'ambiguous', len(amb))

if __name__ == '__main__':
    main()

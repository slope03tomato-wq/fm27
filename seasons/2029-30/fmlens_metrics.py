#!/usr/bin/env python3
"""fm27 2D集計の物差しの正本（共有モジュール）。2026-12-11固定。

FORMAT.md 第9節「2D集計の物差し」の実装。以後の新規・再集計スクリプトは
ここから import し、定義関数をスクリプトへ複製しない。既存スクリプトは
履歴として残し、旧方式の数字を引用しない（監査は
metric-definition-audit-2026-12-11.md）。

確定済みの約束:
1. xGはシュート単位帰属のみ（assign_shot_xg）。累積xGの差分（局面終了後
   4秒・シュート後20フレーム・イベント起点の窓・1分区切り）をxGとして
   使わない。登録遅れは中央値1.75秒・最大16.25秒で、差分は取りこぼしと
   吸い込みの両方を起こし、下限でも上限でもない。
2. 種別24（クリア等）の completionTick を着地時刻に使わない（大半は
   蹴ったtickと同一）。着地は landing_frame（実軌跡の最接近フレーム）。
   回収・保持は着地基準の「蹴った後の最初のボールイベント」を主とし、
   保持表示は補助。弾道の高さは蹴った次フレームから着地まで。
3. セットプレー除外の既定は除外区間方式（setpiece_exclusion_intervals +
   apply_setpiece_split）。局面内のコーナー（flags 64）／FK（flags 16、
   直接シュート含む）で切り、セットプレーから次の保持交代までは
   こぼれ球の継続局面も含めて除外。スローイン・GK配球・キックオフは
   除外しない。「局面内イベントで切るだけ」の旧関数は継続局面が漏れる
   ため使わない。
4. エリア到達は弾道（シュートの飛行）を除いた到達を既定とする
   （最初のシュートより前のフレームでボールがエリア内、または最初の
   シュート自体がエリア内。box_arrival_excl_shot_flight）。
   ゴールライン外のボールを到達に数えるかどうかは未承認
   （2026-12-10議事録 確認事項10）で、現行定義は数える。変える場合は
   承認を得てから本モジュールとFORMAT.mdを同時に直す。
5. クロスは蹴ったレーン別に数える。「即クロス」は入口から5秒以内
   （2026-12-09採用）。ポケット＝ハーフスペースかつペナルティエリア内。
   レーン境界 |lx|<=9.16 中央／<=20.16 ハーフスペース／それ以外ワイド。
   弾道 ロー<0.6m／ミドル0.6〜1.8m／ハイ>1.8m。
   パス ショート<15m／ミドル15〜30m／ロング30m超（境界の含み方は
   集計ごとに明記。既存のGKロングは30m超）。

フレーム形式は2系統ある:
- B系: build_cross_ledger.parse（frames[i][team]["xg"], period,
  displayTick, possession, ballZ。ボール座標は呼び出し側が "_ball" に
  ノジマ基準で入れる）
- LP系: long-possession-analysis.prepare_frames（hxg/axg, per, dt, poss）
assign_shot_xg は xg_of_frame で両対応する。着地・高さはB系前提、
セットプレー除外はLP系前提（引数でキー名を替えられる）。
"""
import math

SHOT_TYPES = (1, 2, 3, 4, 5)
PASS_TYPES = (7, 8, 10, 11)
CROSS_TYPES = (12, 13, 15, 16)
CLEAR_TYPE = 24
BALL_TYPES = SHOT_TYPES + PASS_TYPES + CROSS_TYPES + (CLEAR_TYPE,)
FK_BIT, CORNER_BIT, THROW_BIT = 16, 64, 8
BELEZA_DATES = {"2029-09-16", "2029-10-20"}

# ------------------------------------------------------------ スロット番号
# FORMAT.md 第9節13（2026-12-11承認）。イベントの playerSlot/receiverSlot
# はチーム内番号（GKは両チームとも0、受け手なし255）、フレームの選手
# スロットと holderSlot は通し番号（ホーム0〜17・アウェイ18〜35）。
# `0 if home else 18` の定型をイベント側へ複製しない（T-12のGK起点が
# ホーム6試合80局面だけになっていた実例あり。訂正後は9試合128局面）。
event_gk_slot = 0
EVENT_NO_RECEIVER = 255
FRAME_AWAY_SLOT_OFFSET = 18


def frame_gk_slot(team):
    """フレーム通し番号でのGKスロット（home=0 / away=18）。"""
    if team not in ("home", "away"):
        raise ValueError(f"team must be 'home' or 'away': {team!r}")
    return 0 if team == "home" else FRAME_AWAY_SLOT_OFFSET


def event_to_frame_slot(slot, team):
    """イベントのチーム内番号をフレーム通し番号へ変換する。

    アウェイだけ+18する。受け手なし（255）は変換せずそのまま返す。
    逆向き（フレーム番号をイベント条件へ当てること）には使わない。
    """
    if team not in ("home", "away"):
        raise ValueError(f"team must be 'home' or 'away': {team!r}")
    if slot == EVENT_NO_RECEIVER:
        return slot
    return slot + FRAME_AWAY_SLOT_OFFSET if team == "away" else slot


def lane_of(lx):
    a = abs(lx)
    return "中央" if a <= 9.16 else "ハーフスペース" if a <= 20.16 else "ワイド"


def side_of(lx):
    return "左" if lx > 9.16 else "右" if lx < -9.16 else "中央"


def third_of(ay, halfL):
    return ("ファイナルサード" if ay > halfL / 3
            else "自陣サード" if ay < -halfL / 3 else "ミドルサード")


def height_class(h):
    return "ローボール" if h < 0.6 else "ミドルボール" if h <= 1.8 else "ハイボール"


def in_box(lx, ay, halfL):
    """攻撃側基準のペナルティエリア（ゴールライン外も含む現行定義）。"""
    return ay >= halfL - 16.5 and abs(lx) <= 20.16


def is_pocket(lx, ay, halfL):
    return in_box(lx, ay, halfL) and abs(lx) > 9.16


# ------------------------------------------------------------ xGシュート単位帰属
def assign_shot_xg(frames, rows, team, xg_of_frame=None,
                   idx_key="frame_idx", type_key="type", out_key="_xg"):
    """累積xGの段差をシュートへ時刻順1対1で帰属させる。診断を返す。

    正本の出所: t07-open-play-recount-2026-12-10.py assign_shot_xg
    （B系/LP系の両形式へ一般化。手順は同一）。
    B系: xg_of_frame=lambda f, t: f[t]["xg"]（既定）
    LP系: xg_of_frame=lambda f, t: f["hxg" if t == "home" else "axg"],
          idx_key="_i", type_key="eventType"
    本数が合わない場合の貪欲対応も正本どおりだが、その場合は診断の
    shots != xg_steps を必ずレポートに明記すること。
    """
    if xg_of_frame is None:
        xg_of_frame = lambda f, t: f[t]["xg"]  # noqa: E731
    steps = [(i, xg_of_frame(frames[i], team) - xg_of_frame(frames[i - 1], team))
             for i in range(1, len(frames))
             if abs(xg_of_frame(frames[i], team)
                    - xg_of_frame(frames[i - 1], team)) > 1e-9]
    shots = sorted((r for r in rows
                    if r["team"] == team and r[type_key] in SHOT_TYPES),
                   key=lambda r: r[idx_key])
    diag = dict(shots=len(shots), xg_steps=len(steps), matched=0,
                delay_frames=[], step_before_shot=0, unmatched_steps=0)
    for r in shots:
        r[out_key] = 0.0
    if len(steps) == len(shots):
        pairs = list(zip(shots, steps))
    else:
        pairs, used = [], set()
        for i, v in steps:
            cand = [r for r in shots if r[idx_key] <= i and id(r) not in used]
            if cand:
                used.add(id(cand[-1])); pairs.append((cand[-1], (i, v)))
            else:
                diag["unmatched_steps"] += 1
    for r, (i, v) in pairs:
        r[out_key] = round(v, 4)
        diag["matched"] += 1
        diag["delay_frames"].append(i - r[idx_key])
        if i < r[idx_key]:
            diag["step_before_shot"] += 1
    return diag


def shots_xg(rows, out_key="_xg"):
    """シュート行の集合のxG合計（assign_shot_xg 済み前提）。"""
    return round(sum(r.get(out_key) or 0.0 for r in rows), 4)


# ------------------------------------------------------------ 着地（B系）
def estimate_landing(frames, r):
    """ボール実位置が軌跡終点へ最初に最接近したフレーム（8秒以内）。

    出所: nightly-gates-t04-t09-2026-12-10.py（照合4,332件で82.1%が
    completionTick の±1秒以内）。r は frame_idx/elx/eay、frames は
    "_ball"（ノジマ基準ボール座標）を持つこと。
    """
    i = r["frame_idx"]; sf = frames[i]
    idx, k = [], i
    while (k < len(frames) and frames[k]["period"] == sf["period"]
           and frames[k]["displayTick"] - sf["displayTick"] <= 32):
        idx.append(k); k += 1
    ds = [math.hypot(frames[k]["_ball"][0] - r["elx"],
                     frames[k]["_ball"][1] - r["eay"]) for k in idx]
    for j in range(1, len(idx) - 1):
        if ds[j] <= ds[j - 1] and ds[j + 1] > ds[j] + 0.5:
            return idx[j], round(ds[j], 2), "軌跡終点への最初の最接近"
    j = min(range(len(idx)), key=lambda j: ds[j])
    return idx[j], round(ds[j], 2), "8秒内の最接近（極小なし）"


def landing_frame(frames, r, by_tick):
    """種別24と、完了時刻が欠ける／8秒超のイベントは実軌跡で着地を取る。

    種別24以外でも completionTick が蹴ったtick以下・欠落・8秒超なら
    着地に使わない（2026-12-11監査で種別別の実測を出す）。
    """
    if (r["type"] != CLEAR_TYPE and r["comp"] in by_tick
            and 0 < r["comp"] - r["tick"] <= 32):
        j = by_tick[r["comp"]]
        d = math.hypot(frames[j]["_ball"][0] - r["elx"],
                       frames[j]["_ball"][1] - r["eay"])
        return j, round(d, 2), "completionTick"
    return estimate_landing(frames, r)


def max_height(frames, r, land_i):
    """弾道の最高点。蹴ったフレームの高さは直前のプレーの残りでありうる
    ので次フレームから着地まで。land_i は landing_frame の結果を渡す
    （completionTick を直接渡さない）。"""
    i = r["frame_idx"]
    j = max(i, min(land_i, len(frames) - 1))
    return max(frames[k]["ballZ"] / 100 for k in range(min(i + 1, j), j + 1))


def first_ball_event(rows, after_tick, period, from_disp, within_sec=30):
    """蹴った後の最初のボールイベント（回収・保持の主物差し）。

    ピッチ外の後の再開も含むため、ピッチ内着地に絞った数字を併記する。
    rows は tick 順前提。
    """
    for r in rows:
        if (r["tick"] > after_tick and r["period"] == period
                and r["type"] in BALL_TYPES
                and r["disp"] - from_disp <= within_sec * 4):
            return r
    return None


# ------------------------------------------------------------ セットプレー除外（LP系）
def setpiece_exclusion_intervals(frames, team, team_events,
                                 per_key="per", poss_key="poss", idx_key="_i"):
    """各セットプレーの除外区間 [イベント, 次の保持交代の直前]。

    出所: t07-open-play-recount-2026-12-10.py（正本手順のまま）。
    保持交代 = 相手の possession が1フレームでも現れること。
    """
    opp = "away" if team == "home" else "home"
    out = []
    for e in team_events:
        if not (e["flags"] & (CORNER_BIT | FK_BIT)):
            continue
        i = e[idx_key]
        hi = i
        while (hi + 1 < len(frames) and frames[hi + 1][per_key] == frames[i][per_key]
               and frames[hi + 1][poss_key] != opp):
            hi += 1
        out.append((i, hi, "コーナー" if (e["flags"] & CORNER_BIT) else "FK", e))
    return out


def apply_setpiece_split(a, b, intervals):
    """保持局面 [a,b] に除外区間を適用する（出所は上と同じ）。"""
    for lo, hi, kind, e in intervals:
        if lo <= a <= hi:
            return dict(open_b=a - 1, setpiece=e, kind=kind,
                        cut_type=("局面の最初からセットプレー" if lo == a else
                                  "セットプレー後の継続局面（保持交代なし）"),
                        interval=[lo, hi])
        if a < lo <= b:
            return dict(open_b=lo - 1, setpiece=e, kind=kind,
                        cut_type="局面内のセットプレーで切断", interval=[lo, hi])
    return dict(open_b=b, setpiece=None, kind=None, cut_type=None, interval=None)


# ------------------------------------------------------------ 弾道を除いた到達
def box_arrival_excl_shot_flight(coords, first_shot_rel, first_shot_xy, halfL):
    """弾道を除いたエリア／ポケット到達。

    coords: セグメントのボール座標列（攻撃側基準）、first_shot_rel:
    最初のシュートの相対フレーム番号（なければ None）、first_shot_xy:
    そのシュート地点。定義は t07-open-play-recount の box_excl_flight と
    同一（シュートの飛行だけを除く。パス・クロス・クリアの飛行中の
    ボールは到達に数える現行定義であることに注意）。
    """
    end = first_shot_rel if first_shot_rel is not None else len(coords)
    fs_box = fs_pocket = False
    if first_shot_xy is not None:
        fs_box = in_box(first_shot_xy[0], first_shot_xy[1], halfL)
        fs_pocket = fs_box and abs(first_shot_xy[0]) > 9.16
    return dict(
        box_excl_flight=any(in_box(x, y, halfL) for x, y in coords[:end]) or fs_box,
        pocket_excl_flight=any(is_pocket(x, y, halfL)
                               for x, y in coords[:end]) or fs_pocket,
        first_shot_in_box=fs_box if first_shot_xy is not None else None)


# ------------------------------------------------------------ ゴール角度
# FORMAT.md 第9節14項（2026-12-11ユーザー承認A4）。
POST_M = 3.66  # ポストの中央線からの距離（m）


def goal_angle_deg(lx, depth):
    """ゴール角度（度、0〜180）。FORMAT.md 第9節14項。

    lx: 中央線からの符号つき横位置（m）、depth: ゴールラインからの
    距離（m、手前が正）。位置から両ポスト（ゴールライン上、中央線から
    ±3.66m）への2ベクトル (3.66-lx, -depth) と (-3.66-lx, -depth) の
    なす角度を内積から取る（atan2の差はゴールラインの外・中央付近で
    破綻するため使わない）。大きいほど打つ角度がある。ポスト上は
    180.0、ゴールライン上の両ポスト間は180.0、ポストの外側の
    ゴールライン上は0.0。
    """
    ax, ay = POST_M - lx, -depth
    bx, by = -POST_M - lx, -depth
    na = math.hypot(ax, ay)
    nb = math.hypot(bx, by)
    if na == 0.0 or nb == 0.0:
        return 180.0  # ポスト上
    c = (ax * bx + ay * by) / (na * nb)
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))

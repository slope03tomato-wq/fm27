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

6. 第9節15〜17項も本モジュールが正（2026-12-11承認束7で測定スクリプトから
   移行し、fmlens_metrics_migration_check-2026-12-11.py で既存結果との
   不一致0件を照合）: 起点側分母は主＝弦の直線がエリアに当たる供給・
   対照＝起点のみ・結末4区分（手前で味方に通った分を失敗に数えない。
   ray_box / chord_direction / origin_candidates / outcome4 /
   origin_denominators 等）、GK配球の距離帯には前進成分と宛先レーンを
   必ず併記（gk_distribution_metrics / gk_band_table）、軌跡終点は種別で
   意味が切り替わり蹴る前の説明変数に入れない（traj_end_meaning /
   trajectory_endpoint_window / trajectory_endpoint_geometry）。
   座標と左右（第9節18）の共通変換は assets/pitch.py・pitch.js。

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


# ------------------------------------------------------------ 起点側分母
# FORMAT.md 第9節15項（2026-12-11ユーザー承認。2026-12-11承認束7で移行）。
# 出所: t20-origin-denominator-2026-12-11.py（定義の全文は
# t20-origin-denominator-definition-2026-12-11.md）。手順・境界・丸めは
# 原典と同一で、fmlens_metrics_migration_check-2026-12-11.py が原典
# スクリプトの該当箇所を本モジュールの関数へ差し替えて再実行し、既存結果
# （主743本／対照2,320本等）と不一致0件を照合済み。
#
# 主分母＝軌跡の弦の直線がエリアに当たる供給（狙いの代理であり「エリアを
# 狙った供給」ではない。対照分母＝起点のみを必ず併記し、代理で絞った数字
# だけを単独で引用しない）。軌跡終点の位置そのものは分母の判定に使わず
# 方向だけを借りる（第9節17）。単位は局面ではなく供給1本。固定値は
# 深さ40m・候補の幅6m・直線上の守備者3mで、結果を見てから動かさない
# （別の値は感度と明記した場合だけ）。土台の抽出（オープンプレー局面、
# 進入／最初のシュートより前の自チームのパス・クロス、スローイン除外、
# 蹴った場所がエリア外）は試合データの形に依るため測定スクリプト側に残し、
# 判定の物差しはここに置く。
ORIGIN_DEPTH_MAX = 40.0     # 蹴った場所のゴールラインからの深さ上限（m）
ORIGIN_CAND_W = 6.0         # 狙った受け手候補の幅（直線からm以内）
ORIGIN_DEF_W = 3.0          # 直線上の守備者（直線からm以内、GKを除く）
OUTCOME4 = ("エリア到達・受け手あり", "エリア到達・受け手なし",
            "手前で味方に通った", "手前未完了")


def pre_entry_stop(k_box, first_shot, open_b):
    """起点側分母の土台の打ち切りフレーム（このフレームより前に蹴られた分）。

    ボールが最初にエリア内に入ったフレーム（最初のシュートより前）または
    最初のシュートのフレームの早いほう。どちらも無ければ局面の終わりの次。
    進入後の折り返し・二次供給は入れないための境である。
    """
    stops = [x for x in (k_box, first_shot) if x is not None]
    return min(stops) if stops else open_b + 1


def ray_box(ox, oy, dx, dy, halfL):
    """原点(ox,oy)から単位方向(dx,dy)の直線とエリア矩形の交わり。

    矩形はゴールラインから16.5m以内・中央線から20.16m以内（攻撃側基準）。
    (t_in, t_out)（入口・出口までの距離m）か None。
    """
    t0, t1 = 0.0, 1e9
    for o, d, lo, hi in ((ox, dx, -20.16, 20.16), (oy, dy, halfL - 16.5, halfL)):
        if abs(d) < 1e-12:
            if o < lo or o > hi:
                return None
            continue
        ta, tb = (lo - o) / d, (hi - o) / d
        if ta > tb:
            ta, tb = tb, ta
        t0, t1 = max(t0, ta), min(t1, tb)
        if t0 > t1:
            return None
    return (t0, t1) if t1 > 0 else None


def chord_direction(ox, oy, tx, ty, min_chord=0.5):
    """イベント軌跡の弦の単位方向。弦が min_chord 未満なら向き不明で None。

    主分母の向きはこれで取る（フレームのボール移動で取る版は、イベントの
    フレームが蹴る瞬間より1〜2フレーム前にあることとクロスの曲がりで
    被覆が故障したため主定義に使わない）。終点の位置は判定に使わない。
    """
    d = math.hypot(tx - ox, ty - oy)
    if d < min_chord:
        return None
    return ((tx - ox) / d, (ty - oy) / d)


def ray_projection(ox, oy, dx, dy, px, py):
    """点(px,py)の直線への射影 (t, perp)。t＝出し手から垂線の足までの距離、
    perp＝直線からの距離（どちらもm、丸めなし）。

    原典は t_m/perp_m を小数2桁へ丸めてから候補・守備者の判定に使う。
    再現が要る集計では round(..., 2) してから下の判定へ渡すこと。
    """
    vx, vy = px - ox, py - oy
    return vx * dx + vy * dy, abs(vx * dy - vy * dx)


def origin_candidates(mates_ray, t_out, width=ORIGIN_CAND_W):
    """狙った受け手候補（直線から width 以内、垂線の足が出し手から3m以上先で
    直線がエリアを出る点の5m先まで）。直線に近い順で、先頭が狙った受け手代理。

    mates_ray は t_m/perp_m を持つ辞書の列（GKと出し手本人は除いて渡す）。
    代理の一致率は分母つきで必ず併記する。
    """
    cand = [s for s in mates_ray
            if 3 <= s["t_m"] <= t_out + 5 and s["perp_m"] <= width]
    cand.sort(key=lambda s: (s["perp_m"], s["t_m"]))
    return cand


def defenders_toward_box(defs_ray, t_in):
    """垂線の足が出し手から2m以上先でエリア入口の予定点までの守備者。

    直線上の守備者はこのうち perp_m <= ORIGIN_DEF_W（3m）で数える
    （GKは除いて渡す）。最接近距離もこの列から取る。
    """
    return [s for s in defs_ray if 2 <= s["t_m"] <= t_in]


def supply_flight_end(i, comp_k, comp_tick, tick, n_frames, period_at):
    """結末4区分の飛行の終わりフレームと、完了フレーム異常だったかどうか。

    飛行は蹴ったフレームから完了フレーム（completionTick が蹴った後8秒
    以内で正常な場合。それ以外は同じピリオドで8秒＝32フレームまで）までとし、
    局面の終わりで切らない。異常の本数は診断に残すこと。
    period_at はフレーム番号→ピリオド。
    """
    if comp_k is None or not (0 < comp_tick - tick <= 32):
        k = i
        while (k + 1 < n_frames and k + 1 <= i + 32
               and period_at(k + 1) == period_at(i)):
            k += 1
        return k, True
    return comp_k, False


def outcome4(reached_box, has_receiver):
    """結末4区分（互いに排他）。

    「手前で味方に通った」は失敗ではない。遮断と混ぜて「通らなかった」と
    数えないことが本定義の要点である。「手前未完了」も遮断と断定しない
    （蹴り損ね・逸れ・ファウル等が混ざる）。結末で絞った割合を「試みの
    遮断率」として引用しない。
    """
    return (OUTCOME4[0] if reached_box and has_receiver else
            OUTCOME4[1] if reached_box else
            OUTCOME4[2] if has_receiver else OUTCOME4[3])


def origin_denominators(supplies, depth_max=ORIGIN_DEPTH_MAX):
    """土台の供給列 → エリア外／対照（起点のみ）／主（弦の直線が当たる）。

    各行は kick_in_box・kick_depth_m・ray_hits_box を持つこと。主だけを
    単独で引用せず対照を必ず併記する。
    """
    outside = [r for r in supplies if not r["kick_in_box"]]
    control = [r for r in outside if r["kick_depth_m"] <= depth_max]
    main = [r for r in control if r["ray_hits_box"]]
    return dict(outside=outside, control=control, main=main)


# ------------------------------------------------------------ GK配球の距離帯
# FORMAT.md 第9節16項（2026-12-11ユーザー承認。同承認束7で移行）。
# 出所: t12-30-40m-audit-2026-12-11.py。距離帯ごとの本数・完了・回収・
# 到達等は、帯ごとの前進成分の中央値（または分布）と宛先レーンの内訳なしに
# 出さず、距離帯だけの数字を単独で引用しない（「40mまでは100%で50mで
# 崩れる」は距離の崖ではなく宛先が切り替わる境目だった）。弦の長さは
# 第9節17の混ざり（種別8・13は接触地点まで、10・15は未実現の行き先まで）を
# 含むため、帯の読みは前進成分・宛先レーン・次のボールイベントで支える。
GK_BANDS = ("30m未満", "30〜40m", "40〜50m", "50m以上")


def gk_distance_band(d):
    """T-12の距離帯。等号は上の帯に入る（30.0mは「30〜40m」）。

    共通サッカー言語のロングパス（30m超、第9節6）とは等号の含み方が
    違うため、集計ごとに明記すること。
    """
    return "30m未満" if d < 30 else "30〜40m" if d < 40 else "40〜50m" if d < 50 else "50m以上"


def gk_distribution_metrics(start, end, halfL):
    """配球1本の距離・前進成分・横成分・宛先レーン・宛先サード。

    start/end は攻撃方向基準の (lx, ay)（軌跡の始点・終点）。距離は弦の
    長さ、前進成分 fwd は終点の縦位置−始点の縦位置（符号つき。後ろへの
    配球は負）、横成分 lat は |終点の横位置−始点の横位置|、宛先レーンは
    終点のレーン（第9節6の境界）。帯は丸める前の距離で決め、値は小数2桁
    （原典と同一）。
    """
    (slx, say), (elx, eay) = start, end
    dist = math.hypot(elx - slx, eay - say)
    return dict(dist=round(dist, 2), band=gk_distance_band(dist),
                fwd=round(eay - say, 2), lat=round(abs(elx - slx), 2),
                end_lane=lane_of(elx), end_third=third_of(eay, halfL))


def gk_band_table(rows, bands=GK_BANDS):
    """距離帯別表の必須併記分（本数・完了・前進成分と横成分の中央値・
    宛先レーンと宛先サードの内訳）。

    rows は gk_distribution_metrics の値と receiver_recorded を持つ行
    （dist が None の行は除く）。距離帯だけの表を作らないための最小形で、
    回収・到達等はこの表に足して出す。
    """
    import collections
    import statistics

    def med(xs):
        xs = [x for x in xs if x is not None]
        return round(statistics.median(xs), 2) if xs else None

    out = {}
    for b in bands:
        xs = [r for r in rows if r.get("dist") is not None and r["band"] == b]
        out[b] = dict(
            n=len(xs),
            completed=sum(bool(r.get("receiver_recorded")) for r in xs),
            dist_med=med([r["dist"] for r in xs]),
            fwd_med=med([r["fwd"] for r in xs]),
            lat_med=med([r["lat"] for r in xs]),
            end_lane=dict(collections.Counter(r["end_lane"] for r in xs)),
            end_third=dict(collections.Counter(r["end_third"] for r in xs)))
    return out


# ------------------------------------------------------------ 軌跡終点
# FORMAT.md 第9節17項（2026-12-11精査。同承認束7で移行）。
# 出所: trajectory-endpoint-audit-2026-12-11.py（9試合11,535件）。
# 軌跡終点 traj[-1] は一律に実現値ではなく、結果（イベント種別）で意味が
# 切り替わる。蹴る前の説明変数に入れず、終点の座標を着地点や狙いの
# 観測値として読まない。実際のボールの場所が要る集計ではフレームの
# ボール座標を使う（特に種別24・10・15）。扱いの全文は第9節17 (a)〜(d)。
TRAJ_END_REALIZED_TYPES = (1, 2, 3, 4, 5, 7, 8, 11, 12, 13, 16)
TRAJ_END_MIXED_TYPES = (10, 15, 24)


def traj_end_meaning(event_type):
    """軌跡終点の意味の種別別分類（第9節17の実測）。

    通ったパス7・クロス12、接触で終わったと見られる8・13、ピッチ外へ
    出た11・16、シュート1〜5では実現した場所の近似。パス10・クロス15・
    クリア等24では未実現の行き先または事後の投影が混ざる（ボールが終点の
    3m以内に一度も来ていない分が 146/485・101/256・145/393本）。
    精査していない種別は「未精査」で、実現値として扱わない。
    """
    if event_type in TRAJ_END_REALIZED_TYPES:
        return "実現した場所の近似"
    if event_type in TRAJ_END_MIXED_TYPES:
        return "未実現の行き先または事後の投影が混ざる"
    return "未精査"


def seg_dist(p, a, b):
    """点pと線分abの距離・最接近点・線分上の進捗（0〜1）。原典と同一。"""
    vx, vy = b[0] - a[0], b[1] - a[1]
    L2 = vx * vx + vy * vy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0]-a[0])*vx + (p[1]-a[1])*vy) / L2))
    c = (a[0] + t*vx, a[1] + t*vy)
    return math.hypot(p[0]-c[0], p[1]-c[1]), c, t


def trajectory_endpoint_window(i, comp_k, comp_tick, tick, n_frames,
                               period_at, dt_at):
    """実ボール位置と軌跡終点を照合する窓 (j, j_comp, comp_ok)。原典と同一。

    蹴ったフレーム i から完了フレーム+4フレーム（completionTick が蹴った後
    8秒以内で正常な場合。それ以外は同じピリオドで8秒まで）。+4はフレームの
    ボール位置がイベント時刻より1〜2フレーム遅れて動き始めることの補正で、
    完了tickちょうど（j_comp）の値も診断として併記する。
    period_at/dt_at はフレーム番号→ピリオド／displayTick。
    """
    per = period_at(i)
    comp_ok = (comp_k is not None and 0 < comp_tick - tick <= 32
               and period_at(comp_k) == per)
    j = comp_k if comp_ok else i
    if not comp_ok:
        while (j + 1 < n_frames and period_at(j + 1) == per
               and dt_at(j + 1) - dt_at(i) <= 32):
            j += 1
    j_comp = j
    if comp_ok:  # ボール表示の1〜2フレーム遅れの補正
        while j < min(j_comp + 4, n_frames - 1) and period_at(j + 1) == per:
            j += 1
    return j, j_comp, comp_ok


def trajectory_endpoint_geometry(ball, ball_at_completion, start, end):
    """実ボール軌跡（フレーム間は線分で補間）と軌跡終点の幾何。原典と同一。

    ball は照合窓のボール座標列（2点以上）、ball_at_completion は完了
    tickちょうどまでの列。戻りは丸めなしの dict: chord_m（弦の長さ）、
    min_ball_dist_m（終点への最接近）、closest（その点）、k_min（最接近した
    線分の番号）、min_dist_at_completion_m、progress（最接近点の弦上の進捗。
    0=始点, 1=終点）、lateral_m（弦からの横ずれ）。弦0では進捗・横ずれ None。
    """
    cands = [(seg_dist(end, ball[k], ball[k+1]), k) for k in range(len(ball)-1)]
    (min_d, closest, _t), k_min = min(cands, key=lambda x: x[0][0])
    min_d_comp = min(seg_dist(end, ball_at_completion[k], ball_at_completion[k+1])[0]
                     for k in range(len(ball_at_completion)-1))
    vx, vy = end[0]-start[0], end[1]-start[1]
    L = math.hypot(vx, vy)
    prog = ((closest[0]-start[0])*vx + (closest[1]-start[1])*vy) / (L*L) if L else None
    lat = abs((closest[0]-start[0])*vy - (closest[1]-start[1])*vx) / L if L else None
    return dict(chord_m=L, min_ball_dist_m=min_d, closest=closest, k_min=k_min,
                min_dist_at_completion_m=min_d_comp, progress=prog, lateral_m=lat)

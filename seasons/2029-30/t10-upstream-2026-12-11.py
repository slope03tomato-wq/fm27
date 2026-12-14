#!/usr/bin/env python3
"""T-10（旧U-10）測定バックログ5: 上流条件（2026-12-11夜 Q-007、ノエル）

問い: Tomoe右ワイド受領の結果（戻し・クロス・内側進入・喪失等）の差は、
受けた後でなく受ける前（蹴る前・パス自体・受領瞬間の配置）でどれだけ
決まっているか。決定C維持（記録と検証のみ、設定変更の試行・採用なし）。
判定・支持度は本束では提案までで、未解決シート・個別レポートは触らない。

=== 結果を見る前に固定した定義・分母・層の切り方（2026-12-11 22時台） ===
物差し: FORMAT.md第9節＋fmlens_metrics.py。座標は第9節18項
（lx+=そのチームの左、ay+=攻撃方向、相手基準へは180度回転。右ワイドは
自チーム基準 lx<-20.16m）。スロットは第9節13項（同定は選手ID、GK定数は
モジュール）。セットプレーは第9節4の除外区間方式。クロスは蹴った
レーン別（第9節6）。身体の向きは angle の機械集計で攻撃方向基準
45度／135度の既存3区分（第9節9の進入用境界とは別物で流用しない）。
5レーン（境界9.16／20.16m）×サード3、90分制、xGは指標に入れない。

母数（切り方を変えない、第9節7）:
  再現母数 = daytime-t10-t11-2026-12-11.py と同一。9試合、ノジマの完了
  パス（種別7、スローイン flags8 なし）で受け手Tomoe・到達 lx<-20.16m
  ＝331回の再現を先に確認する。
  主分母 = そのうちセットプレー除外区間（コーナー／FKから次の保持交代
  まで）に入る受領を除いた分（既知の感度値316回）。331回版は感度として
  主対照だけ併記する。
  相手対照（鏡像）= 相手チームの同じ切り方（完了パス種別7・スローイン
  なし・相手基準 lx<-20.16m・セットプレー除外）。選手名が無いため
  ポジション群は平均位置の代理（夜スキャンQ-012と同一定義: 試合内の
  平均縦位置 自チーム基準、GKスロット／-10m未満=守備／-10〜8m=中盤／
  8m超=前線。公称配置ではない）。主対照は前線群、中盤群と全体は併記。
  相手は9試合合算でリーグ平均ではない。

結果（個別レポート U-10.md の確定した物差しをそのまま）:
  次行動 = 受領（完了tickのフレーム）後15秒窓（保持が相手へ移った時点で
  打ち切り）内の受け手の最初のパス試行（7/8/10/11）／クロス
  （12/13/15/16）／シュート（1〜5）。方向はパス前進量 +2m超=前向き、
  -2m未満=後ろ向き、それ以外=横向き。戻し試行=後ろ向き／横向きパス、
  戻し完了=そのうち完了パス。次行動なしは喪失／保持継続の分岐で読む。
  5m以上前へ運んだ = 受領から次行動（無ければ窓終了）までの受け手の
  最大前進5m以上（次行動なしの回はボールを持っていない移動を含みうる
  既知の留保つき）。15秒内喪失／シュートは窓の集中場所の指標で因果で
  ない（第9節7）。
  追加の結果2つ（事前固定）:
  - クロスの蹴ったレーン: 次行動がクロスの回で、蹴った位置の5レーン。
  - 内側進入: 受領から次行動（無ければ喪失／窓終了）までに、受け手の
    lx が -20.16m以上（右ワイドの外へ内側へ出た）になった回。運びと
    同じ留保（次行動なしの移動）つき。

上流条件の軸（2層。層の境界はここで固定し、結果を見て動かさない）:
  A層 蹴る前・パス自体:
  - 出し手（名前。相手はポジション群）と出し手のゾーン
    （サード3×レーン5。表はサード別とレーン別に分ける）
  - パスの距離: ショート15m未満／ミドル15m以上30m未満／ロング30m以上
  - パスの縦方向: 前進量 +2m超=前へ進む／-2m未満=後ろへ戻る／他=横
  - パスの横方向: 内側から外へ（到達lx−起点lx < -5m）／同じ幅の付近
    （-5〜+5m）／外から内へ寄る（+5m超。右ワイド受領では稀なはず）
  - パスの速さ: 距離÷飛行時間（完了tick−蹴ったtick）。10m/s未満／
    10以上15未満／15m/s以上。飛行時間0の回は欠測として件数を出す
  - 弾道: ロー<0.6m／ミドル0.6〜1.8m／ハイ>1.8m（蹴った次フレーム〜
    完了フレームのボール高さ最大）
  - 受け手の飛行中の前進: 蹴った瞬間→受領瞬間の ay 変化
    （+2m超=前へ動きながら／-2〜+2m／-2m未満=下がりながら）
  - 蹴った瞬間の受け手の向き3区分（受領瞬間の向きと分ける）
  - 局面の始まり方: 保持局面（保持表示が自チームで続く区間）の開始から
    受領までの時間（10秒未満／10以上30秒未満／30秒以上）、開始時の
    ボールのサード、直前の保持（相手=奪取後／なし等=再開・記録開始）。
    保持表示は再開の待ち時間を含みうる（第9節12の留保。セットプレー
    除外後もスローイン・GK配球起点は残る）
  B層 受領瞬間の配置（受ける前に決まっているが、意図が入りうる層）:
  - 受領のサード（ファイナル／ミドル／自陣）
  - 受領瞬間の向き3区分（既存の主材料。意図と文脈が入る留保つき）
  - 最寄り相手までの距離（5m未満／5m以上。対面SBそのものではなく
    最寄り守備者の代理であることを明記）と、前方（受け手よりayが
    大きい）の最寄り相手までの距離（連続量の中央値）
  - 周辺の人数: 半径10m以内の相手人数（0〜1人／2人以上）と味方人数。
    仮説F（2対1）の代理で、コース上の位置までは見ない
  - 支援の近さ: 後方（ayが受け手以下）の最寄り味方までの距離
    （10m未満／10m以上。仮説Cの代理。ノジマ分は Shimabukuro 本人までの
    距離も連続量で併記）、内側（lxが受け手より大きい）の最寄り味方
    までの距離（中央値）

「どれだけ決まっているか」の物差し（事前固定）:
  (1) 各軸の層別率の幅（戻し試行・5m以上運び・15秒内喪失。分母つき）。
      分母30回未満の層は表には出すが判定に使わない。
  (2) 上流だけの予測力: ロジスティック回帰（リッジ λ=1.0、連続量は
      標準化）で、A層のみ／A+B層（向きなし）／A+B層＋受領時の向き の
      3段を、結果2つ（戻し試行、5m以上運び）について比べる。指標は
      試合を1つ外す交差検証の AUC（0.5=当てずっぽう）と Brier。
      特徴量は事前固定: A層=受領ay（高さ。パス到達点として蹴る時点で
      ほぼ決まる）・パス距離・パス前進量・パス速さ・飛行中の受け手前進・
      局面開始からの時間（log1p）・出し手lx、B層追加=最寄り相手距離・
      10m以内相手人数・後方味方距離（30mで打ち切り）、向き=受領時
      向き角度。欠測は中央値で埋め件数を出す。AUCは「上流の情報で
      結果がどれだけ読めるか」であって因果の配分ではない。介入
      （向きを変えれば選択が変わるか）は測っていない。
  (3) 後ろ向き受領そのものが上流で読めるか: 同じA層特徴量で
      「後ろ向き受領か」を予測する（仮説Dの次の一手の直接の答え）。
  相手対照は (1) の主軸と全体率のみ（回帰は標本が混ざるため回さない）。
  ベレーザ2試合除外は主対照の感度として併記する。

隣の材料（混ぜない）: 今夜Q-012の発見標本（Shimabukuroミドルサード
受領181回・10秒以内到達79.0%）は母数が重ならない発見標本であり、
T-10の判定には使わない。出し手がShimabukuroの回はT-10自身の明細の
層としてだけ読む。

出力: t10-upstream-2026-12-11.json（行明細＋全表）＋図1点（.png）。
"""
import collections, importlib.util, json, math, pathlib, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE)); sys.path.insert(0, str(BASE / "assets"))
sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
import build_cross_ledger as B  # noqa: E402
import fmlens_metrics as M  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "daytime_t10", BASE / "daytime-t10-t11-2026-12-11.py")
D = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(D)

pct, med, rate, fisher = D.pct, D.med, D.rate, D.fisher
FACING = D.FACING


def lane5(lx):
    if lx < -20.16: return "右ワイド"
    if lx < -9.16: return "右ハーフスペース"
    if lx <= 9.16: return "中央"
    if lx <= 20.16: return "左ハーフスペース"
    return "左ワイド"


def band(v, cuts, labels):
    if v is None: return "欠測"
    for c, lab in zip(cuts, labels):
        if v < c: return lab
    return labels[-1]


def groups_of(ctx):
    """ポジション群の代理（夜スキャンQ-012と同一定義）。"""
    acc = collections.defaultdict(list); meta = {}
    for f in ctx["frames"][::100]:
        for pid, v in f["_pos"].items():
            s = 1 if v[2] == ctx["nojima"] else -1
            acc[pid].append(s * v[1]); meta[pid] = (v[2], v[4])
    out = {}
    for pid, ys in acc.items():
        team, slot = meta[pid]; a = sum(ys) / len(ys)
        out[pid] = ("GK" if slot == M.frame_gk_slot(team)
                    else "守備" if a < -10 else "中盤" if a <= 8 else "前線")
    return out


def spell_starts(frames):
    """各フレームについて、現在の保持局面の開始indexと直前の保持チーム。"""
    starts = [None] * len(frames); cur, start_i, prev = None, 0, None
    for i, f in enumerate(frames):
        if i and f["period"] != frames[i - 1]["period"]:
            cur, start_i, prev = None, i, None
        p = f["possession"]
        if p is not None and p != cur:
            prev, cur, start_i = cur, p, i
        starts[i] = (start_i, prev, cur)
    return starts


def receptions(ctx, team, id2name, receiver_ok):
    """team基準で右ワイド受領を抽出（daytime receptions の一般化＋上流列）。"""
    frames, rows, by_tick = ctx["frames"], ctx["rows"], ctx["by_tick"]
    other = "away" if team == "home" else "home"
    s = 1 if team == ctx["nojima"] else -1   # ノジマ基準→team基準（180度回転）
    grp = groups_of(ctx); spells = spell_starts(frames)
    mine = [r for r in rows if r["team"] == team]
    by_pid = collections.defaultdict(list)
    for r in mine: by_pid[r["pid"]].append(r)
    shots = [r for r in mine if r["type"] in M.SHOT_TYPES]
    intervals = M.setpiece_exclusion_intervals(
        frames, team, mine, per_key="period", poss_key="possession",
        idx_key="frame_idx")
    shim_id = next((k for k, v in id2name.items()
                    if v.endswith("Shimabukuro")), None)

    def pos(f, pid):
        v = f["_pos"].get(pid)
        return (s * v[0], s * v[1], v[2], v[3], v[4]) if v else None

    def facing_deg(f, v):
        if not v: return None
        vec = ctx["facing_vec"](f["period"], v[3])
        if not vec: return None
        return round(math.degrees(math.acos(
            max(-1.0, min(1.0, s * vec[1])))), 1)

    out = []
    for r in mine:
        lx, ay, elx, eay = s*r["lx"], s*r["ay"], s*r["elx"], s*r["eay"]
        if not (r["type"] == 7 and not (r["flags"] & M.THROW_BIT)
                and elx < -20.16 and receiver_ok(r, grp)):
            continue
        si = by_tick.get(r["comp"], r["frame_idx"]); sf = frames[si]
        kf = frames[r["frame_idx"]]
        # 15秒窓（保持が相手へ移った時点で打ち切り。既存定義）
        j, loss_i = si, None
        while (j + 1 < len(frames) and frames[j+1]["period"] == sf["period"]
               and frames[j+1]["displayTick"] - sf["displayTick"] <= 60):
            j += 1
            if frames[j]["possession"] == other:
                loss_i = j; break
        end_i = loss_i if loss_i is not None else j; ef = frames[end_i]
        recv = pos(sf, r["rid"]); krecv = pos(kf, r["rid"])
        base = (recv[0], recv[1]) if recv else (elx, eay)
        deg, kdeg = facing_deg(sf, recv), facing_deg(kf, krecv)
        mates, opps = [], []
        for pid, v in sf["_pos"].items():
            if pid == r["rid"]: continue
            p = (s*v[0], s*v[1]); d = math.hypot(p[0]-base[0], p[1]-base[1])
            (mates if v[2] == team else opps).append((d, p, pid, v[4]))
        opps_f = [o for o in opps if o[3] != M.frame_gk_slot(other)]
        d_opp = min((o[0] for o in opps), default=None)
        d_ahead = min((o[0] for o in opps_f if o[1][1] > base[1]), default=None)
        behind = [m for m in mates if m[1][1] <= base[1]]
        inside = [m for m in mates if m[1][0] > base[0]]
        nxt = None
        for t in by_pid.get(r["rid"], []):
            if t["tick"] <= r["comp"]: continue
            if t["tick"] > ef["tick"]: break
            if (t["type"] in M.PASS_TYPES + M.CROSS_TYPES + M.SHOT_TYPES
                    and not (t["flags"] & M.THROW_BIT)):
                nxt = t; break
        cross_lane = None
        if nxt is None:
            act = ("喪失（受け手の次行動なし）" if loss_i is not None
                   else "保持継続（15秒以内に次行動なし）"); move_end = end_i
        elif nxt["type"] in M.CROSS_TYPES:
            act, move_end = "クロス", nxt["frame_idx"]
            cross_lane = lane5(s * nxt["lx"])
        elif nxt["type"] in M.SHOT_TYPES:
            act, move_end = "シュート", nxt["frame_idx"]
        else:
            g = s * (nxt["eay"] - nxt["ay"])
            act = "前向きパス" if g > 2 else "後ろ向きパス" if g < -2 else "横向きパス"
            move_end = nxt["frame_idx"]
        track = [pos(frames[k], r["rid"]) for k in range(si, move_end + 1)]
        track = [p for p in track if p]
        gain_in = eay - ay; dist = math.hypot(elx - lx, eay - ay)
        flight = (sf["displayTick"] - kf["displayTick"]) / 4
        h = max((frames[k]["ballZ"] / 100
                 for k in range(r["frame_idx"] + 1, si + 1)), default=None)
        st_i, prev_team, _ = spells[si]
        st_f = frames[st_i]
        shim = pos(sf, shim_id) if (shim_id and team == ctx["nojima"]) else None
        out.append(dict(
            date=r["date"], opponent=r["opponent"], beleza=r["beleza"],
            team="ノジマ" if team == ctx["nojima"] else "相手",
            receiver=r["receiver"], receiver_group=grp.get(r["rid"]),
            minute=round(sf["displayTick"] / 240, 1),
            sender=r["player"], sender_group=grp.get(r["pid"]),
            sender_lx=round(lx, 2), sender_ay=round(ay, 2),
            sender_third=M.third_of(ay, r["halfL"]), sender_lane=lane5(lx),
            lx=round(elx, 2), ay=round(eay, 2),
            third=M.third_of(eay, r["halfL"]),
            pass_dist_m=round(dist, 2),
            pass_dist_band=band(dist, (15, 30),
                                ("ショート（15m未満）", "ミドル（15〜30m未満）",
                                 "ロング（30m以上）")),
            pass_gain_m=round(gain_in, 2),
            pass_vertical=("前へ進むパス" if gain_in > 2 else
                           "後ろへ戻るパス" if gain_in < -2 else "横のパス"),
            pass_lateral_m=round(elx - lx, 2),
            pass_lateral=("内側から外へ" if elx - lx < -5 else
                          "外から内へ寄る" if elx - lx > 5 else "同じ幅の付近"),
            flight_sec=round(flight, 2),
            pass_speed_ms=round(dist / flight, 2) if flight > 0 else None,
            pass_speed_band=band(dist / flight if flight > 0 else None, (10, 15),
                                 ("10m/s未満", "10〜15m/s未満", "15m/s以上")),
            ball_height_m=round(h, 2) if h is not None else None,
            ball_height=M.height_class(h) if h is not None else "欠測",
            recv_flight_gain_m=(round(recv[1] - krecv[1], 2)
                                if recv and krecv else None),
            recv_flight_move=(None if not (recv and krecv) else
                              "前へ動きながら" if recv[1]-krecv[1] > 2 else
                              "下がりながら" if recv[1]-krecv[1] < -2 else
                              "ほぼ同じ高さで"),
            facing_kick_deg=kdeg, facing_kick=D.facing_class(kdeg),
            spell_elapsed_sec=round(max(0,(sf["displayTick"]-st_f["displayTick"])/4), 2),  # 表示時刻の戻りは0で打ち切り
            spell_elapsed_band=band(max(0,(sf["displayTick"]-st_f["displayTick"])/4),
                                    (10, 30), ("10秒未満", "10〜30秒未満", "30秒以上")),
            spell_start_third=M.third_of(s * st_f["_ball"][1], r["halfL"]),
            spell_prev=("相手（奪取後）" if prev_team == other else
                        "自チーム" if prev_team == team else "なし等（再開・記録開始）"),
            facing_deg=deg, facing=D.facing_class(deg),
            nearest_opp_m=round(d_opp, 2) if d_opp is not None else None,
            nearest_opp_band=("欠測" if d_opp is None else
                              "5m未満" if d_opp < 5 else "5m以上"),
            nearest_ahead_opp_m=round(d_ahead, 2) if d_ahead is not None else None,
            opp_within10=sum(o[0] <= 10 for o in opps_f),
            mate_within10=sum(m[0] <= 10 for m in mates),
            opp10_band=("2人以上" if sum(o[0] <= 10 for o in opps_f) >= 2
                        else "0〜1人"),
            behind_mate_m=round(min(m[0] for m in behind), 2) if behind else None,
            behind_mate_band=band(min((m[0] for m in behind), default=None),
                                  (10,), ("10m未満", "10m以上")),
            inside_mate_m=round(min(m[0] for m in inside), 2) if inside else None,
            shimabukuro_m=(round(math.hypot(shim[0]-base[0], shim[1]-base[1]), 2)
                           if shim else None),
            next_action=act, cross_kicked_lane=cross_lane,
            return_attempt=act in ("後ろ向きパス", "横向きパス"),
            return_completed=bool(act in ("後ろ向きパス", "横向きパス") and nxt
                                  and nxt["type"] == 7
                                  and not (nxt["flags"] & M.THROW_BIT)),
            carry_max_gain_m=(round(max(p[1] for p in track) - track[0][1], 2)
                              if track else None),
            carry_ge5=bool(track and max(p[1] for p in track) - track[0][1] >= 5),
            inner_entry=bool(track and max(p[0] for p in track) >= -20.16),
            hold_sec=(round((frames[move_end]["displayTick"]
                             - sf["displayTick"]) / 4, 2) if nxt else None),
            shot15=any(r["comp"] < t["tick"] <= ef["tick"] for t in shots),
            loss15=loss_i is not None,
            in_setpiece_interval=any(lo <= si <= hi for lo, hi, _, _ in intervals)))
    return out


def block(rs):
    n = len(rs)
    if not n: return dict(n=0)
    nxt = collections.Counter(r["next_action"] for r in rs)
    return dict(
        n=n, judgeable=n >= 30, next_action=dict(nxt.most_common()),
        return_attempt=rate(sum(r["return_attempt"] for r in rs), n),
        return_completed=rate(sum(r["return_completed"] for r in rs), n),
        forward_pass=rate(nxt.get("前向きパス", 0), n),
        cross=rate(nxt.get("クロス", 0), n),
        cross_by_kicked_lane=dict(collections.Counter(
            r["cross_kicked_lane"] for r in rs if r["cross_kicked_lane"])),
        inner_entry=rate(sum(r["inner_entry"] for r in rs), n),
        carry_ge5=rate(sum(r["carry_ge5"] for r in rs), n),
        loss15=rate(sum(r["loss15"] for r in rs), n),
        shot15=rate(sum(r["shot15"] for r in rs), n),
        facing={c: rate(sum(r["facing"] == c for r in rs), n) for c in FACING},
        nearest_opp_median_m=med([r["nearest_opp_m"] for r in rs]),
        nearest_ahead_median_m=med([r["nearest_ahead_opp_m"] for r in rs]),
        behind_mate_median_m=med([r["behind_mate_m"] for r in rs]),
        inside_mate_median_m=med([r["inside_mate_m"] for r in rs]),
        shimabukuro_median_m=med([r["shimabukuro_m"] for r in rs]),
        ay_median_m=med([r["ay"] for r in rs]))


AXES = [  # (キー, 表示名, 層の順序 or None=出現順・件数順)
    ("sender", "出し手", None), ("sender_group", "出し手の群", None),
    ("sender_third", "出し手のサード", ("自陣サード", "ミドルサード", "ファイナルサード")),
    ("sender_lane", "出し手のレーン",
     ("右ワイド", "右ハーフスペース", "中央", "左ハーフスペース", "左ワイド")),
    ("pass_dist_band", "パスの距離",
     ("ショート（15m未満）", "ミドル（15〜30m未満）", "ロング（30m以上）")),
    ("pass_vertical", "パスの縦方向", ("前へ進むパス", "横のパス", "後ろへ戻るパス")),
    ("pass_lateral", "パスの横方向", ("内側から外へ", "同じ幅の付近", "外から内へ寄る")),
    ("pass_speed_band", "パスの速さ", ("10m/s未満", "10〜15m/s未満", "15m/s以上", "欠測")),
    ("ball_height", "弾道", ("ローボール", "ミドルボール", "ハイボール", "欠測")),
    ("recv_flight_move", "飛行中の受け手の動き",
     ("前へ動きながら", "ほぼ同じ高さで", "下がりながら")),
    ("facing_kick", "蹴った瞬間の向き", FACING),
    ("spell_elapsed_band", "局面開始からの時間", ("10秒未満", "10〜30秒未満", "30秒以上")),
    ("spell_start_third", "局面開始のサード", ("自陣サード", "ミドルサード", "ファイナルサード")),
    ("spell_prev", "直前の保持", None),
    ("third", "受領のサード", ("自陣サード", "ミドルサード", "ファイナルサード")),
    ("facing", "受領瞬間の向き", FACING),
    ("nearest_opp_band", "最寄り相手", ("5m未満", "5m以上")),
    ("opp10_band", "10m以内の相手", ("0〜1人", "2人以上")),
    ("behind_mate_band", "後方味方", ("10m未満", "10m以上", "欠測"))]


def strata(rs, axes=AXES):
    out = {}
    for key, label, order in axes:
        vals = collections.Counter(str(r[key]) for r in rs if r[key] is not None)
        keys = [k for k in (order or [k for k, _ in vals.most_common()]) if vals.get(k)]
        keys += [k for k, _ in vals.most_common() if k not in keys]
        tbl = {k: block([r for r in rs if str(r[key]) == k]) for k in keys}
        jud = [b for b in tbl.values() if b.get("judgeable")]
        spread = {}
        for m in ("return_attempt", "carry_ge5", "loss15"):
            ps = [b[m]["pct"] for b in jud if b[m]["pct"] is not None]
            spread[m] = round(max(ps) - min(ps), 1) if len(ps) >= 2 else None
        out[label] = dict(key=key, layers=tbl,
                          spread_judgeable_points=spread,
                          missing_n=sum(r[key] is None for r in rs))
    return out


# ------------------------------------------------- ロジスティック（リッジ、試合外しCV）
def _fit(X, y, lam=1.0):
    import numpy as np
    X = np.c_[np.ones(len(X)), X]; w = np.zeros(X.shape[1])
    for _ in range(60):
        p = 1 / (1 + np.exp(-X @ w)); W = np.clip(p * (1 - p), 1e-6, None)
        g = X.T @ (y - p) - lam * np.r_[0, w[1:]]
        H = X.T @ (X * W[:, None]) + lam * np.diag(np.r_[0, np.ones(len(w)-1)])
        step = np.linalg.solve(H + 1e-9 * np.eye(len(w)), g); w += step
        if abs(step).max() < 1e-8: break
    return w


def _auc(y, p):
    pos = [q for t, q in zip(y, p) if t]; neg = [q for t, q in zip(y, p) if not t]
    if not pos or not neg: return None
    return round(sum((a > b) + .5 * (a == b) for a in pos for b in neg)
                 / (len(pos) * len(neg)), 3)


FEATURES = {
    "A層のみ（蹴る前・パス自体）": [
        ("ay", lambda r: r["ay"]), ("パス距離", lambda r: r["pass_dist_m"]),
        ("パス前進量", lambda r: r["pass_gain_m"]),
        ("パス速さ", lambda r: r["pass_speed_ms"]),
        ("飛行中の受け手前進", lambda r: r["recv_flight_gain_m"]),
        ("局面時間log", lambda r: math.log1p(r["spell_elapsed_sec"])),
        ("出し手lx", lambda r: r["sender_lx"])],
    "B層追加（受領瞬間の配置、向きなし）": [
        ("最寄り相手", lambda r: r["nearest_opp_m"]),
        ("10m以内相手人数", lambda r: r["opp_within10"]),
        ("後方味方距離", lambda r: min(r["behind_mate_m"], 30)
         if r["behind_mate_m"] is not None else None)],
    "向き追加": [("受領時向き角度", lambda r: r["facing_deg"])]}


def predict(rs, outcome, label, drop=()):
    import numpy as np
    y = [bool(outcome(r)) for r in rs]; dates = sorted({r["date"] for r in rs})
    stages, feats = {}, []
    for stage, add in FEATURES.items():
        feats = feats + [f for f in add if f[0] not in drop]
        raw = [[f(r) for _, f in feats] for r in rs]
        missing = sum(v is None for row in raw for v in row)
        cols = []
        for k in range(len(feats)):
            vs = [row[k] for row in raw if row[k] is not None]
            m = statistics.median(vs) if vs else 0
            cols.append([row[k] if row[k] is not None else m for row in raw])
        X = np.array(cols, float).T
        mu, sd = X.mean(0), X.std(0); sd[sd == 0] = 1
        X = (X - mu) / sd; yv = np.array(y, float)
        pred = [None] * len(rs)
        for d in dates:
            tr = [i for i, r in enumerate(rs) if r["date"] != d]
            te = [i for i, r in enumerate(rs) if r["date"] == d]
            if len(set(yv[tr])) < 2: continue
            w = _fit(X[tr], yv[tr])
            for i in te:
                pred[i] = float(1 / (1 + math.exp(-(w[0] + X[i] @ w[1:]))))
        ok = [i for i in range(len(rs)) if pred[i] is not None]
        w_all = _fit(X, yv)
        base = sum(y) / len(y)
        stages[stage] = dict(
            features=[n for n, _ in feats], missing_cells=missing,
            cv_n=len(ok), cv_auc=_auc([y[i] for i in ok], [pred[i] for i in ok]),
            cv_brier=round(sum((pred[i]-y[i])**2 for i in ok)/len(ok), 4) if ok else None,
            base_rate_brier=round(base*(1-base), 4),
            coef_per_sd={n: round(float(c), 3)
                         for (n, _), c in zip(feats, w_all[1:])})
    return dict(label=label, n=len(rs), k=sum(y), rate=rate(sum(y), len(y)),
                stages=stages)


def figure(main, tables):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
        if pathlib.Path(p).exists():
            font_manager.fontManager.addfont(p)
            plt.rcParams["font.family"] = font_manager.FontProperties(fname=p).get_name()
            break
    sys.path.insert(0, str(BASE / "assets"))
    from pitch import to_matplotlib_vertical
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.6),
                             gridspec_kw=dict(width_ratios=[.62, 1.38]))
    ax = axes[0]
    assert all(r["lx"] < -20.16 for r in main)  # 右ワイドの符号検算（第9節18）
    ax.add_patch(plt.Rectangle((-34.31, -50.33), 68.62, 100.66,
                               fc="#eef3ec", ec="#8a8f98"))
    for x in (-20.16, -9.16, 9.16, 20.16):
        ax.axvline(x, color="#c4ccc2", lw=.8)
    for yy in (-16.78, 16.78):
        ax.axhline(yy, color="#c4ccc2", lw=.8)
    for lab, sel, col, mk in (
            ("戻し試行", lambda r: r["return_attempt"], "#b0483e", "o"),
            ("5m以上運び（戻し以外）",
             lambda r: r["carry_ge5"] and not r["return_attempt"], "#2456a6", "^"),
            ("その他", lambda r: not r["return_attempt"] and not r["carry_ge5"],
             "#9aa0a8", ".")):
        pts = [to_matplotlib_vertical(r["lx"], r["ay"]) for r in main if sel(r)]
        if pts:
            ax.scatter([p[0] for p in pts], [p[1] for p in pts], s=22,
                       c=col, marker=mk, alpha=.75, label=f"{lab} {len(pts)}回")
    ax.set_xlim(-36, 36); ax.set_ylim(-53, 53); ax.set_aspect("equal")
    ax.set_title("受領位置（攻撃↑／画面右=ノジマの右）", fontsize=11, loc="left")
    ax.legend(fontsize=8, loc="lower left", frameon=True); ax.axis("off")
    ax = axes[1]
    rows = []
    for label in ("蹴った瞬間の向き", "飛行中の受け手の動き", "パスの縦方向",
                  "局面開始からの時間", "受領のサード", "最寄り相手",
                  "10m以内の相手", "後方味方", "受領瞬間の向き"):
        for k, b in tables[label]["layers"].items():
            if b.get("judgeable"):
                rows.append((f"{label}: {k}（{b['n']}回）",
                             b["return_attempt"]["pct"], b["carry_ge5"]["pct"]))
    y = range(len(rows))
    ax.barh([i+.2 for i in y], [r[1] for r in rows], height=.38,
            color="#b0483e", label="戻し試行%")
    ax.barh([i-.2 for i in y], [r[2] for r in rows], height=.38,
            color="#2456a6", label="5m以上運び%")
    for i, r in enumerate(rows):
        ax.text(r[1]+1, i+.2, f"{r[1]}", va="center", fontsize=8)
        ax.text(r[2]+1, i-.2, f"{r[2]}", va="center", fontsize=8)
    ax.set_yticks(list(y), [r[0] for r in rows], fontsize=8.5); ax.invert_yaxis()
    ax.set_xlim(0, 100); ax.set_xlabel("%（分母30回以上の層のみ）", fontsize=9)
    ax.set_title("上流条件別の戻し試行と5m以上運び", fontsize=11, loc="left")
    ax.legend(fontsize=9, frameon=False, loc="lower right")
    ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle(f"T-10（旧U-10）上流条件: Tomoe右ワイド受領{len(main)}回"
                 "（セットプレー除外後、9試合）", fontsize=12, x=.01, ha="left")
    fig.tight_layout(rect=(0, 0, 1, .93))
    fig.savefig(BASE / "t10-upstream-2026-12-11.png", dpi=180)
    plt.close(fig)


def main():
    matches = B.collect_matches()
    ordered = sorted(matches, key=lambda m: m["date"] != "2029-10-24")
    id2name, tom, opp = {}, [], []
    for m in ordered:
        ctx = D.extract(m, id2name)
        tom += receptions(ctx, ctx["nojima"], id2name,
                          lambda r, g: r["receiver"].endswith("Tomoe"))
        opp += receptions(ctx, ctx["opp"], id2name, lambda r, g: True)
        print(m["date"], "tom", len(tom), "opp", len(opp), flush=True)
        del ctx
    main_rs = [r for r in tom if not r["in_setpiece_interval"]]
    opp_rs = [r for r in opp if not r["in_setpiece_interval"]]
    nxt = collections.Counter(r["next_action"] for r in tom)
    repro = dict(
        n=len(tom), expected_n=331, next_action=dict(nxt.most_common()),
        expected=dict(後ろ向きパス=104, 横向きパス=26, 前向きパス=82, クロス=42,
                      次行動なし=75, 戻し完了=122, セットプレー除外後=316),
        no_next=sum(v for k, v in nxt.items() if "次行動なし" in k),
        return_completed=sum(r["return_completed"] for r in tom),
        setpiece_excluded_n=len(main_rs),
        facing=dict(collections.Counter(r["facing"] for r in tom)),
        nearest_opp_median_m=med([r["nearest_opp_m"] for r in tom]))
    print("REPRO", json.dumps(repro, ensure_ascii=False))
    BASELINE_DATES = {"2029-08-26","2029-09-01","2029-09-16","2029-09-22","2029-09-26","2029-10-07","2029-10-13","2029-10-20","2029-10-24"}  # Q-147当日分: 門は既存9試合分の部分集合で再現（Q-132と同形）
    assert len([r for r in tom if r["date"] in BASELINE_DATES]) == 331 and len([r for r in main_rs if r["date"] in BASELINE_DATES]) == 316, repro
    tbl = strata(main_rs)
    out = dict(
        scope=dict(matches=len(matches), dates=sorted(m["date"] for m in matches),
                   main_n=len(main_rs), reproduction=repro,
                   note="主分母316回=331回からセットプレー除外区間15回を除く。"
                        "発見標本（Q-012 Shimabukuro181回）は判定に混ぜていない"),
        overall=block(main_rs),
        overall_331_sensitivity=block(tom),
        overall_excl_beleza=block([r for r in main_rs if not r["beleza"]]),
        strata=tbl,
        strata_excl_beleza=strata([r for r in main_rs if not r["beleza"]],
                                  [a for a in AXES if a[0] in
                                   ("facing", "facing_kick", "third",
                                    "nearest_opp_band", "spell_elapsed_band")]),
        facing_x_third={t: {c: block([r for r in main_rs
                                      if r["third"] == t and r["facing"] == c])
                            for c in FACING}
                        for t in ("ミドルサード", "ファイナルサード")},
        sender_shimabukuro=dict(
            from_shimabukuro=block([r for r in main_rs
                                    if r["sender"].endswith("Shimabukuro")]),
            from_others=block([r for r in main_rs
                               if not r["sender"].endswith("Shimabukuro")])),
        prediction=dict(
            return_attempt=predict(main_rs, lambda r: r["return_attempt"], "戻し試行"),
            carry_ge5=predict(main_rs, lambda r: r["carry_ge5"], "5m以上運び"),
            back_facing=predict(main_rs, lambda r: r["facing"] == "後ろ向き",
                                "後ろ向き受領（向き追加段は自己予測のため読まない）"),
            # 事後感度（主集計を見た後の追加と明記）: 飛行中の受け手前進は
            # 身体の向きと同じ現象の両面でありうるため、それを外した版
            back_facing_no_flight_move=predict(
                main_rs, lambda r: r["facing"] == "後ろ向き",
                "後ろ向き受領・飛行中の動きを除く（事後感度）",
                drop=("飛行中の受け手前進",)),
            return_no_flight_move=predict(
                main_rs, lambda r: r["return_attempt"],
                "戻し試行・飛行中の動きを除く（事後感度）",
                drop=("飛行中の受け手前進",)),
            carry_no_flight_move=predict(
                main_rs, lambda r: r["carry_ge5"],
                "5m以上運び・飛行中の動きを除く（事後感度）",
                drop=("飛行中の受け手前進",))),
        opponent_mirror=dict(
            n_all=len(opp_rs),
            by_group={g: block([r for r in opp_rs if r["receiver_group"] == g])
                      for g in ("守備", "中盤", "前線")},
            front_strata=strata([r for r in opp_rs if r["receiver_group"] == "前線"],
                                [a for a in AXES if a[0] != "sender"]),
            front_excl_beleza=block([r for r in opp_rs
                                     if r["receiver_group"] == "前線"
                                     and not r["beleza"]])),
        detail=main_rs, detail_setpiece_excluded=[r for r in tom
                                                  if r["in_setpiece_interval"]],
        opponent_detail=opp_rs)
    (BASE / "t10-upstream-2026-12-11.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1))
    figure(main_rs, tbl)
    print("OVERALL", json.dumps(out["overall"], ensure_ascii=False))
    for lab, t in tbl.items():
        print(lab, t["spread_judgeable_points"],
              {k: (b["n"], b["return_attempt"]["pct"], b["carry_ge5"]["pct"],
                   b["loss15"]["pct"]) for k, b in t["layers"].items()})
    print("PRED", json.dumps({k: {s: (v["cv_auc"], v["cv_brier"])
                                  for s, v in p["stages"].items()}
                              for k, p in out["prediction"].items()},
                             ensure_ascii=False))
    print("OPP", json.dumps(out["opponent_mirror"]["by_group"], ensure_ascii=False))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Q-036 セットプレーキッカー同定（対戦済み9試合・両軍、2026-12-11夜）。

前提（ROUTINE.md、2026-12-11ユーザー指示）: セットプレー分析の撮影は
毎回パス。セットプレーは試合で実際に蹴った選手と結果を .fmlens で記録
する範囲に止め、担当を推測で確定しない。本書の本数はすべて
「この試合で蹴った回数」であって、チームの担当設定の同定ではない。
Q-032 でキッカー未確認行が12チーム全部に残っていると確認された分のうち、
.fmlens のある対戦済み分（相手8チーム＋ノジマ）だけを撮影なしで埋める材料。
仙台・広島・レオネッサは .fmlens が無いので対象外（未確認のまま）。

物差し（FORMAT.md 第9節）:
  * 母数 = コーナー（flags 64）／FK（flags 16、直接シュート含む）の
    生イベント全数。スローイン・GK配球・キックオフは含まない（第9節4）。
    Q-012 のセットプレー140行と本数・内訳を照合する（あちらは名前が
    ノジマ側しか付いていなかった記録のみの表）。
  * 名前 = fmlens_metadata.py（Q-020 デコーダ）の選手入り最後のリビジョンを
    選手IDで結合。異常レコード（PA>200）は能力値が壊れていても名前・
    背番号は正常という Q-020 の確認を、蹴り手に該当者がいるかで実測する。
  * 左右・レーン・サードは蹴ったチームの攻撃方向基準（lx+=そのチームの左、
    レーン境界 9.16／20.16m、第9節6・18）。コーナーの左右は蹴った
    コーナーの側、FKは蹴った位置の側。
  * 弾道 = 蹴った次フレームから着地までのボール高さ最大（第9節2・3。
    着地は fmlens_metrics.landing_frame、完了時刻が欠ける・8秒超は実軌跡）。
    ロー<0.6m／ミドル0.6〜1.8m／ハイ>1.8m。
  * 結果の窓 = 第9節11の広い区間そのまま。コーナー／FKのフレームから
    相手の保持が現れる直前までで、こぼれ球の継続と区間の中で再度得た
    コーナー／FKも含み、2回目以降は結果の分母に別に数えない。したがって
    明細は蹴った1本=1行（正本140行＋自陣FK52行）だが、シュート／xG／得点は区間の開始行に
    だけ付き、区間内の2回目以降は「区間開始行に含む」と明記する
    （狭い15秒版は第9節11で主指標にしないと確定済みなので作らない）。
    xGはシュート単位帰属のみ（第9節1）、得点はシュート種別1。
    区間はコーナーそのものの価値より広い（こぼれを拾って長く保持した先の
    シュートも入る）ので、結果は蹴り手の優劣の判定に使わない。
  * PK: flags に既知のPKビットは無い。全シュートから「ゴールラインから
    9〜13m・中央線から1.5m以内」または xG 0.5以上を候補として診断に出し、
    フラグ・直前の停止の有無で目視確認できる形にする（候補をPKと断定しない）。
  * FKの母数の点検で判明したこと（本集計の途中で実測、結果を見てからの
    母数の拡張であることを明記する）: flags 16 は相手陣のFKだけ
    （ゴールラインから50.22m以内、自陣サード0本）で、既存集計が
    「同定できない再開フラグ」としていた flags 32（52件、51.8m以遠）が
    自陣のFKだった。試合×チーム18組すべてで flags16＋flags32＝相手の
    FMファウル数と完全一致する。キッカー記録としては両方を載せ、
    「FK（相手陣）」「FK（自陣）」と分ける。ただし FORMAT 第9節4・11の
    正本定義（コーナー64／FK16）は本書で勝手に変えない。正本の140本・
    125区間はそのまま照合し、自陣FKの結果窓は第9節11と同形の拡張として
    別区間で出し、正本の区間と合算しない。定義を直すかは承認事項。
    オフサイド由来のFKがどちらのビットに入るかは、FMオフサイド数と
    並べて診断に残す（完全一致が保たれるなら、オフサイドFKは両ビットの
    外か、FMのファウル数側に含まれている）。

出力: setpiece-kickers-2026-12-11.json（明細140行＋チーム×種類×選手表＋
診断）＋図1点。シートへの流し込みは承認後（本スクリプトはしない）。
再実行: python3 setpiece-kickers-2026-12-11.py
"""
import collections, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as FM  # noqa: E402
import fmlens_metadata as MD  # noqa: E402

# 土台は t20-setpiece-total-value と同じ経路（t20-opponent-contrast の頭部。
# Match はフレーム・イベント・シュート単位xG・座標変換を束ねる）
_src = (BASE / "t20-opponent-contrast-2026-12-11.py").read_text(encoding="utf-8")
_head, _sep, _ = _src.partition("\n# ------------------------------------------------------------ 全試合\n")
assert _sep
G = {"__file__": str(BASE / "t20-opponent-contrast-2026-12-11.py"), "__name__": "t20_head"}
exec(compile(_head, "t20-opponent-contrast(head)", "exec"), G)
B, Match, View = G["B"], G["Match"], G["View"]
PASS, CROSS, SHOT = G["PASS"], G["CROSS"], G["SHOT"]

NOJIMA = "ノジマステラ神奈川相模原"
SHORT = {NOJIMA: "ノジマ", "AC長野パルセイロ・レディース": "長野",
         "アルビレックス新潟レディース": "新潟",
         "日テレ・東京ヴェルディベレーザ": "ベレーザ",
         "RB大宮アルディージャWOMEN": "大宮",
         "セレッソ大阪ヤンマーレディース": "セレッソ",
         "ちふれASエルフェン埼玉": "ちふれ",
         "ジェフユナイテッド市原・千葉レディース": "ジェフ",
         "三菱重工浦和レッズレディース": "浦和"}


def lane5(lx):
    if abs(lx) <= 9.16:
        return "中央"
    s = "左" if lx > 0 else "右"
    return s + ("ハーフスペース" if abs(lx) <= 20.16 else "ワイド")


def ev_kind(e):
    t = e["eventType"]
    return ("直接シュート" if t in SHOT else "クロス" if t in CROSS
            else "パス（ショート等）" if t in PASS else f"種別{t}")


rows, diag_matches, pk_candidates, flags32 = [], [], [], []
for m in B.collect_matches():
    M = Match(m)
    meta = MD.latest_metadata(m["path"])
    people = {p["playerId"]: p for p in meta["players"]}
    opp_name = m["opponent"].replace("（カップ）", "")
    team_name = {M.noj: NOJIMA, M.opp: opp_name}
    comp = (meta.get("competition") or {}).get("name")
    # 生フレームにノジマ基準ボール座標を付け、着地・弾道（B系の物差し）に使う
    for f in M.raw:
        f["_ball"] = M.conv(f["period"], f["ballX"] / 100, f["ballY"] / 100)
    raw_by_tick = {f["tick"]: i for i, f in enumerate(M.raw)}

    def who(pid):
        p = people.get(pid)
        if not p:
            return dict(name=None, shirt=None, position=None, abnormal=None)
        return dict(name=p["displayName"], shirt=p["shirtNumber"],
                    position=p["position"],
                    abnormal=bool(((p.get("profile") or {}).get("potentialAbility") or 0) > 200))

    final = M.raw[-1]
    dmatch = dict(date=m["date"], opponent=m["opponent"], competition=comp,
                  nojima=m["nojima"], score=m.get("score"), teams={})
    for team in ("home", "away"):
        V = View(M, team)
        intervals = FM.setpiece_exclusion_intervals(M.frames, team, M.team_events(team))
        intervals = [(lo, hi, "コーナー" if k == "コーナー" else "FK（相手陣）", e)
                     for lo, hi, k, e in intervals]
        canonical = list(intervals)
        # 自陣FK（flags 32）: 第9節11と同形の拡張区間。正本関数はビット固定
        # なので同手順をここに置く（定義の承認が下りたらモジュールへ移す）
        opp_t = "away" if team == "home" else "home"
        for e in M.team_events(team):
            if not (e["flags"] & 32):
                continue
            i = e["_i"]; hi = i
            while (hi + 1 < len(M.frames) and M.frames[hi + 1]["per"] == M.frames[i]["per"]
                   and M.frames[hi + 1]["poss"] != opp_t):
                hi += 1
            intervals.append((i, hi, "FK（自陣）", e))
        intervals.sort(key=lambda x: x[0])
        # 第9節11: 区間の中の2回目以降は開始1回に畳む（明細の行は残す）
        # 正本（コーナー＋相手陣FK）と拡張（自陣FK）は別々に畳む。
        # 混ぜると正本125区間が動くため
        units = []
        for group in ([x for x in intervals if x[2] != "FK（自陣）"],
                      [x for x in intervals if x[2] == "FK（自陣）"]):
            gu = []
            for lo, hi, kind, e in group:
                if gu and lo <= gu[-1]["hi"]:
                    gu[-1]["kicks"].append((lo, hi, kind, e))
                else:
                    gu.append(dict(lo=lo, hi=hi, kind=kind, kicks=[(lo, hi, kind, e)]))
            units += gu
        units.sort(key=lambda u: u["lo"])
        for ui, u in enumerate(units):
            F = M.frames
            shots = [x for x in M.events if x["team"] == team
                     and u["lo"] <= x["_i"] <= u["hi"] and x["eventType"] in SHOT]
            unit_id = f'{m["date"]}-{SHORT[team_name[team]]}-{ui + 1:02d}'
            for ki, (lo, hi, kind, e) in enumerate(u["kicks"]):
                per = F[lo]["per"]; halfL = F[lo]["halfL"]
                lx, ay = V.conv(per, e["lat"], e["lon"])
                kicker = who(e["playerId"])
                # 弾道: 着地は fmlens_metrics の物差し（生フレーム列・ノジマ基準）
                ri = raw_by_tick.get(e["tick"])
                height = land_how = None
                if ri is not None and e.get("traj"):
                    elx, eay = M.conv(per, *e["traj"][-1])
                    r = dict(frame_idx=ri, elx=elx, eay=eay, type=e["eventType"],
                             comp=e.get("completionTick"), tick=e["tick"])
                    land_i, _d, land_how = FM.landing_frame(M.raw, r, raw_by_tick)
                    height = round(FM.max_height(M.raw, r, land_i), 2)
                row = dict(
                    date=m["date"], competition=comp, opponent=m["opponent"],
                    team=team_name[team], team_short=SHORT[team_name[team]],
                    side="ノジマ" if team == M.noj else "相手",
                    minute=round(F[lo]["dt"] / 240, 1), kind=kind,
                    third=FM.third_of(ay, halfL), lane5=lane5(lx),
                    left_right=FM.side_of(lx), kick_lx=round(lx, 2),
                    kick_depth_m=round(halfL - ay, 2),
                    kick_goal_dist_m=round(math.hypot(lx, halfL - ay), 2),
                    kicker=kicker["name"], kicker_id=e["playerId"],
                    kicker_shirt=kicker["shirt"], kicker_position=kicker["position"],
                    kicker_abnormal_record=kicker["abnormal"],
                    kicker_team_match=(people.get(e["playerId"], {}).get("team") == team
                                       if e["playerId"] in people else None),
                    delivery=ev_kind(e), event_type=e["eventType"], flags=e["flags"],
                    receiver=who(e["receiverId"])["name"] if e.get("receiverId") else None,
                    ball_height_m=height,
                    height_class=FM.height_class(height) if height is not None else None,
                    landing_method=land_how,
                    unit_id=unit_id, unit_start=(ki == 0),
                    kick_order_in_unit=ki + 1, kicks_in_unit=len(u["kicks"]),
                    frame_lo=lo, frame_hi=hi)
                if ki == 0:
                    row.update(
                        unit_duration_s=round((F[u["hi"]]["dt"] - F[u["lo"]]["dt"]) / 4, 2),
                        unit_shots=len(shots),
                        unit_xg=round(sum(x.get("_xg", 0.0) for x in shots), 4),
                        unit_goals=sum(x["eventType"] == 1 for x in shots),
                        first_shot_s=(round((F[shots[0]["_i"]]["dt"] - F[u["lo"]]["dt"]) / 4, 2)
                                      if shots else None),
                        shot_list=[dict(s=round((F[x["_i"]]["dt"] - F[u["lo"]]["dt"]) / 4, 2),
                                        shooter=who(x["playerId"])["name"],
                                        xg=round(x.get("_xg", 0.0), 4),
                                        type=x["eventType"], goal=x["eventType"] == 1,
                                        direct_setpiece=bool(x["flags"] & (FM.CORNER_BIT | FM.FK_BIT)))
                                   for x in shots])
                else:
                    row.update(unit_duration_s=None, unit_shots=None, unit_xg=None,
                               unit_goals=None, first_shot_s=None, shot_list=[],
                               result_note="区間内の2回目以降。結果は区間開始行に含む（第9節11）")
                rows.append(row)
        other = "away" if team == "home" else "home"
        dmatch["teams"][team_name[team]] = dict(
            fm_corners=final[team]["corners"], fm_fouls=final[team]["fouls"],
            opponent_fm_fouls=final[other]["fouls"],
            corner_events=sum(1 for lo, hi, k, e in intervals if k == "コーナー"),
            fk_events=sum(1 for lo, hi, k, e in intervals if k == "FK（相手陣）"),
            fk_own_half_events=sum(1 for lo, hi, k, e in intervals if k == "FK（自陣）"),
            fm_offsides=final[team]["offsides"],
            opponent_fm_offsides=final[other]["offsides"],
            units=len(units))
        # PK候補（断定しない）と flags 32 の位置
        for e in M.team_events(team):
            if e["_i"] is None:
                continue
            per = M.frames[e["_i"]]["per"]; halfL = M.frames[e["_i"]]["halfL"]
            lx, ay = V.conv(per, e["lat"], e["lon"]); depth = halfL - ay
            if e["eventType"] in SHOT and ((9 <= depth <= 13 and abs(lx) <= 1.5)
                                           or (e.get("_xg") or 0) >= 0.5):
                pk_candidates.append(dict(
                    date=m["date"], team=team_name[team],
                    minute=round(M.frames[e["_i"]]["dt"] / 240, 1),
                    shooter=who(e["playerId"])["name"], type=e["eventType"],
                    flags=e["flags"], xg=round(e.get("_xg", 0.0), 4),
                    lx=round(lx, 2), depth_m=round(depth, 2),
                    setpiece_flag=bool(e["flags"] & (FM.CORNER_BIT | FM.FK_BIT))))
            if e["flags"] & 32:
                flags32.append(dict(date=m["date"], team=team_name[team],
                                    type=e["eventType"], third=FM.third_of(ay, halfL),
                                    depth_m=round(depth, 1), lx=round(lx, 1),
                                    player=who(e["playerId"])["name"]))
    diag_matches.append(dmatch)
    print(m["date"], opp_name, comp, len(rows), flush=True)

rows.sort(key=lambda r: (r["date"], r["frame_lo"]))

# ------------------------------------------------------------ 照合
q012 = json.loads((BASE / "night-phenomena-scan-2026-12-11.json").read_text())["setpieces"]
canon = [r for r in rows if r["kind"] != "FK（自陣）"]
old_kind = lambda r: "コーナー" if r["kind"] == "コーナー" else "FK"
mine = collections.Counter((r["date"], r["side"], old_kind(r), r["kicker_id"]) for r in canon)
theirs = collections.Counter((r["date"], r["side"], r["kind"], r["player_id"]) for r in q012)
t20 = json.loads((BASE / "t20-setpiece-total-value-2026-12-11.json").read_text())["setpiece_units"]
my_units = [r for r in canon if r["unit_start"]]
own_units = [r for r in rows if r["kind"] == "FK（自陣）" and r["unit_start"]]
t20_key = collections.Counter((u["date"], u["team"], u["kind"], u["taker_pid"], u["shots"],
                               round(u["xg"], 4), u["goals"]) for u in t20)
my_key = collections.Counter((r["date"], r["side"], old_kind(r), r["kicker_id"], r["unit_shots"],
                              round(r["unit_xg"], 4), r["unit_goals"]) for r in my_units)

# ------------------------------------------------------------ チーム×種類×選手
matches_of = collections.defaultdict(set)
for d in diag_matches:
    for t in d["teams"]:
        matches_of[t].add((d["date"], d["competition"]))
table = []
for team in sorted(matches_of, key=lambda t: (t != NOJIMA, t)):
    for kind in ("コーナー", "FK（相手陣）", "FK（自陣）"):
        rs = [r for r in rows if r["team"] == team and r["kind"] == kind]
        by = collections.defaultdict(list)
        for r in rs:
            by[r["kicker"] or f'不明ID{r["kicker_id"]}'].append(r)
        table.append(dict(
            team=team, team_short=SHORT[team], kind=kind,
            matches=sorted(f"{d}（{c}）" if c else d for d, c in matches_of[team]),
            n_matches=len(matches_of[team]), n_kicks=len(rs),
            n_units=sum(r["unit_start"] for r in rs),
            thirds=dict(collections.Counter(r["third"] for r in rs)),
            players=[dict(
                player=n, kicks=len(ps),
                shirt=ps[0]["kicker_shirt"], position=ps[0]["kicker_position"],
                abnormal_record=any(p["kicker_abnormal_record"] for p in ps),
                dates=dict(collections.Counter(p["date"] for p in ps)),
                left_right=dict(collections.Counter(p["left_right"] for p in ps)),
                thirds=dict(collections.Counter(p["third"] for p in ps)),
                delivery=dict(collections.Counter(p["delivery"] for p in ps)),
                height_class=dict(collections.Counter(p["height_class"] for p in ps)),
                height_median_m=(round(st.median([p["ball_height_m"] for p in ps
                                                  if p["ball_height_m"] is not None]), 2)
                                 if any(p["ball_height_m"] is not None for p in ps) else None),
                unit_starts=sum(p["unit_start"] for p in ps),
                unit_shots=sum(p["unit_shots"] or 0 for p in ps if p["unit_start"]),
                unit_xg=round(sum(p["unit_xg"] or 0 for p in ps if p["unit_start"]), 4),
                unit_goals=sum(p["unit_goals"] or 0 for p in ps if p["unit_start"]))
                for n, ps in sorted(by.items(), key=lambda kv: -len(kv[1]))]))

diag = dict(
    kicks=len(rows), units=len(my_units),
    by_side_kind={str(k): v for k, v in collections.Counter(
        (r["side"], r["kind"]) for r in rows).items()},
    identified=sum(bool(r["kicker"]) for r in rows),
    unidentified=[r for r in rows if not r["kicker"]],
    kicker_team_mismatch=sum(r["kicker_team_match"] is False for r in rows),
    abnormal_record_kicks=[{k: r[k] for k in ("date", "team", "kind", "kicker",
                                               "kicker_shirt", "minute")}
                           for r in rows if r["kicker_abnormal_record"]],
    height_missing=sum(r["ball_height_m"] is None for r in rows),
    nested_kicks=sum(not r["unit_start"] for r in rows),
    q012_rows=len(q012), q012_match=(mine == theirs),
    q012_diff_only_mine={str(k): v for k, v in (mine - theirs).items()},
    q012_diff_only_q012={str(k): v for k, v in (theirs - mine).items()},
    q012_named=sum(bool(r["player"]) for r in q012),
    t20_units=len(t20), t20_unit_match=(my_key == t20_key),
    t20_diff_only_mine={str(k): v for k, v in (my_key - t20_key).items()},
    t20_diff_only_t20={str(k): v for k, v in (t20_key - my_key).items()},
    fk_thirds=dict(collections.Counter(r["third"] for r in rows if r["kind"] == "FK（相手陣）")),
    corner_delivery=dict(collections.Counter(r["delivery"] for r in rows if r["kind"] == "コーナー")),
    fk_delivery=dict(collections.Counter(r["delivery"] for r in rows if r["kind"] == "FK（相手陣）")),
    canonical_kicks=len(canon), own_half_fk_kicks=len(rows) - len(canon),
    own_half_fk_units=len(own_units),
    own_half_fk_unit_results=dict(shots=sum(r["unit_shots"] for r in own_units),
                                  xg=round(sum(r["unit_xg"] for r in own_units), 4),
                                  goals=sum(r["unit_goals"] for r in own_units),
                                  duration_median_s=round(st.median(
                                      [r["unit_duration_s"] for r in own_units]), 2)),
    foul_accounting=[dict(date=d["date"], team=t, opponent_fouls=v["opponent_fm_fouls"],
                          fk_opponent_half=v["fk_events"], fk_own_half=v["fk_own_half_events"],
                          sum=v["fk_events"] + v["fk_own_half_events"],
                          match=v["fk_events"] + v["fk_own_half_events"] == v["opponent_fm_fouls"],
                          opponent_offsides=v["opponent_fm_offsides"])
                     for d in diag_matches for t, v in d["teams"].items()],
    unit_results=dict(
        shots=sum(r["unit_shots"] for r in my_units),
        xg=round(sum(r["unit_xg"] for r in my_units), 4),
        goals=sum(r["unit_goals"] for r in my_units),
        goal_units=[{k: r[k] for k in ("date", "team", "kind", "kicker", "minute",
                                       "unit_shots", "unit_xg", "unit_duration_s", "shot_list")}
                    for r in my_units if r["unit_goals"]]),
    pk_candidates=pk_candidates,
    flags32=dict(n=len(flags32),
                 thirds=dict(collections.Counter(r["third"] for r in flags32)),
                 types=dict(collections.Counter(r["type"] for r in flags32)),
                 depth_median_m=round(st.median([r["depth_m"] for r in flags32]), 1) if flags32 else None,
                 rows=flags32),
    matches=diag_matches)

out = dict(
    title="Q-036 セットプレーキッカー同定（対戦済み9試合・両軍、2026-12-11夜）",
    definition=dict(
        母数="コーナー（flags 64）91本／FK（相手陣、flags 16、直接シュート含む）49本／FK（自陣、flags 32）52本。FORMAT第9節4・11の正本は前2つの140本で、自陣FKは本集計で同定した拡張。スローイン・GK配球・キックオフは含まない",
        本数の意味="この試合で蹴った回数。チームの担当設定の同定ではない",
        名前="fmlens_metadata.py の選手入り最後のリビジョンを選手IDで結合",
        左右="蹴ったチームの攻撃方向基準（lx+=そのチームの左、境界9.16m）",
        弾道="蹴った次フレームから着地までのボール高さ最大。ロー<0.6m／ミドル0.6〜1.8m／ハイ>1.8m",
        結果の窓="FORMAT.md 第9節11の広い区間（蹴ったフレームから相手の保持が現れる直前まで。こぼれの継続と区間内の再獲得を含み、2回目以降は分母に別に数えない）。シュート／xG／得点は区間開始行のみ",
        xG="シュート単位帰属（第9節1）。得点はシュート種別1",
        対象外="仙台・広島・レオネッサは .fmlens が無いため対象外"),
    diagnostics=diag, team_kind_player=table, kicks=rows)
(BASE / "setpiece-kickers-2026-12-11.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: v for k, v in diag.items()
                  if k not in ("matches", "flags32", "unidentified")},
                 ensure_ascii=False, indent=1))
print("flags32", {k: v for k, v in diag["flags32"].items() if k != "rows"})
for d in diag_matches:
    print(d["date"], d["competition"], d["teams"])
for t in table:
    print(t["team_short"], t["kind"], f'{t["n_matches"]}試合', t["n_kicks"], "本",
          [(p["player"], p["kicks"], p["left_right"], p["delivery"], p["height_class"],
            p["unit_shots"], p["unit_xg"], p["unit_goals"]) for p in t["players"]])

# ------------------------------------------------------------ 図1点
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
    if pathlib.Path(p).exists():
        font_manager.fontManager.addfont(p)
        plt.rcParams["font.family"] = "Noto Sans CJK JP"
        break
order = ["ノジマ", "長野", "新潟", "ベレーザ", "大宮", "セレッソ", "ちふれ", "ジェフ", "浦和"]
colors = ["#1b6b4a", "#c98a2d", "#4a7fb5", "#b5544a", "#7a6bb5", "#888888", "#c2b280", "#5aa3a0"]
fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.6), gridspec_kw=dict(width_ratios=[1.5, 1, 1]))
for ax, kind in zip(axes, ("コーナー", "FK（相手陣）", "FK（自陣）")):
    ts = [next(t for t in table if t["team_short"] == s and t["kind"] == kind) for s in order]
    for yi, t in enumerate(ts):
        x = 0
        for pi, p in enumerate(t["players"]):
            ax.barh(yi, p["kicks"], left=x, height=0.62,
                    color=colors[pi % len(colors)], edgecolor="white")
            label = p["player"].split()[-1].replace("ł", "l") if p["player"] else "?"
            if p["kicks"] >= max(2, max(t2["n_kicks"] for t2 in ts) / 9):
                ax.text(x + p["kicks"] / 2, yi, f'{label}\n{p["kicks"]}',
                        ha="center", va="center", fontsize=7.5, color="white")
            else:
                ax.text(x + p["kicks"] / 2, yi, str(p["kicks"]), ha="center", va="center", fontsize=7.5, color="white")
            x += p["kicks"]
        ax.text(x + 0.3, yi, f'{t["n_kicks"]}本／{t["n_matches"]}試合',
                va="center", fontsize=8.5)
    ax.set_yticks(range(len(order)), order)
    ax.invert_yaxis()
    ax.set_xlabel("この試合で蹴った回数（色＝選手、細い帯の選手名は表を参照）", fontsize=9)
    ax.set_title(f"{kind}を蹴った選手（対戦済み9試合）", fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_xlim(0, max(t["n_kicks"] for t in ts) * 1.28 + 1)
fig.suptitle("セットプレーを実際に蹴った選手 ― 担当設定の同定ではない"
             "（ベレーザ2試合・ノジマ9試合、他は各1試合。仙台・広島・レオネッサは.fmlens無し）",
             fontsize=11.5)
fig.tight_layout(rect=(0, 0, 1, 0.93))
fig.savefig(BASE / "setpiece-kickers-2026-12-11.png", dpi=170)
print("figure done")

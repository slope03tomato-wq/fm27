#!/usr/bin/env python3
"""Q-012 2D新規現象スキャン（選手別、2026-12-11夜、ノエル）。

会議決定7（meetings/2026-12-11.md）: 昼=局面別×ゾーン別、12-10第2弾=
時間帯・スコア別の次として、全選手を同じ物差しで並べ、項目の無い選手・
役割に偏りがあるかを見る。クロスを主指標にしない。4局面＋セットプレー
（セットプレーは記録のみ、候補化しない）。多重比較である（選手×サード×
指標のセルを多数見るため、門を通っても発見標本の差であり、戦術判断の
根拠にしない）。無理に候補を作らない。決定C維持。

=== 結果を見る前に固定した設計（事前固定） ===
物差し: FORMAT.md第9節＋fmlens_metrics.py。座標は第9節18項（試合・
  ピリオドごとにホームGK平均yで向き判定、lx+=そのチームの左、ay+=攻撃
  方向、相手基準へは両軸反転の180度回転。描画は assets/pitch.py の共通
  変換 to_matplotlib_vertical を使い、Kitahara lx>0／Shimabukuro lx<0 を
  機械検算）。スロットは第9節13項の2系統（イベントはチーム内番号で
  GK=0・受け手なし255、フレームは通し番号。定数は fmlens_metrics から
  import し、選手の同定はスロットでなく選手IDで行う）。接触フレームは
  第9節19項（完了+1）。セットプレー除外は第9節4の除外区間方式
  （コーナーflags64／FK flags16から次の保持交代まで）。レーン境界
  9.16／20.16m、5レーン=左ワイド／左ハーフスペース／中央／右ハーフ
  スペース／右ワイド（左右は lx の符号）、サードは縦3分割。時間は90分制。
  保持表示は第9節3の補助物差しであり、本スキャンの「喪失／奪取」は
  保持表示の交代であること（競り合い中は蹴った側に残りうる）を留保に書く。
  xGは本スキャンの指標に入れない（窓の到達・喪失の率が主で、シュート
  本数は記録のみ）。身体の向き3区分は攻撃方向基準45度／135度
  （T-10と同区分。第9節9の進入用45度・ゴール中央基準とは別物）。

(1) 保持: 分母=オープンプレー受領1回（完了パス種別7／完了クロス種別12、
  受け手記録あり、スローイン・FK・コーナーのフラグなし、受領フレームが
  自チームのセットプレー除外区間の外。受領瞬間=完了フレーム+1）。
  選手×サードで並べ、受領時最寄り相手距離帯（3m以内／3m超6m以内／6m超）
  で揃えた「同じサード・同じ距離帯の他の味方の率からの期待値」と比べる。
  指標は10秒以内喪失（保持表示が相手へ移る）と、ファイナルサード到達
  （10秒以内・喪失より前にボールがファイナルサードへ。受領が自陣／
  ミドルサードの回だけ。ファイナルサード受領では定義上当然なので出さない）。
  身体の向き3区分を併記する。Tomoe右ワイド単独（T-10）は主表にしない。
(2) 非保持: 分母=相手受領時に最寄り守備者だった1回（フィールドプレーヤーの
  み。GKが最寄りの回は分母の外に件数を残す）。同じ受領明細の守備側の
  読みであり、(1)と独立した標本ではない。開始レーン5×サード3で揃えた
  期待値と比べ、指標は5秒以内奪取・相手後退（5秒以内にボールが開始より
  5m以上相手自ゴール側へ）・内側レーン進入許容（開始が中央でない回で、
  5秒以内にボールがより内側のレーンへ）。最寄り守備者への帰属は
  「一番近かった」こと自体が場面の選択を含む（遠い最寄りと近い最寄りが
  混ざる）ため、最寄り距離の中央値を必ず併記する。
(3) ポジティブトランジション: 分母=奪取1回（昼スキャンAと同じ定義の
  オープンプレー喪失の鏡像。相手局面終了から2秒以内に始まり、開始3秒
  以内に再開イベントなし）。奪取者の代理=奪取後5秒以内の自チーム最初の
  ボールイベントの選手（無ければ帰属なし）。奪取瞬間に最も近い味方2人の
  距離・向き（フィールドプレーヤー、奪取者代理が分かればその人を除く。
  分からなければボール最寄りの味方を除く）、1本目（最初のパス／クロス）
  が通ったか（種別7／12）、30秒窓のファイナルサード到達とシュート本数。
  F-05（1本目の方向の優劣）は再判定しない。母数はF-05と重なるため、
  ここでの差は新規候補でなく既存項目への材料として扱う（門の
  「既存17件と母数が重ならない」による）。
(4) ネガティブトランジション: 分母=喪失1回（同じ明細の失った側の読み）。
  失った選手の代理=喪失前5秒以内の自チーム最後のボールイベントの選手。
  喪失瞬間にボールより自ゴール側のフィールドプレーヤー人数、5秒後に
  戻った人数（喪失時のボール縦位置の線を固定し、前にいた人のうち5秒後に
  その線より自ゴール側へ戻った人数）、前にいた人の戻りの速さ（5秒間の
  縦移動の平均、m）、相手前進m（5秒以内のボールの最大前進）。
  T-21（中央喪失の代償）を発見標本で再判定しない。母数はT-21と重なる
  ため新規候補にしない（(3)と同じ理由）。
(5) セットプレー: コーナー／FKの蹴り手・受け手の件数を選手別に記録のみ。

候補の門（事前固定）: (a) 分母50回以上、(b) 期待値との差が10ポイント
  以上（率の指標）、(c) ベレーザ2試合を除いても差の向きが残り5ポイント
  以上、(d) 鏡像確認（相手側は選手名でなくポジション群=GK／守備／中盤／
  前線。群はその試合の平均縦位置で機械判定: GKスロット、他は平均ay
  -10m未満=守備、-10〜8m=中盤、8m超=前線。公称配置ではない代理である
  ことを明記）、(e) 既存17件（T-01/02/04、F-05、T-09〜12、F-13/14、
  T-16〜21、F-22）と母数・問いが重ならない、(f) 役割の当然の差
  （GK・前線の喪失率が高い等、サードと距離帯で揃えても残る役割の選択）で
  説明が付くものは候補にせず理由を残す。候補0件でも落とした観点を
  分母と理由つきで全部残す。結果を見てからの切り直しは「事後」と明記。

軽い物差しへの置き換え（事前固定の範囲）: 到達はボールのフレーム座標
  のみで判定し、シュートの弾道除外（第9節5）はエリア到達を指標にしない
  ため不要（ファイナルサード到達はシュート飛行も含む。10秒窓で自陣／
  ミドル受領からシュート飛行だけでファイナルサードへ入る回は境界確認で
  件数を出す）。ポジション群は平均位置の代理（上記）。

出力: night-phenomena-scan-2026-12-11.json（受領・トランジション・
  セットプレーの行明細＋全表）と図1点（.png）。
"""
import bisect, collections, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE)); sys.path.insert(0, str(BASE / "assets"))
sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
import build_cross_ledger as B  # noqa: E402
import fmlens_metrics as FM  # noqa: E402
import pitch as PITCH  # noqa: E402
import importlib.util as _ilu  # noqa: E402
_spec = _ilu.spec_from_file_location("LP", BASE / "long-possession-analysis.py")
LP = _ilu.module_from_spec(_spec); _spec.loader.exec_module(LP)

RESTART = FM.THROW_BIT | FM.FK_BIT | FM.CORNER_BIT | 32
THIRDS = ["自陣サード", "ミドルサード", "ファイナルサード"]


def pct(k, n): return round(100 * k / n, 1) if n else None
def med(xs):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), 2) if xs else None
def lane5(lx):
    if abs(lx) <= 9.16: return "中央"
    s = "左" if lx > 0 else "右"
    return s + ("ハーフスペース" if abs(lx) <= 20.16 else "ワイド")
def lane_rank(lx): return 0 if abs(lx) <= 9.16 else 1 if abs(lx) <= 20.16 else 2
def dist_band(d): return "3m以内" if d <= 3 else "3m超6m以内" if d <= 6 else "6m超"
def facing3(deg):
    return "不明" if deg is None else "前向き" if deg <= 45 else "横向き" if deg <= 135 else "後ろ向き"


class Match:
    def __init__(self, m, id2name):
        raw, events = B.parse(m["path"])
        raw = [f for f in raw if f["period"] < 3]
        B.ORIENT.clear()
        for period in (1, 2):
            ys = [p[5] for f in raw[::200] if f["period"] == period
                  for p in f["players"] if p[0] == 0 and p[4]]
            if ys: B.ORIENT[period] = -1 if sum(ys) / len(ys) > 0 else 1
        self.orient = dict(B.ORIENT); self.m = m
        self.noj = m["nojima"]; self.opp = "away" if self.noj == "home" else "home"
        self.sign = 1 if self.noj == "home" else -1
        self.beleza = m["date"] in FM.BELEZA_DATES
        self.halfL = raw[-1]["halfL"] or 50.325
        slot_names = B.player_names() if m["date"] == "2029-10-24" else {}
        self.frames = []
        for f in raw:
            pos = {}
            for p in f["players"]:
                if slot_names and p[0] in slot_names and p[1]:
                    id2name[p[1]] = slot_names[p[0]]
                if p[4] and p[1]:
                    lx, ay = self.conv(f["period"], p[3], p[5])
                    pos[p[1]] = dict(lx=lx, ay=ay, team=p[2], slot=p[0],
                                     ang=p[6] if len(p) > 6 else 361)
            blx, bay = self.conv(f["period"], f["ballX"] / 100, f["ballY"] / 100)
            self.frames.append(dict(tick=f["tick"], dt=f["displayTick"], per=f["period"],
                                    poss=f["possession"], blx=blx, bay=bay, pos=pos))
        by_tick = {f["tick"]: i for i, f in enumerate(self.frames)}
        self.by_tick = by_tick
        for e in events: e["_i"] = by_tick.get(e["tick"])
        self.events = sorted((e for e in events if e["_i"] is not None),
                             key=lambda e: (e["_i"], e["tick"]))
        self.ev_i = [e["_i"] for e in self.events]
        self.clock = [0]
        for k in range(1, len(self.frames)):
            d = self.frames[k]["dt"] - self.frames[k - 1]["dt"]
            self.clock.append(self.clock[-1] + (d if d > 0 else 0))
        self.seqs = {t: LP.seq_indices(self.frames, t) for t in ("home", "away")}
        self.sp = {t: FM.setpiece_exclusion_intervals(
            self.frames, t, [e for e in self.events if e["team"] == t])
            for t in ("home", "away")}
        # ポジション群の代理: 試合内の平均縦位置（自チーム基準）
        acc = collections.defaultdict(list); slots = {}
        for f in self.frames[::100]:
            for pid, p in f["pos"].items():
                s = 1 if p["team"] == self.noj else -1
                acc[pid].append(s * p["ay"]); slots[pid] = (p["team"], p["slot"])
        self.group = {}
        for pid, ys in acc.items():
            team, slot = slots[pid]; a = sum(ys) / len(ys)
            self.group[pid] = ("GK" if slot == FM.frame_gk_slot(team)
                               else "守備" if a < -10 else "中盤" if a <= 8 else "前線")

    def conv(self, period, x, y):
        B.ORIENT.clear(); B.ORIENT.update(self.orient)
        lx, ay = B.norm(period, x, y)
        return self.sign * lx, self.sign * ay

    def s_of(self, team): return 1 if team == self.noj else -1

    def facing_deg(self, per, ang, team):
        """攻撃方向（自チーム基準+ay）との角度。angle=ファイル座標0度+y・時計回り。"""
        if ang is None or ang >= 361: return None
        s = self.orient.get(per, -1 if per == 1 else 1)
        vx = self.sign * -s * math.sin(math.radians(ang))   # ノジマ基準
        vy = self.sign * s * math.cos(math.radians(ang))
        if team != self.noj: vx, vy = -vx, -vy
        return round(math.degrees(math.acos(max(-1, min(1, vy)))), 1)

    def frame_after(self, i, sec):
        F = self.frames
        j = min(bisect.bisect_right(self.clock, self.clock[i] + sec * 4) - 1, len(F) - 1)
        while j > i and F[j]["per"] != F[i]["per"]: j -= 1
        return max(i, j)

    def frame_before(self, i, sec):
        F = self.frames
        j = bisect.bisect_left(self.clock, self.clock[i] - sec * 4)
        while j < i and F[j]["per"] != F[i]["per"]: j += 1
        return min(i, j)

    def events_in(self, a, b):
        return self.events[bisect.bisect_left(self.ev_i, a):bisect.bisect_right(self.ev_i, b)]

    def in_sp(self, team, i):
        return any(lo <= i <= hi for lo, hi, _, _ in self.sp[team])


def receptions(M, id2name, diag):
    rows = []
    for e in M.events:
        if e["eventType"] not in (7, 12) or e["receiverSlot"] == FM.EVENT_NO_RECEIVER:
            continue
        if e["flags"] & (FM.THROW_BIT | FM.FK_BIT | FM.CORNER_BIT):
            diag["受領_再開フラグ除外"] += 1; continue
        ci = M.by_tick.get(e.get("completionTick"))
        if ci is None or ci < e["_i"]:
            diag["受領_完了フレーム不明"] += 1; continue
        i = min(ci + 1, len(M.frames) - 1)          # 第9節19項: 接触は完了+1
        if M.frames[i]["per"] != M.frames[e["_i"]]["per"]:
            diag["受領_ピリオド跨ぎ"] += 1; continue
        team = e["team"]; other = "away" if team == "home" else "home"
        if M.in_sp(team, i):
            diag["受領_セットプレー除外区間"] += 1; continue
        f = M.frames[i]; s = M.s_of(team)
        rp = f["pos"].get(e["receiverId"])
        if rp is None:
            diag["受領_受け手フレーム不在"] += 1; continue
        lx, ay = s * rp["lx"], s * rp["ay"]
        defs = [(math.hypot(p["lx"] - rp["lx"], p["ay"] - rp["ay"]), pid, p)
                for pid, p in f["pos"].items() if p["team"] == other]
        defs.sort(key=lambda x: x[0])
        field = [d for d in defs if d[2]["slot"] != FM.frame_gk_slot(other)]
        if defs and defs[0][2]["slot"] == FM.frame_gk_slot(other):
            diag["非保持_GKが最寄り"] += 1
        nd = field[0] if field else (None, None, None)
        # 窓: 10秒（喪失・到達）と5秒（奪取・後退・内側）
        out = {}
        for sec in (5, 10):
            j = M.frame_after(i, sec); loss = None; coords = []
            for k in range(i, j + 1):
                if M.frames[k]["poss"] == other:
                    loss = k; break
                coords.append((s * M.frames[k]["blx"], s * M.frames[k]["bay"]))
            out[sec] = (loss, coords)
        loss10, c10 = out[10]; loss5, c5 = out[5]
        shots10 = [x for x in M.events_in(i, M.frame_after(i, 10))
                   if x["team"] == team and x["eventType"] in FM.SHOT_TYPES]
        rows.append(dict(
            date=M.m["date"], opponent=M.m["opponent"], beleza=M.beleza,
            side="ノジマ" if team == M.noj else "相手",
            minute=round(f["dt"] / 240, 1), type=e["eventType"],
            receiver_id=e["receiverId"], receiver=id2name.get(e["receiverId"], ""),
            receiver_group=M.group.get(e["receiverId"], "不明"),
            passer_id=e["playerId"], passer=id2name.get(e["playerId"], ""),
            lx=round(lx, 2), ay=round(ay, 2), third=FM.third_of(ay, M.halfL),
            lane5=lane5(lx), nearest_def_m=round(defs[0][0], 2) if defs else None,
            nearest_band=dist_band(defs[0][0]) if defs else None,
            facing_deg=M.facing_deg(f["per"], rp["ang"], team),
            defender_id=nd[1], defender=id2name.get(nd[1], "") if nd[1] else "",
            defender_group=M.group.get(nd[1], "不明") if nd[1] else None,
            defender_m=round(nd[0], 2) if nd[0] is not None else None,
            loss_10s=loss10 is not None,
            loss_sec=round((M.clock[loss10] - M.clock[i]) / 4, 2) if loss10 else None,
            final_10s=any(y > M.halfL / 3 for _, y in c10),
            shot_10s=len(shots10),
            regain_5s=loss5 is not None,
            retreat_5s=bool(c5) and min(y for _, y in c5) <= ay - 5,
            inner_5s=bool(c5) and min(lane_rank(x) for x, _ in c5) < lane_rank(lx),
            ball_max_ay_5s=round(max((y for _, y in c5), default=ay), 2)))
        rows[-1]["facing"] = facing3(rows[-1]["facing_deg"])
    return rows


def transitions(M, id2name):
    """オープンプレー喪失1回=1行（失った側と奪った側の両方を同じ行に）。"""
    rows = []
    for loser in ("home", "away"):
        gainer = "away" if loser == "home" else "home"
        F = M.frames; sl, sg = M.s_of(loser), M.s_of(gainer)
        for a, b in M.seqs[gainer]:
            prev = [(x, y) for x, y in M.seqs[loser] if y < a and F[y]["per"] == F[a]["per"]]
            if not prev or (M.clock[a] - M.clock[prev[-1][1]]) / 4 > 2: continue
            if any(e["flags"] & RESTART for e in M.events_in(a, M.frame_after(a, 3))): continue
            f = F[a]
            # 奪取者・失った選手の代理
            ev_after = [e for e in M.events_in(a, M.frame_after(a, 5))
                        if e["team"] == gainer and e["eventType"] in FM.BALL_TYPES]
            ev_before = [e for e in M.events_in(M.frame_before(a, 5), a)
                         if e["team"] == loser and e["eventType"] in FM.BALL_TYPES]
            gid = ev_after[0]["playerId"] if ev_after else None
            lid = ev_before[-1]["playerId"] if ev_before else None
            mates = sorted((math.hypot(p["lx"] - f["blx"], p["ay"] - f["bay"]), pid, p)
                           for pid, p in f["pos"].items()
                           if p["team"] == gainer and p["slot"] != FM.frame_gk_slot(gainer))
            excl = gid if gid in f["pos"] else (mates[0][1] if mates else None)
            sup = [x for x in mates if x[1] != excl][:2]
            first = next((e for e in M.events_in(a, M.frame_after(a, 10))
                          if e["team"] == gainer
                          and e["eventType"] in FM.PASS_TYPES + FM.CROSS_TYPES), None)
            j30 = M.frame_after(a, 30); coords = []
            for k in range(a, j30 + 1):
                if F[k]["poss"] == loser: break
                coords.append((sg * F[k]["blx"], sg * F[k]["bay"]))
            # 失った側の戻り（喪失時のボール縦位置の線を固定）
            ball_ay_l = sl * f["bay"]
            lp0 = {pid: sl * p["ay"] for pid, p in f["pos"].items()
                   if p["team"] == loser and p["slot"] != FM.frame_gk_slot(loser)}
            f5 = F[M.frame_after(a, 5)]
            lp5 = {pid: sl * p["ay"] for pid, p in f5["pos"].items() if pid in lp0}
            ahead = [pid for pid, y in lp0.items() if y > ball_ay_l]
            c5 = [(sg * F[k]["blx"], sg * F[k]["bay"]) for k in range(a, M.frame_after(a, 5) + 1)]
            rows.append(dict(
                date=M.m["date"], opponent=M.m["opponent"], beleza=M.beleza,
                loser_side="ノジマ" if loser == M.noj else "相手",
                minute=round(f["dt"] / 240, 1),
                lx_loser=round(sl * f["blx"], 2), ay_loser=round(ball_ay_l, 2),
                third_loser=FM.third_of(ball_ay_l, M.halfL), lane5_loser=lane5(sl * f["blx"]),
                gainer_id=gid, gainer=id2name.get(gid, "") if gid else "",
                gainer_group=M.group.get(gid, "不明") if gid else None,
                loser_id=lid, loser=id2name.get(lid, "") if lid else "",
                loser_group=M.group.get(lid, "不明") if lid else None,
                support1_m=round(sup[0][0], 2) if sup else None,
                support2_m=round(sup[1][0], 2) if len(sup) > 1 else None,
                support1_facing=facing3(M.facing_deg(f["per"], sup[0][2]["ang"], gainer)) if sup else None,
                support2_facing=facing3(M.facing_deg(f["per"], sup[1][2]["ang"], gainer)) if len(sup) > 1 else None,
                first_type=first["eventType"] if first else None,
                first_completed=(first["eventType"] in (7, 12)) if first else None,
                final_30s=any(y > M.halfL / 3 for _, y in coords),
                shots_30s=sum(1 for e in M.events_in(a, j30)
                              if e["team"] == gainer and e["eventType"] in FM.SHOT_TYPES),
                goal_side_n=sum(1 for y in lp0.values() if y <= ball_ay_l),
                ahead_n=len(ahead),
                returned_n=sum(1 for pid in ahead if lp5.get(pid, 99) <= ball_ay_l),
                return_m_mean=round(st.mean([lp0[p] - lp5[p] for p in ahead if p in lp5]), 2)
                if any(p in lp5 for p in ahead) else None,
                opp_advance_5s_m=round(max(y for _, y in c5) - sg * f["bay"], 2) if c5 else None))
    return rows


def expected_diff(rows, key_player, metric, strata, subset=lambda r: True):
    """選手ごとに、同じ層の他の選手の率からの期待値との差（ポイント）。"""
    rows = [r for r in rows if subset(r) and r.get(metric) is not None and r.get(key_player)]
    by = collections.defaultdict(list)
    for r in rows: by[r[key_player]].append(r)
    out = []
    for name, rs in sorted(by.items()):
        def calc(sub, pool):
            if not sub: return None
            agg=collections.defaultdict(lambda:[0,0]); own=collections.defaultdict(lambda:[0,0])
            for x in pool:
                k=tuple(x[q] for q in strata); agg[k][0]+=bool(x[metric]); agg[k][1]+=1
                if x[key_player]==name: own[k][0]+=bool(x[metric]); own[k][1]+=1
            exp=0.0; usable=0
            for r in sub:
                k=tuple(r[q] for q in strata); a,b=agg[k][0]-own[k][0],agg[k][1]-own[k][1]
                if b: exp+=a/b; usable+=1
            k=sum(bool(r[metric]) for r in sub)
            return dict(n=len(sub), k=k, pct=pct(k,len(sub)), usable=usable,
                        expected_k=round(exp,1),
                        diff_pp=round(100*(k-exp)/len(sub),1) if usable==len(sub) else None)
        out.append(dict(player=name, all=calc(rs, rows),
                        no_beleza=calc([r for r in rs if not r["beleza"]], [r for r in rows if not r["beleza"]]),
                        facing=dict(collections.Counter(r.get("facing") for r in rs)),
                        nearest_med_m=med([r.get("nearest_def_m") for r in rs]),
                        defender_med_m=med([r.get("defender_m") for r in rs])))
    return out


def main():
    id2name, rec, tr, sp_rows = {}, [], [], []
    diag = collections.Counter(); matches = []
    ms = B.collect_matches()
    ms = sorted(ms, key=lambda m: m["date"] != "2029-10-24")  # 名前台帳のある浦和戦を先に
    for m in ms:
        M = Match(m, id2name)
        matches.append(dict(date=m["date"], opponent=m["opponent"], nojima=M.noj, beleza=M.beleza))
        rec += receptions(M, id2name, diag); tr += transitions(M, id2name)
        for e in M.events:
            if e["flags"] & (FM.CORNER_BIT | FM.FK_BIT):
                sp_rows.append(dict(date=m["date"], beleza=M.beleza,
                                    side="ノジマ" if e["team"] == M.noj else "相手",
                                    kind="コーナー" if e["flags"] & FM.CORNER_BIT else "FK",
                                    type=e["eventType"], player=id2name.get(e["playerId"], ""),
                                    player_id=e["playerId"],
                                    receiver=id2name.get(e["receiverId"], ""),
                                    group=M.group.get(e["playerId"], "不明")))
        print(m["date"], m["opponent"], len(rec), len(tr), flush=True)
    for r in rec:  # 浦和戦で後から分かった名前は無い（先に処理済み）が念のため
        r["receiver"] = r["receiver"] or id2name.get(r["receiver_id"], "")
        r["defender"] = r["defender"] or (id2name.get(r["defender_id"], "") if r["defender_id"] else "")
    noj = [r for r in rec if r["side"] == "ノジマ"]
    opp = [r for r in rec if r["side"] == "相手"]
    tables = {}
    # (1) 保持 選手×サード
    tables["保持_喪失10秒_選手xサード"] = {
        t: expected_diff(noj, "receiver", "loss_10s", ["third", "nearest_band"],
                         lambda r, t=t: r["third"] == t) for t in THIRDS}
    tables["保持_ファイナル到達10秒_選手xサード"] = {
        t: expected_diff(noj, "receiver", "final_10s", ["third", "nearest_band"],
                         lambda r, t=t: r["third"] == t) for t in THIRDS[:2]}
    # (2) 非保持（相手受領の守備側）レーン5×サード3で標準化
    for met, lab, sub in (("regain_5s", "5秒以内奪取", lambda r: True),
                          ("retreat_5s", "相手後退5m以上", lambda r: True),
                          ("inner_5s", "内側レーン進入許容", lambda r: r["lane5"] != "中央")):
        tables[f"非保持_{lab}"] = expected_diff(opp, "defender", met, ["lane5", "third"], sub)
    # 鏡像: ポジション群（両チーム同じ表）
    def group_table(rows, who, metric, subset=lambda r: True):
        out = {}
        for g in ("GK", "守備", "中盤", "前線", "不明"):
            rs = [r for r in rows if subset(r) and r.get(who) == g and r.get(metric) is not None]
            if rs: out[g] = dict(n=len(rs), k=sum(bool(r[metric]) for r in rs),
                                 pct=pct(sum(bool(r[metric]) for r in rs), len(rs)))
        return out
    tables["鏡像_受領群別"] = {
        side: {t: dict(喪失10秒=group_table(rs, "receiver_group", "loss_10s", lambda r, t=t: r["third"] == t),
                       到達10秒=group_table(rs, "receiver_group", "final_10s", lambda r, t=t: r["third"] == t))
               for t in THIRDS}
        for side, rs in (("ノジマ", noj), ("相手", opp))}
    tables["鏡像_守備群別"] = {
        "ノジマ守備（相手受領）": {m: group_table(opp, "defender_group", m)
                                    for m in ("regain_5s", "retreat_5s", "inner_5s")},
        "相手守備（ノジマ受領）": {m: group_table(noj, "defender_group", m)
                                    for m in ("regain_5s", "retreat_5s", "inner_5s")}}
    # (3)(4) トランジション
    def tr_table(rows, who):
        by = collections.defaultdict(list)
        for r in rows:
            if r.get(who): by[r[who]].append(r)
        return [dict(player=n, n=len(rs),
                     first_completed=dict(k=sum(bool(r["first_completed"]) for r in rs if r["first_completed"] is not None),
                                          n=sum(r["first_completed"] is not None for r in rs)),
                     final_30s=pct(sum(r["final_30s"] for r in rs), len(rs)),
                     support1_med=med([r["support1_m"] for r in rs]),
                     goal_side_med=med([r["goal_side_n"] for r in rs]),
                     returned_med=med([r["returned_n"] for r in rs]),
                     opp_advance_med=med([r["opp_advance_5s_m"] for r in rs]))
                for n, rs in sorted(by.items())]
    gain_noj = [r for r in tr if r["loser_side"] == "相手"]
    loss_noj = [r for r in tr if r["loser_side"] == "ノジマ"]
    tables["ポジティブ_奪取者代理別"] = tr_table(gain_noj, "gainer")
    tables["ネガティブ_失った選手代理別"] = tr_table(loss_noj, "loser")
    def cond(rows, fn, lab):
        a = [r for r in rows if fn(r) is True]; b = [r for r in rows if fn(r) is False]
        f = lambda rs: dict(n=len(rs), final_30s=pct(sum(r["final_30s"] for r in rs), len(rs)),
                            shots=sum(r["shots_30s"] for r in rs),
                            first_ok=pct(sum(bool(r["first_completed"]) for r in rs if r["first_completed"] is not None),
                                         sum(r["first_completed"] is not None for r in rs)),
                            opp_advance_med=med([r["opp_advance_5s_m"] for r in rs]))
        return {lab + "_該当": f(a), lab + "_非該当": f(b)}
    tables["トランジション条件"] = dict(
        ノジマ奪取_最寄り味方10m以内=cond(gain_noj, lambda r: None if r["support1_m"] is None else r["support1_m"] <= 10, "10m以内"),
        相手奪取_最寄り味方10m以内=cond(loss_noj, lambda r: None if r["support1_m"] is None else r["support1_m"] <= 10, "10m以内"),
        ノジマ喪失_自ゴール側5人以上=cond(loss_noj, lambda r: r["goal_side_n"] >= 5, "5人以上"),
        相手喪失_自ゴール側5人以上=cond(gain_noj, lambda r: r["goal_side_n"] >= 5, "5人以上"))
    tables["セットプレー記録のみ"] = dict(
        ノジマ蹴り手=dict(collections.Counter((r["kind"], r["player"] or "不明")
                                               for r in sp_rows if r["side"] == "ノジマ")),
        件数=dict(collections.Counter((r["side"], r["kind"]) for r in sp_rows)))
    tables["セットプレー記録のみ"] = json.loads(json.dumps(
        tables["セットプレー記録のみ"], default=str, ensure_ascii=False)) \
        if False else {k: {str(a): b for a, b in v.items()}
                       for k, v in tables["セットプレー記録のみ"].items()}
    # 項目の無い選手・役割の偏り: 受領件数の全選手一覧
    cnt = collections.Counter(r["receiver"] or f"ID{r['receiver_id']}" for r in noj)
    tables["ノジマ受領件数_全選手"] = dict(cnt.most_common())
    diag_out = dict(diag)
    diag_out.update(受領_ノジマ=len(noj), 受領_相手=len(opp),
                    受領_名前不明_ノジマ=sum(1 for r in noj if not r["receiver"]),
                    喪失_ノジマ=len(loss_noj), 喪失_相手=len(gain_noj),
                    奪取者代理なし_ノジマ=sum(1 for r in gain_noj if not r["gainer_id"]),
                    失った選手代理なし_ノジマ=sum(1 for r in loss_noj if not r["loser_id"]),
                    到達にシュート飛行が混ざりうる回_ミドル以下で到達かつ10秒内シュートあり=
                    sum(1 for r in noj if r["third"] != "ファイナルサード" and r["final_10s"] and r["shot_10s"]))
    out = dict(matches=sorted(matches, key=lambda x: x["date"]), diag=diag_out,
               tables=tables, receptions=rec, transitions=tr, setpieces=sp_rows)
    (BASE / "night-phenomena-scan-2026-12-11.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1))
    print(json.dumps(diag_out, ensure_ascii=False, indent=1))
    make_figure(noj, tables)
    # 門の機械スクリーニング（判定は考察側。ここは分母50以上・差8ポイント以上を全部出す）
    print("\n--- 分母50以上・|差|8ポイント以上のセル全部 ---")
    def walk(name, v):
        if isinstance(v, list):
            for x in v:
                if isinstance(x, dict) and x.get("all") and x["all"]["n"] >= 50 \
                        and x["all"]["diff_pp"] is not None and abs(x["all"]["diff_pp"]) >= 8:
                    print(name, x["player"], x["all"], "ベレーザ除外", x["no_beleza"],
                          "最寄り中央値", x["nearest_med_m"], x["defender_med_m"], x["facing"])
        elif isinstance(v, dict):
            for k, x in v.items(): walk(f"{name}/{k}", x)
    walk("", tables)


def make_figure(noj, tables):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
        if pathlib.Path(p).exists():
            font_manager.fontManager.addfont(p)
            plt.rcParams["font.family"] = "Noto Sans CJK JP"
    by = collections.defaultdict(list)
    for r in noj:
        if r["receiver"]: by[r["receiver"]].append(r)
    by = {n: rs for n, rs in by.items() if len(rs) >= 50}
    lx_by = {n: st.mean([r["lx"] for r in rs]) for n, rs in by.items()}
    chk = PITCH.check_known_sides(lx_by)
    print("左右検算", chk, {k: round(v, 1) for k, v in lx_by.items()
                            if "Kitahara" in k or "Shimabukuro" in k})
    fig, axes = plt.subplots(1, 2, figsize=(12, 7), gridspec_kw=dict(width_ratios=[1, 1.25]))
    ax = axes[0]
    ax.add_patch(plt.Rectangle((-34.3, -50.3), 68.6, 100.6, fill=False))
    for y in (-50.3 / 3, 50.3 / 3): ax.axhline(y, color="#999", lw=.8, ls="--")
    for x in (-20.16, -9.16, 9.16, 20.16): ax.axvline(x, color="#ccc", lw=.6, ls=":")
    for n, rs in by.items():
        lx, ay = st.mean([r["lx"] for r in rs]), st.mean([r["ay"] for r in rs])
        X, Y = PITCH.to_matplotlib_vertical(lx, ay)
        ax.scatter([X], [Y], s=len(rs) / 2, alpha=.65)
        ax.annotate(f"{n.split()[-1].replace('ł','l')}\n{len(rs)}回", (X, Y), fontsize=7.5, ha="center", va="center")
    ax.set_xlim(-38, 38); ax.set_ylim(-55, 58); ax.set_aspect("equal")
    ax.set_title("オープンプレー受領の平均位置（50回以上の選手）\n攻撃↑／画面左=ノジマの左", fontsize=11)
    ax.set_xlabel("横位置 m（画面）"); ax.set_ylabel("縦位置 m")
    # 右: ミドルサード受領の10秒以内喪失、期待値との差
    ax = axes[1]
    rows = [x for x in tables["保持_喪失10秒_選手xサード"]["ミドルサード"]
            if x["all"]["n"] >= 50 and x["all"]["diff_pp"] is not None]
    rows.sort(key=lambda x: x["all"]["diff_pp"])
    ax.barh([f"{x['player'].split()[-1].replace('ł','l')}（{x['all']['k']}/{x['all']['n']}回）" for x in rows],
            [x["all"]["diff_pp"] for x in rows],
            color=["#c0392b" if x["all"]["diff_pp"] > 0 else "#2471a3" for x in rows])
    ax.axvline(0, color="k", lw=.8)
    for x in (-10, 10): ax.axvline(x, color="#999", ls="--", lw=.8)
    ax.set_xlabel("10秒以内喪失率 − 同じサード・最寄り相手距離帯の他の味方からの期待値（ポイント）")
    ax.set_title("ミドルサード受領: 揃えた後の喪失の差\n破線=候補の門±10ポイント（多重比較）", fontsize=11)
    fig.tight_layout()
    fig.savefig(BASE / "night-phenomena-scan-2026-12-11.png", dpi=160)


if __name__ == "__main__":
    main()

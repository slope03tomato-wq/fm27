# -*- coding: utf-8 -*-
"""INAC神戸戦（2029-11-21・ホーム・0-1）試合後検証集計（Q-1371、ノエル）。

台本 scouting-script.md §8（失敗連鎖3本）・§9（検証ポイントV1〜V5）の
定義どおりに、新形式 replay JSON（アーカイブ2.18変換）から集計する。
物差しは FORMAT.md 第9節（レーン境界 |lx|<=9.16中央／<=20.16ハーフスペース、
弾道 ロー<0.6m／ミドル0.6〜1.8m／ハイ>1.8m、左右は lx+＝そのチームの左、
相手基準は両軸反転）。

導出の方法:
- パス = 保持者A → ボール飛行（保持者なし）→ 保持者B の連鎖で機械抽出する。
  同チームなら完了パス。公式スタッツ（inac-player-stats-final.csv の
  passes／passesCompleted、チームJSON）と突き合わせて較正結果を出す。
- シュート = 速度12m/s以上の飛行で、軌跡の射影がゴール枠付近を通るもの。
  公式のシュート本数（ノジマ7／INAC12）と得点イベント（dt=7321）で較正する。
- プログレッシブパス = 完了パスの前進量で判定する。主定義は Wyscout 式
  （kitahara-progressive-pass-analysis.py の主定義）、感度として FM近似式
  （同ファイルの感度1）も併記する。FM公式の progressivePasses（選手CSV）と
  全試合合計で較正する。V2の見出し数値は FM公式値（選手CSV）を使う。
- シュート単位の xG は replay にも選手CSV（合計のみ）にも無い。決定機
  （xG 0.15以上）の要否が絡む条件は、選手別 xG 合計と本数から言える範囲だけ
  判定し、言えない部分は「測れない＋理由」として出す。0では埋めない。

出力: postmatch-verification.json（明細全部）と postmatch-verification.md
（数値サマリ。V1・V2・V4 の最終判定はルチルの独立判定を経るため、
本スクリプトは条件ごとの実測値と閾値の対照までを出し、支持／反証の
結論ラベルは V3・V5・連鎖以外には付けない）。
"""
import csv
import json
import math
import pathlib

BASE = pathlib.Path(__file__).resolve().parent
FILES = BASE.parents[1]  # files/
REPLAY = FILES / "data/2029-30/fmlens/replay-2029-11-21-inac.json"
PCSV = BASE / "inac-player-stats-final.csv"
TJSON = BASE / "inac-team-stats-final.json"

HALF_L = 53.0      # m（meta halfL）
HALF_W = 35.5      # m（meta halfW）
TPS = 4            # ticks per second
LANE_C = 9.16
LANE_H = 20.16
THIRD = HALF_L / 3.0
BOX_X = 20.16      # ペナルティエリア幅の半分（概ね 40.32m/2）
BOX_Y = 16.5       # ゴールラインからペナルティエリアの深さ

# ---------------------------------------------------------------- 読み込み
D = json.loads(REPLAY.read_text())
META = D["meta"]
FR = D["frames"]
N = len(FR["dt"])
PLAYERS = {p["id"]: p for p in D["players"]}
PSTATS = {}
with PCSV.open() as f:
    for r in csv.DictReader(f):
        PSTATS[int(r["player_id"])] = r
TSTATS = json.loads(TJSON.read_text())

DT = FR["dt"]
PER = FR["per"]
HOLDER = FR["holder"]
BALL = FR["ball"]
IDX = FR["idx"]
POS = FR["pos"]
POSS = FR["poss"]

# ピリオド境界（dt はピリオドごとに相対化する）
P_START = {}
for i, p in enumerate(PER):
    if p not in P_START:
        P_START[p] = DT[i]
P_END = {}
for i, p in enumerate(PER):
    P_END[p] = DT[i]


def minute(i):
    """試合時計（分）。前半は 0 起点、後半は 45 起点。"""
    p = PER[i]
    rel = (DT[i] - P_START[p]) / TPS / 60.0
    return rel if p == 1 else 45.0 + rel


TOTAL_MIN = sum((P_END[p] - P_START[p]) / TPS / 60.0 for p in (1, 2))

# 攻撃方向: focus=ノジマ。period1 の攻撃先サインは meta dirP1、period2 は逆
# （segment_match.py の描画側流儀、全26ゴール実測で検証済みの規則）。
DIRP1 = META["dirP1"]


def sgn_nojima(i):
    return DIRP1 if PER[i] == 1 else -DIRP1


def to_team(x_cm, y_cm, i, team):
    """生座標(cm) → そのチームの攻撃座標 (lx, ay) [m]。lx+ = そのチームの左。"""
    s = sgn_nojima(i)
    ay_n = s * (y_cm / 100.0)
    lx_n = -s * (x_cm / 100.0)
    if team == "home":
        return lx_n, ay_n
    return -lx_n, -ay_n


# 【重要・実測で確定】frames.holder と frames.idx の値は「エンティティ番号」
# = players リストの並び順（slot フィールド順）の 0..31 であり、players の
# "slot" フィールドの値そのものではない。検証: 得点場面（dt=7321）で
# idx に立つ22エンティティが両チームの先発22人と一致し、ボールに触れた
# エンティティ26 = 並び順で Ueno（得点者と一致）、その直前の保持
# エンティティ23 = Taranto（公式アシストと一致）になるのはこの対応だけ。
ENT = sorted(D["players"], key=lambda p: p["slot"])
PID2ENT = {p["id"]: e for e, p in enumerate(ENT)}


def holder_pid(i):
    h = HOLDER[i]
    if h is None or h < 0:
        return None
    return ENT[h]["id"]


def team_of(pid):
    return PLAYERS[pid]["team"]


def name_of(pid):
    return PLAYERS[pid]["name"]


def ball_team_xy(i, team):
    b = BALL[i]
    return to_team(b[0], b[1], i, team)


def player_team_xy(i, pid, team):
    ent = PID2ENT[pid]
    ids = IDX[i]
    if ent not in ids:
        return None
    x, y = POS[i][ids.index(ent)]
    return to_team(x, y, i, team)


# ------------------------------------------------------------ 左右の検証
def lane_check():
    """DL/DR の実測 x 位置で lx の符号規約を裏取りする（period 1）。"""
    out = {}
    checks = [("home", "Nonoka Nagao", "Aki Kiryu"),
              ("away", "Rei Kitamura", "Fukina Mizuno")]
    inv = {p["name"]: pid for pid, p in PLAYERS.items()}
    for team, dl, dr in checks:
        res = {}
        for nm in (dl, dr):
            pid = inv[nm]
            xs = []
            for i in range(N):
                if PER[i] != 1:
                    continue
                xy = player_team_xy(i, pid, team)
                if xy:
                    xs.append(xy[0])
            res[nm] = round(sum(xs) / len(xs), 2) if xs else None
        out[team] = res
    return out


# ------------------------------------------------------------ パス導出
def derive_flights():
    """保持者ランと飛行区間から、パス試行（完了/未完了）を機械抽出する。"""
    runs = []  # (pid, start_i, end_i)
    i = 0
    while i < N:
        pid = holder_pid(i)
        if pid is None:
            i += 1
            continue
        j = i
        while j + 1 < N and holder_pid(j + 1) == pid and PER[j + 1] == PER[i]:
            j += 1
        runs.append((pid, i, j))
        i = j + 1
    passes = []
    restarts = []
    for k in range(len(runs) - 1):
        a_pid, a_s, a_e = runs[k]
        b_pid, b_s, b_e = runs[k + 1]
        if PER[a_e] != PER[b_s] or a_pid == b_pid:
            continue
        gap = b_s - a_e - 1
        dur_s = max(gap, 0) / TPS
        sx, sy, _ = BALL[a_e]
        ex, ey, _ = BALL[b_s]
        disp = math.hypot(ex - sx, ey - sy) / 100.0
        # 変位2.5m未満の微小な受け渡しはタッチ・競り合いであってパスにしない
        if gap > 0 and disp < 2.5:
            continue
        maxz = max(BALL[t][2] for t in range(a_e, b_s + 1)) / 100.0
        rec = {
            "kicker": a_pid, "receiver": b_pid,
            "team": team_of(a_pid),
            "completed": team_of(b_pid) == team_of(a_pid),
            "i_start": a_e, "i_end": b_s,
            "minute": round(minute(a_e), 2), "period": PER[a_e],
            "dur_s": round(dur_s, 2), "max_height_m": round(maxz, 2),
            "disp_m": round(disp, 1),
            "start_xy": [sx / 100.0, sy / 100.0], "end_xy": [ex / 100.0, ey / 100.0],
        }
        if dur_s <= 5.0:
            passes.append(rec)
        else:
            restarts.append(rec)
    return runs, passes, restarts


RUNS, PASSES, RESTARTS = derive_flights()
PASS_BY_END = {p["i_end"]: p for p in PASSES}
PASS_BY_START_AFTER = {}
for p in PASSES:
    PASS_BY_START_AFTER.setdefault(p["receiver"], []).append(p)


def pass_team_coords(p):
    i = p["i_start"]
    slx, say = to_team(p["start_xy"][0] * 100, p["start_xy"][1] * 100, i, p["team"])
    elx, eay = to_team(p["end_xy"][0] * 100, p["end_xy"][1] * 100, i, p["team"])
    return (slx, say), (elx, eay)


def is_progressive_wyscout(p):
    (slx, say), (elx, eay) = pass_team_coords(p)
    gain = eay - say
    if say < 0 and eay < 0:
        return gain >= 30.0
    if say < 0 <= eay:
        return gain >= 15.0
    return gain >= 10.0


def is_progressive_fm_approx(p):
    (slx, say), (elx, eay) = pass_team_coords(p)
    gain = eay - say
    if say < -THIRD:
        return gain >= 25.0
    if say < THIRD:
        return gain >= 15.0
    return gain >= 10.0


# ------------------------------------------------------------ シュート導出
def derive_shots(passes):
    """パスでない飛行（保持者のいない速い飛行）からシュートを抽出する。
    パスとして抽出された飛行は除き、残りの飛行で速度12m/s以上・
    ゴール方向への射影が枠付近を通るものをシュートとする。"""
    pass_flights = {(p["i_start"], p["i_end"]) for p in passes}
    shots = []
    i = 0
    # 保持者なし区間を列挙
    segs = []
    while i < N:
        if holder_pid(i) is None:
            j = i
            while j + 1 < N and holder_pid(j + 1) is None and PER[j + 1] == PER[i]:
                j += 1
            segs.append((i, j))
            i = j + 1
        else:
            i += 1
    for (s, e) in segs:
        if s == 0:
            continue
        prev_pid = holder_pid(s - 1)
        if prev_pid is None:
            continue
        # 飛行が長い区間（得点後の静止など）は最初の4秒だけを飛行として見る
        we = min(e, s + 4 * TPS)
        next_pid = holder_pid(e + 1) if (e + 1 < N and (e - s) <= 4 * TPS) else None
        dur = (we - s + 1) / TPS
        # 速度（最大の1フレーム移動）
        vmax = 0.0
        for t in range(s, we):
            dx = (BALL[t + 1][0] - BALL[t][0]) / 100.0
            dy = (BALL[t + 1][1] - BALL[t][1]) / 100.0
            vmax = max(vmax, math.hypot(dx, dy) * TPS)
        if vmax < 12.0:
            continue
        team = team_of(prev_pid)
        # 蹴った位置と方向（最初の3フレームの変位）
        k = min(s + 3, we)
        ox, oy = BALL[s][0] / 100.0, BALL[s][1] / 100.0
        dx = (BALL[k][0] - BALL[s][0]) / 100.0
        dy = (BALL[k][1] - BALL[s][1]) / 100.0
        if math.hypot(dx, dy) < 0.3:
            continue
        # ゴールライン（攻撃側 ay=+HALF_L）との交点の lx
        # 生座標でゴールラインは y = sgn*HALF_L*100 の水平線
        sgn = sgn_nojima(s) if team == "home" else -sgn_nojima(s)
        goal_y = sgn * HALF_L
        if dy * sgn <= 0:
            continue  # ゴール方向へ進んでいない
        t_goal = (goal_y - oy) / dy
        if t_goal <= 0:
            continue
        cross_x = ox + dx * t_goal
        lx_at_goal, _ = to_team(cross_x * 100, goal_y * 100, s, team)
        if abs(lx_at_goal) > 7.0:
            continue  # 枠（半分3.66m）から大きく外れる射影はシュートにしない
        klx, kay = to_team(BALL[s][0], BALL[s][1], s, team)
        if kay < 0:
            continue  # 自陣ハーフからの飛行はシュートにしない
        # 結末
        outcome = "その他"
        if next_pid is not None and team_of(next_pid) != team and PLAYERS[next_pid]["isGK"]:
            outcome = "GKセーブ/キャッチ"
        elif next_pid is not None and team_of(next_pid) != team:
            outcome = "ブロック/クリア"
        elif next_pid is not None and team_of(next_pid) == team:
            outcome = "こぼれ球を味方が保持"
        # ゴールラインを割ったか（割った瞬間の実 x が枠内・高さがバーの
        # 2.44m 以下にある場合だけ。18.37分の Taranto のシュートは
        # z=3.25m でバーを越えていたため、この条件が無いと誤って
        # ゴール扱いになる）
        crossed = False
        for t in range(s, we + 1):
            if (BALL[t][1] / 100.0) * sgn >= HALF_L - 0.3:
                lx_now, _ = to_team(BALL[t][0], BALL[t][1], t, team)
                if abs(lx_now) <= 3.66 and BALL[t][2] / 100.0 <= 2.44:
                    crossed = True
                break
        if crossed:
            outcome = "ゴール"
        shots.append({
            "shooter": prev_pid, "team": team,
            "i_start": s, "minute": round(minute(s), 2), "period": PER[s],
            "kick_lx": round(klx, 1), "kick_ay": round(kay, 1),
            "lx_at_goal": round(lx_at_goal, 1), "vmax_ms": round(vmax, 1),
            "outcome": outcome, "next_holder": next_pid,
        })
    return shots


SHOTS_RAW = derive_shots(PASSES)


def select_shots():
    """導出候補を FM の選手別シュート本数に一致させる。
    候補の優先順位は「結末の確からしさ（ゴール/GKセーブ/ブロック）→
    蹴った位置の深さ」。ただし選手の FM xG 合計が 0.02 未満と極小の場合は
    ゴールから遠い候補を優先する（xG の大きさと矛盾しないため）。
    FM で本数があるのに候補が無い選手（ヘディング等の無保持シュート）は
    測り漏れとして数を記録する。"""
    from collections import defaultdict
    cand = defaultdict(list)
    for s in SHOTS_RAW:
        cand[s["shooter"]].append(s)
    bonus = {"ゴール": 30, "GKセーブ/キャッチ": 20, "ブロック/クリア": 10,
             "こぼれ球を味方が保持": 5, "その他": 0}
    selected, missing = [], {}
    for pid, pl in PLAYERS.items():
        fm_n = int(PSTATS[pid]["shots"])
        cs = cand.get(pid, [])
        if fm_n == 0:
            continue
        if len(cs) < fm_n:
            missing[pl["name"]] = fm_n - len(cs)
            selected.extend(cs)
            continue
        fm_xg = float(PSTATS[pid]["xg"])
        if fm_xg < 0.02:
            cs.sort(key=lambda s: -((HALF_L - s["kick_ay"]) ** 2
                                    + s["kick_lx"] ** 2))
        else:
            cs.sort(key=lambda s: -(bonus.get(s["outcome"], 0) + s["kick_ay"]))
        selected.extend(cs[:fm_n])
    return sorted(selected, key=lambda s: s["i_start"]), missing


SHOTS, SHOTS_MISSING = select_shots()


def last_pass_before(shot, within_s=4.0):
    """シュート直前の最終供給パス（受け手=シューター、within 秒以内）。"""
    cand = None
    for p in PASSES:
        if p["receiver"] == shot["shooter"] and p["i_end"] <= shot["i_start"]:
            if (shot["i_start"] - p["i_end"]) / TPS <= within_s:
                if cand is None or p["i_end"] > cand["i_end"]:
                    cand = p
    return cand


# ------------------------------------------------------------ 較正
def calibration():
    cal = {}
    for team in ("home", "away"):
        mine_c = sum(1 for p in PASSES if p["team"] == team and p["completed"])
        mine_a = sum(1 for p in PASSES if p["team"] == team)
        fm_c = TSTATS[team]["passesCompleted"]
        fm_a = TSTATS[team]["passes"]
        cal[f"passes_{team}"] = {
            "derived_completed": mine_c, "fm_completed": fm_c,
            "derived_attempts_incl_incomplete": mine_a, "fm_attempts": fm_a}
        mine_shots = sum(1 for s in SHOTS if s["team"] == team)
        cal[f"shots_{team}"] = {"derived": mine_shots, "fm": TSTATS[team]["shots"]}
        # プログレッシブ（チーム合計、FM公式は選手CSVの合計）
        fm_prog = sum(int(r["progressivePasses"]) for r in PSTATS.values()
                      if PLAYERS[int(r["player_id"])]["team"] == team) \
            if False else sum(int(PSTATS[pid]["progressivePasses"])
                              for pid in PLAYERS if PLAYERS[pid]["team"] == team)
        mine_w = sum(1 for p in PASSES if p["team"] == team and p["completed"]
                     and is_progressive_wyscout(p))
        mine_f = sum(1 for p in PASSES if p["team"] == team and p["completed"]
                     and is_progressive_fm_approx(p))
        cal[f"progressive_{team}"] = {
            "fm_official_total": fm_prog, "derived_wyscout": mine_w,
            "derived_fm_approx": mine_f}
    goals = [s for s in SHOTS if s["outcome"] == "ゴール"]
    cal["goal_event"] = {
        "official_dt": 7321,
        "derived_goals": [{"minute": g["minute"], "shooter": name_of(g["shooter"]),
                           "i_start": g["i_start"]} for g in goals]}
    return cal


# ------------------------------------------------------------ 選手ユーティリティ
def pid_by_name(name):
    for pid, p in PLAYERS.items():
        if p["name"] == name:
            return pid
    return None


def minutes_present(pid):
    """idx に現れているフレームから出場時間（分、ハーフタイム除く）を出す。"""
    ent = PID2ENT[pid]
    frames = [i for i in range(N) if ent in IDX[i]]
    if not frames:
        return 0.0
    total = 0.0
    for p in (1, 2):
        sel = [i for i in frames if PER[i] == p]
        if sel:
            total += (DT[sel[-1]] - DT[sel[0]]) / TPS / 60.0
    return round(total, 1)


def per90(count, mins):
    return round(count / mins * 90.0, 2) if mins else None


def shot_recovery_scan():
    """FM でシュート本数があるのに導出候補が不足する選手について、
    相手GKへの未完了パス（= セーブされたシュートの姿）とボックス内の
    DFへの未完了パス（= ブロックされたシュートの姿）を候補として出す。
    パス（GKへの収まり球）とシュートの切り分けは位置だけでは確定しない
    ため、断定せず候補として記録する。"""
    out = {}
    for pid, pl in PLAYERS.items():
        fm_n = int(PSTATS[pid]["shots"])
        got = sum(1 for s in SHOTS if s["shooter"] == pid)
        if fm_n <= got:
            continue
        cands = []
        for p in PASSES:
            if p["kicker"] != pid or p["completed"]:
                continue
            (slx, say), (elx, eay) = pass_team_coords(p)
            recv = PLAYERS[p["receiver"]]
            to_gk = recv["isGK"] and recv["team"] != pl["team"]
            to_df_box = (not recv["isGK"] and recv["team"] != pl["team"]
                         and abs(elx) <= BOX_X and eay > HALF_L - BOX_Y)
            if (to_gk and say > 15) or to_df_box:
                cands.append({"minute": p["minute"],
                              "receiver": name_of(p["receiver"]),
                              "kick_lx": round(slx, 1), "kick_ay": round(say, 1),
                              "kind": "GK行き" if to_gk else "ボックス内DF行き"})
        out[pl["name"]] = {"fm_shots": fm_n, "derived": got, "candidates": cands}
    return out


def goal_chain():
    """得点したシュートに至る直前4本のパス（保持の連鎖）を出す。"""
    goals = [s for s in SHOTS if s["outcome"] == "ゴール"]
    if not goals:
        return []
    g = goals[0]
    chain = []
    cur = last_pass_before(g, within_s=6.0)
    while cur is not None and len(chain) < 4:
        (slx, say), (elx, eay) = pass_team_coords(cur)
        chain.append({"minute": cur["minute"],
                      "from": name_of(cur["kicker"]),
                      "to": name_of(cur["receiver"]),
                      "gain_m": round(eay - say, 1)})
        prev = [p for p in PASSES if p["receiver"] == cur["kicker"]
                and p["completed"] and p["i_end"] <= cur["i_start"]
                and (cur["i_start"] - p["i_end"]) / TPS <= 6.0]
        cur = max(prev, key=lambda p: p["i_end"]) if prev else None
    return list(reversed(chain))


def deflection_shots():
    """保持者として登録されないシュート（ヘディング・ワンタッチの
    そらし）を拾う補完スキャン。前の飛行が終わって1.5秒以内に始まる
    飛行で、ゴール方向への射影が枠付近を通るものを候補とし、
    シューターは飛行開始地点に最も近い攻撃側選手（2.5m以内）とする。
    FM の選手別本数で候補が無い選手の分（Ueno 3本・Otake 1本 等）の
    時刻と供給者を特定するために使う。"""
    segs = []
    i = 0
    while i < N:
        if holder_pid(i) is None:
            j = i
            while j + 1 < N and holder_pid(j + 1) is None and PER[j + 1] == PER[i]:
                j += 1
            segs.append((i, j))
            i = j + 1
        else:
            i += 1
    known_starts = {s["i_start"] for s in SHOTS_RAW}
    pass_starts = {p["i_start"] for p in PASSES + RESTARTS}
    out = []
    for idx, (s, e) in enumerate(segs):
        if s in known_starts or s in pass_starts or s == 0:
            continue
        # 直前の飛行（パス等）が 1.5 秒以内に終わっていること
        prev_end = None
        for (ps, pe) in segs[:idx][::-1]:
            prev_end = pe
            break
        if prev_end is None or (s - prev_end) / TPS > 1.5:
            continue
        we = min(e, s + 4 * TPS)
        vmax = 0.0
        for t in range(s, we):
            vmax = max(vmax, math.hypot((BALL[t + 1][0] - BALL[t][0]) / 100.0,
                                         (BALL[t + 1][1] - BALL[t][1]) / 100.0) * TPS)
        if vmax < 10.0:
            continue
        # どちらのチームのシュートか: 飛行開始地点に近い選手のチーム
        best = {}
        for team in ("home", "away"):
            cand = []
            for ent in IDX[s]:
                pid = ENT[ent]["id"]
                if PLAYERS[pid]["team"] != team or PLAYERS[pid]["isGK"]:
                    continue
                xy = player_team_xy(s, pid, team)
                bx, by = to_team(BALL[s][0], BALL[s][1], s, team)
                if xy:
                    cand.append((math.hypot(xy[0] - bx, xy[1] - by), pid))
            if cand:
                cand.sort()
                best[team] = cand[0]
        if not best:
            continue
        team = min(best, key=lambda t: best[t][0])
        if best[team][0] > 2.5:
            continue
        shooter = best[team][1]
        # ゴール方向の射影
        k = min(s + 3, we)
        ox, oy = BALL[s][0] / 100.0, BALL[s][1] / 100.0
        dx = (BALL[k][0] - BALL[s][0]) / 100.0
        dy = (BALL[k][1] - BALL[s][1]) / 100.0
        if math.hypot(dx, dy) < 0.3:
            continue
        sgn = sgn_nojima(s) if team == "home" else -sgn_nojima(s)
        if dy * sgn <= 0:
            continue
        t_goal = (sgn * HALF_L - oy) / dy
        if t_goal <= 0:
            continue
        lx_g, _ = to_team((ox + dx * t_goal) * 100, sgn * HALF_L * 100, s, team)
        if abs(lx_g) > 7.0:
            continue
        klx, kay = to_team(BALL[s][0], BALL[s][1], s, team)
        if kay < HALF_L - BOX_Y - 4:
            continue  # ボックス付近からのそらしだけを対象にする
        out.append({"minute": round(minute(s), 2), "team": team,
                    "shooter_nearest": name_of(shooter),
                    "kick_lx": round(klx, 1), "kick_ay": round(kay, 1),
                    "vmax_ms": round(vmax, 1)})
    return out


def kink_shots():
    """1つの飛行区間の中でボールが大きく向きを変えた点（ヘディング等の
    無保持タッチ）を探し、後半をシュート候補として切り出す補完スキャン。
    対象: ボックス付近で 40 度以上の方向転換があり、転換点の近く（2m以内）
    に攻撃側選手がいて、後半の軌跡がゴール枠付近へ向かうもの。"""
    segs = []
    i = 0
    while i < N:
        if holder_pid(i) is None:
            j = i
            while j + 1 < N and holder_pid(j + 1) is None and PER[j + 1] == PER[i]:
                j += 1
            segs.append((i, j))
            i = j + 1
        else:
            i += 1
    out = []
    for (s, e) in segs:
        if e - s < 8:
            continue
        for t in range(s + 3, e - 2):
            ax = (BALL[t][0] - BALL[t - 3][0]) / 100.0
            ay_ = (BALL[t][1] - BALL[t - 3][1]) / 100.0
            bx = (BALL[t + 3][0] - BALL[t][0]) / 100.0
            by = (BALL[t + 3][1] - BALL[t][1]) / 100.0
            na, nb = math.hypot(ax, ay_), math.hypot(bx, by)
            if na < 0.5 or nb < 0.5:
                continue
            cosang = (ax * bx + ay_ * by) / (na * nb)
            if cosang > 0.77:  # 40度未満の転換は拾わない
                continue
            # 転換点の近くにいる攻撃側選手（両チーム試し、近い方）
            best = None
            for ent in IDX[t]:
                pid = ENT[ent]["id"]
                if PLAYERS[pid]["isGK"]:
                    continue
                team = PLAYERS[pid]["team"]
                xy = player_team_xy(t, pid, team)
                bx2, by2 = to_team(BALL[t][0], BALL[t][1], t, team)
                if xy:
                    dd = math.hypot(xy[0] - bx2, xy[1] - by2)
                    if best is None or dd < best[0]:
                        best = (dd, pid, team, bx2, by2)
            if best is None or best[0] > 2.0:
                continue
            dd, pid, team, klx, kay = best
            if kay < HALF_L - BOX_Y - 4:
                continue
            # 後半の軌跡がゴールへ向かうか
            sgn = sgn_nojima(t) if team == "home" else -sgn_nojima(t)
            if by * (1 if team == "home" else -1) == 0:
                continue
            dy_raw = by
            if dy_raw * sgn <= 0:
                continue
            t_goal = (sgn * HALF_L - BALL[t][1] / 100.0) / (dy_raw / 3 * TPS / TPS) \
                if False else None
            # 射影は後半3フレームの変位で素直に計算する
            dxr = (BALL[min(t + 3, e)][0] - BALL[t][0]) / 100.0
            dyr = (BALL[min(t + 3, e)][1] - BALL[t][1]) / 100.0
            if dyr * sgn <= 0 or abs(dyr) < 0.2:
                continue
            tg = (sgn * HALF_L - BALL[t][1] / 100.0) / dyr
            lx_g, _ = to_team((BALL[t][0] / 100.0 + dxr * tg) * 100,
                              sgn * HALF_L * 100, t, team)
            if abs(lx_g) > 7.0:
                continue
            out.append({"minute": round(minute(t), 2), "team": team,
                        "shooter_nearest": name_of(pid),
                        "kick_lx": round(klx, 1), "kick_ay": round(kay, 1),
                        "supplier_prev_holder": name_of(holder_pid(s - 1))
                        if s > 0 and holder_pid(s - 1) else None})
            break  # 1区間につき最初の転換だけ
    return out


# ------------------------------------------------------------ V2 / 連鎖1（Kimura）
def kimura_block():
    pid = pid_by_name("Sana Kimura")
    mins = minutes_present(pid)
    fm = PSTATS[pid]
    fm_prog = int(fm["progressivePasses"])
    mine = [p for p in PASSES if p["kicker"] == pid and p["completed"]]
    prog_w = [p for p in mine if is_progressive_wyscout(p)]
    prog_f = [p for p in mine if is_progressive_fm_approx(p)]
    prog_w_30 = [p for p in prog_w if p["minute"] <= 30.0]
    prog_f_30 = [p for p in prog_f if p["minute"] <= 30.0]
    # キーパス: 彼女の完了パスの受け手が4秒以内にシュートしたもの
    key_passes = []
    for p in mine:
        for s in SHOTS:
            if s["team"] == "away" and s["shooter"] == p["receiver"] \
                    and 0 <= (s["i_start"] - p["i_end"]) / TPS <= 4.0:
                key_passes.append({
                    "minute": p["minute"], "receiver": name_of(p["receiver"]),
                    "shot_minute": s["minute"], "shot_outcome": s["outcome"]})
    # 前を向いた受け→前進／後ろへ戻し（彼女が受け手になった完了パス）
    received = [p for p in PASSES if p["receiver"] == pid and p["completed"]]
    fwd = sum(1 for p in mine if pass_team_coords(p)[1][1] > pass_team_coords(p)[0][1])
    return {
        "player": "Sana Kimura", "minutes_present": mins,
        "fm_official": {
            "progressive_passes": fm_prog,
            "progressive_per90": per90(fm_prog, mins),
            "passes": f"{fm['passesCompleted']}/{fm['passes']}",
            "key_passes_fm": int(fm["keyPasses"]),
            "assists_fm": int(fm["assists"]), "xg_fm": float(fm["xg"]),
            "rating": float(fm["rating"])},
        "baseline_per90": 9.24, "support_threshold_per90": round(9.24 * 0.7, 2),
        "derived": {
            "completed_passes": len(mine),
            "progressive_wyscout_total": len(prog_w),
            "progressive_fm_approx_total": len(prog_f),
            "progressive_wyscout_by_30min": len(prog_w_30),
            "progressive_fm_approx_by_30min": len(prog_f_30),
            "progressive_wyscout_minutes": [p["minute"] for p in prog_w],
            "passes_received_completed": len(received),
            "own_passes_forward_share": f"{fwd}/{len(mine)}"},
        "key_passes_derived": key_passes,
        "chain1_threshold_at_30min": "基準ペース 9.24/90 ≒ 30分で約3.08本",
    }


# ------------------------------------------------------------ V3 / 連鎖2（終盤）
SUB_ON = {}   # pid -> 投入分（選手CSV）
for pid, r in PSTATS.items():
    if r["isSubstitute"] == "true" and int(r["subbedOnMinute"]) > 0:
        SUB_ON[pid] = int(r["subbedOnMinute"])


def late_block():
    late_shots = [s for s in SHOTS if s["team"] == "away" and s["minute"] >= 75.0]
    rows = []
    for s in late_shots:
        lp = last_pass_before(s)
        rows.append({
            "minute": s["minute"], "shooter": name_of(s["shooter"]),
            "shooter_is_sub": s["shooter"] in SUB_ON,
            "last_passer": name_of(lp["kicker"]) if lp else None,
            "passer_is_sub": (lp["kicker"] in SUB_ON) if lp else False,
            "outcome": s["outcome"],
            "shooter_xg_total_fm": float(PSTATS[s["shooter"]]["xg"]),
            "shooter_shots_fm": int(PSTATS[s["shooter"]]["shots"])})
    sub_xg = {name_of(pid): {"xg_total": float(PSTATS[pid]["xg"]),
                             "shots": int(PSTATS[pid]["shots"]),
                             "on_minute": SUB_ON[pid]}
              for pid in SUB_ON if PLAYERS[pid]["team"] == "away"}
    # 補完スキャン: 75分以降に INAC がボックス内へ届けた全パス（シュートに
    # 登録されなかったヘディング等も拾うため、供給側の関与をここで洗う）
    deliveries = []
    for p in PASSES:
        if p["team"] != "away" or p["minute"] < 75.0:
            continue
        (slx, say), (elx, eay) = pass_team_coords(p)
        if abs(elx) <= BOX_X and eay > HALF_L - BOX_Y:
            deliveries.append({
                "minute": p["minute"], "kicker": name_of(p["kicker"]),
                "kicker_is_sub": p["kicker"] in SUB_ON,
                "receiver": name_of(p["receiver"]),
                "completed": p["completed"]})
    return {"inac_shots_75plus": rows, "inac_subs_xg_and_shots": sub_xg,
            "inac_goals_75plus": 0,
            "inac_box_deliveries_75plus": deliveries,
            "shots_missing_note": SHOTS_MISSING}


# ------------------------------------------------------------ V4（クロス）
def is_corner_origin(p, team):
    (slx, say), _ = pass_team_coords(p)
    return abs(slx) > 30.0 and say > HALF_L - 6.0


def crosses_block(team):
    """そのチームのオープンプレーのクロス（CK起点を除く）を数える。
    クロス = ワイドレーン（|lx|>20.16）から蹴られた飛行で、ボールの軌跡が
    ペナルティエリア内に入ったもの。パスとして抽出された飛行に加え、
    長い飛行（クリアされアウトになった等）も対象にするため PASSES と
    RESTARTS の両方を見る。到達 = 飛行直後の保持者が自チーム。"""
    out = []
    for p in PASSES + RESTARTS:
        if p["team"] != team:
            continue
        (slx, say), (elx, eay) = pass_team_coords(p)
        if abs(slx) <= LANE_H:
            continue
        if is_corner_origin(p, team):
            continue
        # 軌跡がボックスに入ったか＋最初に入ったフレーム
        i_box = None
        maxz = 0.0
        for t in range(p["i_start"], p["i_end"] + 1):
            lx_t, ay_t = to_team(BALL[t][0], BALL[t][1], t, team)
            maxz = max(maxz, BALL[t][2] / 100.0)
            if abs(lx_t) <= BOX_X and ay_t > HALF_L - BOX_Y:
                i_box = t
                break
        if i_box is None:
            continue
        i_arr = i_box
        in_box = 0
        for ent in IDX[i_arr]:
            pid = ENT[ent]["id"]
            if PLAYERS[pid]["team"] != team or PLAYERS[pid]["isGK"]:
                continue
            xy = player_team_xy(i_arr, pid, team)
            if xy and abs(xy[0]) <= BOX_X and xy[1] > HALF_L - BOX_Y:
                in_box += 1
        h = maxz
        hclass = "ローボール" if h < 0.6 else ("ミドルボール" if h <= 1.8 else "ハイボール")
        shot_link = None
        if p["completed"]:
            for s in SHOTS:
                if s["team"] == team and s["shooter"] == p["receiver"] \
                        and 0 <= (s["i_start"] - p["i_end"]) / TPS <= 3.0:
                    shot_link = {"shooter": name_of(s["shooter"]),
                                 "minute": s["minute"], "outcome": s["outcome"],
                                 "shooter_xg_total_fm": float(PSTATS[s["shooter"]]["xg"]),
                                 "shooter_shots_fm": int(PSTATS[s["shooter"]]["shots"])}
        # 到達（台本§9の定義「味方の接触」）: 次の保持者が自チームで、
        # かつ受けた位置がボックス内にある場合だけを到達とする
        # （ボックスを通過して外で受けたものは到達に数えない）
        recv_in_box = False
        if p["completed"]:
            rxy = player_team_xy(p["i_end"], p["receiver"], team)
            recv_in_box = bool(rxy and abs(rxy[0]) <= BOX_X
                               and rxy[1] > HALF_L - BOX_Y)
        out.append({
            "minute": p["minute"], "kicker": name_of(p["kicker"]),
            "completed": recv_in_box,
            "receiver": name_of(p["receiver"]) if p["completed"] else None,
            "receiver_team": team_of(p["receiver"]),
            "height_class": hclass, "max_height_m": round(h, 2),
            "box_players": in_box, "shot_link": shot_link,
            "start_lx": round(slx, 1), "start_ay": round(say, 1)})
    return sorted(out, key=lambda c: c["minute"])


def gk_second_attack(team_attack, team_gk):
    """攻撃側のクロスの後、相手GKが保持→3秒以内に攻撃側が最終サードで
    保持し直した件数（GK処理ミス由来の二次攻撃の候補）。"""
    gk_pid = None
    for pid, pl in PLAYERS.items():
        if pl["team"] == team_gk and pl["isGK"]:
            gk_pid = pid
    hits = []
    for p in PASSES:
        if p["team"] != team_attack or p["completed"]:
            continue
        if p["receiver"] != gk_pid:
            continue
        # GK の保持ランの直後を見る
        for (pid, s, e) in RUNS:
            if pid == gk_pid and s >= p["i_end"] - 2:
                nxt = [r for r in RUNS if r[1] > e]
                if nxt:
                    npid, ns, ne = nxt[0]
                    if team_of(npid) == team_attack and (ns - e) / TPS <= 3.0:
                        xy = player_team_xy(ns, npid, team_attack)
                        if xy and xy[1] > THIRD:
                            hits.append({"minute": p["minute"],
                                         "recovered_by": name_of(npid)})
                break
    return hits


# ------------------------------------------------------------ V5（左サイド起点）
def entries_block():
    """INAC のファイナルサード進入（保持中に ay が +THIRD を上向きに跨ぐ）。
    レーンは「起点」のレーン: 進入が飛行中の場合は蹴った選手の位置、
    保持中の場合はその保持者の位置で決める（INAC基準、lx+ = INACの左）。
    ボールがラインを跨いだ瞬間のボールのレーンで数えると、右から左へ
    飛んだロングボールを左起点と誤るため、この定義に固定する。"""
    flights = {(p["i_start"], p["i_end"]): p for p in PASSES + RESTARTS}
    entries = []
    prev_ay = None
    cooldown = 0
    for i in range(N):
        if POSS[i] is None:
            continue
        is_away = (POSS[i] == POSS_AWAY)
        lx, ay = ball_team_xy(i, "away")
        if is_away and prev_ay is not None and prev_ay <= THIRD < ay and cooldown <= 0:
            holder = holder_pid(i)
            origin_lx = None
            origin_who = None
            if holder is not None:
                xy = player_team_xy(i, holder, "away")
                if xy:
                    origin_lx, origin_who = xy[0], name_of(holder)
            else:
                for (fs, fe), p in flights.items():
                    if fs <= i <= fe and p["team"] == "away":
                        (slx, say), _ = pass_team_coords(p)
                        origin_lx, origin_who = slx, name_of(p["kicker"])
                        break
            if origin_lx is None:
                origin_lx = lx  # フォールバック: ボールのレーン
            lane = "左" if origin_lx > LANE_C else ("右" if origin_lx < -LANE_C else "中央")
            entries.append({"minute": round(minute(i), 2), "lane": lane,
                            "holder": origin_who})
            cooldown = 10 * TPS  # 同一局面の再進入を二重に数えない
        if not is_away:
            prev_ay = None
        else:
            prev_ay = ay
        if cooldown > 0:
            cooldown -= 1
    return entries


# poss の値の対応を実測で決める: 得点イベント前後と保持時間比から判定する
def poss_away_value():
    vals = sorted({v for v in POSS if v is not None})
    # 保持時間比（公式）: home 5171 / away 7282 → away が多い値が away
    from collections import Counter
    c = Counter(v for v in POSS if v is not None)
    away_val = max(c, key=lambda v: c[v]) if vals else None
    return away_val, {str(k): v for k, v in c.items()}


POSS_AWAY, POSS_DIST = poss_away_value()


# ------------------------------------------------------------ メイン
def main():
    result = {}
    result["meta"] = {
        "match": "2029-11-21 ノジマステラ神奈川相模原 0-1 INAC神戸レオネッサ（ホーム）",
        "frames": N, "total_minutes_from_frames": round(TOTAL_MIN, 1),
        "poss_distribution": POSS_DIST, "poss_away_value": POSS_AWAY,
        "lane_convention_check": lane_check(),
        "calibration": calibration(),
    }
    # facts
    ph = sum(1 for v in POSS if v is not None and v != POSS_AWAY)
    pa = sum(1 for v in POSS if v == POSS_AWAY)
    result["facts"] = {
        "score": "0-1", "xg": {"nojima": TSTATS["home"]["xg"],
                               "inac": TSTATS["away"]["xg"]},
        "shots_fm": {"nojima": TSTATS["home"]["shots"], "inac": TSTATS["away"]["shots"]},
        "possession_frames_ratio": {"nojima": ph, "inac": pa},
        "presses_fm": {"nojima": [TSTATS["home"]["pressesAttempted"], TSTATS["home"]["pressesWon"]],
                       "inac": [TSTATS["away"]["pressesAttempted"], TSTATS["away"]["pressesWon"]]},
        "absent_from_match_data": ["Haruna Aikawa", "Ai Kuwahara", "Natsume Kingetsu"],
        "inac_xi": ["Ayaka Miyaji", "Fukina Mizuno", "Hinata Ide", "Shiori Miyake",
                    "Rei Kitamura", "Sana Kimura", "Manaka Hayashi", "Adriana Taranto",
                    "Mali Trøan", "Hikaru Yumura", "Mami Ueno"],
        "inac_subs": [{"on": name_of(pid), "minute": m}
                      for pid, m in sorted(SUB_ON.items(), key=lambda kv: kv[1])
                      if PLAYERS[pid]["team"] == "away"],
        "goal": {"scorer": "Mami Ueno", "assist": "Adriana Taranto",
                 "minute_derived": [s["minute"] for s in SHOTS if s["outcome"] == "ゴール"],
                 "pass_chain_last4": goal_chain()},
        "shots_missing_unregistered": SHOTS_MISSING,
        "deflection_shot_candidates": deflection_shots(),
        "kink_shot_candidates": kink_shots(),
        "shot_recovery_scan": shot_recovery_scan(),
        "all_shots_derived": [
            {"minute": s["minute"], "team": s["team"],
             "shooter": name_of(s["shooter"]), "outcome": s["outcome"],
             "kick_lx": s["kick_lx"], "kick_ay": s["kick_ay"],
             "last_passer": (name_of(last_pass_before(s)["kicker"])
                             if last_pass_before(s) else None)}
            for s in sorted(SHOTS, key=lambda s: s["i_start"])],
    }
    # V1: Aikawa 欠場 → 台本の判定不能条件に該当（事実の記録）
    result["v1_aikawa"] = {
        "status": "判定不能",
        "reason": "Aikawa は試合データに存在しない（ベンチ外）。台本§9 V1 の判定不能条件「Aikawa が欠場」に該当",
        "note": "右W は Trøan が先発し61分まで出場（ドリブル6本・キーパス2、選手CSV）。対象の置き換えは台本に無いため行わない",
        "troan_reference": {"dribbles_fm": int(PSTATS[pid_by_name("Mali Trøan")]["dribbles"]),
                            "key_passes_fm": int(PSTATS[pid_by_name("Mali Trøan")]["keyPasses"]),
                            "minutes": minutes_present(pid_by_name("Mali Trøan"))},
    }
    result["v2_kimura"] = kimura_block()
    result["v3_late"] = late_block()
    ncross = crosses_block("home")
    icross = crosses_block("away")
    result["v4_crosses"] = {
        "nojima_open_play_crosses": ncross,
        "nojima_count": len(ncross),
        "nojima_completed": sum(1 for c in ncross if c["completed"]),
        "nojima_completed_rate": round(sum(1 for c in ncross if c["completed"])
                                       / len(ncross), 3) if ncross else None,
        "fm_reference": {"crosses": TSTATS["home"]["crosses"],
                         "crosses_completed": TSTATS["home"]["crossesCompleted"],
                         "corners": TSTATS["home"]["corners"]},
        "nojima_shot_links": [c["shot_link"] for c in ncross if c["shot_link"]],
        "gk_second_attacks_after_miyaji": gk_second_attack("home", "away"),
        "mirror_inac_open_play_crosses": {
            "count": len(icross),
            "completed": sum(1 for c in icross if c["completed"]),
            "crosses": icross,
            "fm_reference": {"crosses": TSTATS["away"]["crosses"],
                             "crosses_completed": TSTATS["away"]["crossesCompleted"]},
            "gk_second_attacks_after_iwasaki": gk_second_attack("away", "home")},
    }
    ent = entries_block()
    left = [e for e in ent if e["lane"] == "左"]
    result["v5_entries"] = {
        "total_entries": len(ent),
        "left_entries": len(left),
        "left_share": round(len(left) / len(ent), 3) if ent else None,
        "by_lane": {ln: sum(1 for e in ent if e["lane"] == ln) for ln in ("左", "中央", "右")},
        "left_w_starter": "Hikaru Yumura（68分まで出場。Kuwahara はベンチ外）",
        "entries": ent,
    }
    # 連鎖
    kb = result["v2_kimura"]
    result["chains"] = {
        "chain1": {
            "condition_a_progressive_by_30min": {
                "threshold": "約3.08本以上",
                "wyscout": kb["derived"]["progressive_wyscout_by_30min"],
                "fm_approx": kb["derived"]["progressive_fm_approx_by_30min"]},
            "condition_b_kimura_chance_in_1st_half": {
                "key_passes_derived_1st_half": [k for k in kb["key_passes_derived"]
                                                if k["minute"] < 45],
                "goal_assist": "Taranto（選手CSV）であり Kimura ではない",
                "per_shot_xg": "測れない（シュート単位 xG は replay・選手CSVのどちらにも無い）"},
        },
        "chain2": {
            "sub_involvement_75plus": result["v3_late"]["inac_shots_75plus"],
            "xg_pace_clause": "測れない＋理由: 時間帯別の被xGはシュート単位 xG が必要だが、replay にも選手CSV（合計のみ）にも無い",
        },
        "chain3": {
            "premise": "Kuwahara 先発",
            "actual": "Kuwahara はベンチ外（試合データに存在しない）。前提が成立しなかった",
            "left_share_first_30min": None,
        },
    }
    e30 = [e for e in ent if e["minute"] <= 30.0]
    l30 = [e for e in e30 if e["lane"] == "左"]
    result["chains"]["chain3"]["left_share_first_30min"] = {
        "entries": len(e30), "left": len(l30),
        "share": round(len(l30) / len(e30), 3) if e30 else None}

    (BASE / "postmatch-verification.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=1))
    print(json.dumps(result["meta"], ensure_ascii=False, indent=1))
    print("V2 Kimura:", json.dumps(result["v2_kimura"], ensure_ascii=False))
    print("V3:", json.dumps(result["v3_late"], ensure_ascii=False))
    print("V4 count/rate:", result["v4_crosses"]["nojima_count"],
          result["v4_crosses"]["nojima_completed_rate"])
    print("V5:", result["v5_entries"]["total_entries"],
          result["v5_entries"]["left_share"], result["v5_entries"]["by_lane"])


if __name__ == "__main__":
    main()

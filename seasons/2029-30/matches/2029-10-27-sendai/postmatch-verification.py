#!/usr/bin/env python3
"""仙台戦（2029-10-27）試合後検証集計。定性検証4つの判断材料を一回で出す。

検証項目の正本は同じフォルダの match-sheet.md「定性検証4つ（2026-12-11
ユーザー承認）」と「定量付録」、展開予想は prematch-script.md 第7節。
項目を増やしたり言い換えたりしない。本スクリプトは定性の最終判断を
出さず、数値・該当シーン（90分制時刻・選手/スロット・区分）・事前予想と
の整合材料・未検証/未記録の再確認リストまでを JSON + Markdown断片
（マーカー区間つき、シートへ流し込み・置換可能）で出す。決定C維持
（設定変更の根拠にしない。記録・検証のみ）。

4つ（match-sheet.md の文言どおり）:
 1 保持: 大外でボールを持った瞬間、内側に前を向いて受けられる味方が
   いたか。そのまま入れた場面は「戻し先がなかった」か「あったが
   選ばなかった」か。戻した場面は守備が整う前に手前側の線を越えられたか。
   進入後の続き（本人がすぐシュートか、クロスへ回したか。打つ角度含む。
   進入から2秒以内か、速度4.5m/s超・向き45度以内かはここで確認する）。
 2 非保持: Endo／Salvadorがワイドで受けた後、内側へ入る経路を誰が閉じ、
   エリア内中央のTsujisawaとファー側に何人残るか。大外へ追いやれた場面は
   守備成功として数える。
 3 攻撃トランジション: 奪った直後の1本目でセーフティの受け手へ繋げたか、
   その先で走って前向きの受け手がエリアへ入る形が生まれたか。Sasaiの
   ファイナルサード右ハーフスペース受領が次のプレーへどう繋がったか。
 4 守備トランジション＋セットプレー: ファイナルサードで失った後15秒、
   中央を閉じて遅らせられたか（特に内側へ戻そうとして失った場面）。
   コーナー／フリーキックのこぼれ球を誰が拾うか。

物差し（既存定義の再利用。新規の境界は作らない）:
 - FORMAT.md 第9節 / fmlens_metrics.py: xGはシュート単位帰属のみ、
   セットプレー除外は除外区間方式（コーナー64/FK16で切り次の保持交代
   まで除外）、エリア到達はシュート弾道を除く、レーン境界 |lx|<=9.16
   中央/<=20.16 ハーフスペース/ワイド、ポケット＝ハーフスペースかつ
   エリア内、ゴール角度は goal_angle_deg（両ポスト±3.66m）、
   左右は座標監査済み規則（第9節18: lx+＝そのチームの左。相手基準は
   両軸反転）、スロット番号は第9節13（イベント=チーム内、フレーム=通し）。
 - 土台の抽出は t20-opponent-contrast-2026-12-11.py の冒頭部をそのまま
   実行して借りる（speed保持パーサー、t07-open-play-recount の Match /
   segment_row / 除外区間、View、extract_entries）。進入の内部参照
   （フレーム番号等）の足し方は t20-post-entry-dynamics-2026-12-11.py と
   同じパッチ。
 - 検証1の起点分母は t20-hypothesis-c-denominator-2026-12-10.py の定義
   そのまま（1局面1起点、保持したフレーム＝possession自軍・最寄り自軍
   2.0m以内・供給の飛行中でない、内側受け手＝ファイナルサード中央/
   ハーフスペース・エリア外・GKと保持者除く、前向き＝ゴール中央と45度
   以内、内側への移行、競合カテゴリ10、セットプレー獲得は別欄、
   起点1回あたりxG、保持終了後15秒の被シュート/被xG）。同スクリプトは
   全試合ループの一枚岩で関数として借りられないため、定義を1試合用に
   移してある（境界・条件は不変。変えるときは正本と同時に）。
 - 進入後の窓と区分は t20-post-entry-dynamics（進入から最初のシュート/
   局面終了まで、進入者の最初のボールイベント、本人/味方×2秒）。
   打つ角度の参考境界は t20-cross-escape-positions-2026-12-11 の
   本人シュート53局面の角度分布（第1四分位18.8度・下位10%点14.2度）。
   連続量を主に読み、「逃げた」と判断を責める見方はしない（シート明記）。
 - 検証3の奪取・1本目・セーフティは f05-window-fixed-2026-12-11.py
   （直前が相手保持の局面、1本目＝局面内最初のパス/クロス試行・
   スローイン除外、方向は縦差±2m、セーフティ条件＝受け手の最寄り相手
   3m以上かつ攻撃方向と90度以内、窓は15/30秒・同一局面内）。局面の
   切り方だけは他項目と揃えて seq_indices（possession=Noneが8tick超で
   切る）を使うため、F-05の母数とは数局面ずれうる。
 - 検証2・4で既存に無い部分（ワイド受領の窓15秒、こぼれ球＝最初の接触の
   次のボールイベント等）は、このスクリプトで決めた操作化として出力と
   手順書に明記する。代理量は代理量と書く。

同定: --roster JSON があれば Endo/Salvador/Tsujisawa/Sasai を pid（推奨）
または frame_slot で同定する。無ければスロット/並び（平均位置の役割
代理）で出し、「同定未了」を再確認リストへ入れる。推測で名前を付けない。
記録欠け（フレーム欠落区間・角度番兵値361・イベントのフレーム欠け等）は
未記録として明示し、推測で埋めない。

使い方:
  python3 postmatch-verification.py <試合.fmlens> --out-dir <出力先> \
      --nojima away --opponent マイナビ仙台レディース --date 2029-10-27 \
      [--roster roster.json]
出力: <出力先>/postmatch-verification.json と postmatch-verification.md
（Markdown断片のマーカーはシートの約束どおり
<!-- POSTMATCH-VERIFICATION:START <id> --> 〜 END <id>、id=facts/v1/v2/v3/v4。
--sheet 指定時だけ、同じidの間だけを置き換える。再実行は冪等で、
マーカー行・検証文言・予想との整合・ユーザー定性判断・判定・再確認リスト・
未記録区間欄には触らない）
"""
import argparse, collections, json, math, pathlib, statistics as st, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
BASE = HERE.parents[1]                      # files/
sys.path.insert(0, str(BASE))
import fmlens_metrics as FM  # noqa: E402

# ------------------------------------------------ 既存抽出の土台をそのまま借りる
# t20-post-entry-dynamics-2026-12-11.py と同じやり方（定義不変、内部参照のみ追加）
_src = (BASE / "t20-opponent-contrast-2026-12-11.py").read_text(encoding="utf-8")
_head, _sep, _ = _src.partition("\n# ------------------------------------------------------------ 全試合\n")
assert _sep, "opponent-contrast の区切りが見つからない"
_old = "        records.append(rec)\n    return records, ft_rows, dict(diag)"
_new = ('        rec.update(_k=k, _a=a, _ob=ob, _halfL=halfL, _completion_k=completion_k,\n'
        '                   _supply_i=(e["_i"] if e is not None else None),\n'
        '                   _first_shot_k=first_shot_k)\n'
        "        records.append(rec)\n    return records, ft_rows, dict(diag)")
assert _head.count(_old) == 1
G = {"__file__": str(BASE / "t20-opponent-contrast-2026-12-11.py"), "__name__": "t20_opp_head"}
exec(compile(_head.replace(_old, _new), "t20-opponent-contrast(head+refs)", "exec"), G)
B, LP, Match, View = G["B"], G["LP"], G["Match"], G["View"]
extract_entries, segment_row = G["extract_entries"], G["segment_row"]
setpiece_exclusion_intervals = G["setpiece_exclusion_intervals"]
apply_setpiece_split = G["apply_setpiece_split"]
angle_between, in_box, lane5_of = G["angle_between"], G["in_box"], G["lane5_of"]
PASS, CROSS, SHOT = G["PASS"], G["CROSS"], G["SHOT"]
BALL_EV = tuple(PASS) + tuple(CROSS) + tuple(SHOT) + (FM.CLEAR_TYPE,)

CONTROL_RADIUS_M = 2.0          # 仮説C分母の「保持した」・運び判定と同一
ANGLE_P25, ANGLE_P10 = 18.8, 14.2   # 本人シュート53局面の角度（cross-escape）
CATEGORIES = [                  # 仮説C分母の競合カテゴリ10（文言も同一）
    "そのまま側面の線から入れた", "そのまま手前側の線から入れた",
    "そのまま角から／シュート地点のみエリア内", "内側へ移して手前側の線から入れた",
    "内側へ移したが結局側面の線から入れた", "内側へ移して角から／シュート地点のみエリア内",
    "内側へ移したが入れ直せずエリア外シュート", "内側へ移したが入れ直せず終了",
    "内側へ移さず入れずエリア外シュート", "内側へ移さず入れず終了"]
TARGETS = ("Endo", "Salvador", "Tsujisawa", "Sasai")


def _record_ends(b):
    """FMLENS2 のトップレベルレコードのうち、最後まで読み切れたものの
    終端オフセット一覧（build_cross_ledger.parse の読み方に合わせた走査）。
    途中で切れたレコードは含めない。形式が違えば空を返す。"""
    ends = []
    try:
        r = B.R(b)
        if r.bytes(8) != b"FMLENS2\x00":
            return ends
        r.u16(); r.u16(); r.o = r.u32()
        while not r.atEnd:
            rt = r.byte()
            if rt in (1, 5, 7, 3):
                ln = r.u32(); r.u32(); r.bytes(ln)
            elif rt == 4:
                ln = r.u32(); r.u32(); r.bytes(ln)
                if r.o <= len(b):
                    ends.append(r.o)
                break
            elif rt == 2:
                tail = r.bytes(28); r.u32()
                hr = B.R(tail); hr.u32(); hr.u16(); hr.i32(); hr.i32()
                hr.u16(); hr.u32(); clen = hr.u32(); hr.u32()
                r.bytes(clen)
            else:
                break
            if r.o > len(b):
                break
            ends.append(r.o)
    except Exception:
        pass
    return ends


def prepare_fmlens(path):
    """入力 .fmlens の健全性を確認し、必要なら救済する（Q-1312 不具合2）。

    - 空・マジック不一致・フレーム0件は、トレースバックではなく理由を
      明示した SystemExit で止める。
    - 途中で切断・破損している場合は、読み切れたレコード境界までの
      救済コピーを一時ファイルに作り、警告を出してそちらで処理を続ける
      （壊れた尾部だけをスキップし、残りは通常どおり集計する。欠けた
      区間は未記録として扱い、推測で埋めない）。
    戻り値: (実際に読むパス, 警告文のリスト)"""
    raw = path.read_bytes()
    if not raw:
        raise SystemExit(f".fmlens が空です: {path}")
    if raw[:8] != b"FMLENS2\x00":
        raise SystemExit(f".fmlens の形式が違う（FMLENS2 マジックなし）: {path}")
    try:
        frames, _ = B.parse(str(path))
        if frames:
            return path, []
        raise SystemExit(f".fmlens にフレームが1件も無い: {path}")
    except SystemExit:
        raise
    except Exception:
        pass  # 切断・破損の可能性。レコード単位で救済を試す
    for end in reversed(_record_ends(raw)):
        if end <= 0 or end >= len(raw):
            continue
        tmp = tempfile.NamedTemporaryFile(
            prefix=path.stem + "-salvaged-", suffix=".fmlens", delete=False)
        tmp.write(raw[:end]); tmp.close()
        try:
            frames, _ = B.parse(tmp.name)
        except Exception:
            pathlib.Path(tmp.name).unlink(missing_ok=True)
            continue
        if not frames:
            pathlib.Path(tmp.name).unlink(missing_ok=True)
            continue
        warn = (f"警告: .fmlens が途中で切断/破損しているため、レコード境界までの"
                f"救済コピーで処理を続ける（元 {len(raw)} バイト → 救済 {end} バイト、"
                f"尾部 {len(raw) - end} バイトをスキップ、フレーム {len(frames)} 件を回収）。"
                f"救済先: {tmp.name}。欠けた区間は未記録として扱う")
        print(warn, file=sys.stderr)
        return pathlib.Path(tmp.name), [warn]
    raise SystemExit(f".fmlens が読み込めず、レコード単位の救済もできなかった: {path}")


def clock(dt):
    """displayTick（4Hz）→ 90分制の分:秒。"""
    s = int(round(dt / 4))
    return f"{s // 60}:{s % 60:02d}"


def med(xs, nd=2):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), nd) if xs else None


def counter(rs, key):
    return dict(collections.Counter(r[key] for r in rs if r.get(key) is not None))


class Ctx:
    def __init__(self, args):
        path = pathlib.Path(args.fmlens).expanduser().resolve()
        if not path.exists():
            raise SystemExit(f".fmlens が無い: {path}")
        nojima = args.nojima
        if nojima is None:      # collect_matches と同じ推定。外れたら --nojima で上書き
            head = path.name.lower().split("-vs-")[0]
            nojima = "home" if "nojima" in head else "away"
            print(f"注意: --nojima 未指定。ファイル名から {nojima} と推定した"
                  "（仙台戦はアウェイ＝away。手順書どおり明示を推奨）", file=sys.stderr)
        self.m = dict(date=args.date or path.name[:10], path=str(path),
                      opponent=args.opponent, nojima=nojima, score="")
        try:
            self.M = Match(self.m)
            self.load_warnings = []
        except Exception:
            # 空・切断・破損のときだけ救済を試す（正常時は二重に読まない）
            read_path, self.load_warnings = prepare_fmlens(path)
            if str(read_path) == self.m["path"] and not self.load_warnings:
                raise  # パース自体は通るのに Match が落ちた＝入力以外の問題。そのまま上げる
            self.m["path"] = str(read_path)
            self.M = Match(self.m)
        # 選手位置データの有無（位置なし録画では全フレーム0人になる）
        self.has_positions = any(p[4] for rf in self.M.raw for p in rf["players"])
        self.F = self.M.frames
        self.noj, self.opp = self.M.noj, self.M.opp
        self.V = {t: View(self.M, t) for t in ("home", "away")}
        self.roles = {t: self.V[t].roles() for t in ("home", "away")}
        self.halfL = self.F[-1]["halfL"] or 50.325
        # pid → フレーム通しスロット・チーム（最初に見えた姿。交代で同じ
        # スロットに複数pidが来るため、スロットだけの同定は曖昧なら未了）
        self.pid_slot, self.pid_team = {}, {}
        self.slot_pids = collections.defaultdict(set)
        for rf in self.M.raw:
            for p in rf["players"]:
                if p[4]:
                    self.pid_slot.setdefault(p[1], p[0]); self.pid_team.setdefault(p[1], p[2])
                    self.slot_pids[p[0]].add(p[1])
        self.names, self.target_pid, self.roster_notes = {}, {}, []
        if args.roster:
            r = json.loads(pathlib.Path(args.roster).expanduser().read_text(encoding="utf-8"))
            self.names = {int(k): v for k, v in (r.get("_names_by_pid") or {}).items()}
            for name, spec in (r.get("players") or r).items():
                if name.startswith("_") or not isinstance(spec, dict):
                    continue
                pid = spec.get("pid")
                if pid is None and spec.get("frame_slot") is not None:
                    pids = self.slot_pids.get(int(spec["frame_slot"]), set())
                    if len(pids) == 1:
                        pid = next(iter(pids))
                    else:
                        self.roster_notes.append(
                            f"{name}: frame_slot {spec['frame_slot']} に pid が{len(pids)}人"
                            "（交代等）で一意に同定できない。pid 指定が必要")
                if pid is not None and int(pid) in self.pid_slot:
                    self.target_pid[name] = int(pid); self.names[int(pid)] = name
                elif pid is not None:
                    self.roster_notes.append(f"{name}: pid {pid} がこの試合のフレームに居ない")
        # オープンプレー局面（両チーム、除外区間方式）
        self.phases = {}
        for team in ("home", "away"):
            tev = self.M.team_events(team)
            iv = setpiece_exclusion_intervals(self.F, team, tev)
            rows = []
            for n, (a, b) in enumerate(LP.seq_indices(self.F, team)):
                sp = apply_setpiece_split(a, b, iv)
                rows.append(dict(n=n, a=a, b=b, ob=sp["open_b"], kind=sp["kind"],
                                 cut=sp["cut_type"]))
            self.phases[team] = rows

    def who(self, pid, team=None):
        if pid is None:
            return None
        if pid in self.names:
            return self.names[pid]
        t = team or self.pid_team.get(pid)
        role = self.roles.get(t, {}).get(pid) if t else None
        return (f"slot{self.pid_slot.get(pid, '?')}/pid{pid}"
                + (f"（{role}）" if role else ""))

    def phase_of(self, team, k):
        return next((p for p in self.phases[team] if p["a"] <= k <= p["b"]), None)

    def controlled(self, V, k, seg_events):
        """仮説C分母の「保持したフレーム」（possession自軍・飛行中でない・最寄り2.0m）。"""
        f = self.F[k]
        if f["poss"] != V.team:
            return False
        if any(e["tick"] < f["tick"] < e["completionTick"] for e in seg_events):
            return False
        lx, ay = V.ball(f)
        return any(math.hypot(V.s * x - lx, V.s * y - ay) <= CONTROL_RADIUS_M
                   for _, x, y in f[V.team])

    def seg_supply_events(self, a, b):
        return [e for e in self.M.events if e["eventType"] in PASS + CROSS + SHOT
                and e["completionTick"] > self.F[a]["tick"]
                and e["tick"] < self.F[b]["tick"]]

    def facing_goal(self, V, period, p):
        u = V.body_vector(period, p["angle"])
        return angle_between(u, (-p["lx"], self.halfL - p["ay"]))

    def ev_xy(self, V, e, end=False):
        if end:
            if not e.get("traj"):
                return None
            return V.conv(self.F[e["_i"]]["per"], e["traj"][-1][0], e["traj"][-1][1])
        return V.conv(self.F[e["_i"]]["per"], e["lat"], e["lon"])

    def shots_in(self, team, k0, k1):
        return [e for e in self.M.events if e["team"] == team
                and k0 <= e["_i"] <= k1 and e["eventType"] in SHOT]

    def k_after(self, k, sec):
        """同じ期間内で sec 秒後までの最後のフレーム番号。"""
        f, j = self.F[k], k
        while (j + 1 < len(self.F) and self.F[j + 1]["per"] == f["per"]
               and (self.F[j + 1]["dt"] - f["dt"]) / 4 <= sec):
            j += 1
        return j


def ev_kind(e):
    return ("シュート" if e["eventType"] in SHOT else "クロス" if e["eventType"] in CROSS
            else "パス" if e["eventType"] in PASS else "種別24（クリア等）")


# ============================================================ 記録の状態（未記録の明示）
def recording_state(C):
    F, gaps, periods = C.F, [], {}
    for per in sorted({f["per"] for f in F}):
        fs = [f for f in F if f["per"] == per]
        periods[str(per)] = dict(frames=len(fs), from_clock=clock(fs[0]["dt"]),
                                 to_clock=clock(fs[-1]["dt"]))
        for x, y in zip(fs, fs[1:]):
            if y["dt"] - x["dt"] > 2:       # 4Hzで2tick超＝0.5秒超の欠け
                gaps.append(dict(period=per, from_clock=clock(x["dt"]),
                                 to_clock=clock(y["dt"]),
                                 missing_s=round((y["dt"] - x["dt"] - 1) / 4, 2)))
    sentinel = players = short = 0
    for rf in C.M.raw:
        ps = [p for p in rf["players"] if p[4]]
        players += len(ps); short += len(ps) < 22
        sentinel += sum(1 for p in ps if len(p) <= 6 or p[6] >= 361)
    _, raw_events = B.parse(C.m["path"])    # Match が落とした「フレーム欠けイベント」の数
    dropped = sum(1 for e in raw_events if e["tick"] not in C.M.by_tick)
    return dict(
        frames=len(F), periods=periods, frame_gaps=gaps,
        gap_note="同じ期間内で displayTick が2tick超飛んだ区間。欠けは推測で埋めていない",
        angle_sentinel_361=sentinel, player_frames=players,
        frames_under_22_players=short,
        events_total=len(raw_events), events_without_frame=dropped,
        possession_none_frames=sum(1 for f in F if f["poss"] is None),
        xg_diag={t: {k: v for k, v in d.items() if k != "delay_frames"}
                 for t, d in C.M.xg_diag.items()},
        xg_note="シュート本数と累積xGの段差数が合わない場合は貪欲対応（fmlens_metrics）。"
                "その試合のxGは近似として読む")


# ============================================================ 検証1 保持（起点分母）
def origins(C, team):
    """t20-hypothesis-c-denominator の定義を1試合・1チームに適用する。"""
    V, F, halfL = C.V[team], C.F, C.halfL
    tev = C.M.team_events(team)
    opp_shots = [e for e in C.M.events if e["team"] == V.def_team and e["eventType"] in SHOT]
    out, rec = [], collections.Counter()
    for p in C.phases[team]:
        a, ob = p["a"], p["ob"]
        if ob < a:
            continue
        r = segment_row(C.M, team, a, ob, f'{C.m["date"]}-{team}-{p["n"]}',
                        p["kind"], seq_b=p["b"])
        if not r["ft"]:
            continue
        rec["ファイナルサード到達局面"] += 1
        shots = [e for e in tev if a <= e["_i"] <= ob and e["eventType"] in SHOT]
        first_shot_k = shots[0]["_i"] if shots else None
        end_pre = (first_shot_k - 1) if shots else ob
        box_k = next((k for k in range(a, end_pre + 1)
                      if in_box(*V.ball(F[k]), halfL)), None)
        shot_in_box_only = False
        if box_k is None and shots:
            shot_in_box_only = in_box(*C.ev_xy(V, shots[0]), halfL)
        box_reached = box_k is not None or shot_in_box_only
        seg_events = C.seg_supply_events(a, ob)
        limit = min([k for k in (box_k, first_shot_k) if k is not None] or [ob + 1])
        ok = next((k for k in range(a, min(limit, ob + 1))
                   if V.ball(F[k])[1] > halfL / 3 and abs(V.ball(F[k])[0]) > 20.16
                   and C.controlled(V, k, seg_events)), None)
        if ok is None:
            any_wide = any(V.ball(F[k])[1] > halfL / 3 and abs(V.ball(F[k])[0]) > 20.16
                           and C.controlled(V, k, seg_events) for k in range(a, ob + 1))
            why = ("エリア進入の後で初めて大外で保持" if any_wide and box_k is not None else
                   "シュートの後で初めて大外で保持" if any_wide and first_shot_k is not None else
                   "大外へボールは出たが保持したフレームなし（飛行・こぼれ等）"
                   if any(V.ball(F[k])[1] > halfL / 3 and abs(V.ball(F[k])[0]) > 20.16
                          for k in range(a, ob + 1)) else
                   "ファイナルサードのワイドへボールが出なかった")
            rec[f"起点なし: {why}"] += 1
            continue
        of, (olx, oay) = F[ok], V.ball(F[ok])
        rf, plist = V.players_at(of["tick"])
        own = [x for x in plist if x["team"] == team]
        opps = [x for x in plist if x["team"] == V.def_team]
        carrier = min(own, key=lambda x: math.hypot(x["lx"] - olx, x["ay"] - oay), default=None)
        receivers = []
        for x in own:
            if x["slot"] == V.gk_own or (carrier and x["pid"] == carrier["pid"]):
                continue
            if abs(x["lx"]) <= 20.16 and x["ay"] > halfL / 3 and not in_box(x["lx"], x["ay"], halfL):
                deg = C.facing_goal(V, rf["period"], x) if rf else None
                nd = min((math.hypot(q["lx"] - x["lx"], q["ay"] - x["ay"]) for q in opps),
                         default=None)
                receivers.append(dict(player=C.who(x["pid"], team), pid=x["pid"],
                                      lx=round(x["lx"], 2), ay=round(x["ay"], 2),
                                      lane5=lane5_of(x["lx"]), facing_goal_deg=deg,
                                      fwd=bool(deg is not None and deg <= 45),
                                      nearest_opp_m=round(nd, 2) if nd is not None else None,
                                      same_side=bool(x["lx"] * olx > 0)))
        stratum = ("前向きの内側受け手あり" if any(x["fwd"] for x in receivers) else
                   "内側受け手はいるが前向きなし" if receivers else "内側受け手なし")
        opp_field = sorted((x["ay"] for x in opps if x["slot"] != V.gk_def), reverse=True)
        line_h = round(halfL - opp_field[3], 2) if len(opp_field) >= 4 else None
        opp_box = sum(1 for x in opps if x["slot"] != V.gk_def and in_box(x["lx"], x["ay"], halfL))
        tk = next((k for k in range(ok + 1, min(limit, ob + 1))
                   if abs(V.ball(F[k])[0]) <= 20.16 and not in_box(*V.ball(F[k]), halfL)
                   and C.controlled(V, k, seg_events)), None)
        trans_how = trans_third = trans_who = None
        if tk is not None:
            tlx, tay = V.ball(F[tk])
            trans_third = ("ファイナルサード" if tay > halfL / 3 else
                           "ミドルサード" if tay >= -halfL / 3 else "ディフェンシブサード")
            _, tpl = V.players_at(F[tk]["tick"])
            town = [x for x in tpl if x["team"] == team]
            tc = min(town, key=lambda x: math.hypot(x["lx"] - tlx, x["ay"] - tay), default=None)
            trans_who = C.who(tc["pid"], team) if tc else None
            recent = any(e["team"] == team and e["eventType"] in PASS + CROSS
                         and e["receiverSlot"] != FM.EVENT_NO_RECEIVER
                         and F[ok]["tick"] <= e["completionTick"] <= F[tk]["tick"]
                         for e in seg_events)
            same = bool(carrier and tc and carrier["pid"] == tc["pid"])
            trans_how = ("パスで内側へ" if recent and not same else
                         "運びで内側へ（保持者同一）" if same else "その他（こぼれの回収等）")
        failed_inward = False
        if tk is None:
            for e in tev:
                if not (ok <= e["_i"] < min(limit, ob + 1) and e["eventType"] in PASS
                        and e.get("traj")):
                    continue
                klx, _ = C.ev_xy(V, e); elx, eay = C.ev_xy(V, e, end=True)
                if abs(klx) > 20.16 and abs(elx) <= 20.16 and not in_box(elx, eay, halfL):
                    failed_inward = True; break
        edge = opp_box_entry = None
        if box_k is not None:
            if box_k > a:
                plx, pay = V.ball(F[box_k - 1])
                shallow, wide = pay < halfL - 16.5, abs(plx) > 20.16
                edge = ("角" if shallow and wide else "手前側の線" if shallow else
                        "側面の線" if wide else "直前フレームもエリア内")
            else:
                edge = "局面開始時すでにエリア内"
            _, epl = V.players_at(F[box_k]["tick"])
            opp_box_entry = sum(1 for x in epl if x["team"] == V.def_team
                                and x["slot"] != V.gk_def and in_box(x["lx"], x["ay"], halfL))
        inward = tk is not None
        if box_reached:
            e_ = edge if box_k is not None else "シュート地点のみ"
            cat = (CATEGORIES[4] if inward else CATEGORIES[0]) if e_ == "側面の線" else \
                  (CATEGORIES[3] if inward else CATEGORIES[1]) if e_ == "手前側の線" else \
                  (CATEGORIES[5] if inward else CATEGORIES[2])
        elif shots:
            cat = CATEGORIES[6] if inward else CATEGORIES[8]
        else:
            cat = CATEGORIES[7] if inward else CATEGORIES[9]
        # シートの問いへの対応付け（判断ではなく区分。前向きでない受け手だけの
        # 場面を「あった/なかった」へ潰さない）
        if inward:
            reading = "戻した（内側へ移行）"
        elif box_reached:
            reading = ("そのまま入れた・前向きの戻し先があったが選ばなかった"
                       if stratum == "前向きの内側受け手あり" else
                       "そのまま入れた・内側受け手はいたが前向きなし"
                       if receivers else "そのまま入れた・戻し先がなかった")
        else:
            reading = "入れずに終わった" + ("（内側へのパス試行失敗の近似あり）"
                                            if failed_inward else "")
        end_f = F[ob]
        conceded = [e for e in opp_shots if F[e["_i"]]["per"] == end_f["per"]
                    and 0 < (F[e["_i"]]["dt"] - end_f["dt"]) / 4 <= 15]
        out.append(dict(
            clock=clock(of["dt"]), minute=round(of["dt"] / 240, 1), seq_id=r["seq_id"],
            carrier=C.who(carrier["pid"], team) if carrier else None,
            origin_side="左" if olx > 0 else "右", origin_lx=round(olx, 2),
            origin_depth_m=round(halfL - oay, 2), entry_lane=r["lane"],
            receiver_stratum=stratum, receivers=receivers,
            receiver_fwd_open_3m=any(x["fwd"] and (x["nearest_opp_m"] or 0) >= 3
                                     for x in receivers),
            def_line_height_m=line_h, opp_in_box_at_origin=opp_box,
            opp_in_box_at_entry=opp_box_entry, score_state=V.score_state(of),
            inward=inward, transition_how=trans_how, transition_third=trans_third,
            transition_player=trans_who,
            seconds_to_transition=(round((F[tk]["dt"] - of["dt"]) / 4, 2)
                                   if tk is not None else None),
            transition_within_5s=(bool((F[tk]["dt"] - of["dt"]) / 4 <= 5)
                                  if tk is not None else None),
            failed_inward_pass=failed_inward, category=cat, reading=reading,
            edge=edge, box_reached=box_reached,
            seconds_origin_to_box=(round((F[box_k]["dt"] - of["dt"]) / 4, 2)
                                   if box_k is not None else None),
            shots=r["shots"], xg=r["xg"], goals=sum(e["eventType"] == 1 for e in shots),
            setpiece_won=p["kind"],
            conceded_shots_15s=len(conceded),
            conceded_xg_15s=round(sum(e.get("_xg", 0.0) for e in conceded), 4),
            _a=a, _ob=ob))
    return out, dict(rec)


# ============================================================ 検証1続き 進入後の続き
def entry_scenes(C, team, records):
    """extract_entries（1局面の最初の進入）に post-entry-dynamics の窓を足す。"""
    V, F, halfL = C.V[team], C.F, C.halfL
    out = []
    for r in records:
        k, a, ob = r["_k"], r["_a"], r["_ob"]
        shots = C.shots_in(team, a, ob)
        s0 = shots[0] if shots else None
        end_k = s0["_i"] if s0 else ob
        dt0 = F[k]["dt"]
        ent = r.get("entrant_pid")
        ev_after = [e for e in C.M.events if k < e["_i"] <= end_k and e["eventType"] in BALL_EV]
        ent_ev = [e for e in ev_after if e["team"] == team and e["playerId"] == ent] if ent else []
        first = ev_kind(ent_ev[0]) if ent_ev else "なし（窓の中で蹴っていない）"
        dur = round((F[end_k]["dt"] - dt0) / 4, 2)
        if s0 is None:
            outcome = "シュートなし"
        elif ent is not None and s0["playerId"] == ent:
            outcome = "進入者本人が最初のシュート"
        else:
            outcome = "味方が最初のシュート"
        # 目視メモの3区分（すぐ本人／クロスへ／その他）へ対応する機械区分。
        # 「すぐ」は進入者の最初のボールイベントがシュートで2秒以内。
        # 2秒は集計の区切りで試合中の期限ではなく、早く打たせる根拠にもしない
        first_s = round((F[ent_ev[0]["_i"]]["dt"] - dt0) / 4, 2) if ent_ev else None
        if ent is None:
            mech = "進入者を同定できない（こぼれ・受け手なし等）"
        elif first == "シュート" and first_s is not None and first_s <= 2:
            mech = "すぐ本人（進入者の最初がシュート・2秒以内）"
        elif first == "クロス":
            mech = "クロスへ（進入者の最初がクロス）"
        else:
            mech = f"その他（進入者の最初: {first}）"
        # 打つ角度: 進入者が最初に蹴った位置（無ければ進入時点の本人位置）
        ang = ang_where = None
        if ent_ev:
            lx, ay = C.ev_xy(V, ent_ev[0])
            ang, ang_where = round(FM.goal_angle_deg(lx, halfL - ay), 1), "最初に蹴った位置"
        elif r.get("entry_lx") is not None:
            ang = round(FM.goal_angle_deg(r["entry_lx"], r["entry_depth_m"]), 1)
            ang_where = "進入時点の本人位置（窓の中で蹴っていない）"
        ang_class = (None if ang is None else
                     "実シュート並みの位置（本人シュート53局面の第1四分位18.8度以上）"
                     if ang >= ANGLE_P25 else
                     "境界（実シュートの下位圏・14.2〜18.8度）" if ang >= ANGLE_P10 else
                     "実シュートがほぼ無い位置（下位10%点14.2度未満）")
        speed, deg = r.get("entry_speed_ms"), r.get("entry_facing_goal_deg")
        out.append(dict(
            clock=clock(dt0), minute=r["minute"], seq_id=r["seq_id"],
            entrant=C.who(ent, team), entrant_pid=ent,
            supplier=C.who(r.get("supplier_pid"), team),
            how=r.get("what_detail"), edge=r.get("entry_edge"),
            where=r.get("where_entry"), entry_lane=r.get("lane"),
            speed_ms=speed, facing_goal_deg=deg,
            run_fwd=(None if speed is None or deg is None else
                     bool(speed > 4.5 and deg <= 45)),
            speed_x_facing=r.get("how_speed_x_facing"),
            mechanical_class=mech, entrant_first_action=first,
            entrant_first_action_s=first_s, outcome=outcome,
            outcome_time=(None if not s0 else
                          ("本人・2秒以内" if outcome.startswith("進入者") and dur <= 2 else
                           "本人・2秒超" if outcome.startswith("進入者") else
                           "味方・2秒以内" if dur <= 2 else "味方・2秒超")),
            seconds_entry_to_first_shot=dur if s0 else None,
            goal_angle_deg=ang, goal_angle_where=ang_where, goal_angle_class=ang_class,
            nearest_opp_m=r.get("entry_nearest_opp_m"),
            own_in_box=r.get("own_in_box"), opp_in_box=r.get("opp_in_box"),
            def_line_height_m=r.get("def_line_height_m"),
            score_state=r.get("score_state"), cut_kind=r.get("cut_kind"),
            shots=r["shots"], xg=r["xg"], goals=r["goals"],
            shot_frame_only=r.get("shot_frame_only"), _a=a, _k=k, _ob=ob))
    return out


# ============================================================ 検証2 非保持（相手ワイド受領）
def wide_receptions(C, team, target_pids=None):
    """相手がファイナルサードのワイドでパス/クロスを受けた場面。

    操作化（既存に正本が無い部分）: 受領＝受け手のあるパス/クロスの完了
    フレームでボールがファイナルサードのワイド。運び込んだ分は含まない。
    窓は受領から同じ保持局面の終わりか15秒の早い方。結末は窓の中で
    先に起きた方で分ける（内側で保持し直した／大外からクロス／
    エリア内シュート等）。「誰が閉じ」は受領時点の最寄り守備者と、
    受け手より内側・ゴール側にいる最寄り守備者の代理量で、目視の
    担当確認の代わりにはならない。
    """
    V, F, halfL = C.V[team], C.F, C.halfL
    out = []
    for e in C.M.events:
        if (e["team"] != team or e["eventType"] not in PASS + CROSS
                or e["receiverSlot"] == FM.EVENT_NO_RECEIVER
                or e["flags"] & (FM.CORNER_BIT | FM.FK_BIT)):
            continue
        k = C.M.by_tick.get(e["completionTick"])
        if k is None or F[k]["per"] != F[e["_i"]]["per"]:
            continue
        lx, ay = V.ball(F[k])
        if not (ay > halfL / 3 and abs(lx) > 20.16):
            continue
        pid = e["receiverId"]
        if target_pids is not None and pid not in target_pids:
            continue
        ph = C.phase_of(team, k)
        end_k = min(C.k_after(k, 15), ph["b"] if ph else k)
        rf, plist = V.players_at(F[k]["tick"])
        own = [x for x in plist if x["team"] == team]
        dfn = [x for x in plist if x["team"] == V.def_team and x["slot"] != V.gk_def]
        recv = next((x for x in own if x["pid"] == pid), None)
        rx, ry = (recv["lx"], recv["ay"]) if recv else (lx, ay)
        for x in dfn:
            x["_d"] = math.hypot(x["lx"] - rx, x["ay"] - ry)
        near = min(dfn, key=lambda x: x["_d"], default=None)
        inner = [x for x in dfn if abs(x["lx"]) < abs(rx) and x["ay"] >= ry - 2.0]
        closer = min(inner, key=lambda x: x["_d"], default=None)

        def box_state(kk):
            _, pl = V.players_at(F[kk]["tick"])
            o = [x for x in pl if x["team"] == team and x["slot"] != V.gk_own
                 and in_box(x["lx"], x["ay"], halfL)]
            d = [x for x in pl if x["team"] == V.def_team and x["slot"] != V.gk_def
                 and in_box(x["lx"], x["ay"], halfL)]
            return dict(
                att_central_box=sum(abs(x["lx"]) <= 9.16 for x in o),
                att_far_side_box=sum(x["lx"] * rx < 0 for x in o),
                att_box=len(o), def_box=len(d),
                att_central_players=[C.who(x["pid"], team) for x in o if abs(x["lx"]) <= 9.16],
                att_far_players=[C.who(x["pid"], team) for x in o if x["lx"] * rx < 0])
        # 窓の中の結末（先に起きた方）
        seg_events = C.seg_supply_events(k, end_k)
        inner_k = next((j for j in range(k + 1, end_k + 1)
                        if abs(V.ball(F[j])[0]) <= 20.16 and V.ball(F[j])[1] > halfL / 3
                        and C.controlled(V, j, seg_events)), None)
        crosses = [x for x in C.M.events if x["team"] == team and k <= x["_i"] <= end_k
                   and x["eventType"] in CROSS and abs(C.ev_xy(V, x)[0]) > 20.16
                   and not (x["flags"] & (FM.CORNER_BIT | FM.FK_BIT))]
        shots = C.shots_in(team, k, end_k)
        cross_k = crosses[0]["_i"] if crosses else None
        if inner_k is not None and (cross_k is None or inner_k <= cross_k):
            outcome, ok_k = "内側で保持し直された", inner_k
        elif cross_k is not None:
            outcome, ok_k = "大外のままクロス（追いやれた形）", cross_k
        elif shots:
            outcome, ok_k = "クロスも内側保持もなくシュート", shots[0]["_i"]
        else:
            outcome, ok_k = "その他（戻し・喪失・窓の終わりまで大外等）", end_k
        # 中央の受け手は名前で固定しない（2026-12-11夜Q-019）。予想布陣は
        # Tsujisawa中央だが直近・長野戦にHiyoshi中央・Tsujisawa左の実例があるため、
        # 名簿に居る候補は全員、実フレーム位置をそのまま記録する。誰が中央かは
        # box_at_outcome の att_central_players（実配置）と布陣画面で読む。
        named_state = {}
        _, pl_out = V.players_at(F[ok_k]["tick"])
        for _nm in ("Tsujisawa", "Hiyoshi"):
            _pid = C.target_pid.get(_nm)
            if _pid is None:
                continue
            t = next((x for x in pl_out if x["pid"] == _pid), None)
            named_state[_nm] = (None if t is None else dict(
                lx=round(t["lx"], 2), ay=round(t["ay"], 2), lane5=lane5_of(t["lx"]),
                in_box=in_box(t["lx"], t["ay"], halfL),
                central_box=bool(in_box(t["lx"], t["ay"], halfL) and abs(t["lx"]) <= 9.16)))
        tsuji_state = named_state.get("Tsujisawa")
        out.append(dict(
            clock=clock(F[k]["dt"]), minute=round(F[k]["dt"] / 240, 1),
            receiver=C.who(pid, team), receiver_pid=pid,
            side_attack_basis="左" if rx > 0 else "右",
            side_note="相手の攻撃基準。ノジマから見た左右は逆",
            lx=round(rx, 2), depth_m=round(halfL - ry, 2),
            facing_goal_deg=(C.facing_goal(V, rf["period"], recv) if recv and rf else None),
            nearest_defender=C.who(near["pid"], V.def_team) if near else None,
            nearest_defender_m=round(near["_d"], 2) if near else None,
            inner_goal_side_defender=C.who(closer["pid"], V.def_team) if closer else None,
            inner_goal_side_defender_m=round(closer["_d"], 2) if closer else None,
            outcome=outcome,
            seconds_to_outcome=round((F[ok_k]["dt"] - F[k]["dt"]) / 4, 2),
            box_at_reception=box_state(k), box_at_outcome=box_state(ok_k),
            tsujisawa_at_outcome=tsuji_state, named_at_outcome=named_state,
            crosses_in_window=len(crosses),
            cross_completed=sum(x["receiverSlot"] != FM.EVENT_NO_RECEIVER for x in crosses),
            shots_in_window=len(shots),
            xg_in_window=round(sum(x.get("_xg", 0.0) for x in shots), 4),
            goals_in_window=sum(x["eventType"] == 1 for x in shots),
            score_state=V.score_state(F[k]), _k=k))
    return out


def receptions(C, team, pid=None):
    """受け手のあるパス/クロス完了（セットプレー除く）の受領一覧。"""
    V, F, halfL = C.V[team], C.F, C.halfL
    out = []
    for e in C.M.events:
        if (e["team"] != team or e["eventType"] not in PASS + CROSS
                or e["receiverSlot"] == FM.EVENT_NO_RECEIVER
                or e["flags"] & (FM.CORNER_BIT | FM.FK_BIT)
                or (pid is not None and e["receiverId"] != pid)):
            continue
        k = C.M.by_tick.get(e["completionTick"])
        if k is None or F[k]["per"] != F[e["_i"]]["per"]:
            continue
        rf, plist = V.players_at(F[k]["tick"])
        p = next((x for x in plist if x["pid"] == e["receiverId"]), None)
        lx, ay = (p["lx"], p["ay"]) if p else V.ball(F[k])
        deg_goal = C.facing_goal(V, rf["period"], p) if p and rf else None
        deg_atk = (angle_between(V.body_vector(rf["period"], p["angle"]), (0.0, 1.0))
                   if p and rf else None)
        nd = min((math.hypot(x["lx"] - lx, x["ay"] - ay) for x in plist
                  if x["team"] == V.def_team), default=None)
        out.append(dict(k=k, e=e, pid=e["receiverId"], lx=round(lx, 2), ay=round(ay, 2),
                        zone=f'{FM.third_of(ay, halfL) if ay > -halfL/3 else "ディフェンシブサード"}'
                             f'・{lane5_of(lx)}',
                        facing_goal_deg=deg_goal, facing_attack_deg=deg_atk,
                        nearest_opp_m=round(nd, 2) if nd is not None else None,
                        speed_ms=p["speed_ms"] if p else None))
    return out


# ============================================================ 検証3 攻撃トランジション
def regains(C, team, entries):
    """F-05の定義（直前が相手保持、1本目、セーフティ条件、15/30秒窓）。"""
    V, F, halfL = C.V[team], C.F, C.halfL
    ent_by_a = {r["_a"]: r for r in entries}
    out = []
    for p in C.phases[team]:
        a, b = p["a"], p["b"]
        j = a - 1
        while j >= 0 and F[j]["per"] == F[a]["per"] and F[j]["poss"] is None:
            j -= 1
        if j < 0 or F[j]["per"] != F[a]["per"] or F[j]["poss"] != V.def_team:
            continue
        f0, (bx, by) = F[a], V.ball(F[a])
        dist = [e for e in C.M.events if e["team"] == team and a <= e["_i"] <= b
                and e["eventType"] in PASS + CROSS and not (e["flags"] & FM.THROW_BIT)]
        first = dist[0] if dist else None
        safety = recv = direction = None
        r_deg = r_dist = None
        if first is None:
            cls = "1本目なし（パス/クロス試行なし）"
        else:
            end = C.ev_xy(V, first, end=True)
            g = (end[1] - C.ev_xy(V, first)[1]) if end else None
            direction = None if g is None else "後ろ" if g < -2 else "前" if g > 2 else "横"
            if first["receiverSlot"] == FM.EVENT_NO_RECEIVER:
                cls = "1本目が通らなかった（受け手なし）"
            else:
                k = C.M.by_tick.get(first["completionTick"], first["_i"])
                rf, plist = V.players_at(F[k]["tick"])
                rp = next((x for x in plist if x["pid"] == first["receiverId"]), None)
                recv = C.who(first["receiverId"], team)
                if rp is not None and rf:
                    r_deg = angle_between(V.body_vector(rf["period"], rp["angle"]), (0.0, 1.0))
                    ds = [math.hypot(x["lx"] - rp["lx"], x["ay"] - rp["ay"]) for x in plist
                          if x["team"] == V.def_team]
                    r_dist = round(min(ds), 2) if ds else None
                safety = bool(r_dist is not None and r_dist >= 3
                              and r_deg is not None and r_deg <= 90)
                if safety:
                    cls = "セーフティへ繋げた（最寄り相手3m以上・攻撃方向と90度以内）"
                elif r_dist is None or r_deg is None:
                    cls = "通ったが判定材料欠け（向き/距離が取れない）"
                else:
                    why = []
                    if r_dist < 3:
                        why.append("寄せの最中（最寄り相手3m未満）")
                    if r_deg > 90:
                        why.append("受けた後に前を向けない（90度超）")
                    cls = "通ったがセーフティ条件を満たさない: " + "・".join(why)
        def window(sec):
            kk = min(C.k_after(a, sec), b)
            sh = C.shots_in(team, a, kk)
            return dict(shots=len(sh), xg=round(sum(e.get("_xg", 0.0) for e in sh), 4),
                        max_ay=round(max(V.ball(F[x])[1] for x in range(a, kk + 1)), 2))
        w15, w30 = window(15), window(30)
        ent = ent_by_a.get(a)
        out.append(dict(
            clock=clock(f0["dt"]), minute=round(f0["dt"] / 240, 1),
            regain_lx=round(bx, 2), regain_ay=round(by, 2),
            regain_zone=f'{"ファイナルサード" if by > halfL/3 else "ミドルサード" if by >= -halfL/3 else "ディフェンシブサード"}・{lane5_of(bx)}',
            first_class=cls, safety=safety, first_direction=direction,
            first_receiver=recv, receiver_nearest_opp_m=r_dist,
            receiver_facing_attack_deg=r_deg,
            seconds_to_first=(round((F[first["_i"]]["dt"] - f0["dt"]) / 4, 2)
                              if first else None),
            advance_15s_m=round(w15["max_ay"] - by, 2),
            reached_ft_15s=bool(w15["max_ay"] > halfL / 3),
            shots_15s=w15["shots"], xg_15s=w15["xg"],
            shots_30s=w30["shots"], xg_30s=w30["xg"],
            box_entry_same_phase=ent is not None,
            entry_run_fwd=ent["run_fwd"] if ent else None,
            entry_clock=ent["clock"] if ent else None,
            entry_entrant=ent["entrant"] if ent else None,
            score_state=V.score_state(f0), _a=a, _b=b))
    return out


def sasai_block(C, team):
    """Sasai同定時は本人の受領ゾーンと次のプレー、未了時は右ハーフスペース
    受領をスロット別に出して同定を再確認へ回す。"""
    V, F, halfL = C.V[team], C.F, C.halfL
    pid = C.target_pid.get("Sasai")

    def scene(r):
        k = r["k"]
        ph = C.phase_of(team, k)
        b = ph["b"] if ph else k
        nxt = next((e for e in C.M.events if e["team"] == team and k < e["_i"] <= b
                    and e["playerId"] == r["pid"] and e["eventType"] in BALL_EV), None)
        sh = C.shots_in(team, k, b)
        end = C.ev_xy(V, nxt, end=True) if nxt else None
        return dict(clock=clock(F[k]["dt"]), player=C.who(r["pid"], team), zone=r["zone"],
                    lx=r["lx"], ay=r["ay"], facing_goal_deg=r["facing_goal_deg"],
                    nearest_opp_m=r["nearest_opp_m"],
                    next_action=ev_kind(nxt) if nxt else "なし（局面内で蹴っていない）",
                    next_seconds=(round((F[nxt["_i"]]["dt"] - F[k]["dt"]) / 4, 2)
                                  if nxt else None),
                    next_gain_m=(round(end[1] - r["ay"], 2) if end else None),
                    next_completed=(bool(nxt["receiverSlot"] != FM.EVENT_NO_RECEIVER)
                                    if nxt and nxt["eventType"] in PASS + CROSS else None),
                    phase_shots_after=len(sh),
                    phase_xg_after=round(sum(e.get("_xg", 0.0) for e in sh), 4))
    if pid is not None:
        rs = receptions(C, team, pid)
        scenes = [scene(r) for r in rs]
        ft_rhs = [s for s in scenes if s["zone"] == "ファイナルサード・右ハーフスペース"]
        return dict(identified=True, receptions=len(scenes),
                    zones=counter(scenes, "zone"),
                    ft_right_half_space=ft_rhs, scenes=scenes)
    rs = [r for r in receptions(C, team)
          if r["zone"] == "ファイナルサード・右ハーフスペース"]
    scenes = [scene(r) for r in rs]
    return dict(identified=False,
                note="Sasai同定未了（--roster 無し/一意でない）。ファイナルサード"
                     "右ハーフスペース受領を全選手・スロット別に出す。名前は推測しない",
                ft_right_half_space_by_player=counter(scenes, "player"),
                ft_right_half_space=scenes, scenes=[])


# ============================================================ 検証4 失った後15秒＋セットプレー
def losses(C, team, origin_rows):
    """ファイナルサードでシュートもセットプレー獲得もなく保持が終わり、
    次の保持が相手だった局面。検証1の起点（_a）で対応づく。"""
    V, F, halfL = C.V[team], C.F, C.halfL
    VO = C.V[V.def_team]
    org = {r["_a"]: r for r in origin_rows}
    out = []
    for p in C.phases[team]:
        a, ob = p["a"], p["ob"]
        if ob < a or p["kind"] or C.shots_in(team, a, ob):
            continue
        lx, ay = V.ball(F[ob])
        if ay <= halfL / 3:
            continue
        j = ob + 1
        while j < len(F) and F[j]["per"] == F[ob]["per"] and F[j]["poss"] is None:
            j += 1
        if j >= len(F) or F[j]["per"] != F[ob]["per"] or F[j]["poss"] != V.def_team:
            continue
        o = org.get(a)
        # 内側へ戻そうとして失った近似: 局面最後の自軍パスがワイドから内側へで受け手なし
        last_pass = [e for e in C.M.events if e["team"] == team and a <= e["_i"] <= ob
                     and e["eventType"] in PASS]
        inward_try = False
        if last_pass and last_pass[-1].get("traj"):
            e = last_pass[-1]
            klx, _ = C.ev_xy(V, e); elx, eay = C.ev_xy(V, e, end=True)
            inward_try = bool(abs(klx) > 20.16 and abs(elx) <= 20.16
                              and e["receiverSlot"] == FM.EVENT_NO_RECEIVER)
        end_k = C.k_after(ob, 15)
        seg = C.seg_supply_events(ob, end_k)
        opp_ball = [(x, *VO.ball(F[x])) for x in range(ob, end_k + 1)]
        central_k = next((x for x, x_lx, x_ay in opp_ball[1:]
                          if abs(x_lx) <= 9.16 and x_ay > -halfL / 3
                          and C.controlled(VO, x, seg)), None)
        ft_k = next((x for x, _, x_ay in opp_ball[1:] if x_ay > halfL / 3), None)
        regain_k = next((x for x in range(ob + 1, end_k + 1) if F[x]["poss"] == team), None)
        sh = C.shots_in(V.def_team, ob, end_k)
        nxt_ev = next((e for e in C.M.events if ob < e["_i"] <= end_k
                       and e["eventType"] in BALL_EV), None)
        out.append(dict(
            clock=clock(F[ob]["dt"]), minute=round(F[ob]["dt"] / 240, 1),
            loss_lx=round(lx, 2), loss_depth_m=round(halfL - ay, 2),
            loss_lane5=lane5_of(lx),
            inward_attempt_last_pass=inward_try,
            origin_failed_inward=(o["failed_inward_pass"] if o else None),
            origin_clock=o["clock"] if o else None,
            origin_category=o["category"] if o else None,
            restart_hint=("スローイン再開の可能性" if nxt_ev and nxt_ev["flags"] & FM.THROW_BIT
                          else "セットプレー再開の可能性"
                          if nxt_ev and nxt_ev["flags"] & (FM.CORNER_BIT | FM.FK_BIT) else None),
            opp_advance_15s_m=round(max(x[2] for x in opp_ball) - opp_ball[0][2], 2),
            central_control_15s=central_k is not None,
            seconds_to_central=(round((F[central_k]["dt"] - F[ob]["dt"]) / 4, 2)
                                if central_k is not None else None),
            opp_ft_15s=ft_k is not None,
            seconds_to_opp_ft=(round((F[ft_k]["dt"] - F[ob]["dt"]) / 4, 2)
                               if ft_k is not None else None),
            regained_15s=regain_k is not None,
            conceded_shots_15s=len(sh),
            conceded_xg_15s=round(sum(e.get("_xg", 0.0) for e in sh), 4),
            score_state=V.score_state(F[ob]), _a=a, _ob=ob))
    return out


def setpieces(C):
    """コーナー全部＋ファイナルサードのFK（両軍、流れと混ぜない別欄）。

    こぼれ球の操作化: 配球の後の最初のボールイベント＝最初の接触、
    その次のボールイベントの実行者＝こぼれを拾った選手（15秒以内）。
    直接シュートのFKは配球自体がシュートで、次がこぼれになる。
    自陣・ミドルサードのFKは本数だけ数えて明細から外す。
    """
    F, halfL = C.F, C.halfL
    out, skipped = [], collections.Counter()
    for e in C.M.events:
        if not (e["flags"] & (FM.CORNER_BIT | FM.FK_BIT)):
            continue
        team, V = e["team"], C.V[e["team"]]
        kind = "コーナー" if e["flags"] & FM.CORNER_BIT else "FK"
        lx, ay = C.ev_xy(V, e)
        if kind == "FK" and ay <= halfL / 3:
            skipped[f"{'ノジマ' if team == C.noj else '相手'}の自陣・ミドルサードFK"] += 1
            continue
        k, end_k = e["_i"], C.k_after(e["_i"], 15)
        after = [x for x in C.M.events if k < x["_i"] <= end_k and x["eventType"] in BALL_EV]
        direct = e["eventType"] in SHOT
        contact = None if direct else (after[0] if after else None)
        rest = after if direct else after[1:]
        second = rest[0] if rest else None
        sh = [x for x in C.M.events if k <= x["_i"] <= end_k and x["eventType"] in SHOT]

        def who_ev(x):
            return None if x is None else dict(
                team="ノジマ" if x["team"] == C.noj else "相手",
                player=C.who(x["playerId"], x["team"]), kind=ev_kind(x),
                clock=clock(F[x["_i"]]["dt"]),
                seconds_after=round((F[x["_i"]]["dt"] - F[k]["dt"]) / 4, 2))
        out.append(dict(
            clock=clock(F[k]["dt"]), team="ノジマ" if team == C.noj else "相手",
            kind=kind, direct_shot=direct, kicker=C.who(e["playerId"], team),
            kick_lx=round(lx, 2), kick_depth_m=round(halfL - ay, 2),
            first_contact=who_ev(contact), second_ball=who_ev(second),
            shots_15s=[dict(team="ノジマ" if x["team"] == C.noj else "相手",
                            player=C.who(x["playerId"], x["team"]),
                            xg=round(x.get("_xg", 0.0), 4), goal=x["eventType"] == 1)
                       for x in sh],
            xg_15s_own=round(sum(x.get("_xg", 0.0) for x in sh if x["team"] == team), 4)))
    return out, dict(skipped)


def cross_rows(C, team):
    """クロス明細（蹴ったレーン別・弾道・開始位置・エリア内人数・完了有無）。"""
    V, F, halfL = C.V[team], C.F, C.halfL
    out = []
    for e in C.M.events:
        if e["team"] != team or e["eventType"] not in CROSS \
                or e["flags"] & (FM.CORNER_BIT | FM.FK_BIT):
            continue
        k = e["_i"]
        lx, ay = C.ev_xy(V, e)
        comp = C.M.by_tick.get(e["completionTick"])
        height = None
        if comp is not None and 0 < e["completionTick"] - e["tick"] <= 32:
            zs = [C.M.raw_by_tick[F[j]["tick"]]["ballZ"] / 100
                  for j in range(min(k + 1, comp), comp + 1) if F[j]["tick"] in C.M.raw_by_tick]
            height = round(max(zs), 2) if zs else None
        _, plist = V.players_at(F[k]["tick"])
        out.append(dict(
            clock=clock(F[k]["dt"]), player=C.who(e["playerId"], team),
            kicked_lane5=lane5_of(lx), kicked_lx=round(lx, 2),
            kicked_depth_m=round(halfL - ay, 2),
            height_m=height, height_class=FM.height_class(height) if height is not None else None,
            completed=e["receiverSlot"] != FM.EVENT_NO_RECEIVER,
            receiver=(C.who(e["receiverId"], team)
                      if e["receiverSlot"] != FM.EVENT_NO_RECEIVER else None),
            att_box=sum(1 for x in plist if x["team"] == team and x["slot"] != V.gk_own
                        and in_box(x["lx"], x["ay"], halfL)),
            def_box=sum(1 for x in plist if x["team"] == V.def_team and x["slot"] != V.gk_def
                        and in_box(x["lx"], x["ay"], halfL))))
    return out


# ============================================================ facts（事実表と従指標）
def load_table(C, team):
    """出場時間・走行距離（フレーム位置の積算。期間の切れ目と10m超の跳びは除く）。

    終了時コンディションはパーサーが読むフレームに無く、ここでは測れない。
    先発/交代は最初・最後に居た時刻からの推定で、布陣画面の代わりではない。
    """
    seen = {}
    for rf in C.M.raw:
        for p in rf["players"]:
            if not p[4] or p[2] != team:
                continue
            s = seen.setdefault(p[1], dict(first=rf, last=rf, frames=0, dist=0.0,
                                            prev=None, per=None))
            s["last"] = rf; s["frames"] += 1
            xy = (p[3], p[5])
            if s["prev"] is not None and s["per"] == rf["period"]:
                d = math.hypot(xy[0] - s["prev"][0], xy[1] - s["prev"][1])
                if d <= 10:
                    s["dist"] += d
            s["prev"], s["per"] = xy, rf["period"]
    rows = []
    for pid, s in seen.items():
        mins = (s["last"]["displayTick"] - s["first"]["displayTick"]) / 240  # 表示時刻で換算
        rows.append(dict(player=C.who(pid, team), pid=pid,
                         from_clock=clock(s["first"]["displayTick"]),
                         to_clock=clock(s["last"]["displayTick"]),
                         minutes=round(mins, 1), distance_m=round(s["dist"]),
                         m_per_min=round(s["dist"] / mins, 1) if mins else None,
                         condition=None))
    return sorted(rows, key=lambda r: (r["from_clock"], -r["minutes"]))


def facts(C, ent, ft_rows, crosses):
    F, halfL = C.F, C.halfL
    teams = {}
    for label, team in (("ノジマ", C.noj), ("相手", C.opp)):
        V = C.V[team]
        sh = [e for e in C.M.events if e["team"] == team and e["eventType"] in SHOT]
        teams[label] = dict(
            goals=sum(e["eventType"] == 1 for e in sh),
            goal_scenes=[dict(clock=clock(F[e["_i"]]["dt"]),
                              player=C.who(e["playerId"], team),
                              xg=round(e.get("_xg", 0.0), 4),
                              setpiece=bool(e["flags"] & (FM.CORNER_BIT | FM.FK_BIT)))
                         for e in sh if e["eventType"] == 1],
            shots=len(sh), shots_by_type=dict(collections.Counter(
                str(e["eventType"]) for e in sh)),
            xg=round(sum(e.get("_xg", 0.0) for e in sh), 3),
            ft_phases=len(ft_rows[label]),
            crosses=len(crosses[label]),
            crosses_completed=sum(r["completed"] for r in crosses[label]),
            corners=sum(1 for e in C.M.events if e["team"] == team
                        and e["flags"] & FM.CORNER_BIT),
            possession_frames=sum(1 for f in F if f["poss"] == team),
            score_state_phases=dict(collections.Counter(
                V.score_state(F[p["a"]]) for p in C.phases[team] if p["ob"] >= p["a"])),
            score_state_shots=dict(collections.Counter(
                V.score_state(F[e["_i"]]) for e in sh)))
    poss_total = sum(t["possession_frames"] for t in teams.values())
    for t in teams.values():
        t["possession_pct"] = round(100 * t["possession_frames"] / poss_total, 1) \
            if poss_total else None
    bands = []
    for lo in range(0, 90, 15):
        # 最終バンド（75分〜）は90分超のアディショナルタイム分も含める
        # （バンド名の「延長分含む」のとおり。90分超のフレームを落とさない）
        fs = [f for f in F if lo <= f["dt"] / 240
              and (lo == 75 or f["dt"] / 240 < lo + 15)]
        n = sum(1 for f in fs if f["poss"] in ("home", "away"))
        bands.append(dict(
            band=f"{lo}〜{lo + 15}分" + ("（延長分含む）" if lo == 75 else ""),
            nojima_possession_pct=(round(100 * sum(f["poss"] == C.noj for f in fs) / n, 1)
                                   if n else None),
            frames=len(fs)))
    # 従指標（ノジマの進入。T-07卒業後の従指標としてだけ）
    def rate(rs, pred):
        return dict(n=len(rs), hit=sum(1 for r in rs if pred(r)),
                    pct=round(100 * sum(1 for r in rs if pred(r)) / len(rs), 1) if rs else None)
    e_noj = ent["ノジマ"]
    sub = dict(
        entry_edge={k: rate([r for r in e_noj if r["edge"] == k],
                            lambda r: r["entrant_pid"] is not None)
                    for k in sorted({r["edge"] for r in e_noj if r["edge"]})},
        entry_edge_note="hit＝受け手・保持者が同定できた進入（供給が通った代理）",
        run_fwd_entries=sum(1 for r in e_noj if r["run_fwd"]),
        entries=len(e_noj),
        ft_entry_lane_shot={k: rate([r for r in ft_rows["ノジマ"] if r["lane"] == k],
                                    lambda r: r["shots"] > 0)
                            for k in ("中央", "ハーフスペース", "ワイド")},
        ft_entry_lane_note="入口レーン別にシュートにつながった割合（従指標のみ）")
    return dict(teams=teams, time_bands=bands, sub_indicators=sub,
                load={"ノジマ": load_table(C, C.noj), "相手": load_table(C, C.opp)},
                unmeasurable=[
                    "枠内シュート: 測れない。シュート種別2〜5の内訳定義が正本"
                    "（FORMAT.md／fmlens_metrics.py）に無いため、種別別の本数だけ出す",
                    "空中戦のゾーン別勝率: 測れない。.fmlensのイベント種別に空中戦の"
                    "勝敗が無い（試合後スタッツ画面が別途必要）",
                    "終了時コンディション: 測れない。パーサーが読むフレームに無い"
                    "（選手スタッツ画面が別途必要）",
                    "実際のスタメン・控え・交代の確定: フレーム在場からの推定まで。"
                    "控えで出なかった選手は.fmlensに出ない（布陣画面が必要）"])


# ============================================================ Markdown断片
def table(headers, rows):
    if not rows:
        return "（該当なし。分母は上の数値を参照）\n"
    s = "| " + " | ".join(headers) + " |\n|" + "---|" * len(headers) + "\n"
    for r in rows:
        s += "| " + " | ".join("—" if x is None else str(x).replace("|", "／")
                               for x in r) + " |\n"
    return s


def kv(d):
    return "、".join(f"{k} {v}" for k, v in d.items()) or "なし"


def definition_line(json_path, rec):
    return (f"定義の版: FORMAT.md第9節（xGシュート単位帰属・セットプレー除外区間方式・"
            f"レーン境界9.16/20.16m・速度4.5m/s超/向き45度以内・ゴール角度±3.66m・"
            f"lx+＝そのチームの左）＋fmlens_metrics.py（2026-12-11固定）。"
            f"身体の向きはfmlensのangleで機械集計、番兵値361は全選手フレーム"
            f"{rec['player_frames']}件中{rec['angle_sentinel_361']}件を除外。"
            f"局面単位の明細JSON: `{json_path}`。記録のみで目標化しない、"
            f"定性の最終判断はここでは出さない。\n")


def md_sections(C, R, json_path):
    rec, S = R["recording"], {}
    dl = definition_line(json_path, rec)
    f = R["facts"]
    s = [dl, "\n**事実表**（90分制。保持率はpossessionフレーム比、公式値ではない）\n"]
    s.append(table(["", "得点", "xG", "シュート", "ファイナルサード到達局面",
                    "クロス（完了）", "コーナー", "保持率%"],
                   [[k, t["goals"], t["xg"], t["shots"], t["ft_phases"],
                     f'{t["crosses"]}（{t["crosses_completed"]}）', t["corners"],
                     t["possession_pct"]] for k, t in f["teams"].items()]))
    for k, t in f["teams"].items():
        s.append(f"- {k}の得点: " + ("、".join(
            f'{g["clock"]} {g["player"]}（xG{g["xg"]}'
            + ("、セットプレー）" if g["setpiece"] else "）")
            for g in t["goal_scenes"]) or "なし")
            + f'。シュート種別別 {kv(t["shots_by_type"])}（種別1＝得点）'
            + f'。スコア状態別の局面 {kv(t["score_state_phases"])}／シュート '
            + f'{kv(t["score_state_shots"])}\n')
    s.append("\n時間帯別（ノジマ保持率%）: " + "、".join(
        f'{b["band"]} {b["nojima_possession_pct"]}' for b in f["time_bands"]) + "\n")
    si = f["sub_indicators"]
    s.append(f'\n**従指標**（記録のみ）: ノジマのエリア進入{si["entries"]}局面中'
             f'走って前向き{si["run_fwd_entries"]}局面。入った線別（分母／受け手・保持者が'
             f'同定できた分）: ' + "、".join(f'{k} {v["hit"]}/{v["n"]}'
                                             for k, v in si["entry_edge"].items())
             + '。入口レーン別にシュートへつながった割合（T-07卒業後の従指標としてだけ）: '
             + "、".join(f'{k} {v["hit"]}/{v["n"]}（{v["pct"]}%）'
                         for k, v in si["ft_entry_lane_shot"].items()) + "\n")
    s.append("\n**出場と負荷（ノジマ、フレーム在場からの推定）**\n")
    s.append(table(["選手", "在場", "分", "走行距離m", "m/分"],
                   [[r["player"], f'{r["from_clock"]}〜{r["to_clock"]}', r["minutes"],
                     r["distance_m"], r["m_per_min"]] for r in f["load"]["ノジマ"]]))
    s.append("\n測れない分（0で埋めない）:\n" + "".join(f"- {x}\n" for x in f["unmeasurable"]))
    s.append(f'\n記録の状態: フレーム{rec["frames"]}、期間 ' + "、".join(
        f'{k}: {v["from_clock"]}〜{v["to_clock"]}' for k, v in rec["periods"].items())
        + f'。0.5秒超のフレーム欠け{len(rec["frame_gaps"])}区間'
        + ("（" + "、".join(f'{g["from_clock"]}〜{g["to_clock"]}' for g in rec["frame_gaps"][:10])
           + "）" if rec["frame_gaps"] else "")
        + f'、22人未満のフレーム{rec["frames_under_22_players"]}、'
        f'フレーム欠けイベント{rec["events_without_frame"]}/{rec["events_total"]}件。'
        "欠けは未記録として扱い推測で埋めていない。\n")
    S["facts"] = "".join(s)

    v1, org, ent = R["v1"], R["v1"]["origins"], R["v1"]["entries"]
    s = [dl, f'\n**主指標（起点分母、t20-hypothesis-c-denominatorと同一物差し）**: '
             f'ファイナルサード到達{v1["reconcile"].get("ファイナルサード到達局面", 0)}局面中、'
             f'起点{len(org)}局面（分母）。起点なしの内訳: '
             + kv({k[5:]: v for k, v in v1["reconcile"].items() if k.startswith("起点なし")})
             + f'。起点1回あたりxG {v1["xg_per_origin"]}（xG合計{v1["xg_total"]}／{len(org)}）、'
             f'シュート局面{v1["shot_phases"]}/{len(org)}、セットプレー獲得は別欄で'
             f'{kv(v1["setpiece_won"]) if v1["setpiece_won"] else "0局面"}、'
             f'保持終了後15秒以内の被シュート合計{v1["conceded_shots_15s"]}本・'
             f'被xG合計{v1["conceded_xg_15s"]}（局面が近接すれば同じ被シュートが複数起点に付く）。\n'
             f'\n- 起点時点の内側受け手: {kv(counter(org, "receiver_stratum"))}（分母{len(org)}）\n'
             f'- 競合する終わり方の全部: {kv(counter(org, "category"))}\n'
             f'- 内側へ移行 {sum(r["inward"] for r in org)}/{len(org)}、うち5秒以内 '
             f'{sum(bool(r["transition_within_5s"]) for r in org)}。'
             f'内側へのパス試行失敗（近似）{sum(r["failed_inward_pass"] for r in org)}局面。'
             "5秒は集計の区切りで試合中の期限ではない。\n"
             f'- シートの問いへの区分: {kv(counter(org, "reading"))}\n\n']
    s.append(table(["時刻", "保持者", "側/深さm", "内側受け手", "移行（秒）", "終わり方",
                    "線", "xG", "相手エリア内 起点→進入"],
                   [[r["clock"], r["carrier"], f'{r["origin_side"]}/{r["origin_depth_m"]}',
                     r["receiver_stratum"],
                     (f'{r["transition_how"]}（{r["seconds_to_transition"]}秒）'
                      if r["inward"] else "なし"),
                     r["category"], r["edge"], r["xg"],
                     f'{r["opp_in_box_at_origin"]}→{r["opp_in_box_at_entry"]}']
                    for r in org]))
    s.append(f'\n**進入後の続き**（1局面の最初の進入{len(ent)}局面。目視メモの全進入とは'
             "分母が違うため、時刻で突き合わせる）: "
             + kv(counter(ent, "mechanical_class"))
             + f'。結末: {kv(counter(ent, "outcome"))}。'
             "2秒は集計の区切りで、早く打たせる根拠にもしない。\n\n")
    s.append(table(["時刻", "進入者", "入り方", "線/場所", "速度m/s", "向き度",
                    "走って前向き", "区分", "打つ角度", "結末", "xG"],
                   [[r["clock"], r["entrant"], r["how"], f'{r["edge"]}／{r["where"]}',
                     r["speed_ms"], r["facing_goal_deg"], r["run_fwd"],
                     r["mechanical_class"],
                     (f'{r["goal_angle_deg"]}度（{r["goal_angle_class"]}）'
                      if r["goal_angle_deg"] is not None else None),
                     r["outcome_time"] or r["outcome"], r["xg"]] for r in ent]))
    S["v1"] = "".join(s)

    v2 = R["v2"]
    s = [dl, "\n" + v2["premise"] + "\n",
         f'\n**相手のファイナルサード・ワイド受領{len(v2["scenes"])}場面**'
         f'（{"対象選手のみ" if v2["targets_identified"] else "同定未了のため全選手"}、'
         "窓は局面終了か15秒の早い方）: " + kv(counter(v2["scenes"], "outcome"))
         + "。大外へ追いやれた場面は守備成功として数え、クロス本数の多さを"
           "そのまま守備失敗と読まない。誰が閉じたかは最寄り守備者・距離の代理量までで、"
           "意図の断定は2D観察に残す。受領が続く場面では窓が重なり、同じクロスが"
           "複数場面に付くことがある（本数は下のクロス明細が正）。\n\n"]
    s.append(table(["時刻", "受け手", "側（相手基準）/深さm", "最寄り守備者",
                    "内側・ゴール側の守備者", "結末", "エリア内 中央/ファー/守備",
                    "被シュート/xG（窓）"],
                   [[r["clock"], r["receiver"], f'{r["side_attack_basis"]}/{r["depth_m"]}',
                     f'{r["nearest_defender"]}（{r["nearest_defender_m"]}m）',
                     (f'{r["inner_goal_side_defender"]}（{r["inner_goal_side_defender_m"]}m）'
                      if r["inner_goal_side_defender"] else "居ない"),
                     r["outcome"],
                     f'{r["box_at_outcome"]["att_central_box"]}/'
                     f'{r["box_at_outcome"]["att_far_side_box"]}/'
                     f'{r["box_at_outcome"]["def_box"]}'
                     + (f'（中央: {"・".join(r["box_at_outcome"]["att_central_players"])}）'
                        if r["box_at_outcome"]["att_central_players"] else ""),
                     f'{r["shots_in_window"]}/{r["xg_in_window"]}'] for r in v2["scenes"]]))
    if v2["targets_identified"] and len(v2["all_wide_scenes"]) > len(v2["scenes"]):
        s.append(f'\n上の表は検証2の対象選手（Endo／Salvador）の'
                 f'{len(v2["scenes"])}/{len(v2["all_wide_scenes"])}場面だけで、'
                 f'対象外{len(v2["all_wide_scenes"]) - len(v2["scenes"])}場面は'
                 "JSONの v2.all_wide_scenes に全件ある。実際の配置が予想布陣と"
                 "違った場合（例: Hiyoshi中央・Tsujisawa左でTsujisawaがワイドで"
                 "受ける）は、検証文言を書き換えず、対象外場面を別行で読む"
                 "（シート検証2「実際の中央の受け手を別行で記録する」）。\n")
    s.append(f'\n相手クロス{len(v2["crosses"])}本（セットプレー除く、蹴ったレーン別 '
             + kv(counter(v2["crosses"], "kicked_lane5")) + "、弾道 "
             + kv(counter(v2["crosses"], "height_class"))
             + f'、完了{sum(r["completed"] for r in v2["crosses"])}本）。明細はJSON。'
             f'中央（|lx|<=9.16m）からの被シュート{v2["central_shots_conceded"]["shots"]}本・'
             f'被xG{v2["central_shots_conceded"]["xg"]}（相手シュート全部が分母: '
             f'{v2["central_shots_conceded"]["all_shots"]}本）。\n')
    S["v2"] = "".join(s)

    v3, rg = R["v3"], R["v3"]["regains"]
    s = [dl, f'\n**奪取局面{len(rg)}局面（分母）**: ' + kv(counter(rg, "first_class"))
         + f'。同じ局面でエリア進入{sum(r["box_entry_same_phase"] for r in rg)}局面、'
         f'うち走って前向きの進入{sum(bool(r["entry_run_fwd"]) for r in rg)}局面。'
         f'奪取後15秒の前進距離 中央値{med([r["advance_15s_m"] for r in rg])}m、'
         f'15秒以内シュート{sum(r["shots_15s"] for r in rg)}本・xG'
         f'{round(sum(r["xg_15s"] for r in rg), 3)}、30秒以内'
         f'{sum(r["shots_30s"] for r in rg)}本・xG{round(sum(r["xg_30s"] for r in rg), 3)}'
         "（同じシュートが複数局面に付くことはない。窓は同一局面内）。\n\n"
         "該当シーンはファイナルサード到達（15秒）・シュート・エリア進入のあった局面"
         "（全件はJSON）:\n\n"]
    hot = [r for r in rg if r["reached_ft_15s"] or r["shots_30s"] or r["box_entry_same_phase"]]
    s.append(table(["時刻", "奪取ゾーン", "1本目", "受け手", "前進15秒m", "シュート/xG 30秒",
                    "進入（走って前向き）"],
                   [[r["clock"], r["regain_zone"], r["first_class"], r["first_receiver"],
                     r["advance_15s_m"], f'{r["shots_30s"]}/{r["xg_30s"]}',
                     (f'{r["entry_clock"]} {r["entry_entrant"]}（{r["entry_run_fwd"]}）'
                      if r["box_entry_same_phase"] else None)] for r in hot]))
    sb = v3["sasai"]
    if sb["identified"]:
        s.append(f'\n**Sasai受領{sb["receptions"]}回**（ゾーン別 {kv(sb["zones"])}）。'
                 f'ファイナルサード右ハーフスペース{len(sb["ft_right_half_space"])}回:\n\n')
    else:
        s.append(f'\n**{sb["note"]}**。選手別 {kv(sb["ft_right_half_space_by_player"])}:\n\n')
    s.append(table(["時刻", "選手", "向き度", "最寄り相手m", "次のプレー", "縦差m",
                    "局面のその後シュート/xG"],
                   [[r["clock"], r["player"], r["facing_goal_deg"], r["nearest_opp_m"],
                     f'{r["next_action"]}（{r["next_seconds"]}秒後）' if r["next_seconds"]
                     is not None else r["next_action"], r["next_gain_m"],
                     f'{r["phase_shots_after"]}/{r["phase_xg_after"]}']
                    for r in sb["ft_right_half_space"]]))
    s.append("\n" + v3["opp_midfield_note"] + "\n")
    S["v3"] = "".join(s)

    v4, lo, sp = R["v4"], R["v4"]["losses"], R["v4"]["setpieces"]
    inw = [r for r in lo if r["inward_attempt_last_pass"] or r["origin_failed_inward"]]
    s = [dl, f'\n**ファイナルサードで失った局面{len(lo)}局面（分母。シュートも'
             "セットプレー獲得もなく、次の保持が相手）**。失った後15秒: "
         f'相手が中央で保持し直した{sum(r["central_control_15s"] for r in lo)}/{len(lo)}、'
         f'相手ファイナルサード進入{sum(r["opp_ft_15s"] for r in lo)}/{len(lo)}、'
         f'奪い返し{sum(r["regained_15s"] for r in lo)}/{len(lo)}、'
         f'被シュート{sum(r["conceded_shots_15s"] for r in lo)}本・被xG'
         f'{round(sum(r["conceded_xg_15s"] for r in lo), 3)}、'
         f'被前進距離 中央値{med([r["opp_advance_15s_m"] for r in lo])}m。'
         f'内側へ戻そうとして失った層（近似）{len(inw)}/{len(lo)}局面で、'
         f'被シュート{sum(r["conceded_shots_15s"] for r in inw)}本・被xG'
         f'{round(sum(r["conceded_xg_15s"] for r in inw), 3)}。'
         "局面が近接すれば15秒窓は重なる。前進距離はボール位置基準（飛行を含む）。"
         "「遅らせられたか」の判断は数値と2Dを合わせて人が行う。\n\n"]
    s.append(table(["時刻", "喪失レーン/深さm", "内側へ戻そうとした層", "検証1起点",
                    "被前進m", "中央保持（秒）", "相手FT（秒）", "被シュート/xG"],
                   [[r["clock"], f'{r["loss_lane5"]}/{r["loss_depth_m"]}',
                     bool(r["inward_attempt_last_pass"] or r["origin_failed_inward"]),
                     r["origin_clock"], r["opp_advance_15s_m"],
                     r["seconds_to_central"], r["seconds_to_opp_ft"],
                     f'{r["conceded_shots_15s"]}/{r["conceded_xg_15s"]}'] for r in lo]))
    s.append(f'\n**セットプレー別欄**（コーナー全部＋ファイナルサードのFK {len(sp)}本。'
             f'明細から外した分: {kv(v4["setpieces_skipped"]) if v4["setpieces_skipped"] else "なし"}）。'
             "こぼれ球＝最初の接触の次のボールイベント（15秒以内）の実行者。\n\n")
    s.append(table(["時刻", "軍/種別", "キッカー", "最初の接触", "こぼれを拾った",
                    "15秒内シュート", "自軍xG"],
                   [[r["clock"], f'{r["team"]}/{r["kind"]}' + ("（直接）" if r["direct_shot"] else ""),
                     r["kicker"],
                     (f'{r["first_contact"]["team"]} {r["first_contact"]["player"]}'
                      f'（{r["first_contact"]["kind"]}）' if r["first_contact"] else None),
                     (f'{r["second_ball"]["team"]} {r["second_ball"]["player"]}'
                      f'（{r["second_ball"]["kind"]}）' if r["second_ball"] else "15秒内に無し"),
                     "、".join(f'{x["team"]} {x["player"]} xG{x["xg"]}'
                               + ("・得点" if x["goal"] else "") for x in r["shots_15s"]) or "なし",
                     r["xg_15s_own"]] for r in sp]))
    s.append("\n空中戦のゾーン別勝率: 測れない（.fmlensのイベント種別に空中戦の勝敗が無い。"
             "セカンドボールの回収は上のこぼれ球欄まで）。\n")
    S["v4"] = "".join(s)
    return S


MARKERS = ("facts", "v1", "v2", "v3", "v4")


def inject_sheet(sheet_path, sections):
    """同じidのSTARTとENDの間だけを置き換える（冪等）。マーカー行自体と
    外側（検証文言・予想との整合・ユーザー定性判断・判定・再確認リスト・
    未記録区間欄）には触らない。マーカーが一意でなければ何も書かずに止まる。"""
    p = pathlib.Path(sheet_path).expanduser()
    text = p.read_text(encoding="utf-8")
    for mid in MARKERS:
        a = f"<!-- POSTMATCH-VERIFICATION:START {mid} -->"
        b = f"<!-- POSTMATCH-VERIFICATION:END {mid} -->"
        if text.count(a) != 1 or text.count(b) != 1 or text.index(a) > text.index(b):
            raise SystemExit(f"マーカー {mid} が一意でない/順序が違う。シートは書き換えていない")
    for mid in MARKERS:
        a = f"<!-- POSTMATCH-VERIFICATION:START {mid} -->"
        b = f"<!-- POSTMATCH-VERIFICATION:END {mid} -->"
        i, j = text.index(a) + len(a), text.index(b)
        text = text[:i] + "\n" + sections[mid].rstrip() + "\n" + text[j:]
    p.write_text(text, encoding="utf-8")
    return str(p)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("fmlens")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--nojima", choices=("home", "away"),
                    help="仙台戦はアウェイ＝away。未指定ならファイル名から推定して警告")
    ap.add_argument("--opponent", default="マイナビ仙台レディース")
    ap.add_argument("--date", default=None)
    ap.add_argument("--roster", default=None,
                    help='JSON: {"players": {"Endo": {"pid": 123}, "Sasai": '
                         '{"frame_slot": 8}}, "_names_by_pid": {"123": "Endo"}}')
    ap.add_argument("--sheet", default=None,
                    help="指定したときだけ、そのシートのマーカー区間へ流し込む")
    args = ap.parse_args()
    C = Ctx(args)
    out_dir = pathlib.Path(args.out_dir).expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)

    ent_rec, ft_rows, ent = {}, {}, {}
    for label, team in (("ノジマ", C.noj), ("相手", C.opp)):
        recs, fts, diag = extract_entries(C.M, C.m, team, label)
        ent_rec[label], ft_rows[label] = diag, fts
        ent[label] = entry_scenes(C, team, recs)
    org, reconcile = origins(C, C.noj)
    org_opp, reconcile_opp = origins(C, C.opp)
    crosses = {"ノジマ": cross_rows(C, C.noj), "相手": cross_rows(C, C.opp)}
    targets = {n: C.target_pid[n] for n in ("Endo", "Salvador") if n in C.target_pid}
    wide_all = wide_receptions(C, C.opp)
    wide = ([r for r in wide_all if r["receiver_pid"] in set(targets.values())]
            if targets else wide_all)
    VO = C.V[C.opp]
    opp_shots = [e for e in C.M.events if e["team"] == C.opp and e["eventType"] in SHOT]
    central = [e for e in opp_shots if abs(C.ev_xy(VO, e)[0]) <= 9.16]
    rg = regains(C, C.noj, ent["ノジマ"])
    sp, sp_skipped = setpieces(C)
    rec = recording_state(C)
    F = facts(C, ent, ft_rows, crosses)
    if C.load_warnings:
        rec["load_warnings"] = C.load_warnings
    if not C.has_positions:
        rec["position_data"] = False
        F["unmeasurable"].append(
            "選手位置データ: この .fmlens には選手位置が記録されていない"
            "（全フレーム0人）。位置依存の指標（出場・負荷表、エリア内人数、"
            "受領位置）は測れない。イベント・ボール由来の基本量のみ集計した")

    mid_notes = []
    for name in ("Imai", "Briede"):
        pid = C.target_pid.get(name)
        if pid is None:
            mid_notes.append(f"{name}が前を向いて受けた回数: 測れない（同定未了。"
                             "--roster に pid が必要）")
        else:
            rs = receptions(C, C.opp, pid)
            mid_notes.append(
                f'{name}受領{len(rs)}回中、ゴール中央と45度以内で前向き'
                f'{sum(1 for r in rs if (r["facing_goal_deg"] or 999) <= 45)}回'
                f'（ゾーン別 {kv(counter(rs, "zone"))}）')

    identified = [n for n in TARGETS if n in C.target_pid]
    identified += [n for n in C.target_pid if n not in TARGETS]  # Hiyoshi等、名簿の追加分も記録に残す
    missing = [n for n in TARGETS if n not in C.target_pid]
    R = dict(
        match=dict(date=C.m["date"], opponent=C.m["opponent"], nojima=C.noj,
                   fmlens=C.m["path"], halfL=C.halfL),
        roster=dict(identified={n: C.target_pid[n] for n in identified},
                    unidentified=missing, notes=C.roster_notes),
        recording=rec,
        facts=F,
        v1=dict(origins=org, reconcile=reconcile, entries=ent["ノジマ"],
                opponent_origins=org_opp, opponent_reconcile=reconcile_opp,
                opponent_entries=ent["相手"],
                xg_total=round(sum(r["xg"] for r in org), 3),
                xg_per_origin=(round(sum(r["xg"] for r in org) / len(org), 4)
                               if org else None),
                shot_phases=sum(r["shots"] > 0 for r in org),
                setpiece_won=counter(org, "setpiece_won"),
                conceded_shots_15s=sum(r["conceded_shots_15s"] for r in org),
                conceded_xg_15s=round(sum(r["conceded_xg_15s"] for r in org), 3),
                caveat="内側へ移行した局面は移行に成功した局面であり、試みて失敗した"
                       "一部は移行しなかった側に残る（仮説C分母の留保そのまま）。"
                       "1試合分は記述で、群間差の判定には使わない"),
        v2=dict(scenes=wide, all_wide_scenes=wide_all,
                targets_identified=bool(targets), crosses=crosses["相手"],
                premise=("前提の記録: 実際のスタメン（Endo左・Tsujisawa中央か、"
                         "Hiyoshi中央・Tsujisawa左か、Amanoが出たか）は.fmlensだけでは"
                         "確定できない（名前が無く、控えで出なかった選手も出ない）。"
                         "布陣画面で確認してから読む。"
                         + (f'同定済み: {kv(targets)}（pid）。' if targets else
                            "Endo／Salvadorは同定未了のため、相手のワイド受領を"
                            "全選手・スロット別に出す。名前は推測しない。")
                         + ("" if "Tsujisawa" in C.target_pid else
                            "Tsujisawaも同定未了のため、エリア内中央は人数と"
                            "スロットまで（実際の中央の受け手は布陣画面で別行記録。名簿にはHiyoshiも入れると実位置が named_at_outcome に残る）。")),
                central_shots_conceded=dict(
                    shots=len(central), all_shots=len(opp_shots),
                    xg=round(sum(e.get("_xg", 0.0) for e in central), 3))),
        v3=dict(regains=rg, sasai=sasai_block(C, C.noj),
                opp_midfield_note="相手中盤: " + "。".join(mid_notes) + "。"),
        v4=dict(losses=losses(C, C.noj, org), setpieces=sp,
                setpieces_skipped=sp_skipped))
    # 事前予想（prematch-script.md 第7節）との整合材料。判定はしない
    f = R["facts"]
    R["prediction_materials"] = dict(
        source="prematch-script.md 第7節（仙台のプレスは弱く低い位置で守るため保持と"
               "ファイナルサード到達自体は作れる。3CB＋2DMは手前側の線の前が最も厚く、"
               "大外へ追いやられて戻し先を閉じられる形が相手の狙いになりうる。勝敗は"
               "内側の受け直しの用意と両AMの内側侵入を閉じられるか。先制を許しても"
               "現行維持で90分）",
        possession_pct=f["teams"]["ノジマ"]["possession_pct"],
        ft_phases={"ノジマ": f["teams"]["ノジマ"]["ft_phases"],
                   "相手": f["teams"]["相手"]["ft_phases"]},
        origins_of_ft=f'{len(org)}/{reconcile.get("ファイナルサード到達局面", 0)}',
        receiver_stratum=counter(org, "receiver_stratum"),
        opp_in_box_at_origin_median=med([r["opp_in_box_at_origin"] for r in org]),
        def_line_height_at_origin_median_m=med([r["def_line_height_m"] for r in org]),
        inward_5s=f'{sum(bool(r["transition_within_5s"]) for r in org)}/'
                   f'{sum(r["inward"] for r in org)}（移行した局面が分母）',
        opp_wide_outcomes=counter(wide, "outcome"),
        score_state_phases=f["teams"]["ノジマ"]["score_state_phases"],
        goals={"ノジマ": f["teams"]["ノジマ"]["goal_scenes"],
               "相手": f["teams"]["相手"]["goal_scenes"]},
        note="守備形（3CBか等）とプレス強度そのものはこの集計で分離していない。"
             "ラインの高さ・エリア内人数は代理量。先制後の層はスコア状態別局面と"
             "得点時刻から読む")
    recheck = []
    if missing:
        recheck.append(f"同定未了: {'／'.join(missing)}。実スタメン画面と.fmlensの"
                       "スロット/並びを突き合わせて --roster（pid推奨）を作り再実行する")
    recheck += C.roster_notes
    recheck += [
        "実際のスタメン＋控え7人・交代（予想布陣画像は受領済みで再撮影ではない。実際との差だけ）。Endo左・Tsujisawa中央か"
        "Hiyoshi中央・Tsujisawa左か、Amanoが出たか。検証2の読みの前提",
        "目視・音声メモの進入場面と、検証1の機械区分（1局面の最初の進入のみ）を"
        "時刻で突き合わせる。2回目以降の進入・セットプレー由来の進入は機械分母に無い",
        "検証2で「誰が閉じたか」は最寄り守備者の代理量。担当と意図は2Dで確認する",
        "検証4の「内側へ戻そうとして失った」は最後のパス軌道からの近似。"
        "運びで内側へ入って奪われた分は入っていない",
        "空中戦・枠内シュート・終了時コンディションは.fmlensで測れない"
        "（factsの測れない分）。スタッツ画面で補うか欄を落とす",
        "セットプレーは実際に蹴った選手だけ記録する（セットプレー分析の撮影は毎回パスで、担当の確定はしない）",
        "先制を許した場合は現行維持で90分通したかの確認（戦術変更の監査欄は人の記録）"]
    if rec["frame_gaps"]:
        recheck.append(f'未記録区間: 0.5秒超のフレーム欠け{len(rec["frame_gaps"])}区間'
                       "（JSONの recording.frame_gaps）。シートの未記録区間欄へ人が転記する")
    if rec["events_without_frame"]:
        recheck.append(f'フレーム欠けイベント{rec["events_without_frame"]}件は集計に入っていない')
    for t, d in rec["xg_diag"].items():
        if d["shots"] != d["xg_steps"]:
            recheck.append(f'xG帰属: {t}はシュート{d["shots"]}本と累積xGの段差'
                           f'{d["xg_steps"]}件が合わず貪欲対応。xGは近似として読む')
    R["recheck_list"] = recheck

    json_path = out_dir / "postmatch-verification.json"
    json_path.write_text(json.dumps(R, ensure_ascii=False, indent=1, default=str),
                         encoding="utf-8")
    sections = md_sections(C, R, json_path)
    md = [f'# 試合後検証集計 {C.m["date"]} {C.m["opponent"]}（ノジマ={C.noj}）\n\n',
          "シートへ流し込むのは下の5マーカー区間だけ（--sheet 指定時）。"
          "末尾の予想整合材料と再確認リストは、シートの該当欄へ人が転記・判定する材料で、"
          "スクリプトはシートのその欄に触らない。\n"]
    for mid in MARKERS:
        md.append(f"\n<!-- POSTMATCH-VERIFICATION:START {mid} -->\n"
                  + sections[mid].rstrip()
                  + f"\n<!-- POSTMATCH-VERIFICATION:END {mid} -->\n")
    md.append("\n## 事前予想との整合材料（判定はしない）\n\n```json\n"
              + json.dumps(R["prediction_materials"], ensure_ascii=False, indent=1)
              + "\n```\n\n## 未検証・未記録の再確認リスト\n\n"
              + "".join(f"- {x}\n" for x in recheck))
    md_path = out_dir / "postmatch-verification.md"
    md_path.write_text("".join(md), encoding="utf-8")
    print(f"JSON {json_path}\nMD   {md_path}")
    print(f'起点{len(org)} 進入{len(ent["ノジマ"])} 相手ワイド受領{len(wide)} '
          f'奪取{len(rg)} 喪失{len(R["v4"]["losses"])} セットプレー{len(sp)} '
          f'同定済み{identified or "なし"}')
    if args.sheet:
        print("シートへ流し込み（マーカー区間だけ）:", inject_sheet(args.sheet, sections))


if __name__ == "__main__":
    main()

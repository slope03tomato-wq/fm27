#!/usr/bin/env python3
"""RB大宮戦（2029-11-18）試合後検証集計。検証項目V1〜V6の判断材料を一回で出す。

検証項目の正本は同じフォルダの match-sheet.md 試合後節（検証1〜6）と
postmatch-verification-procedure.md（実装仕様、Q-1269）。項目を増やしたり
言い換えたりしない。本スクリプトは定性の最終判断を出さず、数値・該当
シーン（90分制時刻・選手/スロット・区分）・予想との整合材料・未検証/
未記録の再確認リストまでを JSON + Markdown断片（マーカー区間つき、
シートへ流し込み・置換可能）で出す。決定C維持（設定変更の根拠にしない。
記録・検証のみ）。

V1〜V6（手順書「定義」節どおり）:
 V1（C-20）大宮の得点経路とクロス成功率を材料側と同じ形で1試合分追加する。
   得点経路は得点局面の起点側の供給がクロスかどうかと、得点者が中央3人
   （Kadowaki・Čule・Hasuwa）かそれ以外かで分ける。クロス成功率は大宮の
   クロス試行本数を分母、受け手に届いた本数を分子とする（材料側の画面
   スタッツの数え方との定義差は出力に1行明記し、混ぜない）。
 V2（C-21）Nishio の出場時間帯と得点・シュート関与。75分以降は別欄。
   出場しなかった場合は「出場なし」と記録し、0で埋めない。
 V3（C-22、観察）大宮の決定機数と得点数の対応を記録するに留める。決定機は
   公式スタッツ画面の表示が正で、.fmlens だけでは数えない（--clear-chances
   で公式値を渡した場合だけその値を記録する。無ければ「測れない＋理由」）。
 V4 先発発表で固定した大宮の右サイド対象選手の右からの供給（クロス・
   キーパスの本数と届いた本数）。「右」は大宮基準の右（ノジマから見た左）。
 V5（条件つき）戦術提案候補1（MFRのマークを常に）を採用した場合のみ。
   --adopted-candidate1 を付けた場合だけ集計し、付けなければ区間には
   「不採用のため集計対象外」と書く。
 V6（条件つき）戦術提案候補2（GKのプレスを常に）を採用した場合のみ。
   --adopted-candidate2 を付けた場合だけ、大宮GK Craig のロング配球割合と
   回収先をセレッソ戦付録Cと同一定義（配球＝GKのパス/クロス、ロング＝
   軌道の始点から終点までの距離40m以上、回収先＝受け手の所属）で記録する。

物差し（既存定義の再利用。新規の境界は作らない）:
 - FORMAT.md 第9節 / fmlens_metrics.py（2026-12-11固定）: xGはシュート
   単位帰属のみ、セットプレー除外は除外区間方式、エリア到達はシュート
   弾道を除く、レーン境界 |lx|<=9.16 中央/<=20.16 ハーフスペース/ワイド、
   左右は座標監査済み規則（lx+＝そのチームの左。相手基準は両軸反転）、
   身体の向きは fmlens の angle で機械集計し番兵値361の除外数を明記する。
 - 土台の抽出は仙台戦 postmatch-verification.py と同じく
   t20-opponent-contrast-2026-12-11.py の冒頭部をそのまま実行して借りる。

同定: --roster JSON があれば Nishio／中央3人／V4対象選手／Craig を pid
（推奨）または frame_slot で同定する。V4の対象選手名は roster の
"_v4_target" か --v4-target で指定する（先発発表で固定した名前）。
名簿が無い項目は「同定未了」でスロット別に出し、再確認リストへ入れる。
推測で名前を付けない。記録欠けは未記録として明示し、推測で埋めない。

使い方:
  python3 postmatch-verification.py <試合.fmlens> --out-dir <出力先> \
      --nojima home --opponent RB大宮アルディージャ --date 2029-11-18 \
      [--roster roster.json] [--sheet match-sheet.md] \
      [--adopted-candidate1] [--adopted-candidate2] [--clear-chances N]
出力: <出力先>/postmatch-verification.json と postmatch-verification.md
（Markdown断片のマーカーはシートの約束どおり
<!-- POSTMATCH-VERIFICATION:START <id> --> 〜 END <id>、
id=facts/v1/v2/v3/v4/v5/v6。--sheet 指定時だけ、同じidの間だけを
置き換える。再実行は冪等で、マーカーが一意でなければ何も書かずに止まる）
"""
import argparse, collections, json, math, pathlib, statistics as st, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
BASE = HERE.parents[1]                      # files/
sys.path.insert(0, str(BASE))
import fmlens_metrics as FM  # noqa: E402

# ------------------------------------------------ 既存抽出の土台をそのまま借りる
# 仙台戦スクリプトと同じやり方（定義不変、内部参照のみ追加）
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

CENTRAL3 = ("Kadowaki", "Čule", "Hasuwa")   # V1の中央3人（match-sheet検証1の文言どおり）
GK_LONG_M = 40.0                            # セレッソ戦付録Cのロング配球の境界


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


def ev_kind(e):
    return ("シュート" if e["eventType"] in SHOT else "クロス" if e["eventType"] in CROSS
            else "パス" if e["eventType"] in PASS else "種別24（クリア等）")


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
                  "（大宮戦はホーム＝home。手順書どおり明示を推奨）", file=sys.stderr)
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
        self.v4_target_name = getattr(args, "v4_target", None)
        self.v5_target_name = getattr(args, "v5_target", None)
        if args.roster:
            r = json.loads(pathlib.Path(args.roster).expanduser().read_text(encoding="utf-8"))
            if self.v4_target_name is None:
                self.v4_target_name = r.get("_v4_target")
            if self.v5_target_name is None:
                self.v5_target_name = r.get("_v5_target")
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




# ============================================================ V1 得点経路＋クロス成功率
def goal_routes(C):
    """大宮の得点局面: 供給がクロスか、得点者が中央3人か。

    供給の操作化: 得点シュートと同じオープンプレー局面内で、シュートより
    前の最後の大宮のパス/クロスを「起点側の供給」とする。セットプレー
    由来（供給またはシュートにコーナー/FKフラグ）は別区分に分ける。
    """
    V, F = C.V[C.opp], C.F
    central_pids = {C.target_pid[n] for n in CENTRAL3 if n in C.target_pid}
    out = []
    goals = [e for e in C.M.events if e["team"] == C.opp and e["eventType"] == 1]
    for e in goals:
        ph = C.phase_of(C.opp, e["_i"])
        supply = None
        if ph is not None:
            prev = [x for x in C.M.events if x["team"] == C.opp
                    and ph["a"] <= x["_i"] < e["_i"] and x["eventType"] in PASS + CROSS]
            supply = prev[-1] if prev else None
        sp = bool(e["flags"] & (FM.CORNER_BIT | FM.FK_BIT)) or \
            bool(supply is not None and supply["flags"] & (FM.CORNER_BIT | FM.FK_BIT))
        pid = e["playerId"]
        if pid in central_pids:
            group = "中央3人（Kadowaki・Čule・Hasuwa）"
        elif pid in C.names:
            group = "中央3人以外（同定済み）"
        else:
            group = "同定未了（中央3人かは名簿が無いため判定できない）"
        out.append(dict(
            clock=clock(F[e["_i"]]["dt"]), minute=round(F[e["_i"]]["dt"] / 240, 1),
            scorer=C.who(pid, C.opp), scorer_pid=pid, scorer_group=group,
            supply_kind=(ev_kind(supply) if supply else "供給イベントなし（こぼれ・単独等）"),
            supplier=(C.who(supply["playerId"], C.opp) if supply else None),
            supply_clock=(clock(F[supply["_i"]]["dt"]) if supply else None),
            route=("セットプレー由来" if sp else
                   "クロス供給" if supply is not None and supply["eventType"] in CROSS else
                   "クロス以外の供給" if supply is not None else "供給イベントなし"),
            setpiece=sp, xg=round(e.get("_xg", 0.0), 4)))
    return out


def cross_summary(rows):
    n = len(rows)
    done = sum(1 for r in rows if r["completed"])
    return dict(total=n, completed=done,
                rate_pct=round(100 * done / n, 1) if n else None,
                by_lane=counter(rows, "kicked_lane5"))


# ============================================================ V2 Nishio
def player_appearance(C, team, pid):
    """フレーム在場からの出場時間帯（布陣画面の代わりではない）。"""
    seen = [rf for rf in C.M.raw
            if any(p[4] and p[1] == pid and p[2] == team for p in rf["players"])]
    if not seen:
        return None
    first, last = seen[0], seen[-1]
    return dict(from_clock=clock(first["displayTick"]), to_clock=clock(last["displayTick"]),
                minutes=round((last["displayTick"] - first["displayTick"]) / 240, 1),
                started=first["displayTick"] <= C.M.raw[0]["displayTick"] + 4,
                frames=len(seen))


def player_block(C, team, pid, label):
    """1選手のシュート・得点関与（局面単位）と75分以降の別欄。"""
    F = C.F
    shots = [e for e in C.M.events if e["team"] == team and e["playerId"] == pid
             and e["eventType"] in SHOT]
    inv = []
    for p in C.phases[team]:
        mine = [e for e in C.M.events if e["team"] == team and p["a"] <= e["_i"] <= p["b"]
                and e["playerId"] == pid and e["eventType"] in BALL_EV]
        if not mine:
            continue
        sh = C.shots_in(team, p["a"], p["b"])
        if sh:
            inv.append(dict(clock=clock(F[mine[0]["_i"]]["dt"]),
                            minute=round(F[mine[0]["_i"]]["dt"] / 240, 1),
                            touches=len(mine), phase_shots=len(sh),
                            phase_xg=round(sum(x.get("_xg", 0.0) for x in sh), 4),
                            phase_goals=sum(x["eventType"] == 1 for x in sh)))
    def shot_row(e):
        return dict(clock=clock(F[e["_i"]]["dt"]), minute=round(F[e["_i"]]["dt"] / 240, 1),
                    xg=round(e.get("_xg", 0.0), 4), goal=e["eventType"] == 1)
    all_shots = [shot_row(e) for e in shots]
    return dict(player=label, appearance=player_appearance(C, team, pid),
                shots=len(shots), xg=round(sum(e.get("_xg", 0.0) for e in shots), 3),
                goals=sum(e["eventType"] == 1 for e in shots),
                shot_scenes=all_shots,
                shots_after_75=[s for s in all_shots if s["minute"] >= 75],
                involvements=inv,
                involvements_after_75=[s for s in inv if s["minute"] >= 75])


def slotwise_block(C, team):
    """同定未了時のスロット別: 出場表＋選手別シュート。名前は推測しない。"""
    rows = load_table(C, team)
    by_pid = {}
    for e in C.M.events:
        if e["team"] == team and e["eventType"] in SHOT:
            d = by_pid.setdefault(e["playerId"], dict(shots=0, xg=0.0, goals=0))
            d["shots"] += 1; d["xg"] += e.get("_xg", 0.0)
            d["goals"] += e["eventType"] == 1
    for r in rows:
        d = by_pid.get(r["pid"])
        r["shots"] = d["shots"] if d else 0
        r["xg"] = round(d["xg"], 3) if d else 0.0
        r["goals"] = d["goals"] if d else 0
    return rows


# ============================================================ V4 右サイド供給
def supply_rows(C, team, pid=None):
    """クロスとキーパスの一覧。キーパス＝同じ局面で次の自軍ボールイベントが
    シュートになったパス/クロス（操作化として明記）。側はキック位置の
    レーン（そのチーム基準。lx+＝左なので右は lx<0）。"""
    V, F = C.V[team], C.F
    out = []
    tev = sorted((e for e in C.M.events if e["team"] == team and e["eventType"] in BALL_EV),
                 key=lambda e: e["_i"])
    nxt_shot = {}
    for i, e in enumerate(tev):
        if e["eventType"] in PASS + CROSS:
            nxt = tev[i + 1] if i + 1 < len(tev) else None
            ph_e, ph_n = C.phase_of(team, e["_i"]), (C.phase_of(team, nxt["_i"]) if nxt else None)
            nxt_shot[e["eventIndex"]] = bool(
                nxt is not None and nxt["eventType"] in SHOT and ph_e is not None
                and ph_n is not None and ph_e["n"] == ph_n["n"])
    for e in tev:
        if e["eventType"] not in PASS + CROSS or (pid is not None and e["playerId"] != pid):
            continue
        is_cross = e["eventType"] in CROSS
        if not is_cross and not nxt_shot.get(e["eventIndex"]):
            continue
        lx, ay = C.ev_xy(V, e)
        out.append(dict(
            clock=clock(F[e["_i"]]["dt"]), minute=round(F[e["_i"]]["dt"] / 240, 1),
            player=C.who(e["playerId"], team), player_pid=e["playerId"],
            kind="クロス" if is_cross else "キーパス",
            side="右" if lx < 0 else "左" if lx > 0 else "中央",
            lx=round(lx, 2), depth_m=round(C.halfL - ay, 2),
            final_third=ay > C.halfL / 3,
            completed=e["receiverSlot"] != FM.EVENT_NO_RECEIVER,
            receiver=(C.who(e["receiverId"], team)
                      if e["receiverSlot"] != FM.EVENT_NO_RECEIVER else None),
            setpiece=bool(e["flags"] & (FM.CORNER_BIT | FM.FK_BIT))))
    return out


# ============================================================ V5 受領スペル（条件つき）
def reception_spells(C, team, pid):
    """対象選手の受領スペル: 局面を受領のまとまりとし、内側進行（受領後の
    本人の次のボールイベントで |lx| が小さくなる側へ進んだ／中央・
    ハーフスペースへ入った）とボックス到達（同じ局面で本人がエリア内に
    入った、または局面がエリア到達した）を数える操作化。"""
    V, F, halfL = C.V[team], C.F, C.halfL
    rs = receptions(C, team, pid)
    spells = {}
    for r in rs:
        ph = C.phase_of(team, r["k"])
        key = ph["n"] if ph else ("単独", r["k"])
        spells.setdefault(key, []).append(r)
    out = []
    for key, grp in spells.items():
        first = grp[0]
        ph = C.phase_of(team, first["k"])
        b = ph["b"] if ph else first["k"]
        inward = False
        for r in grp:
            nxt = next((e for e in C.M.events if e["team"] == team and r["k"] < e["_i"] <= b
                        and e["playerId"] == pid and e["eventType"] in BALL_EV), None)
            if nxt is not None:
                end = C.ev_xy(V, nxt, end=True)
                if end and abs(end[0]) < abs(r["lx"]):
                    inward = True
        box = any(in_box(r["lx"], r["ay"], halfL) for r in grp) or \
            any(in_box(*V.ball(F[j]), halfL) for j in range(first["k"], b + 1))
        out.append(dict(clock=clock(F[first["k"]]["dt"]),
                        minute=round(F[first["k"]]["dt"] / 240, 1),
                        receptions=len(grp), first_zone=first["zone"],
                        inward_progression=inward, box_reached=box,
                        phase_shots=len(C.shots_in(team, first["k"], b))))
    return dict(spells=out, total_spells=len(out), total_receptions=len(rs),
                inward=sum(s["inward_progression"] for s in out),
                box_reached=sum(s["box_reached"] for s in out))


# ============================================================ V6 GK配球（条件つき）
def gk_distributions(C, team, pid):
    """セレッソ戦付録Cと同一定義: GKのパス/クロス全件、ロング＝軌道の
    始点から終点までの距離40m以上、回収先＝受け手の所属（自軍/相手/なし）。"""
    V, F = C.V[team], C.F
    rows = []
    for e in C.M.events:
        if e["team"] != team or e["playerId"] != pid or e["eventType"] not in PASS + CROSS:
            continue
        if not e.get("traj"):
            continue
        dist = math.hypot(e["traj"][-1][0] - e["lat"], e["traj"][-1][1] - e["lon"])
        if e["receiverSlot"] == FM.EVENT_NO_RECEIVER:
            recv_team = "受け手なし"
        else:
            recv_team = "自軍（大宮）" if e["receiverId"] in C.pid_slot and \
                C.pid_team.get(e["receiverId"]) == team else "相手（ノジマ）"
        lx, ay = C.ev_xy(V, e)
        rows.append(dict(clock=clock(F[e["_i"]]["dt"]), dist_m=round(dist, 1),
                         long=dist >= GK_LONG_M, receiver_team=recv_team,
                         receiver=(C.who(e["receiverId"], team)
                                   if e["receiverSlot"] != FM.EVENT_NO_RECEIVER else None),
                         start_lx=round(lx, 2), start_depth_m=round(C.halfL - ay, 2)))
    longs = [r for r in rows if r["long"]]
    return dict(total=len(rows), long=len(longs),
                long_rate_pct=round(100 * len(longs) / len(rows), 1) if rows else None,
                long_recovery=counter(longs, "receiver_team"), rows=rows)


# ============================================================ facts
def facts(C, ft_rows, crosses):
    F = C.F
    teams = {}
    for label, team in (("ノジマ", C.noj), ("相手", C.opp)):
        V = C.V[team]
        sh = [e for e in C.M.events if e["team"] == team and e["eventType"] in SHOT]
        ps = [e for e in C.M.events if e["team"] == team and e["eventType"] in PASS]
        teams[label] = dict(
            goals=sum(e["eventType"] == 1 for e in sh),
            goal_scenes=[dict(clock=clock(F[e["_i"]]["dt"]),
                              player=C.who(e["playerId"], team),
                              xg=round(e.get("_xg", 0.0), 4),
                              setpiece=bool(e["flags"] & (FM.CORNER_BIT | FM.FK_BIT)))
                         for e in sh if e["eventType"] == 1],
            shots=len(sh), passes=len(ps),
            shots_by_type=dict(collections.Counter(str(e["eventType"]) for e in sh)),
            xg=round(sum(e.get("_xg", 0.0) for e in sh), 3),
            ft_phases=len(ft_rows[label]),
            crosses=sum(1 for e in C.M.events if e["team"] == team
                        and e["eventType"] in CROSS),
            crosses_completed=sum(1 for e in C.M.events if e["team"] == team
                                  and e["eventType"] in CROSS
                                  and e["receiverSlot"] != FM.EVENT_NO_RECEIVER),
            crosses_open_play=len(crosses[label]),
            crosses_open_play_completed=sum(r["completed"] for r in crosses[label]),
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
    return dict(teams=teams, time_bands=bands,
                load={"ノジマ": load_table(C, C.noj), "相手": load_table(C, C.opp)},
                unmeasurable=[
                    "決定機数: 測れない。公式スタッツ画面の表示が正で、.fmlensだけでは"
                    "数えない（V3。--clear-chances で公式値を渡した場合だけ記録する）",
                    "枠内シュート: 測れない。シュート種別2〜5の内訳定義が正本"
                    "（FORMAT.md／fmlens_metrics.py）に無いため、種別別の本数だけ出す",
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
            f"レーン境界9.16/20.16m・lx+＝そのチームの左）＋fmlens_metrics.py"
            f"（2026-12-11固定）。身体の向きはfmlensのangleで機械集計、番兵値361は"
            f"全選手フレーム{rec['player_frames']}件中{rec['angle_sentinel_361']}件を除外。"
            f"局面単位の明細JSON: `{json_path}`。記録のみで目標化しない、"
            f"定性の最終判断はここでは出さない。\n")


def md_sections(C, R, json_path):
    rec, S = R["recording"], {}
    dl = definition_line(json_path, rec)
    f = R["facts"]
    s = [dl, "\n**事実表**（90分制。保持率はpossessionフレーム比、公式値ではない）\n"]
    s.append(table(["", "得点", "xG", "シュート", "パス", "ファイナルサード到達局面",
                    "クロス（完了）", "コーナー", "保持率%"],
                   [[k, t["goals"], t["xg"], t["shots"], t["passes"], t["ft_phases"],
                     f'{t["crosses"]}（{t["crosses_completed"]}）', t["corners"],
                     t["possession_pct"]] for k, t in f["teams"].items()]))
    s.append("クロス欄はセットプレー配球を含む全試行（基本量の照合用）。"
             "オープンプレーのみの本数・完了はJSONの crosses_open_play／"
             "crosses_open_play_completed（V1の分母はこちら）。\n")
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

    v1 = R["v1"]
    cs = v1["cross_summary"]
    s = [dl, f'\n**大宮の得点{v1["goals"]}点**（経路の内訳: {kv(counter(v1["goal_routes"], "route"))}）。'
             f'得点者の内訳: {kv(counter(v1["goal_routes"], "scorer_group"))}。'
             f'中央集中の再現は「得点に占める中央3人の割合」で見るが、同定できない'
             "得点は分母の扱いを分けて読む（1試合分は記述。C-20の判定は候補台帳側の"
             "蓄積で扱う）。\n\n"]
    s.append(table(["時刻", "得点者", "得点者区分", "供給", "供給者", "経路", "xG"],
                   [[r["clock"], r["scorer"], r["scorer_group"], r["supply_kind"],
                     r["supplier"], r["route"], r["xg"]] for r in v1["goal_routes"]]))
    s.append(f'\n**大宮のクロス成功率（fmlens定義）**: {cs["completed"]}/{cs["total"]}'
             f'（{cs["rate_pct"]}%）。分母＝大宮のクロス試行{cs["total"]}本'
             "（オープンプレー。セットプレー配球はオープンプレー集計から除外する"
             f'全体ルールで除く。配球を含む全クロス試行は{v1["cross_all_total"]}本で、'
             "factsの基本量はこちらで照合する）、分子＝受け手に届いた本数。蹴ったレーン別 "
             + kv(cs["by_lane"]) + "。明細はJSONの v1.crosses。\n"
             "- 定義差の明記: 材料側の「クロス成功率18%以下が5試合」は画面スタッツ"
             "（公式集計）の数え方であり、上のfmlens定義（受け手の有無）と一致するかは"
             "未確認。一致しない可能性があるため両定義を併記し、混ぜない。\n")
    S["v1"] = "".join(s)

    v2 = R["v2"]
    s = [dl, "\n"]
    if v2["status"] == "出場なし":
        s.append("**Nishio: 出場なし**（名簿のpidがこの試合のフレームに居ない）。"
                 "0で埋めず「出場なし」として記録する。布陣画面で控えだったかは"
                 "別途確認が要る（.fmlensには出ない）。\n")
    elif v2["status"] == "同定未了":
        s.append("**Nishio: 同定未了**（--roster に Nishio の pid が無い）。"
                 "大宮の全選手をスロット別に出す。名前は推測しない。"
                 "実スタメン画面と突き合わせて名簿を作り再実行する。\n\n")
        s.append(table(["選手（スロット）", "在場", "分", "シュート", "xG", "得点"],
                       [[r["player"], f'{r["from_clock"]}〜{r["to_clock"]}', r["minutes"],
                         r["shots"], r["xg"], r["goals"]] for r in v2["slotwise"]]))
    else:
        b = v2["block"]
        ap = b["appearance"]
        s.append(f'**Nishio出場**: {ap["from_clock"]}〜{ap["to_clock"]}（{ap["minutes"]}分、'
                 + ("先発" if ap["started"] else "交代投入（フレーム在場からの推定）")
                 + f'）。シュート{b["shots"]}本・xG{b["xg"]}・得点{b["goals"]}。'
                 f'得点・シュート関与局面{len(b["involvements"])}件。\n\n')
        s.append(table(["時刻", "関与局面のシュート", "局面xG", "局面得点"],
                       [[i["clock"], i["phase_shots"], i["phase_xg"], i["phase_goals"]]
                        for i in b["involvements"]]))
        s.append(f'\n**75分以降の別欄**: シュート{len(b["shots_after_75"])}本'
                 f'（{kv({x["clock"]: x["xg"] for x in b["shots_after_75"]}) if b["shots_after_75"] else "なし"}）、'
                 f'関与局面{len(b["involvements_after_75"])}件。材料の実例（90分・90+2分の'
                 "得点）に合わせた線であり、この1試合だけで傾向とは言わない。\n")
    S["v2"] = "".join(s)

    v3 = R["v3"]
    s = [dl, f'\n**大宮の得点{v3["omiya_goals"]}点／ノジマの得点{v3["nojima_goals"]}点**'
             "（対応の記録のみ。決定力の評価には使わない）。\n"]
    if v3["clear_chances"] is None:
        s.append("\n**決定機数: 測れない**。決定機の定義は公式スタッツ画面の表示が正で、"
                 ".fmlensだけでは数えない。公式スタッツ画像が届けば --clear-chances で"
                 "公式値を記録する。得点経路の内訳（セットプレー・こぼれ球等）を分ける"
                 "材料が無い限り、決定力の評価には使わない（観察の登録に留める）。\n")
    else:
        s.append(f'\n**決定機数（公式スタッツ画面の値）: {v3["clear_chances"]}**。'
                 f'得点{v3["omiya_goals"]}点との対応を記録するに留め、得点経路の内訳を'
                 "分ける材料が無い限り決定力の評価には使わない。\n")
    s.append("\n大宮の得点シーン: " + ("、".join(
        f'{g["clock"]} {g["player"]}' for g in f["teams"]["相手"]["goal_scenes"]) or "なし") + "\n")
    S["v3"] = "".join(s)

    v4 = R["v4"]
    s = [dl, "\n「右」は大宮基準の右（ノジマから見た左）。座標は大宮の View で"
             "変換済み（lx+＝大宮の左、右からの供給は lx<0）。キーパス＝同じ局面で"
             "次の自軍ボールイベントがシュートになったパス/クロス（操作化）。\n"]
    if v4["status"] == "同定未了":
        s.append(f'\n**対象選手: 同定未了**（対象名 {v4["target_name"] or "未指定"}。'
                 "先発発表で固定した名前を --v4-target か roster の _v4_target で渡し、"
                 "pid を名簿へ入れる）。大宮の右（ファイナルサード）からの供給を"
                 "全選手・スロット別に出す。名前は推測しない。\n\n")
        s.append(table(["選手（スロット）", "供給本数", "届いた本数", "クロス", "キーパス"],
                       [[r["player"], r["total"], r["completed"], r["crosses"], r["key_passes"]]
                        for r in v4["slotwise_right_ft"]]))
    else:
        rr = v4["right"]
        s.append(f'\n**対象選手 {v4["target_name"]}**: 右からの供給{rr["total"]}本'
                 f'（クロス{rr["crosses"]}・キーパス{rr["key_passes"]}）、'
                 f'届いた本数{rr["completed"]}本。全サイドの供給は{ v4["all"]["total"]}本。\n\n')
        s.append(table(["時刻", "種別", "側", "届いたか", "受け手"],
                       [[r["clock"], r["kind"], r["side"], r["completed"], r["receiver"]]
                        for r in v4["rows"] if r["side"] == "右"]))
    S["v4"] = "".join(s)

    v5 = R["v5"]
    s = [dl, "\n"]
    if v5["status"] == "不採用":
        s.append("**不採用のため集計対象外**（戦術提案候補1: MFRのマークを常に。"
                 "採用した場合のみ --adopted-candidate1 で集計する）。\n")
    elif v5["status"] == "同定未了":
        s.append(f'**対象選手: 同定未了**（対象名 {v5["target_name"] or "未指定"}。'
                 "roster に対象選手の pid が必要）。採用は記録されたが、同定できるまで"
                 "数値は出さない。\n")
    else:
        sp = v5["spells"]
        s.append(f'**対象選手 {v5["target_name"]} の受領スペル{sp["total_spells"]}件**'
                 f'（受領{sp["total_receptions"]}回、内側進行{sp["inward"]}件、'
                 f'ボックス到達{sp["box_reached"]}件）。定義はV1と同系の受領スペル・'
                 "内側進行・ボックス到達の操作化（スクリプト冒頭に明記）。\n\n")
        s.append(table(["時刻", "受領回数", "最初の受領ゾーン", "内側進行", "ボックス到達"],
                       [[x["clock"], x["receptions"], x["first_zone"],
                         x["inward_progression"], x["box_reached"]] for x in sp["spells"]]))
    S["v5"] = "".join(s)

    v6 = R["v6"]
    s = [dl, "\n"]
    if v6["status"] == "不採用":
        s.append("**不採用のため集計対象外**（戦術提案候補2: GKのプレスを常に。"
                 "採用した場合のみ --adopted-candidate2 で集計する）。\n")
    else:
        d = v6["distributions"]
        s.append(f'**大宮GK（{v6["gk_label"]}）の配球{d["total"]}件中、ロング'
                 f'（40m以上）{d["long"]}件（{d["long_rate_pct"]}%）**。ロングの回収先: '
                 + kv(d["long_recovery"]) + "。定義はセレッソ戦付録Cと同一"
                 "（配球＝GKのパス/クロス、ロング＝軌道の始点から終点まで40m以上、"
                 "回収先＝受け手の所属）。事前材料が無い項目であり、この1試合の"
                 "実測を傾向として主張しない。明細はJSONの v6.distributions.rows。\n")
    S["v6"] = "".join(s)
    return S


MARKERS = ("facts", "v1", "v2", "v3", "v4", "v5", "v6")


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
                    help="大宮戦はホーム＝home。未指定ならファイル名から推定して警告")
    ap.add_argument("--opponent", default="RB大宮アルディージャ")
    ap.add_argument("--date", default=None)
    ap.add_argument("--roster", default=None,
                    help='JSON: {"players": {"Nishio": {"pid": 123}}, '
                         '"_names_by_pid": {"123": "Nishio"}, "_v4_target": "Uzawa"}')
    ap.add_argument("--sheet", default=None,
                    help="指定したときだけ、そのシートのマーカー区間へ流し込む")
    ap.add_argument("--v4-target", default=None,
                    help="V4の対象選手名（先発発表で固定。rosterの _v4_target でも可）")
    ap.add_argument("--v5-target", default=None,
                    help="V5の対象選手名（rosterの _v5_target でも可）")
    ap.add_argument("--adopted-candidate1", action="store_true",
                    help="戦術提案候補1（MFRのマークを常に）を採用した場合だけ付ける")
    ap.add_argument("--adopted-candidate2", action="store_true",
                    help="戦術提案候補2（GKのプレスを常に）を採用した場合だけ付ける")
    ap.add_argument("--clear-chances", type=int, default=None,
                    help="V3: 公式スタッツ画面の決定機数（大宮）。画面が正で、"
                         "渡した場合だけその値を記録する")
    args = ap.parse_args()
    C = Ctx(args)
    out_dir = pathlib.Path(args.out_dir).expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)

    ft_rows, crosses = {}, {}
    for label, team in (("ノジマ", C.noj), ("相手", C.opp)):
        _, fts, _diag = extract_entries(C.M, C.m, team, label)
        ft_rows[label] = fts
        crosses[label] = cross_rows(C, team)
    rec = recording_state(C)
    F = facts(C, ft_rows, crosses)
    if C.load_warnings:
        rec["load_warnings"] = C.load_warnings
    if not C.has_positions:
        rec["position_data"] = False
        F["unmeasurable"].append(
            "選手位置データ: この .fmlens には選手位置が記録されていない"
            "（全フレーム0人）。位置依存の指標（出場・負荷表、エリア内人数、"
            "受領位置）は測れない。イベント・ボール由来の基本量のみ集計した")

    # ---- V1
    routes = goal_routes(C)
    identified_central = sum(1 for r in routes if r["scorer_group"].startswith("中央3人（"))
    v1 = dict(goal_routes=routes, goals=len(routes),
              central3_goals=identified_central,
              central3_share_pct=(round(100 * identified_central / len(routes), 1)
                                  if routes else None),
              cross_summary=cross_summary(crosses["相手"]), crosses=crosses["相手"],
              cross_all_total=F["teams"]["相手"]["crosses"],
              cross_all_completed=F["teams"]["相手"]["crosses_completed"],
              cross_definition_note="材料側の画面スタッツの数え方とfmlens定義"
                                    "（受け手の有無）が一致するかは未確認。両定義を併記し混ぜない",
              caveat="1試合分は記述。C-20の判定は候補台帳側の蓄積で扱う")

    # ---- V2
    nishio_pid = C.target_pid.get("Nishio")
    if nishio_pid is not None:
        blk = player_block(C, C.opp, nishio_pid, "Nishio")
        v2 = dict(status=("出場" if blk["appearance"] else "出場なし"), block=blk)
        if blk["appearance"] is None:
            v2["status"] = "出場なし"
    else:
        v2 = dict(status="同定未了", slotwise=slotwise_block(C, C.opp),
                  note="Nishio同定未了（--roster 無し/一意でない）。スロット別に出す")

    # ---- V3
    v3 = dict(clear_chances=args.clear_chances,
              clear_chances_status=("公式スタッツ画面の値を記録" if args.clear_chances is not None
                                    else "測れない: 決定機は公式スタッツ画面の表示が正で、"
                                         ".fmlensだけでは数えない"),
              omiya_goals=F["teams"]["相手"]["goals"],
              nojima_goals=F["teams"]["ノジマ"]["goals"],
              caveat="対応の記録のみ。得点経路の内訳を分ける材料が無い限り決定力の評価に使わない")

    # ---- V4
    tname = C.v4_target_name
    tpid = C.target_pid.get(tname) if tname else None
    if tpid is not None:
        rows = supply_rows(C, C.opp, tpid)
        right = [r for r in rows if r["side"] == "右" and not r["setpiece"]]
        def agg(rs):
            return dict(total=len(rs), completed=sum(r["completed"] for r in rs),
                        crosses=sum(r["kind"] == "クロス" for r in rs),
                        key_passes=sum(r["kind"] == "キーパス" for r in rs))
        v4 = dict(status="同定済み", target_name=tname, rows=rows,
                  right=agg(right), all=agg([r for r in rows if not r["setpiece"]]))
    else:
        allrows = [r for r in supply_rows(C, C.opp)
                   if r["side"] == "右" and r["final_third"] and not r["setpiece"]]
        by = {}
        for r in allrows:
            d = by.setdefault(r["player"], dict(player=r["player"], total=0, completed=0,
                                                crosses=0, key_passes=0))
            d["total"] += 1; d["completed"] += r["completed"]
            d["crosses"] += r["kind"] == "クロス"; d["key_passes"] += r["kind"] == "キーパス"
        v4 = dict(status="同定未了", target_name=tname, rows=allrows,
                  slotwise_right_ft=sorted(by.values(), key=lambda d: -d["total"]),
                  note="対象選手は先発発表で固定してから名簿へ入れる。不確定は不確定のまま扱う")

    # ---- V5（条件つき）
    if not args.adopted_candidate1:
        v5 = dict(status="不採用", note="不採用のため集計対象外")
    else:
        v5name = C.v5_target_name
        v5pid = C.target_pid.get(v5name) if v5name else None
        if v5pid is None:
            v5 = dict(status="同定未了", target_name=v5name,
                      note="採用は記録されたが対象選手の同定が未了")
        else:
            v5 = dict(status="集計", target_name=v5name,
                      spells=reception_spells(C, C.opp, v5pid))

    # ---- V6（条件つき）
    if not args.adopted_candidate2:
        v6 = dict(status="不採用", note="不採用のため集計対象外")
    else:
        craig_pid = C.target_pid.get("Craig")
        gk_label = "Craig（名簿で同定）"
        if craig_pid is None:
            gk_pids = [pid for pid, role in C.roles[C.opp].items() if role == "GK"]
            craig_pid = gk_pids[0] if len(gk_pids) == 1 else None
            gk_label = ("GKスロット（役割代理。Craigの名簿同定は未了）"
                        if craig_pid is not None else "同定未了")
        if craig_pid is None:
            v6 = dict(status="同定未了", note="大宮GKを一意に同定できない")
        else:
            v6 = dict(status="集計", gk_label=gk_label,
                      distributions=gk_distributions(C, C.opp, craig_pid),
                      caveat="事前材料が無い項目。この1試合の実測を傾向として主張しない")

    needed = ["Nishio"] + list(CENTRAL3) + ([tname] if tname else [])
    identified = [n for n in C.target_pid]
    missing = [n for n in dict.fromkeys(needed) if n not in C.target_pid]
    R = dict(
        match=dict(date=C.m["date"], opponent=C.m["opponent"], nojima=C.noj,
                   fmlens=C.m["path"], halfL=C.halfL),
        roster=dict(identified={n: C.target_pid[n] for n in identified},
                    unidentified=missing, notes=C.roster_notes,
                    v4_target=tname, v5_target=C.v5_target_name),
        adopted=dict(candidate1=args.adopted_candidate1,
                     candidate2=args.adopted_candidate2),
        recording=rec, facts=F, v1=v1, v2=v2, v3=v3, v4=v4, v5=v5, v6=v6)
    # 予想（match-sheet検証1〜6の材料）との整合材料。判定はしない
    R["prediction_materials"] = dict(
        source="match-sheet.md 検証1〜6（Q-250棚卸しの文言どおり）",
        v1_material="直近7試合で15得点、中央3人で11/15。クロス成功率は18%以下が5試合"
                    "（画面スタッツの数え方）",
        v1_this_match=dict(goals=v1["goals"], central3_goals=v1["central3_goals"],
                           cross_rate_fmlens_pct=v1["cross_summary"]["rate_pct"],
                           cross_completed=v1["cross_summary"]["completed"],
                           cross_total=v1["cross_summary"]["total"]),
        v2_material="Nishioは先発0回・交代出場14回で今季3得点、直近7試合でも交代出場から"
                    "2得点（90分・90+2分）",
        v2_this_match=dict(status=v2["status"]),
        v3_material="直近リーグ5試合のうち決定機0が3試合、その3試合で計5得点",
        v3_this_match=dict(clear_chances=v3["clear_chances"], omiya_goals=v3["omiya_goals"]),
        v4_material="Oshima不在／Uzawa未確定。対象選手は先発発表で固定する",
        v4_this_match=dict(status=v4["status"], target_name=tname),
        v5_v6="戦術提案候補1・2は採用した場合のみ集計（不採用なら対象外）",
        note="1試合分は記述。群間差や設定変更の判定には使わない（決定C）")
    recheck = list(C.load_warnings)
    if missing:
        recheck.append(f"同定未了: {'／'.join(missing)}。実スタメン画面と.fmlensの"
                       "スロット/並びを突き合わせて --roster（pid推奨）を作り再実行する")
    recheck += C.roster_notes
    if not tname:
        recheck.append("V4の対象選手が未指定。先発発表で右サイドの実配置を確定させ、"
                       "--v4-target か roster の _v4_target で固定してから再実行する")
    recheck += [
        "V3の決定機数は公式スタッツ画像が届けば --clear-chances で公式値を記録する"
        "（.fmlensでは数えない）",
        "V5・V6は戦術提案候補1・2を採用したかどうかの一言が前提。採用した場合は"
        "--adopted-candidate1／--adopted-candidate2 を付けて再実行する",
        "V1のクロス成功率は材料側（画面スタッツ）とfmlens定義の一致を流し込み前に"
        "確認する。一致しなければ両定義を併記し混ぜない",
        "実際のスタメン＋控え・交代（時刻・選手）は布陣／選手スタッツ画面が正。"
        "フレーム在場は推定まで",
        "空中戦・枠内シュート・終了時コンディションは.fmlensで測れない"
        "（factsの測れない分）。スタッツ画面で補うか欄を落とす"]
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
          "シートへ流し込むのは下の7マーカー区間だけ（--sheet 指定時）。"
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
    print(f'得点 ノジマ{F["teams"]["ノジマ"]["goals"]}／大宮{F["teams"]["相手"]["goals"]} '
          f'V1経路{len(routes)} V2={v2["status"]} V4={v4["status"]} '
          f'V5={v5["status"]} V6={v6["status"]} 同定済み{identified or "なし"}')
    if args.sheet:
        print("シートへ流し込み（マーカー区間だけ）:", inject_sheet(args.sheet, sections))


if __name__ == "__main__":
    main()

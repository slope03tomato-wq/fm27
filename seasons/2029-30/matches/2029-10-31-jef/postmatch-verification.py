#!/usr/bin/env python3
"""千葉戦（2029-10-31、ホーム）試合後検証集計。定性検証4つの判断材料を一回で出す。

検証項目の正本は prematch-script.md 第8節（定性4つ）と付録B（定量判定表）、
展開予想は同第7節。項目を増やしたり言い換えたりしない。本スクリプトは
定性の最終判断を出さず、数値・該当シーン（90分制時刻・選手名・区分）・
事前予想との整合材料・未検証/未記録の再確認リストまでを JSON + Markdown
断片（マーカー区間つき）で出す。決定C維持（設定変更の根拠にしない。
記録・検証のみ）。

4つ（prematch-script.md 第8節の文言どおり）:
 1 非保持: ノジマのハイプレスが千葉の後方（Shimizu・CB・2DM）に届き、
   千葉がロングボールか横パスへ追いやられたか。Murphyが前を向いて
   受けた場面では、誰が寄せて、次の一本がどこへ出たか。
 2 保持: Sasaiが千葉の2DMの間で前を向いて受けられたか。受けられなかった
   場面は、受け手がいなかったのか、いたが選ばなかったのか。経路を
   閉じられたら中央へ移れたか。試合中の変更の3区間（開始〜10分／
   10分〜ハーフタイム／ハーフタイム以降）に分けて見る（試合シートの
   検証メモ）。
 3 非保持（サイドの1対1）: Lekvenが大外で受けた後、内側へ入る経路を
   Shimabukuroと誰が閉じたか。左サイドではKojimaのクロスを、Nagaoが
   上げさせる前に寄せられたか（ルチル事前検死④も判定材料）。
 4 攻撃トランジション＋終盤: 奪った直後の1本目が前向きの受け手へ
   繋がったか。75分以降に千葉が形を変えたとき、エリア内の人数合わせと、
   交代直後の最初の侵入を見逃さなかったか。
 あわせて試合中の変更（Viklundのクロス時のエリア左への走り込み）の
 発生有無・回数・結果を v4 の末尾で確認する。

物差しは仙台戦 postmatch-verification.py と同一（FORMAT.md第9節／
fmlens_metrics.py、セットプレー除外は除外区間方式、レーン境界
9.16/20.16m、速度4.5m/s超・向き45度以内、ゴール角度±3.66m、
lx+＝そのチームの左）。土台の抽出・Ctx・receptions・wide_receptions・
regains・cross_rows・load_table・facts は仙台版の関数をそのまま
再利用し、千葉戦固有の操作化（press_block／sasai_jef／late_block／
viklund_runs）は各関数の docstring に明記する。選手名は .fmlens の
メタデータから作った roster.json（全36名）で同定する。推測で名前を
付けない。記録欠けは未記録として明示する。

使い方:
  python3 postmatch-verification.py <試合.fmlens> --out-dir <出力先> \
      --nojima home --opponent ジェフユナイテッド市原・千葉レディース \
      --date 2029-10-31 --roster roster.json \
      [--cup-fmlens <カップ戦.fmlens> --cup-roster roster-cup.json] \
      [--sheet match-sheet.md]
出力: <出力先>/postmatch-verification.json と postmatch-verification.md
（Markdown断片のマーカーは <!-- POSTMATCH-VERIFICATION:START <id> --> 〜
END <id>、id=facts/v1/v2/v3/v4。--sheet 指定時だけ、同じidの間だけを
置き換える。再実行は冪等）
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
NAMED_BOX = ("Nielsen", "Ogawa")   # wide_receptions の結末時点の実位置を残す対象
PRESS_RECEIVERS = ("Shimizu", "Shiragaki", "Hasuwa", "Onuma",
                   "Tsukiji", "Ochiai", "Murphy", "Nedu")
SEGMENTS = ("開始〜10分", "10分〜ハーフタイム", "ハーフタイム以降")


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
        # 中央の受け手は名前で固定しない（2026-12-11夜Q-019の流儀）。
        # NAMED_BOX の選手は結末時点の実フレーム位置をそのまま記録する。
        # 誰が中央かは box_at_outcome の att_central_players（実配置）で読む。
        named_state = {}
        _, pl_out = V.players_at(F[ok_k]["tick"])
        for _nm in NAMED_BOX:
            _pid = C.target_pid.get(_nm)
            if _pid is None:
                continue
            t = next((x for x in pl_out if x["pid"] == _pid), None)
            named_state[_nm] = (None if t is None else dict(
                lx=round(t["lx"], 2), ay=round(t["ay"], 2), lane5=lane5_of(t["lx"]),
                in_box=in_box(t["lx"], t["ay"], halfL),
                central_box=bool(in_box(t["lx"], t["ay"], halfL) and abs(t["lx"]) <= 9.16)))
        tsuji_state = named_state.get(NAMED_BOX[0])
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
            named1_at_outcome=tsuji_state, named_at_outcome=named_state,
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
                    "実際のスタメン・控え・交代の確定: 出場の有無と時刻はフレーム在場からの"
                    "推定まで。登録18名の名前はメタデータで確定しているが、"
                    "出場しなかった選手はフレームに出ない"])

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



# ============================================================ 千葉戦の検証項目（台本§8・付録B）
def seg_of_frame(C, k):
    """試合中の変更の3区間（試合シート「試合中の変更」の検証メモ）。"""
    f = C.F[k]
    if f["per"] == 1 and f["dt"] / 240 < 10:
        return "開始〜10分"
    if f["per"] == 1:
        return "10分〜ハーフタイム"
    return "ハーフタイム以降"


# ============================================================ 検証1 非保持（千葉のビルドアップへのプレス）
def press_block(C):
    """付録B「千葉のビルドアップ」の操作化。

    分母は千葉の自陣サード開始のオープンプレー保持局面（セットプレー
    除外区間方式で切った局面のうち、開始フレームのボールが千葉基準で
    自陣サード）。結末は到達の深さで先に判定し（ファイナルサード到達
    ＞ミドルサード到達）、到達しなかった局面だけロングボール使用の
    有無で分ける。ロングボール＝パス／クロスの軌跡の弦が30m以上
    （種別10・15の終点は未実現の行き先が混ざるため、弦は近似として
    併記する。第9節17）。
    GK・CB・DMの前向き受領は receptions（受け手のあるパス／クロス
    完了）のうち受け手が対象8名で受領位置が自陣サードの分。前向きは
    攻撃方向と45度以内（facing_attack_deg）。
    Murphyの次の供給は、受領と同じ局面内でMurphy本人が次に蹴った
    ボールイベント（軌跡終点の縦差で前進量、終点レーンで行き先）。
    """
    team, V, F, halfL = C.opp, C.V[C.opp], C.F, C.halfL
    phases = []
    for p in C.phases[team]:
        a, ob = p["a"], p["ob"]
        if ob < a:
            continue
        bx, by = V.ball(F[a])
        if by > -halfL / 3:
            continue
        long_n = 0
        for e in C.M.events:
            if (e["team"] == team and a <= e["_i"] <= ob
                    and e["eventType"] in PASS + CROSS and e.get("traj")):
                s = V.conv(F[e["_i"]]["per"], *e["traj"][0])
                t = V.conv(F[e["_i"]]["per"], *e["traj"][-1])
                if math.hypot(t[0] - s[0], t[1] - s[1]) >= 30:
                    long_n += 1
        max_ay = max(V.ball(F[j])[1] for j in range(a, ob + 1))
        sh = C.shots_in(team, a, ob)
        if max_ay > halfL / 3:
            outcome = "ファイナルサード到達"
        elif max_ay > -halfL / 3:
            outcome = "ミドルサード到達"
        elif long_n:
            outcome = "ロングボールで終了（到達なし）"
        else:
            outcome = "自陣で停滞（ロングなし・到達なし）"
        phases.append(dict(
            clock=clock(F[a]["dt"]), segment=seg_of_frame(C, a),
            start_lane5=lane5_of(bx), start_ay=round(by, 2), outcome=outcome,
            long_balls=long_n, shots=len(sh),
            xg=round(sum(e.get("_xg", 0.0) for e in sh), 4),
            score_state=V.score_state(F[a])))
    recs = receptions(C, team)
    by_name = {}
    for nm in PRESS_RECEIVERS:
        pid = C.target_pid.get(nm)
        rs = [r for r in recs if r["pid"] == pid and r["ay"] < -halfL / 3]
        by_name[nm] = dict(
            n=len(rs),
            fwd=sum(1 for r in rs if (r["facing_attack_deg"] or 999) <= 45),
            nearest_med=med([r["nearest_opp_m"] for r in rs]),
            nearest_min=(min((r["nearest_opp_m"] for r in rs
                              if r["nearest_opp_m"] is not None), default=None)))
    mpid = C.target_pid.get("Murphy")
    murphy = []
    for r in [x for x in recs if x["pid"] == mpid]:
        k = r["k"]
        ph = C.phase_of(team, k)
        b = ph["b"] if ph else k
        nxt = next((e for e in C.M.events if e["team"] == team and k < e["_i"] <= b
                    and e["playerId"] == mpid and e["eventType"] in BALL_EV), None)
        end = C.ev_xy(V, nxt, end=True) if nxt else None
        kk = min(C.k_after(k, 15), b)
        murphy.append(dict(
            clock=clock(F[k]["dt"]), segment=seg_of_frame(C, k), zone=r["zone"],
            lx=r["lx"], ay=r["ay"], facing_attack_deg=r["facing_attack_deg"],
            nearest_opp_m=r["nearest_opp_m"],
            next_action=ev_kind(nxt) if nxt else "なし（局面内で蹴っていない）",
            next_gain_m=(round(end[1] - r["ay"], 2) if end else None),
            next_end_lane=(lane5_of(end[0]) if end else None),
            next_completed=(bool(nxt["receiverSlot"] != FM.EVENT_NO_RECEIVER)
                            if nxt else None),
            reached_ft_15s=bool(max(V.ball(F[j])[1] for j in range(k, kk + 1)) > halfL / 3)))
    gk_rows = []
    for e in C.M.events:
        if (e["team"] == team and e["playerSlot"] == FM.event_gk_slot
                and e["eventType"] in FM.PASS_TYPES and e.get("traj")):
            s = V.conv(F[e["_i"]]["per"], *e["traj"][0])
            t = V.conv(F[e["_i"]]["per"], *e["traj"][-1])
            mm = FM.gk_distribution_metrics(s, t, halfL)
            gk_rows.append(dict(clock=clock(F[e["_i"]]["dt"]), **mm,
                                receiver_recorded=e["receiverSlot"] != FM.EVENT_NO_RECEIVER,
                                receiver=(C.who(e["receiverId"], team)
                                          if e["receiverSlot"] != FM.EVENT_NO_RECEIVER else None)))
    return dict(phases=phases, outcome_counts=counter(phases, "outcome"),
                outcome_by_segment={s: counter([p for p in phases
                                                if p["segment"] == s], "outcome")
                                    for s in SEGMENTS},
                back_receptions=by_name, murphy=murphy, gk_distributions=gk_rows,
                gk_bands=counter(gk_rows, "band"))


# ============================================================ 検証2 保持（Sasaiのライン間受領）
def sasai_jef(C):
    """付録B「Sasai受領」の操作化。

    受領は receptions（受け手のあるパス／クロス完了、セットプレー
    除外）。ファイナルサード受領を全件出し、右ハーフスペース受領は
    その部分集合として数える。前向きは攻撃方向と45度以内。
    次のプレーは同じ局面内でSasai本人が次に蹴ったボールイベント。
    選択肢の存在（VP-01）は、ノジマのオープンプレー保持局面が
    ファイナルサードへ初めて入ったフレームで、Sasaiが右ハーフ
    スペースに居て最寄り相手が3m以上（F-05のセーフティ条件と同じ
    境界）だった局面を数え、その局面内でSasaiが受けたかと対にする。
    入口フレームの1点だけの代理量で、局面の途中で開いた分は入らない。
    """
    team, V, F, halfL = C.noj, C.V[C.noj], C.F, C.halfL
    pid = C.target_pid.get("Sasai")
    recs = receptions(C, team, pid)
    ft = [r for r in recs if r["ay"] > halfL / 3]

    def scene(r):
        k = r["k"]
        ph = C.phase_of(team, k)
        b = ph["b"] if ph else k
        nxt = next((e for e in C.M.events if e["team"] == team and k < e["_i"] <= b
                    and e["playerId"] == pid and e["eventType"] in BALL_EV), None)
        end = C.ev_xy(V, nxt, end=True) if nxt else None
        sh = C.shots_in(team, k, b)
        return dict(clock=clock(F[k]["dt"]), segment=seg_of_frame(C, k),
                    lane5=lane5_of(r["lx"]), lx=r["lx"], ay=r["ay"],
                    facing_attack_deg=r["facing_attack_deg"],
                    nearest_opp_m=r["nearest_opp_m"],
                    next_action=ev_kind(nxt) if nxt else "なし（局面内で蹴っていない）",
                    next_gain_m=(round(end[1] - r["ay"], 2) if end else None),
                    next_end_lane=(lane5_of(end[0]) if end else None),
                    next_completed=(bool(nxt["receiverSlot"] != FM.EVENT_NO_RECEIVER)
                                    if nxt else None),
                    shots_after=len(sh),
                    xg_after=round(sum(e.get("_xg", 0.0) for e in sh), 4))
    scenes = [scene(r) for r in ft]
    options = []
    for p in C.phases[team]:
        a, ob = p["a"], p["ob"]
        if ob < a:
            continue
        ek = next((j for j in range(a, ob + 1) if V.ball(F[j])[1] > halfL / 3), None)
        if ek is None:
            continue
        _, plist = V.players_at(F[ek]["tick"])
        sp = next((x for x in plist if x["pid"] == pid), None)
        if sp is None:
            continue
        nd = min((math.hypot(x["lx"] - sp["lx"], x["ay"] - sp["ay"])
                  for x in plist if x["team"] == V.def_team), default=None)
        in_rhs = 9.16 < sp["lx"] <= 20.16
        options.append(dict(
            clock=clock(F[ek]["dt"]), segment=seg_of_frame(C, ek),
            sasai_in_rhs=in_rhs, sasai_lx=round(sp["lx"], 2), sasai_ay=round(sp["ay"], 2),
            nearest_opp_m=(round(nd, 2) if nd is not None else None),
            open_option=bool(in_rhs and nd is not None and nd >= 3),
            sasai_received_in_phase=any(a <= r["k"] <= ob for r in ft)))
    return dict(all_receptions=len(recs), ft_scenes=scenes, options=options,
                ft_by_segment={s: len([x for x in scenes if x["segment"] == s])
                               for s in SEGMENTS},
                rhs_by_segment={s: len([x for x in scenes if x["segment"] == s
                                        and x["lane5"] == "右ハーフスペース"])
                                for s in SEGMENTS})


# ============================================================ 検証4の後半（終盤と交代直後）
def late_block(C):
    """付録B「終盤」の操作化。

    75分以降に始まる千葉のオープンプレー保持局面を分母に、ファイナル
    サード到達・エリア到達・シュートと、到達フレームでのエリア内の
    人数（千葉の攻撃選手／ノジマの守備選手、両GKを除く）を出す。
    交代直後は、千葉の交代出場（フレームに最初に現れた時刻）から
    5分以内に始まる千葉局面の到達とシュートで、最初の侵入は交代後
    最初のファイナルサード到達局面の時刻。
    """
    team, V, F, halfL = C.opp, C.V[C.opp], C.F, C.halfL

    def boxnums(kk):
        if kk is None:
            return None
        _, pl = V.players_at(F[kk]["tick"])
        return dict(
            att=sum(1 for x in pl if x["team"] == team and x["slot"] != V.gk_own
                    and in_box(x["lx"], x["ay"], halfL)),
            dfn=sum(1 for x in pl if x["team"] == V.def_team and x["slot"] != V.gk_def
                    and in_box(x["lx"], x["ay"], halfL)))
    rows = []
    for p in C.phases[team]:
        a, ob = p["a"], p["ob"]
        if ob < a or F[a]["dt"] / 240 < 75:
            continue
        ftk = next((j for j in range(a, ob + 1) if V.ball(F[j])[1] > halfL / 3), None)
        boxk = next((j for j in range(a, ob + 1) if in_box(*V.ball(F[j]), halfL)), None)
        sh = C.shots_in(team, a, ob)
        rows.append(dict(clock=clock(F[a]["dt"]), minute=round(F[a]["dt"] / 240, 1),
                         reached_ft=ftk is not None, reached_box=boxk is not None,
                         shots=len(sh),
                         xg=round(sum(e.get("_xg", 0.0) for e in sh), 4),
                         box_at_ft_entry=boxnums(ftk), box_at_box_entry=boxnums(boxk),
                         score_state=V.score_state(F[a]), _a=a))
    # 交代（フレームに最初に現れた選手＝交代出場。先発は0:00から居る）
    first_seen = {}
    for rf in C.M.raw:
        for p in rf["players"]:
            if p[4] and p[2] == team:
                first_seen.setdefault(p[1], rf["displayTick"])
    subs = []
    for pid, dt0 in sorted(first_seen.items(), key=lambda kv: kv[1]):
        if dt0 <= 4:
            continue
        win = [r for r in _late_phase_rows(C) if 0 <= (F[r["_a"]]["dt"] - dt0) / 4 <= 300]
        first_ft = next((r["clock"] for r in win if r["reached_ft"]), None)
        subs.append(dict(player=C.who(pid, team), clock=clock(dt0),
                         minute=round(dt0 / 240, 1),
                         phases_5min=len(win),
                         ft_phases_5min=sum(r["reached_ft"] for r in win),
                         shots_5min=sum(r["shots"] for r in win),
                         xg_5min=round(sum(r["xg"] for r in win), 4),
                         first_ft_after=first_ft))
    return dict(phases_75=rows, subs=subs)


def _late_phase_rows(C):
    """75分に限らない千葉局面の到達表（交代直後の窓計算用に分離）。"""
    team, V, F, halfL = C.opp, C.V[C.opp], C.F, C.halfL
    out = []
    for p in C.phases[team]:
        a, ob = p["a"], p["ob"]
        if ob < a:
            continue
        reached = any(V.ball(F[j])[1] > halfL / 3 for j in range(a, ob + 1))
        sh = C.shots_in(team, a, ob)
        out.append(dict(clock=clock(F[a]["dt"]), reached_ft=reached,
                        shots=len(sh),
                        xg=round(sum(e.get("_xg", 0.0) for e in sh), 4), _a=a))
    return out


# ============================================================ 試合中の変更（Viklundの走り込み）
def viklund_runs(C):
    """ユーザーの試合中指示「クロスが来たらエリア左へ走り込む」の発生確認。

    分母はViklundが出場している間の、味方のオープンプレークロス
    （本人が蹴った分は除く。コーナー／FKはflagsで除外）。
    発生＝クロスを蹴ったフレームから完了フレーム＋2秒までの間に、
    Viklundがペナルティエリア内かつ左半分（ノジマ基準 lx>0。lx+＝
    そのチームの左、第9節18）へ入ったこと。蹴った時点で既にエリア
    内に居た場合は分けて数える。
    """
    team, V, F, halfL = C.noj, C.V[C.noj], C.F, C.halfL
    pid = C.target_pid.get("Viklund")
    out = []
    for e in C.M.events:
        if (e["team"] != team or e["eventType"] not in CROSS
                or e["flags"] & (FM.CORNER_BIT | FM.FK_BIT)
                or e["playerId"] == pid):
            continue
        k = e["_i"]
        _, pl0 = V.players_at(F[k]["tick"])
        vp = next((x for x in pl0 if x["pid"] == pid), None)
        if vp is None:
            continue
        comp = C.M.by_tick.get(e["completionTick"])
        endk = C.k_after(comp if comp is not None else k, 2)
        ph = C.phase_of(team, k)
        if ph:
            endk = min(endk, ph["b"])
        entered = None
        for j in range(k, endk + 1):
            _, pl = V.players_at(F[j]["tick"])
            v = next((x for x in pl if x["pid"] == pid), None)
            if v and in_box(v["lx"], v["ay"], halfL) and v["lx"] > 0:
                entered = j
                break
        sh = C.shots_in(team, k, endk)
        out.append(dict(
            clock=clock(F[k]["dt"]), segment=seg_of_frame(C, k),
            crosser=C.who(e["playerId"], team),
            kicked_lane5=lane5_of(C.ev_xy(V, e)[0]),
            cross_completed=e["receiverSlot"] != FM.EVENT_NO_RECEIVER,
            receiver=(C.who(e["receiverId"], team)
                      if e["receiverSlot"] != FM.EVENT_NO_RECEIVER else None),
            viklund_in_box_at_kick=in_box(vp["lx"], vp["ay"], halfL),
            viklund_lx_at_kick=round(vp["lx"], 2),
            entered_box_left=entered is not None,
            entered_clock=(clock(F[entered]["dt"]) if entered is not None else None),
            shots_in_window=len(sh),
            viklund_shot=any(s["playerId"] == pid for s in sh),
            xg_in_window=round(sum(s.get("_xg", 0.0) for s in sh), 4)))
    return out



# ============================================================ Markdown断片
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
    s.append("\n**出場と負荷（ノジマ、フレーム在場からの推定）**\n")
    s.append(table(["選手", "在場", "分", "走行距離m", "m/分"],
                   [[r["player"], f'{r["from_clock"]}〜{r["to_clock"]}', r["minutes"],
                     r["distance_m"], r["m_per_min"]] for r in f["load"]["ノジマ"]]))
    s.append("\n**出場と負荷（千葉、フレーム在場からの推定）**\n")
    s.append(table(["選手", "在場", "分", "走行距離m", "m/分"],
                   [[r["player"], f'{r["from_clock"]}〜{r["to_clock"]}', r["minutes"],
                     r["distance_m"], r["m_per_min"]] for r in f["load"]["相手"]]))
    s.append("\n測れない分（0で埋めない）:\n" + "".join(f"- {x}\n" for x in f["unmeasurable"]))
    s.append(f'\n記録の状態: フレーム{rec["frames"]}、期間 ' + "、".join(
        f'{k}: {v["from_clock"]}〜{v["to_clock"]}' for k, v in rec["periods"].items())
        + f'。0.5秒超のフレーム欠け{len(rec["frame_gaps"])}区間、'
          f'22人未満のフレーム{rec["frames_under_22_players"]}、'
          f'フレーム欠けイベント{rec["events_without_frame"]}/{rec["events_total"]}件。'
          "欠けは未記録として扱い推測で埋めていない。\n")
    S["facts"] = "".join(s)

    # ---- v1 プレス
    v = R["v1"]
    s = [dl]
    s.append(f'\n**千葉の自陣サード開始の保持局面{len(v["phases"])}局面（分母）**'
             f'の結末: {kv(v["outcome_counts"])}。ロングボールは軌跡の弦30m以上'
             "（種別10・15の終点は未実現の行き先が混ざる近似）。\n")
    s.append("\n区間別: " + "／".join(
        f'{k}: {kv(x)}' for k, x in v["outcome_by_segment"].items()) + "\n")
    s.append("\n**後方の前向き受領（自陣サード、対象8名）**\n")
    s.append(table(["選手", "受領", "前向き（45度以内）", "最寄り相手の中央値m", "最寄り相手の最小m"],
                   [[nm, x["n"], x["fwd"], x["nearest_med"], x["nearest_min"]]
                    for nm, x in v["back_receptions"].items()]))
    s.append(f'\n**Murphyの受領{len(v["murphy"])}回と次の供給**\n')
    s.append(table(["時刻", "区間", "ゾーン", "向き（攻撃方向との角）", "最寄り相手m",
                    "次のプレー", "前進m", "行き先レーン", "15秒でファイナルサード到達"],
                   [[x["clock"], x["segment"], x["zone"], x["facing_attack_deg"],
                     x["nearest_opp_m"], x["next_action"], x["next_gain_m"],
                     x["next_end_lane"], x["reached_ft_15s"]] for x in v["murphy"]]))
    s.append(f'\n**ShimizuのGK配球{len(v["gk_distributions"])}本**: 距離帯 {kv(v["gk_bands"])}。'
             "明細はJSON（受け手名つき）。\n")
    S["v1"] = "".join(s)

    # ---- v2 Sasai
    v = R["v2"]
    s = [dl]
    rhs = [x for x in v["ft_scenes"] if x["lane5"] == "右ハーフスペース"]
    s.append(f'\n**Sasaiの受領は全{ v["all_receptions"]}回、うちファイナルサード'
             f'{len(v["ft_scenes"])}回、右ハーフスペース{len(rhs)}回**（分母は'
             "ノジマのファイナルサード到達局面。付録B）。区間別のファイナルサード"
             f'受領 {kv(v["ft_by_segment"])}、右ハーフスペース {kv(v["rhs_by_segment"])}。\n')
    s.append(table(["時刻", "区間", "レーン", "向き（攻撃方向との角）", "最寄り相手m",
                    "次のプレー", "前進m", "行き先レーン", "その後のシュート/xG"],
                   [[x["clock"], x["segment"], x["lane5"], x["facing_attack_deg"],
                     x["nearest_opp_m"], x["next_action"], x["next_gain_m"],
                     x["next_end_lane"], f'{x["shots_after"]}/{x["xg_after"]}']
                    for x in v["ft_scenes"]]))
    op = v["options"]
    s.append(f'\n**選択肢の存在（VP-01、入口フレームの代理量）**: ファイナルサードへ'
             f'入った局面{len(op)}局面の入口で、Sasaiが右ハーフスペースに居た'
             f'{sum(x["sasai_in_rhs"] for x in op)}局面、うち最寄り相手3m以上で'
             f'開いていた{sum(x["open_option"] for x in op)}局面、その局面内で'
             f'Sasaiが受けた{sum(x["open_option"] and x["sasai_received_in_phase"] for x in op)}局面。'
             "入口の1点だけの測定で、途中で開いた分は入らない。\n")
    s.append(table(["時刻", "区間", "右ハーフスペースに居た", "最寄り相手m", "開いていた",
                    "局面内でSasaiが受けた"],
                   [[x["clock"], x["segment"], x["sasai_in_rhs"], x["nearest_opp_m"],
                     x["open_option"], x["sasai_received_in_phase"]] for x in op]))
    S["v2"] = "".join(s)

    # ---- v3 サイド被攻撃
    v = R["v3"]
    s = [dl]
    s.append(f'\n**千葉のファイナルサード・ワイド受領{len(v["all_wide_scenes"])}場面'
             f'（全選手）、うち対象2名（Lekven／Kojima）{len(v["scenes"])}場面**。'
             "結末は窓（局面終了か15秒の早い方）の中で先に起きた方。"
             "大外へ追いやれた場面は守備成功として数え、クロス本数の多さを"
             "そのまま守備失敗と読まない。誰が閉じたかは最寄り守備者の代理量。\n")
    s.append("\n対象2名の結末: " + kv(counter(v["scenes"], "outcome")) + "\n")
    s.append(table(["時刻", "受け手", "側（千葉基準）/深さm", "最寄り守備者",
                    "内側・ゴール側の守備者", "結末", "エリア内 中央/ファー/守備",
                    "被シュート/xG（窓）"],
                   [[x["clock"], x["receiver"], f'{x["side_attack_basis"]}/{x["depth_m"]}',
                     f'{x["nearest_defender"]}（{x["nearest_defender_m"]}m）',
                     f'{x["inner_goal_side_defender"]}（{x["inner_goal_side_defender_m"]}m）',
                     x["outcome"],
                     f'{x["box_at_outcome"]["att_central_box"]}/'
                     f'{x["box_at_outcome"]["att_far_side_box"]}/'
                     f'{x["box_at_outcome"]["def_box"]}',
                     f'{x["shots_in_window"]}/{x["xg_in_window"]}'] for x in v["scenes"]]))
    s.append(f'\n千葉のクロス{len(v["crosses"])}本（セットプレー除く）: '
             f'蹴ったレーン別 {kv(counter(v["crosses"], "kicked_lane5"))}、'
             f'弾道 {kv(counter(v["crosses"], "height_class"))}、'
             f'完了{sum(x["completed"] for x in v["crosses"])}本。明細はJSON。\n')
    if v.get("cup_reference"):
        cr = v["cup_reference"]
        s.append(f'\n参考（前回対戦・カップ2029-10-13、同じ物差し）: 千葉のワイド受領'
                 f'{cr["wide_scenes"]}場面（対象2名{cr["target_scenes"]}場面）、'
                 f'クロス{cr["crosses"]}本（蹴ったレーン別 {kv(cr["cross_lanes"])}、'
                 f'完了{cr["crosses_completed"]}本）。分母は別試合で、混ぜない。\n')
    S["v3"] = "".join(s)

    # ---- v4 トランジション＋終盤
    v = R["v4"]
    rg = v["regains"]
    s = [dl]
    s.append(f'\n**奪取局面{len(rg)}局面（分母、F-05の定義）**: '
             + kv(counter(rg, "first_class"))
             + f'。同じ局面でエリア進入{sum(x["box_entry_same_phase"] for x in rg)}局面。'
               f'奪取後15秒以内のシュート{sum(x["shots_15s"] for x in rg)}本・'
               f'xG{round(sum(x["xg_15s"] for x in rg), 3)}、30秒以内'
               f'{sum(x["shots_30s"] for x in rg)}本・xG{round(sum(x["xg_30s"] for x in rg), 3)}'
               "（窓は同一局面内）。\n")
    s.append(table(["時刻", "奪取ゾーン", "1本目", "受け手", "前進15秒m",
                    "シュート/xG 30秒", "進入"],
                   [[x["clock"], x["regain_zone"], x["first_class"], x["first_receiver"],
                     x["advance_15s_m"], f'{x["shots_30s"]}/{x["xg_30s"]}',
                     x["entry_clock"] or "—"] for x in rg
                    if x["reached_ft_15s"] or x["shots_30s"] or x["box_entry_same_phase"]]))
    lt = v["late"]
    s.append(f'\n**75分以降の千葉の保持局面{len(lt["phases_75"])}局面**: ファイナルサード'
             f'到達{sum(x["reached_ft"] for x in lt["phases_75"])}局面、エリア到達'
             f'{sum(x["reached_box"] for x in lt["phases_75"])}局面、被シュート'
             f'{sum(x["shots"] for x in lt["phases_75"])}本・被xG'
             f'{round(sum(x["xg"] for x in lt["phases_75"]), 3)}。\n')
    s.append(table(["時刻", "到達", "エリア到達", "被シュート/xG",
                    "エリア到達時のエリア内 千葉/ノジマ", "スコア状態"],
                   [[x["clock"], x["reached_ft"], x["reached_box"],
                     f'{x["shots"]}/{x["xg"]}',
                     (f'{x["box_at_box_entry"]["att"]}/{x["box_at_box_entry"]["dfn"]}'
                      if x["reached_box"] else "—"),
                     x["score_state"]] for x in lt["phases_75"]]))
    s.append("\n**千葉の交代と交代直後5分**\n")
    s.append(table(["選手", "出場時刻", "5分の局面", "ファイナルサード到達",
                    "被シュート/xG", "最初の侵入"],
                   [[x["player"], x["clock"], x["phases_5min"], x["ft_phases_5min"],
                     f'{x["shots_5min"]}/{x["xg_5min"]}', x["first_ft_after"]]
                    for x in lt["subs"]]))
    vr = v["viklund_runs"]
    s.append(f'\n**Viklundの走り込み（試合中の変更の確認）**: 味方のオープンプレー'
             f'クロス{len(vr)}本（本人が蹴った分は除く）のうち、蹴った時点でエリア外'
             f'から、完了＋2秒までにエリア左へ入った'
             f'{sum(x["entered_box_left"] and not x["viklund_in_box_at_kick"] for x in vr)}本、'
             f'蹴った時点で既にエリア内{sum(x["viklund_in_box_at_kick"] for x in vr)}本、'
             f'入らなかった{sum(not x["entered_box_left"] and not x["viklund_in_box_at_kick"] for x in vr)}本。'
             f'走り込みの窓でViklund本人のシュート{sum(x["viklund_shot"] for x in vr)}本。\n')
    s.append(table(["時刻", "区間", "クロスを蹴った選手", "蹴ったレーン", "完了",
                    "Viklundの状態", "窓のシュート/xG"],
                   [[x["clock"], x["segment"], x["crosser"], x["kicked_lane5"],
                     x["cross_completed"],
                     ("蹴った時点で既にエリア内" if x["viklund_in_box_at_kick"]
                      else ("外からエリア左へ入った" if x["entered_box_left"]
                            else "入らなかった")),
                     f'{x["shots_in_window"]}/{x["xg_in_window"]}'] for x in vr]))
    S["v4"] = "".join(s)
    return S


MARKERS = ("facts", "v1", "v2", "v3", "v4")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("fmlens")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--nojima", choices=("home", "away"),
                    help="千葉戦はホーム＝home。未指定ならファイル名から推定して警告")
    ap.add_argument("--opponent", default="ジェフユナイテッド市原・千葉レディース")
    ap.add_argument("--date", default=None)
    ap.add_argument("--roster", default=None)
    ap.add_argument("--cup-fmlens", default=None,
                    help="前回対戦（カップ2029-10-13）の.fmlens。v3の参考分")
    ap.add_argument("--cup-roster", default=None)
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
    crosses = {"ノジマ": cross_rows(C, C.noj), "相手": cross_rows(C, C.opp)}
    targets = {n: C.target_pid[n] for n in ("Lekven", "Kojima") if n in C.target_pid}
    wide_all = wide_receptions(C, C.opp)
    wide = ([r for r in wide_all if r["receiver_pid"] in set(targets.values())]
            if targets else wide_all)
    cup_ref = None
    if args.cup_fmlens:
        class _A:
            pass
        ca = _A()
        ca.fmlens, ca.nojima, ca.opponent = args.cup_fmlens, "home", args.opponent
        ca.date, ca.roster = "2029-10-13", args.cup_roster
        CC = Ctx(ca)
        cw = wide_receptions(CC, CC.opp)
        ct = {n: CC.target_pid[n] for n in ("Lekven", "Kojima") if n in CC.target_pid}
        cc = cross_rows(CC, CC.opp)
        cup_ref = dict(wide_scenes=len(cw),
                       target_scenes=len([r for r in cw
                                          if r["receiver_pid"] in set(ct.values())]),
                       crosses=len(cc), cross_lanes=counter(cc, "kicked_lane5"),
                       crosses_completed=sum(x["completed"] for x in cc))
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
    R = dict(
        match=dict(date=C.m["date"], opponent=C.m["opponent"], nojima=C.noj,
                   fmlens=C.m["path"], halfL=C.halfL),
        roster=dict(identified={n: C.target_pid[n] for n in C.target_pid},
                    unidentified=[n for n in ("Sasai", "Viklund", "Nagao", "Murphy",
                                              "Lekven", "Kojima", "Nielsen", "Ogawa")
                                  if n not in C.target_pid],
                    notes=C.roster_notes),
        recording=rec,
        facts=F,
        v1=press_block(C),
        v2=sasai_jef(C),
        v3=dict(scenes=wide, all_wide_scenes=wide_all, crosses=crosses["相手"],
                cup_reference=cup_ref),
        v4=dict(regains=regains(C, C.noj, ent["ノジマ"]), late=late_block(C),
                viklund_runs=viklund_runs(C)))
    f = R["facts"]
    R["prediction_materials"] = dict(
        source="prematch-script.md 第7節（基本線はロースコアの我慢比べ。千葉は後方から"
               "つないで握り、ノジマはハイプレスで供給を止めにいく。先に1点を取った側が"
               "極端に有利。ノジマが先行した場合は千葉の保持に押し込まれ続ける時間帯を"
               "どう短くするかが焦点。先制を許した場合は現行維持で90分通す）",
        possession_pct=f["teams"]["ノジマ"]["possession_pct"],
        ft_phases={"ノジマ": f["teams"]["ノジマ"]["ft_phases"],
                   "相手": f["teams"]["相手"]["ft_phases"]},
        goals={"ノジマ": f["teams"]["ノジマ"]["goal_scenes"],
               "相手": f["teams"]["相手"]["goal_scenes"]},
        xg={"ノジマ": f["teams"]["ノジマ"]["xg"], "相手": f["teams"]["相手"]["xg"]},
        shots={"ノジマ": f["teams"]["ノジマ"]["shots"], "相手": f["teams"]["相手"]["shots"]},
        score_state_phases=f["teams"]["ノジマ"]["score_state_phases"],
        note="勝敗そのもので予想を判定しない。先行した側が有利という読みと実際の"
             "逆転の経過の関係は、得点時刻とスコア状態別の局面・シュートで読む")
    recheck = []
    if R["roster"]["unidentified"]:
        recheck.append(f'同定未了: {"／".join(R["roster"]["unidentified"])}'
                       "（roster.json はメタデータ由来で全員分あるはずなので、"
                       "名前の綴りの差を点検する）")
    recheck += C.roster_notes
    recheck += [
        "検証1の「誰が寄せたか」は最寄り相手距離の代理量まで。プレスの担当と"
        "追い込み方は2Dで確認する",
        "検証2の選択肢の存在は入口フレームの1点測定。局面の途中で開いた分と、"
        "パスラインが通っていたかは2Dで確認する",
        "検証3で「誰が閉じたか」は最寄り守備者と内側・ゴール側の守備者の代理量。"
        "担当と意図は2Dで確認する",
        "Viklundの走り込みは完了フレーム＋2秒の窓で数えた。指示が出た開始10分"
        "以降のクロスだけが対象の読みで、それ以前の分は区間列で分けて読む",
        "空中戦・枠内シュート・終了時コンディションは.fmlensで測れない"
        "（factsの測れない分）",
        "試合中の変更（開始10分ごろ・ハーフタイム）の正確な分秒は.fmlensでは"
        "確定できない（戦術変更イベントは記録されない）。区間分けは期間と"
        "10分の境界で近似した"]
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
    print(f'千葉自陣開始局面{len(R["v1"]["phases"])} Murphy受領{len(R["v1"]["murphy"])} '
          f'Sasai FT受領{len(R["v2"]["ft_scenes"])} 相手ワイド受領{len(wide)} '
          f'奪取{len(R["v4"]["regains"])} 75分以降千葉局面{len(R["v4"]["late"]["phases_75"])} '
          f'Viklund対象クロス{len(R["v4"]["viklund_runs"])}')
    if args.sheet:
        print("シートへ流し込み（マーカー区間だけ）:", inject_sheet(args.sheet, sections))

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



if __name__ == "__main__":
    main()

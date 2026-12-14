#!/usr/bin/env python3
"""fm27 Q-009 第2巡（2026-12-11夜）: データストック索引の欠け埋め。

判定・卒業判断・支持度の変更はしない。作るのは後から切り直せる行明細と
定義案（未承認）の列までで、定義案の採用可否は06:00の承認束へ出す。

1. f14-rows-forwardness-2026-12-11.json
   F-14（旧U-14）本項目名義の行明細。母数は f14-score-state-table-2026-12-11
   のまま変えない: 相手保持オープンプレー942局面（F-13C.rows）＋自軍鏡像
   931局面（T-16.rows の open_exists）。土台の行をそのまま持ち、局面の
   フレーム番号・seq_id と「前に出たか」の定義案列（連続量）を足す。
   **ビハインドは相手側86局面・自軍側81局面ともベレーザ戦（2029-10-20）
   1試合だけ**という交絡はこの明細でも解けない。列を作ったことは
   「前に出る代償」と「相手が強いだけ」を分けられたことを意味しない。
2. sequence-start-and-duration-2026-12-11.json
   全保持局面（相手960＋ノジマ958＝1,918局面）の共通基盤の欠け2つ:
   (a) FORMAT第9節12の継続時間の待ち時間分離（保持表示の継続時間と、
       局面内の最初のボールイベントからの長さ。F-13／T-16の dur 列に
       併記が無かった分）、(b) 局面の開始の形の観測列（T-16の欠け。
       最初のボールイベントの種別・フラグ・出し手がGKか・直前の
       ボールイベントを生の観測量で残し、分類は未承認の提案列に分ける）。

「前に出たか」の定義案（未承認。本スクリプトでは列を作るだけで、判定には
使っていない）:
  - 時点: 局面開始ではなく、オープンプレー区間内の保持チームの最初の
    ボールイベント（種別1〜5・7・8・10・11・12・13・15・16・24）の
    フレーム。保持表示の開始には再開前の待ち時間が入り（第9節12）、
    待ちの間の配置を「前に出たか」と読むと再開の形を測ってしまうため。
    局面開始時点のライン高さ・重心も感度用に併記する。ボールイベントの
    無い局面は null（推測で埋めない）。
  - 量は二値に畳まず連続量で残す（索引§0の約束）。両軍とも自チームの
    攻撃方向基準で、GKを除くフィールドプレーヤーについて:
    ライン高さ（自陣ゴールに4番目に近い選手の縦位置＋halfL。既存の
    t20-cross-conditions-f13-subs の nojima_line_h と同じ物差し）、
    重心の縦位置、重心−ボール縦位置、後方4人の平均、前方2人の平均、
    縦の広がり、幅、敵陣の人数、ファイナルサードの人数、ボールより
    自陣ゴール側の人数。
  - 読み方の約束案: ライン高さも重心もボール位置に機械的に付いてくる
    ので、生の値のスコア状態間比較はしない。比べるときはボール縦位置の
    帯（サード、または10m帯）の中でライン高さと重心−ボールを見る。
    「前に出た／出ていない」の閾値二値は、結果を見てから置くことになる
    ため本明細には焼き込んでいない。

物差し: FORMAT.md第9節（2026-12-11固定。xGシュート単位1項は土台の行の
まま、セットプレー除外区間方式4項、レーン6項、継続時間12項、スロット
2系統13項＝イベントのGKはチーム内番号0・フレームのGKは通し番号、
座標・左右18項＝lx+はノジマの左・ay+はノジマの攻撃方向、相手基準は
180度回転）。定義関数は fmlens_metrics.py、局面の切り方は
long-possession-analysis.py の prepare_frames / seq_indices を import し、
土台2スクリプト（t20-cross-conditions-f13-subs-2026-12-11.py の F-13C、
daytime-t12-t16-2026-12-11.py の T-16）と同一手順で局面を再構成して、
日付×チーム内の順序で土台の行と結合し、分・スコア・継続時間の一致を
全行で検算する（不一致があれば止まる）。
時間は90分制。継続時間は displayTick 差／4（秒、既存と同一）。
"""
import collections
import importlib.util
import json
import pathlib
import statistics
import sys

BASE = pathlib.Path(__file__).resolve().parent

# --- Q-132（2026-12-12、承認A-6(1)）: 凍結assertの部分集合化 ---
# 既存9試合（発見標本）の日付。門（件数・照合・値のassert）は全行でなく
# この部分集合に対して旧件数を再現する形へ書き換えた。新規試合の行は
# 門の対象から外れるだけで、抽出・集計の流れからは落とさない。
# 定義・母数・境界は不変（postmatch-fixed-observation-2026-12-11.md §7-1）。
BASELINE_DATES = frozenset((
    "2029-08-26", "2029-09-01", "2029-09-16", "2029-09-22", "2029-09-26",
    "2029-10-07", "2029-10-13", "2029-10-20", "2029-10-24"))


def _base(rows):
    """既存9試合分の部分集合（発見標本）だけを返す。"""
    return [r for r in rows if r.get("date") in BASELINE_DATES]

sys.path.insert(0, str(BASE))
import fmlens_metrics as FM  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "LP", BASE / "long-possession-analysis.py")
LP = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(LP)
B = LP.B

FORWARDNESS_PROPOSAL = (
    "未承認の定義案（2026-12-11夜Q-009第2巡）。時点=オープンプレー区間内の"
    "保持チームの最初のボールイベントのフレーム（保持表示の開始は再開前の"
    "待ち時間を含むため主時点にしない。局面開始時点のライン高さ・重心は"
    "感度用に併記）。量=両軍とも自チーム攻撃方向基準・GK除くフィールド"
    "プレーヤーの連続量（ライン高さ=自陣ゴールに4番目に近い選手の縦位置"
    "+halfL、重心、重心−ボール、後方4人平均、前方2人平均、縦の広がり、幅、"
    "敵陣人数、ファイナルサード人数、ボールより自陣ゴール側の人数）。"
    "閾値二値は焼き込まない。比べるときはボール縦位置の帯（サードまたは"
    "10m帯）の中でライン高さと重心−ボールを見る（生の値のスコア状態間"
    "比較はボール位置の差を測ってしまう）。判定にはまだ使っていない")

START_FORM_PROPOSAL = (
    "未承認の分類提案。生の観測列（最初のボールイベントの種別・フラグ・"
    "出し手GKか・直前のボールイベント）が正で、分類は便宜。優先順位: "
    "ボールイベントなし／コーナー・FK再開（flags64/16）／スローイン再開"
    "（flags8）／GK配球（最初のボールイベントの出し手がイベント内スロット0）"
    "／その他（奪取・こぼれ・キックオフ等を分離できていない残り）")


def r2(x):
    return round(x, 2) if x is not None else None


def score_state(f, noj):
    ng = f["hg"] if noj == "home" else f["ag"]
    og = f["ag"] if noj == "home" else f["hg"]
    return "リード" if ng > og else "ビハインド" if ng < og else "同点"


def shape(frame, team, noj):
    """team の配置を自チーム攻撃方向基準の連続量で。GKはフレーム通し番号で除く。"""
    s = 1 if team == noj else -1
    halfL = frame["halfL"]
    pos = [(s * lx, s * ay) for slot, lx, ay in frame[team]
           if slot != FM.frame_gk_slot(team)]
    if len(pos) < 4:
        return None
    ays = sorted(ay for _, ay in pos)
    ball_ay = s * frame["bay"]
    cent = statistics.mean(ays)
    return dict(
        n_outfield=len(pos),
        line_h_m=r2(ays[3] + halfL),
        centroid_ay_m=r2(cent),
        centroid_minus_ball_m=r2(cent - ball_ay),
        back4_mean_ay_m=r2(statistics.mean(ays[:4])),
        front2_mean_ay_m=r2(statistics.mean(ays[-2:])),
        spread_m=r2(ays[-1] - ays[0]),
        width_m=r2(max(lx for lx, _ in pos) - min(lx for lx, _ in pos)),
        n_attacking_half=sum(ay > 0 for ay in ays),
        n_final_third=sum(ay > halfL / 3 for ay in ays),
        n_deeper_than_ball=sum(ay < ball_ay for ay in ays),
    )


def event_obs(e, frames, noj, ref_dt):
    if e is None:
        return None
    f = frames[e["_i"]]
    return dict(
        frame_idx=e["_i"], tick=e["tick"], type=e["eventType"],
        flags=e["flags"],
        corner=bool(e["flags"] & FM.CORNER_BIT),
        fk=bool(e["flags"] & FM.FK_BIT),
        throw_in=bool(e["flags"] & FM.THROW_BIT),
        team="ノジマ" if e["team"] == noj else "相手",
        player_slot_event=e["playerSlot"],
        is_gk=e["playerSlot"] == FM.event_gk_slot,
        pid=e["playerId"],
        sec_from_seq_start=r2((f["dt"] - ref_dt) / 4),
        ball_lx_nojima=f["blx"], ball_ay_nojima=f["bay"],
    )


def start_form(first):
    if first is None:
        return "ボールイベントなし"
    if first["corner"] or first["fk"]:
        return "コーナー・FK再開"
    if first["throw_in"]:
        return "スローイン再開"
    if first["is_gk"]:
        return "GK配球"
    return "その他（奪取・こぼれ・キックオフ等未分離）"


def build_sequences():
    """全試合・両軍の保持局面を土台2スクリプトと同一手順で再構成する。"""
    seqs = []          # 内部用（frames/events への参照つき）
    for m in sorted(B.collect_matches(), key=lambda x: x["date"]):
        frames, events = LP.prepare_frames(m)
        noj = m["nojima"]
        opp = "away" if noj == "home" else "home"
        by_tick = {f["tick"]: i for i, f in enumerate(frames)}
        for e in events:
            e["_i"] = by_tick.get(e["tick"])
        events = sorted((e for e in events if e["_i"] is not None),
                        key=lambda e: (e["_i"], e["tick"]))
        ball_events = [e for e in events if e["eventType"] in FM.BALL_TYPES]
        for team, label in ((opp, "相手"), (noj, "ノジマ")):
            intervals = FM.setpiece_exclusion_intervals(
                frames, team, [e for e in events if e["team"] == team])
            for n, (a, b) in enumerate(LP.seq_indices(frames, team)):
                split = FM.apply_setpiece_split(a, b, intervals)
                ob = split["open_b"]
                fa = frames[a]
                in_seq = [e for e in ball_events
                          if e["team"] == team and a <= e["_i"] <= b]
                in_open = [e for e in in_seq if e["_i"] <= ob] if ob >= a else []
                prev = [e for e in ball_events if e["_i"] < a
                        and frames[e["_i"]]["per"] == fa["per"]]
                seqs.append(dict(
                    seq_id=f"{m['date']}-{'opp' if label == '相手' else 'noj'}-{n:03d}",
                    date=m["date"], opponent=m["opponent"],
                    beleza=m["date"] in FM.BELEZA_DATES,
                    possessing=label, team_key=team, noj=noj, opp=opp,
                    a=a, b=b, open_b=ob, split=split, frames=frames,
                    minute=round(fa["dt"] / 240, 1),
                    score=score_state(fa, noj),
                    first=in_seq[0] if in_seq else None,
                    first_open=in_open[0] if in_open else None,
                    n_ball_events=len(in_seq), n_ball_events_open=len(in_open),
                    prev=prev[-1] if prev else None,
                ))
        print(m["date"], m["opponent"], flush=True)
    return seqs


def duration_cols(s):
    F, a, b, ob = s["frames"], s["a"], s["b"], s["open_b"]
    fa = F[a]

    def pair(first, end):
        if first is None or end < a:
            return None, None
        fe = F[first["_i"]]
        return (r2((fe["dt"] - fa["dt"]) / 4),
                r2((F[end]["dt"] - fe["dt"]) / 4))
    wait, from_first = pair(s["first"], b)
    wait_o, from_first_o = pair(s["first_open"], ob)
    return dict(
        dur_possession_display_sec=r2((F[b]["dt"] - fa["dt"]) / 4),
        wait_to_first_ball_event_sec=wait,
        dur_from_first_ball_event_sec=from_first,
        open_dur_possession_display_sec=(
            r2((F[ob]["dt"] - fa["dt"]) / 4) if ob >= a else None),
        open_wait_to_first_ball_event_sec=wait_o,
        open_dur_from_first_ball_event_sec=from_first_o,
    )


def main():
    seqs = build_sequences()
    by = collections.defaultdict(list)
    for s in seqs:
        by[(s["date"], s["possessing"])].append(s)

    f13 = json.loads((BASE / "t20-cross-conditions-f13-subs-2026-12-11.json")
                     .read_text(encoding="utf-8"))["F-13C"]["rows"]
    t16 = json.loads((BASE / "t16-rows-sub-ids-2026-12-11.json")
                     .read_text(encoding="utf-8"))["rows"]
    table = json.loads((BASE / "f14-score-state-table-2026-12-11.json")
                       .read_text(encoding="utf-8"))

    # ---- 土台の行との結合と全行検算（日付×チーム内の順序）
    problems = []

    def join(rows, label, keep, dur_key, dur_of):
        out = []
        grouped = collections.defaultdict(list)
        for r in rows:
            grouped[r["date"]].append(r)
        for date in sorted(grouped):
            cand = [s for s in by[(date, label)] if keep(s)]
            if len(cand) != len(grouped[date]):
                problems.append(f"{label} {date}: 局面{len(cand)} 対 土台{len(grouped[date])}")
                continue
            for s, r in zip(cand, grouped[date]):
                for k, v in (("minute", s["minute"]), ("score", s["score"]),
                             (dur_key, dur_of(s))):
                    if r.get(k) != v:
                        problems.append(f"{s['seq_id']} {k}: 土台{r.get(k)} 対 再構成{v}")
                out.append((s, r))
        return out

    joined_opp = join(f13, "相手", lambda s: s["open_b"] >= s["a"], "dur",
                      lambda s: duration_cols(s)["open_dur_possession_display_sec"])
    joined_noj = join(t16, "ノジマ", lambda s: True, "dur",
                      lambda s: duration_cols(s)["dur_possession_display_sec"])
    for s, r in joined_noj:   # open側も検算
        d = duration_cols(s)
        if r["open_exists"] != (s["open_b"] >= s["a"]) or \
                r["open_dur"] != d["open_dur_possession_display_sec"]:
            problems.append(f"{s['seq_id']} open: 土台{r['open_exists']}/{r['open_dur']}")
    if problems:
        raise SystemExit("土台との不一致:\n" + "\n".join(problems[:20]))

    # ---- 1. F-14 行明細
    def f14_row(s, r):
        F, noj, opp = s["frames"], s["noj"], s["opp"]
        first = s["first_open"]
        row = dict(r)
        row.update(
            seq_id=s["seq_id"], possessing=s["possessing"],
            frame_idx_start=s["a"], frame_idx_end=s["b"],
            frame_idx_open_end=s["open_b"],
            n_ball_events_open=s["n_ball_events_open"],
            forwardness_moment=("オープンプレー区間内の保持チームの最初の"
                                "ボールイベント" if first else None),
            forwardness_missing_reason=(None if first else
                                        "オープンプレー区間内に保持チームの"
                                        "ボールイベントが無い"),
        )
        if first is not None:
            f = F[first["_i"]]
            row.update(
                fwd_frame_idx=first["_i"],
                fwd_sec_from_seq_start=r2((f["dt"] - F[s["a"]]["dt"]) / 4),
                fwd_first_event_type=first["eventType"],
                fwd_first_event_flags=first["flags"],
                ball_lx_nojima=f["blx"], ball_ay_nojima=f["bay"],
                ball_lane_nojima=FM.lane_of(f["blx"]),
                ball_third_nojima=FM.third_of(f["bay"], f["halfL"]),
                ball_ay_band10m_nojima=int(f["bay"] // 10) * 10,
            )
            for prefix, team in (("nojima", noj), ("opponent", opp)):
                sh = shape(f, team, noj) or {}
                row.update({f"fwd_{prefix}_{k}": v for k, v in sh.items()})
        fa = F[s["a"]]
        for prefix, team in (("nojima", noj), ("opponent", opp)):
            sh = shape(fa, team, noj) or {}
            row[f"seq_start_{prefix}_line_h_m"] = sh.get("line_h_m")
            row[f"seq_start_{prefix}_centroid_ay_m"] = sh.get("centroid_ay_m")
        return row

    rows_opp = [f14_row(s, r) for s, r in joined_opp]
    rows_noj = [f14_row(s, r) for s, r in joined_noj if r["open_exists"]]

    def agg(rows, shots_key):
        out = {}
        for st in ("ビハインド", "同点", "リード"):
            sel = [r for r in rows if r["score"] == st]
            sh = [x for r in sel for x in r[shots_key]]
            out[st] = dict(n=len(sel), shots=len(sh),
                           xg=round(sum(x["xg"] for x in sh), 4),
                           dates=sorted({r["date"] for r in sel}),
                           fwd_missing=sum(r["forwardness_moment"] is None
                                           for r in sel))
        return out

    repro = dict(opponent=agg(_base(rows_opp), "shots"), own_mirror=agg(_base(rows_noj), "open_shots"))   # Q-132: 表の再現照合は既存9試合分
    expected = {
        "opponent": {k: dict(n=v["n"], shots=v["shots"], xg=v["xg_total"])
                     for k, v in table["opponent"]["by_score"].items()},
        "own_mirror": {k: dict(n=v["n"], shots=v["shots"], xg=v["xg_total"])
                       for k, v in table["own_mirror"]["by_score"].items()},
    }
    mism = [f"{side} {st}: {repro[side][st]} 対 表{expected[side][st]}"
            for side in repro for st in repro[side]
            if any(repro[side][st][k] != expected[side][st][k]
                   for k in ("n", "shots", "xg"))]
    if mism:
        raise SystemExit("F-14表の再現不一致:\n" + "\n".join(mism))

    f14 = dict(
        title="F-14（旧U-14）行明細＋「前に出たか」定義案列（2026-12-11夜Q-009第2巡）",
        definitions=dict(
            denominator=("9試合。相手保持オープンプレー942局面（相手960局面から"
                         "除外区間方式で18局面が丸ごと外れ60局面が切断）＋自軍鏡像"
                         "931局面（ノジマ958局面から27局面が丸ごと外れ65局面が切断）。"
                         "f14-score-state-table-2026-12-11 と同一母数で、土台の行"
                         "（F-13C.rows／t16-rows-sub-ids の open_exists）をそのまま"
                         "持ち、seq_id・フレーム番号・定義案列を足しただけ"),
            forwardness_proposal=FORWARDNESS_PROPOSAL,
            confound=("ビハインドは相手側86局面・自軍側81局面ともベレーザ戦"
                      "2029-10-20の1試合だけ（reproduction の dates）。"
                      "「前に出る代償」と「相手が強いだけ」はこの明細でも"
                      "分けられず、判定は他の相手でビハインドになった母数が"
                      "溜まるまで保留。定義案列の値をスコア状態間で比べて"
                      "支持度を動かさないこと"),
            columns=("fwd_nojima_*／fwd_opponent_* は各チームの自チーム攻撃方向"
                     "基準（相手はノジマ基準から180度回転済み。line_h_m が大きい"
                     "ほど自陣ゴールから離れて前に出ている）。ball_*_nojima は"
                     "ノジマ基準。継続時間の待ち時間分離は "
                     "sequence-start-and-duration-2026-12-11.json へ seq_id で"
                     "結合する（同じ列を2ファイルに持たない）"),
            definition_version="FORMAT.md第9節 2026-12-11固定（1・4・6・12・13・18項）",
            status="定義案は未承認。判定・卒業判断はしていない",
        ),
        reproduction=dict(
            by_score=repro, table_expected=expected, mismatches=0,
            base_row_join=("F-13C 942行・T-16 958行とも日付×チーム内の順序で結合し、"
                           "minute／score／dur（T-16は open_exists・open_dur も）を"
                           "全行検算して不一致0件"),
            n_opponent=len(rows_opp), n_own_mirror=len(rows_noj),
            fwd_missing_opponent=sum(r["forwardness_moment"] is None for r in rows_opp),
            fwd_missing_own=sum(r["forwardness_moment"] is None for r in rows_noj),
        ),
        rows_opponent=rows_opp, rows_own_mirror=rows_noj,
    )

    # ---- 2. 全保持局面の開始の形と継続時間の分離
    seq_rows = []
    for s in seqs:
        F, a = s["frames"], s["a"]
        first = event_obs(s["first"], F, s["noj"], F[a]["dt"])
        seq_rows.append(dict(
            seq_id=s["seq_id"], date=s["date"], opponent=s["opponent"],
            beleza=s["beleza"], possessing=s["possessing"],
            minute=s["minute"], score=s["score"],
            frame_idx_start=a, frame_idx_end=s["b"],
            frame_idx_open_end=s["open_b"],
            open_exists=s["open_b"] >= a,
            cut_type=s["split"]["cut_type"], cut_kind=s["split"]["kind"],
            start_ball_lx_nojima=F[a]["blx"], start_ball_ay_nojima=F[a]["bay"],
            n_ball_events=s["n_ball_events"],
            n_ball_events_open=s["n_ball_events_open"],
            **duration_cols(s),
            first_ball_event=first,
            first_ball_event_open=event_obs(s["first_open"], F, s["noj"], F[a]["dt"]),
            prev_ball_event=event_obs(s["prev"], F, s["noj"], F[a]["dt"]),
            start_form_proposal=start_form(first),
        ))

    def cov(rows):
        waits = [r["wait_to_first_ball_event_sec"] for r in rows
                 if r["wait_to_first_ball_event_sec"] is not None]
        return dict(
            n=len(rows), open=sum(r["open_exists"] for r in rows),
            no_ball_event=sum(r["first_ball_event"] is None for r in rows),
            wait_median_sec=r2(statistics.median(waits)) if waits else None,
            wait_over_10s=sum(w > 10 for w in waits),
            dur_display_total_sec=r2(sum(r["dur_possession_display_sec"]
                                         for r in rows)),
            wait_total_sec=r2(sum(waits)),
            start_form=dict(collections.Counter(r["start_form_proposal"]
                                                for r in rows)),
        )

    seq_bundle = dict(
        title="全保持局面の開始の形と継続時間の待ち時間分離（2026-12-11夜Q-009第2巡）",
        definitions=dict(
            denominator=("9試合の全保持局面1,918局面（相手960＋ノジマ958。"
                         "long-possession-analysis の seq_indices、保持表示が"
                         "同一チームで続く区間・None 2秒超で切断）。セットプレー"
                         "除外（第9節4）は open_exists／cut_type／frame_idx_open_end "
                         "で後から切れる形で、除外済みの行ではない"),
            duration=("FORMAT第9節12。dur_possession_display_sec=保持表示の継続"
                      "時間（displayTick差／4、既存の dur と同一）、"
                      "wait_to_first_ball_event_sec=局面開始から保持チームの最初"
                      "のボールイベント（種別1〜5・7・8・10・11・12・13・15・16・24）"
                      "まで、dur_from_first_ball_event_sec=そのイベントから局面"
                      "終了まで。open_* はセットプレー切断後のオープンプレー区間"
                      "での同じ3量。ボールイベントの無い局面は null。"
                      "継続時間を比べる表では保持表示と最初のボールイベント"
                      "からの長さを併記すること（第9節12）"),
            start_form=START_FORM_PROPOSAL,
            join=("seq_id で f14-rows-forwardness-2026-12-11.json の行へ結合できる。"
                  "F-13C 942行＝相手の open_exists、T-16 958行＝ノジマ全行と"
                  "日付×チーム内の順序が一致することを生成時に全行検算済み"),
            definition_version="FORMAT.md第9節 2026-12-11固定（4・12・13・18項）",
            status="開始の形の分類は未承認の提案。判定には使っていない",
        ),
        reproduction=dict(
            opponent=cov([r for r in seq_rows if r["possessing"] == "相手"]),
            nojima=cov([r for r in seq_rows if r["possessing"] == "ノジマ"]),
            base_row_join="F-13C 942行・T-16 958行と minute／score／dur 等が全行一致（不一致0件）",
        ),
        rows=seq_rows,
    )

    for name, obj in (("f14-rows-forwardness-2026-12-11.json", f14),
                      ("sequence-start-and-duration-2026-12-11.json", seq_bundle)):
        (BASE / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1),
                                 encoding="utf-8")
        print(name, (BASE / name).stat().st_size)
    print(json.dumps(f14["reproduction"], ensure_ascii=False, indent=1))
    print(json.dumps(seq_bundle["reproduction"], ensure_ascii=False, indent=1))
    make_figures(rows_opp, rows_noj, seq_rows)


def make_figures(rows_opp, rows_noj, seq_rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = ["Noto Sans CJK JP", "Noto Serif CJK JP",
                                   "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    colors = {"ビハインド": "#c0392b", "同点": "#7f8c8d", "リード": "#2471a3"}

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.2), sharey=True)
    for ax, rows, ttl in (
            (axes[0], rows_opp, f"相手保持{len(rows_opp)}局面中、列のある"
             f"{sum(r.get('fwd_nojima_line_h_m') is not None for r in rows_opp)}局面（被シュート側）"),
            (axes[1], rows_noj, f"ノジマ保持{len(rows_noj)}局面中、列のある"
             f"{sum(r.get('fwd_nojima_line_h_m') is not None for r in rows_noj)}局面（鏡像）")):
        for st in ("同点", "リード", "ビハインド"):
            sel = [r for r in rows if r["score"] == st
                   and r.get("fwd_nojima_line_h_m") is not None]
            ax.scatter([r["ball_ay_nojima"] for r in sel],
                       [r["fwd_nojima_line_h_m"] for r in sel], s=14,
                       alpha=0.75 if st == "ビハインド" else 0.35,
                       color=colors[st], label=f"{st} {len(sel)}局面")
        ax.set_title(ttl, fontsize=11)
        ax.set_xlabel("最初のボールイベント時点のボール縦位置（m、ノジマ基準・+が相手ゴール方向）",
                      fontsize=9)
        ax.grid(alpha=0.25)
        ax.legend(fontsize=9)
    axes[0].set_ylabel("ノジマのライン高さ（m、自陣ゴールから4番目に近い選手まで）",
                       fontsize=9)
    fig.suptitle("F-14「前に出たか」定義案列の棚卸し（判定ではない）\n"
                 "ライン高さはボール位置に付いてくる。ビハインドはベレーザ戦1試合のみで、"
                 "スコア状態間の生の比較はしない", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.90))
    fig.savefig(BASE / "f14-rows-forwardness-2026-12-11.png", dpi=150)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.0))
    for ax, label in ((axes[0], "相手"), (axes[1], "ノジマ")):
        rows = [r for r in seq_rows if r["possessing"] == label
                and r["wait_to_first_ball_event_sec"] is not None]
        waits = [min(r["wait_to_first_ball_event_sec"], 60) for r in rows]
        ax.hist(waits, bins=30, color="#2471a3", alpha=0.8)
        ax.set_title(f"{label}保持{len(rows)}局面（ボールイベントあり）", fontsize=11)
        ax.set_xlabel("局面開始から最初のボールイベントまでの待ち時間（秒、60秒で打ち切り表示）",
                      fontsize=9)
        ax.grid(alpha=0.25)
    axes[0].set_ylabel("局面数", fontsize=9)
    fig.suptitle("保持局面の継続時間に入っている待ち時間（FORMAT第9節12の併記用、9試合1,918局面）",
                 fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(BASE / "sequence-start-and-duration-2026-12-11.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()

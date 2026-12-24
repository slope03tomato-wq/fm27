#!/usr/bin/env python3
"""セレッソ戦（2029-11-03、ホーム、ノジマ 2-0 セレッソ）試合後検証集計。

検証項目の正本は prematch-script.md 第9節（V1〜V4、内部検証設計）。
基準（支持/反証条件・分母・判定不能条件）は試合前に固定されたものを
動かさない。本スクリプトは数値・該当シーン・判定材料までを出し、
定性の最終判断は台本（postmatch-script.md）に残す。

物差し:
- 局面分割は clips-library/segment_match.py（保持切替から7秒の機械判定）を
  前回対戦の基準値算出と同一手順で使う（セレッソ基準=focus は前回 home、
  今回 away。どちらもセレッソ側を focus にした実行で前回基準値
  AT76件・起点 FT21/MT31/DT24・FT起点ボックス到達17/21 を再現済み）。
- ただし segment_match のゾーンは攻撃方向を期間で切り替えない固定符号で
  読むため、片方の期間で物理方向と反転する。独立判定（ルチル流儀:
  問い・データ・定義だけから別経路で再計算）として、期間ごとの実測の
  攻撃方向（GK保持位置とゴール位置で確定）でゾーンを読み直した
  「物理方向」集計を併記し、突き合わせる。
- 攻撃方向の実測: 今回 ノジマ p1=-y/p2=+y、セレッソ p1=+y/p2=-y。
  前回 セレッソ p1=-y/p2=+y（いずれもGK保持時のボール位置と
  ゴール時のボール位置で確認）。
- レーン境界は FORMAT どおり中央 |lx|<9.16 / ハーフスペース <20.16 /
  ワイド それ以上。lx = x * s（s=その期間の自チーム攻撃方向符号）で
  lx>0 を攻撃側の右とする（Takawa/Hurtré/Viklund の実測で整合）。
- ボックス到達は segment_match と同じ prog > halfL-16.5。
- 保持局面（スペル）は holder が当該選手に連続する区間（保持者なしの
  4tick以内の途切れは連結）。受領位置はスペル開始tickのボール位置。
- クロスは .fmlens イベント（種別 12/13/15/16）を選手IDで同定し、
  セットプレー区間（segment_match のSP区間）内のものは除外する。

使い方: python3 postmatch-verification.py
出力: postmatch/postmatch-verification.json と postmatch-verification.md
"""
import collections
import json
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
BASE = HERE.parents[1]
sys.path.insert(0, str(BASE / "clips-library"))
sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
import segment_match as SM  # noqa: E402
import build_cross_ledger as B  # noqa: E402

THIS = BASE / "data/2029-30/fmlens/replay-2029-11-03-cerezo.json"
PREV = BASE / "data/2029-30/fmlens/replay-2029-09-26-cerezo.json"
THIS_F = BASE / ("data/2029-30/fmlens/"
                 "2029-11-03-ノジマステラ神奈川相模原-vs-セレッソ大阪ヤンマーレディース-2-0.fmlens")
OUT = HERE / "postmatch"
TPS = 4

# 攻撃方向符号 s（prog = s*y が攻撃方向の前進）
SIGN = {
    "this": {"home": {1: -1, 2: 1}, "away": {1: 1, 2: -1}},   # ノジマ home / セレッソ away
    "prev": {"home": {1: -1, 2: 1}, "away": {1: 1, 2: -1}},   # セレッソ home / ノジマ away
}
CROSS_TYPES = (12, 13, 15, 16)
SHOT_TYPES = (1, 2, 3, 4, 5)
PASS_TYPES = (7, 8, 10, 11)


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


def clock(period, tick_in_period):
    s = tick_in_period / TPS
    return f"{period}P {int(s)//60:02d}:{int(s)%60:02d}"


def lane_rank(abs_lx):
    return 0 if abs_lx < 9.16 else 1 if abs_lx < 20.16 else 2


def third_of(prog, halfL):
    return "FT" if prog > halfL / 3 else "MT" if prog >= -halfL / 3 else "DT"


class Match:
    def __init__(self, path, tag):
        self.d = json.load(open(path))
        self.tag = tag
        self.fr = self.d["frames"]
        self.meta = self.d["meta"]
        self.halfL = self.meta["halfL"]
        self.n = len(self.fr["dt"])
        # holder / frames.idx は players リストの連番(index)を使う（slot ではない。
        # 実測で照合済み: holder の選手位置とボール位置が一致するのは index 解釈のみ）
        self.players = {}
        for i, p in enumerate(self.d["players"]):
            p = dict(p); p["_idx"] = i
            self.players[i] = p
        self.by_name = {p["name"]: p for p in self.players.values()}
        self.by_id = {p["id"]: p for p in self.d["players"]}
        # poss を前方補完（segment_match と同じ）
        self.poss = []
        last = -1
        for i in range(self.n):
            p = self.fr["poss"][i]
            if p in (0, 1):
                last = p
            self.poss.append(last)
        self.per_idxs = {1: [], 2: []}
        for i in range(self.n):
            if self.fr["per"][i] in (1, 2):
                self.per_idxs[self.fr["per"][i]].append(i)
        # セットプレー区間（period, tick_in_period 範囲）: 両focusで共通
        self.sp_ranges = []
        for per in (1, 2):
            _, rows = SM.main(str(path), per, focus="home")
            for r in rows:
                if r["phase"] == "セットプレー":
                    self.sp_ranges.append((per, r["start_tick_in_period"],
                                           r["end_tick_in_period"]))

    def in_sp(self, period, tick_in_period):
        return any(per == period and s <= tick_in_period <= e
                   for per, s, e in self.sp_ranges)

    def ball(self, i):
        b = self.fr["ball"][i]
        return b[0] / 100.0, b[1] / 100.0

    def frame_of(self, period, tick_in_period):
        return self.per_idxs[period][tick_in_period]

    def spells(self, slot):
        """holder スペル（slot は players の index。期間ごと、保持者なし4tick以内の途切れを連結）。"""
        out = []
        for per in (1, 2):
            idxs = self.per_idxs[per]
            runs = []
            cur = None
            gap = 0
            for k, i in enumerate(idxs):
                h = self.fr["holder"][i]
                if h == slot:
                    if cur is None:
                        cur = [k, k]
                    else:
                        cur[1] = k
                    gap = 0
                elif cur is not None:
                    if h == -1 and gap < 4:
                        gap += 1
                    else:
                        runs.append(tuple(cur))
                        cur = None
                        gap = 0
            if cur is not None:
                runs.append(tuple(cur))
            for s, e in runs:
                out.append({"period": per, "start": s, "end": e,
                            "start_i": idxs[s], "end_i": idxs[e]})
        return out

    def seq_from(self, start_i, team_i):
        """start_i から保持が続く区間（SP区間に入ったら打ち切り）。"""
        i = start_i
        per = self.fr["per"][i]
        idxs = self.per_idxs[per]
        k0 = idxs.index(start_i)
        end_i = start_i
        for k in range(k0, len(idxs)):
            j = idxs[k]
            if self.poss[j] != team_i or self.in_sp(per, k):
                break
            end_i = j
        return end_i

    def on_pitch_minutes(self, slot):
        cnt = 0
        for i in range(self.n):
            if slot in self.fr["idx"][i]:
                cnt += 1
        return cnt / TPS / 60.0

    def first_frame_with(self, slot):
        for i in range(self.n):
            if slot in self.fr["idx"][i]:
                return i
        return None


def player_spell_stats(m, slot, team, sign_map):
    """受領スペルの一覧（攻撃フレーム座標つき）。"""
    team_i = 0 if team == "home" else 1
    res = []
    for sp in m.spells(slot):
        per = sp["period"]
        s = sign_map[team][per]
        x0, y0 = m.ball(sp["start_i"])
        lx0, prog0 = x0 * s, y0 * s
        # スペル内の最小レーンランクと最大前進
        min_rank = lane_rank(abs(lx0))
        max_prog = prog0
        for k in range(sp["start"], sp["end"] + 1):
            i = m.per_idxs[per][k]
            x, y = m.ball(i)
            min_rank = min(min_rank, lane_rank(abs(x * s)))
            max_prog = max(max_prog, y * s)
        end_i = m.seq_from(sp["start_i"], team_i)
        seq_max_prog = prog0
        j = sp["start_i"]
        while j <= end_i:
            x, y = m.ball(j)
            seq_max_prog = max(seq_max_prog, y * s)
            j += 1
        res.append({
            "period": per, "clock": clock(per, sp["start"]),
            "lx": round(lx0, 1), "prog": round(prog0, 1),
            "third": third_of(prog0, m.halfL),
            "lane_rank": lane_rank(abs(lx0)),
            "inside": min_rank < lane_rank(abs(lx0)),
            "box_in_spell": max_prog > m.halfL - 16.5,
            "box_in_seq": seq_max_prog > m.halfL - 16.5,
        })
    return res


def v1(m, prev):
    """V1: Takawa の内側侵入。鏡像は Hurtré。"""
    out = {}
    for tag, mm, team in (("this", m, "away"), ("prev", prev, "home")):
        sm_ = SIGN[tag]
        tk = mm.by_name["Serika Takawa"]
        hu = mm.by_name["Océane Hurtré"]
        for key, pl in (("takawa", tk), ("hurtre", hu)):
            spells = player_spell_stats(mm, pl["_idx"], team, sm_)
            if key == "takawa":
                den = [r for r in spells if r["lx"] >= 9.16]
            else:
                den = [r for r in spells if r["lx"] <= -9.16]
            out[f"{tag}_{key}"] = {
                "spells_all": len(spells), "denominator": len(den),
                "inside": sum(1 for r in den if r["inside"]),
                "inside_rate": (round(100 * sum(1 for r in den if r["inside"]) / len(den), 1)
                                if den else None),
                "box_seq": sum(1 for r in den if r["box_in_seq"]),
                "rows": den,
            }
    out["this_takawa_minutes"] = round(m.on_pitch_minutes(
        m.by_name["Serika Takawa"]["_idx"]), 1)
    out["prev_takawa_minutes"] = round(prev.on_pitch_minutes(
        prev.by_name["Serika Takawa"]["_idx"]), 1)
    return out


def events_this():
    try:
        return B.parse(str(THIS_F))
    except Exception:
        # 空・切断・破損のときだけ救済を試す（正常時は二重に読まない）。
        # Q-1321: 正本（大宮戦フォルダ）の prepare_fmlens を移植したもの
        path, warnings = prepare_fmlens(THIS_F)
        if path == THIS_F and not warnings:
            raise  # パース自体は通るのに落ちた＝入力以外の問題。そのまま上げる
        return B.parse(str(path))


def v2(m, events):
    """V2: Hurtré のクロス供給（FT左ワイド起点、セットプレー除外）。"""
    hu = m.by_name["Océane Hurtré"]
    sign = SIGN["this"]["away"]
    crosses = []
    for e in events:
        if e["eventType"] not in CROSS_TYPES or e["playerId"] != hu["id"]:
            continue
        i = min(e["tick"], m.n - 1)
        per = m.fr["per"][i]
        # SP除外: tick はフレームindexとほぼ一致。period内tickへ変換
        k = m.per_idxs[per].index(i) if i in m.per_idxs[per] else None
        if k is not None and m.in_sp(per, k):
            continue
        s = sign[per]
        lx, prog = e["lat"] * s, e["lon"] * s
        ex, ey = e["traj"][-1]
        e_lx, e_prog = ex * s, ey * s
        crosses.append({
            "period": per, "clock": clock(per, k or 0),
            "lx": round(lx, 1), "prog": round(prog, 1),
            "zone": third_of(prog, m.halfL) + ("左ワイド" if lx <= -20.16 else
                                               "左HS" if lx <= -9.16 else "中央寄り"),
            "end_prog": round(e_prog, 1), "end_lx": round(e_lx, 1),
            "area": e_prog > m.halfL - 16.5 and abs(e_lx) <= 20.16,
            "type": e["eventType"],
        })
    ftwide = [c for c in crosses if c["prog"] > m.halfL / 3 and c["lx"] <= -20.16]
    spells = player_spell_stats(m, hu["_idx"], "away", SIGN["this"])
    den = [r for r in spells if r["prog"] > m.halfL / 3 and r["lx"] <= -20.16]
    return {
        "denominator_spells": len(den), "den_rows": den,
        "crosses_all_open": len(crosses), "crosses": crosses,
        "crosses_ft_leftwide": len(ftwide),
        "area_ft_leftwide": sum(1 for c in ftwide if c["area"]),
        "hurtre_minutes": round(m.on_pitch_minutes(hu["_idx"]), 1),
        "shimabukuro_minutes": round(m.on_pitch_minutes(
            m.by_name["Namie Shimabukuro"]["_idx"]), 1),
        "shimabukuro_firsthalf_exit": None,
    }


def seg_table(m, focus):
    """segment_match の素集計（focus チーム基準）。"""
    tot = {}
    for per in (1, 2):
        _, rows = SM.main(str(THIS), per, focus=focus)
        for r in rows:
            key = r["phase"]
            d = tot.setdefault(key, {"n": 0, "dur": 0.0,
                                     "start": collections.Counter(),
                                     "max": collections.Counter(),
                                     "end": collections.Counter()})
            d["n"] += 1
            d["dur"] += r["duration_s"]
            d["start"][r["start_zone"]] += 1
            d["max"][r["max_zone"]] += 1
            d["end"][r["end_reason"]] += 1
    for d in tot.values():
        d["start"] = dict(d["start"]); d["max"] = dict(d["max"]); d["end"] = dict(d["end"])
        d["dur"] = round(d["dur"], 1)
    return tot


def transitions_phys(m, team):
    """物理方向で読み直した攻撃トランジション（focus=team で分割し直し）。"""
    focus = team
    team_i = 0 if team == "home" else 1
    sign = SIGN["this"][team]
    rows_all = []
    for per in (1, 2):
        _, rows = SM.main(str(THIS), per, focus=focus)
        idxs = m.per_idxs[per]
        s = sign[per]
        for r in rows:
            if r["phase"] != "攻撃トランジション":
                continue
            st, en = r["start_tick_in_period"], r["end_tick_in_period"]
            ball = [m.ball(idxs[k]) for k in range(st, en + 1)]
            sx = s * ball[0][1]
            z = third_of(sx, m.halfL)
            maxp = max(s * b[1] for b in ball)
            rows_all.append({"period": per, "clock": r["start_clock"],
                             "start_zone": z,
                             "box": maxp > m.halfL - 16.5,
                             "mid_plus": maxp > -m.halfL / 3,
                             "end_reason": r["end_reason"]})
    return rows_all


def v3(m, prev):
    """V3: セレッソ攻撃トランジションの起点の高さ（固定手順＋物理方向）。"""
    out = {}
    # 固定手順（segment_match セレッソ基準。前回=home、今回=away）
    for tag, mm, foc in (("prev", prev, "home"), ("this", m, "away")):
        ft = box = tot = 0
        zones = collections.Counter()
        for per in (1, 2):
            _, rows = SM.main(str(PREV if tag == "prev" else THIS), per, focus=foc)
            for r in rows:
                if r["phase"] != "攻撃トランジション":
                    continue
                tot += 1
                zones[r["start_zone"]] += 1
                if r["start_zone"] == "ファイナルサード":
                    ft += 1
                    if r["max_zone"] == "ボックス到達":
                        box += 1
        out[f"{tag}_tool"] = {"total": tot, "zones": dict(zones),
                              "ft": ft, "ft_box": box,
                              "ft_box_rate": round(100 * box / ft, 1) if ft else None}
    # 物理方向（今回分のみ。対象はセレッソ）
    rows = transitions_phys(m, "away")
    ft = [r for r in rows if r["start_zone"] == "FT"]
    out["this_phys"] = {"total": len(rows),
                        "zones": dict(collections.Counter(r["start_zone"] for r in rows)),
                        "ft": len(ft), "ft_box": sum(1 for r in ft if r["box"]),
                        "ft_rows": ft}
    # 鏡像: ノジマ側（物理方向）
    rows_n = transitions_phys(m, "home")
    ftn = [r for r in rows_n if r["start_zone"] == "FT"]
    out["this_phys_nojima"] = {"total": len(rows_n),
                               "zones": dict(collections.Counter(r["start_zone"] for r in rows_n)),
                               "ft": len(ftn), "ft_box": sum(1 for r in ftn if r["box"])}
    # 鏡像: ノジマ側（固定手順）
    ft = box = tot = 0
    for per in (1, 2):
        _, rows = SM.main(str(THIS), per, focus="home")
        for r in rows:
            if r["phase"] != "攻撃トランジション":
                continue
            tot += 1
            if r["start_zone"] == "ファイナルサード":
                ft += 1
                if r["max_zone"] == "ボックス到達":
                    box += 1
    out["this_tool_nojima"] = {"total": tot, "ft": ft, "ft_box": box,
                               "ft_box_rate": round(100 * box / ft, 1) if ft else None}
    return out


def v4(m):
    """V4: ノジマ攻撃トランジション（物理方向、segment 分割ベース）。"""
    rows = transitions_phys(m, "home")
    # 次セグメントの局面は transitions_phys では持たないため、別途 focus=home で走査
    detail = []
    for per in (1, 2):
        _, srows = SM.main(str(THIS), per, focus="home")
        idxs = m.per_idxs[per]
        s = SIGN["this"]["home"][per]
        for j, r in enumerate(srows):
            if r["phase"] != "攻撃トランジション":
                continue
            st, en = r["start_tick_in_period"], r["end_tick_in_period"]
            ball = [m.ball(idxs[k]) for k in range(st, en + 1)]
            maxp = max(s * b[1] for b in ball)
            nxt = srows[j + 1]["phase"] if j + 1 < len(srows) else "ハーフ終了"
            detail.append({"period": per, "clock": r["start_clock"],
                             "mid_plus": maxp > -m.halfL / 3,
                             "next_phase": nxt,
                             "end_reason": r["end_reason"]})
    n = len(detail)
    return {
        "denominator": n,
        "mid_plus": sum(1 for r in detail if r["mid_plus"]),
        "mid_plus_rate": round(100 * sum(1 for r in detail if r["mid_plus"]) / n, 1) if n else None,
        "relost": sum(1 for r in detail if r["next_phase"] == "守備トランジション"),
        "relost_rate": round(100 * sum(1 for r in detail if r["next_phase"] == "守備トランジション") / n, 1) if n else None,
        "to_nonposs": sum(1 for r in detail if r["next_phase"] == "非保持"),
        "to_nonposs_rate": round(100 * sum(1 for r in detail if r["next_phase"] == "非保持") / n, 1) if n else None,
        "next_counter": dict(collections.Counter(r["next_phase"] for r in detail)),
        "rows": detail,
    }


def phases_and_facts(m, events):
    out = {}
    out["seg_home"] = seg_table(m, "home")
    # 支配率（poss tick 割合）
    c = collections.Counter(m.poss)
    out["possession"] = {"nojima": c[0], "cerezo": c[1], "none": c[-1],
                         "nojima_rate": round(100 * c[0] / (c[0] + c[1]), 1)}
    # シュート
    shots = {"home": [], "away": []}
    for e in events:
        if e["eventType"] in SHOT_TYPES:
            pl = m.by_id.get(e["playerId"])
            shots[e["team"]].append({
                "tick": e["tick"], "type": e["eventType"],
                "player": pl["name"] if pl else f"pid{e['playerId']}",
                "x": round(e["lat"], 1), "y": round(e["lon"], 1)})
    out["shots"] = {k: {"n": len(v), "rows": v} for k, v in shots.items()}
    # ゴール（JSON events）
    out["goals"] = m.d["events"]
    # 先発と交代（最初に現れるフレーム）
    start_i = {1: m.per_idxs[1][0], 2: m.per_idxs[2][0]}
    xi = {}
    for team in ("home", "away"):
        names = []
        for p in m.players.values():
            if p["team"] == team and p["_idx"] in m.fr["idx"][start_i[1]]:
                names.append(p["name"])
        xi[team] = names
    out["starting_xi"] = xi
    subs = []
    for p in m.players.values():
        f0 = m.first_frame_with(p["_idx"])
        if f0 is not None and f0 > start_i[1] + TPS * 60:
            per = m.fr["per"][f0]
            k = m.per_idxs[per].index(f0)
            subs.append({"name": p["name"], "team": p["team"],
                         "clock": clock(per, k)})
    out["substitutes_entered"] = subs
    out["minutes"] = {p["name"]: round(m.on_pitch_minutes(p["_idx"]), 1)
                      for p in m.players.values()}
    return out


def kemelli(m, events):
    """付録C: Kemelli の配球（ロング割合と回収先）。"""
    gk = m.by_name["Kemelli"]
    sign = SIGN["this"]["away"]
    rows = []
    for e in events:
        if e["playerId"] != gk["id"] or e["eventType"] not in PASS_TYPES + CROSS_TYPES:
            continue
        i = min(e["tick"], m.n - 1)
        per = m.fr["per"][i]
        s = sign[per]
        dist = abs(e["traj"][-1][1] - e["lon"])  # 縦距離で近似せず実距離を使う
        import math
        dist = math.hypot(e["traj"][-1][0] - e["lat"], e["traj"][-1][1] - e["lon"])
        recv = m.by_id.get(e["receiverId"])
        rows.append({"period": per, "dist": round(dist, 1),
                     "long": dist >= 40,
                     "receiver": recv["name"] if recv else None,
                     "receiver_team": recv["team"] if recv else None})
    n = len(rows)
    longs = [r for r in rows if r["long"]]
    return {"total": n, "long": len(longs),
            "long_rate": round(100 * len(longs) / n, 1) if n else None,
            "long_recovered_cerezo": sum(1 for r in longs if r["receiver_team"] == "away"),
            "long_recovered_nojima": sum(1 for r in longs if r["receiver_team"] == "home"),
            "long_no_receiver": sum(1 for r in longs if r["receiver_team"] is None),
            "rows": rows}


def main():
    m = Match(THIS, "this")
    prev = Match(PREV, "prev")
    _, events = events_this()
    res = {
        "v1": v1(m, prev),
        "v2": v2(m, events),
        "v3": v3(m, prev),
        "v4": v4(m),
        "facts": phases_and_facts(m, events),
        "kemelli": kemelli(m, events),
    }
    OUT.mkdir(exist_ok=True)
    (OUT / "postmatch-verification.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: (v if k == "kemelli" else "…") for k, v in res.items()},
                     ensure_ascii=False)[:200])
    print("v1 this takawa:", {k: res["v1"]["this_takawa"][k] for k in
                              ("spells_all", "denominator", "inside", "inside_rate", "box_seq")})
    print("v1 prev takawa:", {k: res["v1"]["prev_takawa"][k] for k in
                              ("spells_all", "denominator", "inside", "inside_rate", "box_seq")})
    print("v1 this hurtre:", {k: res["v1"]["this_hurtre"][k] for k in
                              ("spells_all", "denominator", "inside", "inside_rate", "box_seq")})
    print("v2:", {k: res["v2"][k] for k in ("denominator_spells", "crosses_all_open",
                                           "crosses_ft_leftwide", "area_ft_leftwide",
                                           "hurtre_minutes", "shimabukuro_minutes")})
    print("v3 tool this:", res["v3"]["this_tool"], "prev:", res["v3"]["prev_tool"])
    print("v3 phys this:", {k: res["v3"]["this_phys"][k] for k in ("total", "zones", "ft", "ft_box")})
    print("v3 phys nojima:", res["v3"]["this_phys_nojima"], "tool nojima:", res["v3"]["this_tool_nojima"])
    print("v4:", {k: res["v4"][k] for k in ("denominator", "mid_plus", "mid_plus_rate",
                                            "relost", "relost_rate", "to_nonposs", "to_nonposs_rate",
                                            "next_counter")})
    print("kemelli:", {k: res["kemelli"][k] for k in ("total", "long", "long_rate",
                                                      "long_recovered_cerezo", "long_recovered_nojima",
                                                      "long_no_receiver")})
    print("possession:", res["facts"]["possession"])
    print("shots:", {k: v["n"] for k, v in res["facts"]["shots"].items()})
    print("xi away:", res["facts"]["starting_xi"]["away"])
    print("xi home:", res["facts"]["starting_xi"]["home"])
    print("subs:", res["facts"]["substitutes_entered"])


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""fmlens メタデータレコード（名前・能力値・プロフィール）のデコーダ。2026-12-11 Q-020。

現行の高速パーサ（data/2029-30/cross-ledger/build_cross_ledger.py parse）は
レコード種別1（メタデータ）・5（メタデータ差分）を長さ分読み飛ばすため、
.fmlens 本体に入っている名前辞書・スロット対応・能力値が取れなかった。
本モジュールはその2種別だけを読む独立実装で、フレーム集計には触らない
（既存集計の数字は変わらない）。

形式の事実（レコード配置・フィールド順・版分岐）は FMMatchLens 公式
リポジトリ（github.com/osnsyc/FMMatchLens、MIT License、Copyright (c) 2026
osnsyc）の frontend アーカイブパーサのテキストを読んで確認し、Python で
書き直したもの。上流コードの実行・同梱はしていない。手元の9試合は
structure 2.12。分岐は minor 4/5/6/7/9/11/13/15 まで入れてあるが、
実物で検算済みなのは 2.12 のみ（fmlens-attribute-decoder-2026-12-11.md）。

使い方:
  python3 fmlens_metadata.py <file.fmlens> [...]   # 最新リビジョンをJSONで標準出力
  from fmlens_metadata import read_metadata_timeline, latest_metadata
"""
import json
import pathlib
import struct
import sys

POSITION_LABELS = ["GK", "SW", "DL", "DC", "DR", "DM", "ML", "MC", "MR",
                   "AML", "AMC", "AMR", "ST", "WBL", "WBR"]

SEASON_SLOT_NAMES = ["friendly", "league", "cup", "otherCompetition",
                     "international", "clubTotal", "unknown", "internationalTotal"]
SEASON_SLOT_FIELDS = ["ratingSumTimes10", "minutes", "starts",
                      "substituteAppearances", "appearances", "goals", "assists",
                      "goalsConceded", "penaltyAttempts", "penaltiesScored",
                      "playerOfMatchAwards", "redCards", "yellowCards", "cleanSheets"]
SEASON_DETAILED_FIELDS = [
    "teamGoals", "teamGoalsConceded", "wins", "losses", "passesAttempted",
    "passesCompleted", "tacklesAttempted", "tacklesWon", "headersAttempted",
    "headersWon", "dribbles", "fouls", "fouled", "shots", "shotsOnTarget",
    "errorsLeadingToGoal", "distanceKmTimes10", "offsides",
    "openPlayCrossesCompleted", "keyPasses", "keyTackles", "interceptions",
    "chancesCreated", "blocks", "possessionLost", "possessionWon",
    "expectedGoalsTimes100", "expectedAssistsTimes100", "clearances",
    "goalsOutsideBox", "openPlayCrossesAttempted", "shotsOutsideBox",
    "goalsPreventedTimes100", "sprints", "progressivePasses", "pressesAttempted",
    "pressesWon", "openPlayKeyPasses", "nonPenaltyExpectedGoalsTimes100",
    "crossesAttempted", "crossesCompleted", "headersLost"]
SEASON_DETAILED_FIELDS_215 = [
    "expectedGoalsFacedTimes100", "savesTipped",
    "expectedGoalsOnTargetFacedTimes100", "keyHeaders", "directFreeKickGoals",
    "secondYellowCards", "freeKickShots", "goalsMinusExpectedGoalsTimes100",
    "defensiveBlocks", "shortPassesAttempted", "shortPassesCompleted",
    "mediumPassesAttempted", "mediumPassesCompleted", "longPassesAttempted",
    "longPassesCompleted", "switchesAttempted", "switchesCompleted"]


class Reader:
    __slots__ = ("b", "o")

    def __init__(self, b):
        self.b = b
        self.o = 0

    @property
    def at_end(self):
        return self.o >= len(self.b)

    def byte(self):
        v = self.b[self.o]
        self.o += 1
        return v

    def boolean(self):
        return self.byte() != 0

    def u16(self):
        v = struct.unpack_from("<H", self.b, self.o)[0]
        self.o += 2
        return v

    def u32(self):
        v = struct.unpack_from("<I", self.b, self.o)[0]
        self.o += 4
        return v

    def f32(self):
        v = struct.unpack_from("<f", self.b, self.o)[0]
        self.o += 4
        return v

    def u64(self):
        v = struct.unpack_from("<Q", self.b, self.o)[0]
        self.o += 8
        return v

    def bytes(self, n):
        v = self.b[self.o:self.o + n]
        if len(v) != n:
            raise ValueError("record truncated")
        self.o += n
        return v

    def varuint(self):
        r = s = 0
        while True:
            x = self.byte()
            r |= (x & 0x7F) << s
            s += 7
            if not x & 0x80:
                return r

    def varint(self):
        raw = self.varuint()
        return (raw >> 1) ^ -(raw & 1)

    def string(self):
        return self.bytes(self.varuint()).decode("utf-8")


def _nullable_uint(r):
    return r.varuint() if r.boolean() else None


def _nullable_int(r):
    return r.varint() if r.boolean() else None


def _string_id(r, strings):
    i = r.varuint()
    if i == 0:
        return None
    if i >= len(strings):
        raise ValueError(f"string id {i} out of range ({len(strings)})")
    return strings[i]


def _string_table(r):
    n = r.varuint()
    if n > 16384:
        raise ValueError("string table too large")
    return [None] + [r.string() for _ in range(n)]


def _team(r, strings, minor):
    t = dict(uid=_nullable_uint(r), clubUid=_nullable_uint(r),
             name=_string_id(r, strings) or "",
             backgroundColour=_nullable_uint(r),
             foregroundColour=_nullable_uint(r),
             outlineColour=_nullable_uint(r),
             logoPath=_string_id(r, strings))
    if minor >= 9:
        for k in ("shirtBackgroundColor", "shirtForegroundColor",
                  "shirtOutlineColor", "goalkeeperShirtBackgroundColor",
                  "goalkeeperShirtForegroundColor", "goalkeeperShirtOutlineColor",
                  "shirtStyle", "shirtBackType", "goalkeeperShirtStyle",
                  "goalkeeperShirtBackType", "shirtNumberColor",
                  "shirtNumberOutlineColor", "goalkeeperShirtNumberColor",
                  "goalkeeperShirtNumberOutlineColor"):
            t[k] = _nullable_uint(r)
    elif minor >= 7:
        for k in ("iconForegroundColor", "iconBackgroundColor",
                  "goalkeeperShirtBackgroundColor"):
            t[k] = _nullable_uint(r)
    return t


def _competition(r, strings):
    return dict(uid=_nullable_uint(r), name=_string_id(r, strings),
                logoPath=_string_id(r, strings),
                primaryColour=_nullable_uint(r),
                secondaryColour=_nullable_uint(r),
                tertiaryColour=_nullable_uint(r))


def _manager(r, strings):
    if not r.boolean():
        return None
    return dict(uid=_nullable_uint(r), firstName=_string_id(r, strings),
                secondName=_string_id(r, strings),
                isHumanControlled=r.boolean())


def _assignment(r, strings):
    if not r.boolean():
        return None
    return dict(positionMask=r.varuint(), position=_string_id(r, strings) or "",
                roleDuty=str(r.varuint()), role=_string_id(r, strings) or "",
                roleAbbreviation=_string_id(r, strings) or "",
                duty=_string_id(r, strings))


def _season_detailed(r, minor):
    if not r.boolean():
        return None
    fields = SEASON_DETAILED_FIELDS + (SEASON_DETAILED_FIELDS_215 if minor >= 15 else [])
    return {k: _nullable_int(r) for k in fields}


def _season_slot(r, minor):
    if not r.boolean():
        return None
    out = {k: _nullable_int(r) for k in SEASON_SLOT_FIELDS}
    out["detailed"] = _season_detailed(r, minor)
    return out


def _profile(r, minor):
    if not r.boolean():
        return None
    p = {k: _nullable_int(r) for k in
         ("weeklyWage", "heightCm", "condition", "morale", "currentAbility",
          "potentialAbility", "currentReputation")}
    if minor >= 4:
        p["dateOfBirth"] = r.string() or None
        p["nationUid"] = _nullable_uint(r)
        p["bodyType"] = _nullable_int(r)
        p["guideValueGbp"] = _nullable_uint(r)
        for k in ("internationalApps", "internationalGoals", "youthApps", "youthGoals"):
            p[k] = _nullable_int(r)
    if minor >= 7:
        p["matchSharpness"] = _nullable_int(r)
        p["seasonStats"] = ({k: _season_slot(r, minor) for k in SEASON_SLOT_NAMES}
                            if r.boolean() else None)
    return p


def _attribute_group(r, strings):
    n = r.varuint()
    if n > 1024:
        raise ValueError("attribute group too large")
    out = {}
    for _ in range(n):
        name = _string_id(r, strings)
        if not name:
            raise ValueError("invalid attribute name reference")
        out[name] = r.varint()
    return out


def _attributes(r, strings, minor):
    if not r.boolean():
        return None
    out = {k: _attribute_group(r, strings)
           for k in ("technical", "mental", "physical", "goalkeeping")}
    if minor >= 6:
        out["traits"] = f"{r.u64():016X}"
    return out


def _player(r, strings, minor):
    slot = r.varuint()
    player_id = r.varint()
    uid = _nullable_uint(r)
    team_raw = r.byte()
    if team_raw > 1:
        raise ValueError(f"invalid team byte {team_raw}")
    shirt = _nullable_int(r)
    squad = _nullable_int(r) if minor >= 7 else shirt
    position = _string_id(r, strings)
    familiarities = ({label: r.byte() for label in POSITION_LABELS}
                     if r.boolean() else None)
    in_poss = _assignment(r, strings)
    out_poss = _assignment(r, strings)
    first = _string_id(r, strings)
    second = _string_id(r, strings)
    common = _string_id(r, strings)
    display = _string_id(r, strings) or f"Player {player_id}"
    shirt_name = _string_id(r, strings) if minor >= 7 else (common or display)
    return dict(slot=slot, playerId=player_id, uid=uid,
                team="away" if team_raw == 1 else "home",
                shirtNumber=shirt, squadNumber=squad, shirtName=shirt_name,
                position=position, positionFamiliarities=familiarities,
                inPossession=in_poss, outOfPossession=out_poss,
                firstName=first, secondName=second, commonName=common,
                displayName=display, portraitPath=_string_id(r, strings),
                profile=_profile(r, minor),
                attributes=_attributes(r, strings, minor))


def _full_metadata(payload, minor):
    r = Reader(payload)
    revision = r.varuint()
    captured = r.varint()
    strings = _string_table(r)
    home = _team(r, strings, minor)
    away = _team(r, strings, minor)
    n = r.varuint()
    if n > 255:
        raise ValueError("player count too large")
    players = [_player(r, strings, minor) for _ in range(n)]
    meta = dict(revision=revision, capturedTick=captured, home=home, away=away,
                players=players, matchDate=None, competition=None, pomUid=0,
                halfPitchWidth=None, halfPitchLength=None)
    if not r.at_end:
        flags = r.byte()
        allowed = (0x3F if minor >= 13 else 0x1F if minor >= 11 else
                   0x0F if minor >= 6 else 0x07 if minor >= 5 else 0x03)
        if flags == 0 or flags & ~allowed:
            raise ValueError(f"unknown metadata extension flags {flags:#x}")
        if flags & 0x01:
            meta["matchDate"] = r.string()
        if flags & 0x02:
            home["manager"] = _manager(r, strings)
            away["manager"] = _manager(r, strings)
        if flags & 0x04:
            meta["halfPitchWidth"] = r.f32()
            meta["halfPitchLength"] = r.f32()
        if flags & 0x08:
            meta["competition"] = _competition(r, strings)
        if flags & 0x10:
            meta["pomUid"] = r.u32()
        if flags & 0x20:
            for k in ("stageName", "roundName", "legName"):
                meta[k] = r.string() or None
    if not r.at_end:
        raise ValueError(f"metadata trailing bytes: {len(payload) - r.o}")
    return meta


def _delta_metadata(payload, minor, previous):
    import copy
    r = Reader(payload)
    revision = r.varuint()
    captured = r.varint()
    strings = _string_table(r)
    meta = copy.deepcopy(previous)
    meta.update(revision=revision, capturedTick=captured)
    team_flags = r.byte()
    if team_flags & ~0x03:
        raise ValueError("unknown delta team flags")
    for bit, side in ((0x01, "home"), (0x02, "away")):
        if team_flags & bit:
            manager = meta[side].get("manager")
            meta[side] = _team(r, strings, minor)
            meta[side]["manager"] = manager
    players = meta["players"]
    for _ in range(r.varuint()):
        flags = r.byte()
        if flags & 0x01:
            players.append(_player(r, strings, minor))
            continue
        pid = r.varint()
        match = [p for p in players if p["playerId"] == pid]
        if len(match) != 1:
            raise ValueError(f"delta references {len(match)} players for id {pid}")
        if flags & 0x02:
            match[0]["inPossession"] = _assignment(r, strings)
        if flags & 0x04:
            match[0]["outOfPossession"] = _assignment(r, strings)
    players.sort(key=lambda p: p["slot"])
    if minor >= 5:
        flags = r.byte()
        allowed = 0x0F if minor >= 13 else 0x07 if minor >= 11 else 0x03 if minor >= 6 else 0x01
        if flags & ~allowed:
            raise ValueError(f"unknown delta extension flags {flags:#x}")
        if flags & 0x01:
            meta["halfPitchWidth"] = r.f32()
            meta["halfPitchLength"] = r.f32()
        if flags & 0x02:
            meta["competition"] = _competition(r, strings)
        if flags & 0x04:
            meta["pomUid"] = r.u32()
        if flags & 0x08:
            for k in ("matchDate", "stageName", "roundName", "legName"):
                meta[k] = r.string() or None
    if not r.at_end:
        raise ValueError(f"metadata delta trailing bytes: {len(payload) - r.o}")
    return meta


def read_metadata_timeline(path):
    """レコード1/5を出現順に適用したメタデータの時系列を返す。

    フレーム（種別2）はヘッダの長さで飛ばすだけで中身は読まない。
    末尾バイトが残るレコードは例外にする（形式の読み違いを黙って通さない）。
    """
    b = pathlib.Path(path).read_bytes()
    r = Reader(b)
    if r.bytes(8) != b"FMLENS2\x00":
        raise ValueError("not a FMLENS2 archive")
    major, minor = r.u16(), r.u16()
    r.o = r.u32()  # headerLength
    timeline = []
    current = None
    while not r.at_end:
        record_type = r.byte()
        if record_type == 2:  # フレームチャンク: 28バイトヘッダ＋CRC＋圧縮本体
            tail = r.bytes(28)
            r.u32()
            compressed = struct.unpack_from("<I", tail, 20)[0]
            r.bytes(compressed)
            continue
        length = r.u32()
        r.u32()  # CRC32（照合はしない。末尾バイト検査で形式ずれを検出する）
        payload = r.bytes(length)
        if record_type == 1:
            current = _full_metadata(payload, minor)
            timeline.append(current)
        elif record_type == 5:
            if current is None:
                raise ValueError("metadata delta without baseline")
            current = _delta_metadata(payload, minor, current)
            timeline.append(current)
        elif record_type == 4:
            break
        # 3=最終索引 / 7=評価モデル / 未知種別は長さ分読み飛ばし済み
    for meta in timeline:
        meta["structure"] = f"{major}.{minor}"
    return timeline


def latest_metadata(path):
    """選手が入っている最後のリビジョン（試合終了時点の名簿が正）。"""
    timeline = read_metadata_timeline(path)
    filled = [m for m in timeline if m["players"]]
    return filled[-1] if filled else (timeline[-1] if timeline else None)


def usable_season_stats(player):
    """検算済みのシーズンスタッツだけを返す（2026-12-11 Q-030）。

    検算の正本は fmlens-season-stats-check-2026-12-11.md。要点:
    - 時点は**その試合の試合前**（キックオフ前の今季累計。当該試合は含まない）。
      league=WEリーグのみ、cup=クラシエカップのみ、clubTotal=その合計
      （friendly は含まない）、friendly=今季の親善試合。
    - unknown / internationalTotal は絶対値を使わない（基底が昨季CSVとも
      通算とも一致せず、増分は clubTotal / international の複製）。ここでは返さない。
    - appearances は出場試合数ではなく**評価が付いた試合数**（短時間出場は
      数えない）ので ratedAppearances と改名して返す。出場数は starts+subs。
    - goalsPreventedTimes100 の16bit巻き戻り（負値が65536+値）をほどく。
    - openPlayCrossesCompleted は全レコード None なので落とす。
    - 異常レコード（PA>200、Mayu Otake ら10人）は全枠空なので None を返す。
      0 と混同しないこと。
    生の profile.seasonStats は従来どおり無加工で残る。
    """
    profile = player.get("profile") or {}
    if (profile.get("potentialAbility") or 0) > 200:
        return None
    raw = profile.get("seasonStats") or {}
    out = {}
    for slot in ("league", "cup", "clubTotal", "friendly"):
        v = raw.get(slot)
        if not v:
            out[slot] = None
            continue
        cleaned = {k: x for k, x in v.items() if k not in ("detailed", "appearances")}
        cleaned["ratedAppearances"] = v.get("appearances")
        detailed = dict(v.get("detailed") or {})
        detailed.pop("openPlayCrossesCompleted", None)
        gp = detailed.get("goalsPreventedTimes100")
        if gp is not None and gp > 32767:
            detailed["goalsPreventedTimes100"] = gp - 65536
        cleaned["detailed"] = detailed
        out[slot] = cleaned
    return out


if __name__ == "__main__":
    out = {}
    for arg in sys.argv[1:]:
        out[pathlib.Path(arg).name] = latest_metadata(arg)
    json.dump(out, sys.stdout, ensure_ascii=False, indent=1)
    print()

#!/usr/bin/env python3
"""Q-059: .fmlens フレーム内の戦術バイト列の読み取り試行（布陣・枠のみ）。

現行高速パーサ build_cross_ledger.py が skip_tactics() で読み飛ばす
フレーム末尾の戦術ブロック（マーカー3＝長さ付きバイト列）を読む。
形式の事実（フィールド順・差分マスク・定義キャッシュ・ポジションマスクの
ビット割り当て）は FMMatchLens 公式リポジトリ（github.com/osnsyc/FMMatchLens、
MIT License、Copyright (c) 2026 osnsyc）の frontend アーカイブパーサと
布陣デコーダのテキストを読んで確認し、Python で書き直した（Q-020 と同じ
扱い。上流コードの実行・同梱はしていない）。手元の9試合は structure 2.12、
戦術ブロックは minor>=10 で入る。

範囲の線引き（Q-049 の宿題＝「平均位置の推定でなく布陣の正解が取れるか」）:
構造としてはチーム指示ビット列・個人指示・相手指示（OI）表・メンタリティ
等も入っているが、本スクリプトは長さを読み進めるだけで中身を解釈・出力
しない。出すのは保持時／非保持時の11枠のポジションマスク、枠と選手の
対応（tacticSlot）、設定名、取得状態、変化の時刻だけ。

読み方（要点）:
  - マーカー 0=前フレームと同じ、1=なし、2=旧JSON文字列、3=バイナリ差分。
  - 差分はチャンク（フレームブロック）内でのみ有効で、ブロック先頭は
    フル（チームマスク63）。定義キャッシュ（位置・設定の辞書）も
    ブロックごとに作り直す。
  - 位置マスク下位17bit: 1=GK 4=DR 8=DL 16=DC 32=WBR 64=WBL 128=DM
    256=MR 512=ML 1024=MC 2048=AMR 4096=AML 8192=AMC 16384=ST
    32768=STR 65536=STL。中央系は 0x100000=左寄り / 0x200000=右寄り。
  - 非保持時の枠対応は phaseSlotMapping（保持時スロット→非保持時スロット、
    255=そのまま）。

使い方: python3 tactic-bytes-2026-12-11.py   # 9試合全部 → 同名 .json
所要はフレーム全解析が律速で数分。既存集計の数字には触らない。
"""
import json
import pathlib
import struct
import sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "data/2029-30/cross-ledger"))
sys.path.insert(0, str(BASE))
import build_cross_ledger as B
from fmlens_metadata import latest_metadata

DIRECT = {1: "GK", 4: "DR", 8: "DL", 32: "WBR", 64: "WBL", 256: "MR",
          512: "ML", 2048: "AMR", 4096: "AML", 32768: "STR", 65536: "STL"}
CENTRE = {16: "DC", 128: "DM", 1024: "MC", 8192: "AMC", 16384: "ST"}


def decode_position(mask):
    base = mask & 0x1FFFF
    if base in DIRECT:
        return DIRECT[base]
    if base in CENTRE:
        side = "L" if mask & 0x100000 else "R" if mask & 0x200000 else ""
        return CENTRE[base] + side
    return f"Unknown(0x{mask:x})"


def _array(r, read):
    n = r.varuint()
    return None if n == 0 else [read() for _ in range(n - 1)]


def _bytes(r):
    n = r.varuint()
    return None if n == 0 else r.bytes(n - 1)


def _slot(r):
    n = r.varuint()
    return None if n == 0 else n - 129


def _key(r):
    n = r.varuint()
    return None if n == 0 else n - 1


def _u64(r):
    v = struct.unpack_from("<Q", r.b, r.o)[0]
    r.o += 8
    return v


class TacticalReader:
    """1チャンク分の状態（定義キャッシュ＋前スナップショット）。"""

    def __init__(self):
        self.positions = []
        self.configurations = []
        self.previous = None
        self.keyframe = True

    def read(self, source):
        marker = source.byte()
        if marker == 0:
            if self.keyframe:
                raise ValueError("keyframe with tactics marker 0")
            return self.previous, marker
        if marker == 1:
            self.previous = None
            self.keyframe = False
            return None, marker
        if marker == 2:  # 旧2.10のJSON形式。手元の9試合では未出現のはず
            raise ValueError("marker 2 (JSON tactics) not handled: " + source.string()[:80])
        if marker != 3:
            raise ValueError(f"tactics marker {marker}")
        r = B.R(source.bytes(source.varuint()))
        prior = None if self.keyframe else self.previous
        snap = {
            "observedTick": (prior["observedTick"] if prior else 0) + r.varint(),
            "capturedUnixMilliseconds":
                (prior["capturedUnixMilliseconds"] if prior else 0) + r.varint(),
            "revision": r.varuint(),
        }
        snap["home"] = self._team(r, prior and prior["home"])
        snap["away"] = self._team(r, prior and prior["away"])
        if not r.atEnd:
            raise ValueError(f"tactics trailing bytes {len(r.b) - r.o}")
        self.previous = snap
        self.keyframe = False
        return snap, marker

    def _definition(self, r, values, read):
        token = r.varuint()
        if token == 0:
            return None
        if token == 1:
            return read()
        idx = (token - 2) // 2
        if token % 2 == 0:
            return values[idx]
        if idx != len(values):
            raise ValueError("definition cache out of order")
        value = read()
        values.append(value)
        return value

    def _config(self, r):
        def read():
            _bytes(r)                    # チーム指示ビット列（解釈しない）
            r.varuint()                  # styleKey
            name = _bytes(r)
            r.byte()                     # additionalState
            r.byte()                     # mentality（出力しない）
            mapping = _bytes(r)
            return {
                "name": name.decode("utf-8", "replace") if name else None,
                "phaseSlotMapping": list(mapping) if mapping else None,
                "inPossession": _array(r, lambda: self._position(r)),
                "outOfPossession": _array(r, lambda: self._position(r)),
                # 個人上書きは構造だけ読み進め、件数だけ残す
                "inPossessionOverrides": len(self._overrides(r) or []),
                "outOfPossessionOverrides": len(self._overrides(r) or []),
            }
        return self._definition(r, self.configurations, read)

    def _position(self, r):
        def read():
            mask = r.varuint()
            r.byte()                     # auxiliary
            flags = r.byte()
            _u64(r)                      # roleDuty（解釈しない）
            _array(r, lambda: (_u64(r), _u64(r), r.varuint(), r.varint()))
            _array(r, lambda: (r.varint(), _u64(r)))
            return {"positionMask": mask, "flags": flags}
        value = self._definition(r, self.positions, read)
        if value is None:
            raise ValueError("null position")
        return value

    def _overrides(self, r):
        return _array(r, lambda: (r.varuint(),
                                  _array(r, lambda: self._position(r))))

    def _team(self, r, prior):
        mask = r.byte()
        if mask > 63 or (not prior and mask != 63):
            raise ValueError(f"team mask {mask}")
        out = {}
        out["status"] = (["complete", "partial", "unavailable"][r.byte()]
                         if mask & 1 else prior["status"])
        out["processing"] = self._config(r) if mask & 2 else prior["processing"]
        out["command"] = self._config(r) if mask & 4 else prior["command"]
        if mask & 8:
            _bytes(r)                    # 個人OI表（解釈しない）
        if mask & 16:
            _array(r, lambda: (r.varuint(), r.varuint()))  # 位置OI表（同上）
        out["players"] = (self._players(r, prior and prior["players"])
                          if mask & 32 else prior["players"])
        return out

    def _players(self, r, prior):
        reset = r.byte() == 1
        length = r.varuint() if reset else len(prior)
        out = []
        for i in range(length):
            old = None if reset else prior[i]
            slot = r.varuint() if reset else old["slot"]
            pid = r.varint() if reset else old["playerId"]
            mask = r.byte()
            out.append({
                "slot": slot, "playerId": pid,
                "rosterSlot": _slot(r) if mask & 1 else old["rosterSlot"],
                "tacticSlot": _slot(r) if mask & 2 else old["tacticSlot"],
                "oppositionPositionKey":
                    _key(r) if mask & 4 else old["oppositionPositionKey"],
            })
        return out


def summarise(snap, names):
    if snap is None:
        return None
    out = {"revision": snap["revision"], "observedTick": snap["observedTick"]}
    for side in ("home", "away"):
        team = snap[side]
        entry = {"status": team["status"]}
        for cfg_name in ("processing", "command"):
            cfg = team[cfg_name]
            if cfg is None:
                entry[cfg_name] = None
                continue
            phases = {}
            for phase in ("inPossession", "outOfPossession"):
                masks = [p["positionMask"] for p in cfg[phase] or []]
                phases[phase] = [decode_position(m) for m in masks]
                phases[phase + "Masks"] = masks
            entry[cfg_name] = {"name": cfg["name"],
                               "phaseSlotMapping": cfg["phaseSlotMapping"],
                               **phases}
        entry["players"] = [
            {"slot": p["slot"], "playerId": p["playerId"],
             "name": names.get(p["playerId"]),
             "tacticSlot": p["tacticSlot"], "rosterSlot": p["rosterSlot"]}
            for p in team["players"]]
        out[side] = entry
    return out


def shape_key(summary):
    """布陣・枠対応に関わる部分だけ（変化検出用）。"""
    if summary is None:
        return None
    parts = []
    for side in ("home", "away"):
        e = summary[side]
        for cfg in ("processing", "command"):
            c = e[cfg]
            parts.append(None if c is None else
                         (tuple(c["inPossessionMasks"]),
                          tuple(c["outOfPossessionMasks"]),
                          tuple(c["phaseSlotMapping"] or ()), c["name"]))
        parts.append(tuple((p["playerId"], p["tacticSlot"]) for p in e["players"]))
        parts.append(e["status"])
    return tuple(parts)


def extract(path):
    meta = latest_metadata(path)
    names = {p["playerId"]: p["displayName"] for p in meta["players"]}
    state = {"reader": TacticalReader(), "frame": 0, "snapshots": [],
             "markers": {}}
    orig_frames = B.read_frames

    def read_frames(payload, fc, frames, events):
        state["reader"] = TacticalReader()   # チャンクごとに作り直し
        orig_frames(payload, fc, frames, events)

    def tactics(r):
        snap, marker = state["reader"].read(r)
        state["markers"][marker] = state["markers"].get(marker, 0) + 1
        if marker == 3:
            state["snapshots"].append((state["frame"], snap))
        state["frame"] += 1

    B.read_frames, B.skip_tactics = read_frames, tactics
    try:
        frames, _ = B.parse(path)
    finally:
        B.read_frames = orig_frames
    changes, last = [], object()
    for idx, snap in state["snapshots"]:
        s = summarise(snap, names)
        k = shape_key(s)
        if k != last:
            fr = frames[idx]
            s.update(frame=idx, tick=fr["tick"], displayTick=fr["displayTick"],
                     period=fr["period"])
            changes.append(s)
            last = k
    return {
        "file": path.name, "structure": meta.get("structure"),
        "home": meta["home"]["name"], "away": meta["away"]["name"],
        "frames": len(frames), "markers": state["markers"],
        "tacticalSnapshots": len(state["snapshots"]),
        "shapeChanges": changes,
        "metadataAssignments": [
            {"team": p["team"], "name": p["displayName"],
             "inPossession": (p["inPossession"] or {}).get("position"),
             "outOfPossession": (p["outOfPossession"] or {}).get("position")}
            for p in meta["players"]],
    }


def main():
    paths = sorted((BASE / "data/2029-30/fmlens").glob("*.fmlens"))
    if len(sys.argv) > 1:
        paths = [p for p in paths if any(a in p.name for a in sys.argv[1:])]
    results = []
    for p in paths:
        res = extract(p)
        results.append(res)
        print(p.name, res["frames"], res["markers"],
              "snapshots", res["tacticalSnapshots"],
              "changes", len(res["shapeChanges"]), flush=True)
    out = BASE / "tactic-bytes-2026-12-11.json"
    if len(sys.argv) == 1:
        out.write_text(json.dumps(results, ensure_ascii=False, indent=1),
                       encoding="utf-8")
        print("wrote", out)
    else:
        print(json.dumps(results, ensure_ascii=False, indent=1)[:6000])


if __name__ == "__main__":
    main()

// fmlens再生データ書き出し
// FMMatchLens (MIT, https://github.com/osnsyc/FMMatchLens) の archiveParser を vendor/ に同梱して利用。
// 使い方:
//   cd tools/fmlens/vendor && npx -y tsx ../replay-export.mjs <file.fmlens> [out.json]
//   out.json を省略すると stdout へ出力する。
//
// 出力形式 (version 1):
//   meta    : 試合情報。halfL/halfW はピッチ半分の長さ/幅 (m)。
//             dirP1 は前半の攻撃方向係数: ay = y * dirP1 が大きいほど
//             「画面右へ攻めるチーム」(ノジマ、無ければホーム) の相手ゴールに近い。
//             後半は dirP1 の符号を反転する。画面座標への変換は
//             dir = (period===1 ? dirP1 : -dirP1) として
//             画面横 = y*dir (右が相手ゴール), 画面縦 = -x*dir (上がfocusチームの左)。
//   players : 出場した選手のみ。shirt は実背番号 (fmlensメタデータ)。
//             実背番号が無い選手は shirt=null で、number にポジション番号
//             (チーム内の出場順) を入れる。numberSource で区別する。
//   frames  : フレームごとの配列群 (同じ添字が同じフレーム)。
//             dt=displayTick (4tick=1秒の試合時計。前半アディショナルは除去済み),
//             per=period, score=[home,away], poss=0:home/1:away/-1:不明,
//             holder=ボール保持者の players 添字 (-1:なし),
//             ball=[x,y,z] (cm, 元座標系), idx=出場中選手の players 添字配列,
//             pos=idx と同じ順の [x,y] (cm, 元座標系)
//             ang=idx と同じ順の身体の向き (度, 2026-12-13追加)。
//             約束事は実測検証済み (fmlens-facing-angle-investigation-2026-12-10):
//             0度=ファイル座標の +y (ピッチ縦方向)、時計回り、
//             方向ベクトルは (sin, cos) (x=幅, y=長さ)。不明は -1。
//   events  : スコアが変わったフレーム (ゴール) の一覧。
import fs from 'fs'
import path from 'path'
import { parseArchiveFile } from './vendor/src/api/archiveParser.ts'

const isNojima = name => name.includes('ノジマ') || name.includes('Nojima')

export async function buildReplayData(file) {
  const buf = fs.readFileSync(file)
  const p = await parseArchiveFile(
    buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength),
    path.basename(file),
  )
  const meta = p.metadata
  const focusSide = isNojima(meta.home.name) ? 'home' : isNojima(meta.away.name) ? 'away' : 'home'
  const halfL = meta.halfPitchLength
  const halfW = meta.halfPitchWidth

  // 前半の攻撃方向: focusチームのGK (自ゴールに最も近い選手) がいる側が自陣。
  const p1 = p.frames.filter(f => f.period === 1)
  const sample = p1.slice(0, Math.min(500, p1.length))
  const avgY = {}
  for (const f of sample) for (const pl of f.players) {
    if (!pl.isOnPitch) continue
    const a = avgY[pl.playerId] ||= { sum: 0, n: 0, team: pl.team }
    a.sum += pl.y; a.n++
  }
  const gkOf = side => Object.entries(avgY)
    .filter(([, a]) => a.team === side)
    .sort((a, b) => Math.abs(b[1].sum / b[1].n) - Math.abs(a[1].sum / a[1].n))[0]
  const focusGk = gkOf(focusSide)
  const oppGk = gkOf(focusSide === 'home' ? 'away' : 'home')
  const gkY = focusGk[1].sum / focusGk[1].n
  const dirP1 = gkY < 0 ? 1 : -1 // ay = y*dirP1 が大きいほど相手ゴールに近い
  const gkIds = new Set([Number(focusGk[0]), Number(oppGk[0])])

  // 出場した選手だけを残す。番号: 実背番号があればそれ、無ければポジション番号。
  const appeared = new Set()
  for (const f of p.frames) for (const pl of f.players) if (pl.isOnPitch) appeared.add(pl.playerId)
  const posCounter = { home: 0, away: 0 }
  const players = []
  const indexOf = {}
  for (const pl of [...meta.players].sort((a, b) => a.slot - b.slot)) {
    if (!appeared.has(pl.playerId)) continue
    posCounter[pl.team]++
    const shirt = pl.shirtNumber ?? pl.squadNumber ?? null
    indexOf[pl.playerId] = players.length
    players.push({
      id: pl.playerId,
      team: pl.team,
      slot: pl.slot,
      name: pl.displayName,
      position: pl.position ?? null,
      shirt,
      number: shirt ?? posCounter[pl.team],
      numberSource: shirt != null ? 'shirt' : 'position',
      isGK: gkIds.has(pl.playerId),
    })
  }

  const frames = { dt: [], per: [], score: [], poss: [], holder: [], ball: [], idx: [], pos: [], ang: [] }
  const events = []
  let prevScore = null
  for (const f of p.frames) {
    if (f.period >= 3 && prevScore && f.home.goals === prevScore[0] && f.away.goals === prevScore[1]) {
      // 試合終了後の静止フレームは再生に含めない (period 3 は終了後)
      if (frames.dt.length && frames.per.at(-1) >= 3) continue
    }
    const fi = frames.dt.length
    frames.dt.push(f.displayTick)
    frames.per.push(f.period)
    frames.score.push([f.home.goals, f.away.goals])
    frames.poss.push(f.possessionTeam === 'home' ? 0 : f.possessionTeam === 'away' ? 1 : -1)
    frames.holder.push(f.ballHolderPlayerId != null && indexOf[f.ballHolderPlayerId] != null ? indexOf[f.ballHolderPlayerId] : -1)
    frames.ball.push([f.ballXCentimeters, f.ballYCentimeters, f.ballZCentimeters])
    const idx = [], pos = [], ang = []
    for (const pl of f.players) {
      if (!pl.isOnPitch || indexOf[pl.playerId] == null) continue
      idx.push(indexOf[pl.playerId])
      pos.push([Math.round(pl.x * 100), Math.round(pl.y * 100)])
      ang.push(Number.isFinite(pl.angleDegrees) ? Math.round(pl.angleDegrees) : -1)
    }
    frames.idx.push(idx)
    frames.pos.push(pos)
    frames.ang.push(ang)
    if (prevScore && (f.home.goals !== prevScore[0] || f.away.goals !== prevScore[1])) {
      events.push({ frame: fi, dt: f.displayTick, period: f.period, home: f.home.goals, away: f.away.goals })
    }
    prevScore = [f.home.goals, f.away.goals]
  }

  return {
    version: 1,
    meta: {
      file: path.basename(file),
      date: meta.matchDate ?? p.archive.matchDate ?? null,
      competition: meta.competition?.name ?? null,
      home: meta.home.name,
      away: meta.away.name,
      homeGoals: p.archive.homeGoals,
      awayGoals: p.archive.awayGoals,
      halfL: +halfL.toFixed(3),
      halfW: +halfW.toFixed(3),
      focusSide,
      dirP1,
      frameCount: frames.dt.length,
      ticksPerSecond: 4,
    },
    players,
    frames,
    events,
  }
}

if (process.argv[1] && import.meta.url === new URL(`file://${process.argv[1]}`).href) {
  const [file, out] = process.argv.slice(2)
  if (!file) { console.error('usage: replay-export.mjs <file.fmlens> [out.json]'); process.exit(1) }
  const data = await buildReplayData(file)
  const json = JSON.stringify(data)
  if (out) { fs.writeFileSync(out, json); console.error(`wrote ${out} (${json.length} bytes, ${data.meta.frameCount} frames)`) }
  else console.log(json)
}

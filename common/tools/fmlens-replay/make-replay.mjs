// fmlens -> 単体で再生できるHTMLを生成する
// 使い方:
//   cd tools/fmlens/vendor && npx -y tsx ../make-replay.mjs <file.fmlens> [out.html] [--json out.json]
// out.html を省略すると <file名>-replay.html をカレントに作る。
// データは gzip + base64 でHTMLに埋め込む (ブラウザの DecompressionStream で展開)。
// --json を付けると mp4生成用の再生データJSONも書き出す。
import fs from 'fs'
import path from 'path'
import zlib from 'zlib'
import { fileURLToPath } from 'url'
import { buildReplayData } from './replay-export.mjs'

const args = process.argv.slice(2)
const jsonIdx = args.indexOf('--json')
const jsonOut = jsonIdx >= 0 ? args[jsonIdx + 1] : null
const positional = jsonIdx >= 0 ? args.filter((a, i) => i !== jsonIdx && i !== jsonIdx + 1) : args
const [file, outArg] = positional
if (!file) {
  console.error('usage: make-replay.mjs <file.fmlens> [out.html] [--json out.json]')
  process.exit(1)
}
const here = path.dirname(fileURLToPath(import.meta.url))
const template = fs.readFileSync(path.join(here, 'replay-player.html'), 'utf8')
const data = await buildReplayData(file)
const json = JSON.stringify(data)
if (jsonOut) fs.writeFileSync(jsonOut, json)
const b64 = zlib.gzipSync(json, { level: 9 }).toString('base64')
const title = `${data.meta.home} vs ${data.meta.away}｜fmlens再生`
const html = template.replace('__TITLE__', title).replace('__DATA_B64__', b64)
const out = outArg || path.basename(file).replace(/\.fmlens$/i, '') + '-replay.html'
fs.writeFileSync(out, html)
console.error(`wrote ${out} (${html.length} bytes, ${data.meta.frameCount} frames${jsonOut ? `, json: ${jsonOut}` : ''})`)

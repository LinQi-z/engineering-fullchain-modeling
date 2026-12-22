/**
 * Transport self-test for the ShopFloor mailbox and path policy.
 *
 * Runs entirely inside the workspace, against the real host modules, with an
 * in-process responder standing in for the Fusion Add-in. It proves the parts
 * that do not need Fusion: request/response exchange, timeout, path rejection,
 * and the file actually landing on disk.
 *
 * Run: node tools/传输自测.mjs
 */

import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { mkdir, readFile, readdir, rename, rm, stat, writeFile } from 'node:fs/promises'

const here = path.dirname(fileURLToPath(import.meta.url))
const bundle = path.join(here, '..', 'shopfloor-bridge')
const root = path.join(here, '..', 'work', '传输自测')

const mailbox = await import(pathToFileURL(path.join(bundle, 'host', 'mailbox.js')).href)
const fusion = await import(pathToFileURL(path.join(bundle, 'host', 'fusion.js')).href)

let passed = 0
let failed = 0

function check(name, condition, detail) {
  if (condition) {
    passed += 1
    console.log(`PASS  ${name}`)
  } else {
    failed += 1
    console.log(`FAIL  ${name}${detail ? ` — ${detail}` : ''}`)
  }
}

async function writeJson(file, value) {
  const tmp = `${file}.tmp`
  await writeFile(tmp, JSON.stringify(value), 'utf8')
  await rename(tmp, file)
}

/** A tiny stand-in for ShopFloor.py: heartbeat + canned answers. */
function startResponder(shopfloorRoot) {
  const requestsDir = path.join(shopfloorRoot, 'fusion', 'requests')
  const responsesDir = path.join(shopfloorRoot, 'fusion', 'responses')
  const seen = new Set()
  const timer = setInterval(async () => {
    try {
      await mkdir(requestsDir, { recursive: true })
      await mkdir(responsesDir, { recursive: true })
      await writeJson(path.join(shopfloorRoot, 'fusion', 'heartbeat.json'), {
        at: Date.now(),
        doc: 'responder',
        units: 'mm',
        version: 'test',
      })
      for (const name of await readdir(requestsDir)) {
        if (!name.endsWith('.json') || seen.has(name)) continue
        seen.add(name)
        const request = JSON.parse(await readFile(path.join(requestsDir, name), 'utf8'))
        let payload
        if (request.op === 'status') {
          payload = { v: 1, id: request.id, ok: true, data: { doc: 'responder-doc', units: 'mm' } }
        } else if (request.op === 'export') {
          await mkdir(path.dirname(request.args.path), { recursive: true })
          await writeFile(request.args.path, 'exported\n', 'utf8')
          payload = { v: 1, id: request.id, ok: true, data: { path: request.args.path, bytes: 9 } }
        } else if (request.op === 'fail') {
          payload = { v: 1, id: request.id, ok: false, error: { code: 'E_NO_DOC', message: 'no document' } }
        } else {
          // Unknown ops stay unanswered on purpose: that is how the timeout
          // case below gets a request nobody responds to.
          continue
        }
        await writeJson(path.join(responsesDir, `${request.id}.json`), payload)
      }
    } catch {
      /* keep polling */
    }
  }, 80)
  return () => clearInterval(timer)
}

await rm(root, { recursive: true, force: true })
await mkdir(root, { recursive: true })

// --- 1. offline: no heartbeat yet
const before = await mailbox.readHeartbeat(root, 'fusion')
check('no heartbeat reads as absent', before === null)

// --- 2. heartbeat appears
const stop = startResponder(root)
await new Promise((resolve) => setTimeout(resolve, 250))
const beat = await mailbox.readHeartbeat(root, 'fusion')
check('heartbeat appears and is fresh', Boolean(beat && beat.stale === false), beat ? `stale=${beat.stale}` : 'null')

// --- 3. request/response round trip
const status = await mailbox.request(root, 'fusion', 'status', {}, 5000)
check('status round trip', status.ok === true && status.data.doc === 'responder-doc', JSON.stringify(status))

// --- 4. bridge-reported failure keeps its code
const failedCall = await mailbox.request(root, 'fusion', 'fail', {}, 5000)
check(
  'bridge error code survives',
  failedCall.ok === false && failedCall.error.code === 'E_NO_DOC',
  JSON.stringify(failedCall),
)

// --- 5. timeout when nobody answers
const startedAt = Date.now()
const timeout = await mailbox.request(root, 'fusion', 'nobody-home', {}, 400)
const elapsed = Date.now() - startedAt
check(
  'unanswered request times out',
  timeout.ok === false && timeout.error.code === 'E_TIMEOUT' && elapsed >= 350,
  `${JSON.stringify(timeout)} after ${elapsed}ms`,
)

// --- 6. export writes a real file
const exported = path.join(root, 'out', 'cube.step')
const exportResult = await mailbox.request(root, 'fusion', 'export', { format: 'step', path: exported }, 5000)
let exportBytes = 0
try {
  exportBytes = (await stat(exported)).size
} catch {
  exportBytes = 0
}
check(
  'export lands on disk',
  exportResult.ok === true && exportBytes === 9,
  `${JSON.stringify(exportResult)} bytes=${exportBytes}`,
)

// --- 7. path policy
const policy = fusion.resolveUserPath('..\\..\\Windows\\win.ini', { workspaceRoot: root, allowedRoots: [] })
check('relative escape is rejected', policy.ok === false && policy.error.code === 'E_PATH_ESCAPE', JSON.stringify(policy))
const allowed = fusion.resolveUserPath(path.join(root, 'out', 'ok.step'), { workspaceRoot: root, allowedRoots: [] })
check('inside path is accepted', allowed.ok === true)
const allowedRoot = fusion.resolveUserPath('D:\\项目\\a.step', { workspaceRoot: root, allowedRoots: ['D:\\项目'] })
check('allowedRoots admits an outside path', allowedRoot.ok === true, JSON.stringify(allowedRoot))

stop()
await rm(root, { recursive: true, force: true })

console.log(`\n${passed} passed, ${failed} failed`)
process.exit(failed === 0 ? 0 : 1)

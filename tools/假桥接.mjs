/**
 * Fake bridge: answers the ShopFloor mailbox like the Fusion Add-in would,
 * without needing Fusion. It verifies the Host side end to end — heartbeat
 * freshness, request/response exchange, JSON shape, export file writing — and
 * leaves only the adsk.* calls inside ShopFloor.py unverified.
 *
 * Run: node tools/假桥接.mjs [mailboxDir]
 * Stop: Ctrl+C (or kill the job).
 */

import path from 'node:path'
import { mkdir, readFile, readdir, writeFile, rename, rm } from 'node:fs/promises'

const DEFAULT_MAILBOX = path.join(
  process.env.LOCALAPPDATA || '',
  '..',
  '..',
  'AppData',
  'Roaming',
  '',
)

const mailbox =
  process.argv[2] ||
  process.env.SHOPFLOOR_MAILBOX ||
  'C:\\Users\\ADMIN_11929\\.dsh\\profiles\\desktop\\work\\shopfloor\\fusion'

const requestsDir = path.join(mailbox, 'requests')
const responsesDir = path.join(mailbox, 'responses')

async function writeJsonAtomic(file, value) {
  const tmp = `${file}.tmp`
  await writeFile(tmp, JSON.stringify(value), 'utf8')
  await rename(tmp, file)
}

async function heartbeat() {
  await writeJsonAtomic(path.join(mailbox, 'heartbeat.json'), {
    at: Date.now(),
    pid: process.pid,
    doc: 'fake-cube (假桥接)',
    units: 'mm',
    version: 'fake-bridge',
    python: process.versions.node,
    addin: 'FakeBridge',
  })
}

const OPS = {
  status: () => ({
    doc: 'fake-cube (假桥接)',
    path: null,
    units: 'mm',
    designType: 'direct',
    version: 'fake-bridge',
    apiVersion: '1',
    python: `node ${process.versions.node}`,
  }),
  listDocuments: () => ({
    documents: [{ name: 'fake-cube (假桥接)', path: null, isModified: false }],
  }),
  measure: (args) => {
    if (args?.target === 'volume') return { value: 8, unit: 'cm^3' }
    if (args?.target === 'mass') return { value: 0.0216, unit: 'kg' }
    return { value: 20, size: [20, 20, 20], unit: 'mm' }
  },
  parameters: (args) => ({
    action: args?.action || 'list',
    parameters: [{ name: 'width', expression: '20 mm', value: 2, unit: 'mm', comment: '' }],
  }),
  export: async (args) => {
    await mkdir(path.dirname(args.path), { recursive: true })
    await writeFile(args.path, 'fake export payload\n', 'utf8')
    const bytes = Buffer.byteLength('fake export payload\n')
    return { path: args.path, bytes }
  },
  screenshot: async (args) => {
    await mkdir(path.dirname(args.path), { recursive: true })
    // 1x1 transparent PNG
    const png = Buffer.from(
      'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==',
      'base64',
    )
    await writeFile(args.path, png)
    return { path: args.path, bytes: png.length, width: args.width }
  },
}

const seen = new Set()

async function tick() {
  await heartbeat()

  let names = []
  try {
    names = await readdir(requestsDir)
  } catch {
    return
  }

  for (const name of names.sort()) {
    if (!name.endsWith('.json') || seen.has(name)) continue
    seen.add(name)
    const file = path.join(requestsDir, name)
    let request
    try {
      request = JSON.parse(await readFile(file, 'utf8'))
    } catch {
      continue
    }
    const op = OPS[request.op]
    let payload
    if (!op) {
      payload = { v: 1, id: request.id, ok: false, error: { code: 'E_UNSUPPORTED', message: `unknown op ${request.op}` } }
    } else {
      try {
        payload = { v: 1, id: request.id, ok: true, data: await op(request.args || {}) }
      } catch (error) {
        payload = { v: 1, id: request.id, ok: false, error: { code: 'E_INTERNAL', message: String(error?.message || error) } }
      }
    }
    await writeJsonAtomic(path.join(responsesDir, `${request.id}.json`), payload)
    await rm(file, { force: true })
    console.log(`answered ${request.op} (${request.id})`)
  }
}

await mkdir(requestsDir, { recursive: true })
await mkdir(responsesDir, { recursive: true })
console.log(`fake bridge on ${mailbox}`)

const timer = setInterval(() => {
  tick().catch((error) => console.error('tick failed:', error))
}, 500)

process.on('SIGINT', () => {
  clearInterval(timer)
  process.exit(0)
})

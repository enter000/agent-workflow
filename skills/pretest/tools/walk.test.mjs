import assert from 'node:assert/strict'
import { execFile } from 'node:child_process'
import { existsSync, mkdtempSync, writeFileSync } from 'node:fs'
import { createServer } from 'node:http'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { after, before, test } from 'node:test'
import { promisify } from 'node:util'

const run = promisify(execFile)
const PAGES = {
  '/good': '<h1>Good</h1>',
  '/uneven': '<div style="height:3000px">long</div>',
  '/text': `<p style="margin:0;white-space:nowrap">${'word '.repeat(200)}</p>`,
  '/bad': '<div class="card" style="width:900px">wide</div><img src="/missing.png"><script>console.error("boom"); fetch("https://example.com/send", { method: "POST" }).catch(() => {})</script>',
  '/state': '<button id="open" onclick="document.body.append(Object.assign(document.createElement(\'p\'), { style: \'width:2000px;height:20px\', className: \'panel\' }))">open</button>',
}
const page = (body, colour) => `<!doctype html><meta name="viewport" content="width=device-width"><link rel="icon" href="data:,"><body style="margin:0;background:${colour}">${body}`
const FOR_BOTS = '<p>only links</p>'
const FOR_CHROME = '<p>short</p>'
const servers = []
const out = mkdtempSync(join(tmpdir(), 'walk-'))

async function serve(colour) {
  const server = createServer((request, response) => {
    const agent = request.headers['user-agent']
    const body = agent.includes('Headless') ? FOR_BOTS : request.url === '/uneven' && agent.includes('Chrome') ? FOR_CHROME : PAGES[request.url]
    response.writeHead(body ? 200 : 404, { 'content-type': 'text/html' }).end(body ? page(body, colour) : '')
  })
  await new Promise((done) => server.listen(0, done))
  servers.push(server)
  return `http://localhost:${server.address().port}`
}

let now, old
before(async () => { [now, old] = await Promise.all([serve('white'), serve('beige')]) })
after(() => servers.forEach((server) => server.close()))

const walk = async (...args) => (await run('node', [new URL('walk.mjs', import.meta.url).pathname, '--out', out, ...args])).stdout

test('a page without problems is ok in both engines, a bad one lists them', async () => {
  const report = await walk('--widths', '375', `${now}/good`, `${now}/bad`)
  for (const engine of ['chromium', 'webkit']) {
    assert.match(report, new RegExp(`ok \\| good-${engine}-375`))
    assert.match(report, new RegExp(`LOOK \\| bad-${engine}-375`))
    assert.ok(existsSync(join(out, `bad-${engine}-375.png`)))
  }
  for (const problem of [/console: boom/, /404: .*missing\.png/, /broken picture: .*missing\.png/, /wider than the window: 900 px, div\.card/, /not sent: POST https:\/\/example\.com\/send/]) assert.match(report, problem)
})

test('a state is reached by its steps, a missing element stops only that state', async () => {
  const plan = join(out, 'plan.json')
  writeFileSync(plan, JSON.stringify([
    { name: 'open', url: `${now}/state`, steps: [{ click: '#open' }] },
    { name: 'closed', url: `${now}/state` },
    { name: 'typo', url: `${now}/state`, steps: [{ tap: '#open' }] },
  ]))
  const report = await walk('--widths', '1440', '--browsers', 'chromium', '--plan', plan)
  assert.match(report, /LOOK \| open-chromium-1440.*\n {2}- wider than the window: 2000 px, p\.panel/)
  assert.match(report, /ok \| closed-chromium-1440/)
  assert.match(report, /LOOK \| typo-chromium-1440.*\n {2}- stopped: unknown step "tap"/)
})

test('the comparison names a page that changed and passes one that did not', async () => {
  assert.match(await walk('--widths', '375', '--browsers', 'chromium', '--before', old, `${now}/good`), /differs from before: \d+ pixels between y 0 and 811/)
  assert.match(await walk('--widths', '375', '--browsers', 'chromium', '--before', now, `${now}/good`), /^ok/)
})

test('the page for people is walked, a long line without a wide block and an engine that shows much less are named', async () => {
  const report = await walk('--widths', '375', `${now}/good`, `${now}/text`, `${now}/uneven`)
  assert.match(report, /ok \| good-chromium-375/)
  assert.match(report, /LOOK \| text-chromium-375.*\n {2}- wider than the window: \d+ px/)
  assert.match(report, /LOOK \| uneven-chromium-375.*\n {2}- much shorter than in webkit: 812 px against 3000/)
  assert.match(report, /ok \| uneven-webkit-375/)
})

test('an engine that does not start is reported as not checked', async () => {
  const { stdout, code } = await run('node', [new URL('walk.mjs', import.meta.url).pathname, '--out', out, '--widths', '375', '--browsers', 'chromium,netscape', `${now}/good`]).catch((error) => error)
  assert.equal(code, 1)
  assert.match(stdout, /NOT CHECKED \| netscape did not start/)
  assert.match(stdout, /ok \| good-chromium-375/)
})

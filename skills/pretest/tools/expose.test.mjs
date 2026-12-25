import assert from 'node:assert/strict'
import { createServer } from 'node:http'
import { after, before, test } from 'node:test'
import { createGate } from './expose.mjs'

const KEY = 'ab12'.repeat(9)
const listen = (server) => new Promise((done) => server.listen(0, '127.0.0.1', () => done(server.address().port)))
let site
let gate
let origin

before(async () => {
  site = createServer((request, response) => response.end(`${request.method} ${request.url} cookie=${request.headers.cookie ?? ''}`))
  await new Promise((done) => site.listen(0, 'localhost', done))
  gate = createGate({ upstreamPort: site.address().port, key: KEY, allowedHosts: ['maps.example.com'] })
  origin = `http://127.0.0.1:${await listen(gate)}`
})
after(() => { gate.close(); site.close() })

test('stays closed without the key and with a wrong one', async () => {
  for (const [path, cookie] of [['/', ''], ['/?k=nope', ''], ['/', 'gate=beef']]) {
    assert.equal((await fetch(origin + path, { headers: { cookie } })).status, 403)
  }
})

test('swaps the key in the link for a cookie and drops it from the address', async () => {
  const answer = await fetch(`${origin}/list?city=1&k=${KEY}`, { redirect: 'manual' })
  assert.equal(answer.status, 302)
  assert.equal(answer.headers.get('location'), '/list?city=1')
  assert.match(answer.headers.get('set-cookie'), new RegExp(`^gate=${KEY};.*HttpOnly; Secure`))
})

test('passes requests on without its own cookie and lets only listed hosts load', async () => {
  const answer = await fetch(`${origin}/api`, { method: 'POST', body: 'x', headers: { cookie: `a=1; gate=${KEY}; b=2` } })
  assert.equal(await answer.text(), 'POST /api cookie=a=1; b=2')
  const policy = answer.headers.get('content-security-policy')
  assert.match(policy, /https:\/\/maps\.example\.com/)
  assert.doesNotMatch(policy, /\*/)
})

import { spawn } from 'node:child_process'
import { randomBytes, timingSafeEqual } from 'node:crypto'
import { createServer, request as forward } from 'node:http'
import { pathToFileURL } from 'node:url'

const HOUR = 3600
const TUNNEL_ADDRESS = /https:\/\/[a-z0-9-]+\.trycloudflare\.com/

const policyFor = (hosts) => {
  const allowed = hosts.map((host) => `https://${host}`).join(' ')
  return [
    `default-src 'self' data: blob: ${allowed}`,
    `script-src 'self' 'unsafe-inline' 'unsafe-eval' blob: ${allowed}`,
    `style-src 'self' 'unsafe-inline' blob: ${allowed}`,
  ].join('; ')
}

export function createGate({ upstreamPort, key, allowedHosts = [] }) {
  const isKey = (value) => typeof value === 'string' && value.length === key.length && timingSafeEqual(Buffer.from(value), Buffer.from(key))
  const policy = policyFor(allowedHosts)

  return createServer((request, response) => {
    const url = new URL(request.url, 'http://gate')
    if (isKey(url.searchParams.get('k'))) {
      url.searchParams.delete('k')
      response.writeHead(302, {
        location: url.pathname + url.search,
        'set-cookie': `gate=${key}; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=${HOUR}`,
        'cache-control': 'no-store',
        'referrer-policy': 'no-referrer',
      }).end()
      return
    }
    const { cookie = '', ...headers } = request.headers
    if (!isKey(/(?:^|; )gate=([0-9a-f]+)/.exec(cookie)?.[1])) {
      response.writeHead(403, { 'x-robots-tag': 'noindex' }).end()
      return
    }
    const siteCookie = cookie.split('; ').filter((part) => !part.startsWith('gate=')).join('; ')
    const upstream = forward({
      host: 'localhost',
      port: upstreamPort,
      method: request.method,
      path: request.url,
      headers: { ...headers, ...(siteCookie && { cookie: siteCookie }), host: `localhost:${upstreamPort}` },
    }, (answer) => {
      response.writeHead(answer.statusCode, { ...answer.headers, 'x-robots-tag': 'noindex', 'content-security-policy': policy })
      answer.pipe(response)
    })
    upstream.on('error', () => response.writeHead(502).end())
    request.pipe(upstream)
  })
}

async function expose([upstreamPort, path = '/', ...allowedHosts]) {
  const key = randomBytes(18).toString('hex')
  const gate = createGate({ upstreamPort: Number(upstreamPort), key, allowedHosts })
  await new Promise((done) => gate.listen(0, '127.0.0.1', done))
  const tunnel = spawn('cloudflared', ['tunnel', '--no-autoupdate', '--url', `http://127.0.0.1:${gate.address().port}`])
  let log = ''
  let shown = false
  tunnel.stderr.on('data', (chunk) => {
    log += chunk
    const address = TUNNEL_ADDRESS.exec(log)?.[0]
    if (shown || !address || !log.includes('Registered tunnel')) return
    shown = true
    const link = new URL(path, address)
    link.searchParams.set('k', key)
    console.log(link.href)
  })
  tunnel.on('error', (error) => { console.error(`cloudflared: ${error.message}`); process.exit(1) })
  tunnel.on('exit', () => { if (!shown) console.error(log); process.exit(1) })
  for (const signal of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(signal, () => { tunnel.kill(); process.exit(0) })
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) expose(process.argv.slice(2))

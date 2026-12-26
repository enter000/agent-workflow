#!/usr/bin/env node
import { mkdirSync, existsSync, readFileSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { homedir } from 'node:os'
import { dirname, join, resolve } from 'node:path'
import { parseArgs } from 'node:util'
import { isMedia, QUIET_CHROMIUM, silence } from './silence.mjs'

const HELP = `Opens every page at every width in Chrome's and Safari's engines in one run, saves a shot of each and lists what is wrong.

node walk.mjs --out <folder> [options] <address>...
node walk.mjs --out <folder> [options] --plan <file.json>

  --widths 375,768,1440        window widths
  --browsers chromium,webkit   engines
  --before <origin>            the same pages on another address (the old build, the stand): names the shots that differ
  --reduced-motion             the pages with motion reduced
  --jobs 3                     windows open at once

The plan is a list of states: [{"name": "form", "url": "http://localhost:3000/", "steps": [{"click": "#open"}, {"fill": ["#name", "Anna"]}]}]
Steps: click, hover, scroll (a selector), fill ([selector, text]), press (a key), wait (milliseconds).

Counters are blocked, and so is every request that writes to an address outside this computer.
Playwright comes from the project's node_modules, else from ~/.workflow/playwright (a link to a playwright-core folder).`

const HEIGHTS = { phone: 812, desktop: 900 }
const PHONE_WIDTH = 767
const COUNTERS = /(^|\.)(mc\.yandex\.(ru|com)|google-analytics\.com|googletagmanager\.com|top-fwz1\.mail\.ru|vk\.com)$/
const LOCAL = /^(localhost|127\.0\.0\.1|\[::1\]|.*\.localhost)$/
const READING = new Set(['GET', 'HEAD', 'OPTIONS'])
const START_LIMIT = 20_000
const STEP_LIMIT = 10_000
const PAGE_LIMIT = 15_000
const LOAD_LIMIT = 15_000
const SETTLE_LIMIT = 5_000
const LISTED = 5
const HEIGHT_GAP = 1.25
const PNG_HEIGHT_AT = 20

const STEPS = {
  click: (page, css) => page.locator(css).first().click({ timeout: STEP_LIMIT }),
  hover: (page, css) => page.locator(css).first().hover({ timeout: STEP_LIMIT }),
  scroll: (page, css) => page.locator(css).first().scrollIntoViewIfNeeded({ timeout: STEP_LIMIT }),
  fill: (page, [css, text]) => page.locator(css).first().fill(text, { timeout: STEP_LIMIT }),
  press: (page, key) => page.keyboard.press(key),
  wait: (page, milliseconds) => page.waitForTimeout(milliseconds),
}

function playwrightFolders(from) {
  const found = []
  for (let folder = resolve(from); ; folder = dirname(folder)) {
    for (const name of ['playwright-core', 'playwright', '@playwright/test']) found.push(join(folder, 'node_modules', name))
    if (folder === dirname(folder)) break
  }
  return [...found, join(homedir(), '.workflow', 'playwright')].filter((folder) => existsSync(join(folder, 'package.json')))
}

const within = (promise, limit, what) => {
  let timer
  const late = new Promise((_, reject) => { timer = setTimeout(() => reject(new Error(`${what}: no answer in ${limit / 1000} s`)), limit) })
  return Promise.race([promise, late]).finally(() => clearTimeout(timer))
}

async function start(engine) {
  const reasons = []
  for (const folder of playwrightFolders(process.cwd())) {
    try {
      const browser = await within(createRequire(import.meta.url)(folder)[engine].launch({ timeout: START_LIMIT, args: engine === 'chromium' ? QUIET_CHROMIUM : [] }), START_LIMIT, 'launch')
      const page = await within(browser.newPage(), START_LIMIT, 'first page')
      const userAgent = (await page.evaluate(() => navigator.userAgent)).replace('Headless', '')
      await page.close()
      return { browser, userAgent }
    } catch (error) {
      reasons.push(`${folder}: ${error.message.split('\n')[0]}`)
    }
  }
  throw new Error(`${engine} did not start.\n${reasons.join('\n') || 'No Playwright found: see --help.'}`)
}

function watch(page, problems, keepsMedia) {
  page.on('console', (message) => message.type() === 'error' && problems.add(`console: ${message.text().slice(0, 200)}`))
  page.on('pageerror', (error) => problems.add(`error: ${error.message.slice(0, 200)}`))
  page.on('response', (response) => response.status() >= 400 && problems.add(`${response.status()}: ${response.url()}`))
  return page.route('**/*', (route) => {
    const request = route.request()
    const { hostname } = new URL(request.url())
    if (COUNTERS.test(hostname) || (!keepsMedia && isMedia(request))) return route.abort()
    if (READING.has(request.method()) || LOCAL.test(hostname)) return route.continue()
    problems.add(`not sent: ${request.method()} ${request.url()}`)
    return route.abort()
  })
}

const loadLazyParts = async () => {
  for (let y = 0; y < Math.min(document.documentElement.scrollHeight, 40 * innerHeight); y += innerHeight) {
    scrollTo(0, y)
    await new Promise((done) => setTimeout(done, 60))
  }
  scrollTo(0, 0)
  await document.fonts.ready
  for (let calm = 0, last = 0, checks = 0; calm < 3 && checks < 25; checks += 1) {
    calm = document.documentElement.scrollHeight === last ? calm + 1 : 0
    last = document.documentElement.scrollHeight
    await new Promise((done) => setTimeout(done, 200))
  }
}

const layoutProblems = (listed) => {
  const limit = document.documentElement.clientWidth
  const name = (element) => element.tagName.toLowerCase() + (element.id ? `#${element.id}` : '') + [...element.classList].slice(0, 2).map((one) => `.${one}`).join('')
  const wide = [...document.querySelectorAll('body *')].filter((element) => element.getBoundingClientRect().right > limit + 1).slice(0, listed).map(name)
  const broken = [...document.images].filter((image) => image.currentSrc && image.complete && !image.naturalWidth).slice(0, listed)
  const width = document.documentElement.scrollWidth
  return [...(width > limit ? [`wider than the window: ${width} px${wide.map((one) => `, ${one}`).join('')}`] : []), ...broken.map((image) => `broken picture: ${image.currentSrc}`)]
}

async function shoot({ browser, userAgent }, state, width, address, file, reducedMotion) {
  const context = await browser.newContext({
    userAgent,
    viewport: { width, height: width > PHONE_WIDTH ? HEIGHTS.desktop : HEIGHTS.phone },
    reducedMotion: reducedMotion ? 'reduce' : 'no-preference',
  })
  const problems = new Set()
  let picture = null
  try {
    await context.addInitScript(silence)
    const page = await context.newPage()
    await watch(page, problems, browser.browserType().name() === 'chromium')
    const open = () => page.goto(address, { waitUntil: 'domcontentloaded', timeout: PAGE_LIMIT })
    await open().catch(open)
    await page.waitForLoadState('load', { timeout: LOAD_LIMIT }).catch(() => problems.add(`still loading after ${LOAD_LIMIT / 1000} s`))
    await page.waitForLoadState('networkidle', { timeout: SETTLE_LIMIT }).catch(() => {})
    await page.evaluate(loadLazyParts)
    for (const step of state.steps ?? []) {
      const [[kind, value]] = Object.entries(step)
      if (!STEPS[kind]) throw new Error(`unknown step "${kind}"`)
      await STEPS[kind](page, value)
    }
    for (const problem of await page.evaluate(layoutProblems, LISTED)) problems.add(problem)
    picture = await page.screenshot({ path: file, fullPage: !state.steps?.length })
  } catch (error) {
    problems.add(`stopped: ${error.message.split('\n')[0]}`)
  } finally {
    await context.close()
  }
  return { problems: [...problems], picture }
}

const countDifferences = async (pictures) => {
  const [before, now] = await Promise.all(pictures.map(async (data) => {
    const image = await createImageBitmap(await (await fetch(`data:image/png;base64,${data}`)).blob())
    const canvas = new OffscreenCanvas(image.width, image.height)
    const context = canvas.getContext('2d')
    context.drawImage(image, 0, 0)
    return context.getImageData(0, 0, image.width, image.height)
  }))
  if (before.width !== now.width || before.height !== now.height) return `size ${before.width}×${before.height} → ${now.width}×${now.height}`
  let count = 0, top = Infinity, bottom = 0
  for (let i = 0; i < now.data.length; i += 4) {
    if (Math.max(...[0, 1, 2].map((part) => Math.abs(before.data[i + part] - now.data[i + part]))) <= 24) continue
    const y = Math.floor(i / 4 / now.width)
    count += 1
    top = Math.min(top, y)
    bottom = y
  }
  return count ? `${count} pixels between y ${top} and ${bottom}` : null
}

async function differs({ browser }, before, now) {
  const page = await browser.newPage()
  try {
    return await page.evaluate(countDifferences, [before, now].map((picture) => picture.toString('base64')))
  } finally {
    await page.close()
  }
}

async function inParallel(tasks, jobs) {
  const results = []
  const queue = tasks.entries()
  await Promise.all(Array.from({ length: jobs }, async () => { for (const [i, task] of queue) results[i] = await task() }))
  return results
}

function nameUnlikeTwins(shots) {
  const heightOf = ({ picture }) => picture.readUInt32BE(PNG_HEIGHT_AT)
  for (const shot of shots.filter(({ picture }) => picture)) {
    for (const other of shots.filter(({ picture, twin }) => picture && twin === shot.twin)) {
      if (heightOf(shot) * HEIGHT_GAP < heightOf(other)) shot.problems.push(`much shorter than in ${other.engine}: ${heightOf(shot)} px against ${heightOf(other)}`)
    }
  }
}

const nameOf = (address) => new URL(address).pathname.replace(/^\/|\/$/g, '').replace(/[^\p{L}\d]+/gu, '-') || 'home'

async function main() {
  const { values, positionals } = parseArgs({
    allowPositionals: true,
    options: {
      out: { type: 'string' }, plan: { type: 'string' }, before: { type: 'string' }, help: { type: 'boolean' },
      widths: { type: 'string', default: '375,768,1440' }, browsers: { type: 'string', default: 'chromium,webkit' },
      jobs: { type: 'string', default: '3' }, 'reduced-motion': { type: 'boolean', default: false },
    },
  })
  const states = [...(values.plan ? JSON.parse(readFileSync(values.plan, 'utf8')) : []), ...positionals.map((url) => ({ url }))]
  if (values.help || !values.out || !states.length) return console.log(HELP)
  mkdirSync(values.out, { recursive: true })
  const engines = values.browsers.split(',')
  const started = await Promise.allSettled(engines.map(start))
  const browsers = new Map(started.flatMap(({ value }, i) => (value ? [[engines[i], value]] : [])))
  const lines = started.flatMap(({ reason }) => (reason ? [`NOT CHECKED | ${reason.message}`] : []))
  const tasks = states.flatMap((state) => [...browsers].flatMap(([engine, browser]) => values.widths.split(',').map(Number).map((width) => async () => {
    const name = `${state.name ?? nameOf(state.url)}-${engine}-${width}`
    const file = join(values.out, `${name}.png`)
    const now = await shoot(browser, state, width, state.url, file, values['reduced-motion'])
    if (values.before && now.picture) {
      const { pathname, search, hash } = new URL(state.url)
      const old = await shoot(browser, state, width, new URL(pathname + search + hash, values.before).href, join(values.out, `${name}-before.png`), values['reduced-motion'])
      const difference = old.picture ? await differs(browser, old.picture, now.picture) : `no shot before: ${old.problems.at(-1)}`
      if (difference) now.problems.push(`differs from before: ${difference}`)
    }
    return { ...now, name, file, engine, twin: `${state.name ?? state.url} ${width}` }
  })))
  const shots = await inParallel(tasks, Number(values.jobs))
  await Promise.all([...browsers.values()].map(({ browser }) => browser.close()))
  nameUnlikeTwins(shots)
  lines.push(...shots.map(({ problems, name, file }) => `${problems.length ? 'LOOK' : 'ok'} | ${name} | ${file}${problems.map((problem) => `\n  - ${problem}`).join('')}`))
  writeFileSync(join(values.out, 'report.txt'), `${lines.join('\n')}\n`)
  console.log(lines.join('\n'))
  if (browsers.size < engines.length) process.exitCode = 1
}

await main()

import { expect, mock, test } from 'claude-code/testing'
import type { MountTarget } from 'claude-code/testing'
import type { AgentInfo, On } from 'claude-code'

const STARTED = 1_000_000
const MINUTE = 60_000

const AGENT: AgentInfo = {
  id: 'lead',
  description: 'Item 1: new header',
  label: 'Item 1: new header',
  type: 'general-purpose',
  status: 'running',
  taskStatus: 'running',
  kind: 'local_agent',
  startTime: STARTED,
  cwd: '/',
  tokenCount: 0,
  tokenSamples: [],
  hasRow: true,
}

const row = (agent: AgentInfo): MountTarget<'terminal', 'AgentRow'> => ({
  plugin: 'workflow',
  component: 'AgentRow',
  requestId: agent.id,
  surface: 'terminal',
  props: { ...agent, rowIds: [agent.id], isHidden: false },
})

const session = (on: On, agent: AgentInfo, listed: AgentInfo[] = [agent]) => {
  const prompts: string[] = []
  const clock = mock.clock(on, { now: STARTED })
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('tool.call', () => ({ result: {} }))
  on('agent.list', () => ({ value: [...listed] }))
  on('prompt.submit', (_, e) => {
    prompts.push(e.text)

    return { text: e.text }
  })

  return { clock, prompts }
}

test('a row names the task, its minutes and the last command', async ($, on) => {
  const { clock } = session(on, AGENT)
  await clock.advance(24 * MINUTE)
  await $.tool.call({ tool: 'Bash', command: 'npm test', description: 'Run the tests', agentId: 'lead' })
  await $.tool.call({ tool: 'Monitor', command: 'tail -f log', timeout_ms: 1000, description: 'Watch the log', agentId: 'lead' })
  await $.tool.call({ tool: 'Bash', command: 'ls', description: 'Not of this agent', agentId: 'other' })

  const ui = await $.ui.mount(row(AGENT))

  expect((await ui.find({ type: 'Text', text: /new header/ }))?.text).toBe('Item 1: new header · 24m')
  expect((await ui.find({ type: 'Text', text: /→/ }))?.text).toBe('→ Run the tests')
  await ui.unmount()
})

test('before the first command the summary of the engine stands in', async ($, on) => {
  session(on, AGENT)

  const ui = await $.ui.mount(row({ ...AGENT, label: 'Reading the brief' }))

  expect((await ui.find({ type: 'Text', text: /→/ }))?.text).toBe('→ Reading the brief')
  await ui.unmount()
})

test('a stuck agent is marked and reported to the main agent once', async ($, on) => {
  const { clock, prompts } = session(on, AGENT)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await $.tool.call({ tool: 'Bash', command: 'npm test', description: 'Run the tests', agentId: 'lead' })

  await clock.advance(14 * MINUTE)
  expect(prompts.length).toBe(0)

  await clock.advance(6 * MINUTE)
  expect(prompts.length).toBe(1)
  expect(prompts[0]).toMatch(/Item 1: new header.*no tool call for 15 minutes.*Run the tests/)

  const ui = await $.ui.mount(row(AGENT))
  expect((await ui.find({ type: 'Text', text: /new header/ }))?.text).toBe('Item 1: new header · 20m · no step for 20m')
  await ui.unmount()
})

test('a new step ends the mark, and the next silence is reported again', async ($, on) => {
  const { clock, prompts } = session(on, AGENT)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await $.tool.call({ tool: 'Read', file_path: '/a', agentId: 'lead' })
  await clock.advance(16 * MINUTE)
  await $.tool.call({ tool: 'Read', file_path: '/b', agentId: 'lead' })
  await clock.advance(10 * MINUTE)
  expect(prompts.length).toBe(1)

  await clock.advance(6 * MINUTE)
  expect(prompts.length).toBe(2)
})

test('an agent that waits for its helper is not stuck', async ($, on) => {
  const { clock, prompts } = session(on, { ...AGENT, status: 'waiting' })
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await clock.advance(40 * MINUTE)

  expect(prompts.length).toBe(0)
})

test('a finished agent stops counting and says that it is finished', async ($, on) => {
  const agent = { ...AGENT }
  const { clock, prompts } = session(on, agent)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await clock.advance(9 * MINUTE)
  await $.tool.call({ tool: 'Bash', command: 'npm test', description: 'Run the tests', agentId: 'lead' })
  agent.status = 'completed'
  await clock.advance(240 * MINUTE)

  const ui = await $.ui.mount(row(agent))

  expect((await ui.find({ type: 'Text', text: /new header/ }))?.text).toBe('Item 1: new header · 9m · completed')
  expect(await ui.find({ type: 'Text', text: /→/ })).toBeUndefined()
  await ui.unmount()

  agent.status = 'running'
  await clock.advance(10 * MINUTE)
  expect(prompts.length).toBe(0)
})

test('an agent called back after it left the list is not stuck', async ($, on) => {
  const listed = [AGENT]
  const { clock, prompts } = session(on, AGENT, listed)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await $.tool.call({ tool: 'Read', file_path: '/a', agentId: 'lead' })
  await clock.advance(MINUTE)
  listed.length = 0
  await clock.advance(26 * MINUTE)
  listed.push(AGENT)
  await clock.advance(2 * MINUTE)
  expect(prompts.length).toBe(0)

  await clock.advance(15 * MINUTE)
  expect(prompts.length).toBe(1)
})

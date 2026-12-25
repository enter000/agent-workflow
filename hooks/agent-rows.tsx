import type { AgentInfo, Register } from 'claude-code'

const MINUTE = 60_000
const TOO_LONG_WITHOUT_A_STEP = 15
const SAY_WHAT_THEY_DO = ['Bash', 'Agent']
const FINISHED = ['completed', 'failed', 'killed']

const minutesBetween = (start: number, end: number) => Math.floor((end - start) / MINUTE)

export const register: Register = on => {
  const lastActions = new Map<string, string>()
  const lastSteps = new Map<string, number>()
  const finishedAt = new Map<string, number>()
  const reported = new Set<string>()

  const step = (id: string, now: number) => {
    lastSteps.set(id, now)
    reported.delete(id)
  }

  const noteFinish = ({ id, status }: AgentInfo, now: number) => {
    if (!FINISHED.includes(status)) {
      finishedAt.delete(id)
    } else if (!finishedAt.has(id)) {
      finishedAt.set(id, lastSteps.get(id) ?? now)
    }
  }

  const forgetUnlisted = (listed: AgentInfo[]) => {
    const ids = new Set(listed.map(({ id }) => id))

    for (const id of lastSteps.keys()) {
      if (!ids.has(id)) {
        lastSteps.delete(id)
        finishedAt.delete(id)
        reported.delete(id)
      }
    }
  }

  const minutesStuck = ({ id, status }: AgentInfo, now: number) => {
    if (!lastSteps.has(id) || status !== 'running') {
      step(id, now)
    }

    const silence = minutesBetween(lastSteps.get(id) ?? now, now)

    return silence >= TOO_LONG_WITHOUT_A_STEP ? silence : 0
  }

  const report = ({ id, description, parentId }: AgentInfo, stuck: number) =>
    [
      `The subagent «${description}» (${id}${parentId ? `, a helper of ${parentId}` : ''}) has made no tool call for ${stuck} minutes.`,
      `Its last command: ${lastActions.get(id) ?? 'none'}.`,
      'Find out why from the tail of its transcript and the running processes.',
      'It waits for a long command that still moves: leave it.',
      'It hangs or thinks in circles: TaskStop, then SendMessage to the same id with the next step; its history stays.',
      'Tell the user in one line what it was and what you did.',
    ].join(' ')

  on('session.start', ($, e, next) => {
    $.clock.every(MINUTE, async () => {
      const now = await $.clock.now()
      const agents = await $.agent.list()
      forgetUnlisted(agents)

      for (const agent of agents) {
        noteFinish(agent, now)
        const stuck = minutesStuck(agent, now)

        if (stuck && !reported.has(agent.id)) {
          reported.add(agent.id)
          void $.prompt.submit({ text: report(agent, stuck) })
        }
      }

      $.ui.invalidate('ui.render')
    })

    return next(e)
  })

  on('tool.call', async ($, e, next) => {
    const { agentId } = e

    if (!agentId) {
      return next(e)
    }

    if (SAY_WHAT_THEY_DO.includes(e.tool) && 'description' in e && typeof e.description === 'string') {
      lastActions.set(agentId, e.description)
    }

    step(agentId, await $.clock.now())
    const result = await next(e)
    step(agentId, await $.clock.now())

    return result
  })

  on('ui.render', { component: 'AgentRow' }, async ($, e, next) => {
    const { id, description, label, parentId, startTime, status, isHidden } = e.props

    if (isHidden || !description) {
      return next(e)
    }

    const now = await $.clock.now()
    noteFinish(e.props, now)
    const finished = finishedAt.get(id)
    const stuck = minutesStuck(e.props, now)
    const summary = label === description ? undefined : label
    const action = lastActions.get(id) ?? summary
    const isHelper = parentId !== undefined
    const { Box, Text } = $.ui.resolve(e)

    return (
      <Box flexDirection={isHelper ? 'row' : 'column'}>
        <Text wrap="truncate" color={stuck ? 'warning' : undefined}>
          {description} · {minutesBetween(startTime, finished ?? now)}m{finished !== undefined && ` · ${status}`}
          {stuck > 0 && ` · no step for ${stuck}m`}
        </Text>
        {action && finished === undefined && (
          <Text dimColor wrap="truncate">
            {isHelper ? ` → ${action}` : `→ ${action}`}
          </Text>
        )}
      </Box>
    )
  })
}

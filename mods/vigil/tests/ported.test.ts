// Tests carried over from the retired plugins for the logic vigil keeps.
import { describe, expect, test } from 'claude-code/testing'

import { CATALOG, RETIRED, byId, featuresOf } from '../hooks/lib/catalog'
import { applySwitchCommand } from '../hooks/lib/commands'
import { defaultSwitches, isFeatureOn, isRecordingOn, parseSwitches, serializeSwitches } from '../hooks/lib/switches'
import { ciSegment, liveFromMeterFile, meterFile, pacewrightPace, shouldWriteMeterFile, statusText, versionAtLeast } from '../hooks/meters-logic'
import {
  estimateFor, lastLineOf, parseEstWall, recordDuration, statusWord,
  sanitizeTaskHistory, summariseLedger, taskSignature, taskStatusLines, tasksHeadline, type TaskRecord,
} from '../hooks/tasks-logic'

const DAY = 24 * 3600_000
const NL = String.fromCharCode(10)
const NOW = Date.UTC(2026, 9, 8, 12)
const ISO = new Date(NOW).toISOString()

describe('switches (C2, one on/off file)', () => {
  test('features run from install; records wait for their own yes; the kill switch beats all', () => {
    const sw = parseSwitches('{not json')
    expect(isFeatureOn(sw, 'D2')).toBe(true)
    expect(isFeatureOn(sw, 'W3')).toBe(true)
    expect(isFeatureOn(sw, 'D1')).toBe(false)
    expect(isRecordingOn(sw, 'D1')).toBe(false)
    expect(isFeatureOn({ ...sw, off: true }, 'W3')).toBe(false)
    expect(isRecordingOn({ ...sw, off: true, features: { D1: true } }, 'D1')).toBe(false)
  })
  test('round-trips; retired fields (types, reminders, theme) are dropped', () => {
    const sw = { ...defaultSwitches(), features: { D1: true } }
    expect(parseSwitches(serializeSwitches(sw))).toEqual(sw)
    expect(parseSwitches('{"types":{"lens":false},"reminders":{"all":false},"theme":{"choice":"mine"}}')).toEqual(defaultSwitches())
  })
  test('on and off by name or id, the kill switch, and records; only the person', () => {
    let r = applySwitchCommand(defaultSwitches(), 'off secret-redact', true, ISO)
    expect(r.sw.features.W3).toBe(false)
    r = applySwitchCommand(r.sw, 'on W3 meter-writer', true, ISO)
    expect(r.sw.features.W3 && r.sw.features.D6).toBe(true)
    r = applySwitchCommand(r.sw, 'off', true, ISO)
    expect(r.sw.off).toBe(true)
    r = applySwitchCommand(r.sw, 'on', true, ISO)
    expect(r.sw.off).toBe(false)
    r = applySwitchCommand(r.sw, 'records on', true, ISO)
    for (const x of CATALOG.filter(c => c.records)) expect(isRecordingOn(r.sw, x.id)).toBe(true)
    expect(applySwitchCommand(defaultSwitches(), 'off', false, ISO).changed).toBe(false)
    expect(applySwitchCommand(defaultSwitches(), 'on nothing-like-this', true, ISO).changed).toBe(false)
    expect(applySwitchCommand(defaultSwitches(), 'switches', false, ISO).text).toMatch(/collector/)
  })
})

describe('catalog', () => {
  test('two plugins; every feature has a unique readable name; retired ids are gone', () => {
    expect([...new Set(CATALOG.map(x => x.plugin))].sort()).toEqual(['shroud', 'vigil'])
    const slugs = CATALOG.map(x => x.slug)
    expect(new Set(slugs).size).toBe(slugs.length)
    for (const x of CATALOG) {
      expect(byId(x.slug)).toBe(x)
      expect(byId(x.id)).toBe(x)
    }
    for (const id of RETIRED) expect(byId(id)).toBe(undefined)
    expect(CATALOG.filter(x => x.records).map(x => x.id)).toEqual(['D1', 'D6', 'D7'])
  })
  test('vigil carries on every feature the user folded into it', () => {
    const absorbed = new Set(featuresOf('vigil').flatMap(x => x.absorbs))
    for (const id of ['F1', 'F1b', 'F2', 'F3', 'F3e', 'F3f', 'F5', 'C1', 'C4', 'C5', 'C11', 'C17']) expect(absorbed.has(id)).toBe(true)
  })
})

describe('meters (F1, F1b)', () => {
  test('PACE is 95 times the fraction of the week elapsed', () => {
    const half = pacewrightPace(50, NOW + 3.5 * DAY, NOW)
    expect(half.pace).toBe(47.5)
    expect(half.gap).toBe(2.5)
    expect(pacewrightPace(10, NOW + 7 * DAY, NOW).pace).toBe(0)
  })
  test('the fallback meter writer yields to a fresh foreign writer', () => {
    expect(shouldWriteMeterFile(null, null, NOW)).toBe(true)
    expect(shouldWriteMeterFile(NOW - 60_000, null, NOW)).toBe(false)
    expect(shouldWriteMeterFile(NOW - 60_000, NOW - 60_000, NOW)).toBe(true)
    expect(shouldWriteMeterFile(NOW - 20 * 60_000, null, NOW)).toBe(true)
  })
  test('the meter file is the fallback reading where no measure event arrives', () => {
    const text = JSON.stringify({ written_at: Math.floor((NOW - 60_000) / 1000), five_hour: { used_percentage: 4, resets_at: 1 }, seven_day: { used_percentage: 50, resets_at: Math.floor((NOW + 3.5 * DAY) / 1000) }, context_used_percentage: 38 })
    const live = liveFromMeterFile(text)
    expect(statusText(live, NOW)).toBe('5h 4% · wk 50% · pace 48 +3 · ctx 38% · from meter file')
    expect(statusText(live, NOW + 20 * 60_000)).toMatch(/^meters stale/)
    expect(liveFromMeterFile(null)).toBe(null)
    expect(liveFromMeterFile('{bad')).toBe(null)
    expect(liveFromMeterFile('{"context_used_percentage": 3}')).toBe(null)
  })
  test('the meter file pacewright reads', () => {
    const f = meterFile([{ kind: 'seven_day', percentUsed: 41, resetsAt: new Date(NOW + DAY).toISOString() }], 30, 'm', NOW)
    expect(f?.seven_day).toEqual({ used_percentage: 41, resets_at: Math.floor((NOW + DAY) / 1000) })
    expect(meterFile([], null, null, NOW)).toBe(null)
  })
  test('the CI minutes segment shows the tightest account from pacewright\'s CI meter file', () => {
    const acct = (mode: string, left: number) => ({ read: 'ok', mode, left_linux_minutes: left, hosted_ok: mode !== 'hold' && mode !== 'pace' })
    const file = (accounts: Record<string, unknown>, readAt = ISO) => JSON.stringify({ schema: 1, read_at: readAt, accounts })
    expect(ciSegment(file({ a: acct('fill', 1690), b: acct('normal', 900) }), NOW)).toBe(null)
    expect(ciSegment(file({ a: acct('fill', 1690) }), NOW)).toBe('CI fill 1690m')
    expect(ciSegment(file({ a: acct('normal', 1500), b: acct('pace', 1600) }), NOW)).toBe('CI pace 1600m')
    expect(ciSegment(file({ a: acct('fill', 1690), b: { read: 'failed', error: '404', mode: 'hold' } }), NOW)).toBe('CI hold (1 not read)')
    expect(ciSegment(file({ a: acct('normal', 1000) }, new Date(NOW - 30 * 3600_000).toISOString()), NOW)).toBe('CI normal 1000m stale')
    expect(ciSegment(file({ a: { read: 'ok', mode: 'mystery', left_linux_minutes: 5 } }), NOW)).toBe('CI hold 5m')
    expect(ciSegment(null, NOW)).toBe(null)
    expect(ciSegment('{bad', NOW)).toBe(null)
    expect(ciSegment(file({}), NOW)).toBe(null)
    expect(statusText(null, NOW, ' · ', 'CI fill 1690m')).toBe('vigil: no meter reading yet · CI fill 1690m')
    const text = JSON.stringify({ written_at: Math.floor((NOW - 60_000) / 1000), five_hour: { used_percentage: 4, resets_at: 1 } })
    expect(statusText(liveFromMeterFile(text), NOW, ' · ', 'CI pace 900m')).toBe('5h 4% · from meter file · CI pace 900m')
    expect(statusText(liveFromMeterFile(text), NOW, ' · ', null)).toBe('5h 4% · from meter file')
  })
})

describe('tasks (F3, F3f)', () => {
  test('the headline leads with what runs', () => {
    const t = (id: string, state: 'running' | 'failed'): TaskRecord => ({ id, state, kind: 'agent', label: id, group: 'main', startedAt: NOW })
    expect(tasksHeadline([t('a', 'running'), t('b', 'failed')], 'run r: 1 done')).toBe('Tasks: 1 running · 1 failed · run r: 1 done')
    expect(tasksHeadline([], null)).toBe('Tasks: 0 running')
  })
  test('the same task across runs shares a signature; est_wall forms; estimates', () => {
    expect(taskSignature('bash', 'npm test -- --shard 1/4')).toBe(taskSignature('bash', 'npm test -- --shard 3/4'))
    expect(parseEstWall('1h30m')).toBe(5_400_000)
    expect(parseEstWall('soon')).toBe(null)
    let h = {}
    for (const ms of [60_000, 120_000, 90_000]) h = recordDuration(h, 'bash:x', ms)
    expect(estimateFor('bash:x', h, 300_000, 600_000)).toEqual({ ms: 300_000, source: 'ledger' })
    expect(estimateFor('bash:x', h, null, 600_000)).toEqual({ ms: 90_000, source: 'history' })
    expect(estimateFor('bash:y', h, null, undefined)).toBe(null)
  })
  test('taskHistory keys carry no command text (counts only, never text)', () => {
    const cmd = 'curl -H Authorization ghpLeakyTokenWord deploy prod'
    const sig = taskSignature('bash', cmd)
    expect(sig).toMatch(/^bash:[0-9a-f]{8}$/)
    for (const w of ['curl', 'authorization', 'ghpleakytokenword', 'deploy', 'prod']) expect(sig.toLowerCase()).not.toContain(w)
    expect(taskSignature('agent', 'Review the private notes')).toMatch(/^agent:[0-9a-f]{8}$/)
    let h = recordDuration({}, sig, 60_000)
    for (const key of Object.keys(h)) expect(key).toMatch(/^[a-z]+:[0-9a-f]{8}$/)
    // A store written by an older build may hold text keys: read drops them and keeps hash keys.
    const legacy = { 'bash:curl -h authorization ghpleakytokenword': [1000, 2000], [sig]: [3000, 'x'], junk: 5 } as unknown
    h = sanitizeTaskHistory(legacy)
    expect(Object.keys(h)).toEqual([sig])
    expect(h[sig]).toEqual([3000])
    expect(sanitizeTaskHistory(null)).toEqual({})
    expect(JSON.stringify(h)).not.toMatch(/curl|authorization|leaky/i)
  })
  test('taskHistory holds at most 200 keys, most recent kept', () => {
    let h = {}
    for (let i = 0; i < 205; i++) h = recordDuration(h, taskSignature('bash', `job${'x'.repeat(i)}`), 1000)
    const keys = Object.keys(h)
    expect(keys.length).toBe(200)
    expect(keys[keys.length - 1]).toBe(taskSignature('bash', `job${'x'.repeat(204)}`))
    expect(keys).not.toContain(taskSignature('bash', 'job'))
  })
  test('status lines say what, how long, what is left, and a quiet stretch', () => {
    const t = { id: 'b1', kind: 'bash', label: 'run the suite', group: 'main', startedAt: NOW - 10 * 60_000, state: 'running', detail: 'npm test' }
    const text = taskStatusLines(t, NOW, { ms: 15 * 60_000, source: 'history' }, { lastLine: 'PASS a.test.ts', idleMs: 6 * 60_000, bytes: 10 }).join(NL)
    expect(text).toMatch(/about 5m left of 15m \(from earlier runs\)/)
    expect(text).toMatch(/no new output for 6m/)
    expect(lastLineOf('a\nb\n\n')).toBe('b')
  })
  test('ledger statuses count under their leading word', () => {
    expect(statusWord('complete — findings folded in')).toBe('complete')
    expect(summariseLedger('r1', [{ unit: 'U1', task: 't1', model: 'm', status: 'pushed' }, { unit: 'U2', task: 't2', model: 'm', status: 'complete — a' }]).line).toBe('run r1: 1 pushed · 1 complete')
  })
})

describe('doctor (C5)', () => {
  test('versions', () => {
    expect(versionAtLeast('2.1.290', '2.1.287')).toBe(true)
    expect(versionAtLeast('2.1.250', '2.1.287')).toBe(false)
  })
})

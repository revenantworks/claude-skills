import { describe, expect, test } from 'claude-code/testing'

import {
  CARDS_MAX, arranged, cardsOf, crossed, dailyTokens, doItOf, forecast, glanceMeters, glanceOf, glanceText, gridColumns, gridRows, healthFault, tilePicture, tileWidth, moveTile, notNow, parseAutoModes,
  parseBudget, parseLayout, parseShroudBeat, pictureSvg, serializeAutoModes, shroudSlots, tileOf, detailOf, togglePinned, undoRow, type BoardData, type Layout,
} from '../hooks/board-logic'
import { DAY, emptyHealth, type Feed } from '../hooks/collector-logic'
import { BLOCKS, NEUTRAL_HEX, glyphMeter, glyphSpark, inkOf, meterRole, ringSvg } from '../hooks/draw-logic'
import type { Live } from '../hooks/meters-logic'
import type { Suggestion } from '../hooks/suggest-logic'
import { NEUTRAL, REVENANTWORKS } from '../hooks/theme-logic'

const NOW = Date.UTC(2026, 9, 23, 12)
const feed = (over: Partial<Feed> = {}): Feed => ({ version: 1, generatedAt: NOW, recording: false, sessions7: 0, tokens7: 0, turns7: 0, cost7: null, ctx80Days7: 0, skills: [], meters: null, health: emptyHealth(), suggestionsNew: 0, ...over })
const live = (over: Partial<Live> = {}): Live => ({ at: NOW, five: 20, week: 40, weekResetMs: NOW + 3.5 * DAY, ctx: 30, cacheHit: null, costUsd: null, fromFile: false, ...over })
const row = (id: string, count: number, over: Partial<Suggestion> = {}): Suggestion => ({ key: `k-${id}`, kind: 'command', title: `t ${id}`, evidence: `${count} runs`, action: 'Make a command.', count, id, state: 'new', createdAt: NOW - DAY, stateAt: NOW - DAY, ...over })

describe('layout', () => {
  test('a stored layout is repaired: unknown ids drop, missing tiles join in shipped order', () => {
    const l = parseLayout({ order: ['health', 'ghost', 'usage'], pinned: ['ghost', 'inbox'], collapsed: 'no' })
    expect(l.order.slice(0, 2)).toEqual(['health', 'usage'])
    expect(l.order).toHaveLength(8)
    expect(l.pinned).toEqual(['inbox'])
    expect(l.collapsed).toEqual([])
    expect(parseLayout(null).order[0]).toBe('usage')
  })
  test('pinned tiles draw first; a move stays inside its group and the ends stay put', () => {
    let l: Layout = togglePinned(parseLayout(null), 'health')
    expect(arranged(l)[0]).toBe('health')
    expect(moveTile(l, 'health', -1)).toBe(l)
    expect(moveTile(l, 'usage', -1)).toBe(l)
    l = moveTile(l, 'usage', 1)
    expect(arranged(l).slice(0, 3)).toEqual(['health', 'context', 'usage'])
  })
})

describe('meters', () => {
  test('the forecast carries the burn so far forward; it lasts when the burn is slow', () => {
    // Half the week gone, 75% used: runs out before the reset.
    const f = forecast(live({ week: 75, weekResetMs: NOW + 3.5 * DAY }), NOW)
    expect(f?.lasts).toBe(false)
    expect(f!.runsOutAt!).toBeLessThan(NOW + 3.5 * DAY)
    expect(forecast(live({ week: 30 }), NOW)?.lasts).toBe(true)
    expect(forecast(live({ weekResetMs: null }), NOW)).toBeNull()
  })
  test('a crossing alerts once per level, upward only', () => {
    expect(crossed(70, 85)).toEqual([80])
    expect(crossed(79, 95)).toEqual([80, 90])
    expect(crossed(85, 88)).toEqual([])
    expect(crossed(95, 70)).toEqual([])
    expect(crossed(null, 95)).toEqual([])
  })
  test('the grid: one, two or four tiles across, and each tile fits its share of the body', () => {
    expect([40, 60, 104].map(gridColumns)).toEqual([1, 2, 4])
    expect(tileWidth(101)).toBe(50)
    expect(2 * tileWidth(101) + 1).toBeLessThanOrEqual(101)
    expect(4 * tileWidth(120) + 3).toBeLessThanOrEqual(120)
    expect(gridRows([1, 2, 3], 2)).toEqual([[1, 2], [3]])
  })
  test('a tile draws no picture that repeats its big figure', () => {
    expect(tilePicture({ kind: 'badge', n: 2 })).toBeNull()
    expect(tilePicture({ kind: 'word', text: 'pace' })).toBeNull()
    expect(tilePicture({ kind: 'spark', values: [1] })).not.toBeNull()
  })
  test('the strip colours a reading only when it nears its limit', () => {
    const m = glanceMeters({ rings: [{ label: '5h', pct: 10, tick: null }, { label: 'wk', pct: 85, tick: null }, { label: 'ctx', pct: null, tick: null }], needsYou: null })
    expect(m).toEqual([{ label: '5h', value: '10%' }, { label: 'wk', value: '85%', tone: 'warning' }, { label: 'ctx', value: '–' }])
  })
  test('the glance strip: three rings, and a mark only when something needs you', () => {
    const g = glanceOf({ live: live(), now: NOW, feed: feed(), inbox: 0 })
    expect(g.rings.map(r => r.label)).toEqual(['5h', 'wk', 'ctx'])
    expect(g.needsYou).toBeNull()
    // A card already raised waits in the Inbox quietly; only a new one asks for a look.
    expect(glanceOf({ live: live(), now: NOW, feed: feed(), inbox: 2 }).needsYou).toBeNull()
    expect(glanceOf({ live: live(), now: NOW, feed: feed({ suggestionsNew: 2 }), inbox: 2 }).needsYou).toMatch(/2 new suggestion/)
    expect(glanceText(g, BLOCKS)).toBe('5h ▰▱▱▱  wk ▰▰▱▱  ctx ▰▱▱▱')
  })
  test('a mod that is simply not loaded is no fault: each one runs alone (bug: a health alarm with no shroud)', () => {
    const health = { ...emptyHealth(), plugins: { vigil: { loaded: true, at: NOW, version: '1.0.0', caught: 0 }, shroud: { loaded: false, at: null, version: null, caught: 0 } } }
    expect(healthFault(feed({ health }))).toBeNull()
    expect(glanceOf({ live: live(), now: NOW, feed: feed({ health }), inbox: 0 }).needsYou).toBeNull()
    expect(tileOf('health', { live: live(), now: NOW, feed: feed({ health }), daily: [], inbox: 0, budget: null, auto: parseAutoModes(null) }).big).toBe('ok')
    const failing = { ...health, plugins: { ...health.plugins, vigil: { ...health.plugins.vigil, caught: 2 } } }
    expect(healthFault(feed({ health: failing }))).toMatch(/caught 2 hook/)
  })
  test('tokens by day, today last', () => {
    const turn = (t: number, n: number) => ({ t, s: 'x', k: 'turn' as const, skill: null, input: n, output: 0, cacheRead: 0, cacheWrite: 0, cost: null })
    expect(dailyTokens([turn(NOW, 5), turn(NOW - DAY, 3), turn(NOW - 9 * DAY, 100)], NOW)).toEqual([0, 0, 0, 0, 0, 3, 5])
  })
})

describe('drawings', () => {
  test('a ring carries a title for readers who cannot see it, and the meter colour by level', () => {
    const svg = ringSvg({ pct: 85, tick: 50, label: 'week', ink: inkOf(NEUTRAL, 'dark') })
    expect(svg).toMatch(/^<svg /)
    expect(svg).toContain('<title>week 85%, pace 50%</title>')
    expect(svg).toContain(NEUTRAL_HEX.dark.warn)
    expect(meterRole(96)).toBe('bad')
    expect(meterRole(10)).toBe('ok')
  })
  test('neutral draws in the house Neutral hex; a brand theme in its own', () => {
    expect(inkOf(NEUTRAL, 'light').accent).toBe(NEUTRAL_HEX.light.accent)
    expect(inkOf(REVENANTWORKS, 'dark').accent).toBe('#56D7E3')
  })
  test('glyphs for the terminal', () => {
    expect(glyphMeter(50)).toBe('▰▰▱▱')
    expect(glyphMeter(null)).toBe('▱▱▱▱?')
    expect(glyphSpark([0, 4, 8])).toBe('▁▅█')
    expect(pictureSvg({ kind: 'badge', n: 3 }, inkOf(NEUTRAL, 'dark'))).toContain('>3<')
  })
})

describe('privacy (shroud)', () => {
  const beat = (over: Record<string, unknown> = {}) => JSON.stringify({ plugin: 'shroud', session: 'abcd1234', at: NOW, counts: { masked: 3, stream: 1 }, byClass: { github: 2, email: 1, 'Bad Key': 9 }, timeline: [{ t: NOW - 5 * 60_000, n: 2 }, { t: NOW - 65 * 60_000, n: 1 }], rotatePending: 0, ...over })
  test('only this session\'s beat counts; kinds are kept by name only', () => {
    expect(parseShroudBeat(beat(), 'ffff0000')).toBeNull()
    const b = parseShroudBeat(beat(), 'abcd1234')!
    expect(b.byClass).toEqual({ github: 2, email: 1 })
    expect(shroudSlots(b, NOW)).toEqual([0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 2])
  })
  test('the shield shows only after a mask, and turns red while a listed key waits', () => {
    const d = (s: string | null) => ({ live: live(), now: NOW, feed: feed(), inbox: 0, shroud: parseShroudBeat(s, 'abcd1234') })
    expect(glanceOf(d(beat({ counts: { masked: 0, stream: 0 } }))).shield).toBeNull()
    expect(glanceOf(d(beat())).shield).toEqual({ n: 4, red: false })
    const red = glanceOf(d(beat({ rotatePending: 1 })))
    expect(red.shield).toEqual({ n: 4, red: true })
    expect(red.needsYou).toBe('rotate a key')
    expect(glanceText(red, BLOCKS)).toContain('shield 4, rotate')
  })
  test('the Privacy tile and its detail: kinds, the timeline, the rotate line', () => {
    const d: BoardData = { live: live(), now: NOW, feed: feed(), daily: [], inbox: 0, budget: null, auto: parseAutoModes(null), shroud: parseShroudBeat(beat(), 'abcd1234') }
    expect(tileOf('privacy', d).big).toBe('4 masked')
    const lines = detailOf('privacy', d).lines
    expect(lines[0]).toBe('Masked before Claude read them: github 2, email 1; 1 stream secret(s).')
    expect(lines[2]).toMatch(/Rotate it drafts/)
    expect(tileOf('privacy', { ...d, shroud: null }).sub).toBe('shroud not loaded here')
  })
})

describe('suggestion cards', () => {
  test('at most five cards, strongest first; the rest are counted', () => {
    const rows = [row('a', 5), row('b', 9), row('c', 7), row('d', 6), row('e', 4), row('f', 3), row('g', 1, { kind: 'allow' })]
    const { cards, waiting } = cardsOf(rows, NOW)
    expect(cards.map(c => c.id)).toEqual(['b', 'c', 'd', 'a', 'e'])
    expect(cards).toHaveLength(CARDS_MAX)
    expect(waiting).toBe(1)
  })
  test('Not now hides a card 7 days, then 30; Undo puts it back as it was', () => {
    const rows = [row('a', 5)]
    const one = notNow(rows, 'a', NOW)
    expect(one.days).toBe(7)
    expect(cardsOf(one.rows, NOW).cards).toHaveLength(0)
    expect(cardsOf(one.rows, NOW + 8 * DAY).cards).toHaveLength(1)
    const two = notNow(one.rows, 'a', NOW + 8 * DAY)
    expect(two.days).toBe(30)
    expect(undoRow(two.rows, two.before!)).toEqual(one.rows)
  })
  test('Do it: a repeated prompt goes to the built-in; the rest is a draft in chat that writes nothing', () => {
    expect(doItOf(row('a', 5, { kind: 'prompt' }))).toEqual({ kind: 'command', command: 'fewer-permission-prompts' })
    const d = doItOf(row('b', 5))
    expect(d.kind).toBe('prompt')
    expect(d.kind === 'prompt' && d.text).toMatch(/Write nothing until I say yes\.$/)
  })
})

describe('the first failing check', () => {
  test('a hook copy that differs is copied again; the mod does not hold it', () => {
    const fault = healthFault({ health: { ...emptyHealth(), drift: [{ hook: 'push_guard.py', state: 'differs' }] } } as unknown as Feed)
    expect(fault).toMatch(/push_guard\.py differs/)
    expect(fault).toMatch(/Copy the hook again from its pack/)
    expect(fault).not.toMatch(/reinstall the mod/)
  })
})

describe('spend modes', () => {
  test('every auto mode is on until the file says otherwise', () => {
    expect(parseAutoModes(null)).toEqual({ pace: true, overnight: true, 'reset-eve': true })
    const text = serializeAutoModes({ pace: true, overnight: false, 'reset-eve': true }, NOW)
    expect(parseAutoModes(text).overnight).toBe(false)
    expect(JSON.parse(text).schema).toBe(1)
  })
  test('a budget decision past its expiry is no decision', () => {
    const b = JSON.stringify({ mode: 'pace', parallel_ceiling: 1, expires_at: new Date(NOW + 3600_000).toISOString(), basis: 'weekly 61%' })
    expect(parseBudget(b, NOW)).toMatchObject({ mode: 'pace', parallelCeiling: 1 })
    expect(parseBudget(b, NOW + 2 * 3600_000)).toBeNull()
    expect(parseBudget('nope', NOW)).toBeNull()
  })
})

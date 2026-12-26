// shroud: secrets are masked before Claude reads them, stream secrets too, and outside content
// and received messages are marked as data. Owner 2026-10-08: kept apart from vigil so safety never
// depends on the dashboard. Every `$` use lives in this one file; pure logic sits in shroud-logic.ts.
// It rewrites what Claude reads, and notes it. It refuses a save, a notebook edit or a shell write that
// would put a stand-in over a real secret.
import type { EngineInterface, Register } from 'claude-code'

import {
  allStrings, cellSource, contentShape, findSecrets, hasPlaceholder, instructionShapedLines, isForeignOrigin, isObsCall, isPerson, isShellWrite, isUntrustedTool, lostSecrets, maskBlocks, maskStream,
  maskStrong, newNonce, PAUSE, parseOverride, parseRotateList, parseSwitchOrder, parseWords, receivedWrap, redact, restore, resultText, rotateFingerprint, rotateFingerprintOld, rotatePrompt, shellSpoils, standIns, streamStore,
  untrustedContext, withhold,
  type FindOptions, type Vault,
} from './shroud-logic'
import { byId, featuresOf } from './lib/catalog'
import { isSwitchFile, writesSwitchFile } from './lib/switchguard'
import { isFeatureOn, parseSwitches, serializeSwitches, type Switches } from './lib/switches'
import { fnv1a, heartbeatAlive, isWindowsEnv, mapStrings, mergeHeartbeat, normPath } from './lib/util'

const PLUGIN = 'shroud'
const VERSION = '1.1.4'

// Module state. A hot reload starts it over; switches come back from disk.
let pvSw: Switches = parseSwitches(null)
let pvInit: Promise<void> | null = null
let pvHome = ''
let pvCwd = ''
let pvRoot = ''
let pvSession = ''
// W3b compares against keywarden's rotate.txt, so it needs the salt keywarden used (SHIELD_SALT).
let pvShieldSalt = ''
const pvNonce = newNonce()
let pvCaught = 0
let pvRotate = new Set<string>()
let pvNotes: string[] = []
const pvVault: Vault = {}
const pvIds = standIns()
const pvReadPaths = new Map<string, string>()
const pvObsCalls = new Set<string>()
const pvCounts = { masked: 0, stream: 0, untrusted: 0, received: 0, rotate: 0 }
/** Masks this session by kind (github, email, word...) and when they happened: counts and times only. */
const pvByClass: Record<string, number> = {}
const pvTimeline: Array<{ t: number; n: number }> = []
/** rotate.txt fingerprints seen this session; the shield stays red while one is still listed. */
const pvRotateHits = new Set<string>()
let pvWords: string[] = []

// The person's override (/rw-shroud off, allow). In memory only, so a new session always starts protected.
let pvPauseUntil = 0
let pvPaused = false
let pvAllowUntil = 0
let pvAllow = false
/** What a pause stops: masking and the refusals that go with it. Alerts and the outside-content markers stay. */
const PAUSABLE = new Set(['W3', 'W4', 'W5', 'L2b'])

function pvOn(id: string): boolean {
  return !(pvPaused && PAUSABLE.has(id)) && isFeatureOn(pvSw, id)
}

/** Re-reads the override against the clock before each check; with no clock, protection is back on. */
async function pvOverride($: EngineInterface): Promise<void> {
  if (pvPauseUntil === 0 && pvAllowUntil === 0) return
  // Set in one step after the read, so a hook running beside this one never sees a half-made answer.
  const now = await $.clock.now().catch(() => Infinity)
  pvPaused = now < pvPauseUntil
  pvAllow = now < pvAllowUntil
  if (pvPauseUntil !== 0 && !pvPaused) {
    pvPauseUntil = 0
    pvNotes.push('shroud: the pause is over; secrets are masked again.')
  }
  if (!pvAllow) pvAllowUntil = 0
}

/** Spends the one allowed save, if the person gave one. */
function pvSpendAllow(): boolean {
  const had = pvAllow
  pvAllow = false
  pvAllowUntil = 0
  return had
}

const ALLOW_HINT = ' To save it anyway and lose the real value, the user can type /rw-shroud allow, then ask again.'

/** Names the commands that work here: vigil's only while vigil runs in this session. */
async function pvSwitchHint($: EngineInterface): Promise<string> {
  const vigil = await pvVigil($).catch(() => false)
  return `/rw-shroud on|off <feature>${vigil ? ', or /rw-vigil on|off <feature>' : ''}`
}

async function pvVigil($: EngineInterface): Promise<boolean> {
  return heartbeatAlive(await pvRead($, pvPath('health/vigil.json')), fnv1a(pvSession), await $.clock.now()).alive
}

/** Changes one of shroud's switches in the file, read fresh so another session's change is kept. */
async function pvSwitch($: EngineInterface, order: { on: boolean; name: string }): Promise<string> {
  const x = byId(order.name)
  if (x?.plugin !== 'shroud') return `No shroud feature named ${order.name}. /rw-shroud lists them. Nothing changed.`
  const sw = parseSwitches(await pvRead($, pvPath('switches.json')))
  // Without vigil nothing else can lift the kill switch.
  const lift = sw.off && order.on && !(await pvVigil($))
  const next = { ...sw, off: sw.off && !lift, features: { ...sw.features, [x.id]: order.on }, updated: new Date(await $.clock.now()).toISOString() }
  await $.fs.write(pvPath('switches.json'), serializeSwitches(next))
  await pvLoad($)
  await pvHeartbeat($)
  const kill = lift ? ' The kill switch was on; it is off now, so your other switches apply again.' : next.off ? ' The kill switch is on, so every feature stays off until you lift it.' : ''
  return `Done: ${x.slug} ${order.on ? 'on' : 'off'}, in every session.${kill}`
}

function pvPath(name: string): string {
  return `${pvHome}/.claude/revenantworks/${name}`
}

function pvRel(path: string): string {
  const p = normPath(path)
  const root = normPath(pvRoot || pvCwd).replace(/\/$/, '')
  return p.startsWith(`${root}/`) ? p.slice(root.length + 1) : p
}

async function pvRead($: EngineInterface, path: string): Promise<string | null> {
  try {
    return await $.fs.read(path)
  } catch {
    return null
  }
}

async function pvCanDraw($: EngineInterface): Promise<boolean> {
  const s = await $.session.surfaces()
  return s.includes('terminal') || s.includes('desktop')
}

async function pvSay($: EngineInterface, text: string): Promise<void> {
  if (await pvCanDraw($)) $.ui.toast(text)
  else pvNotes.push(text)
}

/** Health for vigil: loaded this session, which features are on, counts only. */
async function pvHeartbeat($: EngineInterface): Promise<void> {
  const on = featuresOf('shroud').filter(x => pvOn(x.id)).map(x => x.id)
  try {
    // One file for every session on the machine: merge this session's beat into it (mergeHeartbeat).
    const file = pvPath(`health/${PLUGIN}.json`)
    await $.fs.write(file, mergeHeartbeat(await pvRead($, file), { plugin: PLUGIN, version: VERSION, session: fnv1a(pvSession), at: await $.clock.now(), on, caught: pvCaught, counts: pvCounts, byClass: pvByClass, timeline: pvTimeline, rotatePending: pvRotatePending() }))
  } catch {
    // Health is observe-only.
  }
}

async function pvLoad($: EngineInterface): Promise<void> {
  pvSw = parseSwitches(await pvRead($, pvPath('switches.json')))
  pvRotate = parseRotateList(await pvRead($, pvPath('rotate.txt')))
  // W5: the user's own list, plus any files SHROUD_WORDS names (`;`-separated). Read here, never shown or written.
  if (pvOn('W5')) {
    const extra = ((await $.env.get('SHROUD_WORDS')) ?? '').split(';').map(x => x.trim()).filter(Boolean)
    const texts = await Promise.all([pvPath('shroud/words.txt'), ...extra].map(f => pvRead($, f)))
    pvWords = parseWords(texts.filter(Boolean).join('\n'))
  } else pvWords = []
}

function pvFind(): FindOptions {
  return { pii: pvOn('W4'), words: pvWords }
}

/** Counts a mask into the session's kinds and timeline (counts only). */
async function pvTally($: EngineInterface, n: number): Promise<void> {
  if (n <= 0) return
  pvTimeline.push({ t: await $.clock.now(), n })
  if (pvTimeline.length > 60) pvTimeline.splice(0, pvTimeline.length - 60)
}

function pvRotatePending(): number {
  return [...pvRotateHits].filter(fp => pvRotate.has(fp)).length
}

/** W3b: alert when a key keywarden marked for rotation appears in any of these texts. Runs on the raw text, before a mask. */
async function pvRotateCheck(texts: readonly string[]): Promise<void> {
  if (!pvOn('W3b') || pvRotate.size === 0 || pvShieldSalt === '') return
  const values = new Set(texts.flatMap(t => findSecrets(t).map(h => h.value)))
  let hit = ''
  for (const value of values) {
    let fp = await rotateFingerprint(pvShieldSalt, value)
    if (!pvRotate.has(fp)) fp = await rotateFingerprintOld(pvShieldSalt, value)
    if (pvRotate.has(fp)) {
      hit = fp
      pvRotateHits.add(fp)
    }
  }
  if (!hit) return
  pvCounts.rotate += 1
  pvNotes.push(`A credential keywarden marked for rotation (fingerprint ${hit}) appeared in the session. Rotate first: keywarden leak.`)
}

async function pvEnsure($: EngineInterface): Promise<void> {
  // A failed setup is retried by the next hook instead of being cached for the whole session.
  if (!pvInit) pvInit = pvSetup($).catch(err => { pvInit = null; throw err })
  await pvInit
  await pvOverride($)
}

async function pvSetup($: EngineInterface): Promise<void> {
  const win = isWindowsEnv(await $.env.get('OS'))
  pvHome = ((win ? (await $.env.get('USERPROFILE')) ?? (await $.env.get('HOME')) : (await $.env.get('HOME')) ?? (await $.env.get('USERPROFILE'))) ?? '').replace(/\\/g, '/')
  pvSession = await $.session.id()
  pvCwd = (await $.session.cwd()).replace(/\\/g, '/')
  pvRoot = (await $.session.repo())?.root.replace(/\\/g, '/') ?? ''
  pvShieldSalt = (await $.env.get('SHIELD_SALT')) ?? ''
  await pvLoad($)
  try {
    // `immediate`: the person can pause or allow while Claude is mid-turn.
    await $.command.register({ name: 'rw-shroud', description: 'shroud: counts for this session; off [minutes] pauses masking, on ends a pause, allow lets one refused save through; on|off and a feature name switches that feature', argumentHint: '[off [minutes] | on | allow | rotate | on <feature> | off <feature>]', immediate: true })
  } catch {
    // A name the host refuses is skipped; setup goes on.
  }
  await pvHeartbeat($)
  $.clock.every(60_000, async () => {
    await pvLoad($)
    await pvHeartbeat($)
  })
}

function pvStatus(hint: string): string {
  return [
    'shroud: masks secrets before Claude reads them and marks outside content as data.',
    pvPaused ? 'PAUSED: Claude can read secrets now. /rw-shroud on ends the pause.' : 'Override: /rw-shroud off [minutes] pauses masking; /rw-shroud allow lets one refused save through.',
    ...featuresOf('shroud').map(x => `  ${x.slug.padEnd(17)} ${pvOn(x.id) ? 'on ' : 'off'}  ${x.name}`),
    ...(Object.keys(pvByClass).length ? [`Masked by kind: ${Object.entries(pvByClass).sort((a, b) => b[1] - a[1]).map(([k, n]) => `${k} ${n}`).join(', ')}.`] : []),
    ...(pvRotatePending() ? [`${pvRotatePending()} key(s) keywarden marked for rotation appeared and are still listed. /rw-shroud rotate drafts the rotation.`] : []),
    `This session: ${pvCounts.masked} secret(s) masked, ${pvCounts.stream} stream secret(s) masked, ${pvCounts.untrusted} outside result(s) marked, ${pvCounts.received} received message(s) marked, ${pvCounts.rotate} rotate alert(s).`,
    ...(pvRotate.size > 0 && pvShieldSalt === '' ? ['rotate-alert is idle: rotate.txt has fingerprints but SHIELD_SALT is not set, so none can match keywarden\'s.'] : []),
    `Switch one feature, in every session: ${hint}.`,
  ].join('\n')
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await pvEnsure($)
    return next(e)
  })

  // W3: a secret typed or pasted into a message is replaced before Claude reads it.
  on('prompt.submit', async ($, e, next) => {
    await pvEnsure($)
    const typed = e.origin.kind === 'composer' || e.origin.kind === 'bridge'
    if (typed && pvOn('W3')) {
      // Before the mask: afterwards the value is gone and the alert could never fire.
      await pvRotateCheck([e.text])
      const r = redact(e.text, pvIds, pvVault, null, pvFind(), pvByClass)
      if (r.count > 0) {
        pvCounts.masked += r.count
        await pvTally($, r.count)
        await pvSay($, `${r.count} value(s) in your message were masked before Claude read them. /rw-shroud rotate drafts a rotation for any real key.`)
        return next({ ...e, text: r.text })
      }
    }
    return next(e)
  }).catch(($, e, next) => {
    if (next.called || !pvOn('W3') || (e.origin.kind !== 'composer' && e.origin.kind !== 'bridge')) return next(e)
    pvCaught += 1
    let text = e.text
    try {
      text = redact(e.text, pvIds, pvVault, null, {}, pvByClass).text
      pvNotes.push('shroud: masking failed on your message and ran again on the built-in rules, without your word list.')
    } catch {
      pvNotes.push('shroud: masking failed on your message, so Claude read it as typed. Rotate any key it held.')
    }
    return next({ ...e, text })
  })

  on('tool.call', async ($, e, next) => {
    await pvEnsure($)
    const filePath = typeof (e as { file_path?: unknown }).file_path === 'string' ? (e as { file_path: string }).file_path : null
    const command = typeof (e as { command?: unknown }).command === 'string' ? (e as { command: string }).command : null
    let input = e
    // The switch file holds the person's choices. Checked here as well, since vigil may not be installed.
    const here = command || filePath ? await $.session.cwd().catch(() => pvCwd) : ''
    if (((e.tool === 'Edit' || e.tool === 'Write') && filePath && isSwitchFile(filePath, here))
      || (command && (e.tool === 'Bash' || e.tool === 'PowerShell') && writesSwitchFile(command, e.tool === 'Bash' ? 'sh' : 'ps', here))) {
      return { deny: `shroud: this would write the mods switch file, which only you change, by typing ${await pvSwitchHint($)}.` }
    }
    if (e.tool_use_id && isObsCall(JSON.stringify(e))) pvObsCalls.add(e.tool_use_id)
    if (command && e.tool === 'Bash' && pvOn('W3') && /\b(env|printenv)\b|\.env\b/.test(command)) {
      await pvSay($, 'To list variables without values: python -c "import os;print(sorted(os.environ))".')
    }
    // Either mask leaves stand-ins, so either one keeps these guards.
    const guards = pvOn('W3') || pvOn('L2b')
    if (command && (e.tool === 'Bash' || e.tool === 'PowerShell') && guards) {
      const file = shellSpoils(command, pvVault)
      if (file && !pvSpendAllow()) return { deny: `shroud: this command would write a placeholder into ${file}, over the real secret it stands for. Nothing was run. Use Edit on the other lines, or ask the user to change the file.${ALLOW_HINT}` }
    }
    if (e.tool === 'NotebookEdit' && guards && e.edit_mode !== 'insert' && e.edit_mode !== 'delete' && hasPlaceholder(e.new_source ?? '') && (await $.fs.exists(e.notebook_path))) {
      const lost = lostSecrets(cellSource(await $.fs.read(e.notebook_path), e.cell_id), e.new_source, pvVault, pvFind(), isObsCall(e.notebook_path))
      if (lost > 0 && !pvSpendAllow()) return { deny: `shroud: this would replace ${lost} real secret(s) in a cell of ${pvRel(e.notebook_path)} with a placeholder. Nothing was saved. Put the new lines in another cell, or ask the user to change this one.${ALLOW_HINT}` }
    }
    // W3: a placeholder goes back to its value only in the gitignored file it was read from.
    if (filePath && guards && (e.tool === 'Edit' || e.tool === 'Write')) {
      const text = e.tool === 'Edit' ? e.old_string + e.new_string : e.content
      if (hasPlaceholder(text)) {
        let ignored = false
        try {
          ignored = (await $.process.run(['git', 'check-ignore', '-q', filePath], { cwd: pvCwd, timeoutMs: 8000 })).exitCode === 0
        } catch {
          ignored = false
        }
        const note = (n: number) => `${pvRel(filePath)}: ${n} redacted value(s) stay as placeholders; a secret goes back only into the gitignored file it came from.`
        if (e.tool === 'Edit') {
          const a = restore(e.old_string, pvVault, filePath, ignored)
          const b = restore(e.new_string, pvVault, filePath, ignored)
          if (b.refused.length > 0) await pvSay($, note(b.refused.length))
          input = { ...e, old_string: a.text, new_string: b.text }
        } else {
          const b = restore(e.content, pvVault, filePath, ignored)
          // A whole-file save that would put a stand-in over a real secret is refused: a gitignored file has
          // no copy to recover it from.
          if (hasPlaceholder(b.text) && (await $.fs.exists(filePath))) {
            const lost = lostSecrets(await $.fs.read(filePath), b.text, pvVault, pvFind(), isObsCall(filePath))
            if (lost > 0 && !pvSpendAllow()) return { deny: `shroud: this would replace ${lost} real secret(s) in ${pvRel(filePath)} with a placeholder. Nothing was saved. Use Edit on the other lines, or ask the user to change the file.${ALLOW_HINT}` }
          }
          if (b.refused.length > 0) await pvSay($, note(b.refused.length))
          input = { ...e, content: b.text }
        }
      }
    }
    if (e.tool === 'Read' && filePath && e.tool_use_id) pvReadPaths.set(e.tool_use_id, filePath)

    const ran = await next(input)

    // C12: outside content is marked as data, with instruction-shaped lines counted.
    if (pvOn('C12') && isUntrustedTool(e.tool) && ran.deny === undefined) {
      const count = resultText(ran.result).reduce((n, t) => n + instructionShapedLines(t), 0)
      pvCounts.untrusted += 1
      if (count > 0) await pvSay($, `${e.tool}: ${count} instruction-shaped line(s) in fetched content; treated as data.`)
      return { ...ran, context: [...(ran.context ?? []), untrustedContext(pvNonce, e.tool, count)] }
    }
    return ran
  }).catch(($, e, next) => {
    pvCaught += 1
    // Unchecked, a write with a stand-in could destroy a key, so it waits. One that already ran is not refused.
    const writes = e.tool === 'Write' ? hasPlaceholder(e.content)
      : e.tool === 'NotebookEdit' ? hasPlaceholder(e.new_source ?? '')
        : (e.tool === 'Bash' || e.tool === 'PowerShell') && hasPlaceholder(e.command) && isShellWrite(e.command)
    if (!next.called && writes && !pvSpendAllow()) {
      return { deny: 'shroud: could not check whether this save would replace a real secret with a placeholder. Nothing was saved. Use Edit on the other lines, or ask the user to change the file.' }
    }
    pvNotes.push('shroud: a check failed on a tool call this turn; its result may be unmarked or a placeholder unrestored.')
    return next(e)
  })

  // W3, W3b and L2b at the transcript door: tool results, attachments and summaries reach the model masked.
  on('session.append', async ($, e, next) => {
    await pvEnsure($)
    const w3 = pvOn('W3')
    const w3b = pvOn('W3b') && pvRotate.size > 0 && pvShieldSalt !== ''
    const l2b = pvOn('L2b')
    if (!w3 && !w3b && !l2b) return next(e)
    // Content may be a block list or a plain string, by host version and row; anything else passes, said out loud.
    const shape = contentShape(e.message.content)
    if (shape.kind === 'other') {
      pvNotes.push(`shroud: a message arrived with content of an unexpected shape (${shape.type}), so it passed unmasked. Rotate anything secret it held.`)
      return next(e)
    }
    let blocks = shape.blocks
    if (w3b) await pvRotateCheck(allStrings(blocks))
    let masked = 0
    if (w3) {
      const r = maskBlocks(blocks, pvReadPaths, pvIds, pvVault, pvFind(), pvByClass)
      blocks = r.blocks
      masked = r.count
      pvCounts.masked += r.count
      await pvTally($, r.count)
      if (r.count > 0) pvNotes.push(`${r.count} value(s) were masked before Claude read them. /rw-shroud rotate drafts a rotation for any real key.`)
    }
    let stream = 0
    if (l2b) {
      // Full masking only on what OBS returned; elsewhere only shapes that are stream secrets anywhere.
      blocks = blocks.map(b => {
        const store = streamStore(pvIds, pvVault, pvReadPaths.get(b.tool_use_id ?? '') ?? null)
        return mapStrings(b, s => {
          const r = b.tool_use_id && pvObsCalls.has(b.tool_use_id) ? maskStream(s, store) : maskStrong(s, store)
          stream += r.count
          return r.text
        }) as typeof b
      })
      pvCounts.stream += stream
      if (stream > 0) pvNotes.push(`${stream} stream secret(s) were masked before Claude read them.`)
    }
    if (masked + stream === 0) return next(e)
    return next({ ...e, message: { ...e.message, content: blocks } as typeof e.message })
  }).catch(($, e, next) => {
    if (next.called) return next(e)
    pvCaught += 1
    const shape = contentShape(e.message.content)
    if (!pvOn('W3') || shape.kind === 'other' || shape.kind === 'none') return next(e)
    // Most failures are in setup or the engine, not the rules, and the rules need neither: run them again alone.
    let blocks = shape.blocks
    let changed = true
    try {
      const r = maskBlocks(shape.blocks, pvReadPaths, pvIds, pvVault, {}, pvByClass)
      let stream = 0
      blocks = r.blocks.map(b => {
        const store = streamStore(pvIds, pvVault, pvReadPaths.get(b.tool_use_id ?? '') ?? null)
        return mapStrings(b, s => {
          const m = maskStrong(s, store)
          stream += m.count
          return m.text
        }) as typeof b
      })
      changed = r.count + stream > 0
      pvCounts.masked += r.count
      pvCounts.stream += stream
      pvNotes.push('shroud: masking failed once this turn and ran again on the built-in rules, without your word list.')
    } catch {
      blocks = withhold(shape.blocks)
      pvNotes.push('shroud: masking failed this turn, so tool results were held back from Claude.')
    }
    if (!changed) return next(e)
    return next({ ...e, message: { ...e.message, content: blocks } as typeof e.message })
  })

  // C12b: a message from a routine, a sibling session or an agent reaches the model marked as data.
  on('session.receive', async ($, e, next) => {
    await pvEnsure($)
    if (!pvOn('C12b')) return next(e)
    // A wake carrying an external event (a PR comment) holds third-party text, whoever relayed it.
    if (e.event) {
      pvCounts.received += 1
      return next({ ...e, text: receivedWrap(pvNonce, 'an external event (third-party text)', e.text) })
    }
    if (!isForeignOrigin(e.origin.kind)) return next(e)
    pvCounts.received += 1
    return next({ ...e, text: receivedWrap(pvNonce, e.origin.kind, e.text) })
  }).catch(($, e, next) => {
    // The marker needs no setup, so a failed setup does not drop it.
    if (next.called || !pvOn('C12b') || !(e.event || isForeignOrigin(e.origin.kind))) return next(e)
    pvCaught += 1
    return next({ ...e, text: receivedWrap(pvNonce, e.event ? 'an external event (third-party text)' : e.origin.kind, e.text) })
  })

  on('command.run', { command: 'rw-shroud' }, async ($, e) => {
    await pvEnsure($)
    if ((e.args ?? '').trim().toLowerCase() === 'rotate') {
      const text = rotatePrompt(pvVault, pvRotatePending())
      if (!text) return { text: 'Nothing to rotate: no key was masked this session.' }
      // A prompt submitted inside the command's own hook is refused, so it goes out on the clock.
      $.clock.after(50, () => void $.prompt.submit({ text }).catch(() => undefined))
      return { text: 'Drafted a keywarden rotation in chat. Nothing changes until you say yes there.' }
    }
    const change = parseSwitchOrder(e.args ?? '')
    if (change) {
      if (!isPerson(e.origin.kind)) return { text: 'shroud: only the person can do this, by typing the command. Nothing changed.' }
      return { text: await pvSwitch($, change) }
    }
    const order = parseOverride(e.args ?? '')
    if (order) {
      if (!isPerson(e.origin.kind)) return { text: 'shroud: only the person can do this, by typing the command. Nothing changed.' }
      const now = await $.clock.now()
      if (order.do === 'off') {
        pvPauseUntil = now + order.minutes * 60_000
        pvPaused = true
        await pvHeartbeat($)
        return { text: `shroud is paused for ${order.minutes} minute(s), in this session only. Claude can now read secrets as they are, and what it reads stays in the chat. Have Claude read the file again to see real values. Rotate alerts and outside-content markers stay on. /rw-shroud on ends it early.` }
      }
      if (order.do === 'allow') {
        pvAllowUntil = now + PAUSE.usual * 60_000
        pvAllow = true
        return { text: `The next save shroud would refuse goes through, once, within ${PAUSE.usual} minutes. It writes the placeholder, so the real value in that file is lost. To keep the real value, use /rw-shroud off instead and have Claude read the file again.` }
      }
      pvPauseUntil = 0
      pvAllowUntil = 0
      pvPaused = false
      pvAllow = false
      await pvHeartbeat($)
      return { text: 'shroud is on: secrets are masked, and a save that would lose one is refused.' }
    }
    await pvHeartbeat($)
    return { text: pvStatus(await pvSwitchHint($)) }
  })
  on('turn.complete', async ($, e, next) => {
    await pvEnsure($)
    const res = await next(e)
    if (e.agentId || pvNotes.length === 0) return res
    // Only two toasts show, so a failure or a rotate alert goes first.
    const urgent = (n: string) => (/failed|marked for rotation|unmasked/.test(n) ? 0 : 1)
    const notes = [...new Set(pvNotes.splice(0))].sort((a, b) => urgent(a) - urgent(b))
    if (await pvCanDraw($)) {
      for (const n of notes.slice(0, 2)) $.ui.toast(n)
      return res
    }
    return { ...res, text: [res.text, ...notes].filter(Boolean).join('\n') }
  }).catch(($, e, next) => {
    pvCaught += 1
    return next(e)
  })
}

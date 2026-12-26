// The guard on the switch file, shared so it holds with either mod loaded alone. The file holds the
// person's choices, so only a command the person types changes it.
import { gitSub, parseShell, writeTargets, type SimpleCommand } from './shell'

const JOINED = /revenantworks[\\/]switches\.json/i
const NAME = /switches\.json/i
const FOLDER = /(?:^|\/)\.claude\/revenantworks$/
const FILE = /(?:^|\/)\.claude\/revenantworks\/switches\.json$/

const CD = /^(cd|chdir|sl|set-location|pushd|push-location|popd|pop-location)$/
const READERS = /^(cat|type|get-content|gc|less|more|head|tail|grep|rg|jq|ls|dir|stat|test-path|wc|diff|test|\[|\[\[)$/
const COPIES = /^(cp|copy|copy-item)$/
/** Of those, the ones that never print the name of the file they read. */
const KEEPS_NAME = /^(cat|type|get-content|gc|less|more|head|tail|jq|test-path|test|\[|\[\[|sed|cp|copy|copy-item)$/
const PRINTERS = /^(echo|printf|write-output|write-host|true|:)$/
const FILTERS = /^(sort|uniq|cut|tr|column|nl|select|select-object|sort-object|measure-object|format-table|format-list|out-string|out-host|out-null)$/
const GIT_READS = /^(add|blame|commit|diff|grep|log|ls-files|show|status)$/
/** A sed script of line numbers or one pattern, with `p`, `d` or `q`: it prints and cannot write. */
const SED_PRINT = /^(?:[\d\s,;$~+!pqd=]+|\/[^/]*\/[pd]?)$/
const INTERPRETER = /^(python[0-9.]*|py|node|deno|bun|ruby|perl|php|sh|bash|pwsh|powershell)$/
/** A path that starts in a variable whose value cannot be known here; the home folder can. */
const UNKNOWN = /^\$(?!\{?(?:home\b|env:))/
const NOWHERE = /^(?:\/dev\/(?:null|stdout|stderr|tty)|nul|\$null)$/i
/** The last part of the path is a variable or a substitution, so it may be any file. */
const ANY_FILE = /[$\0][^\\/]*$/
/** `$_`: the last word of the command before it. */
const LAST_WORD = /^\$(?:_|\{_\})$/

/** A path from `dir`, in lower case with forward slashes and no `.` or `..` step. */
export const resolveFrom = (dir: string, path: string): string => {
  const p = path.replace(/\\/g, '/').toLowerCase()
  const full = /^(?:[a-z]:|[/~$%])/.test(p) ? p : `${dir}/${p}`
  const out: string[] = []
  for (const step of full.split('/')) {
    if (step === '..') out.pop()
    else if (step !== '' && step !== '.') out.push(step)
  }
  return (full.startsWith('/') ? '/' : '') + out.join('/')
}

/** Is this path, named by a file tool, the switch file? */
export const isSwitchFile = (path: string, cwd: string): boolean =>
  /revenantworks[\\/]switches\.json$/i.test(path) || FILE.test(resolveFrom(resolveFrom('', cwd), path))

type Named = (word: string) => boolean

/** Does this command leave the file alone, whatever it names? */
const onlyReads = (c: SimpleCommand, named: Named): boolean => {
  if (READERS.test(c.prog)) return true
  if (c.prog === 'git') {
    // A pager (-O), a setting or a variable can run a program, and --output writes a file.
    const g = gitSub(c.argv)
    return GIT_READS.test(g.sub) && Object.keys(c.env).length === 0 && g.configs.length === 0 && !g.args.some(a => /^-[a-z]*O|^--(op|ou)/.test(a))
  }
  const operands = c.argv.slice(1).filter(w => !w.startsWith('-'))
  if (c.prog === 'sed') return c.argv.slice(1).every(w => !w.startsWith('-') || /^-[nErsuz]+$/.test(w)) && SED_PRINT.test(operands[0] ?? '')
  if (!COPIES.test(c.prog)) return false
  // A copy reads the file when that is its one source, first on the line or behind -Path.
  const i = c.argv.findIndex(named)
  return operands.length === 2 && named(operands[0]!) && !named(operands[1]!) && (i === 1 || /^-([afprv]+|path|literalpath)$/i.test(c.argv[i - 1]!))
}

/** Does it hand on the file's name rather than what is in the file? */
const handsOnName = (c: SimpleCommand, named: Named): boolean =>
  !KEEPS_NAME.test(c.prog) || c.redirects.some(r => r.op === '<<<' && named(r.target))

/** Where a copy or a move into a folder lands: the folder plus each source's own name. */
const landings = (c: SimpleCommand): string[] => {
  if (!/^(cp|mv|install|rsync|copy|move|copy-item|move-item)$/.test(c.prog)) return []
  const names = c.argv.slice(1).filter(w => !w.startsWith('-'))
  const into = names.pop()
  return into === undefined ? [] : names.map(n => `${into}/${n.replace(/^.*[\\/]/, '')}`)
}

/**
 * Would this command write the switch file? Follows `cd`, from the session's folder on. Each command
 * is judged alone: one that names the file must only read it. Where the name is handed on (a pipe, a
 * variable, a list, a script), the commands that may receive it are judged as if they named it.
 */
export const writesSwitchFile = (command: string, shell: 'sh' | 'ps', cwd: string): boolean => {
  const { commands, heredocs, indeterminate } = parseShell(command, shell)
  const inFolder = NAME.test(command)
  let seen = JOINED.test(command)
  let loose = seen && (indeterminate !== null || heredocs.some(h => JOINED.test(h.body)))
  let doubt = false
  let taken = false
  let listed = false
  let dir = resolveFrom('', cwd)
  const before: string[] = []
  for (const c of commands) {
    const at = c.prog === 'git' ? resolveFrom(dir, gitSub(c.argv).dir ?? '') : dir
    const targets = [...writeTargets(c), ...landings(c)].filter(t => !NOWHERE.test(t))
    if (targets.some(t => isSwitchFile(t, at))) return true
    if (targets.some(t => UNKNOWN.test(resolveFrom(at, t)) && NAME.test(t)) && /\.claude[\\/]+revenantworks/i.test(command)) return true
    if (CD.test(c.prog)) {
      const to = c.argv.slice(1).find(w => !/^-.|^\/d$/i.test(w))
      const back = /^pop/.test(c.prog) || to === '-'
      if (!back) before.push(dir)
      dir = back ? before.pop() ?? dir : resolveFrom(dir, to ?? '~')
      continue
    }
    // Inside the folder the bare name is enough.
    const named: Named = w => JOINED.test(w) || (FOLDER.test(at) && NAME.test(w))
    const names = [...c.argv, c.inlineCode ?? '', ...Object.values(c.env), ...c.redirects.map(r => r.target)].some(named)
    const reads = onlyReads(c, named) || (PRINTERS.test(c.prog) && targets.length === 0)
    if (!c.piped) listed = false
    if (c.prog && !reads) {
      if (names || (listed && !FILTERS.test(c.prog))) return true
      if (inFolder && FOLDER.test(at)) {
        if (targets.some(t => t.startsWith('$'))) return true
        if (INTERPRETER.test(c.prog) && heredocs.some(h => NAME.test(h.body))) return true
      }
      doubt ||= !FILTERS.test(c.prog)
      taken ||= c.via.includes('xargs')
    }
    doubt ||= targets.some(t => ANY_FILE.test(t))
    taken ||= targets.some(t => LAST_WORD.test(t))
    if (!names) continue
    seen = true
    if (!handsOnName(c, named)) continue
    listed = true
    loose ||= !c.prog || targets.length > 0 || c.via.some(v => v.startsWith('$( )'))
  }
  return (loose && doubt) || (seen && taken)
}

/**
 * The command behind a service, as the API describes it
 * (backend/app/services/local_commands.py), and its rendering as text for a shell.
 */

export type LocalCommandPart = {
  args: string[]
  /** Key of the explanation in i18n/local.*.ts; null for a flag nobody explained yet. */
  key: string | null
  platform: boolean
}

export type LocalCommandData = {
  kind: string
  tool: { name: string; version: string; docs_url: string; download_url: string }
  /** The command to copy. */
  parts: LocalCommandPart[]
  /** What only the platform adds (hardening) — shown, not copied. */
  platform_parts: LocalCommandPart[]
  /** Stand-ins such as <password> that occur in the command. */
  placeholders: string[]
}

/** Job kinds that have a local equivalent; the API answers 404 for the others. */
export const LOCAL_COMMAND_KINDS = new Set([
  'ogr2ogr',
  'ili2pg_schemaimport',
  'ili2pg_import',
  'ili2pg_export',
  'ilivalidator',
])

export type Shell = 'bash' | 'powershell'

// Characters no shell gives a meaning to. Everything else is quoted — the
// semicolons of --modeldir, the spaces of a PG: connection, the angle brackets
// of a placeholder would all be read as syntax.
const SAFE = /^[A-Za-z0-9_@+=:,./-]+$/

export function quoteArg(arg: string, shell: Shell): string {
  if (SAFE.test(arg)) return arg
  // Single quotes are literal in both shells; they differ in how to write one inside.
  return shell === 'bash' ? `'${arg.replace(/'/g, `'\\''`)}'` : `'${arg.replace(/'/g, "''")}'`
}

// "java -Xmx… -jar tool.jar" is one thing to read, although it is three parts
// to explain.
const LEADING = new Set(['java.program', 'iliv.heap', 'iliv.jar', 'ili2pg.jar'])

/** One part per line, joined by the shell's line continuation. */
export function renderCommand(parts: LocalCommandPart[], shell: Shell): string {
  const lines: string[][] = []
  parts.forEach((part, i) => {
    const continuesProgram = i > 0 && LEADING.has(part.key ?? '') && LEADING.has(parts[i - 1].key ?? '')
    if (continuesProgram) lines[lines.length - 1].push(...part.args)
    else lines.push([...part.args])
  })
  const continuation = shell === 'bash' ? ' \\' : ' `'
  return lines
    .map((args, i) => (i ? '  ' : '') + args.map((a) => quoteArg(a, shell)).join(' '))
    .join(`${continuation}\n`)
}

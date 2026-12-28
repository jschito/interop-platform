/**
 * CSV helpers: type inference, filtering, aggregation and axis maths.
 *
 * Deliberately pure and free of React, so the awkward parts — what counts as a
 * number, what happens to 40 000 rows, where the axis ticks land — can be read
 * and reasoned about without a component around them.
 *
 * Everything here runs in the browser. A CSV opened on this page is never sent
 * to the server: there is no upload, no job, no retention question.
 */

export type CsvValue = string | number | boolean | null
export type CsvRow = Record<string, CsvValue>

export type ColumnType = 'number' | 'text'

export type Column = {
  name: string
  type: ColumnType
  /** Share of non-empty values that parse as a number, 0…1. */
  numericShare: number
  emptyCount: number
}

/** A column counts as numeric when nearly all of its values are — a handful of
 *  "n/a" entries in an otherwise numeric column should not demote it to text. */
const NUMERIC_THRESHOLD = 0.9

export function toNumber(value: CsvValue): number | null {
  if (typeof value === 'number') return Number.isFinite(value) ? value : null
  if (typeof value !== 'string') return null
  const trimmed = value.trim()
  if (!trimmed) return null
  // Accept both decimal separators: Swiss exports produce either, and a column
  // read as text because of a comma is a bad first impression.
  const normalised = trimmed.replace(/'/g, '').replace(',', '.')
  const n = Number(normalised)
  return Number.isFinite(n) ? n : null
}

export function isEmpty(value: CsvValue): boolean {
  return value === null || value === undefined || String(value).trim() === ''
}

export function inferColumns(rows: CsvRow[], headers: string[]): Column[] {
  // A sample is enough to type a column and keeps a 100k-row file responsive.
  const sample = rows.slice(0, 500)
  return headers.map((name) => {
    let numeric = 0
    let nonEmpty = 0
    let empty = 0
    for (const row of sample) {
      const value = row[name]
      if (isEmpty(value)) {
        empty += 1
        continue
      }
      nonEmpty += 1
      if (toNumber(value) !== null) numeric += 1
    }
    const numericShare = nonEmpty === 0 ? 0 : numeric / nonEmpty
    return {
      name,
      type: numericShare >= NUMERIC_THRESHOLD && nonEmpty > 0 ? 'number' : 'text',
      numericShare,
      emptyCount: empty,
    }
  })
}

export function filterRows(rows: CsvRow[], filters: Record<string, string>): CsvRow[] {
  const active = Object.entries(filters).filter(([, term]) => term.trim() !== '')
  if (active.length === 0) return rows
  const needles = active.map(([key, term]) => [key, term.trim().toLowerCase()] as const)
  return rows.filter((row) =>
    needles.every(([key, needle]) => String(row[key] ?? '').toLowerCase().includes(needle)),
  )
}

export type SortState = { key: string; direction: 'asc' | 'desc' } | null

export function sortRows(rows: CsvRow[], sort: SortState, columns: Column[]): CsvRow[] {
  if (!sort) return rows
  const column = columns.find((c) => c.name === sort.key)
  const factor = sort.direction === 'asc' ? 1 : -1
  // Copy: sorting the array in place would mutate the parsed file and make the
  // "unsorted" state unrecoverable.
  return [...rows].sort((a, b) => {
    const av = a[sort.key]
    const bv = b[sort.key]
    // Empties always sink, whichever way the column is sorted.
    if (isEmpty(av)) return isEmpty(bv) ? 0 : 1
    if (isEmpty(bv)) return -1
    if (column?.type === 'number') {
      return ((toNumber(av) ?? 0) - (toNumber(bv) ?? 0)) * factor
    }
    return String(av).localeCompare(String(bv), 'de-CH', { numeric: true }) * factor
  })
}

// ------------------------------------------------------------------ series

export type Aggregation = 'none' | 'sum' | 'mean' | 'count'

export type Point = { label: string; value: number }

export type Series = {
  points: Point[]
  /** Rows dropped because the cap was reached — 0 when everything is shown. */
  omitted: number
  /** Rows that had no usable numeric y value. */
  skipped: number
}

/**
 * Build the plotted series.
 *
 * `none` plots one point per row in table order — right for a measurement
 * series. The aggregations group by the x column, which is what makes a bar
 * chart of a categorical column mean anything: 3 000 rows of "Kanton" is not
 * 3 000 bars, it is 26.
 */
export function buildSeries(
  rows: CsvRow[],
  xKey: string,
  yKey: string,
  aggregation: Aggregation,
  limit: number,
): Series {
  if (!xKey || (!yKey && aggregation !== 'count')) {
    return { points: [], omitted: 0, skipped: 0 }
  }

  if (aggregation === 'none') {
    const points: Point[] = []
    let skipped = 0
    for (const row of rows) {
      const value = toNumber(row[yKey])
      if (value === null) {
        skipped += 1
        continue
      }
      points.push({ label: String(row[xKey] ?? ''), value })
    }
    const omitted = Math.max(0, points.length - limit)
    return { points: points.slice(0, limit), omitted, skipped }
  }

  // Insertion-ordered so the first category encountered stays leftmost, which
  // keeps the chart stable while the reader types in a filter box.
  const groups = new Map<string, { sum: number; count: number }>()
  let skipped = 0
  for (const row of rows) {
    const label = String(row[xKey] ?? '')
    const group = groups.get(label) ?? { sum: 0, count: 0 }
    if (aggregation === 'count') {
      group.count += 1
    } else {
      const value = toNumber(row[yKey])
      if (value === null) {
        skipped += 1
        continue
      }
      group.sum += value
      group.count += 1
    }
    groups.set(label, group)
  }

  const all: Point[] = [...groups.entries()].map(([label, g]) => ({
    label,
    value: aggregation === 'count' ? g.count : aggregation === 'sum' ? g.sum : g.sum / g.count,
  }))
  return { points: all.slice(0, limit), omitted: Math.max(0, all.length - limit), skipped }
}

// -------------------------------------------------------------------- axis

/** Round a span up to 1/2/5×10^n, so ticks land on numbers a reader expects. */
function niceStep(rough: number): number {
  const exponent = Math.floor(Math.log10(rough))
  const magnitude = 10 ** exponent
  const residual = rough / magnitude
  const step = residual <= 1 ? 1 : residual <= 2 ? 2 : residual <= 5 ? 5 : 10
  return step * magnitude
}

/**
 * Ticks covering [min, max] at round values. Returns the padded domain too, so
 * the plot area and the labels always agree — computing them separately is how
 * a bar ends up poking through the top gridline.
 */
export function niceScale(min: number, max: number, targetTicks = 5): {
  ticks: number[]
  min: number
  max: number
} {
  if (!Number.isFinite(min) || !Number.isFinite(max)) return { ticks: [0, 1], min: 0, max: 1 }
  if (min === max) {
    // A flat series still needs a readable axis rather than a zero-height plot.
    const pad = Math.abs(min) || 1
    min -= pad
    max += pad
  }
  const step = niceStep((max - min) / Math.max(1, targetTicks))
  const niceMin = Math.floor(min / step) * step
  const niceMax = Math.ceil(max / step) * step
  const ticks: number[] = []
  // Accumulate in integer multiples: repeated addition of a float step drifts
  // and produces ticks like 0.30000000000000004.
  for (let i = 0; niceMin + i * step <= niceMax + step / 1000; i += 1) {
    ticks.push(Number((niceMin + i * step).toPrecision(12)))
  }
  return { ticks, min: niceMin, max: niceMax }
}

const compact = new Intl.NumberFormat('de-CH', { maximumFractionDigits: 2 })

export function formatNumber(value: number): string {
  if (!Number.isFinite(value)) return '—'
  if (Math.abs(value) >= 1_000_000) return `${compact.format(value / 1_000_000)} Mio.`
  return compact.format(value)
}

/** Shorten a label for an axis tick without cutting mid-word where avoidable. */
export function truncateLabel(label: string, max = 18): string {
  if (label.length <= max) return label
  return `${label.slice(0, max - 1)}…`
}

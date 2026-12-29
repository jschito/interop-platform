import axios from 'axios'

/**
 * Same-origin client. The session lives in an HttpOnly cookie, so there is no
 * token to store in JS — `withCredentials` is what makes it travel.
 */
export const api = axios.create({
  baseURL: '/api/v1',
  withCredentials: true,
})

// A session can expire mid-visit (the JWT lasts 12 h) or be revoked by a
// password change. Without this, every polling panel would just keep getting
// 401s and show a frozen state. AuthProvider registers a handler that clears the
// user, which sends the router back to the login page.
type UnauthorizedHandler = () => void
let onUnauthorized: UnauthorizedHandler | null = null

export function setUnauthorizedHandler(handler: UnauthorizedHandler | null): void {
  onUnauthorized = handler
}

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error?.response?.status
    const url: string = error?.config?.url ?? ''
    // /auth/me answering 401 is the normal "not logged in" probe on load, and a
    // failed /auth/login is the user's own bad password — neither is a dropped
    // session, so they must not trigger a redirect.
    const isAuthProbe = url.includes('/auth/me') || url.includes('/auth/login')
    if (status === 401 && !isAuthProbe) {
      onUnauthorized?.()
    }
    return Promise.reject(error)
  },
)

export type User = {
  id: string
  email: string
  display_name: string
  role: 'admin' | 'instructor' | 'student'
  /** Whether the account has accepted the terms of use in their current version. */
  terms_accepted: boolean
  terms_version: string
  /** 'local': one person on their own computer, no sign-in. 'course': accounts and seats. */
  mode: 'local' | 'course'
}

export type Course = {
  id: string
  code: string
  title: string
  description: string
  seat_count: number
  seat_pad: number
  schema_suffixes: string[]
  starts_on: string
  ends_on: string
  grace_days: number
  is_open: boolean
  has_enrollment_key: boolean
  seats_claimed: number
  created_at: string
}

export type Seat = {
  id: string
  seat_no: number
  db_role: string
  claimed_by_email: string | null
  claimed_at: string | null
}

export type SeatCredentials = {
  db_role: string
  db_password: string
  host: string
  port: number
  database: string
  sslmode: string
  schemas: string[]
  psql_command: string
  connection_uri: string
}

export type Job = {
  id: string
  kind: string
  status: 'queued' | 'running' | 'succeeded' | 'failed' | 'cancelled'
  params: Record<string, unknown>
  log: string
  error: string | null
  output_path: string | null
  created_at: string
  started_at: string | null
  finished_at: string | null
}

export type Upload = {
  id: string
  original_name: string
  size_bytes: number
  created_at: string
}

export type Material = {
  key: string
  name: string
  size_bytes: number
  kind: string
}

/** A federal inventory of the exercises, and what this instance has of it. */
export type FederalDataset = {
  key: 'kgs' | 'isos'
  model: string
  title_de: string
  title_en: string
  owner_de: string
  owner_en: string
  download_url: string
  terms_url: string
  installed: {
    inventory_key: string
    catalogue_key: string
    inventory_file?: string
    published_at?: string | null
    installed_at?: string
    validation_errors?: number | null
  } | null
  running_job: string | null
}

export type Layer = {
  schema_name: string
  table_name: string
  geometry_column: string | null
  geometry_type: string | null
  srid: number | null
  row_count_estimate: number
}

export type OutputFormat = { code: string; label: string; ext: string }

/** ilivalidator run. `ok` stays null while the job is queued or running. */
export type ValidationSummary = {
  job_id: string
  status: Job['status']
  file_name: string
  ok: boolean | null
  error_count: number
  warning_count: number
  info_count: number
  tool_version: string
  model_names: string[]
  created_at: string
  finished_at: string | null
}

export type ValidationFinding = {
  seq: number
  message: string
  object_tid: string | null
  class_name: string | null
  source_file: string | null
  line_no: number | null
}

/** One kind of problem, however often it occurs in the file. */
export type ValidationGroup = {
  severity: 'error' | 'warning' | 'info'
  group_key: string
  sample_message: string
  hint_title: string | null
  hint_md: string | null
  count: number
  findings: ValidationFinding[]
}

export type ValidationReport = {
  summary: ValidationSummary
  groups: ValidationGroup[]
}

export type ValidationOverviewRow = {
  job_id: string
  email: string
  display_name: string
  db_role: string | null
  course_code: string | null
  status: Job['status']
  ok: boolean | null
  error_count: number
  warning_count: number
  file_name: string
  created_at: string
}

/** One cell of a SPARQL result: an IRI, a literal (maybe typed/tagged) or a blank node. */
export type SparqlTerm = {
  type: string
  value: string
  datatype?: string
  'xml:lang'?: string
}

/** SPARQL 1.1 Query Results JSON — the shape both the Wikidata and local endpoints return. */
export type SparqlResults = {
  head: { vars?: string[] }
  results?: { bindings: Array<Record<string, SparqlTerm>> }
  /** ASK queries return a boolean instead of bindings. */
  boolean?: boolean
  /** Set by the local endpoint when it capped the row count. */
  truncated?: boolean
}

export type CookieCategory = {
  key: string
  required: boolean
  label_de: string
  label_en: string
  description_de: string
  description_en: string
}

/** Turns an axios error into the message the API actually sent. */
export function errorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail) && detail.length > 0) {
      return detail.map((d: { msg?: string }) => d.msg ?? String(d)).join('; ')
    }
    return error.message
  }
  return error instanceof Error ? error.message : String(error)
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

/** Whether the course database may be reached from outside today (public endpoint). */
export type DbAccess = {
  open: boolean
  open_since: string | null
  open_until: string | null
  next_opening: string | null
  today: string
  timezone: string
}

/**
 * A calendar day ("2027-02-14") in the reader's language. Parsed as a local date
 * on purpose: `new Date('2027-02-14')` is midnight UTC, which west of Greenwich
 * is still the previous day.
 */
export function formatDay(iso: string, locale: string): string {
  const [year, month, day] = iso.split('-').map(Number)
  return new Date(year, month - 1, day).toLocaleDateString(locale, {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  })
}

/** "2027-02-14" plus n days, as the same kind of string. */
export function addDays(iso: string, days: number): string {
  const [year, month, day] = iso.split('-').map(Number)
  return new Date(Date.UTC(year, month - 1, day + days)).toISOString().slice(0, 10)
}

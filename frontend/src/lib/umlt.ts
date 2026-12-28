/**
 * The diagram editor's side of UMLT.
 *
 * The editor does not write UMLT. It holds a `MappingState` — the syntax tree
 * of a transformation model, as the API hands it out — and changes that. The
 * text and the XMI shown beside the diagram are printed by the server from the
 * same tree (`POST /transform/check`), which is what keeps the three
 * representations of a mapping from drifting apart.
 *
 * Everything in this file is a pure function from one state to the next.
 */

import { api } from './api'

// ------------------------------------------------------------------ models

export type TypeInfo = {
  kind: string
  label?: string
  domain?: string
  values?: string[]
  unit?: string | null
  max_length?: number | null
  min?: string | null
  max?: string | null
  /** structure or BAG of structures: the structure's qualified name */
  struct?: string
  /** a multilingual text (CHBase), read as text */
  multilingual?: boolean
}

export type AttributeInfo = {
  name: string
  qname: string
  mandatory: boolean
  type: TypeInfo
  /** set when the attribute is inherited: the class that defines it */
  inherited_from?: string
}

export type RoleInfo = {
  name: string
  qname: string
  association: string
  target: string
  min: number
  max: number | null
  via: string
}

export type ClassInfo = {
  qname: string
  name: string
  topic: string
  kind: 'class' | 'structure'
  abstract: boolean
  /** the class this one extends, and every class that extends it */
  extends?: string | null
  subclasses?: string[]
  attributes: AttributeInfo[]
  roles: RoleInfo[]
  unsupported: string[]
}

export type ModelInfo = {
  name: string
  ili_version: string
  version: string
  issuer: string
  classes: ClassInfo[]
}

export type ValidationVerdict = {
  ran: boolean
  ok: boolean | null
  errors: number
  warnings: number
  tool_version: string
  findings: {
    severity: 'error' | 'warning'
    message: string
    count: number
    class_name: string | null
    examples: string[]
  }[]
}

export type SetupInfo = {
  id: string
  endpoint: string
  source: ModelInfo
  target: ModelInfo
  setup: {
    source_model: string
    target_model: string
    srs_code: number
    source_validation: ValidationVerdict
    source_counts: { cls: string; name: string; objects: number }[]
    files: string[]
  }
}

// ----------------------------------------------------------------- mapping

export type PinState = { name: string; cls: string | null; cardinality: string | null; where?: string | null }
export type ValueMapState = { name: string; entries: { key: string; value: string }[] }
export type AssignmentState = { target: string; expr: string }

export type ActionState = {
  name: string
  inputs: string[]
  outputs: string[]
  maps: ValueMapState[]
  variables: { name: string; type: string }[]
  assignments: AssignmentState[]
}

export type VirtualAssociationState = {
  name: string
  roles: { name: string; pin: string; kind: string; cardinality: string | null }[]
  where: string
}

export type MappingState = {
  name: string
  language: string | null
  issuer: string | null
  version: string | null
  imports: string[]
  topic: string
  activity: string
  transformation: string
  inputs: PinState[]
  outputs: PinState[]
  virtual_associations: VirtualAssociationState[]
  maps: ValueMapState[]
  actions: ActionState[]
}

export type Diagnostic = {
  severity: 'error' | 'warning' | 'info'
  code: string
  message: string
  action: string | null
  target: string | null
  line: number
}

export type Coverage = {
  target: {
    cls: string
    name: string
    produced: boolean
    attributes: { name: string; mandatory: boolean; assigned: boolean; label?: string }[]
    roles: { name: string; target: string; mandatory: boolean; assigned: boolean }[]
  }[]
  source: {
    cls: string
    name: string
    used: boolean
    attributes: { name: string; used: boolean; label?: string }[]
    roles: { name: string; target: string; used: boolean }[]
  }[]
  summary: {
    target_classes: number
    target_classes_produced: number
    target_mandatory_missing: number
    source_attributes: number
    source_attributes_unread: number
  }
}

export type CheckResult = {
  ok: boolean
  syntax_error: boolean
  diagnostics: Diagnostic[]
  coverage: Coverage | null
  umlt: string | null
  mapping: MappingState | null
  graphical: boolean
  xmi: string | null
  do_transform: string | null
}

export type FunctionInfo = {
  name: string
  aliases: string[]
  origin: 'literature' | 'lecture' | 'platform'
  signature: string
  result: string
  doc_en: string
  doc_de: string
}

export type ExampleInfo = {
  key: string
  title_en: string
  title_de: string
  description_en: string
  description_de: string
  source_model: string
  target_model: string
  source_data: string
  srs_code: number
  staff_only: boolean
  /** The mapping is the solution of an exercise (labelled as such). */
  solution?: boolean
  has_mapping: boolean
}

export type TransformReport = {
  id: string
  name: string
  mapping_model: string
  setup_job_id: string
  source_model: string
  target_model: string
  srs_code: number
  transfer_file: string
  wfs_endpoint: string
  files: string[]
  validation: ValidationVerdict
  source_validation: ValidationVerdict | null
  coverage: Coverage
  diagnostics: Diagnostic[]
  actions: {
    name: string
    driving: string
    inputs: { pin: string; cls: string; kind: string; via: string | null }[]
    runs: number
    dropped: number
    created: Record<string, number>
  }[]
  source: { cls: string; name: string; objects: number; used: number; read: boolean }[]
  target: {
    cls: string
    name: string
    objects: number
    attributes: { name: string; mandatory: boolean; filled: number }[]
  }[]
  links: { association: string; cls: string; role: string; how: string; count: number }[]
  problems: {
    action: string | null
    target: string | null
    code: string
    message: string
    count: number
    examples: string[]
  }[]
  lineage: { cls: string; tid: string; action: string; sources: { cls: string; tid: string }[] }[]
  lineage_truncated: boolean
  totals: {
    source_objects: number
    source_objects_unused: number
    target_objects: number
    problem_kinds: number
  }
}

// ------------------------------------------------------------ construction

const GEOMETRY = new Set([
  'coord', 'multicoord', 'polyline', 'multipolyline', 'surface', 'multisurface', 'area', 'multiarea',
])
const FAMILY: Record<string, string> = {
  coord: 'point', multicoord: 'point', polyline: 'line', multipolyline: 'line',
  surface: 'surface', multisurface: 'surface', area: 'surface', multiarea: 'surface',
}

export function isGeometry(kind: string): boolean {
  return GEOMETRY.has(kind)
}

function identifier(raw: string): string {
  const cleaned = raw.replace(/[^A-Za-z0-9_]/g, '_')
  return /^[A-Za-z_]/.test(cleaned) ? cleaned : `x${cleaned}`
}

function unique(base: string, taken: Set<string>): string {
  let name = base
  for (let n = 2; taken.has(name); n += 1) name = `${base}${n}`
  return name
}

function allNames(state: MappingState): Set<string> {
  return new Set([
    ...state.inputs.map((p) => p.name),
    ...state.outputs.map((p) => p.name),
    ...state.actions.map((a) => a.name),
    ...state.maps.map((m) => m.name),
  ])
}

export function emptyMapping(source: ModelInfo, target: ModelInfo): MappingState {
  const name = identifier(`${source.name}_to_${target.name}`)
  return {
    name,
    language: 'en',
    issuer: null,
    version: new Date().toISOString().slice(0, 10),
    imports: [source.name, target.name],
    topic: name,
    activity: 'TrafoActivity',
    transformation: 'Trafo',
    inputs: [],
    outputs: [],
    virtual_associations: [],
    maps: [],
    actions: [],
  }
}

export function findClass(model: ModelInfo, qname: string | null): ClassInfo | undefined {
  return model.classes.find((c) => c.qname === qname)
}

/** The output pin of a target class, creating the pin and an action for it. */
export function ensureOutput(state: MappingState, cls: ClassInfo): { state: MappingState; pin: string; action: string } {
  const existing = state.outputs.find((p) => p.cls === cls.qname)
  if (existing) {
    const owner = state.actions.find((a) => a.outputs.includes(existing.name))
    if (owner) return { state, pin: existing.name, action: owner.name }
  }
  const taken = allNames(state)
  const pin = existing?.name ?? unique(identifier(cls.name), taken)
  taken.add(pin)
  const action = unique(identifier(`${cls.name}Trafo`), taken)
  return {
    pin,
    action,
    state: {
      ...state,
      outputs: existing ? state.outputs : [...state.outputs, { name: pin, cls: cls.qname, cardinality: null }],
      actions: [
        ...state.actions,
        { name: action, inputs: [], outputs: [pin], maps: [], variables: [], assignments: [] },
      ],
    },
  }
}

/** The input pin of a source class, creating it if the class is not a pin yet. */
export function ensureInput(state: MappingState, cls: ClassInfo): { state: MappingState; pin: string } {
  const existing = state.inputs.find((p) => p.cls === cls.qname)
  if (existing) return { state, pin: existing.name }
  // Source and target classes may share a name (Building/Building); a pin name
  // may be used once only, whichever side it is on.
  const pin = unique(identifier(cls.name), allNames(state))
  return {
    pin,
    state: { ...state, inputs: [...state.inputs, { name: pin, cls: cls.qname, cardinality: null, where: null }] },
  }
}

function updateAction(state: MappingState, name: string, change: (a: ActionState) => ActionState): MappingState {
  return { ...state, actions: state.actions.map((a) => (a.name === name ? change(a) : a)) }
}

/**
 * Whether an action uses a pin only as a whole — as the boundary lines handed
 * to areabuilder — and never reads a single object from it.
 */
function extentOnly(action: ActionState, pin: string): boolean {
  // A pin name is an identifier, so it needs no escaping inside a pattern.
  const asExtent = new RegExp(String.raw`areabuilder\s*\(\s*${pin}\s*->\s*[A-Za-z0-9_]+`, 'gi')
  const any = new RegExp(String.raw`(^|[^A-Za-z0-9_])${pin}\s*->`, 'g')
  let total = 0
  let extent = 0
  for (const rule of action.assignments) {
    total += (rule.expr.match(any) ?? []).length
    extent += (rule.expr.match(asExtent) ?? []).length
  }
  return total > 0 && total === extent
}

/**
 * Set a rule, and make every pin it reads an input of the action.
 *
 * The first input drives the action (one run per object), so a pin that is
 * only ever used as an extent is kept behind the others: boundary lines
 * connected first must not end up deciding how often the action runs.
 */
export function setAssignment(state: MappingState, action: string, target: string, expr: string): MappingState {
  const known = new Set(state.inputs.map((p) => p.name))
  return updateAction(state, action, (a) => {
    const assignments = [...a.assignments.filter((x) => x.target !== target), { target, expr }]
    const added = referencedPins(expr).filter((p) => known.has(p) && !a.inputs.includes(p))
    const next = { ...a, assignments, inputs: [...a.inputs, ...added] }
    if (added.length === 0) return next
    const single = next.inputs.filter((p) => !extentOnly(next, p))
    const whole = next.inputs.filter((p) => extentOnly(next, p))
    return { ...next, inputs: [...single, ...whole] }
  })
}

export function removeAssignment(state: MappingState, action: string, target: string): MappingState {
  return prune(updateAction(state, action, (a) => ({
    ...a,
    assignments: a.assignments.filter((x) => x.target !== target),
  })))
}

/** The pins an expression reads, in order of appearance. */
export function referencedPins(expr: string): string[] {
  const found: string[] = []
  const withoutStrings = expr.replace(/"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'/g, '""')
  for (const match of withoutStrings.matchAll(/([A-Za-z_][A-Za-z0-9_]*)\s*->/g)) {
    if (!found.includes(match[1])) found.push(match[1])
  }
  return found
}

/** `pin->attribute` pairs an expression reads — what the diagram draws lines for. */
export function referencedPaths(expr: string): { pin: string; member: string }[] {
  const found: { pin: string; member: string }[] = []
  const withoutStrings = expr.replace(/"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'/g, '""')
  for (const match of withoutStrings.matchAll(/([A-Za-z_][A-Za-z0-9_]*)\s*->\s*([A-Za-z_][A-Za-z0-9_]*)/g)) {
    if (!found.some((f) => f.pin === match[1] && f.member === match[2])) {
      found.push({ pin: match[1], member: match[2] })
    }
  }
  return found
}

/**
 * Drop what nothing refers to any more: input pins no action reads, actions
 * without rules, output pins without an action. Keeps the text free of
 * leftovers after a rule is deleted in the diagram.
 */
export function prune(state: MappingState): MappingState {
  const actions = state.actions
    .map((a) => {
      const read = new Set(a.assignments.flatMap((x) => referencedPins(x.expr)))
      return { ...a, inputs: a.inputs.filter((p) => read.has(p)) }
    })
    .filter((a) => a.assignments.length > 0)
  const usedIn = new Set(actions.flatMap((a) => a.inputs))
  for (const va of state.virtual_associations) va.roles.forEach((r) => usedIn.add(r.pin))
  const usedOut = new Set(actions.flatMap((a) => a.outputs))
  return {
    ...state,
    actions,
    inputs: state.inputs.filter((p) => usedIn.has(p.name)),
    outputs: state.outputs.filter((p) => usedOut.has(p.name)),
  }
}

/** Make `pin` the first input of an action: the one it runs once per object of. */
export function setDriving(state: MappingState, action: string, pin: string): MappingState {
  return updateAction(state, action, (a) => ({
    ...a,
    inputs: [pin, ...a.inputs.filter((p) => p !== pin)],
  }))
}

/** Create two target classes in one run, so their objects belong together. */
export function mergeActions(state: MappingState, keep: string, absorb: string): MappingState {
  const from = state.actions.find((a) => a.name === absorb)
  if (!from || keep === absorb) return state
  const merged = updateAction(state, keep, (a) => ({
    ...a,
    inputs: [...a.inputs, ...from.inputs.filter((p) => !a.inputs.includes(p))],
    outputs: [...a.outputs, ...from.outputs.filter((p) => !a.outputs.includes(p))],
    maps: [...a.maps, ...from.maps],
    assignments: [...a.assignments, ...from.assignments],
  }))
  return { ...merged, actions: merged.actions.filter((a) => a.name !== absorb) }
}

/** Give one output of a shared action an action of its own again. */
export function splitAction(state: MappingState, action: string, pin: string): MappingState {
  const from = state.actions.find((a) => a.name === action)
  if (!from || from.outputs.length < 2) return state
  const mine = from.assignments.filter((x) => x.target.startsWith(`${pin}->`))
  const name = unique(identifier(`${pin}Trafo`), allNames(state))
  const read = new Set(mine.flatMap((x) => referencedPins(x.expr)))
  const next = updateAction(state, action, (a) => ({
    ...a,
    outputs: a.outputs.filter((p) => p !== pin),
    assignments: a.assignments.filter((x) => !x.target.startsWith(`${pin}->`)),
  }))
  return prune({
    ...next,
    actions: [
      ...next.actions,
      {
        name,
        // Keeps the original order, so the driving pin stays the driving pin.
        inputs: from.inputs.filter((p) => read.has(p)),
        outputs: [pin],
        maps: from.maps,
        variables: [],
        assignments: mine,
      },
    ],
  })
}

export function setWhere(state: MappingState, pin: string, where: string | null): MappingState {
  return { ...state, inputs: state.inputs.map((p) => (p.name === pin ? { ...p, where: where || null } : p)) }
}

export function upsertMap(state: MappingState, map: ValueMapState): MappingState {
  const exists = state.maps.some((m) => m.name === map.name)
  return { ...state, maps: exists ? state.maps.map((m) => (m.name === map.name ? map : m)) : [...state.maps, map] }
}

// ------------------------------------------------------- suggesting a rule

export type Suggestion = { expr: string; map?: ValueMapState; needsAttention: boolean }

/**
 * What connecting a source attribute to a target attribute most likely means.
 *
 * A straight copy where the types agree. Where they do not, the rule a person
 * would write next anyway: a value map between two enumerations, areabuilder
 * for boundary lines into a surface, a date parser for text into a date. The
 * suggestion is a starting point the user edits, never a silent conversion.
 */
export function suggestRule(
  state: MappingState,
  sourcePin: string,
  source: AttributeInfo,
  target: AttributeInfo,
  drivingPoint: string | null,
): Suggestion {
  const path = `${sourcePin}->${source.name}`
  const from = source.type.kind
  const to = target.type.kind

  if (to === 'enum') {
    const wanted = target.type.values ?? []
    const given = from === 'enum' ? (source.type.values ?? []) : []
    const same = from === 'enum' && given.every((v) => wanted.includes(v))
    if (!same) {
      const name = unique(identifier(`${target.name}Map`), allNames(state))
      return {
        expr: `ValueMapper.map(${path}, ${name})`,
        // Values that exist on both sides are pre-filled; the rest is the
        // actual modelling decision and is left open on purpose.
        map: { name, entries: given.map((v) => ({ key: v, value: wanted.includes(v) ? v : '' })) },
        needsAttention: true,
      }
    }
  }
  if (FAMILY[to] === 'surface' && FAMILY[from] === 'line') {
    return {
      expr: drivingPoint ? `Topo.areabuilder(${path}, ${drivingPoint})` : `Topo.areabuilder(${path})`,
      needsAttention: !drivingPoint,
    }
  }
  if (FAMILY[to] === 'point' && FAMILY[from] === 'surface') {
    return { expr: `Geometry.centroid(${path})`, needsAttention: false }
  }
  if (FAMILY[to] === 'line' && FAMILY[from] === 'surface') {
    return { expr: `Geometry.boundary(${path})`, needsAttention: false }
  }
  if (to === 'date' && from !== 'date') {
    return { expr: `Date.toXmlDate(${path}, "YYYYMMDD")`, needsAttention: true }
  }
  if (to === 'numeric' && from === 'numeric') {
    const a = source.type.unit
    const b = target.type.unit
    if (a && b && a.toLowerCase() !== b.toLowerCase()) {
      return { expr: `convertUnit(${path})`, needsAttention: false }
    }
  }
  return { expr: path, needsAttention: false }
}

// ------------------------------------------------------------------ service

/** A server-given absolute address as a path this page can request. */
export function apiPath(endpoint: string): string {
  try {
    return new URL(endpoint).pathname.replace(/^\/api\/v1/, '')
  } catch {
    return endpoint
  }
}

/** The same address as the user would type it against this installation. */
export function displayUrl(endpoint: string, query = ''): string {
  try {
    return `${window.location.origin}${new URL(endpoint).pathname}${query}`
  } catch {
    return endpoint + query
  }
}

export type ServiceReply = { status: number; contentType: string; body: string }

/** A request to the service, answered as text whatever the status — an
 * ExceptionReport is an answer worth reading, not a failure to hide. */
export async function serviceRequest(
  path: string,
  options: { method?: 'GET' | 'POST'; body?: string } = {},
): Promise<ServiceReply & { jobId: string | null }> {
  const response = await api.request<string>({
    url: path,
    method: options.method ?? 'GET',
    data: options.body,
    headers: options.body ? { 'Content-Type': 'text/xml' } : undefined,
    responseType: 'text',
    transformResponse: (data) => data,
    validateStatus: (status) => status < 500 && status !== 401,
  })
  return {
    status: response.status,
    contentType: String(response.headers['content-type'] ?? ''),
    body: typeof response.data === 'string' ? response.data : JSON.stringify(response.data),
    jobId: (response.headers['x-job-id'] as string | undefined) ?? null,
  }
}

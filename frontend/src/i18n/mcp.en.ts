import type { McpMessages } from './mcp.de'

export const mcpEn: McpMessages = {
  title: 'MCP access (GeoAI)',
  intro:
    'The MCP server **geo-kurs** gives a language model tools over the course data: the ' +
    'knowledge graph (SPARQL), PostGIS (read-only), fixed geo operations in LV95 and the ' +
    'water bodies from swisstopo. Your chat program signs in with a personal token — ' +
    'not with your password.',
  disabled: 'The MCP server is not set up on this instance yet.',
  endpoint: 'Server address (Streamable HTTP)',
  tools: 'Tools',
  toolList: [
    '`kulturgueter_suchen` – KGS objects via the knowledge graph',
    '`wissensgraph_abfragen` – your own SPARQL query (Ontop or triple store)',
    '`postgis_lesen` – SELECT on the course data, read-only',
    '`geo_operation` – buffer, intersection, distance, area … in LV95',
    '`gewaesser_im_ausschnitt` – water bodies from swissTLM3D (model solution for module 6)',
    '`quelle_anzeigen`, `quellen_auflisten` – look at stored results',
  ],
  newToken: 'New token',
  name: 'Label',
  namePlaceholder: 'e.g. Open WebUI course',
  days: 'Valid (days)',
  create: 'Create token',
  createdTitle: 'Your new token',
  createdHint:
    'Copy it now. It is shown **this one time only**; only a check value is stored. Whoever has ' +
    'the token can call the tools in your name — treat it like a password.',
  copy: 'Copy',
  copied: 'Copied',
  yourTokens: 'Your tokens',
  none: 'No token yet.',
  colName: 'Label',
  colPrefix: 'Starts with',
  colExpires: 'Valid until',
  colUsed: 'Last used',
  colState: 'State',
  active: 'valid',
  revoked: 'revoked',
  expired: 'expired',
  never: 'never',
  revoke: 'Revoke',
  revokeConfirm: 'Revoke the token? Programs using it lose access (within a minute at most).',
  limits: (maxActive: number, maxDays: number) =>
    `At most ${maxActive} valid tokens, each for at most ${maxDays} days. A token works for the ` +
    'MCP server only, not for this website. 600 requests per hour are possible.',
  setupTitle: 'Set-up',
  setupHint:
    'Replace `gk_…` with your token. The token belongs in the program\'s settings, not in a file ' +
    'you pass on.',
  clients: {
    openwebui: 'Open WebUI',
    openwebuiText:
      'Settings → External tools → Add connection: type **MCP (Streamable HTTP)**, URL as above, ' +
      'authentication **Bearer** with the token.',
    claudeCode: 'Claude Code (terminal)',
    desktop: 'Claude Desktop and others (via mcp-remote)',
    vscode: 'VS Code / Cursor (mcp.json)',
  },
}

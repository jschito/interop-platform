/**
 * Texte der Seite «MCP-Zugang»: persönliche Tokens für den MCP-Server «geo-kurs»
 * (ARCHITECTURE.md §5.6). Eigene Datei wie transform/mddtwr, damit die Seite
 * ihre Texte mitbringt und de.ts nur den Menüeintrag kennt.
 */
export const mcpDe = {
  title: 'MCP-Zugang (GeoAI)',
  intro:
    'Der MCP-Server **geo-kurs** gibt einem Sprachmodell Werkzeuge über die Kursdaten: den ' +
    'Wissensgraphen (SPARQL), PostGIS (nur lesend), festgelegte Geo-Operationen in LV95 und die ' +
    'Gewässer von swisstopo. Ihr Chat-Programm meldet sich mit einem persönlichen Token an — ' +
    'nicht mit Ihrem Passwort.',
  disabled: 'Der MCP-Server ist auf dieser Instanz noch nicht eingerichtet.',
  endpoint: 'Adresse des Servers (Streamable HTTP)',
  tools: 'Werkzeuge',
  toolList: [
    '`kulturgueter_suchen` – KGS-Objekte über den Wissensgraphen',
    '`wissensgraph_abfragen` – eigene SPARQL-Abfrage (Ontop oder Triplestore)',
    '`postgis_lesen` – SELECT auf die Kursdaten, nur lesend',
    '`geo_operation` – Puffer, Schnitt, Distanz, Fläche … in LV95',
    '`gewaesser_im_ausschnitt` – Gewässer aus swissTLM3D (Musterlösung zu Modul 6)',
    '`quelle_anzeigen`, `quellen_auflisten` – abgelegte Ergebnisse ansehen',
  ],
  newToken: 'Neues Token',
  name: 'Bezeichnung',
  namePlaceholder: 'z. B. Open WebUI Kurs',
  days: 'Gültig (Tage)',
  create: 'Token erstellen',
  createdTitle: 'Ihr neues Token',
  createdHint:
    'Kopieren Sie es jetzt. Es wird **nur dieses eine Mal** angezeigt; gespeichert ist nur ein ' +
    'Prüfwert. Wer das Token hat, kann die Werkzeuge in Ihrem Namen aufrufen – behandeln Sie es ' +
    'wie ein Passwort.',
  copy: 'Kopieren',
  copied: 'Kopiert',
  yourTokens: 'Ihre Tokens',
  none: 'Noch kein Token.',
  colName: 'Bezeichnung',
  colPrefix: 'Beginnt mit',
  colExpires: 'Gültig bis',
  colUsed: 'Zuletzt benutzt',
  colState: 'Status',
  active: 'gültig',
  revoked: 'widerrufen',
  expired: 'abgelaufen',
  never: 'nie',
  revoke: 'Widerrufen',
  revokeConfirm: 'Token widerrufen? Programme, die es benutzen, verlieren den Zugang (spätestens nach einer Minute).',
  limits: (maxActive: number, maxDays: number) =>
    `Höchstens ${maxActive} gültige Tokens, je höchstens ${maxDays} Tage. Ein Token gilt nur für den ` +
    'MCP-Server, nicht für diese Website. Pro Stunde sind 600 Anfragen möglich.',
  setupTitle: 'Einrichten',
  setupHint:
    'Ersetzen Sie `gk_…` durch Ihr Token. Das Token gehört in die Einstellungen des Programms, nicht in ' +
    'eine Datei, die Sie weitergeben.',
  clients: {
    openwebui: 'Open WebUI',
    openwebuiText:
      'Einstellungen → Externe Werkzeuge → Verbindung hinzufügen: Typ **MCP (Streamable HTTP)**, ' +
      'URL wie oben, Authentifizierung **Bearer** mit dem Token.',
    claudeCode: 'Claude Code (Terminal)',
    desktop: 'Claude Desktop und andere (über mcp-remote)',
    vscode: 'VS Code / Cursor (mcp.json)',
  },
}

export type McpMessages = typeof mcpDe

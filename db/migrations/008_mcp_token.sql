-- =====================================================================
--  Personal access tokens for the MCP service «geo-kurs»
--
--  A language-model client (Open WebUI, Claude, an IDE) cannot log in with a
--  password and a cookie; it sends a bearer token with every request. Each
--  participant creates their own on the page "MCP-Zugang" and pastes it into
--  the client. See docs/ARCHITECTURE.md §5.6.
--
--  Only a SHA-256 of the token is stored: the token is 32 random bytes, so a
--  fast hash is enough (nothing to brute-force), and a database dump does not
--  hand out working tokens. `prefix` is the first characters, shown in the
--  list so a participant can tell two tokens apart.
--
--  A token is good for the MCP service only (`scope`), never for the API
--  itself, and expires on its own. Revoking sets `revoked_at`; the row stays
--  for the audit trail until the account is deleted (ON DELETE CASCADE).
--
--  Numbered 008 because 007 is taken by the SQL playground's branch; the
--  runner applies files by name, so either can arrive first.
-- =====================================================================

CREATE TABLE IF NOT EXISTS api_token (
    id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id       uuid NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
    name          text NOT NULL CHECK (char_length(name) BETWEEN 1 AND 60),
    prefix        text NOT NULL,
    token_hash    text NOT NULL UNIQUE,
    scope         text NOT NULL DEFAULT 'mcp' CHECK (scope IN ('mcp')),
    created_at    timestamptz NOT NULL DEFAULT now(),
    expires_at    timestamptz NOT NULL,
    last_used_at  timestamptz,
    revoked_at    timestamptz
);

CREATE INDEX IF NOT EXISTS api_token_user_idx ON api_token (user_id);

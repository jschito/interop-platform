-- =====================================================================
--  Session revocation cut-off
--
--  Sessions are stateless JWTs (see app/security.py), so before this there
--  was no way to end one early: changing a password left every existing
--  token valid until it expired on its own, up to 12 hours later. A person
--  who noticed their session had been taken could not evict the attacker.
--
--  This column is that cut-off. current_user rejects any token issued
--  (`iat`) before it, and changing the password moves it to now() — which
--  invalidates every other session at once, while the caller's own session
--  is reissued in the same request so they stay signed in.
--
--  Defaulting to now() for existing rows leaves all current sessions valid;
--  the control only bites from the next password change onward.
-- =====================================================================

ALTER TABLE app_user
    ADD COLUMN IF NOT EXISTS sessions_valid_from timestamptz NOT NULL DEFAULT now();

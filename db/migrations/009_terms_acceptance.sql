-- =====================================================================
--  Acceptance of the terms of use
--
--  The terms of use (frontend: /nutzungsbedingungen) bind a participant only
--  if they were accepted, and the operator has to be able to show that: which
--  version, and when. Both are kept on the account.
--
--  `terms_version` is compared with TERMS_VERSION (backend settings). A NULL
--  or an older version means "not accepted yet": the frontend then asks before
--  it shows the application, and no seat can be claimed. Accounts that existed
--  before this migration start with NULL and are asked at their next visit.
--
--  The audit log carries a `user.terms_accept` entry for every acceptance, so
--  earlier versions stay traceable after a newer one overwrites the column.
-- =====================================================================

ALTER TABLE app_user
    ADD COLUMN IF NOT EXISTS terms_version     text,
    ADD COLUMN IF NOT EXISTS terms_accepted_at timestamptz;

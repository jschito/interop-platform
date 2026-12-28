-- =====================================================================
--  Grace period: 14 days -> 70 days
--
--  The autumn semester ends before Christmas, but the examination session
--  is in February. Fourteen days closed the accounts in early January —
--  exactly when revision starts. Seventy days carries a course that ends
--  before Christmas through to the exams.
--
--  Only the default for *new* courses changes. Existing courses keep the
--  grace period they were created with: their participants were told a
--  date, and silently moving it is not this migration's business.
-- =====================================================================

ALTER TABLE course ALTER COLUMN grace_days SET DEFAULT 70;

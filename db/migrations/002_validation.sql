-- =====================================================================
--  Validation module (ilivalidator)
--  Adds the 'ilivalidator' job kind and the tables that turn a raw tool
--  log into a report a participant can act on.
-- =====================================================================

-- The CHECK in 001 lists the kinds explicitly, so it has to be replaced
-- rather than extended. Named here so the next migration can find it.
ALTER TABLE job DROP CONSTRAINT IF EXISTS job_kind_check;
ALTER TABLE job ADD CONSTRAINT job_kind_check CHECK (kind IN (
    'ogr2ogr',
    'ili2pg_schemaimport',
    'ili2pg_import',
    'ili2pg_export',
    'ilivalidator'));

-- ------------------------------------------------------- validation_hint

-- Instructor-curated explanations, matched onto raw ilivalidator messages.
-- The tool says what is wrong in the language of the INTERLIS compiler; the
-- hint says what to do about it in the language of the exercise.
CREATE TABLE IF NOT EXISTS validation_hint (
    id            serial PRIMARY KEY,
    -- POSIX regular expression, matched case-insensitively against the raw
    -- message. Kept as data, not code, so hints can be added during a course.
    -- Unique: two hints for the same pattern would make "first match wins"
    -- depend on insertion order.
    match_pattern text NOT NULL UNIQUE,
    title         text NOT NULL DEFAULT '',
    hint_md       text NOT NULL,
    -- Lower sorts first; the first matching hint wins.
    sort          int  NOT NULL DEFAULT 100,
    is_active     boolean NOT NULL DEFAULT true,
    created_by    uuid REFERENCES app_user (id) ON DELETE SET NULL,
    created_at    timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS validation_hint_active_idx
    ON validation_hint (sort) WHERE is_active;

-- ----------------------------------------------------- validation_result

-- One row per finished validation job.
--
-- ilivalidator exits non-zero when the *data* is invalid. That is a job that
-- did its work, not a job that failed, so the outcome lives here instead of
-- in job.status — which stays reserved for "did the tool run at all".
CREATE TABLE IF NOT EXISTS validation_result (
    job_id        uuid PRIMARY KEY REFERENCES job (id) ON DELETE CASCADE,
    ok            boolean NOT NULL,
    error_count   int NOT NULL DEFAULT 0,
    warning_count int NOT NULL DEFAULT 0,
    info_count    int NOT NULL DEFAULT 0,
    tool_version  text NOT NULL DEFAULT '',
    -- Models ilivalidator reported having loaded, for the report header.
    model_names   text[] NOT NULL DEFAULT '{}',
    created_at    timestamptz NOT NULL DEFAULT now()
);

-- ---------------------------------------------------- validation_finding

CREATE TABLE IF NOT EXISTS validation_finding (
    job_id      uuid NOT NULL REFERENCES job (id) ON DELETE CASCADE,
    seq         int  NOT NULL,
    severity    text NOT NULL CHECK (severity IN ('error', 'warning', 'info')),
    message     text NOT NULL,
    -- Everything below is best-effort: ilivalidator's message layout varies by
    -- check, so a finding with only a message is normal and still useful.
    object_tid  text,
    class_name  text,
    source_file text,
    line_no     int,
    -- Messages that differ only in their concrete values share a group_key, so
    -- 200 findings collapse into "3 kinds of problem" in the report.
    group_key   text NOT NULL DEFAULT '',
    hint_id     int REFERENCES validation_hint (id) ON DELETE SET NULL,
    PRIMARY KEY (job_id, seq)
);

CREATE INDEX IF NOT EXISTS validation_finding_group_idx
    ON validation_finding (job_id, severity, group_key);

-- -------------------------------------------------------- starter hints

-- Seeded once. Instructors edit and extend these through the UI; the conflict
-- guard on match_pattern keeps a re-run or a manual replay from duplicating them.
INSERT INTO validation_hint (match_pattern, title, hint_md, sort) VALUES
    ('requires a value',
     'Pflichtattribut ohne Wert',
     'Das Modell deklariert dieses Attribut als **obligatorisch** (kein `OPTIONAL`). '
     'Entweder fehlt der Wert in der Transferdatei, oder er wurde beim Export als '
     'leerer String geschrieben. Prüfen Sie die Quelldaten — ein leeres Element ist '
     'für INTERLIS nicht dasselbe wie ein fehlendes Element.', 10),

    ('is not a member of the enumeration|not a valid enumeration',
     'Wert ausserhalb der Aufzählung',
     'Der Wert kommt in der `ENUMERATION` des Modells nicht vor. Häufigste Ursache: '
     'Gross-/Kleinschreibung oder ein Wert aus einer älteren Modellversion. Die '
     'gültigen Werte stehen im `.ili`-Modell bei der Attributdefinition.', 20),

    ('is out of range|is not a valid|does not match the format|wrong format',
     'Wert ausserhalb des Wertebereichs',
     'Der Wert verletzt den im Modell definierten Wertebereich oder das Format '
     '(z. B. `Objekt_Nr : MANDATORY 1 .. 89999`, `TEXT*20` oder ein Datumsformat). '
     'INTERLIS prüft Wertebereiche strikt — anders als die meisten GIS-Formate, in '
     'denen eine Zahl einfach eine Zahl ist.', 30),

    ('wrong number of values|has wrong number',
     'Falsche Anzahl Werte',
     'Das Attribut ist eine Menge mit vorgeschriebener Mächtigkeit, etwa '
     '`BAG {1..12} OF …`. Entweder fehlt der verlangte Mindesteintrag, oder es sind '
     'mehr Einträge vorhanden als erlaubt. Bei einer Konversion aus einem flachen '
     'Format geht die Mehrfachheit gerne verloren.', 35),

    ('should associate|associate \d+ to \d+ target',
     'Beziehung nicht korrekt besetzt',
     'Eine Beziehung (`ASSOCIATION`) verlangt eine bestimmte Anzahl Zielobjekte — '
     'z. B. `R5_KGSobj -<#> {1} KGS_Objekt`: jedes Bild gehört zu genau einem '
     'Objekt. Hier ist die Rolle nicht oder falsch besetzt. Auch das ist eine '
     'Modellregel und keine Konvention.', 45),

    ('target object|reference .* not found|unknown TID|dangling reference',
     'Verweis zeigt ins Leere',
     'Eine Beziehung verweist auf ein Objekt, das in der Transferdatei nicht '
     'vorkommt. Bei einem Inventar mit getrenntem Katalog heisst das meist: der '
     'Katalog wurde nicht (oder als anderes `DATASET`) importiert. Reihenfolge '
     'beachten — erst Katalog, dann Inventar.', 40),

    ('duplicate|not unique|already exists',
     'Eindeutigkeit verletzt',
     'Eine `UNIQUE`-Bedingung des Modells ist verletzt: derselbe Schlüssel kommt '
     'mehrfach vor. Beim Zusammenführen mehrerer Quellen entstehen solche Dubletten '
     'regelmässig — sie sind ein inhaltliches, kein technisches Problem.', 50),

    ('overlap|intersect|self.?intersect|invalid geometry|not simple',
     'Geometrie verletzt eine Topologie-Bedingung',
     'INTERLIS prüft Flächennetze (`AREA`) auf Überlappungen und Lücken sowie '
     'Linien auf Selbstüberschneidung. Solche Fehler überleben eine Konversion aus '
     'einem Format, das keine Topologie kennt (Shapefile, GeoJSON) fast immer.', 60),

    ('no model|model .* not found|cannot find model|ili file',
     'Modell nicht gefunden',
     'Das Modell konnte weder im Kursmaterial noch im INTERLIS-Modellrepository '
     'aufgelöst werden. Prüfen Sie die `MODEL`-Angabe im Kopf der Transferdatei — '
     'Name **und** Version müssen exakt zu einer vorhandenen `.ili`-Datei passen.', 70),

    ('constraint .* not true|mandatory constraint|CONSTRAINT',
     'Modell-Constraint verletzt',
     'Das Modell enthält eine ausformulierte Bedingung (`MANDATORY CONSTRAINT`), die '
     'diese Daten nicht erfüllen. Das ist der eigentliche Mehrwert eines '
     'konzeptionellen Modells: die Regel steht im Modell, nicht in einer '
     'Verarbeitungsvorschrift, und gilt deshalb für jede Lieferung.', 80),

    ('broken version chain',
     'Modellversion nicht eindeutig',
     'Im Modellrepository liegen mehrere Versionen desselben Modells, deren '
     'Versionskette nicht zusammenpasst; ilivalidator wählt eine und ignoriert die '
     'übrigen. Das ist kein Fehler in **Ihren** Daten, aber ein gutes Beispiel '
     'dafür, dass auch die Modellablage versioniert und gepflegt sein muss.', 90)
ON CONFLICT (match_pattern) DO NOTHING;

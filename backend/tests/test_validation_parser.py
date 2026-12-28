"""Tests for the ilivalidator log parser.

The parser is the only place where the platform decides what a participant is
told, so it is tested against realistic output rather than through the API. The
fixtures below are shaped like actual ilivalidator runs: a clean file, a file
with findings, and a run that died before reaching a verdict.
"""

from pathlib import Path

import pytest

from app.services.validation import Finding, detect_model, group_key, parse_log

CLEAN_LOG = """\
Info: ilivalidator-1.14.3
Info: java.version 17.0.9
Info: maximum memory 1024MB
Info: ili2c-5.3.1
Info: validate kulturgueter_2056.xtf...
Info: read file kulturgueter_2056.xtf
Info: models KGS_PBC_V2_2
Info: first validation pass...
Info: second validation pass...
Info: ...validation done
"""

ERROR_LOG = """\
Info: ilivalidator-1.14.3
Info: java.version 17.0.9
Info: validate kulturgueter_2056.xtf...
Info: models KGS_PBC_V2_2
Info: first validation pass...
Error: kulturgueter_2056.xtf:1043: KGS_PBC_V2_2.KGS.PBC_Objekt: tid o1043: Attribute Name requires a value
Error: kulturgueter_2056.xtf:1099: KGS_PBC_V2_2.KGS.PBC_Objekt: tid o1099: Attribute Name requires a value
Error: kulturgueter_2056.xtf:1200: KGS_PBC_V2_2.KGS.PBC_Objekt: tid o1200: Attribute Gemeinde requires a value
Warning: kulturgueter_2056.xtf:2210: KGS_PBC_V2_2.KGS.PBC_Objekt: tid o2210: value "Kat C" is not a member of the enumeration
Error: target object o9999 not found
Info: second validation pass...
Info: ...validation failed
"""

# The JVM died before ilivalidator printed a verdict — no "done", no "failed".
CRASHED_LOG = """\
Info: ilivalidator-1.14.3
Info: validate broken.xtf...
Exception in thread "main" java.lang.OutOfMemoryError: Java heap space
\tat ch.interlis.iox.impl.Reader.read(Reader.java:88)
"""

# Verbatim excerpt from the log the Bundesamt shipped with the KGS delivery
# (shared_data/KGS_2056/ilivalidator-2025-05-06.log). Everything
# else in this file is modelled on ilivalidator; this part *is* ilivalidator,
# so it is the fixture that keeps the parser honest about the real format.
REAL_LOG = """\
Info: ilivalidator-1.14.4-81646d01b5b2e5713e864e300c44c05e8c79b437
Info: ili2c-5.6.2-98609b0574483403389e1c914bc928155d59fdea
Info: java.version 21.0.4
Info: User <awe>
Info: maxMemory 8282112 KB
Info: dataFile <P:\\babs\\output\\xtf\\ID65.1_KGS_PBC_V2_2__20250506.xtf>
Info: modeldir <%ITF_DIR;http://models.interlis.ch/;%JAR_DIR/ilimodels>
Info: modelNames <KGS_PBC_V2_2>
Info: lookup model <KGS_PBC_V2_2> 2.3 in repository <http://models.interlis.ch/>
Warning: Folder C:\\Users\\awe\\apps\\ilivalidator-1.14.4\\ilimodels doesn't exist; ignored
Info: lookup model <GeometryCHLV95_V1> 2.3 in repository <http://models.interlis.ch/>
Info: lookup model <CHAdminCodes_V1> 2.3 in repository <http://models.geo.admin.ch/>
Info: validate target of role KGS_PBC_V2_2.KGS_Inventar.KGS_Objekt_KGS_PDF.R3_KGSobj...
Info: object count 17675 (structured elements 28403)
Info: P:\\babs\\output\\xtf\\ID65.1_KGS_PBC_V2_2__20250506.xtf: KGS_PBC_V2_2.KGS_Inventar BID=b002
Info:    8731 objects in CLASS KGS_PBC_V2_2.KGS_Inventar.KGS_Image
Info: ...validation done
Info: End date 2025-05-06 13:46 validation took 00h:00m:04s.0636ms
"""


# Captured from ilivalidator 1.15.0 in the worker image, run against
# shared_data/exercise_data/KGS_with_errors.xtf. Regenerate both together if the
# pinned version changes — the wording of these messages is what the hint
# patterns in db/migrations/002_validation.sql match on.
BROKEN_FIXTURE = Path(__file__).parent / 'fixtures' / 'ilivalidator_1_15_0_broken.log'


def _broken() -> str:
    return BROKEN_FIXTURE.read_text(encoding='utf-8', errors='replace')


def test_broken_fixture_reports_exactly_the_planted_errors():
    parsed = parse_log(_broken())
    assert parsed.ok is False
    # Six planted errors and nothing else: an exercise file that also fails for
    # reasons nobody intended teaches the wrong lesson.
    assert parsed.error_count == 6


def test_broken_fixture_extracts_line_and_tid():
    # Real 1.15.0 writes "line 44: Model.Topic.Class: tid X: message" — no
    # filename. An earlier version of this parser required one and silently
    # dropped every line number.
    parsed = parse_log(_broken())
    first = next(f for f in parsed.findings if f.object_tid == 'KGS_NR90002')
    assert first.line_no == 44
    assert first.class_name == 'KGS_PBC_V2_2.KGS_Inventar.KGS_Objekt'
    assert first.message == 'Attribute Beschreibung requires a value'


def test_broken_fixture_groups_the_repeated_error():
    parsed = parse_log(_broken())
    keys = [f.group_key for f in parsed.findings
            if f.message == 'Attribute Beschreibung requires a value']
    assert len(keys) == 2 and len(set(keys)) == 1


def test_broken_fixture_keeps_distinct_attributes_apart():
    # Beschreibung and Punktkoordinate both "require a value", but they are two
    # different fixes and must not collapse into one group.
    parsed = parse_log(_broken())
    missing = {f.group_key for f in parsed.findings if 'requires a value' in f.message}
    assert len(missing) == 2


def test_real_federal_log_is_valid():
    parsed = parse_log(REAL_LOG)
    assert parsed.ok is True
    assert parsed.error_count == 0


def test_real_log_version_excludes_the_build_hash():
    # The banner is "ilivalidator-1.14.4-81646d01…"; a report showing the git
    # hash as the version is noise.
    assert parse_log(REAL_LOG).tool_version == '1.14.4'


def test_real_log_reports_declared_model_not_the_dependency_tree():
    # modelNames says KGS_PBC_V2_2; the compiler additionally loads
    # GeometryCHLV95_V1, CHAdminCodes_V1 and more. The header must name the
    # first, not all of them.
    assert parse_log(REAL_LOG).model_names == ['KGS_PBC_V2_2']


def test_real_log_keeps_only_the_genuine_warning():
    # 15 Info lines of tool narration — object counts, model lookups, class
    # tallies, a Windows path with a colon in it — and exactly one line that
    # says something happened. Only that one may survive.
    parsed = parse_log(REAL_LOG)
    assert len(parsed.findings) == 1
    assert "doesn't exist" in parsed.findings[0].message
    assert parsed.findings[0].severity == 'warning'


# ------------------------------------------------------------------ clean


def test_clean_log_is_valid():
    parsed = parse_log(CLEAN_LOG)
    assert parsed.ok is True
    assert parsed.error_count == 0
    assert parsed.warning_count == 0


def test_clean_log_reports_tool_version_and_model():
    parsed = parse_log(CLEAN_LOG)
    assert parsed.tool_version == '1.14.3'
    assert 'KGS_PBC_V2_2' in parsed.model_names


def test_tool_chatter_does_not_become_findings():
    # "java.version", "maximum memory" and friends are noise; a report that
    # lists them buries the lines that matter.
    parsed = parse_log(CLEAN_LOG)
    assert parsed.findings == []


# ----------------------------------------------------------------- errors


def test_error_log_is_invalid_with_counts():
    parsed = parse_log(ERROR_LOG)
    assert parsed.ok is False
    assert parsed.error_count == 4
    assert parsed.warning_count == 1


def test_finding_is_decomposed_into_location_class_and_tid():
    parsed = parse_log(ERROR_LOG)
    first = parsed.findings[0]
    assert first.severity == 'error'
    assert first.source_file == 'kulturgueter_2056.xtf'
    assert first.line_no == 1043
    assert first.class_name == 'KGS_PBC_V2_2.KGS.PBC_Objekt'
    assert first.object_tid == 'o1043'
    assert first.message.endswith('Attribute Name requires a value')


def test_finding_without_location_still_survives():
    # "target object o9999 not found" carries no file, line or class. Dropping
    # it would hide a real error; it must arrive with its message intact.
    parsed = parse_log(ERROR_LOG)
    bare = [f for f in parsed.findings if 'target object' in f.message]
    assert len(bare) == 1
    assert bare[0].severity == 'error'
    assert bare[0].line_no is None


def test_same_problem_on_different_objects_shares_a_group_key():
    parsed = parse_log(ERROR_LOG)
    keys = {f.group_key for f in parsed.findings if 'requires a value' in f.message}
    # Two "Name" and one "Gemeinde": the attribute name differs, the shape does
    # not, so this collapses to one group per attribute — not one per object.
    assert len(keys) == 2


def test_group_key_ignores_values_but_not_wording():
    assert group_key('Attribute Name requires a value at 2600000.5') == group_key(
        'Attribute Name requires a value at 2700123.9'
    )
    assert group_key('Attribute Name requires a value') != group_key(
        'Attribute Name has a wrong value'
    )


# ---------------------------------------------------------------- crashes


def test_crashed_run_has_no_verdict():
    # ok is None, not False: "we do not know" must stay distinguishable from
    # "the data is invalid", because only the first is a job failure.
    parsed = parse_log(CRASHED_LOG)
    assert parsed.ok is None


def test_errors_without_a_verdict_line_count_as_invalid():
    parsed = parse_log('Error: something.xtf:1: Attribute X requires a value\n')
    assert parsed.ok is False


def test_wrapped_continuation_lines_attach_to_the_previous_finding():
    parsed = parse_log(
        'Error: a.xtf:5: Constraint not true\n'
        '    additional detail about the constraint\n'
    )
    assert len(parsed.findings) == 1
    assert 'additional detail' in parsed.findings[0].message


def test_empty_log_yields_nothing():
    parsed = parse_log('')
    assert parsed.findings == []
    assert parsed.ok is None


# ----------------------------------------------------------- model detect


def test_detect_model_from_xtf_header(tmp_path: Path):
    xtf = tmp_path / 'sample.xtf'
    xtf.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<TRANSFER xmlns="http://www.interlis.ch/INTERLIS2.3">\n'
        '<HEADERSECTION VERSION="2.3" SENDER="ili2gpkg">\n'
        '<MODELS><MODEL NAME="KGS_PBC_V2_2" VERSION="2020-05-14" URI="http://models.interlis.ch"/>'
        '</MODELS>\n</HEADERSECTION>\n',
        encoding='utf-8',
    )
    assert detect_model(xtf) == 'KGS_PBC_V2_2'


def test_detect_model_from_itf_header(tmp_path: Path):
    itf = tmp_path / 'sample.itf'
    itf.write_text('SCNT\n/ generated /\n//\nMOTR\nMTID INTERLIS1\nMODL DM01AVCH24D\n',
                   encoding='utf-8')
    assert detect_model(itf) == 'DM01AVCH24D'


def test_detect_model_returns_none_when_absent(tmp_path: Path):
    plain = tmp_path / 'notes.xml'
    plain.write_text('<root><note>no model here</note></root>', encoding='utf-8')
    assert detect_model(plain) is None


def test_detect_model_survives_a_binary_file(tmp_path: Path):
    # An upload with the right extension but the wrong content must not raise —
    # the answer is only a convenience for the form.
    blob = tmp_path / 'weird.xtf'
    blob.write_bytes(bytes(range(256)) * 8)
    assert detect_model(blob) is None


def test_detect_model_reads_only_the_header(tmp_path: Path):
    # A transfer file can be hundreds of megabytes; the peek must stay bounded.
    big = tmp_path / 'big.xtf'
    with big.open('w', encoding='utf-8') as fh:
        fh.write('<MODELS><MODEL NAME="ISOS_V2"/></MODELS>\n')
        fh.write('<x/>\n' * 200_000)
    assert detect_model(big) == 'ISOS_V2'


# ------------------------------------------------------------- structure


@pytest.mark.parametrize('severity_line,expected', [
    ('Error: a.xtf:1: boom', 'error'),
    ('Warning: a.xtf:1: careful', 'warning'),
    ('warning: a.xtf:1: lower case', 'warning'),
    ('Warn: a.xtf:1: short form', 'warning'),
])
def test_severity_prefixes(severity_line: str, expected: str):
    parsed = parse_log(severity_line + '\n')
    assert parsed.findings[0].severity == expected


def test_finding_dataclass_defaults():
    f = Finding(severity='error', message='x')
    assert f.object_tid is None and f.line_no is None and f.group_key == ''

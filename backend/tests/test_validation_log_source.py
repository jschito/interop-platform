"""Which text the report is built from.

The parser was never the problem: it reads the *complete* ilivalidator log
correctly and always has. What was wrong was the input handed to it. With
`--log` set, ilivalidator prints the first finding to stdout and sends the rest
to the file, so a report built from stdout showed a participant 1 of 6 errors
while every parser test stayed green.

These tests pin the input, not the parsing: the log file wins when it exists,
stdout is used only when it does not, and the two fixtures below are the real
output of the same run so the gap between them cannot quietly close.
"""

from pathlib import Path

from app.services.validation import complete_log_text, parse_log

FIXTURES = Path(__file__).parent / 'fixtures'
# The --log file: the complete record of the run.
BROKEN_LOG = FIXTURES / 'ilivalidator_1_15_0_broken.log'
# What the same run put on stdout: one error, then a pointer to the file.
BROKEN_STDOUT = FIXTURES / 'ilivalidator_1_15_0_broken_stdout.log'


def _text(path: Path) -> str:
    return path.read_text(encoding='utf-8', errors='replace')


def _stdout_lines() -> list[str]:
    return _text(BROKEN_STDOUT).splitlines(keepends=True)


# ---------------------------------------------------------- the regression


def test_stdout_alone_under_reports_the_planted_errors():
    """The bug, pinned. If this ever reports 6, the premise has changed and the
    rest of this module needs rereading."""
    assert parse_log(_text(BROKEN_STDOUT)).error_count == 1
    assert parse_log(_text(BROKEN_LOG)).error_count == 6


def test_log_file_is_preferred_over_stdout():
    chosen = complete_log_text(BROKEN_LOG, _stdout_lines())
    assert parse_log(chosen).error_count == 6


def test_report_from_the_chosen_text_keeps_the_grouping_lesson():
    # Six errors in five groups: the two missing Beschreibung values collapse
    # into one entry with count 2, which is the point the exercise makes.
    parsed = parse_log(complete_log_text(BROKEN_LOG, _stdout_lines()))
    errors = [f for f in parsed.findings if f.severity == 'error']
    assert len(errors) == 6
    assert len({f.group_key for f in errors}) == 5


# ------------------------------------------------------------- fallbacks


def test_stdout_is_used_when_no_log_path_was_given():
    assert complete_log_text(None, _stdout_lines()) == _text(BROKEN_STDOUT)


def test_stdout_is_used_when_the_log_file_is_missing(tmp_path: Path):
    # A JVM killed before it wrote the log: one finding beats none.
    missing = tmp_path / 'never-written.log'
    assert complete_log_text(missing, _stdout_lines()) == _text(BROKEN_STDOUT)


def test_stdout_is_used_when_the_log_file_is_empty(tmp_path: Path):
    empty = tmp_path / 'empty.log'
    empty.write_text('   \n', encoding='utf-8')
    assert complete_log_text(empty, _stdout_lines()) == _text(BROKEN_STDOUT)


def test_unreadable_log_file_falls_back_instead_of_raising(tmp_path: Path):
    # A directory where a file was expected: read_text raises OSError, and a
    # validation job must not die because of it.
    as_dir = tmp_path / 'validation.log'
    as_dir.mkdir()
    assert complete_log_text(as_dir, _stdout_lines()) == _text(BROKEN_STDOUT)


def test_no_log_and_no_stdout_yields_empty_text():
    assert complete_log_text(None, []) == ''

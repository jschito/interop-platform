"""Turning ilivalidator output into a report a participant can act on.

ilivalidator writes a flat log: one line per finding, prefixed with a severity,
with whatever context that particular check happens to know. There is no machine
format, so this module is deliberately *tolerant* — a line it cannot decompose
still becomes a finding with its message intact, because a message with no line
number is far more useful than a dropped finding.

Nothing here talks to the database, and the only filesystem access is reading a
file that was handed in by path — so the whole module is testable without a
stack.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

# ---------------------------------------------------------------- parsing

# "Error: ", "Warning: ", "Info: " — ilivalidator's own prefixes. Some builds
# emit them lower-cased or without the space, hence the tolerance.
_SEVERITY_RE = re.compile(r'^\s*(error|warning|warn|info)\s*:\s*(.*)$', re.IGNORECASE)

_SEVERITY_MAP = {'error': 'error', 'warning': 'warning', 'warn': 'warning', 'info': 'info'}

# Where a finding points. ilivalidator 1.15 writes "line 32: Model.Topic.Class:
# tid X: message" — the line number alone, with no filename, because the file is
# already named in the header. Older output and some checks carry the filename
# too, so both forms are accepted.
_LOCATION_RE = re.compile(
    r'^(?:(?P<file>[^\s:]+\.(?:xtf|itf|xml)):)?'
    r'(?:line\s+)?(?P<line>\d+)\s*:\s*(?P<rest>.*)$',
    re.IGNORECASE,
)

# A qualified INTERLIS name: at least Model.Something, optionally deeper.
_CLASS_RE = re.compile(r'^(?P<cls>[A-Za-z_][\w]*(?:\.[A-Za-z_][\w]*)+)\s*:\s*(?P<rest>.*)$')

# TIDs appear as "tid xyz", "TID xyz" or as a bare UUID in braces.
_TID_RE = re.compile(r'\btid\s+([^\s,;:]+)', re.IGNORECASE)
_BRACED_UUID_RE = re.compile(r'\{([0-9a-fA-F-]{8,})\}')

# Header lines worth keeping out of the findings list and in the summary instead.
#
# The real banner is "ilivalidator-1.15.0-27cd81fb0d0e…" — version *and* build
# hash. Only the version is useful in a report, so the hash is left behind.
_VERSION_RE = re.compile(r'\bilivalidator[- ](\d+(?:\.\d+)*)', re.IGNORECASE)

# "modelNames <KGS_PBC_V2_2>" — the models the file actually declares.
_MODEL_NAMES_RE = re.compile(r'\bmodelNames\s*<([^>]*)>', re.IGNORECASE)
# "lookup model <GeometryCHLV95_V1> 2.3 in repository <…>" — every model pulled
# in transitively. Useful as a fallback, but far too noisy as the headline.
_MODEL_RE = re.compile(r'\b(?:models?|modell?)\s+<?([A-Za-z_][\w]*(?:_V[\d_]+)?)>?', re.IGNORECASE)

# The tool's own verdict lines.
_FAILED_RE = re.compile(r'validation\s+failed|\.{3}failed', re.IGNORECASE)
_OK_RE = re.compile(r'validation\s+(?:done|successful|ok)|\.{3}done', re.IGNORECASE)

# Values that differ between otherwise identical findings. Blanking them out
# gives the group key that collapses "200 errors" into "3 kinds of problem".
_VOLATILE_RE = re.compile(
    r'''
      "[^"]*"            # quoted values
    | '[^']*'
    | <[^>]*>            # angle-bracketed object references
    | \{[^}]*\}          # braced TIDs
    | \b[A-Za-z]{0,4}\d{3,}\b   # object ids such as o1043 — differ per object
    | \b\d+(?:[.,]\d+)?\b       # bare numbers, including coordinates
    ''',
    re.VERBOSE,
)

# A TID that has already been lifted into its own field, at the head of what is
# left of the message. Repeating it in the text makes every finding unique and
# would defeat grouping.
_LEADING_TID_RE = re.compile(r'^tid\s+[^\s,;:]+\s*:\s*', re.IGNORECASE)


@dataclass
class Finding:
    severity: str
    message: str
    object_tid: str | None = None
    class_name: str | None = None
    source_file: str | None = None
    line_no: int | None = None
    group_key: str = ''


@dataclass
class ParsedLog:
    findings: list[Finding] = field(default_factory=list)
    tool_version: str = ''
    model_names: list[str] = field(default_factory=list)
    # None when the log contains no verdict line at all (crash, timeout, kill).
    ok: bool | None = None

    @property
    def error_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == 'error')

    @property
    def warning_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == 'warning')

    @property
    def info_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == 'info')


def group_key(message: str) -> str:
    """A stable identity for "the same kind of problem".

    Two findings that differ only in which object or coordinate they name must
    land in the same group, so every value-like token is replaced before the
    message is used as a key.
    """
    return ' '.join(_VOLATILE_RE.sub('#', message).split()).lower()[:200]


def _is_reportable_info(has_location: bool, has_class: bool) -> bool:
    """Is this Info line a finding, or is it the tool talking about itself?

    ilivalidator narrates its own run at Info level ("read file …", "models …",
    "…validation done"), and a configuration can also *downgrade* a real check
    to Info. The two are told apart by what the line points at: a finding names
    a file position or a model class, chatter names neither.
    """
    return has_location or has_class


def parse_log(text: str) -> ParsedLog:
    """Decompose a full ilivalidator run into findings plus a summary."""
    result = ParsedLog()
    # Models the file declares, as opposed to everything loaded transitively.
    declared: list[str] = []

    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue

        match = _SEVERITY_RE.match(line)
        if match is None:
            # Continuation of a wrapped message, or output from the JVM itself.
            # Attach it to the previous finding rather than losing it.
            if result.findings and line.startswith((' ', '\t')):
                prev = result.findings[-1]
                prev.message = f'{prev.message} {line.strip()}'.strip()
                prev.group_key = group_key(prev.message)
            continue

        severity = _SEVERITY_MAP[match.group(1).lower()]
        rest = match.group(2).strip()

        if severity == 'info':
            if not result.tool_version:
                version = _VERSION_RE.search(rest)
                if version:
                    result.tool_version = version.group(1)
            if _FAILED_RE.search(rest):
                result.ok = False
            elif _OK_RE.search(rest):
                # A later "failed" must win over an earlier "done".
                if result.ok is None:
                    result.ok = True
            names = _MODEL_NAMES_RE.search(rest)
            if names:
                for name in re.split(r'[;,]', names.group(1)):
                    if name.strip() and name.strip() not in declared:
                        declared.append(name.strip())
            else:
                for model in _MODEL_RE.findall(rest):
                    if model not in result.model_names and not model.isdigit():
                        result.model_names.append(model)

        source_file: str | None = None
        line_no: int | None = None
        class_name: str | None = None

        location = _LOCATION_RE.match(rest)
        if location:
            # The filename half is optional — "line 32:" carries no file.
            if location.group('file'):
                source_file = Path(location.group('file')).name
            line_no = int(location.group('line'))
            rest = location.group('rest').strip()

        klass = _CLASS_RE.match(rest)
        if klass:
            class_name = klass.group('cls')
            rest = klass.group('rest').strip()

        tid: str | None = None
        tid_match = _TID_RE.search(rest)
        if tid_match:
            tid = tid_match.group(1).strip('.,;:')
            # Now that it has its own field, drop it from the text.
            rest = _LEADING_TID_RE.sub('', rest).strip()
        else:
            braced = _BRACED_UUID_RE.search(rest)
            if braced:
                tid = braced.group(1)

        if not rest:
            continue

        if severity == 'info' and not _is_reportable_info(
            source_file is not None or line_no is not None, class_name is not None
        ):
            continue

        result.findings.append(
            Finding(
                severity=severity,
                message=rest[:2000],
                object_tid=tid[:200] if tid else None,
                class_name=class_name[:200] if class_name else None,
                source_file=source_file[:200] if source_file else None,
                line_no=line_no,
                group_key=group_key(rest),
            )
        )

    # What the file declares beats what the compiler dragged in behind it: a
    # report headed "KGS_PBC_V2_2" is readable, one headed with seven base
    # models is not.
    if declared:
        result.model_names = declared

    # No verdict line but errors present: treat as invalid rather than unknown.
    if result.ok is None and result.error_count:
        result.ok = False
    return result


# -------------------------------------------------------------- log source


def complete_log_text(log_path: Path | None, stdout_lines: list[str]) -> str:
    """The complete tool output, which is what a report must be parsed from.

    Given `--log`, ilivalidator writes only the *first* finding to stdout and
    sends the rest to the file, ending the console output with "see <log> for
    more validation results". Parsing stdout therefore under-reports: on the
    teaching fixture it found 1 of 6 errors, and the report told a participant
    their file had one problem when it had six.

    The file is the complete record, so it wins whenever it has content. stdout
    remains the fallback for a run that died before writing the log — no file
    then, and one finding beats none.
    """
    if log_path is not None:
        try:
            text = log_path.read_text(encoding='utf-8', errors='replace')
        except OSError:
            text = ''
        if text.strip():
            return text
    return ''.join(stdout_lines)


# ------------------------------------------------------------ model peek

# The MODEL name lives in the HEADERSECTION near the top of the file, either as
# an attribute of <MODEL> (XTF) or after the MODL keyword (ITF).
_XTF_MODEL_RE = re.compile(r'<MODEL\b[^>]*\bNAME\s*=\s*"([^"]+)"', re.IGNORECASE)
_XTF_MODELS_RE = re.compile(r'<MODELS?>(.*?)</MODELS?>', re.IGNORECASE | re.DOTALL)
_ITF_MODEL_RE = re.compile(r'^\s*MODL\s+(\S+)', re.IGNORECASE | re.MULTILINE)

# The header is at the start of the file; a transfer file can be hundreds of MB,
# so only the first chunk is ever read.
HEADER_BYTES = 64 * 1024


def detect_model(path: Path) -> str | None:
    """Best-effort read of the model name from a transfer file's header.

    Only a convenience for the upload form — ilivalidator resolves the model on
    its own, so a wrong or missing answer here changes nothing about the run.
    """
    try:
        with path.open('rb') as fh:
            head = fh.read(HEADER_BYTES)
    except OSError:
        return None

    text = head.decode('utf-8', errors='replace')

    models_block = _XTF_MODELS_RE.search(text)
    if models_block:
        name = _XTF_MODEL_RE.search(models_block.group(1))
        if name:
            return name.group(1)

    name = _XTF_MODEL_RE.search(text)
    if name:
        return name.group(1)

    itf = _ITF_MODEL_RE.search(text)
    if itf:
        return itf.group(1)

    return None

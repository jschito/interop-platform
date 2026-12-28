"""Two corrections to the class diagram that ili2py draws (page "Model diagram").

ili2py (pinned binary, see Dockerfile.worker) has two weaknesses for teaching:

* Without a model filter it draws the whole compiled tree, INTERLIS's own base
  classes included (ANYCLASS, METAOBJECT, the time systems ...). `declared_models`
  names the models the file itself declares, which become the default filter —
  never the models it imports.
* An attribute whose type is written inline (`geom: POLYLINE WITH ...`) has an
  anonymous type named TYPE in the metamodel, and ili2py prints that name.
  `name_anonymous_types` replaces it with what the type is (POLYLINE, SURFACE,
  COORD ...), read from the same IMD16 file by the model reader of the semantic
  transformation.
"""

from __future__ import annotations

import re
from pathlib import Path

from app.services.umlt.model import ModelSet

_COMMENTS = re.compile(r'/\*.*?\*/|!!.*?$', re.S | re.M)
_MODEL = re.compile(r'^\s*(?:CONTRACTED\s+|TYPE\s+|REFSYSTEM\s+|SYMBOLOGY\s+)?MODEL\s+([A-Za-z_][A-Za-z0-9_]*)', re.M)
_CLASS = re.compile(r'^\s*class\s+([A-Za-z0-9_]+)')
_TYPE_LINE = re.compile(r'^(\s*[+\-#~]?([A-Za-z_][A-Za-z0-9_]*)(?:\[[^\]]*\])?\s*:\s*)TYPE\s*$')


def declared_models(text: str) -> list[str]:
    """The models an .ili file declares itself (comments ignored), in file order."""
    names = _MODEL.findall(_COMMENTS.sub('', text))
    return list(dict.fromkeys(n for n in names if n != 'INTERLIS'))


def read_declared_models(path: Path) -> list[str]:
    raw = path.read_bytes()
    try:
        text = raw.decode('utf-8')
    except UnicodeDecodeError:
        text = raw.decode('latin-1')
    return declared_models(text)


def anonymous_type_labels(imd_path: Path, models: list[str]) -> dict[str, dict[str, str]]:
    """{mermaid class id: {attribute: type label}} for the given models."""
    model_set = ModelSet(imd_path)
    out: dict[str, dict[str, str]] = {}
    for name in models:
        if name not in model_set.model_names():
            continue
        for cls in model_set.describe(name)['classes']:
            labels = {a['name']: a['type'].get('label') or a['type'].get('kind', '')
                      for a in cls['attributes']}
            out[cls['qname'].replace('.', '_')] = labels
    return out


def name_anonymous_types(diagram: str, labels: dict[str, dict[str, str]]) -> tuple[str, int]:
    """Replace `attribute: TYPE` lines of a mermaid class diagram. Returns (text, count)."""
    lines = diagram.split('\n')
    current: dict[str, str] = {}
    count = 0
    for i, line in enumerate(lines):
        m = _CLASS.match(line)
        if m:
            current = labels.get(m.group(1), {})
            continue
        m = _TYPE_LINE.match(line)
        if m and current.get(m.group(2)) and current[m.group(2)] != 'TYPE':
            lines[i] = m.group(1) + current[m.group(2)]
            count += 1
    return '\n'.join(lines), count

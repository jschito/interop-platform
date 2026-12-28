"""The acknowledgements exist three times: German and English on the platform
(frontend/src/i18n/credits.*.ts) and as ACKNOWLEDGEMENTS.md in the repository.

People are named there, so the three must not drift apart: somebody added in one
language and forgotten in the other is somebody not thanked. These tests read
the files as text — the same way test_local_commands.py checks the i18n keys.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
I18N = ROOT / 'frontend' / 'src' / 'i18n'


def _read(path: Path) -> str:
    return path.read_text(encoding='utf-8')


def _section_ids(text: str) -> list[str]:
    return re.findall(r"^\s+id: '([a-z]+)',$", text, flags=re.M)


def _entries_per_section(text: str) -> list[int]:
    """Number of entries in each section, in order."""
    parts = re.split(r"^\s+id: '[a-z]+',$", text, flags=re.M)[1:]
    return [len(re.findall(r'^\s+name:', part, flags=re.M)) for part in parts]


def test_both_languages_have_the_same_sections_and_entries():
    de, en = _read(I18N / 'credits.de.ts'), _read(I18N / 'credits.en.ts')
    assert _section_ids(de) == _section_ids(en)
    assert len(_section_ids(de)) >= 5
    assert _entries_per_section(de) == _entries_per_section(en)


def test_both_languages_link_to_the_same_places():
    urls = [sorted(re.findall(r"url: '([^']+)'", _read(I18N / f'credits.{lang}.ts')))
            for lang in ('de', 'en')]
    assert urls[0] == urls[1]


def test_every_person_of_the_transformation_section_is_in_both_and_in_the_file():
    people = [
        'Peter Staub', 'Astrid Fichtinger', 'Andreas Donaubauer', 'Florian Straub',
        'Matthäus Schilcher', 'Tatjana Kutzner', 'Hans Rudolf Gnägi', 'Andreas Morf',
        'Alessandro Carosio', 'Stefan Henrich', 'Claude Eisenhut',
    ]
    texts = {
        'credits.de.ts': _read(I18N / 'credits.de.ts'),
        'credits.en.ts': _read(I18N / 'credits.en.ts'),
        'ACKNOWLEDGEMENTS.md': _read(ROOT / 'ACKNOWLEDGEMENTS.md'),
    }
    for name, text in texts.items():
        flat = ' '.join(text.replace("' +", ' ').replace("'", ' ').split())
        missing = [p for p in people if p not in flat]
        assert not missing, f'{name} does not name {missing}'


def test_the_literature_of_the_platform_is_in_the_file():
    source = _read(I18N / 'credits.ts')
    keys = re.findall(r"'([A-Z][a-zäöü]+), [A-Z]\.[^']*?\((\d{4})", source)
    assert len(keys) >= 8
    md = _read(ROOT / 'ACKNOWLEDGEMENTS.md')
    for author, year in keys:
        assert re.search(rf'{author}, [A-Z]\.[^\n]*\({year}', md), f'{author} {year} is not in ACKNOWLEDGEMENTS.md'

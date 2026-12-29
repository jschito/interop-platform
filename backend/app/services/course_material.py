"""The course files every participant can pick: where they lie and how a key is resolved.

Two folders form one library. `COURSE_MATERIAL_DIR` is the read-only mount of
shared_data/. `DATA_DIR/material` holds what an administrator downloaded on this
instance — the federal inventories (services/federal_data.py). A key such as
'KGS_2056/KGS_PBC_V2_2.xtf' is looked up in both; the downloaded file wins.
"""

from __future__ import annotations

from pathlib import Path

from app.config import Settings

LISTED_SUFFIXES = {'.xtf', '.xml', '.ili'}


def downloads_dir(settings: Settings) -> Path:
    return Path(settings.data_dir) / 'material'


def _roots(settings: Settings) -> list[Path]:
    return [downloads_dir(settings), Path(settings.course_material_dir)]


def _hidden(relative: Path) -> bool:
    """Work folders of a running download start with a dot and are nobody's business."""
    return any(part.startswith('.') for part in relative.parts)


def resolve(settings: Settings, key: str | None) -> Path | None:
    """The file behind a key, or None. The result is always inside one of the two
    folders, so a crafted key ('../../etc/passwd') finds nothing."""
    if not key:
        return None
    for root in _roots(settings):
        base = root.resolve()
        candidate = (base / key).resolve()
        if (candidate.is_relative_to(base) and candidate.is_file()
                and not _hidden(candidate.relative_to(base))):
            return candidate
    return None


def listing(settings: Settings) -> list[tuple[str, Path]]:
    """Every course file as (key, path), sorted by key."""
    found: dict[str, Path] = {}
    for base in _roots(settings):
        if not base.is_dir():
            continue
        for path in base.rglob('*'):
            relative = path.relative_to(base)
            if (path.suffix.lower() in LISTED_SUFFIXES and not _hidden(relative)
                    and path.is_file()):
                found.setdefault(relative.as_posix(), path)
    return sorted(found.items())

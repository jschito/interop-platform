"""The two federal inventories of the exercises, fetched from the source.

The inventories of cultural property (KGS) and of heritage sites (ISOS) belong to two
federal offices. This software does not ship them: an administrator downloads them once
per instance, from the federal geodata service, with one click (page «Federal data») or with

    python3 -m app.services.federal_data kgs isos

What happens, in this order — and a failure at any step leaves the installed version as
it was:

  1. the address and the published checksum are read from the service's catalogue (STAC)
  2. the ZIP file is downloaded and compared with that checksum
  3. the transfer file and its catalogue are taken out of the ZIP file
  4. both must be written in the model the exercises are made for
  5. ilivalidator checks them (in the worker; the command line leaves that to ili2pg)
  6. the folder replaces the previous one, under file names that never change

The file names inside the ZIP carry a date and change with every release. The installed
ones do not, so mappings, scripts and exercise sheets can refer to them; the original
name and the date are kept in `source.json` beside the data.

Without internet access an administrator uploads the same ZIP file instead (steps 3–6).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import time
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import httpx

from app.config import Settings, get_settings
from app.services import course_material, tools, validation

HOST = 'https://data.geo.admin.ch'
SOURCE_FILE = 'source.json'

# Generous for what is published (0.4 and 4 MB zipped, 7 and 55 MB unpacked), small
# enough that a wrong file cannot fill the disk.
MAX_ZIP_BYTES = 100 * 1024 * 1024
MAX_FILE_BYTES = 500 * 1024 * 1024
CHUNK = 1024 * 1024
HEADER_BYTES = 64 * 1024


class FederalDataError(Exception):
    """Something the administrator should read, in plain words."""


@dataclass(frozen=True)
class Dataset:
    key: str
    title_de: str
    title_en: str
    owner_de: str
    owner_en: str
    model: str
    folder: str
    inventory: str     # installed file names
    catalogue: str
    collection: str    # in the catalogue of the geodata service
    item: str
    asset: str
    terms_url: str

    @property
    def item_url(self) -> str:
        return f'{HOST}/api/stac/v1/collections/{self.collection}/items/{self.item}'

    @property
    def download_url(self) -> str:
        return f'{HOST}/{self.collection}/{self.item}/{self.asset}'


DATASETS: dict[str, Dataset] = {d.key: d for d in (
    Dataset(
        key='kgs',
        title_de='Kulturgüterschutzinventar (KGS)',
        title_en='Inventory of cultural property (KGS)',
        owner_de='Bundesamt für Bevölkerungsschutz (BABS)',
        owner_en='Federal Office for Civil Protection (FOCP)',
        model='KGS_PBC_V2_2',
        folder='KGS_2056',
        inventory='KGS_PBC_V2_2.xtf',
        catalogue='KGS_PBC_Catalogues_V2_2.xml',
        collection='ch.babs.kulturgueter',
        item='kulturgueter',
        asset='kulturgueter_2056.xtf.zip',
        terms_url='https://www.admin.ch/gov/en/start/terms-and-conditions.html',
    ),
    Dataset(
        key='isos',
        title_de='Bundesinventar der schützenswerten Ortsbilder (ISOS)',
        title_en='Inventory of heritage sites (ISOS)',
        owner_de='Bundesamt für Kultur (BAK)',
        owner_en='Federal Office of Culture (FOC)',
        model='ISOS_V2',
        folder='ISOS_2056',
        inventory='ISOS_V2.xtf',
        catalogue='ISOS_Catalogues_V2.xml',
        collection='ch.bak.bundesinventar-schuetzenswerte-ortsbilder',
        item='bundesinventar-schuetzenswerte-ortsbilder',
        asset='bundesinventar-schuetzenswerte-ortsbilder_2056.xtf.zip',
        terms_url='https://opendata.swiss/en/terms-of-use/#terms_by_ask',
    ),
)}


# ------------------------------------------------------------------ what is there


def installed(settings: Settings, dataset: Dataset) -> dict[str, Any] | None:
    """What this instance has of a dataset, or None. Files without `source.json` were
    put there by hand: usable, but of unknown date."""
    keys = {name: f'{dataset.folder}/{name}' for name in (dataset.inventory, dataset.catalogue)}
    paths = {name: course_material.resolve(settings, key) for name, key in keys.items()}
    if not all(paths.values()):
        return None
    try:
        source = json.loads(
            (paths[dataset.inventory].parent / SOURCE_FILE).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        source = {}
    return {**source, 'inventory_key': keys[dataset.inventory],
            'catalogue_key': keys[dataset.catalogue]}


# ------------------------------------------------------------------- the download


def _get(client: httpx.Client, url: str) -> httpx.Response:
    try:
        response = client.get(url)
        response.raise_for_status()
        return response
    except httpx.HTTPError as exc:
        raise FederalDataError(
            f'The federal geodata service could not be reached ({type(exc).__name__}). '
            'Try again later, or upload the ZIP file.') from exc


def published(client: httpx.Client, dataset: Dataset) -> dict[str, str]:
    """Checksum and date of the current release, from the service's own catalogue."""
    try:
        asset = _get(client, dataset.item_url).json()['assets'][dataset.asset]
        checksum, updated = asset['file:checksum'], asset['updated']
    except (KeyError, TypeError, ValueError) as exc:
        raise FederalDataError(
            f'The geodata service no longer lists {dataset.asset}. The dataset may have moved.'
        ) from exc
    # A multihash: 12 = SHA-256, 20 = 32 bytes, then the digest.
    if not re.fullmatch(r'1220[0-9a-f]{64}', str(checksum)):
        raise FederalDataError('The published checksum is in an unknown format.')
    return {'sha256': checksum[4:], 'updated': updated}


def download(client: httpx.Client, dataset: Dataset, target: Path, sha256: str) -> int:
    """Fetch the ZIP file and compare it with the published checksum."""
    digest, size = hashlib.sha256(), 0
    try:
        with client.stream('GET', dataset.download_url) as response:
            response.raise_for_status()
            with target.open('wb') as out:
                for block in response.iter_bytes(CHUNK):
                    size += len(block)
                    if size > MAX_ZIP_BYTES:
                        raise FederalDataError('The file is much larger than expected.')
                    digest.update(block)
                    out.write(block)
    except httpx.HTTPError as exc:
        raise FederalDataError(
            f'The download was interrupted ({type(exc).__name__}). Try again.') from exc
    if digest.hexdigest() != sha256:
        raise FederalDataError(
            'The downloaded file does not match the published checksum. Try again; the '
            'service may be publishing a new release right now.')
    return size


# ------------------------------------------------------------------- the ZIP file


def header_models(path: Path) -> set[str]:
    """The models an INTERLIS 2 transfer file names in its header."""
    with path.open('rb') as fh:
        head = fh.read(HEADER_BYTES).decode('utf-8', errors='replace')
    block = re.search(r'<MODELS>(.*?)</MODELS>', head, re.DOTALL)
    return set(re.findall(r'<MODEL\b[^>]*\bNAME="([^"]+)"', block.group(1))) if block else set()


def _extract(archive: zipfile.ZipFile, member: zipfile.ZipInfo, target: Path) -> None:
    # Counted while writing: the size an archive declares is a claim, not a fact.
    written = 0
    with archive.open(member) as src, target.open('wb') as out:
        while block := src.read(CHUNK):
            written += len(block)
            if written > MAX_FILE_BYTES:
                raise FederalDataError(f'{Path(member.filename).name} is much larger than expected.')
            out.write(block)


def unpack(zip_path: Path, dataset: Dataset, target: Path) -> dict[str, str]:
    """Take the inventory and its catalogue out of the ZIP file, under the fixed names.

    Returns the original names. Only these two files are written, and never under a name
    or a path from the archive.
    """
    original: dict[str, str] = {}
    try:
        with zipfile.ZipFile(zip_path) as archive:
            files = [m for m in archive.infolist() if not m.is_dir()]
            for role, suffix, name in (('inventory_file', '.xtf', dataset.inventory),
                                       ('catalogue_file', '.xml', dataset.catalogue)):
                found = [m for m in files if m.filename.lower().endswith(suffix)]
                if len(found) != 1:
                    raise FederalDataError(
                        f'Expected exactly one {suffix} file in the ZIP file, found {len(found)}. '
                        f'Is this the ZIP file of {dataset.title_en}?')
                _extract(archive, found[0], target / name)
                original[role] = re.split(r'[\\/]', found[0].filename)[-1]
    except (zipfile.BadZipFile, NotImplementedError, RuntimeError) as exc:
        raise FederalDataError('This is not a readable ZIP file.') from exc

    for role, name in (('inventory_file', dataset.inventory), ('catalogue_file', dataset.catalogue)):
        if dataset.model not in header_models(target / name):
            raise FederalDataError(
                f'{original[role]} is not written in the model {dataset.model}, which the '
                'exercises are made for. Either it is the wrong file or the office changed the '
                'model. Nothing was replaced.')
    return original


# ------------------------------------------------------------------- installing it


def _replace_folder(new: Path, final: Path) -> None:
    """Put `new` in the place of `final`; if that fails, the old folder comes back."""
    old = new.parent / 'previous'
    final.parent.mkdir(parents=True, exist_ok=True)
    if final.exists():
        os.replace(final, old)
    try:
        os.replace(new, final)
    except OSError:
        if old.exists():
            os.replace(old, final)
        raise


def install(work: Path, dataset: Dataset, library: Path, source: dict[str, Any]) -> None:
    (work / SOURCE_FILE).write_text(
        json.dumps({**source, 'installed_at': datetime.now(timezone.utc).isoformat()}, indent=2),
        encoding='utf-8')
    _replace_folder(work, library / dataset.folder)


def _work_folder(library: Path) -> tempfile.TemporaryDirectory:
    # Inside the library, so the final step is a rename on one file system.
    library.mkdir(parents=True, exist_ok=True)
    # What a killed worker left behind. A day is far longer than any download takes.
    for left in library.glob('.download-*'):
        if time.time() - left.stat().st_mtime > 86_400:
            shutil.rmtree(left, ignore_errors=True)
    return tempfile.TemporaryDirectory(prefix='.download-', dir=library)


def _client(settings: Settings) -> httpx.Client:
    return httpx.Client(timeout=60, follow_redirects=False,
                        headers={'User-Agent': settings.outbound_user_agent})


def fetch(settings: Settings, dataset: Dataset, work: Path, say: Callable[[str], None],
          uploaded_zip: Path | None = None) -> dict[str, Any]:
    """Steps 1–4: leaves the two files in `work` and returns what is known of them."""
    if uploaded_zip is None:
        archive = work.parent / 'data.zip'
        with _client(settings) as client:
            release = published(client, dataset)
            say(f'Published {release["updated"][:10]}: {dataset.download_url}')
            size = download(client, dataset, archive, release['sha256'])
        say(f'Downloaded {size:,} bytes; the checksum matches the published one.')
        source = {'origin': 'download', 'url': dataset.download_url,
                  'published_at': release['updated'], 'sha256': release['sha256']}
    else:
        archive = uploaded_zip
        with archive.open('rb') as fh:
            digest = hashlib.sha256(fh.read()).hexdigest()
        source = {'origin': 'upload', 'url': dataset.download_url, 'published_at': None,
                  'sha256': digest}
    source |= unpack(archive, dataset, work)
    say(f'Unpacked {source["inventory_file"]} and {source["catalogue_file"]}; '
        f'both are written in {dataset.model}.')
    return source


# ------------------------------------------------------------------ as a job


async def run_job(conn, settings: Settings, job, out_dir: Path, params: dict, *,
                  exec_streamed, finish, resolve_source) -> None:
    """The job kind 'federal_data', in the worker."""
    import asyncio

    job_id = str(job['id'])
    dataset = DATASETS[params['dataset']]
    library = course_material.downloads_dir(settings)
    lines: list[str] = []

    async def note() -> None:
        text = ''.join(f'{line}\n' for line in lines)
        lines.clear()
        await conn.execute('UPDATE job SET log = log || $2 WHERE id = $1', job['id'], text)

    try:
        uploaded = await resolve_source(conn, settings, {'upload_id': params.get('upload_id')})
        with _work_folder(library) as tmp:
            work = Path(tmp) / 'new'
            work.mkdir()
            source = await asyncio.to_thread(
                fetch, settings, dataset, work, lines.append, uploaded)
            await note()

            log_path = out_dir / 'validation.log'
            cmd = tools.ilivalidator_command(
                settings, source=work / dataset.inventory, log_path=log_path)
            cmd.append(str(work / dataset.catalogue))
            _, chunks = await exec_streamed(conn, settings, job, cmd, out_dir,
                                            settings.job_timeout_seconds, reset_log=False)
            verdict = validation.parse_log(validation.complete_log_text(log_path, chunks[1:]))
            if verdict.ok is None:
                raise FederalDataError(
                    'ilivalidator came to no verdict (see the log). Nothing was replaced.')
            # Errors in the official data are reported, not a reason to go without it:
            # nobody here can correct them, and the exercises mostly work regardless.
            source['validation_errors'] = verdict.error_count
            install(work, dataset, library, source)
        lines.append(f'Installed. Validation errors: {verdict.error_count}.')
        await note()
        await finish(conn, job_id, 'succeeded', output_path=str(log_path))
    except asyncio.TimeoutError:
        await finish(conn, job_id, 'failed', error='The validation took too long.')
    except (FederalDataError, OSError) as exc:
        await note()
        await finish(conn, job_id, 'failed', error=str(exc))


# ------------------------------------------------------------------ command line


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog='python3 -m app.services.federal_data',
        description='Download the federal inventories of the exercises.')
    parser.add_argument('datasets', nargs='+', choices=sorted(DATASETS))
    parser.add_argument('--if-missing', action='store_true',
                        help='leave a dataset alone that is already there')
    args = parser.parse_args(argv)
    settings = get_settings()
    library = course_material.downloads_dir(settings)
    for key in args.datasets:
        dataset = DATASETS[key]
        if args.if_missing and installed(settings, dataset):
            print(f'{dataset.title_en}: already there')
            continue
        print(f'{dataset.title_en}, {dataset.owner_en}. Terms of use: {dataset.terms_url}')
        try:
            with _work_folder(library) as tmp:
                work = Path(tmp) / 'new'
                work.mkdir()
                source = fetch(settings, dataset, work, lambda line: print(f'  {line}'))
                install(work, dataset, library, {**source, 'validation_errors': None})
        except (FederalDataError, OSError) as exc:
            print(f'ERROR: {exc}', file=sys.stderr)
            return 1
        print(f'  Installed in {library / dataset.folder}')
    return 0


if __name__ == '__main__':
    sys.exit(main())

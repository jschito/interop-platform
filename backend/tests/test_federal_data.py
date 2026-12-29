"""The download of the federal inventories (services/federal_data.py), without the network:
the service is a stand-in, the ZIP files are built here."""

from __future__ import annotations

import hashlib
import io
import json
import os
import types
import zipfile

import httpx
import pytest

from app.services import course_material, federal_data
from app.services.federal_data import DATASETS, FederalDataError

KGS = DATASETS['kgs']


def transfer(model: str, body: str = 'x') -> bytes:
    return (f'<?xml version="1.0"?><TRANSFER><HEADERSECTION><MODELS>'
            f'<MODEL NAME="Units" VERSION="1"/><MODEL NAME="{model}" VERSION="2"></MODEL>'
            f'</MODELS></HEADERSECTION>{body}</TRANSFER>').encode()


def archive(files: dict[str, bytes]) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, content in files.items():
            z.writestr(name, content)
    return out.getvalue()


def release(model: str = KGS.model, body: str = 'x') -> bytes:
    return archive({'ID65.1_KGS__2026.09.28.xtf': transfer(model, body),
                    'ID65.1_KGS__2026.09.28_ilivalidator.log': b'log',
                    'KGS_Catalogues.xml': transfer(model)})


@pytest.fixture
def settings(tmp_path):
    (tmp_path / 'shipped').mkdir()
    return types.SimpleNamespace(data_dir=str(tmp_path / 'data'), outbound_user_agent='test',
                                 course_material_dir=str(tmp_path / 'shipped'))


@pytest.fixture
def service(monkeypatch, settings):
    """Stand-in for the geodata service. `payload` is served, `checksum` is what it claims."""
    state = types.SimpleNamespace(payload=release(), checksum=None, asked=[], status=200)

    def answer(request: httpx.Request) -> httpx.Response:
        state.asked.append(str(request.url))
        if state.status != 200:
            return httpx.Response(state.status, headers={'location': 'https://elsewhere.example/'})
        if '/api/stac/' in request.url.path:
            digest = state.checksum or hashlib.sha256(state.payload).hexdigest()
            return httpx.Response(200, json={'assets': {KGS.asset: {
                'file:checksum': '1220' + digest, 'updated': '2026-10-06T10:58:54Z'}}})
        return httpx.Response(200, content=state.payload)

    monkeypatch.setattr(federal_data, '_client', lambda _: httpx.Client(
        transport=httpx.MockTransport(answer), follow_redirects=False))
    monkeypatch.setattr(federal_data, 'get_settings', lambda: settings)
    return state


def test_a_download_is_installed_under_fixed_names(service, settings):
    assert federal_data.installed(settings, KGS) is None
    assert federal_data.main(['kgs']) == 0
    assert service.asked == [KGS.item_url, KGS.download_url]
    have = federal_data.installed(settings, KGS)
    assert have['inventory_key'] == 'KGS_2056/KGS_PBC_V2_2.xtf'
    assert have['inventory_file'] == 'ID65.1_KGS__2026.09.28.xtf'
    assert have['published_at'].startswith('2026-10-06')
    assert have['sha256'] == hashlib.sha256(service.payload).hexdigest()
    # Nothing else: not the log of the ZIP file, no work folder.
    library = course_material.downloads_dir(settings)
    assert sorted(p.name for p in library.rglob('*')) == [
        'KGS_2056', 'KGS_PBC_Catalogues_V2_2.xml', 'KGS_PBC_V2_2.xtf', 'source.json']


def test_a_second_download_replaces_the_first(service, settings):
    federal_data.main(['kgs'])
    service.payload = release(body='newer')
    federal_data.main(['kgs', '--if-missing'])
    path = course_material.resolve(settings, 'KGS_2056/KGS_PBC_V2_2.xtf')
    assert b'newer' not in path.read_bytes()
    assert federal_data.main(['kgs']) == 0
    assert b'newer' in path.read_bytes()


@pytest.mark.parametrize('break_it, words', [
    (lambda s: setattr(s, 'checksum', '0' * 64), 'published checksum'),
    (lambda s: setattr(s, 'payload', b'<html>maintenance</html>'), 'readable ZIP'),
    (lambda s: setattr(s, 'payload', release('KGS_PBC_V3')), 'KGS_PBC_V2_2'),
    (lambda s: setattr(s, 'payload', archive({'a.xtf': transfer(KGS.model)})), 'exactly one .xml'),
    (lambda s: setattr(s, 'payload', archive({
        'a.xtf': b'', 'b.xtf': b'', 'c.xml': b''})), 'exactly one .xtf'),
    (lambda s: setattr(s, 'status', 503), 'could not be reached'),
    (lambda s: setattr(s, 'status', 302), 'could not be reached'),
])
def test_a_failure_keeps_what_was_installed(service, settings, capsys, break_it, words):
    federal_data.main(['kgs'])
    before = federal_data.installed(settings, KGS)
    break_it(service)
    assert federal_data.main(['kgs']) == 1
    assert words in capsys.readouterr().err
    assert federal_data.installed(settings, KGS) == before
    assert not list(course_material.downloads_dir(settings).glob('.download-*'))
    assert not any('elsewhere' in url for url in service.asked)


def test_an_unreadable_format_of_the_checksum_is_refused(service, settings, capsys):
    service.checksum = 'xyz'
    assert federal_data.main(['kgs']) == 1
    assert 'checksum' in capsys.readouterr().err


def test_names_in_the_archive_never_become_paths(tmp_path, settings):
    zip_path = tmp_path / 'evil.zip'
    zip_path.write_bytes(archive({'../../evil.xtf': transfer(KGS.model),
                                  '/etc/evil.xml': transfer(KGS.model)}))
    target = tmp_path / 'a' / 'b'
    target.mkdir(parents=True)
    names = federal_data.unpack(zip_path, KGS, target)
    assert sorted(p.name for p in target.iterdir()) == [
        'KGS_PBC_Catalogues_V2_2.xml', 'KGS_PBC_V2_2.xtf']
    assert not list(tmp_path.rglob('evil.x*'))
    assert names == {'inventory_file': 'evil.xtf', 'catalogue_file': 'evil.xml'}


def test_an_archive_that_unpacks_to_too_much_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(federal_data, 'MAX_FILE_BYTES', 1000)
    zip_path = tmp_path / 'bomb.zip'
    zip_path.write_bytes(release(body='0' * 5000))
    with pytest.raises(FederalDataError, match='larger than expected'):
        federal_data.unpack(zip_path, KGS, tmp_path)


def test_a_download_that_never_ends_is_cut_off(service, settings, monkeypatch, capsys):
    monkeypatch.setattr(federal_data, 'MAX_ZIP_BYTES', 10)
    assert federal_data.main(['kgs']) == 1
    assert 'larger than expected' in capsys.readouterr().err


def test_an_uploaded_zip_needs_no_network(service, settings, tmp_path):
    zip_path = tmp_path / 'upload.zip'
    zip_path.write_bytes(release())
    work = tmp_path / 'work'
    work.mkdir()
    source = federal_data.fetch(settings, KGS, work, lambda _: None, zip_path)
    assert service.asked == []
    assert source['origin'] == 'upload' and source['published_at'] is None


def test_leftovers_of_a_killed_worker_are_removed(service, settings):
    library = course_material.downloads_dir(settings)
    for name in ('.download-old', '.download-running'):
        (library / name).mkdir(parents=True)
    os.utime(library / '.download-old', (0, 0))
    assert federal_data.main(['kgs']) == 0
    assert [p.name for p in library.glob('.download-*')] == ['.download-running']


def test_the_library_is_both_folders_and_nothing_outside(settings, tmp_path):
    shipped = tmp_path / 'shipped'
    (shipped / 'Model.ili').write_text('m')
    (shipped / 'notes.md').write_text('n')
    (tmp_path / 'secret.xml').write_text('s')
    downloads = course_material.downloads_dir(settings)
    (downloads / 'KGS_2056').mkdir(parents=True)
    (downloads / 'KGS_2056' / 'a.xtf').write_text('a')
    (downloads / '.download-1').mkdir()
    (downloads / '.download-1' / 'half.xtf').write_text('h')
    assert [k for k, _ in course_material.listing(settings)] == ['KGS_2056/a.xtf', 'Model.ili']
    assert course_material.resolve(settings, 'Model.ili') == (shipped / 'Model.ili').resolve()
    for key in ('../secret.xml', '../../secret.xml', '/etc/passwd', '.download-1/half.xtf',
                'KGS_2056', '', None):
        assert course_material.resolve(settings, key) is None


def test_the_examples_name_files_a_download_provides():
    from pathlib import Path
    root = Path(__file__).resolve().parents[2] / 'shared_data'
    provided = {f'{d.folder}/{name}' for d in DATASETS.values() for name in (d.inventory, d.catalogue)}
    for example in json.loads((root / 'umlt' / 'examples.json').read_text(encoding='utf-8')):
        data = example['source_data']
        assert data in provided or (root / data).is_file(), data

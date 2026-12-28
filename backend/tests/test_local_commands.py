"""The command behind a job, in the form a participant can run locally.

What is pinned here: the command is the worker's own, with nothing of the server
left in it (no storage path, no internal host, no password); every flag has an
explanation key and the frontend has a text for every key in both languages; the
hardening that only the platform needs is set apart; and the versions shown are
the versions the worker image installs.
"""
import re
from pathlib import Path

import pytest
from cryptography.fernet import Fernet

from app.config import Settings
from app.services import job_commands, local_commands
from app.services.local_commands import FILE, MODEL_FOLDER, PASSWORD

REPO = Path(__file__).resolve().parents[2]

SEAT = {
    'db_role': 'iat27_03',
    'seat_no': 3,
    'seat_pad': 2,
    'schema_suffixes': ['kgs', 'isos', 'result'],
}


@pytest.fixture()
def settings() -> Settings:
    return Settings(
        APP_DB_DSN='postgresql://x:y@db/app',
        COURSE_DB_DSN='postgresql://x:y@db/course',
        JWT_SECRET='x' * 40,
        APP_ENCRYPTION_KEY=Fernet.generate_key().decode(),
        ENVIRONMENT='dev',
        COURSE_DB_PUBLIC_HOST='db.example.org',
        COURSE_DB_PUBLIC_PORT=5432,
        COURSE_DB_INTERNAL_HOST='db',
        COURSE_DB_INTERNAL_PORT=6543,
        COURSE_MATERIAL_DIR='/material',
        ILI2PG_JAR='/opt/ili2pg/ili2pg.jar',
        OGR2OGR_BIN='/usr/bin/ogr2ogr',
    )


CASES = {
    'ogr2ogr': ({'upload_id': 'u', 'output_format': 'GPKG', 'output_name': 'out',
                 'source_srs': 'EPSG:21781', 'target_srs': 'EPSG:2056', 'layers': ['a', 'b']},
                'C:\\Users\\me\\Daten\\farm shops.shp'),
    'ogr2ogr_pg': ({'upload_id': 'u', 'output_format': 'PostgreSQL',
                    'to_postgis_schema': 'result_03'}, 'zones.gpkg'),
    'ili2pg_schemaimport': ({'model': 'KGS_PBC_V2_2', 'target_schema': 'kgs_03',
                             'srs_code': 2056}, None),
    'ili2pg_import': ({'target_schema': 'kgs_03', 'dataset': 'KGS_Inventar',
                       'material_key': 'KGS_2056/ID65.1_KGS_PBC_V2_2__20250506.xtf'},
                      'KGS_2056/ID65.1_KGS_PBC_V2_2__20250506.xtf'),
    'ili2pg_export': ({'source_schema': 'kgs_03', 'model': 'KGS_PBC_V2_2',
                       'dataset': 'KGS_Inventar', 'output_name': 'export.xtf'}, None),
    'ilivalidator': ({'upload_id': 'u', 'models': 'KGS_PBC_V2_2'}, '/data/uploads/abc/kgs.xtf'),
}


def _kind(case: str) -> str:
    return 'ogr2ogr' if case.startswith('ogr2ogr') else case


def _local(settings: Settings, case: str) -> dict:
    params, file_name = CASES[case]
    return local_commands.local_command(settings, _kind(case), params, SEAT, file_name)


def _tokens(result: dict, which: str = 'parts') -> list[str]:
    return [arg for part in result[which] for arg in part['args']]


@pytest.mark.parametrize('case', CASES)
def test_nothing_of_the_server_is_left_in_the_command(settings, case):
    result = _local(settings, case)
    text = ' '.join(_tokens(result) + _tokens(result, 'platform_parts'))
    for server_only in ('/material', '/opt/', '/usr/bin', '/data/', 'host=db ', '6543',
                        'C:\\Users'):
        assert server_only not in text, (server_only, text)


@pytest.mark.parametrize('case', CASES)
def test_every_part_has_an_explanation_key(settings, case):
    result = _local(settings, case)
    unexplained = [p['args'] for p in result['parts'] + result['platform_parts']
                   if p['key'] is None]
    assert unexplained == []
    assert {p['key'] for p in result['parts'] + result['platform_parts']} \
        <= local_commands.explanation_keys()


@pytest.mark.parametrize('case', CASES)
def test_it_is_the_workers_command(settings, case):
    """Same builder, same parameters: the portable command differs from the one
    the worker runs only in the stand-in values, never in a flag."""
    params, file_name = CASES[case]
    kind = _kind(case)
    seat = {**SEAT, 'db_password_enc':
            Fernet(settings.encryption_key.encode()).encrypt(b'real-secret').decode()}
    needs_file = kind in ('ogr2ogr', 'ili2pg_import', 'ilivalidator')
    real, _ = job_commands.build_command(
        settings, {'kind': kind, 'params': params}, seat,
        Path('/data/uploads/abc/stored.bin') if needs_file else None, Path('/data/outputs/j'))
    portable = local_commands.portable_command(settings, kind, params, SEAT, file_name)

    def flags(cmd: list[str]) -> list[str]:
        return [t.split('=', 1)[0] for t in cmd if t.startswith('-') and not t.startswith('-Xmx')]

    assert flags(portable) == flags(real)
    assert len(portable) == len(real)
    assert 'real-secret' not in ' '.join(portable)


def test_the_password_is_a_placeholder(settings):
    for case in ('ili2pg_schemaimport', 'ili2pg_import', 'ili2pg_export'):
        tokens = _tokens(_local(settings, case))
        assert tokens[tokens.index('--dbpwd') + 1] == PASSWORD
        assert PASSWORD in _local(settings, case)['placeholders']
    pg = _tokens(_local(settings, 'ogr2ogr_pg'))
    assert any(t.startswith('PG:') and f'password={PASSWORD}' in t for t in pg)


def test_the_database_is_the_public_address(settings):
    tokens = _tokens(_local(settings, 'ili2pg_import'))
    assert tokens[tokens.index('--dbhost') + 1] == 'db.example.org'
    assert tokens[tokens.index('--dbport') + 1] == '5432'
    assert tokens[tokens.index('--dbusr') + 1] == 'iat27_03'


def test_the_file_is_called_what_the_participant_calls_it(settings):
    assert 'farm shops.shp' in _tokens(_local(settings, 'ogr2ogr'))
    assert 'ID65.1_KGS_PBC_V2_2__20250506.xtf' in _tokens(_local(settings, 'ili2pg_import'))
    assert _tokens(_local(settings, 'ilivalidator'))[-1] == 'kgs.xtf'
    no_name = local_commands.local_command(
        settings, 'ilivalidator', {'upload_id': 'u'}, None, None)
    assert _tokens(no_name)[-1] == FILE
    assert FILE in no_name['placeholders']


def test_tools_are_called_by_their_plain_names(settings):
    assert _tokens(_local(settings, 'ogr2ogr'))[0] == 'ogr2ogr'
    ili = _tokens(_local(settings, 'ili2pg_schemaimport'))
    assert ili[:3] == ['java', '-jar', f'ili2pg-{local_commands.ILI2PG_VERSION}.jar']
    val = _tokens(_local(settings, 'ilivalidator'))
    assert f'ilivalidator-{local_commands.ILIVALIDATOR_VERSION}.jar' in val
    modeldir = ili[ili.index('--modeldir') + 1]
    assert modeldir.startswith(MODEL_FOLDER + ';') and 'models.interlis.ch' in modeldir


def test_the_hardening_is_set_apart(settings):
    result = _local(settings, 'ogr2ogr')
    local, platform = _tokens(result), _tokens(result, 'platform_parts')
    assert '--config' not in local and '-if' not in local
    assert platform.count('--config') == 3
    assert platform.count('-if') >= 10
    # One part per kind of hardening, not one per repetition.
    assert [p['key'] for p in result['platform_parts']] == ['ogr.config', 'ogr.if']
    # What is left is a command that works on its own.
    assert local[:3] == ['ogr2ogr', '-f', 'GPKG']
    assert local[3:5] == ['out.gpkg', 'farm shops.shp']
    assert local[-2:] == ['a', 'b']


def test_flag_families_are_explained_together(settings):
    parts = _local(settings, 'ili2pg_schemaimport')['parts']
    connection = [p for p in parts if p['key'] == 'ili2pg.connection']
    assert len(connection) == 1 and len(connection[0]['args']) == 10
    multi = [p for p in parts if p['key'] == 'ili2pg.coalesceMulti']
    assert len(multi) == 1 and len(multi[0]['args']) == 3
    basket = [p for p in parts if p['key'] == 'ili2pg.createBasketCol']
    assert basket[0]['args'] == ['--createBasketCol=true']


def test_a_job_that_would_not_start_gives_its_reason(settings):
    with pytest.raises(ValueError, match='seat'):
        local_commands.local_command(
            settings, 'ili2pg_schemaimport', CASES['ili2pg_schemaimport'][0], None, None)
    with pytest.raises(ValueError, match='does not belong'):
        local_commands.local_command(
            settings, 'ili2pg_schemaimport',
            {'model': 'M', 'target_schema': 'kgs_04'}, SEAT, None)
    with pytest.raises(ValueError, match='No local equivalent'):
        local_commands.local_command(settings, 'umlt_transform', {}, SEAT, None)
    with pytest.raises(ValueError, match='Missing parameter'):
        local_commands.local_command(settings, 'ogr2ogr', {}, SEAT, 'a.gpkg')


def test_an_unknown_flag_stays_in_the_command_without_a_key():
    parts = local_commands.annotate('ogr2ogr', ['ogr2ogr', '-f', 'GPKG', 'o.gpkg', 'i.shp',
                                                '-newflag'])
    assert parts[-1] == {'args': ['-newflag'], 'key': None, 'platform': False}


def test_versions_are_those_of_the_worker_image():
    dockerfile = (REPO / 'backend' / 'Dockerfile.worker').read_text(encoding='utf-8')
    assert re.search(r'^ARG ILI2PG_VERSION=(\S+)', dockerfile, re.M).group(1) \
        == local_commands.ILI2PG_VERSION
    assert re.search(r'^ARG ILIVALIDATOR_VERSION=(\S+)', dockerfile, re.M).group(1) \
        == local_commands.ILIVALIDATOR_VERSION
    assert re.search(r'^FROM ghcr\.io/osgeo/gdal:\S*?-(\d+\.\d+\.\d+)', dockerfile, re.M).group(1) \
        == local_commands.GDAL_VERSION


@pytest.mark.parametrize('lang', ['de', 'en'])
def test_the_frontend_has_a_text_for_every_key(lang):
    """The explanations live with the other UI texts. A key without a text would
    show a flag with nothing beside it — in one language only, if only one file
    was forgotten."""
    source = (REPO / 'frontend' / 'src' / 'i18n' / f'local.{lang}.ts').read_text(encoding='utf-8')
    present = set(re.findall(r"^\s*'([a-z0-9]+\.[A-Za-z0-9_]+)':", source, re.M))
    assert local_commands.explanation_keys() - present == set()

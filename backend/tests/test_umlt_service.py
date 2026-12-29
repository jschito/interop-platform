"""The service around a transformation: the mdWFS documents and what may be fetched.

The protocol is tested as text going in and text coming out, because that is the
whole of an OGC interface: a client that never saw this code has to be able to
talk to it from the published schema alone.
"""

import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from app.services import umlt_jobs
from app.services.umlt import mdwfs, syntax, xmi

from umlt_support import DEMO, MATERIAL, describe

SOURCE, TARGET = describe('Camp_Register'), describe('Tourism_Map')
ENDPOINT = 'https://example.org/api/v1/mdwfs/11111111-2222-3333-4444-555555555555'
MAPPING = syntax.parse(DEMO.read_text(encoding='utf-8'))
M = f'{{{mdwfs.MDWFS_NS}}}'


def _request(**overrides) -> str:
    return mdwfs.do_transform_request(ENDPOINT, SOURCE, TARGET, xmi.to_xmi(MAPPING),
                                      name=overrides.pop('name', 'camping'), **overrides)


def test_capabilities_list_schemas_not_feature_types():
    results = [{'id': 'r1', 'name': 'camping', 'title': None,
                'wfs_endpoint': f'{ENDPOINT}/results/r1/wfs',
                'mapping_url': 'https://example.org/api/v1/transform/results/r1/files/mapping.xmi'}]
    root = ET.fromstring(mdwfs.capabilities(ENDPOINT, SOURCE, TARGET, f'{ENDPOINT}/source/wfs', results))
    assert root.tag == f'{M}MDWFS_Capabilities'
    assert root.get('version') == '0.1'

    source = root.find(f'{M}SchemaList/{M}SourceSchema')
    assert source.findtext(f'{M}Name') == 'Camp_Register'
    assert source.findtext(f'{M}SchemaURI') == 'http://www.gis.ethz.ch/Camp_Register'
    assert 'OUTPUTFORMAT=XMI' in source.findtext(f'{M}WFS_DescribeFeatureType_URL')
    assert source.findtext(f'{M}WFS_GetCapabilities_URL').startswith(f'{ENDPOINT}/source/wfs?')

    # A carried-out transformation is a target schema with a WFS of its own.
    target = root.find(f'{M}SchemaList/{M}TargetSchema')
    assert target.findtext(f'{M}SchemaURI') == 'http://www.gis.ethz.ch/Tourism_Map'
    assert target.findtext(f'{M}SourceSchemaURI') == 'http://www.gis.ethz.ch/Camp_Register'
    assert target.findtext(f'{M}MappingRules/{M}Format') == 'XMI'
    assert '/results/r1/wfs?' in target.findtext(f'{M}WFS_GetCapabilities_URL')

    operations = [o.get('name') for o in root.iter('{http://www.opengis.net/ows}Operation')]
    assert operations == ['GetCapabilities', 'DescribeFeatureType', 'DoTransform']


def test_a_dotransform_request_carries_the_mapping_as_xmi_and_comes_back_whole():
    document = _request(title='Campsites for the tourism office')
    root = ET.fromstring(document)
    assert root.tag == f'{M}DoTransform'
    assert (root.get('service'), root.get('version')) == ('MDWFS', '0.1')
    assert root.find(f'{M}MappingRules')[0].tag == '{http://schema.omg.org/spec/XMI/2.1}XMI'

    mapping, wanted = mdwfs.parse_do_transform(document, SOURCE, TARGET)
    assert syntax.to_hutn(mapping) == syntax.to_hutn(MAPPING)
    assert wanted == {'name': 'camping', 'title': 'Campsites for the tourism office',
                      'abstract': None, 'publish': True}


def test_dotransform_is_refused_for_a_source_schema_the_service_is_not_coupled_to():
    document = _request().replace('http://www.gis.ethz.ch/Camp_Register', 'http://x/Other_Model')
    with pytest.raises(mdwfs.MdwfsError) as error:
        mdwfs.parse_do_transform(document, SOURCE, TARGET)
    assert (error.value.code, error.value.locator) == ('InvalidParameterValue', 'SourceSchemaURI')


def test_dotransform_is_refused_for_another_target_schema():
    document = _request().replace('TYPENAME=Tourism_Map', 'TYPENAME=Something_Else')
    with pytest.raises(mdwfs.MdwfsError) as error:
        mdwfs.parse_do_transform(document, SOURCE, TARGET)
    assert error.value.locator == 'TargetSchema'


def test_dotransform_without_mapping_rules_names_what_is_missing():
    root = ET.fromstring(_request())
    root.remove(root.find(f'{M}MappingRules'))
    with pytest.raises(mdwfs.MdwfsError) as error:
        mdwfs.parse_do_transform(ET.tostring(root), SOURCE, TARGET)
    assert (error.value.code, error.value.locator) == ('MissingParameterValue', 'MappingRules')


def test_anything_but_a_dotransform_document_is_not_an_operation():
    with pytest.raises(mdwfs.MdwfsError) as error:
        mdwfs.parse_do_transform('<GetFeature/>', SOURCE, TARGET)
    assert error.value.code == 'OperationNotSupported'
    with pytest.raises(mdwfs.MdwfsError):
        mdwfs.parse_do_transform('<!DOCTYPE x [<!ENTITY a "b">]><x/>', SOURCE, TARGET)


def test_the_response_is_a_target_schema_with_the_address_of_the_new_wfs():
    entry = {'id': 'job-1', 'name': 'camping', 'title': None,
             'wfs_endpoint': f'{ENDPOINT}/results/job-1/wfs',
             'mapping_url': 'https://example.org/m.xmi'}
    root = ET.fromstring(mdwfs.do_transform_response(ENDPOINT, SOURCE, TARGET, entry))
    assert root.tag == f'{M}DoTransformResponse'
    assert root.get('handle') == 'job-1'
    url = root.findtext(f'{M}WFS_GetCapabilities_URL')
    assert url.startswith(f'{ENDPOINT}/results/job-1/wfs?') and 'REQUEST=GetCapabilities' in url


def test_an_exception_report_escapes_what_it_quotes():
    report = mdwfs.exception_report(mdwfs.MdwfsError('InvalidParameterValue', 'no <b> & no "c"', 'X'))
    assert ET.fromstring(report)[0].get('exceptionCode') == 'InvalidParameterValue'
    assert '&lt;b&gt; &amp;' in report


# ---------------------------------------------------------------- examples


EXAMPLES = json.loads((MATERIAL / 'umlt' / 'examples.json').read_text(encoding='utf-8'))


def test_every_example_points_at_files_that_exist():
    for example in EXAMPLES:
        for key in ('source_model', 'target_model', 'source_data', 'mapping'):
            # The federal inventories are downloaded, not shipped; test_federal_data.py
            # checks that the examples use the names a download installs.
            if example[key] and not example[key].startswith(('KGS_2056/', 'ISOS_2056/')):
                assert (MATERIAL / example[key]).is_file(), (example['key'], key)


def test_exercise_solutions_are_marked_as_such_and_kept_apart():
    # Every example, solutions included, is open to every user
    # (since 2026-11-20). A solution still lives in its own folder and ends in
    # .ilit, which /materials does not list: it is reached through the examples
    # route only, so marking it staff_only again is enough to withdraw it.
    for example in EXAMPLES:
        mapping = example['mapping'] or ''
        if 'solutions/' in mapping:
            assert example['solution'] is True, example['key']
            assert mapping.endswith('.ilit')
    solutions = list((MATERIAL / 'umlt' / 'solutions').iterdir())
    assert solutions and all(p.suffix == '.ilit' for p in solutions)
    listed = {e['mapping'] for e in EXAMPLES if e['solution']}
    assert {f'umlt/solutions/{p.name}' for p in solutions} <= listed


def test_only_named_files_can_be_downloaded_from_a_job_directory():
    # The engine's working files are not on the list; neither is the model
    # directory. A name is looked up in these tables, never joined to a path.
    for name in ('engine-report.json', 'models/source/model.ili', '../setup.json', 'source.imd'):
        assert name not in umlt_jobs.RESULT_DOWNLOADS
        assert name not in umlt_jobs.SETUP_DOWNLOADS


# ------------------------------------------------- who may fetch a solution


def _client(role: str, material: Path = MATERIAL):
    """The transformation routes with a signed-in user of the given role, and the
    real course material unless another folder is given — no database: the
    example routes never touch one."""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from app.config import Settings, get_settings
    from app.routers import transform
    from app.security import current_user

    settings = Settings(APP_DB_DSN='x', COURSE_DB_DSN='x', JWT_SECRET='x' * 40,
                        APP_ENCRYPTION_KEY='x', COURSE_MATERIAL_DIR=str(material))
    app = FastAPI()
    app.include_router(transform.router)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[current_user] = lambda: {'id': 'u1', 'role': role}
    return TestClient(app)


def test_every_example_and_every_solution_is_open_to_participants():
    client = _client('student')
    listed = client.get('/api/v1/transform/examples').json()
    assert [e['key'] for e in listed] == [e['key'] for e in EXAMPLES]
    # The path of the mapping file is not part of what is listed, for anyone.
    assert all('mapping' not in e for e in listed)
    reply = client.get('/api/v1/transform/examples/exercise-e2-solution/mapping')
    assert reply.status_code == 200
    assert 'AreaBuilder(bldg->geom)' in reply.json()['umlt']
    for key in ('exercise-f3-solution', 'exercise-f4-solution', 'exercise-y3-solution',
                'exercise-o4-solution', 'interlis-course-a8-solution', 'exercise-m7-solution'):
        assert client.get(f'/api/v1/transform/examples/{key}/mapping').status_code == 200, key
    # An exercise without a mapping has nothing to hand out.
    assert client.get('/api/v1/transform/examples/exercise-e2/mapping').status_code == 404


def _withheld(tmp_path: Path) -> Path:
    """A material folder with one example marked staff_only — the switch that
    withdraws a solution again, should that ever be wanted."""
    (tmp_path / 'umlt' / 'solutions').mkdir(parents=True)
    (tmp_path / 'umlt' / 'solutions' / 'S.ilit').write_text('the solution', encoding='utf-8')
    (tmp_path / 'umlt' / 'examples.json').write_text(json.dumps([
        {'key': 'open', 'staff_only': False, 'mapping': None},
        {'key': 'withheld', 'staff_only': True, 'solution': True, 'mapping': 'umlt/solutions/S.ilit'},
    ]), encoding='utf-8')
    return tmp_path


@pytest.mark.parametrize('role', ['admin', 'instructor'])
def test_staff_see_and_load_a_withheld_solution(role, tmp_path):
    client = _client(role, _withheld(tmp_path))
    keys = {e['key']: e for e in client.get('/api/v1/transform/examples').json()}
    assert keys['withheld']['staff_only'] is True
    reply = client.get('/api/v1/transform/examples/withheld/mapping')
    assert reply.status_code == 200
    assert reply.json()['umlt'] == 'the solution'


def test_a_participant_is_neither_shown_nor_given_a_withheld_solution(tmp_path):
    client = _client('student', _withheld(tmp_path))
    listed = client.get('/api/v1/transform/examples').json()
    assert [e['key'] for e in listed] == ['open']
    # Asking for it by its key answers exactly as for a key that does not exist.
    refused = client.get('/api/v1/transform/examples/withheld/mapping')
    unknown = client.get('/api/v1/transform/examples/no-such-example/mapping')
    assert refused.status_code == unknown.status_code == 404
    assert refused.json() == unknown.json()


def test_the_function_catalogue_is_served_with_its_origins():
    catalogue = _client('student').get('/api/v1/transform/functions').json()
    origins = {f['name']: f['origin'] for f in catalogue}
    assert origins['Topo.areabuilder'] == 'literature'
    assert origins['convertUnit'] == 'lecture'
    assert origins['String.split'] == 'platform'

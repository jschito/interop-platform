"""The two ends of the full MDDTWR (services/mddtwr_jobs.py), without Java or GDAL.

The loader is tested against a real ili2db store (the empty Police_Buildings_Target
store captured from ili2gpkg) and a staged GeoPackage written here by hand — the
same layout ogr2ogr writes: gpkg_contents, gpkg_geometry_columns, a fid column.
"""

from __future__ import annotations

import json
import sqlite3
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest
from pydantic import ValidationError
from shapely.geometry import Point, Polygon

from app.schemas import FileRef
from app.services import mddtwr_jobs, tools
from app.services.umlt import store
from app.services.umlt_jobs import _Failed
from umlt_support import MATERIAL, build_store, describe

SETTINGS = SimpleNamespace(ogr2ogr_bin='ogr2ogr')


# ------------------------------------------------------------------ rules


def test_rules_name_classes_and_fields_even_with_dotted_layer_names():
    layers = ['stzh.poi_bauernhofladen_view', 'zones']
    rules = mddtwr_jobs.parse_rules('''
        stzh.poi_bauernhofladen_view -> Farmer_Stores   !! the layer
        stzh.poi_bauernhofladen_view.ADRESSE -> Address
        zones.geometry -> geom
        # a comment
        nonsense
        missing.field -> x
    ''', layers)
    assert rules.classes == {'stzh.poi_bauernhofladen_view': 'Farmer_Stores'}
    assert rules.fields == {'stzh.poi_bauernhofladen_view': {'adresse': 'Address'},
                            'zones': {'geometry': 'geom'}}
    assert len(rules.errors) == 2


# ------------------------------------------------------------------ input


def _zip(path: Path, members: dict[str, bytes]) -> Path:
    with zipfile.ZipFile(path, 'w') as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    return path


def test_a_zip_is_flattened_and_filtered(tmp_path):
    archive = _zip(tmp_path / 'in.zip', {
        '../../evil.shp': b'x', 'sub/dir/a.shx': b'x', 'a.dbf': b'x', 'run.exe': b'x',
        'C:/windows/b.prj': b'x', 'schema.xsd': b'x',
    })
    opened = mddtwr_jobs.unpack(archive, tmp_path / 'out')
    assert opened == tmp_path / 'out'  # shapefiles: the folder is the dataset
    assert sorted(p.name for p in opened.iterdir()) == ['a.dbf', 'a.shx', 'b.prj', 'evil.shp']
    assert not (tmp_path / 'evil.shp').exists()


def test_a_zip_without_shapefiles_opens_its_main_file(tmp_path):
    archive = _zip(tmp_path / 'in.zip', {'readme.csv': b'a', 'data.gpkg': b'x'})
    assert mddtwr_jobs.unpack(archive, tmp_path / 'out').name == 'data.gpkg'


@pytest.mark.parametrize('members, message', [
    ({f'f{i}.csv': b'x' for i in range(mddtwr_jobs.ZIP_MAX_MEMBERS + 1)}, 'more than'),
    ({'run.exe': b'x'}, 'no dataset'),
])
def test_a_zip_is_refused_when_it_is_too_big_or_empty(tmp_path, members, message):
    with pytest.raises(_Failed, match=message):
        mddtwr_jobs.unpack(_zip(tmp_path / 'in.zip', members), tmp_path / 'out')


def test_other_files_are_opened_as_they_are_or_refused(tmp_path):
    (tmp_path / 'a.geojson').write_text('{}')
    assert mddtwr_jobs.unpack(tmp_path / 'a.geojson', tmp_path / 'x') == tmp_path / 'a.geojson'
    (tmp_path / 'a.vrt').write_text('<OGRVRTDataSource/>')
    with pytest.raises(_Failed):
        mddtwr_jobs.unpack(tmp_path / 'a.vrt', tmp_path / 'x')
    (tmp_path / 'bad.zip').write_text('not a zip')
    with pytest.raises(_Failed, match='not a valid zip'):
        mddtwr_jobs.unpack(tmp_path / 'bad.zip', tmp_path / 'x')


# ----------------------------------------------------------------- loader


def _staging(path: Path, layers: dict[str, tuple[str | None, list[str], list[tuple]]]) -> Path:
    """A GeoPackage as ogr2ogr stages one: {table: (geometry type, fields, rows)}."""
    db = sqlite3.connect(path)
    db.executescript('''
        CREATE TABLE gpkg_contents (table_name TEXT PRIMARY KEY, data_type TEXT);
        CREATE TABLE gpkg_geometry_columns (table_name TEXT, column_name TEXT, geometry_type_name TEXT,
                                            srs_id INTEGER, z INTEGER, m INTEGER);
    ''')
    for table, (geometry, fields, rows) in layers.items():
        columns = ['fid INTEGER PRIMARY KEY'] + ([f'geom BLOB'] if geometry else []) + [f'"{f}"' for f in fields]
        db.execute(f'CREATE TABLE "{table}" ({", ".join(columns)})')
        db.execute('INSERT INTO gpkg_contents VALUES (?, ?)', (table, 'features' if geometry else 'attributes'))
        if geometry:
            db.execute('INSERT INTO gpkg_geometry_columns VALUES (?, ?, ?, 2056, 0, 0)', (table, 'geom', geometry))
        for n, row in enumerate(rows, start=1):
            values = list(row)
            if geometry:
                values[0] = store.encode_geometry(values[0], 2056, with_z=True)
            marks = ', '.join('?' * (len(values) + 1))
            db.execute(f'INSERT INTO "{table}" VALUES ({marks})', [n, *values])
    db.commit()
    db.close()
    return path


def _target(tmp_path: Path) -> tuple[store.Store, dict]:
    model = describe('Police_Buildings_Target')
    return store.Store(build_store(tmp_path, 'pb_target'), model, writable=True), model


def test_layers_become_classes_and_fields_become_attributes(tmp_path):
    square = Polygon([(2624100, 1255100), (2624120, 1255100), (2624120, 1255120), (2624100, 1255120)])
    staging = _staging(tmp_path / 'staging.gpkg', {
        'gebaeude': ('POLYGON', ['regnr', 'datum', 'status', 'extra'], [
            (square, 'BG19-0142', '20190312', 'valid', 'dropped'),
            (square, 'BG26-0311', '2026-08-15', 'demolished', 'dropped'),
        ]),
        'unknown_layer': ('POINT', ['a'], [(Point(2624100, 1255100), 'x')]),
    })
    target, model = _target(tmp_path)
    report = mddtwr_jobs.load(staging, target, model, '''
        gebaeude -> Building
        gebaeude.regnr -> RegNrBuildingPermit
        gebaeude.datum -> DateBuildingPermit
        gebaeude.status -> Statusinfo
    ''')
    target.close()

    by_layer = {layer['layer']: layer for layer in report['layers']}
    building = by_layer['gebaeude']
    assert building['class'] == 'Police_Buildings_Target.SingleObjects.Building'
    assert (building['read'], building['written']) == (2, 2)
    assert building['ignored'] == ['extra']
    assert '(geometry) -> Geometry' in building['fields']
    # A value the enumeration does not know is written and reported — the validator judges.
    assert any('demolished' in p['message'] and p['count'] == 1 for p in building['problems'])
    assert by_layer['unknown_layer']['class'] is None and 'note' in by_layer['unknown_layer']
    assert report['objects'] == 2

    reopened = store.Store(tmp_path / 'pb_target.gpkg', model)
    objects = reopened.objects('Police_Buildings_Target.SingleObjects.Building')
    assert sorted(o.values['DateBuildingPermit'] for o in objects) == ['2019-03-12', '2026-08-15']
    assert all(o.values['Geometry'].equals(square) for o in objects)
    reopened.close()


def test_a_third_ordinate_is_kept_only_where_the_model_has_one(tmp_path):
    staging = _staging(tmp_path / 'staging.gpkg', {
        'PoliceNumber': ('POINT', ['PolNumber'], [(Point(2624100, 1255100, 431.5), '7')]),
    })
    target, model = _target(tmp_path)
    report = mddtwr_jobs.load(staging, target, model, '')  # equal names, no rules
    target.close()
    assert report['layers'][0]['class'].endswith('.PoliceNumber')
    reopened = store.Store(tmp_path / 'pb_target.gpkg', model)
    number = reopened.objects('Police_Buildings_Target.SingleObjects.PoliceNumber')[0]
    assert number.values['PolNumber'] == '7'
    assert not number.values['NumPos'].has_z  # LCoord is 2D
    reopened.close()


# --------------------------------------------------------------- commands


def test_staging_keeps_the_input_driver_allowlist_and_the_network_off():
    cmd = tools.ogr2ogr_stage_command(SETTINGS, source=Path('in.shp'), output_path=Path('s.gpkg'))
    assert [cmd[i + 1] for i, c in enumerate(cmd) if c == '-if'] == list(tools.ALLOWED_INPUT_DRIVERS)
    assert 'CPL_VSIL_CURL_ALLOWED_EXTENSIONS' in cmd and '-f' in cmd and cmd[cmd.index('-f') + 1] == 'GPKG'


def test_the_export_renames_columns_to_the_model_and_accepts_only_identifiers():
    cmd = tools.ogr2ogr_export_layer_command(
        SETTINGS, source=Path('t.gpkg'), table='farmshop', layer_name='FarmShop',
        columns=[('aname', 'Name'), ('aposition', 'Position')], output_format='GeoJSON',
        output_path=Path('FarmShop.geojson'))
    assert cmd[cmd.index('-sql') + 1] == 'SELECT "aname" AS "Name", "aposition" AS "Position" FROM "farmshop"'
    assert cmd[cmd.index('-if') + 1] == 'GPKG'
    for bad in ([('a" FROM x; --', 'A')], [('a', 'b c')], []):
        with pytest.raises(ValueError):
            tools.ogr2ogr_export_layer_command(SETTINGS, source=Path('t.gpkg'), table='t', layer_name='T',
                                               columns=bad, output_format='GeoJSON', output_path=Path('o'))
    with pytest.raises(ValueError):
        tools.ogr2ogr_export_layer_command(SETTINGS, source=Path('t.gpkg'), table='t', layer_name='T',
                                           columns=[('a', 'A')], output_format='PostgreSQL', output_path=Path('o'))


def test_a_file_reference_names_exactly_one_source():
    assert FileRef(job_id='j').job_id == 'j'
    for bad in ({}, {'upload_id': 'u', 'job_id': 'j'}, {'material_key': 'm', 'upload_id': 'u'}):
        with pytest.raises(ValidationError):
            FileRef(**bad)


# --------------------------------------------------------------- examples


def test_every_full_mddtwr_example_is_complete():
    examples = json.loads((MATERIAL / 'mddtwr' / 'examples.json').read_text(encoding='utf-8'))
    assert examples
    for example in examples:
        for key in ('original_data', 'source_model', 'target_model', 'mapping'):
            assert (MATERIAL / example[key]).is_file(), (example['key'], key)
        assert Path(example['original_data']).suffix in mddtwr_jobs.DATA_SUFFIXES
        assert example['output_format'] in tools.OGR_OUTPUT_FORMATS

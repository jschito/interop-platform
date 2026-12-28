"""Checking and executing a mapping.

The working stores these tests run on were created by ili2gpkg from the real
models and filled by importing the real transfer files, so a test that passes
here has gone through the same tables, columns and geometry encoding as a job on
the platform — everything except the two Java steps before and after.
"""

import pytest
from shapely.geometry import LineString, Point, Polygon

from app.services.umlt import engine, store, wfs
from app.services.umlt.model import ModelIndex

from umlt_support import (DEMO, SOLUTION_A8, SOLUTION_E2, SOLUTION_F3, SOLUTION_F4, SOLUTION_M7, SOLUTION_O4,
                          SOLUTION_Y3,
                          analyze, codes, describe, models, run, wrap)

DEMO_TEXT = DEMO.read_text(encoding='utf-8')
E2_TEXT = SOLUTION_E2.read_text(encoding='utf-8')
F3_TEXT = SOLUTION_F3.read_text(encoding='utf-8')

Y3 = wrap('ilitown', '''
        IN lc: Ilitown.Town.LandCover;
        OUT area: Citymap.Landuse.Area;
        MAP categoryMap =
          "building" -> "settlement"; "street" -> "transport"; "grassland" -> "vegetation";
          "wood" -> "vegetation"; "water" -> "water";
        END categoryMap;
        TRAFO_ACTION areaTrafo =
          IN lc; OUT area;
          MAPPING
            area->Geometry := lc->Geometry;
            area->Category := ValueMapper.map(lc->Type, categoryMap);
            area->InsuranceNo := lc->House->InsNumber;
        END areaTrafo;''')


# ------------------------------------------------------------------- check


def test_the_shipped_mappings_have_no_errors_and_no_warnings():
    for case, text in (('camp', DEMO_TEXT), ('pb', E2_TEXT), ('f3', F3_TEXT), ('ilitown', Y3),
                       ('ilitown', SOLUTION_Y3.read_text(encoding='utf-8')),
                       ('f4', SOLUTION_F4.read_text(encoding='utf-8')),
                       ('a8', SOLUTION_A8.read_text(encoding='utf-8')),
                       ('m7', SOLUTION_M7.read_text(encoding='utf-8'))):
        plan = analyze(case, text)
        assert codes(plan, 'error') == [], case
        assert codes(plan, 'warning') == [], case


def test_the_o4_solution_is_clean_but_for_the_warning_it_is_meant_to_show():
    # The value map leaves wood out on purpose: two selections deal with it.
    # The checker cannot see that, says so, and the mapping still runs.
    plan = analyze('o4', SOLUTION_O4.read_text(encoding='utf-8'))
    assert codes(plan, 'error') == []
    assert codes(plan, 'warning') == ['map-keys']


def test_coverage_counts_what_the_target_lacks_and_what_the_source_loses():
    summary = analyze('pb', E2_TEXT).coverage['summary']
    assert summary['target_mandatory_missing'] == 0
    # The construction zones, the building id and the station Ident have no place
    # in the target model.
    assert summary['source_attributes_unread'] == 8

    plan = analyze('pb', E2_TEXT)
    zones = next(r for r in plan.coverage['source'] if r['name'] == 'ConstructionZone')
    assert zones['used'] is False


def test_an_unfilled_mandatory_attribute_is_a_warning_not_an_error():
    text = E2_TEXT.replace(
        '            Building->Statusinfo := ValueMapper.map(bld->status, statusMap);\n', '')
    plan = analyze('pb', text)
    assert plan.ok  # it runs; the validation of the result gives the verdict
    assert 'mandatory' in codes(plan, 'warning')
    assert plan.coverage['summary']['target_mandatory_missing'] == 1


def test_a_class_of_the_wrong_model_is_named_as_such():
    text = E2_TEXT.replace('IN bld: Police_Buildings.Features.Buildings;',
                           'IN bld: Police_Buildings_Target.SingleObjects.Building;')
    plan = analyze('pb', text)
    message = next(d.message for d in plan.diagnostics if d.code == 'pin-side')
    assert 'class of the target model' in message


def test_boundary_lines_assigned_to_a_surface_point_to_areabuilder():
    text = E2_TEXT.replace('Building->Geometry := AreaBuilder(bldg->geom);',
                           'Building->Geometry := bld->geom;')
    plan = analyze('pb', text)
    # A point where a surface is wanted is an error; the lines-case names the remedy.
    assert 'type' in codes(plan, 'error')

    lines = wrap('pb', '''
        IN g: Police_Buildings.Features.Buildings_geom;
        OUT Building: Police_Buildings_Target.SingleObjects.Building;
        TRAFO_ACTION t = IN g; OUT Building;
          MAPPING Building->Geometry := g->geom;
        END t;''')
    message = next(d.message for d in analyze('pb', lines).diagnostics if d.code == 'type')
    assert 'Topo.areabuilder' in message


def test_free_text_into_an_enumeration_asks_for_a_value_map():
    text = E2_TEXT.replace('ValueMapper.map(bld->status, statusMap)', 'bld->status')
    assert 'enum-text' in codes(analyze('pb', text), 'warning')


def test_a_value_map_that_yields_values_the_target_does_not_know():
    text = E2_TEXT.replace('"projektiert" -> "projected"', '"projektiert" -> "planned"')
    message = next(d.message for d in analyze('pb', text).diagnostics if d.code == 'enum-map')
    assert 'planned' in message and 'valid, projected' in message


def test_a_value_map_must_cover_the_enumeration_it_translates():
    text = Y3.replace('"wood" -> "vegetation"; ', '')
    message = next(d.message for d in analyze('ilitown', text).diagnostics if d.code == 'map-keys')
    assert 'wood' in message


def test_a_function_that_is_declared_but_not_programmed_cannot_run():
    # Staub's appendix F uses Transformer.MMtoXmlDate from an application model.
    text = E2_TEXT.replace('Date.toXmlDate(bld->datumb, "YYYYMMDD")',
                           'Transformer.MMtoXmlDate(bld->datumb)')
    plan = analyze('pb', text)
    assert not plan.ok
    assert 'function' in codes(plan, 'error')


def test_an_unconnected_pin_cannot_be_read_as_a_single_object():
    text = E2_TEXT.replace('Building->RegNrBuildingPermit := bld->regnrb;',
                           'Building->RegNrBuildingPermit := poln->code;') \
                  .replace('IN bldg;\n          OUT Building;', 'IN bldg;\n          IN poln;\n          OUT Building;') \
                  .replace('bldg --- buildingTrafo.bldg;',
                           'bldg --- buildingTrafo.bldg;\n          poln --- buildingTrafo.poln;')
    plan = analyze('pb', text)
    # PoliceStation IS associated with Buildings, so this resolves through the role.
    assert plan.ok
    join = plan.actions[0].join('poln')
    assert (join.kind, join.role['name']) == ('role', 'assignedPoliceStationCode')

    lone = E2_TEXT.replace('Building->RegNrBuildingPermit := bld->regnrb;',
                           'Building->RegNrBuildingPermit := bldg->geom;')
    assert 'path-set' in codes(analyze('pb', lone), 'error')


def test_areabuilder_needs_to_know_which_surface_belongs_to_the_object():
    # Without the virtual association AND without a single point attribute to
    # fall back on, the one-argument form is ambiguous.
    text = wrap('camp', '''
        IN operator: Camp_Register.Register.operator;
        IN boundary: Camp_Register.Register.site_boundary;
        OUT Campsite: Tourism_Map.Camping.Campsite;
        TRAFO_ACTION t = IN operator; IN boundary; OUT Campsite;
          MAPPING Campsite->Perimeter := Topo.areabuilder(boundary->geom);
        END t;''')
    assert 'area-point' in codes(analyze('camp', text), 'error')


def test_convertunit_reads_both_units_from_the_models():
    assert analyze('camp', DEMO_TEXT).ok
    text = DEMO_TEXT.replace('convertUnit(site->size_a)', 'convertUnit(site->cat)')
    message = next(d.message for d in analyze('camp', text).diagnostics if d.code == 'unit')
    assert '[no unit]' in message and '[ha]' in message


def test_a_unit_mismatch_without_conversion_is_noticed():
    text = DEMO_TEXT.replace('convertUnit(site->size_a)', 'site->size_a')
    message = next(d.message for d in analyze('camp', text).diagnostics if d.code == 'unit')
    assert '[ha]' in message and '[a]' in message and 'convertUnit' in message


# ------------------------------------------------------------------ engine


def _objects(target: store.Store, model_name: str, cls: str):
    found = ModelIndex(describe(model_name)).find_class(cls)
    return found, target.objects(found['qname'])


def test_the_demo_transformation(tmp_path):
    report, target = run(tmp_path, 'camp', DEMO_TEXT)

    cls, sites = _objects(target, 'Tourism_Map', 'Campsite')
    # WHERE site->cat > 0: the closed-down site is not transferred.
    assert sorted(s.values['Name'] for s in sites) == \
        ['Alpenrose', 'Seeblick', 'Seeblick Nord', 'Waldrand']
    seeblick = next(s for s in sites if s.values['Name'] == 'Seeblick')
    assert seeblick.values['Category'] == 'comfort'           # code 4, through the value map
    assert seeblick.values['Size'] == pytest.approx(3.3)      # 330 a -> ha, units from the models
    assert seeblick.values['SeasonStart'] == '2026-04-01'     # "20260401" -> XMLDate
    assert seeblick.tid == 's1'                                # the identifier is carried over

    perimeter = seeblick.values['Perimeter']
    assert isinstance(perimeter, Polygon)
    assert perimeter.area == pytest.approx(220 * 150)
    # Seeblick and Seeblick Nord share a border that is written once in the source.
    nord = next(s for s in sites if s.values['Name'] == 'Seeblick Nord')
    assert perimeter.touches(nord.values['Perimeter'])

    # 1:n — one site, one Facility per entry of the semicolon list.
    offers = target.navigate(cls, seeblick, ModelIndex.role(cls, 'Offer'))
    assert sorted(o.values['Kind'] for o in offers) == ['pool', 'shop', 'wifi']
    waldrand = next(s for s in sites if s.values['Name'] == 'Waldrand')
    assert target.navigate(cls, waldrand, ModelIndex.role(cls, 'Offer')) == []

    provider = target.navigate(cls, seeblick, ModelIndex.role(cls, 'Provider'))
    assert [p.values['Name'] for p in provider] == ['Seeblick Camping AG']

    assert report['problems'] == []
    assert report['totals']['target_objects'] == 2 + 4 + 9
    assert {(l['role'], l['how']) for l in report['links']} == \
        {('Provider', 'rule'), ('Offer', 'same action')}
    site_row = next(r for r in report['source'] if r['name'] == 'site')
    assert (site_row['objects'], site_row['used']) == (5, 4)


def test_exercise_e2(tmp_path):
    report, target = run(tmp_path, 'pb', E2_TEXT)

    cls, buildings = _objects(target, 'Police_Buildings_Target', 'Building')
    assert len(buildings) == 6
    by_permit = {b.values['RegNrBuildingPermit']: b for b in buildings}
    assert all(isinstance(b.values['Geometry'], Polygon) and b.values['Geometry'].is_valid
               for b in buildings)

    terraced = by_permit['BG19-0142'].values['Geometry']
    assert terraced.area == pytest.approx(25 * 18)
    # The shared wall is one line in the source; both surfaces are closed anyway.
    assert terraced.touches(by_permit['BG19-0143'].values['Geometry'])

    courtyard = by_permit['BG98-0007'].values['Geometry']
    assert len(courtyard.interiors) == 1
    assert courtyard.area == pytest.approx(40 * 40 - 16 * 16)

    assert by_permit['BG26-0311'].values['Statusinfo'] == 'projected'
    assert by_permit['BG07-0031'].values['DateBuildingPermit'] == '2007-06-21'

    number_cls, numbers = _objects(target, 'Police_Buildings_Target', 'PoliceNumber')
    assert len(numbers) == 6
    of = {n.values['PolNumber']: target.navigate(number_cls, n, ModelIndex.role(number_cls, 'Object'))
          for n in numbers}
    assert all(len(v) == 1 for v in of.values())
    assert len({id(v[0]) for v in of.values()}) == 6       # one number per building
    assert of['7'][0].values['RegNrBuildingPermit'] == 'BG98-0007'
    assert {n.values['NumHAli'] for n in numbers} == {'Center'}

    assert report['problems'] == []
    unused = {r['name']: r['objects'] - r['used'] for r in report['source']}
    assert unused == {'ConstructionZone_geom': 2, 'ConstructionZone': 2,
                      'Buildings_geom': 0, 'Buildings': 0, 'PoliceStation': 0}


def test_exercise_f3(tmp_path):
    report, target = run(tmp_path, 'f3', F3_TEXT)

    # The WHERE on the two input pins splits the zones by their text.
    _, zones = _objects(target, 'Zone_Plan', 'ConstructionZone')
    _, recover = _objects(target, 'Zone_Plan', 'RecoverZone')
    assert [z.values['zone'] for z in zones] == ['W2 Wohnzone']
    assert len(recover) == 1
    assert all(isinstance(z.values['geom'], Polygon) and z.values['geom'].is_valid
               for z in [*zones, *recover])
    # The two zones share a border; each surface is closed by its own label point.
    assert zones[0].values['geom'].touches(recover[0].values['geom'])

    _, buildings = _objects(target, 'Zone_Plan', 'Buildings')
    assert len(buildings) == 6
    courtyard = next(b for b in buildings if b.values['regnrb'] == 'BG98-0007').values['geom']
    assert len(courtyard.interiors) == 1

    station_cls, stations = _objects(target, 'Zone_Plan', 'PoliceStation')
    assert len(stations) == 6
    role = ModelIndex.role(station_cls, 'numberedBuilding')
    assert all(len(target.navigate(station_cls, s, role)) == 1 for s in stations)
    assert report['problems'] == []


def test_translate_shifts_points_and_built_surfaces_alike(tmp_path):
    shifted = E2_TEXT.replace('Building->Geometry := AreaBuilder(bldg->geom);',
                              'Building->Geometry := Geometry.translate(AreaBuilder(bldg->geom), 10, 20);')                      .replace('PoliceNumber->NumPos := poln->pos;',
                              'PoliceNumber->NumPos := Geometry.translate(poln->pos, 10, 20);')
    _, plain = run(tmp_path / 'plain', 'pb', E2_TEXT)
    _, moved = run(tmp_path / 'moved', 'pb', shifted)
    for cls, attr in (('Building', 'Geometry'), ('PoliceNumber', 'NumPos')):
        before = [o.values[attr] for o in _objects(plain, 'Police_Buildings_Target', cls)[1]]
        after = [o.values[attr] for o in _objects(moved, 'Police_Buildings_Target', cls)[1]]
        assert len(before) == len(after) == 6
        for a, b in zip(before, after):
            assert [round(v - w, 6) for v, w in zip(b.bounds, a.bounds)] == [10, 20, 10, 20]
            assert b.area == pytest.approx(a.area)


def test_an_association_is_carried_over_without_a_rule(tmp_path):
    # Staub (2009), ch. 5.4.3: associations are realised automatically when the
    # associated classes are both created.
    text = E2_TEXT.replace('            PoliceNumber->Object := poln->numberedBuilding;\n', '')
    report, target = run(tmp_path, 'pb', text)
    link = report['links'][0]
    assert link['count'] == 6
    assert link['how'] == 'source association PoliceStationGebAssoc'
    cls, numbers = _objects(target, 'Police_Buildings_Target', 'PoliceNumber')
    assert all(len(target.navigate(cls, n, ModelIndex.role(cls, 'Object'))) == 1 for n in numbers)


def test_an_association_is_flattened_by_walking_a_role(tmp_path):
    report, target = run(tmp_path, 'ilitown', Y3)
    _, areas = _objects(target, 'Citymap', 'Area')
    assert len(areas) == 11
    insured = sorted(a.values['InsuranceNo'] for a in areas if a.values['InsuranceNo'])
    assert insured == ['101', '102']
    assert {a.values['Category'] for a in areas if a.values['InsuranceNo']} == {'settlement'}
    # The Building objects were read through the role, not through a pin.
    building = next(r for r in report['source'] if r['name'] == 'Building')
    assert (building['read'], building['used']) == (True, 2)


def test_a_virtual_association_joins_by_position(tmp_path):
    # The same flattening without using the modelled association: the label
    # point of a building lies inside its land-cover surface.
    text = wrap('ilitown', '''
        IN lc: Ilitown.Town.LandCover WHERE lc->Type == #building;;
        IN b: Ilitown.Town.Building;
        OUT area: Citymap.Landuse.Area;
        VIRTUAL ASSOCIATION onFootprint =
          footprint -- {1} lc;
          house -- {1} b;
          WHERE b->NumPos INSIDE lc->Geometry;
        END onFootprint;
        TRAFO_ACTION t = IN lc; IN b; OUT area;
          MAPPING
            area->Geometry := lc->Geometry;
            area->Category := "settlement";
            area->InsuranceNo := b->InsNumber;
        END t;''')
    report, target = run(tmp_path / 'inside', 'ilitown', text)
    _, areas = _objects(target, 'Citymap', 'Area')
    assert report['actions'][0]['inputs'][1]['kind'] == 'virtual'
    # In the real Ilitown data the label of building 102 sits exactly ON the edge
    # of its footprint. INSIDE means inside: a spatial join is a hypothesis about
    # the data, which is why the modelled association is the better source.
    assert sorted(a.values['InsuranceNo'] for a in areas if a.values['InsuranceNo']) == ['101']
    # `house -- {1} b` is an equijoin: the footprint without a partner is dropped ...
    assert (len(areas), report['actions'][0]['dropped']) == (1, 1)
    # ... and `{0..1}` a leftjoin: it is kept, with the partner undefined.
    _, target = run(tmp_path / 'left', 'ilitown', text.replace('house -- {1} b', 'house -- {0..1} b'))
    _, areas = _objects(target, 'Citymap', 'Area')
    assert sorted(a.values['InsuranceNo'] or '-' for a in areas) == ['-', '101']

    _, target = run(tmp_path / 'intersects', 'ilitown', text.replace('INSIDE', 'INTERSECTS'))
    _, areas = _objects(target, 'Citymap', 'Area')
    assert sorted(a.values['InsuranceNo'] for a in areas) == ['101', '102']


def test_a_virtual_association_joins_by_equal_values(tmp_path):
    text = wrap('ilitown', '''
        IN lc: Ilitown.Town.LandCover;
        IN lc2: Ilitown.Town.LandCover;
        OUT area: Citymap.Landuse.Area;
        VIRTUAL ASSOCIATION sameType =
          one -- {1} lc;
          other -- {1} lc2;
          WHERE lc->Type == lc2->Type;
        END sameType;
        TRAFO_ACTION t = IN lc; IN lc2; OUT area;
          MAPPING
            area->Geometry := lc2->Geometry;
            area->Category := "water";
        END t;''')
    report, _ = run(tmp_path, 'ilitown', text)
    # One run per pair of equal type: sum over types of n squared.
    from collections import Counter
    from umlt_support import build_store
    (tmp_path / 'again').mkdir()
    source = store.Store(build_store(tmp_path / 'again', 'ilitown_source'), describe('Ilitown'))
    types = Counter(o.values['Type'] for o in source.objects('Ilitown.Town.LandCover'))
    source.close()
    assert report['actions'][0]['runs'] == sum(n * n for n in types.values())


def test_a_value_without_a_map_entry_is_reported_with_the_object(tmp_path):
    text = E2_TEXT.replace('          "projektiert" -> "projected";\n', '')
    report, target = run(tmp_path, 'pb', text)
    problem = next(p for p in report['problems'] if p['code'] == 'map:statusMap')
    assert (problem['count'], problem['examples']) == (1, ['b5'])
    assert problem['target'] == 'Building->Statusinfo'
    _, buildings = _objects(target, 'Police_Buildings_Target', 'Building')
    assert sum(1 for b in buildings if b.values['Statusinfo'] is None) == 1


def test_a_value_the_target_does_not_allow_is_written_and_reported(tmp_path):
    # The engine does not judge; the validator will. But it says what it saw.
    text = E2_TEXT.replace('ValueMapper.map(bld->status, statusMap)', 'bld->status')
    report, target = run(tmp_path, 'pb', text)
    _, buildings = _objects(target, 'Police_Buildings_Target', 'Building')
    assert {b.values['Statusinfo'] for b in buildings} == {'gueltig', 'projektiert'}
    assert sum(p['count'] for p in report['problems'] if p['code'] == 'value') == 6


def test_a_mapping_with_errors_is_not_executed(tmp_path):
    from umlt_support import build_store
    plan = analyze('pb', E2_TEXT.replace('bld->regnrb', 'bld->nothing'))
    source_model, target_model = models('pb')
    source = store.Store(build_store(tmp_path, 'pb_source'), source_model)
    target = store.Store(build_store(tmp_path, 'pb_target'), target_model, writable=True)
    with pytest.raises(engine.TransformationError):
        engine.execute(plan, source, target)
    source.close()
    target.close()


@pytest.mark.parametrize('value,type_info,written,complains', [
    ('12', {'kind': 'numeric', 'min': '0', 'max': '99', 'decimals': 0}, 12, False),
    ('abc', {'kind': 'numeric', 'min': '0', 'max': '99', 'decimals': 0}, None, True),
    (120, {'kind': 'numeric', 'min': '0', 'max': '99', 'decimals': 0}, 120, True),
    (3.14159, {'kind': 'numeric', 'min': '0.00', 'max': '9.99', 'decimals': 2}, 3.14, False),
    ('#valid', {'kind': 'enum', 'values': ['valid', 'projected']}, 'valid', False),
    ('other', {'kind': 'enum', 'values': ['valid', 'projected']}, 'other', True),
    ('abcdef', {'kind': 'text', 'max_length': 4}, 'abcdef', True),
    (7, {'kind': 'text', 'max_length': 4}, '7', False),
    ('20190312', {'kind': 'date'}, '2019-03-12', False),
    ('yes', {'kind': 'boolean'}, True, False),
    (Point(1, 2), {'kind': 'text', 'max_length': 4}, None, True),
    (LineString([(0, 0), (1, 1)]), {'kind': 'surface', 'label': 'SURFACE'}, None, True),
    ('', {'kind': 'text'}, None, False),
])
def test_values_are_fitted_to_the_target_type(value, type_info, written, complains):
    result, problem = engine.coerce(value, type_info)
    assert result == written
    assert bool(problem) is complains


# --------------------------------------------------------------- store, WFS


def test_a_geometry_survives_the_geopackage_encoding():
    ring = Polygon([(2600000, 1200000), (2600010, 1200000), (2600010, 1200010), (2600000, 1200000)],
                   [[(2600004, 1200002), (2600006, 1200002), (2600006, 1200003), (2600004, 1200002)]])
    blob = store.encode_geometry(ring, 2056)
    assert blob[:2] == b'GP'
    assert store.decode_geometry(blob).equals(ring)
    assert store.decode_geometry(None) is None


def test_a_file_that_ili2db_did_not_create_is_refused(tmp_path):
    import sqlite3
    path = tmp_path / 'plain.gpkg'
    sqlite3.connect(path).close()
    with pytest.raises(store.StoreError):
        store.Store(path, describe('Tourism_Map'))


def _wfs(tmp_path) -> wfs.ResultWfs:
    _, target = run(tmp_path, 'camp', DEMO_TEXT)
    return wfs.ResultWfs(target, describe('Tourism_Map'), title='Demo',
                         endpoint='https://example.org/wfs', srid=2056)


def test_the_result_wfs_lists_the_classes_of_the_target_model(tmp_path):
    import xml.etree.ElementTree as ET
    body, media = _wfs(tmp_path).handle({'service': 'WFS', 'request': 'GetCapabilities'})
    assert media == 'text/xml'
    root = ET.fromstring(body)
    names = [e.text for e in root.iter('{http://www.opengis.net/wfs/2.0}Name')]
    assert names == ['app:Provider', 'app:Campsite', 'app:Facility']
    # Nothing in it betrays where the data came from.
    assert 'Camp_Register' not in body and 'UMLT' not in body.replace('(UMLT)', '')


def test_the_result_wfs_describes_a_feature_type_from_the_model(tmp_path):
    body, _ = _wfs(tmp_path).handle({'SERVICE': 'WFS', 'REQUEST': 'DescribeFeatureType',
                                     'TYPENAMES': 'app:Campsite'})
    assert '<xsd:element name="Perimeter" minOccurs="1" type="gml:SurfacePropertyType"/>' in body
    assert '<xsd:enumeration value="luxury"/>' in body
    assert '<xsd:element name="SeasonStart" minOccurs="0" type="xsd:date"/>' in body
    assert '<xsd:element name="Provider" type="gml:ReferenceType" minOccurs="1"/>' in body


def test_the_result_wfs_serves_features_as_gml_and_as_geojson(tmp_path):
    import json
    import xml.etree.ElementTree as ET
    service = _wfs(tmp_path)
    body, media = service.handle({'SERVICE': 'WFS', 'REQUEST': 'GetFeature',
                                  'TYPENAMES': 'Campsite', 'COUNT': '2'})
    assert media.startswith('application/gml+xml')
    root = ET.fromstring(body)
    assert (root.get('numberMatched'), root.get('numberReturned')) == ('4', '2')
    assert 'srsName="urn:ogc:def:crs:EPSG::2056"' in body
    assert 'xlink:href="#Provider.o1"' in body

    body, media = service.handle({'SERVICE': 'WFS', 'REQUEST': 'GetFeature', 'TYPENAMES': 'Campsite',
                                  'OUTPUTFORMAT': 'application/json'})
    collection = json.loads(body)
    assert media == 'application/json'
    assert len(collection['features']) == 4
    first = collection['features'][0]
    assert first['geometry']['type'] == 'Polygon'
    assert first['properties']['Provider'].startswith('Provider.')


def test_the_result_wfs_answers_a_bad_request_with_an_exception_report(tmp_path):
    service = _wfs(tmp_path)
    with pytest.raises(wfs.WfsError) as error:
        service.handle({'SERVICE': 'WFS', 'REQUEST': 'GetFeature', 'TYPENAMES': 'Nothing'})
    report = wfs.exception_report(error.value)
    assert 'exceptionCode="InvalidParameterValue"' in report and 'locator="TYPENAMES"' in report
    with pytest.raises(wfs.WfsError):
        service.handle({'SERVICE': 'WMS', 'REQUEST': 'GetCapabilities'})
    with pytest.raises(wfs.WfsError):
        service.handle({'SERVICE': 'WFS', 'REQUEST': 'Transaction'})

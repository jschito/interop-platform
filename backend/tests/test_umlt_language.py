"""UMLT as a language: the models it speaks about, its text, its XMI.

The reference for the text is the published grammar (Staub 2009, ch. 5.3.3), and
the strongest test of that is a transformation model somebody else wrote: the one
printed in appendix F of the dissertation parses here unchanged.
"""

import pytest

from app.services.umlt import functions, syntax, xmi
from app.services.umlt.model import ModelIndex

from umlt_support import DEMO, FIXTURES, SOLUTION_E2, describe

STAUB = (FIXTURES / 'staub_2009_appendix_f.ilit').read_text(encoding='utf-8')


# ------------------------------------------------------------------ models


def _attr(model_name: str, cls: str, attr: str) -> dict:
    index = ModelIndex(describe(model_name))
    found = index.find_class(cls)
    assert found is not None
    return ModelIndex.attribute(found, attr)


def test_the_compiled_model_yields_classes_but_not_associations_as_classes():
    names = [c['name'] for c in describe('Police_Buildings_Target')['classes']]
    assert names == ['Building', 'PoliceNumber']


def test_mandatory_is_read_from_the_use_of_a_type_not_from_its_domain():
    # `NumPos : MANDATORY LCoord` — the domain LCoord itself is optional.
    assert _attr('Police_Buildings_Target', 'PoliceNumber', 'NumPos')['mandatory'] is True
    assert _attr('Police_Buildings_Target', 'PoliceNumber', 'NumHAli')['mandatory'] is False


def test_types_are_reduced_to_what_a_mapping_needs():
    assert _attr('Police_Buildings', 'Buildings_geom', 'geom')['type']['kind'] == 'polyline'
    assert _attr('Police_Buildings_Target', 'Building', 'Geometry')['type']['kind'] == 'surface'
    assert _attr('Ilitown', 'LandCover', 'Geometry')['type']['kind'] == 'area'
    assert _attr('Police_Buildings_Target', 'Building', 'DateBuildingPermit')['type']['kind'] == 'date'
    text = _attr('Police_Buildings', 'Buildings', 'datumb')['type']
    assert (text['kind'], text['max_length']) == ('text', 8)


def test_an_enumeration_declared_as_a_domain_keeps_its_values_and_its_name():
    status = _attr('Police_Buildings_Target', 'Building', 'Statusinfo')['type']
    assert status['values'] == ['valid', 'projected']
    assert status['domain'] == 'Police_Buildings_Target.Status'


def test_units_are_known_by_the_short_name_the_model_declares():
    assert _attr('Camp_Register', 'site', 'size_a')['type']['unit'] == 'a'
    assert _attr('Tourism_Map', 'Campsite', 'Size')['type']['unit'] == 'ha'


def test_a_class_reaches_its_partner_through_the_opposite_role():
    # ASSOCIATION = numberedBuilding -<#> {1} Buildings; assignedPoliceStationCode -- {1} PoliceStation;
    index = ModelIndex(describe('Police_Buildings'))
    station = index.find_class('PoliceStation')
    building = index.find_class('Buildings')
    to_building = ModelIndex.role(station, 'numberedBuilding')
    assert to_building['target'].endswith('.Buildings')
    assert (to_building['min'], to_building['max']) == (1, 1)
    to_station = ModelIndex.role(building, 'assignedPoliceStationCode')
    assert to_station['target'].endswith('.PoliceStation')
    assert (to_station['min'], to_station['max']) == (1, 1)
    # The other side, with an open upper bound, is Police_Buildings_Target:
    # PolNum -- {0..*} PoliceNumber.
    to_numbers = ModelIndex.role(ModelIndex(describe('Police_Buildings_Target')).find_class('Building'), 'PolNum')
    assert to_numbers['max'] is None


def test_a_class_is_found_by_an_unqualified_name_only_if_that_is_unambiguous():
    index = ModelIndex(describe('Tourism_Map'))
    assert index.find_class('Campsite')['qname'] == 'Tourism_Map.Camping.Campsite'
    assert index.find_class('Nothing') is None


# -------------------------------------------------------------------- text


def test_the_transformation_model_printed_by_staub_parses_unchanged():
    mapping = syntax.parse(STAUB)
    assert mapping.name == 'MMECTNtoVMCH'
    assert [p.name for p in mapping.inputs] == ['mm', 'ectn']
    assert [a.name for a in mapping.ordered_actions()] == ['mm2vmch', 'ectn2vmch']
    assert len(mapping.maps[0].entries) == 10
    # DATAFLOW is the wiring: the action calls its pin mm1, the transformation mm.
    assert mapping.binding(mapping.actions[0], 'mm1') == 'mm'
    assert mapping.binding(mapping.actions[1], 'vmch2') == 'vmch'


def test_printing_is_stable():
    once = syntax.to_hutn(syntax.parse(STAUB))
    assert syntax.to_hutn(syntax.parse(once)) == once


@pytest.mark.parametrize('path', [DEMO, SOLUTION_E2])
def test_the_shipped_mappings_survive_every_representation(path):
    mapping = syntax.parse(path.read_text(encoding='utf-8'))
    text = syntax.to_hutn(mapping)
    assert syntax.to_hutn(xmi.parse(xmi.to_xmi(mapping))) == text
    assert syntax.normalize(mapping)
    assert syntax.to_hutn(syntax.from_json(mapping.to_json())) == text


@pytest.mark.parametrize('source,printed', [
    ('a->g .inside. AreaBuilder(b->g)', 'a->g INSIDE AreaBuilder(b->g)'),
    ('a->g inside Topo.areabuilder(b->g, a->p)', 'a->g INSIDE Topo.areabuilder(b->g, a->p)'),
    ("String.concatenator(a->b, ' ', \"q\")", 'String.concatenator(a->b, " ", "q")'),
    ('NOT (a->x == 1 OR b->y <> "z") AND c->k >= -2.5*(d->v+1)',
     'NOT (a->x == 1 OR b->y != "z") AND c->k >= -2.5 * (d->v + 1)'),
    ('x->a - x->b - 3', 'x->a - x->b - 3'),
    ('x->a - (x->b - 3)', 'x->a - (x->b - 3)'),
    ('#valid', '#valid'),
])
def test_expressions_print_in_one_canonical_form(source, printed):
    assert syntax.format_expr(syntax.parse_expression(source)) == printed
    assert syntax.format_expr(syntax.parse_expression(printed)) == printed


def test_a_syntax_error_names_the_line_and_what_was_expected():
    text = 'MAPPING MODEL X =\n  TOPIC T =\n    ACTIVITY A =\n      TRANSFORMATION Tr =\n        IN a;\n'
    with pytest.raises(syntax.UmltSyntaxError) as error:
        syntax.parse(text)
    assert error.value.line == 5
    assert 'needs a class' in error.value.message


def test_an_end_that_closes_the_wrong_block_is_reported():
    text = STAUB.replace('END mm2vmch;', 'END ectn2vmch;', 1)
    with pytest.raises(syntax.UmltSyntaxError) as error:
        syntax.parse(text)
    assert "does not close 'mm2vmch'" in error.value.message


def test_normalising_renames_action_pins_to_the_pins_they_are_wired_to():
    mapping = syntax.parse(STAUB)
    assert syntax.normalize(mapping)
    first = mapping.actions[0]
    assert [p.name for p in first.inputs] == ['mm']
    assert first.assignments[0].target == ['vmch', 'Site']
    assert syntax.format_expr(first.assignments[0].expr) == 'mm->Site'
    # Two actions feeding one output pin is fine: names only have to be unique per action.
    assert [p.name for p in mapping.actions[1].outputs] == ['vmch']


def test_the_editor_state_rejects_names_that_would_change_the_meaning_of_the_text():
    state = syntax.parse(DEMO.read_text(encoding='utf-8')).to_json()
    state['actions'][0]['name'] = 'x; END x; TRAFO_ACTION y'
    with pytest.raises(syntax.UmltSyntaxError):
        syntax.from_json(state)


# --------------------------------------------------------------------- XMI


def test_xmi_uses_the_namespace_the_mdwfs_protocol_names():
    document = xmi.to_xmi(syntax.parse(STAUB))
    assert 'xmlns:xmi="http://schema.omg.org/spec/XMI/2.1"' in document
    for metaclass in ('TransformationActivity', 'StructuredTransformation',
                      'TransformationAction', 'MappingRule', 'AssignmentDefinition',
                      'TransformationValueMap'):
        assert f'umlt:{metaclass}' in document


def test_xmi_keeps_selection_and_virtual_association():
    mapping = syntax.parse(SOLUTION_E2.read_text(encoding='utf-8'))
    back = xmi.parse(xmi.to_xmi(mapping))
    assert syntax.format_expr(back.virtual_associations[0].where) == \
        'bld->geom INSIDE AreaBuilder(bldg->geom)'
    demo = xmi.parse(xmi.to_xmi(syntax.parse(DEMO.read_text(encoding='utf-8'))))
    assert syntax.format_expr(demo.inputs[0].where) == 'site->cat > 0'


def test_xml_with_a_doctype_is_refused_before_it_is_parsed():
    bomb = ('<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaaaaaaaa">'
            '<!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;">]><x>&b;</x>')
    with pytest.raises(syntax.UmltSyntaxError):
        xmi.parse(bomb)


# --------------------------------------------------------------- catalogue


def test_the_functions_of_the_literature_are_all_there():
    # Fichtinger (2011), table 12.
    for name in ('ValueMapper.map', 'String.subString', 'String.concatenator',
                 'Integer.parseString', 'Topo.polygonbuilder', 'Topo.areabuilder',
                 'Geometry.boundary', 'Geometry.area', 'Type.isOfType'):
        fn = functions.lookup(name)
        assert fn is not None and fn.origin == 'literature', name


def test_the_spellings_of_the_lecture_slides_resolve_to_the_same_functions():
    assert functions.lookup('AreaBuilder') is functions.lookup('Topo.areabuilder')
    assert functions.lookup('ValueMapper') is functions.lookup('ValueMapper.map')
    assert functions.lookup('convertUnit').origin == 'lecture'


@pytest.mark.parametrize('source,target,factor', [
    ('a', 'ha', 0.01), ('cm2', 'm2', 1e-4), ('km', 'm', 1000.0), ('kmh', 'ms', 1 / 3.6),
])
def test_units_convert_within_one_quantity(source, target, factor):
    assert functions.unit_factor(source, target) == pytest.approx(factor)


def test_units_of_different_quantities_do_not_convert():
    assert functions.unit_factor('m', 'm2') is None
    assert functions.unit_factor('m', None) is None


@pytest.mark.parametrize('text,pattern,expected', [
    ('20190312', 'YYYYMMDD', '2019-03-12'),
    ('12.03.2019', None, '2019-03-12'),
    ('2019-03-12', None, '2019-03-12'),
    ('20191312', 'YYYYMMDD', None),   # month 13
    ('soon', None, None),
])
def test_dates_written_as_text(text, pattern, expected):
    assert functions.parse_date(text, pattern) == expected

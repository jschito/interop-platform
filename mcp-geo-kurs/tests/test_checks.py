"""The argument checks: what a language model may pass, and what it hears when it may not."""

import pytest

from geo_kurs.checks import (
    ArgumentError,
    canton_code,
    check_bbox_lv95,
    check_select,
    sparql_string,
)


def test_a_value_cannot_close_the_sparql_literal():
    lit = sparql_string('Kirche" ) } DROP ALL #', 'begriff')
    assert lit == '"Kirche\\" ) } DROP ALL #"'
    # the only unescaped quotes are the two that delimit the literal
    assert lit.replace('\\"', '').count('"') == 2


def test_a_backslash_is_escaped_before_the_quote():
    assert sparql_string('a\\"b', 'x') == '"a\\\\\\"b"'


@pytest.mark.parametrize('value', ['', '   ', 'x' * 81, 'a\nb'])
def test_empty_long_or_multiline_values_are_refused(value):
    with pytest.raises(ArgumentError):
        sparql_string(value, 'begriff')


def test_canton_codes():
    assert canton_code(' zh ') == 'ZH'
    with pytest.raises(ArgumentError, match='Kantonskürzel'):
        canton_code('Zürich')


def test_a_valid_box_passes():
    assert check_bbox_lv95([2695000, 1243000, 2698000, 1246000]) == (2695000, 1243000, 2698000, 1246000)


def test_degrees_are_recognised_as_such():
    with pytest.raises(ArgumentError, match='Grad'):
        check_bbox_lv95([8.7, 47.3, 8.8, 47.4])


def test_a_box_larger_than_five_kilometres_names_the_limit():
    with pytest.raises(ArgumentError, match='5000 × 5000'):
        check_bbox_lv95([2680000, 1230000, 2730000, 1280000])


def test_swapped_corners_and_foreign_coordinates_are_refused():
    with pytest.raises(ArgumentError, match='E_min < E_max'):
        check_bbox_lv95([2698000, 1243000, 2695000, 1246000])
    with pytest.raises(ArgumentError, match='nicht in der Schweiz'):
        check_bbox_lv95([3000000, 1243000, 3001000, 1244000])


def test_a_select_passes_and_loses_its_semicolon():
    assert check_select('SELECT 1;  ') == 'SELECT 1'
    assert check_select('WITH a AS (SELECT 1) SELECT * FROM a').startswith('WITH')
    assert check_select('-- comment\nSELECT 1').endswith('SELECT 1')


@pytest.mark.parametrize('sql', [
    'DELETE FROM kg.cultural_property',
    'UPDATE kg.cultural_property SET name = 1',
    'DROP TABLE kg.cultural_property',
    '/* SELECT */ INSERT INTO x VALUES (1)',
])
def test_anything_but_a_query_is_refused(sql):
    with pytest.raises(ArgumentError, match='nur Abfragen'):
        check_select(sql)


def test_a_second_statement_is_refused():
    with pytest.raises(ArgumentError, match='nur eine Anweisung'):
        check_select('SELECT 1; DELETE FROM x')

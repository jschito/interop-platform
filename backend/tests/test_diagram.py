"""The two corrections to ili2py's class diagram (services/diagram.py)."""

from pathlib import Path

from app.services import diagram

FIXTURES = Path(__file__).parent / 'fixtures' / 'umlt'

# What ili2py 0.0.1 wrote for Police_Buildings with -m Police_Buildings (captured).
ILI2PY_OUTPUT = '''```mermaid
---
title: Police_Buildings
---
classDiagram
direction LR
namespace Police_Buildings_Features {
    class Police_Buildings_Features_ConstructionZone_geom["ConstructionZone_geom"]{
    geom[0..1]: TYPE
    }
    class Police_Buildings_Features_ConstructionZone["ConstructionZone"]{
    Ident[0..1]: Number
    geom[0..1]: LocCoord
    zone[0..1]: String
    }
    class Police_Buildings_Features_Buildings_geom["Buildings_geom"]{
    geom[0..1]: TYPE
    }
}
```'''


def test_the_models_a_file_declares_are_found_and_imports_are_not():
    text = '''INTERLIS 2.3;
/* MODEL Commented_Out */
MODEL First (en) AT "http://x" VERSION "1" =
  IMPORTS GeometryCHLV95_V1;  !! MODEL NotThisOne
END First.
CONTRACTED MODEL Second AT "http://x" VERSION "1" =
END Second.
TYPE MODEL Third AT "http://x" VERSION "1" =
END Third.
'''
    assert diagram.declared_models(text) == ['First', 'Second', 'Third']


def test_the_shipped_models_declare_themselves():
    material = Path(__file__).resolve().parents[2] / 'shared_data'
    assert diagram.read_declared_models(material / 'Police_Buildings.ili') == ['Police_Buildings']
    assert diagram.read_declared_models(material / 'Cultural_Heritage_Points.ili') == ['Cultural_Heritage_Points']


def test_inline_geometry_types_are_named():
    labels = diagram.anonymous_type_labels(FIXTURES / 'Police_Buildings.imd', ['Police_Buildings'])
    text, count = diagram.name_anonymous_types(ILI2PY_OUTPUT, labels)
    assert count == 2
    assert 'TYPE' not in text
    assert text.count('geom[0..1]: POLYLINE') == 2
    # named domains and everything else stay as ili2py wrote them
    assert 'geom[0..1]: LocCoord' in text and 'zone[0..1]: String' in text


def test_a_diagram_without_anonymous_types_is_left_alone():
    text, count = diagram.name_anonymous_types('classDiagram\n  class A["A"]{\n  x[1]: String\n  }', {})
    assert count == 0 and text.endswith('x[1]: String\n  }')

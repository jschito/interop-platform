"""Reading what ISOS_V2 is made of: class hierarchies, BAGs of structures, multilingual texts.

The store and the engine are tested on Sites_Test (fixtures/umlt/Sites_Test.ili), the
same constructs as ISOS_V2 in small; the model description and the checker also on
the real ISOS_V2.
"""

from app.services.umlt import check, store, syntax, wfs
from app.services.umlt.model import ModelIndex

from umlt_support import SOLUTION_M7_ISOS, analyze, build_store, codes, describe, run, wrap

POINT = 'Cultural_Heritage_Points.Heritage.HeritagePoint'

ONE_PER_SITE = '''
        IN s: Sites_Test.{cls};
        OUT p: Cultural_Heritage_Points.Heritage.HeritagePoint;
        TRAFO_ACTION t =
          IN s; OUT p;
          MAPPING
            p->Source := #ISOS;
            p->SourceId := s->Id;
            p->Description := s->Name;
            p->Canton := s->Cantons->Code;
            p->Municipality := String.join(s->Municipalities->Name, ", ");
            p->Significance := #national;
            p->Position := s->Position;
        END t;'''

ONE_PER_MUNICIPALITY = wrap('sites', '''
        IN s: Sites_Test.Full.Site;
        IN m: Sites_Test.Base.Municipality;
        OUT p: Cultural_Heritage_Points.Heritage.HeritagePoint;
        TRAFO_ACTION t =
          IN s; IN m; OUT p;
          MAPPING
            p->Source := #ISOS;
            p->SourceId := s->Id + "-" + m->Name;
            p->Description := s->Name;
            p->Canton := s->Cantons->Code;
            p->Municipality := m->Name;
            p->Significance := #national;
            p->Position := s->Position;
        END t;''')


def _points(target: store.Store) -> dict[str, dict]:
    return {o.values['SourceId']: o.values for o in target.objects(POINT)}


# ------------------------------------------------------------------ model


def test_an_extended_class_has_the_attributes_it_inherits():
    index = ModelIndex(describe('ISOS_V2'))
    extended = index.classes['ISOS_V2.ISOS.Ortsbild']
    base = index.classes['ISOS_V2.ISOSBase.Ortsbild']
    assert extended['extends'] == 'ISOS_V2.ISOSBase.Ortsbild'
    assert 'ISOS_V2.ISOS.Ortsbild' in base['subclasses']
    names = [a['name'] for a in extended['attributes']]
    assert {'id', 'name', 'kantone', 'gemeinde', 'portrait'} <= set(names)
    assert names.index('id') < names.index('portrait'), 'inherited attributes come first'
    gemeinde = index.attribute(extended, 'gemeinde')
    assert gemeinde['inherited_from'] == 'ISOS_V2.ISOSBase.Ortsbild'
    assert gemeinde['type']['kind'] == 'bag'
    assert gemeinde['type']['struct'] == 'ISOS_V2.ISOSBase.Gemeinde'


def test_a_multilingual_text_is_read_as_text_and_a_single_structure_is_no_bag():
    index = ModelIndex(describe('ISOS_V2'))
    site = index.classes['ISOS_V2.ISOSBase.Ortsbild']
    assert index.attribute(site, 'name')['type']['kind'] == 'text'
    assert index.attribute(site, 'name')['type']['multilingual'] is True
    assert index.attribute(site, 'aufnahmezeitpunkt')['type']['kind'] == 'structure'


# ---------------------------------------------------------------- checker


def test_the_isos_solution_warns_only_about_the_canton_bag():
    # The canton is read from the first element of the BAG on purpose (no site
    # lies in two cantons, and the target holds one code); the checker says so.
    plan = analyze('isos', SOLUTION_M7_ISOS.read_text(encoding='utf-8'))
    assert codes(plan, 'error') == []
    assert codes(plan, 'warning') == ['bag-first']


def test_string_join_reads_all_elements_without_a_warning():
    plan = analyze('sites', wrap('sites', ONE_PER_SITE.format(cls='Full.Site')))
    messages = [d.message for d in plan.diagnostics if d.code == 'bag-first']
    assert len(messages) == 1 and 'Cantons' in messages[0], messages


def test_writing_into_a_class_hierarchy_is_still_refused():
    text = '''MAPPING MODEL T =
  IMPORTS UNQUALIFIED UMLT;
  IMPORTS Cultural_Heritage_Points, Sites_Test;
  TOPIC T =
    ACTIVITY A =
      TRANSFORMATION Tr =
        IN p: Cultural_Heritage_Points.Heritage.HeritagePoint;
        OUT s: Sites_Test.Full.Site;
        TRAFO_ACTION t =
          IN p; OUT s;
          MAPPING
            s->Id := p->SourceId;
        END t;
      END Tr;
    END A;
  END T;
END T.
'''
    plan = check.analyze(syntax.parse(text), describe('Cultural_Heritage_Points'), describe('Sites_Test'))
    assert 'class-unsupported' in codes(plan, 'error')


# ------------------------------------------------------------------ store


def test_a_class_and_its_extension_share_one_table(tmp_path):
    source = store.Store(build_store(tmp_path, 'sites_source'), describe('Sites_Test'))
    base = source.objects('Sites_Test.Base.Site')
    full = source.objects('Sites_Test.Full.Site')
    assert sorted(o.tid for o in base) == ['s1', 's2', 's3']
    assert sorted(o.tid for o in full) == ['s2', 's3']
    assert {o.cls for o in base} == {'Sites_Test.Base.Site', 'Sites_Test.Full.Site'}
    # counted exactly: a subclass object is not counted for its base class
    assert source.count('Sites_Test.Base.Site') == 1
    assert source.count('Sites_Test.Full.Site') == 2
    s3 = next(o for o in full if o.tid == 's3')
    assert next(o for o in base if o.tid == 's3') is s3, 'one object, whichever pin reads it'
    assert s3.values['Portrait'] == 'Two villages that grew together'
    source.close()


def test_bags_of_structures_and_multilingual_texts_are_read(tmp_path):
    source = store.Store(build_store(tmp_path, 'sites_source'), describe('Sites_Test'))
    sites = {o.tid: o for o in source.objects('Sites_Test.Base.Site')}
    assert sites['s1'].values['Name'] == 'Old Mill', 'the text without a language'
    assert [m.values['Name'] for m in sites['s3'].values['Municipalities']] == ['Meinier', 'Choulex']
    assert [c.values['Code'] for c in sites['s3'].values['Cantons']] == ['GE']
    # GeoJSON of the WFS: a structure becomes nested JSON, not a Python repr
    assert wfs._plain(sites['s3'].values['Cantons']) == [{'Code': 'GE'}]
    source.close()


# ----------------------------------------------------------------- engine


def test_first_element_and_string_join(tmp_path):
    report, target = run(tmp_path, 'sites', wrap('sites', ONE_PER_SITE.format(cls='Full.Site')))
    points = _points(target)
    assert set(points) == {'2', '3'}
    assert points['3']['Municipality'] == 'Meinier, Choulex'
    assert points['3']['Canton'] == 'GE'
    assert points['2']['Description'] == 'Castle Hill'
    assert report['actions'][0]['runs'] == 2


def test_a_pin_on_the_base_class_runs_for_the_extended_objects_too(tmp_path):
    report, target = run(tmp_path, 'sites', wrap('sites', ONE_PER_SITE.format(cls='Base.Site')))
    assert set(_points(target)) == {'1', '2', '3'}
    rows = {r['cls']: r for r in report['source']}
    assert rows['Sites_Test.Base.Site']['objects'] == 1
    assert rows['Sites_Test.Full.Site']['objects'] == 2


def test_a_structure_pin_runs_once_per_element_of_the_bag(tmp_path):
    report, target = run(tmp_path, 'sites', ONE_PER_MUNICIPALITY)
    assert report['actions'][0]['runs'] == 3
    assert sorted(v['Municipality'] for v in _points(target).values()) == ['Aarau', 'Choulex', 'Meinier']

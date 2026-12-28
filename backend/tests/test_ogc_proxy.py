"""What the OGC document proxy will and will not fetch.

The page needs a proxy because ``connect-src 'self'`` and CORS both stand in the
way of reading a capabilities document in the browser. That makes this the one
place in the platform where a URL from the client turns into an outbound request,
so the tests here are about the fence rather than about OGC: the host allowlist,
the things that look like an allowlisted host and are not, and the fact that a
permitted server cannot redirect us somewhere else.
"""

import asyncio

import httpx
import pytest

from app.services import ogc

HOSTS = ogc.allowed_hosts()


def test_accepts_an_allowlisted_service_and_normalises_it():
    url = ogc.validate_url(
        'https://WMS.geo.admin.ch/?SERVICE=WMS&REQUEST=GetCapabilities#frag', HOSTS
    )
    # Host lower-cased, fragment dropped, query kept verbatim.
    assert url == 'https://wms.geo.admin.ch/?SERVICE=WMS&REQUEST=GetCapabilities'


def test_the_allowlist_covers_the_hosts_a_service_names_in_its_capabilities():
    """A service may answer from one host and publish another for its operations.

    geodienste.ch does exactly that: its capabilities live on `geodienste.ch`
    while every GetFeature/GetFeatureInfo URL inside them points at
    `wfs.geodienste.ch`. Allowing only the first one breaks the exercise at the
    second step, which is why both belong here.
    """
    assert ogc.validate_url('https://geodienste.ch/db/av_0/deu?SERVICE=WFS', HOSTS)
    assert ogc.validate_url('https://wfs.geodienste.ch/av_0/deu?SERVICE=WFS', HOSTS)


def test_accepts_a_path_and_repeated_parameters():
    url = ogc.validate_url(
        'https://sgx.geodatenzentrum.de/wcs_dgm200_inspire'
        '?SERVICE=WCS&REQUEST=GetCoverage&SUBSET=E(410000,430000)&SUBSET=N(1,2)',
        HOSTS,
    )
    assert url.startswith('https://sgx.geodatenzentrum.de/wcs_dgm200_inspire?')
    assert url.count('SUBSET=') == 2


@pytest.mark.parametrize(
    'url',
    [
        # The hosts that merely look like one of ours.
        'https://wms.geo.admin.ch.evil.example/?SERVICE=WMS',
        'https://evil-wms.geo.admin.ch.example/?SERVICE=WMS',
        'https://geo.admin.ch/?SERVICE=WMS',
        'https://xwms.geo.admin.ch/?SERVICE=WMS',
        # Credentials, so the host the parser sees is not the host httpx would use.
        'https://wms.geo.admin.ch@evil.example/',
        'https://evil.example@wms.geo.admin.ch/',
        # The internal network and the local machine.
        'https://127.0.0.1/',
        'https://localhost/',
        'https://10.0.0.5/',
        'https://169.254.169.254/latest/meta-data/',
        'https://db/',
        # Other schemes and other ports.
        'http://wms.geo.admin.ch/',
        'file:///etc/passwd',
        'gopher://wms.geo.admin.ch/',
        'https://wms.geo.admin.ch:8443/',
        'https://wms.geo.admin.ch:22/',
        # Malformed input.
        'https://wms.geo.admin.ch:notaport/',
        'https://wms.geo.admin.ch/ path',
        'https://evil.example\\@wms.geo.admin.ch/',
        '',
        '   ',
    ],
)
def test_refuses_everything_that_is_not_an_allowlisted_service(url):
    with pytest.raises(ogc.OgcUrlError):
        ogc.validate_url(url, HOSTS)


def test_refuses_a_url_longer_than_the_cap():
    with pytest.raises(ogc.OgcUrlError):
        ogc.validate_url(
            'https://wms.geo.admin.ch/?q=' + 'a' * ogc.MAX_URL_LENGTH, HOSTS
        )


def test_extra_hosts_are_parsed_and_rubbish_is_dropped():
    hosts = ogc.allowed_hosts(' Wfs.Example.ORG , 10.1.2.3, not a host, , https://x.example ')
    assert 'wfs.example.org' in hosts
    assert '10.1.2.3' not in hosts
    assert 'not a host' not in hosts
    # The built-in list is still there.
    assert 'wms.geo.admin.ch' in hosts
    assert ogc.validate_url('https://wfs.example.org/?SERVICE=WFS', hosts)


@pytest.mark.parametrize(
    'content_type,expected',
    [
        ('text/xml; charset=UTF-8', True),
        ('application/xml', True),
        ('application/json; subtype=geojson', True),
        ('application/gml+xml; version=3.2', True),
        ('application/vnd.ogc.se_xml', True),
        ('text/plain', True),
        ('image/png', False),
        ('image/tiff', False),
        ('application/octet-stream', False),
        ('', False),
    ],
)
def test_textual_responses_are_the_ones_the_page_can_read(content_type, expected):
    assert ogc.is_textual(content_type) is expected


def test_decode_uses_the_declared_charset_then_the_xml_declaration():
    assert ogc.decode_body('Gebäude'.encode('latin-1'), 'text/xml; charset=ISO-8859-1') == 'Gebäude'
    xml = '<?xml version="1.0" encoding="ISO-8859-1"?><a>Gebäude</a>'.encode('latin-1')
    assert 'Gebäude' in ogc.decode_body(xml, 'text/xml')
    # No declaration anywhere: UTF-8, and a BOM does not leak into the text.
    assert ogc.decode_body('﻿{"a": 1}'.encode('utf-8'), 'application/json') == '{"a": 1}'
    # An undecodable byte is replaced rather than raising — a parse error in the
    # browser is a better outcome than a 500 on this page.
    assert ogc.decode_body(b'\xff\xfe abc', 'text/plain')


# --------------------------------------------------------------- fetching


def _fetch(url, hosts=HOSTS, *, handler, **kwargs):
    transport = httpx.MockTransport(handler)
    return asyncio.run(ogc.fetch(url, hosts, transport=transport, **kwargs))


def test_fetch_returns_the_document_in_an_envelope():
    def handler(request: httpx.Request) -> httpx.Response:
        # The operator's contact comes from the caller (Settings.outbound_user_agent);
        # the service itself names nobody.
        assert request.headers['user-agent'] == ogc.DEFAULT_USER_AGENT
        assert 'contact' not in request.headers['user-agent']
        return httpx.Response(200, text='<WMS_Capabilities/>', headers={'content-type': 'text/xml'})

    payload = _fetch('https://wms.geo.admin.ch/?REQUEST=GetCapabilities', handler=handler)
    assert payload['status'] == 200
    assert payload['body'] == '<WMS_Capabilities/>'
    assert payload['size'] == len('<WMS_Capabilities/>')


def test_a_service_exception_is_a_result_not_a_failure():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            400,
            text='<ServiceExceptionReport><ServiceException code="LayerNotDefined"/>'
            '</ServiceExceptionReport>',
            headers={'content-type': 'application/vnd.ogc.se_xml'},
        )

    payload = _fetch('https://wms.geo.admin.ch/?REQUEST=GetMap', handler=handler)
    assert payload['status'] == 400
    assert 'LayerNotDefined' in payload['body']


def test_an_image_comes_back_as_type_and_size_only():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b'\x89PNG' + b'\x00' * 500,
                              headers={'content-type': 'image/png'})

    payload = _fetch('https://wms.geo.admin.ch/?REQUEST=GetMap', handler=handler)
    assert payload['body'] is None
    assert payload['content_type'] == 'image/png'
    assert payload['size'] == 504


def test_a_response_over_the_cap_is_abandoned_rather_than_buffered():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b'x' * 5000, headers={'content-type': 'text/xml'})

    with pytest.raises(ogc.OgcResponseTooLarge):
        _fetch('https://wms.geo.admin.ch/', handler=handler, max_bytes=1000)


def test_a_redirect_is_followed_only_while_it_stays_on_the_allowlist():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == 'wms.geo.admin.ch':
            return httpx.Response(302, headers={'location': 'https://wmts.geo.admin.ch/caps.xml'})
        return httpx.Response(200, text='<Capabilities/>', headers={'content-type': 'text/xml'})

    payload = _fetch('https://wms.geo.admin.ch/', handler=handler)
    assert payload['url'] == 'https://wmts.geo.admin.ch/caps.xml'
    assert payload['body'] == '<Capabilities/>'


def test_a_redirect_off_the_allowlist_is_refused():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={'location': 'https://evil.example/secret'})

    with pytest.raises(ogc.OgcUrlError):
        _fetch('https://wms.geo.admin.ch/', handler=handler)


def test_a_redirect_loop_ends():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={'location': 'https://wms.geo.admin.ch/next'})

    with pytest.raises(ogc.OgcUrlError):
        _fetch('https://wms.geo.admin.ch/', handler=handler)


# --------------------------------------------------------------- caching


def test_cache_returns_within_the_ttl_and_respects_its_budget():
    cache = ogc.ResponseCache(ttl_seconds=60, max_bytes=100, max_entry_bytes=60)
    cache.put('a', {'body': 'a'}, 50)
    assert cache.get('a') == {'body': 'a'}
    # Over the per-entry cap: not stored at all.
    cache.put('big', {'body': 'b'}, 61)
    assert cache.get('big') is None
    # Over the total budget: the least recently used entry goes.
    cache.put('b', {'body': 'b'}, 60)
    assert cache.get('a') is None
    assert cache.get('b') == {'body': 'b'}


def test_cache_expires():
    cache = ogc.ResponseCache(ttl_seconds=-1, max_bytes=100, max_entry_bytes=100)
    cache.put('a', {'body': 'a'}, 1)
    assert cache.get('a') is None

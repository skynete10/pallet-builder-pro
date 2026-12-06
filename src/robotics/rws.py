"""Read-only Robot Web Services client for optional RobotStudio connections."""
from html.parser import HTMLParser
from http.cookiejar import CookieJar
from pathlib import Path
import re
import ssl
from urllib.parse import urlsplit
from urllib.request import (build_opener, HTTPDigestAuthHandler, HTTPBasicAuthHandler, HTTPSHandler,
                            HTTPPasswordMgrWithDefaultRealm, HTTPCookieProcessor, HTTPRedirectHandler, Request)


class StateFields(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fields, self.key = {}, None

    def handle_starttag(self, tag, attrs):
        if tag == 'span':
            self.key = dict(attrs).get('class')

    def handle_endtag(self, tag):
        if tag == 'span':
            self.key = None

    def handle_data(self, data):
        if self.key:
            self.fields[self.key] = self.fields.get(self.key, '') + data.strip()


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def read_virtual_controller(address, username, password, version='1', unit='ROB_1', ca_file=None):
    url = urlsplit(address)
    if (version not in ('1', '2') or url.scheme not in ('http', 'https') or not url.hostname or url.username
            or url.path not in ('', '/') or url.query or url.fragment or not re.fullmatch(r'[A-Za-z0-9_-]+', unit)):
        raise ValueError('Enter a controller origin and a valid mechanical unit.')
    if version == '2' and url.scheme != 'https':
        raise ValueError('OmniCore requires HTTPS with a trusted certificate.')
    origin = f'{url.scheme}://{url.netloc}'
    credentials = HTTPPasswordMgrWithDefaultRealm()
    credentials.add_password(None, origin, username, password)
    authentication = HTTPBasicAuthHandler if version == '2' else HTTPDigestAuthHandler
    tls = ssl.create_default_context(cafile=str(Path(ca_file)) if ca_file else None)
    opener = build_opener(authentication(credentials), HTTPCookieProcessor(CookieJar()),
                          HTTPSHandler(context=tls), NoRedirect())
    accept = 'application/xhtml+xml' + (';v=2.0' if version == '2' else '')

    def fields(route):
        parser = StateFields()
        with opener.open(Request(origin + route, headers={'Accept': accept}, method='GET'), timeout=5) as reply:
            parser.feed(reply.read(512_000).decode('utf-8'))
        return parser.fields

    joints = fields(f'/rw/motionsystem/mechunits/{unit}/jointtarget')
    return {'joints': [float(joints[f'rax_{i}']) for i in range(1, 7)],
            'controller': fields('/rw/panel/ctrlstate'),
            'rapid': fields('/rw/rapid/execution')}

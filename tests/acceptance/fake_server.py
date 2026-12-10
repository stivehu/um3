import hashlib
import hmac
import json
import socketserver
import threading
import uuid
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

CSRF_TOKEN = 'fake-csrf-token'
SESSION_COOKIE_NAME = 'PHPSESSID'
SESSION_COOKIE_VALUE = 'fake-logged-in-session'
LOGIN_PATH = '/myuser/login'
LOGIN_PAGE = '<html><head><meta name="csrf-token" content="%s"></head><body></body></html>' % CSRF_TOKEN
TIMESTAMP_FORMAT = '%Y-%m-%d %H:%M:%S.%f'
NOT_EXISTS_ENTRY = 'Not exists entry'
EVENT_NAME = 'Teszt verseny'
RFID_NOT_FOUND_MESSAGE = 'No Item found with rfid %s'
TIME_SERVER_HOLD_SECONDS = 6
# a lefagyott szerver ennyi ideig tartja nyitva a kapcsolatot válasz nélkül (vagy a szerver leállításáig)
STALLED_SERVER_HOLD_SECONDS = 10
PICKED_UP_STATE = 'Kiadva'
NOT_PICKED_UP_STATE = 'Még nem vette fel'

# A timelaps Entry tábla oszlopai: a Yii REST "create" a teljes modellt adja
# vissza, a nem küldött mezők null értékkel.
TIMING_ENTRY_COLUMNS = ['id', 'lastname', 'firstname', 'settlement', 'nickname', 'showable', 'zip', 'addr',
                        'email', 'telephnum', 'birthsday', 'remark', 'rfid', 'startnum',
                        'category0_id', 'category1_id', 'category2_id', 'category3_id', 'category4_id',
                        'category5_id', 'category6_id', 'category7_id', 'category8_id', 'category9_id',
                        'distance_id', 'fragment', 'parsed', 'stoptime', 'arrived', 'checkin', 'pickedUp',
                        'inTheBox', 'chipControll', 'banned', 'rfid2']


class FakeRaceServer:
    """A timelaps (timing szerver) és a nevezesV2 (nevezési oldal) um3 által
    használt végpontjainak memóriabeli másolata egy valódi HTTP szerveren.

    A válaszok formátuma a két Yii2 alkalmazás viselkedését követi: a
    timelaps a nevező adatait kétszer JSON-kódolva adja, a void actionök üres
    törzzsel térnek vissza, a nevezési oldal bejelentkezés nélkül üres
    törzsű 302-vel válaszol."""

    def __init__(self):
        self.timing_entries = []
        self.registrations = {}
        self.distances = []
        self.genders = []
        self.agegroups = []
        self.users = {}
        self.created_entries = []
        self.laptimers = {}
        self.requests = []
        # True: a szerver fogadja a kapcsolatot, de válasz nélkül bontja (leállt backend, szakadt hálózat)
        self.down = False
        # True: a szerver fogadja a kérést, de nem válaszol (lefagyott backend)
        self.stalled = False
        self.login_page = LOGIN_PAGE
        self.__release = threading.Event()
        self.__lock = threading.Lock()
        self.__httpd = ThreadingHTTPServer(('127.0.0.1', 0), self.__handler_class())
        self.__thread = threading.Thread(target=self.__httpd.serve_forever, daemon=True)

    @property
    def address(self):
        host, port = self.__httpd.server_address
        return '%s:%d' % (host, port)

    def start(self):
        self.__thread.start()

    def stop(self):
        self.__release.set()
        self.__httpd.shutdown()
        self.__httpd.server_close()

    def requested_paths(self):
        with self.__lock:
            return [request['path'] for request in self.requests]

    def requests_to(self, path):
        with self.__lock:
            return [request for request in self.requests if request['path'] == path]

    def timing_entry(self, startnum):
        return next(entry for entry in self.timing_entries if entry['startnum'] == startnum)

    def __record(self, method, path, query, form):
        with self.__lock:
            self.requests.append({'method': method, 'path': path, 'query': query, 'form': form})

    def __handler_class(self):
        server = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                pass

            def do_GET(self):
                self.__dispatch('GET', {})

            def do_POST(self):
                length = int(self.headers.get('Content-Length', 0))
                body = self.rfile.read(length).decode('utf-8')
                self.__dispatch('POST', {key: values[0] for key, values in parse_qs(body).items()})

            def __dispatch(self, method, form):
                url = urlsplit(self.path)
                path = '/' + '/'.join(part for part in url.path.split('/') if part)
                query = {key: values[0] for key, values in parse_qs(url.query).items()}
                server._FakeRaceServer__record(method, path, query, form)
                if server.stalled:
                    server._FakeRaceServer__release.wait(STALLED_SERVER_HOLD_SECONDS)
                if server.down or server.stalled:
                    self.close_connection = True
                    return
                route = ROUTES.get((method, path))
                if route is None:
                    self.send_json(404, {'name': 'Not Found', 'message': 'Page not found.', 'status': 404})
                    return
                route(server, self, query, form)

            def is_logged_in(self):
                return '%s=%s' % (SESSION_COOKIE_NAME, SESSION_COOKIE_VALUE) in self.headers.get('Cookie', '')

            def send_body(self, status, body, content_type='application/json; charset=UTF-8', headers=None):
                data = body.encode('utf-8')
                self.send_response(status)
                self.send_header('Content-Type', content_type)
                self.send_header('Content-Length', str(len(data)))
                for name, value in (headers or {}).items():
                    self.send_header(name, value)
                self.end_headers()
                self.wfile.write(data)

            def send_json(self, status, data):
                self.send_body(status, json.dumps(data))

            def send_empty(self, status=200, headers=None):
                self.send_body(status, '', headers=headers)

            def send_http_exception(self, status, name, message):
                self.send_json(status, {'name': name, 'message': message, 'code': 0, 'status': status})

            def redirect_to_login(self):
                self.send_empty(302, {'Location': LOGIN_PATH})

        return Handler


def _find_by_rfid(server, rfid):
    return next((entry for entry in server.timing_entries if rfid in (entry['rfid'], entry.get('rfid2'))), None)


def _entry_dependies(entry, timestamp=None):
    return {
        'distance': entry['distance'],
        'startnum': entry['startnum'],
        'firstname': entry['firstname'],
        'lastname': entry['lastname'],
        'gender': entry['gender'],
        'agegroup': entry['agegroup'],
        'pickedUp': entry['pickedUp'],
        'pickedupstate': PICKED_UP_STATE if entry['pickedUp'] else NOT_PICKED_UP_STATE,
        'message': '',
        'timestamp': timestamp,
    }


def _send_double_encoded(handler, data):
    handler.send_json(200, json.dumps(data))


def _rfid_not_found(handler, rfid):
    handler.send_http_exception(404, 'Not Found', RFID_NOT_FOUND_MESSAGE % rfid)


def view_by_rfid(server, handler, query, form):
    entry = _find_by_rfid(server, query['rfid'])
    if entry is None:
        _rfid_not_found(handler, query['rfid'])
        return
    _send_double_encoded(handler, _entry_dependies(entry))


def update_by_rfid(server, handler, query, form):
    entry = _find_by_rfid(server, query['rfid'])
    if entry is None:
        _rfid_not_found(handler, query['rfid'])
        return
    entry['pickedUp'] = query['state'] == 'up'
    handler.send_empty()


def create_timestamp_from_rfid(server, handler, query, form):
    # a timelaps az ismeretlen chip olvasását is rögzíti, és 200-zal "Not exists entry" üzenetet ad
    event_uuid = query.get('event_uuid', str(uuid.uuid4()))
    if event_uuid not in server.laptimers:
        server.laptimers[event_uuid] = {'rfid': query['rfid'], 'timestamp': datetime.now().strftime(TIMESTAMP_FORMAT)}
    entry = _find_by_rfid(server, query['rfid'])
    if entry is None:
        _send_double_encoded(handler, {'message': NOT_EXISTS_ENTRY})
        return
    _send_double_encoded(handler, _entry_dependies(entry, server.laptimers[event_uuid]['timestamp']))


def list_in_the_box(server, handler, query, form):
    in_the_box = sorted(entry['startnum'] for entry in server.timing_entries if entry['inTheBox'])
    handler.send_json(200, [{'startnum': startnum} for startnum in in_the_box])


def _find_for_box(server, mode, id):
    for entry in server.timing_entries:
        if (mode == 'startnum' and str(entry['startnum']) == id) or (mode == 'rfid' and entry['rfid'] == id):
            return entry
    return None


def set_in_the_box(server, handler, query, form):
    entry = _find_for_box(server, query['mode'], query['id'])
    if entry is not None:
        entry['inTheBox'] = True
    handler.send_empty()


def id_is_exist(server, handler, query, form):
    entry = _find_for_box(server, query['mode'], query['id'])
    handler.send_json(200, entry is not None and entry['inTheBox'])


def _name_by_id(items, id):
    return next(item['name'] for item in items if str(item['id']) == id)


def _unique_errors(server, form):
    errors = []
    for field, label in (('startnum', 'Startnum'), ('rfid', 'Rfid')):
        taken = {str(entry[field]) for entry in server.timing_entries}
        if form.get(field) in taken:
            errors.append({'field': field, 'message': '%s "%s" has already been taken.' % (label, form[field])})
    return errors


def create_entry(server, handler, query, form):
    errors = _unique_errors(server, form)
    if errors:
        handler.send_json(422, errors)
        return
    entry = {column: None for column in TIMING_ENTRY_COLUMNS}
    entry.update(form)
    entry['id'] = len(server.created_entries) + 1
    server.created_entries.append(entry)
    server.timing_entries.append({
        'rfid': form['rfid'], 'startnum': int(form['startnum']), 'firstname': form['firstname'],
        'lastname': form['lastname'], 'distance': _name_by_id(server.distances, form['distance_id']),
        'gender': _name_by_id(server.genders, form['category0_id']),
        'agegroup': _name_by_id(server.agegroups, form['category1_id']), 'pickedUp': False, 'inTheBox': False})
    handler.send_json(201, entry)


def distance_index(server, handler, query, form):
    handler.send_json(200, server.distances)


def agegroup_index(server, handler, query, form):
    handler.send_json(200, server.agegroups)


def gender_index(server, handler, query, form):
    handler.send_json(200, server.genders)


def event_data(server, handler, query, form):
    handler.send_json(200, {'id': int(query['id']), 'eventName': EVENT_NAME})


def distance_data(server, handler, query, form):
    # a timelaps /entry/get-distance-data válasza rajt előtt: a futam felvett rajtszámú nevezői
    distance_name = _name_by_id(server.distances, form['distance_id'])
    handler.send_json(200, [{'startnum': entry['startnum'], 'lastname': entry['lastname'],
                             'firstname': entry['firstname'], 'nickname': None, 'team': False, 'started': False,
                             'pickedUp': True, 'distances': distance_name, 'catshort': ''}
                            for entry in server.timing_entries
                            if entry['pickedUp'] and entry['distance'] == distance_name])


def login_page(server, handler, query, form):
    handler.send_body(200, server.login_page, 'text/html; charset=UTF-8')


def login(server, handler, query, form):
    username = form.get('login-form[login]')
    valid = form.get('_csrf') == CSRF_TOKEN and server.users.get(username) == form.get('login-form[password]')
    if not valid:
        handler.send_body(200, server.login_page, 'text/html; charset=UTF-8')
        return
    handler.send_empty(302, {'Location': '/', 'Set-Cookie': '%s=%s; Path=/' % (SESSION_COOKIE_NAME,
                                                                             SESSION_COOKIE_VALUE)})


def admin_index(server, handler, query, form):
    if not handler.is_logged_in():
        handler.redirect_to_login()
        return
    handler.send_body(200, '<html><body>admin</body></html>', 'text/html; charset=UTF-8')


def view_from_startnum(server, handler, query, form):
    if not handler.is_logged_in():
        handler.redirect_to_login()
        return
    registration = server.registrations.get(query['startnum'])
    if registration is None:
        handler.send_http_exception(404, 'Not Found', 'Not exists entry')
        return
    handler.send_json(200, {'result': 200, 'response': dict(registration)})


def update_rfid_from_startnum(server, handler, query, form):
    if not handler.is_logged_in():
        handler.redirect_to_login()
        return
    registration = server.registrations.get(query['startnum'])
    if registration is None:
        handler.send_http_exception(404, 'Not Found', '')
        return
    owner = next((other for other in server.registrations.values() if other['rfid'] == query['rfid']), None)
    if owner is not None:
        handler.send_http_exception(450, 'Error', 'Double rfid. Check: %s' % owner['startnum'])
        return
    registration['rfid'] = query['rfid']
    handler.send_json(200, {'result': 200})


ROUTES = {
    ('GET', '/api/entry/view-by-rfid'): view_by_rfid,
    ('GET', '/api/entry/update-by-rfid'): update_by_rfid,
    ('GET', '/api/entry/create-timestamp-from-rfid'): create_timestamp_from_rfid,
    ('GET', '/api/entry/listinthebox'): list_in_the_box,
    ('GET', '/api/entry/setinthebox'): set_in_the_box,
    ('GET', '/api/entry/idisexist'): id_is_exist,
    ('POST', '/api/entry/create'): create_entry,
    ('GET', '/api/distance/index'): distance_index,
    ('GET', '/api/category/agegroup-index'): agegroup_index,
    ('GET', '/api/category/gender-index'): gender_index,
    ('GET', '/api/otherdata/view'): event_data,
    ('POST', '/entry/get-distance-data'): distance_data,
    ('GET', LOGIN_PATH): login_page,
    ('POST', LOGIN_PATH): login,
    ('GET', '/user/admin/index'): admin_index,
    ('GET', '/api/entry/view-from-startnum'): view_from_startnum,
    ('GET', '/api/entry/update-rfid-from-startnum'): update_rfid_from_startnum,
}


class FakeTimeServer:
    """A Timesync TimeServer protokollja: a kliens kérése ("<időbélyeg> <nonce>")
    elé a saját (itt rögzített) idejét írja, és a közös jelszóval HMAC-SHA256
    aláírást fűz hozzá. `answering=False` esetén fogadja a kapcsolatot, de nem
    válaszol (lefagyott vagy leálló időszerver), majd `hold_seconds` után bontja."""

    def __init__(self, server_time, password, answering=True, hold_seconds=TIME_SERVER_HOLD_SECONDS):
        self.server_time = server_time
        self.password = password
        self.answering = answering
        self.hold_seconds = hold_seconds
        self.__release = threading.Event()
        fake = self

        class Handler(socketserver.BaseRequestHandler):
            def handle(self):
                client_request = self.request.recv(1024).decode()
                if fake.answering:
                    message = '%s %s' % (fake.server_time, client_request)
                    signature = hmac.new(fake.password.encode(), message.encode(), hashlib.sha256).hexdigest()
                    self.request.sendall(('%s %s' % (message, signature)).encode())
                else:
                    fake._FakeTimeServer__release.wait(fake.hold_seconds)

        self.__server = socketserver.ThreadingTCPServer(('127.0.0.1', 0), Handler)
        self.__server.daemon_threads = True
        self.__thread = threading.Thread(target=self.__server.serve_forever, daemon=True)

    @property
    def port(self):
        return self.__server.server_address[1]

    def start(self):
        self.__thread.start()

    def stop(self):
        self.__release.set()
        self.__server.shutdown()
        self.__server.server_close()

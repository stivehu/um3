import json

import pytest, pytest_mock
import requests

from src.models.ResultModel import ResultModel, format_time, result_row_cells, scoreboard_name, \
    scoreboard_result_text, scoreboard_detail_text, runner_scoreboard, RESULT_TIMEOUT_SECONDS

SERVER = 'http://192.168.0.115'
DISTANCES = [{'id': 4, 'name': '10 km'}, {'id': 3, 'name': '5 km'}]
OTHERDATA = {'id': 1, 'eventName': 'Teszt verseny'}
ELEK_ENTRY = {'distance': '10 km', 'startnum': 101, 'firstname': 'Elek', 'lastname': 'Teszt',
              'gender': 'Férfi', 'agegroup': '31-40 év', 'pickedUp': True}
MALE = 1
FEMALE = 2
AGE_30 = 6
AGE_40 = 7


def record(startnum, gender, agegroup, circletimesum, **extra):
    row = {'startnum': startnum, 'lastname': 'Futó', 'firstname': str(startnum), 'nickname': None,
           'category0_id': gender, 'category1_id': agegroup, 'circletimesum': circletimesum, 'circlenum': 1,
           'givedup': False, 'started': True, 'lengthbase': False, 'laplen': None, 'fragment': None,
           'catpos': 1, 'catshort': 'F3', 'event_name': 'Cél', 'team': False}
    row.update(extra)
    return row


ELEK_RECORD = record(101, MALE, AGE_40, '300', lastname='Teszt', firstname='Elek', nickname='Elő')
RECORDS_10KM = [record(150, FEMALE, AGE_30, '100'), record(160, MALE, AGE_30, '200'), ELEK_RECORD]
PICKED_5KM = [{'startnum': 201, 'lastname': 'Nagy', 'firstname': 'Béla', 'started': False, 'team': False,
               'catshort': 'F1'}]


def response(mocker, status_code=200, body=None, reason='OK'):
    result = mocker.Mock(status_code=status_code, reason=reason)
    if isinstance(body, Exception):
        result.json.side_effect = body
    else:
        result.json.return_value = body
    return result


@pytest.fixture
def server(mocker):
    """A timelaps meglévő végpontjai: futamlista, versenyadatok, chip → nevező (kétszer JSON-kódolva),
    és a futamonkénti eredménysorok (POST /entry/get-distance-data)."""
    mocker.patch('src.models.SettingsModel.SettingsModel.get_server_ip', return_value="192.168.0.115")
    fake = mocker.Mock()
    fake.get_routes = {
        SERVER + '/api/distance/index': lambda: response(mocker, body=DISTANCES),
        SERVER + '/api/otherdata/view?id=1': lambda: response(mocker, body=OTHERDATA),
        SERVER + '/api/entry/view-by-rfid?rfid=ELEK': lambda: response(mocker, body=json.dumps(ELEK_ENTRY)),
    }
    fake.distance_rows = {'4': RECORDS_10KM, '3': PICKED_5KM}

    def get(url, timeout):
        assert timeout == RESULT_TIMEOUT_SECONDS
        route = fake.get_routes.get(url)
        if route is None:
            return response(mocker, 404, {'name': 'Not Found', 'message': 'No Item found with rfid X'},
                            'Not Found')
        return route()

    def post(url, data, timeout):
        assert url == SERVER + '/entry/get-distance-data'
        assert timeout == RESULT_TIMEOUT_SECONDS
        return response(mocker, body=fake.distance_rows[str(data['distance_id'])])

    fake.get = mocker.patch('src.models.ResultModel.requests.get', side_effect=get)
    fake.post = mocker.patch('src.models.ResultModel.requests.post', side_effect=post)
    return fake


def test_fetch_result_board_collects_every_distance(server):
    board, error = ResultModel().fetch_result_board()

    assert error == ''
    assert board == {'eventName': 'Teszt verseny', 'distances': [
        {'id': 4, 'name': '10 km', 'rows': RECORDS_10KM},
        {'id': 3, 'name': '5 km', 'rows': PICKED_5KM},
    ]}


def test_fetch_result_board_without_event_data(server):
    del server.get_routes[SERVER + '/api/otherdata/view?id=1']

    board, error = ResultModel().fetch_result_board()

    assert board['eventName'] is None
    assert len(board['distances']) == 2


def test_fetch_result_board_fails_when_distance_list_fails(server, mocker):
    server.get_routes[SERVER + '/api/distance/index'] = lambda: response(mocker, 500, ValueError(),
                                                                         'Internal Server Error')

    assert ResultModel().fetch_result_board() == (None, 'Internal Server Error')


def test_fetch_result_board_fails_when_distance_rows_fail(server, mocker):
    server.post.side_effect = lambda url, data, timeout: response(mocker, 200, ValueError())

    assert ResultModel().fetch_result_board() == (None, 'Server error')


def test_fetch_result_board_on_network_error(server):
    server.get.side_effect = requests.ConnectionError('refused')

    assert ResultModel().fetch_result_board() == (None, 'refused')


def test_fetch_scoreboard_computes_places_from_distance_rows(server):
    data, error = ResultModel().fetch_scoreboard('ELEK')

    assert error == ''
    assert data == {'lastname': 'Teszt', 'nickname': 'Elő', 'firstname': 'Elek', 'startnum': 101,
                    'distanceName': '10 km', 'lengthbase': False, 'hasPlace': True, 'result': '00:05:00',
                    'absolutePos': 3, 'genderPos': 2, 'agePos': 1}
    server.post.assert_called_once()


def test_fetch_scoreboard_of_unknown_chip_returns_server_message(server):
    assert ResultModel().fetch_scoreboard('UNKNOWN') == (None, 'No Item found with rfid X')


def test_runner_scoreboard_before_start_has_no_place():
    entry = dict(ELEK_ENTRY, distance='5 km', startnum=201, firstname='Béla', lastname='Nagy')

    data = runner_scoreboard(entry, PICKED_5KM)

    assert data['hasPlace'] is False
    assert data['result'] is None
    assert data['absolutePos'] is None
    assert scoreboard_name(data) == 'Nagy Béla'


def test_runner_scoreboard_of_runner_missing_from_rows_uses_entry_data():
    data = runner_scoreboard(ELEK_ENTRY, [record(150, FEMALE, AGE_30, '100')])

    assert data['hasPlace'] is False
    assert scoreboard_name(data) == 'Teszt Elek'
    assert data['distanceName'] == '10 km'


def test_runner_scoreboard_of_given_up_runner_has_no_place():
    data = runner_scoreboard(ELEK_ENTRY, [dict(ELEK_RECORD, givedup=True)])

    assert data['hasPlace'] is False


def test_runner_scoreboard_without_age_group_has_no_age_place():
    data = runner_scoreboard(ELEK_ENTRY, [dict(ELEK_RECORD, category1_id=None)])

    assert data['absolutePos'] == 1
    assert data['agePos'] is None


def test_runner_scoreboard_of_lap_counting_distance_shows_length():
    row = dict(ELEK_RECORD, lengthbase=True, laplen=400, circlenum=3, fragment=150)

    data = runner_scoreboard(ELEK_ENTRY, [row])

    assert data['lengthbase'] is True
    assert data['result'] == '1350 méter'


@pytest.mark.parametrize('seconds, expected', [
    (None, '00:00:00'),
    (0, '00:00:00'),
    (3723, '01:02:03'),
    ('200', '00:03:20'),
    ('200.6', '00:03:20'),
])
def test_format_time(seconds, expected):
    assert format_time(seconds) == expected


def test_result_row_cells_of_started_runner():
    row = {'started': True, 'catpos': 2, 'catshort': 'F3', 'startnum': 101, 'lastname': 'Teszt',
           'firstname': 'Elek', 'nickname': None, 'team': False, 'givedup': False, 'circletimesum': '200',
           'event_name': 'Cél'}

    assert result_row_cells(row, 5) == ['5', '2', 'F3', '101', 'Teszt Elek', '00:03:20', 'Cél']


def test_result_row_cells_of_runner_given_up_with_nickname():
    row = {'started': True, 'catshort': 'N1', 'startnum': 7, 'lastname': 'Kiss', 'firstname': 'Anna',
           'nickname': 'Panni', 'team': False, 'givedup': True, 'circletimesum': 60, 'event_name': '2. kör'}

    assert result_row_cells(row, 1) == ['1', '', 'N1', '7', 'Kiss "Panni" Anna - feladta', '00:01:00', '2. kör']


def test_result_row_cells_before_start():
    row = {'started': False, 'catshort': 'F1', 'startnum': 9, 'lastname': 'Csapat', 'firstname': 'Tag 1, Tag 2',
           'nickname': None, 'team': True}

    assert result_row_cells(row, 3) == ['', '', 'F1', '9', 'Csapat', '00:00:00', 'Még nem rajtolt el']


def test_scoreboard_name():
    assert scoreboard_name({'lastname': 'Kiss', 'firstname': 'Anna', 'nickname': None}) == 'Kiss Anna'
    assert scoreboard_name({'lastname': 'Kiss', 'firstname': 'Anna', 'nickname': 'Panni'}) == 'Kiss "Panni" Anna'


def test_scoreboard_result_text():
    assert scoreboard_result_text({'hasPlace': True, 'lengthbase': False, 'result': '00:03:20'}) == \
           'Idő: 00:03:20'
    assert scoreboard_result_text({'hasPlace': True, 'lengthbase': True, 'result': '1200 méter'}) == \
           'Táv: 1200 méter'
    assert scoreboard_result_text({'hasPlace': False, 'lengthbase': False, 'result': None}) == \
           'Még nincs helyezés'


RUNNER = {'lastname': 'Teszt', 'nickname': None, 'firstname': 'Elek', 'startnum': 101, 'distanceName': '10 km',
          'lengthbase': False, 'hasPlace': True, 'result': '00:03:20', 'absolutePos': 1, 'genderPos': 2,
          'agePos': 3}


def test_scoreboard_detail_text():
    assert scoreboard_detail_text(RUNNER) == \
           'Teszt Elek (101) · 10 km\n' \
           'Idő: 00:03:20 · Abszolút hely: 1 · Nemek szerinti helyezés: 2 · Korcsoportos hely: 3'


def test_scoreboard_detail_text_without_age_group():
    assert scoreboard_detail_text(dict(RUNNER, agePos=None)).endswith('Nemek szerinti helyezés: 2')


def test_scoreboard_detail_text_without_place():
    data = dict(RUNNER, hasPlace=False, result=None, absolutePos=None, genderPos=None, agePos=None)

    assert scoreboard_detail_text(data) == 'Teszt Elek (101) · 10 km\nMég nincs helyezés'

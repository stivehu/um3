import json

import requests

from src.models.RemoteApiModel import RemoteApiModel

# egy futam összes eredménysora: a többi végpont 1 mp-énél tovább várunk rá
RESULT_TIMEOUT_SECONDS = 5
INVALID_JSON_ERROR = 'Server error'
SECONDS_PER_HOUR = 3600
SECONDS_PER_MINUTE = 60
NOT_STARTED_TIME = '00:00:00'
NOT_STARTED_TEXT = 'Még nem rajtolt el'
GIVEN_UP_SUFFIX = ' - feladta'
NO_PLACE_TEXT = 'Még nincs helyezés'
TIME_RESULT_FORMAT = 'Idő: %s'
LENGTH_RESULT_FORMAT = 'Táv: %s'
DETAIL_SEPARATOR = ' · '
RUNNER_FORMAT = '%s (%s)'
ABSOLUTE_POS_FORMAT = 'Abszolút hely: %s'
GENDER_POS_FORMAT = 'Nemek szerinti helyezés: %s'
AGE_POS_FORMAT = 'Korcsoportos hely: %s'
LENGTH_FORMAT = '%d méter'


class ResultModel(object):
    """Az Eredmény kijelző adatai a timelaps meglévő végpontjaiból: futamlista (`/api/distance/index`),
    a verseny neve (`/api/otherdata/view`), futamonként az eredménysorok (`POST /entry/get-distance-data`,
    a timelaps `views/entry/result.php` adatforrása) és chip → nevező (`/api/entry/view-by-rfid`).
    A lekérdezések blokkolnak: háttérszálon kell hívni őket."""

    def __init__(self):
        self.__remoteApi = RemoteApiModel()

    def fetch_result_board(self):
        distances, error = self.__get(self.__remoteApi.get_distance_link())
        if distances is None:
            return None, error
        board_distances = []
        for distance in distances:
            rows, error = self.__distance_rows(distance['id'])
            if rows is None:
                return None, error
            board_distances.append({'id': distance['id'], 'name': distance['name'], 'rows': rows})
        return {'eventName': self.__event_name(), 'distances': board_distances}, ''

    def fetch_scoreboard(self, rfid):
        entry, error = self.__get(self.__remoteApi.get_entry_from_rfid(rfid))
        if entry is None:
            return None, error
        # a view-by-rfid a nevező adatait kétszer JSON-kódolva adja
        entry = json.loads(entry)
        distances, error = self.__get(self.__remoteApi.get_distance_link())
        if distances is None:
            return None, error
        distance = next((item for item in distances if item['name'] == entry['distance']), None)
        rows = []
        if distance is not None:
            rows, error = self.__distance_rows(distance['id'])
            if rows is None:
                return None, error
        return runner_scoreboard(entry, rows), ''

    # a verseny neve csak fejléc: hiánya (pl. nincs Otherdata sor) nem akadályozza a listát
    def __event_name(self):
        event, error = self.__get(self.__remoteApi.get_event_data_url())
        if not isinstance(event, dict):
            return None
        return event.get('eventName')

    def __distance_rows(self, distance_id):
        return self.__request(lambda: requests.post(self.__remoteApi.get_distance_data_url(),
                                                    data={'distance_id': distance_id},
                                                    timeout=RESULT_TIMEOUT_SECONDS))

    def __get(self, url):
        return self.__request(lambda: requests.get(url, timeout=RESULT_TIMEOUT_SECONDS))

    @staticmethod
    def __request(send):
        try:
            response = send()
        except IOError as exc:
            return None, str(exc)
        if response.status_code != 200:
            return None, ResultModel.__error_message(response)
        try:
            return response.json(), ''
        except ValueError:
            return None, INVALID_JSON_ERROR

    @staticmethod
    def __error_message(response):
        try:
            body = response.json()
        except ValueError:
            return response.reason
        if isinstance(body, dict) and body.get('message'):
            return body['message']
        return response.reason


def format_time(seconds):
    if not seconds:
        return NOT_STARTED_TIME
    total = int(float(seconds))
    hours = total // SECONDS_PER_HOUR
    minutes = total % SECONDS_PER_HOUR // SECONDS_PER_MINUTE
    return '%02d:%02d:%02d' % (hours, minutes, total % SECONDS_PER_MINUTE)


def _text(value):
    return '' if value is None else str(value)


# Csapatnál csak a csapatnév (`lastname`), a tagok neve a `firstname`-ben van
def result_row_name(row):
    if row.get('team'):
        return row['lastname']
    return scoreboard_name(row)


def result_row_cells(row, position):
    """Egy eredménysor cellái (abszolút hely, korcsoportos hely, korcsoport, rajtszám, név, összidő, táv),
    a timelaps `views/entry/result.php` megjelenítése szerint."""
    started = bool(row.get('started'))
    name = result_row_name(row) + (GIVEN_UP_SUFFIX if row.get('givedup') else '')
    return [
        str(position) if started else '',
        _text(row.get('catpos')),
        _text(row.get('catshort')),
        _text(row.get('startnum')),
        name,
        format_time(row.get('circletimesum')) if started else NOT_STARTED_TIME,
        _text(row.get('event_name')) if started else NOT_STARTED_TEXT,
    ]


def scoreboard_name(data):
    if data.get('nickname'):
        return '%s "%s" %s' % (data['lastname'], data['nickname'], data['firstname'])
    return '%s %s' % (data['lastname'], data['firstname'])


def scoreboard_result_text(data):
    if not data['hasPlace']:
        return NO_PLACE_TEXT
    result_format = LENGTH_RESULT_FORMAT if data['lengthbase'] else TIME_RESULT_FORMAT
    return result_format % data['result']


def scoreboard_detail_text(data):
    """A beolvasott futó két sora: név (rajtszám) és futam, alatta az eredmény és a helyezések."""
    runner = DETAIL_SEPARATOR.join([RUNNER_FORMAT % (scoreboard_name(data), data['startnum']),
                                    _text(data.get('distanceName'))])
    places = [scoreboard_result_text(data)]
    for text_format, place in ((ABSOLUTE_POS_FORMAT, data.get('absolutePos')),
                               (GENDER_POS_FORMAT, data.get('genderPos')),
                               (AGE_POS_FORMAT, data.get('agePos'))):
        if place is not None:
            places.append(text_format % place)
    return runner + '\n' + DETAIL_SEPARATOR.join(places)


def _number(value):
    return int(float(value or 0))


def runner_scoreboard(entry, rows):
    """A beolvasott futó adatai és helyezései a futama eredménysoraiból (a timelaps `entry/scoreboard`
    számítása szerint): abszolút hely a sorrend, a nemek szerinti a `category0_id`, a korcsoportos a
    `category0_id` + `category1_id` szerint. A rajt előtti (felvett rajtszámos) sorokban, a sorok
    közül hiányzó vagy feladott futónak nincs helyezése. A futót a rajtszáma azonosítja: a sorokban
    csak az első chip (`rfid`) szerepel."""
    data = {'lastname': entry['lastname'], 'nickname': None, 'firstname': entry['firstname'],
            'startnum': entry['startnum'], 'distanceName': entry['distance'], 'lengthbase': False,
            'hasPlace': False, 'result': None, 'absolutePos': None, 'genderPos': None, 'agePos': None}
    index = next((index for index, row in enumerate(rows) if str(row.get('startnum')) == str(entry['startnum'])),
                 None)
    if index is None:
        return data
    row = rows[index]
    data.update(lastname=row['lastname'], firstname=row['firstname'], nickname=row.get('nickname'))
    if 'circletimesum' not in row or row.get('givedup'):
        return data
    lengthbase = bool(row.get('lengthbase'))
    if lengthbase:
        result = LENGTH_FORMAT % (_number(row.get('laplen')) * _number(row.get('circlenum'))
                                  + _number(row.get('fragment')))
    else:
        result = format_time(row.get('circletimesum'))
    preceding = rows[:index + 1]
    gender = row.get('category0_id')
    agegroup = row.get('category1_id')
    data.update(lengthbase=lengthbase, hasPlace=True, result=result, absolutePos=index + 1,
                genderPos=sum(1 for other in preceding if other.get('category0_id') == gender))
    if agegroup:
        data['agePos'] = sum(1 for other in preceding
                             if other.get('category0_id') == gender and other.get('category1_id') == agegroup)
    return data

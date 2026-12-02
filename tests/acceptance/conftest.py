from configparser import ConfigParser

import pytest
from PyQt6 import QtCore
from PyQt6.QtGui import QKeyEvent
from PyQt6.QtWidgets import QApplication

# A QtWebEngineWidgets-et (ShowResultWindow) a QApplication előtt kell importálni.
from src.controller.ApplicationWindow import ApplicationWindow
from tests.acceptance.fake_reader import FakeRfidReader
from tests.acceptance.fake_server import FakeRaceServer

CHIP_ELEK = 'E28011606000020C1A2B3C01'
CHIP_ANNA = 'E28011606000020C1A2B3C02'
CHIP_UNKNOWN = 'E28011606000020C1A2B3CFF'
CHIP_NEW = 'E28011606000020C1A2B3C10'

USERNAME = 'admin'
PASSWORD = 'titok'

SCAN_INTERVAL_MS = 50
WAIT_AFTER_READ_MS = 300
WAIT_TIMEOUT_MS = 5000
UNREACHABLE_SERVER = '127.0.0.1:1'
# ennyi újabb olvasási kísérletet várunk ki, mielőtt kimondjuk, hogy valami megmaradt vagy nem történt meg
SCANS_TO_OBSERVE = 3
INDICATOR_X = 5
MODAL_POLL_MS = 50
MODAL_POLL_ATTEMPTS = 100


@pytest.fixture
def race_server():
    server = FakeRaceServer()
    server.distances = [{'id': 3, 'name': '5 km'}, {'id': 4, 'name': '10 km'}]
    server.genders = [{'id': 1, 'name': 'Férfi'}, {'id': 2, 'name': 'Nő'}]
    server.agegroups = [
        {'id': 8, 'name': '19-30 év', 'minage': 19, 'maxage': 30, 'sortid': 2},
        {'id': 6, 'name': '31-40 év', 'minage': 31, 'maxage': 40, 'sortid': 3},
        {'id': 2, 'name': '7-18 év', 'minage': 7, 'maxage': 18, 'sortid': 1},
    ]
    server.timing_entries = [
        {'rfid': CHIP_ELEK, 'startnum': 101, 'firstname': 'Elek', 'lastname': 'Teszt', 'distance': '10 km',
         'gender': 'Férfi', 'agegroup': '31-40 év', 'pickedUp': False, 'inTheBox': False},
        {'rfid': CHIP_ANNA, 'startnum': 102, 'firstname': 'Anna', 'lastname': 'Kiss', 'distance': '5 km',
         'gender': 'Nő', 'agegroup': '19-30 év', 'pickedUp': True, 'inTheBox': True},
    ]
    server.registrations = {
        '201': {'firstname': 'Béla', 'lastname': 'Nagy', 'rfid': None, 'distance': '21 km', 'startnum': '201',
                'payed': True},
        '202': {'firstname': 'Éva', 'lastname': 'Szabó', 'rfid': None, 'distance': '21 km', 'startnum': '202',
                'payed': True},
        '203': {'firstname': 'Ottó', 'lastname': 'Fekete', 'rfid': CHIP_ANNA, 'distance': '10 km',
                'startnum': '203', 'payed': False},
    }
    server.users = {USERNAME: PASSWORD}
    server.start()
    yield server
    server.stop()


@pytest.fixture
def rfid_reader(monkeypatch):
    reader = FakeRfidReader()
    monkeypatch.setattr('src.chafonrfid.Chafonrfid.SerialTransport', reader.open)
    return reader


class UmConf:
    """A munkakönyvtárbeli um.conf, amit a SettingsModel minden példánya beolvas."""

    def __init__(self, path):
        self.path = path

    # a fájl tartalmát betű szerint kezeljük: a jelszóban lehet '%' is
    def set(self, **values):
        config = ConfigParser(interpolation=None)
        config.read(self.path)
        for key, value in values.items():
            config['DEFAULT'][key] = str(value)
        with open(self.path, 'w') as config_file:
            config.write(config_file)

    def get(self, key):
        config = ConfigParser(interpolation=None)
        config.read(self.path)
        return config['DEFAULT'][key]


@pytest.fixture
def um_conf(tmp_path, monkeypatch, race_server):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv('NO_PROXY', '127.0.0.1,localhost')
    conf = UmConf(tmp_path / 'um.conf')
    conf.set(serverip=race_server.address,
             entrysiteurl='http://%s/' % race_server.address,
             chipcontrollinterval=SCAN_INTERVAL_MS,
             chipcontrollwaitafterread=WAIT_AFTER_READ_MS,
             automaximizeopeningwindow=False,
             autoresizewindow=False,
             commport='/dev/ttyUSB0',
             resultsendmode='online',
             offlineresultfile=tmp_path / 'results.csv')
    return conf


@pytest.fixture
def main_window(um_conf, rfid_reader, qtbot):
    window = ApplicationWindow()
    window.show()
    return window


@pytest.fixture
def click(qtbot):
    def _click(widget):
        qtbot.mouseClick(widget, QtCore.Qt.MouseButton.LeftButton)
    return _click


@pytest.fixture
def click_indicator(qtbot):
    # a széthúzott jelölőnégyzet/rádiógomb közepe üres terület, a kattintás a jelölőre kell
    def _click_indicator(button):
        qtbot.mouseClick(button, QtCore.Qt.MouseButton.LeftButton,
                         pos=QtCore.QPoint(INDICATOR_X, button.height() // 2))
    return _click_indicator


@pytest.fixture
def wait_until(qtbot):
    def _wait_until(condition, timeout=WAIT_TIMEOUT_MS):
        qtbot.waitUntil(condition, timeout=timeout)
    return _wait_until


@pytest.fixture
def wait_for_scans(wait_until, rfid_reader):
    def _wait_for_scans(count=SCANS_TO_OBSERVE):
        target = rfid_reader.open_count + count
        wait_until(lambda: rfid_reader.open_count >= target)
    return _wait_for_scans


@pytest.fixture
def type_text():
    # A QTest.keyClicks csak ASCII karaktert tud leütni, a nevekben pedig ékezet is van.
    def _type_text(widget, text):
        for char in text:
            for event_type in (QKeyEvent.Type.KeyPress, QKeyEvent.Type.KeyRelease):
                QApplication.sendEvent(widget, QKeyEvent(event_type, QtCore.Qt.Key.Key_unknown,
                                                         QtCore.Qt.KeyboardModifier.NoModifier, char))
    return _type_text


@pytest.fixture
def on_modal():
    # a modális ablak (QMessageBox, QFileDialog) exec()-je blokkolja a tesztet: a megnyílása
    # után, a saját eseményhurkában válaszolunk rá
    def _on_modal(dialog_type, answer):
        def _answer(attempts_left):
            dialog = QApplication.activeModalWidget()
            if isinstance(dialog, dialog_type):
                answer(dialog)
            elif attempts_left > 0:
                QtCore.QTimer.singleShot(MODAL_POLL_MS, lambda: _answer(attempts_left - 1))
        QtCore.QTimer.singleShot(0, lambda: _answer(MODAL_POLL_ATTEMPTS))
    return _on_modal

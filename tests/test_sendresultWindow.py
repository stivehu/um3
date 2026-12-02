import datetime
import time

import pytest, pytest_mock
from PyQt6 import QtCore
from PyQt6.QtTest import QTest

import src.controller.ApplicationWindow
from src.controller.ApplicationWindow import ApplicationWindow
from src.Timesync.src.TimeClient import TimeClient
from src.models.EntrypickupModel import EntrypickupModel
from src.models.SettingsModel import SettingsModel
from tests.fixtures.jsons import *

entry_with_timestamp = '{  "startnum": "100",  "distance": "10 km",  "firstname": "Teszt",  "lastname": "Elek",  "gender": "Nő",  "gender_id": "2",  "agegroup": "7-15 Év",  "pickedUp": "True",  "pickedupstate": "Felvette",  "timestamp": "2026-08-18 12:00:00"}'


@pytest.fixture(autouse=True)
def online_mode_by_default(mocker, tmp_path):
    # A helyi um.conf beküldési módjától és fájljától függetlenül fussanak a tesztek
    mocker.patch('src.controller.SendresultWindow.SettingsModel.get_result_send_mode',
                 return_value=SettingsModel.RESULT_SEND_MODE_ONLINE)
    mocker.patch('src.controller.SendresultWindow.SettingsModel.get_offline_result_file',
                 return_value=str(tmp_path / 'default-offline-results.csv'))


def test_resize_text(qtbot):
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.sendresultPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.sendresultWindow.resize(640, 480)
    widget.sendresultWindow.resize(320, 240)
    widget.sendresultWindow.resize(160, 80)


def all_field_is_empty(widget):
    assert widget.sendresultWindow.ui.startnumLineEdit.text() == ''
    assert widget.sendresultWindow.ui.firstnameLineEdit.text() == ''
    assert widget.sendresultWindow.ui.lastnameLineEdit.text() == ''


def test_empty_fields(qtbot, mocker):
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.sendresultPushButton, QtCore.Qt.MouseButton.LeftButton)
    mocker.patch('src.controller.SendresultWindow.EntrypickupModel.create_entry_timestamp_from_rfid',
                  return_value='{}')
    all_field_is_empty(widget)


def test_close_event(qtbot):
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.sendresultPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.sendresultWindow.close()


def test_scanrfid_does_not_block_ui_thread(qtbot, mocker):
    # A soros port olvasása másodpercekig blokkolhat (SerialTransport
    # timeout=5s) -- ha a scanrfid szinkron lenne, ez lefagyasztaná a teljes
    # ablakot. Ez a teszt azt igazolja, hogy a scanrfid() azonnal visszatér,
    # a tényleges olvasás háttérszálon fut.
    def slow_get_tid(self):
        time.sleep(0.3)
        return "ABCDEF"

    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', slow_get_tid)
    mocker.patch('src.controller.SendresultWindow.EntrypickupModel.create_entry_timestamp_from_rfid',
                  return_value=entry_with_timestamp)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.sendresultPushButton, QtCore.Qt.MouseButton.LeftButton)

    widget.sendresultWindow.scanrfid()

    assert widget.sendresultWindow.ui.startnumLineEdit.text() == ""
    qtbot.waitUntil(lambda: widget.sendresultWindow.ui.startnumLineEdit.text() == "100", timeout=2000)


def test_scanrfid_ignores_overlapping_calls_while_reading(qtbot, mocker):
    call_count = {'n': 0}

    def slow_get_tid(self):
        call_count['n'] += 1
        time.sleep(0.3)
        return "ABCDEF"

    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', slow_get_tid)
    mocker.patch('src.controller.SendresultWindow.EntrypickupModel.create_entry_timestamp_from_rfid',
                  return_value=entry_with_timestamp)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.sendresultPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.sendresultWindow.timer.stop()

    widget.sendresultWindow.scanrfid()
    widget.sendresultWindow.scanrfid()
    qtbot.waitUntil(lambda: widget.sendresultWindow.ui.startnumLineEdit.text() == "100", timeout=2000)

    assert call_count['n'] == 1


def test_close_event_while_read_in_flight_does_not_crash(qtbot, mocker):
    def slow_get_tid(self):
        time.sleep(0.2)
        return "ABCDEF"

    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', slow_get_tid)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.sendresultPushButton, QtCore.Qt.MouseButton.LeftButton)

    widget.sendresultWindow.scanrfid()
    widget.sendresultWindow.close()


def daily_file(offline_file):
    # a fájlnév napi: <név>-YYYY-MM-DD.csv
    return offline_file.with_name("{}-{}{}".format(offline_file.stem, datetime.date.today().isoformat(),
                                                   offline_file.suffix))


def file_rows(offline_file):
    return [line.split(',') for line in daily_file(offline_file).read_text().splitlines()[1:]]


def open_offline_window(qtbot, mocker, offline_file):
    mocker.patch('src.controller.SendresultWindow.SettingsModel.get_result_send_mode',
                 return_value=SettingsModel.RESULT_SEND_MODE_OFFLINE)
    mocker.patch('src.controller.SendresultWindow.SettingsModel.get_offline_result_file',
                 return_value=str(offline_file))
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.sendresultPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.sendresultWindow.timer.stop()
    return widget


def test_offline_mode_writes_file_without_network_call(qtbot, mocker, tmp_path):
    offline_file = tmp_path / 'offline-results.csv'
    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value="ABCDEF")
    create_mock = mocker.patch('src.controller.SendresultWindow.EntrypickupModel.create_entry_timestamp_from_rfid')
    widget = open_offline_window(qtbot, mocker, offline_file)

    widget.sendresultWindow.scanrfid()
    qtbot.waitUntil(lambda: widget.sendresultWindow.ui.rfidLineEdit.text() == "ABCDEF", timeout=2000)

    create_mock.assert_not_called()
    lines = daily_file(offline_file).read_text().splitlines()
    assert lines[0] == 'event_uuid,rfid,timestamp'
    assert lines[1].split(',')[1] == 'ABCDEF'
    assert widget.sendresultWindow.ui.timestampLineEdit.text() == lines[1].split(',')[2]
    all_field_is_empty(widget)
    assert str(daily_file(offline_file)) in widget.sendresultWindow.ui.statusBar.text()
    assert '(1 rows)' in widget.sendresultWindow.ui.statusBar.text()


def test_offline_mode_shows_mode_and_missing_timesync_in_title(qtbot, mocker, tmp_path):
    mocker.patch.object(TimeClient, 'last_synced_at', None)
    widget = open_offline_window(qtbot, mocker, tmp_path / 'offline-results.csv')

    title = widget.sendresultWindow.ui.resultGroupBox.title()
    assert 'OFFLINE' in title
    assert 'The clock is not synchronized' in title
    assert widget.sendresultWindow.windowTitle() == title


def test_offline_mode_shows_last_timesync_in_title(qtbot, mocker, tmp_path):
    mocker.patch.object(TimeClient, 'last_synced_at', datetime.datetime(2026, 10, 22, 9, 30, 15))
    widget = open_offline_window(qtbot, mocker, tmp_path / 'offline-results.csv')

    assert 'Last clock sync: 2026-10-22 09:30:15' in widget.sendresultWindow.ui.resultGroupBox.title()


def test_offline_mode_write_error_shows_red_status_and_timer_keeps_running(qtbot, mocker, tmp_path):
    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value="ABCDEF")
    widget = open_offline_window(qtbot, mocker, tmp_path / 'missing-dir' / 'offline-results.csv')
    widget.sendresultWindow.timer.start(60000)

    widget.sendresultWindow.scanrfid()
    qtbot.waitUntil(lambda: 'Saving to file failed' in widget.sendresultWindow.ui.statusBar.text(), timeout=2000)

    assert 'red' in widget.sendresultWindow.ui.statusBar.styleSheet()
    assert widget.sendresultWindow.timer.isActive()


def open_online_window(qtbot, mocker, offline_file):
    mocker.patch('src.controller.SendresultWindow.SettingsModel.get_result_send_mode',
                 return_value=SettingsModel.RESULT_SEND_MODE_ONLINE)
    mocker.patch('src.controller.SendresultWindow.SettingsModel.get_offline_result_file',
                 return_value=str(offline_file))
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.sendresultPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.sendresultWindow.timer.stop()
    return widget


def test_online_mode_sends_and_writes_file_with_same_uuid(qtbot, mocker, tmp_path):
    offline_file = tmp_path / 'offline-results.csv'
    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value="ABCDEF")
    create_mock = mocker.patch('src.controller.SendresultWindow.EntrypickupModel.create_entry_timestamp_from_rfid',
                               return_value=entry_with_timestamp)
    widget = open_online_window(qtbot, mocker, offline_file)

    widget.sendresultWindow.scanrfid()
    qtbot.waitUntil(lambda: widget.sendresultWindow.ui.startnumLineEdit.text() == "100", timeout=2000)

    rows = file_rows(offline_file)
    assert len(rows) == 1
    assert rows[0][1] == 'ABCDEF'
    create_mock.assert_called_once_with("ABCDEF", rows[0][0])
    assert widget.sendresultWindow.ui.rfidLineEdit.isHidden()
    assert 'OFFLINE' not in widget.sendresultWindow.ui.resultGroupBox.title()


def test_online_mode_writes_file_before_network_call(qtbot, mocker, tmp_path):
    offline_file = tmp_path / 'offline-results.csv'
    sent_uuids_already_in_file = []

    def create_entry_timestamp(rfid, event_uuid):
        sent_uuids_already_in_file.append(event_uuid in [row[0] for row in file_rows(offline_file)])
        return entry_with_timestamp

    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value="ABCDEF")
    mocker.patch('src.controller.SendresultWindow.EntrypickupModel.create_entry_timestamp_from_rfid',
                 side_effect=create_entry_timestamp)
    widget = open_online_window(qtbot, mocker, offline_file)

    widget.sendresultWindow.scanrfid()
    qtbot.waitUntil(lambda: widget.sendresultWindow.ui.startnumLineEdit.text() == "100", timeout=2000)

    assert sent_uuids_already_in_file == [True]


def test_online_mode_network_error_keeps_row_in_file_and_shows_warning(qtbot, mocker, tmp_path):
    offline_file = tmp_path / 'offline-results.csv'
    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value="ABCDEF")
    mocker.patch('src.controller.SendresultWindow.EntrypickupModel.create_entry_timestamp_from_rfid',
                 return_value=None)
    widget = open_online_window(qtbot, mocker, offline_file)
    widget.sendresultWindow.timer.start(60000)

    widget.sendresultWindow.scanrfid()
    qtbot.waitUntil(lambda: 'Server not reachable' in widget.sendresultWindow.ui.statusBar.text(), timeout=2000)

    assert '(1 failed)' in widget.sendresultWindow.ui.statusBar.text()
    assert '#b58900' in widget.sendresultWindow.ui.statusBar.styleSheet()
    assert [row[1] for row in file_rows(offline_file)] == ['ABCDEF']
    assert widget.sendresultWindow.timer.isActive()


def test_online_mode_counts_failed_sends(qtbot, mocker, tmp_path):
    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value="ABCDEF")
    mocker.patch('src.controller.SendresultWindow.EntrypickupModel.create_entry_timestamp_from_rfid',
                 return_value=None)
    widget = open_online_window(qtbot, mocker, tmp_path / 'offline-results.csv')

    widget.sendresultWindow.scanrfid()
    qtbot.waitUntil(lambda: '(1 failed)' in widget.sendresultWindow.ui.statusBar.text(), timeout=2000)
    widget.sendresultWindow.scanrfid()
    qtbot.waitUntil(lambda: '(2 failed)' in widget.sendresultWindow.ui.statusBar.text(), timeout=2000)


def test_online_mode_file_error_still_sends_to_server(qtbot, mocker, tmp_path):
    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value="ABCDEF")
    create_mock = mocker.patch('src.controller.SendresultWindow.EntrypickupModel.create_entry_timestamp_from_rfid',
                               return_value=entry_with_timestamp)
    widget = open_online_window(qtbot, mocker, tmp_path / 'missing-dir' / 'offline-results.csv')

    widget.sendresultWindow.scanrfid()
    qtbot.waitUntil(lambda: widget.sendresultWindow.ui.startnumLineEdit.text() == "100", timeout=2000)

    create_mock.assert_called_once_with("ABCDEF", None)
    assert 'Saving to file failed' in widget.sendresultWindow.ui.statusBar.text()
    assert 'red' in widget.sendresultWindow.ui.statusBar.styleSheet()


def test_resize_text_with_auto_resize_enabled(qtbot, mocker):
    mocker.patch('src.controller.SendresultWindow.SettingsModel.get_auto_resize_window', return_value=True)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.sendresultPushButton, QtCore.Qt.MouseButton.LeftButton)

    widget.sendresultWindow.resizeText(None)

    ui = widget.sendresultWindow.ui
    assert ui.lastnameLineEdit.font().pointSize() == ui.startnumLineEdit.font().pointSize()

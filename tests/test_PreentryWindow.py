import importlib
import logging
import time

from PyQt6 import QtCore
from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import QMessageBox

import src.models.EnrtyModel
from src.chafonrfid.Chafonrfid import Chafonrfid
from src.controller.ApplicationWindow import ApplicationWindow
from src.models.EnrtyModel import EntryModel
from src.models.EntrypickupModel import EntrypickupModel
from src.models.RemoteApiModel import RemoteApiModel
from src.controller.PreentryWindow import PreentryWindow
from tests.fixtures.jsons import entry_save_result, distances
import pytest, pytest_mock


def test_resize_text(qtbot):
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.preentry.resize(640, 480)
    widget.preentry.resize(320, 240)
    widget.preentry.resize(160, 80)


def test_resize_text_with_auto_resize_enabled(qtbot, mocker):
    mocker.patch('src.models.SettingsModel.SettingsModel.get_auto_resize_window', return_value=True)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.preentry.resize(640, 480)
    widget.preentry.resize(320, 240)
    widget.preentry.resize(160, 80)


def test_resize_text_makes_close_button_font_smaller(qtbot):
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.preentry.resize(1600, 1200)

    widget.preentry.resizeText(None)

    assert widget.preentry.ui.closepushButton.font().pointSize() < widget.preentry.ui.savepushButton.font().pointSize()


def test_close_event(qtbot):
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.preentry.close()


def test_set_entry_startnum(qtbot, mocker):
    def read_existing_entry(self, startnum):
        self.status_code = 200
        self.error = ''
        return {'response': {'firstname': 'Teszt', 'lastname': 'Elek', 'rfid': '', 'distance': '10 km',
                             'startnum': startnum, 'payed': True}}

    mocker.patch.object(EntryModel, 'read_entry_from_startnum', read_existing_entry)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.preentry.ui.startnumHeaderlineEdit.setText("20002")
    qtbot.keyPress(widget.preentry.ui.startnumHeaderlineEdit, QtCore.Qt.Key.Key_Return)
    qtbot.mouseClick(widget.preentry.ui.nextpushButton, QtCore.Qt.MouseButton.LeftButton)
    assert widget.preentry.ui.startnumHeaderlineEdit.text() == "20003"
    qtbot.mouseClick(widget.preentry.ui.prevpushButton, QtCore.Qt.MouseButton.LeftButton)
    assert widget.preentry.ui.startnumHeaderlineEdit.text() == "20002"


def test_login(qtbot, mocker):
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    mocker.patch('src.models.EnrtyModel.EntryModel.loginSite', return_value=True)
    qtbot.mouseClick(widget.preentry.ui.loginpushButton, QtCore.Qt.MouseButton.LeftButton)
    mocker.patch('src.models.EnrtyModel.EntryModel.loginSite', return_value=False)
    qtbot.mouseClick(widget.preentry.ui.loginpushButton, QtCore.Qt.MouseButton.LeftButton)


def test_action_insert_save_nextpush_button(qtbot, mocker):
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    mocker.patch('src.models.EnrtyModel.EntryModel.loginSite', return_value=True)
    qtbot.mouseClick(widget.preentry.ui.nextpushButton, QtCore.Qt.MouseButton.LeftButton)


def test_scanrfid_transient_error_does_not_stop_timer(qtbot, mocker):
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', side_effect=Exception('port error'))

    widget.preentry.scanrfid()
    qtbot.waitUntil(lambda: widget.preentry.ui.statusBar.text() == 'port error', timeout=2000)

    assert widget.preentry.timer.isActive()


def test_scanrfid_pauses_timer_after_read(qtbot, mocker):
    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value="ABCDEF")
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)

    widget.preentry.scanrfid()
    qtbot.waitUntil(lambda: widget.preentry.ui.rfidHeaderlineEdit.text() == "ABCDEF", timeout=2000)

    assert not widget.preentry.timer.isActive()


def test_scanrfid_resumes_timer_after_restore(qtbot, mocker):
    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value="ABCDEF")
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)

    widget.preentry.scanrfid()
    qtbot.waitUntil(lambda: widget.preentry.ui.rfidHeaderlineEdit.text() == "ABCDEF", timeout=2000)
    widget.preentry.restore_timer()

    assert widget.preentry.timer.isActive()


def test_scanrfid_ignores_lingering_consumed_chip(qtbot, mocker):
    get_tid = mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value="ABCDEF")
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)

    widget.preentry.scanrfid()
    qtbot.waitUntil(lambda: widget.preentry.ui.rfidHeaderlineEdit.text() == "ABCDEF", timeout=2000)
    widget.preentry.actioninsertpushButton()
    widget.preentry.restore_timer()
    widget.preentry.scanrfid()
    qtbot.wait(300)

    assert widget.preentry.ui.rfidHeaderlineEdit.text() == ""


def test_scanrfid_accepts_new_chip_after_consuming_previous(qtbot, mocker):
    get_tid = mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value="ABCDEF")
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)

    widget.preentry.scanrfid()
    qtbot.waitUntil(lambda: widget.preentry.ui.rfidHeaderlineEdit.text() == "ABCDEF", timeout=2000)
    widget.preentry.actioninsertpushButton()
    widget.preentry.restore_timer()

    get_tid.return_value = "123456"
    widget.preentry.scanrfid()

    qtbot.waitUntil(lambda: widget.preentry.ui.rfidHeaderlineEdit.text() == "123456", timeout=2000)


def test_scanrfid_does_not_block_ui_thread(qtbot, mocker):
    # A soros port olvasása másodpercekig blokkolhat (SerialTransport
    # timeout=5s) -- ha a scanrfid szinkron lenne, ez lefagyasztaná a teljes
    # ablakot, és a fagyás alatt beérkező kattintások a feloldódáskor
    # egyszerre, duplán sülnének el. Ez a teszt azt igazolja, hogy a
    # scanrfid() azonnal visszatér, a tényleges olvasás háttérszálon fut.
    def slow_get_tid(self):
        time.sleep(0.3)
        return "ABCDEF"

    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', slow_get_tid)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)

    widget.preentry.scanrfid()

    assert widget.preentry.ui.rfidHeaderlineEdit.text() == ""
    qtbot.waitUntil(lambda: widget.preentry.ui.rfidHeaderlineEdit.text() == "ABCDEF", timeout=2000)


def test_scanrfid_ignores_overlapping_calls_while_reading(qtbot, mocker):
    def slow_get_tid(self):
        time.sleep(0.3)
        return "ABCDEF"

    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', slow_get_tid)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    # a saját poll-timerét leállítjuk, hogy csak a két explicit scanrfid()
    # hívás olvasson; az olvasásokat ennek az ablaknak a _readTidAsync-jén
    # számoljuk.
    widget.preentry.timer.stop()
    read_tid_async = mocker.spy(widget.preentry, '_readTidAsync')

    widget.preentry.scanrfid()
    widget.preentry.scanrfid()
    qtbot.waitUntil(lambda: widget.preentry.ui.rfidHeaderlineEdit.text() == "ABCDEF", timeout=2000)

    assert read_tid_async.call_count == 1


def test_close_event_while_read_in_flight_does_not_crash(qtbot, mocker):
    def slow_get_tid(self):
        time.sleep(0.2)
        return "ABCDEF"

    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', slow_get_tid)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)

    widget.preentry.scanrfid()
    widget.preentry.close()


PAYED_ENTRY = {'response': {'firstname': 'Teszt', 'lastname': 'Elek', 'rfid': 'ABCDEF', 'distance': '10 km',
                            'startnum': '100', 'payed': True}}
NOT_PAYED_ENTRY = {'response': {**PAYED_ENTRY['response'], 'payed': False}}
NEXT_ENTRY = {'response': {**PAYED_ENTRY['response'], 'startnum': '101'}}
RED = QColor(255, 0, 0)


def fake_read_entry(status_code, result, error=''):
    def read_entry_from_startnum(self, startnum):
        self.status_code = status_code
        self.error = error
        return result

    return read_entry_from_startnum


def fake_update_rfid(status_code, error=None):
    def update_rfid_from_startnum(self, startnum, rfid):
        self.status_code = status_code
        self.error = error
        return None

    return update_rfid_from_startnum


def history_texts(preentry):
    return [preentry.ui.historylistWidget.item(i).text() for i in range(preentry.ui.historylistWidget.count())]


def login_button_color(preentry):
    return preentry.ui.loginpushButton.palette().brush(QPalette.ColorGroup.Active, QPalette.ColorRole.Button).color()


def test_window_is_maximized_when_auto_maximize_enabled(qtbot, mocker):
    mocker.patch('src.models.SettingsModel.SettingsModel.get_auto_maximize_opening_window', return_value=True)
    show_maximized = mocker.patch.object(PreentryWindow, 'showMaximized')
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)

    show_maximized.assert_called_once()


def test_prev_button_does_nothing_when_header_not_digit(qtbot, mocker):
    read_entry = mocker.patch.object(EntryModel, 'read_entry_from_startnum')
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.preentry.ui.startnumHeaderlineEdit.setText("abc")

    qtbot.mouseClick(widget.preentry.ui.prevpushButton, QtCore.Qt.MouseButton.LeftButton)

    assert widget.preentry.ui.startnumHeaderlineEdit.text() == "abc"
    read_entry.assert_not_called()


def test_login_stores_password_when_checkbox_checked(qtbot, mocker):
    mocker.patch('src.models.EnrtyModel.EntryModel.loginSite', return_value=True)
    save_config = mocker.patch('src.models.SettingsModel.SettingsModel.save_config')
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    save_config.reset_mock()
    widget.preentry.ui.usernamelineEdit.setText("user")
    widget.preentry.ui.passwordlineEdit.setText("pass")
    widget.preentry.ui.storePasswordcheckBox.setChecked(True)

    qtbot.mouseClick(widget.preentry.ui.loginpushButton, QtCore.Qt.MouseButton.LeftButton)

    save_config.assert_called_once()
    assert any("Save password to user" in text for text in history_texts(widget.preentry))


def test_login_does_not_store_password_when_checkbox_unchecked(qtbot, mocker):
    mocker.patch('src.models.EnrtyModel.EntryModel.loginSite', return_value=True)
    save_config = mocker.patch('src.models.SettingsModel.SettingsModel.save_config')
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    save_config.reset_mock()
    widget.preentry.ui.storePasswordcheckBox.setChecked(False)

    qtbot.mouseClick(widget.preentry.ui.loginpushButton, QtCore.Qt.MouseButton.LeftButton)

    save_config.assert_not_called()


def test_read_startnum_redirect_marks_login_button_red(qtbot, mocker):
    mocker.patch.object(EntryModel, 'read_entry_from_startnum', autospec=True,
                        side_effect=fake_read_entry(302, None))
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)

    widget.preentry.readStartnum("100")

    assert login_button_color(widget.preentry) == RED


def test_read_startnum_not_found_keeps_current_entry(qtbot, mocker):
    mocker.patch.object(EntryModel, 'read_entry_from_startnum', autospec=True,
                        side_effect=fake_read_entry(404, None))
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    ui = widget.preentry.ui
    for line_edit in (ui.firstnamelineEdit, ui.lastnamelineEdit, ui.rfidlineEdit, ui.distancelineEdit):
        line_edit.setText("régi")
    ui.startnumlineEdit.setText("100")
    ui.startnumHeaderlineEdit.setText("999")

    widget.preentry.readStartnum("999")

    for line_edit in (ui.firstnamelineEdit, ui.lastnamelineEdit, ui.rfidlineEdit, ui.distancelineEdit):
        assert line_edit.text() == "régi"
    assert ui.startnumlineEdit.text() == "100"
    assert ui.startnumHeaderlineEdit.text() == "100"
    assert ui.statusBar.text() == "Not exists startnum: 999"


def test_read_startnum_server_error_clears_fields(qtbot, mocker):
    mocker.patch.object(EntryModel, 'read_entry_from_startnum', autospec=True,
                        side_effect=fake_read_entry(500, None, "szerver hiba"))
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    ui = widget.preentry.ui
    ui.lastnamelineEdit.setText("régi")
    ui.startnumlineEdit.setText("100")

    widget.preentry.readStartnum("101")

    assert ui.lastnamelineEdit.text() == ""
    assert ui.startnumlineEdit.text() == ""
    assert ui.statusBar.text() == "szerver hiba"


def test_next_button_does_not_jump_to_not_existing_startnum(qtbot, mocker):
    mocker.patch.object(EntryModel, 'read_entry_from_startnum', autospec=True,
                        side_effect=fake_read_entry(404, None))
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    ui = widget.preentry.ui
    ui.startnumHeaderlineEdit.setText("100")
    ui.startnumlineEdit.setText("100")
    ui.lastnamelineEdit.setText("Elek")

    qtbot.mouseClick(ui.nextpushButton, QtCore.Qt.MouseButton.LeftButton)

    assert ui.startnumHeaderlineEdit.text() == "100"
    assert ui.lastnamelineEdit.text() == "Elek"
    assert ui.statusBar.text() == "Not exists startnum: 101"
    assert not any("Jump to" in text for text in history_texts(widget.preentry))


def test_prev_button_does_not_jump_to_not_existing_startnum(qtbot, mocker):
    mocker.patch.object(EntryModel, 'read_entry_from_startnum', autospec=True,
                        side_effect=fake_read_entry(404, None))
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    ui = widget.preentry.ui
    ui.startnumHeaderlineEdit.setText("100")
    ui.startnumlineEdit.setText("100")

    qtbot.mouseClick(ui.prevpushButton, QtCore.Qt.MouseButton.LeftButton)

    assert ui.startnumHeaderlineEdit.text() == "100"
    assert ui.statusBar.text() == "Not exists startnum: 99"
    assert not any("Jump to" in text for text in history_texts(widget.preentry))


def test_next_button_jumps_to_existing_startnum(qtbot, mocker):
    mocker.patch.object(EntryModel, 'read_entry_from_startnum', autospec=True,
                        side_effect=fake_read_entry(200, NEXT_ENTRY))
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    ui = widget.preentry.ui
    ui.startnumHeaderlineEdit.setText("100")
    ui.startnumlineEdit.setText("100")

    qtbot.mouseClick(ui.nextpushButton, QtCore.Qt.MouseButton.LeftButton)

    assert ui.startnumHeaderlineEdit.text() == "101"
    assert ui.startnumlineEdit.text() == "101"
    assert any("Jump to 101" in text for text in history_texts(widget.preentry))


def test_read_startnum_found_fills_fields(qtbot, mocker):
    mocker.patch.object(EntryModel, 'read_entry_from_startnum', autospec=True,
                        side_effect=fake_read_entry(200, PAYED_ENTRY))
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    ui = widget.preentry.ui
    ui.statusBar.setText("régi hiba")

    widget.preentry.readStartnum("100")

    assert ui.firstnamelineEdit.text() == "Teszt"
    assert ui.lastnamelineEdit.text() == "Elek"
    assert ui.rfidlineEdit.text() == "ABCDEF"
    assert ui.distancelineEdit.text() == "10 km"
    assert ui.startnumlineEdit.text() == "100"
    assert ui.statusBar.text() == ""
    assert any("Read 100" in text for text in history_texts(widget.preentry))


def test_read_startnum_not_payed_shows_warning(qtbot, mocker):
    mocker.patch.object(EntryModel, 'read_entry_from_startnum', autospec=True,
                        side_effect=fake_read_entry(200, NOT_PAYED_ENTRY))
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)

    widget.preentry.readStartnum("100")

    assert widget.preentry.ui.statusBar.text() == "Not payed"


def test_save_button_success_adds_history(qtbot, mocker):
    update_rfid = mocker.patch.object(EntryModel, 'update_rfid_from_startnum', autospec=True,
                                      side_effect=fake_update_rfid(200))
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.preentry.ui.startnumlineEdit.setText("100")
    widget.preentry.ui.rfidlineEdit.setText("ABCDEF")

    assert widget.preentry.actionSavepushButton() is True

    update_rfid.assert_called_once_with(mocker.ANY, "100", "ABCDEF")
    assert "Saved ABCDEF to 100" in widget.preentry.ui.historylistWidget.item(0).text()


def test_save_button_failure_shows_error(qtbot, mocker):
    mocker.patch.object(EntryModel, 'update_rfid_from_startnum', autospec=True,
                        side_effect=fake_update_rfid(500, "szerver hiba"))
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.preentry.ui.startnumlineEdit.setText("100")
    widget.preentry.ui.rfidlineEdit.setText("ABCDEF")

    assert widget.preentry.actionSavepushButton() is False

    assert widget.preentry.ui.statusBar.text() == "szerver hiba"
    assert "Can't  save ABCDEF to 100" in widget.preentry.ui.historylistWidget.item(0).text()


def test_save_button_success_clears_previous_error(qtbot, mocker):
    update_rfid = mocker.patch.object(EntryModel, 'update_rfid_from_startnum', autospec=True,
                                      side_effect=fake_update_rfid(500, "szerver hiba"))
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.preentry.ui.startnumlineEdit.setText("100")
    widget.preentry.ui.rfidlineEdit.setText("ABCDEF")
    assert widget.preentry.actionSavepushButton() is False
    update_rfid.side_effect = fake_update_rfid(200)

    assert widget.preentry.actionSavepushButton() is True

    assert widget.preentry.ui.statusBar.text() == ""


def test_insert_save_next_saves_and_jumps_to_next(qtbot, mocker):
    update_rfid = mocker.patch.object(EntryModel, 'update_rfid_from_startnum', autospec=True,
                                      side_effect=fake_update_rfid(200))
    mocker.patch.object(EntryModel, 'read_entry_from_startnum', autospec=True,
                        side_effect=fake_read_entry(200, NEXT_ENTRY))
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    ui = widget.preentry.ui
    ui.startnumHeaderlineEdit.setText("100")
    ui.startnumlineEdit.setText("100")
    ui.rfidHeaderlineEdit.setText("ABCDEF")

    qtbot.mouseClick(ui.insertSaveNextpushButton, QtCore.Qt.MouseButton.LeftButton)

    update_rfid.assert_called_once_with(mocker.ANY, "100", "ABCDEF")
    assert ui.rfidHeaderlineEdit.text() == ""
    assert ui.startnumHeaderlineEdit.text() == "101"


def test_insert_save_next_stays_on_last_startnum(qtbot, mocker):
    update_rfid = mocker.patch.object(EntryModel, 'update_rfid_from_startnum', autospec=True,
                                      side_effect=fake_update_rfid(200))
    mocker.patch.object(EntryModel, 'read_entry_from_startnum', autospec=True,
                        side_effect=fake_read_entry(404, None))
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    ui = widget.preentry.ui
    ui.startnumHeaderlineEdit.setText("100")
    ui.startnumlineEdit.setText("100")
    ui.rfidHeaderlineEdit.setText("ABCDEF")

    qtbot.mouseClick(ui.insertSaveNextpushButton, QtCore.Qt.MouseButton.LeftButton)

    update_rfid.assert_called_once_with(mocker.ANY, "100", "ABCDEF")
    assert ui.startnumHeaderlineEdit.text() == "100"
    assert ui.statusBar.text() == "Not exists startnum: 101"


def test_insert_save_next_does_not_jump_when_save_fails(qtbot, mocker):
    mocker.patch.object(EntryModel, 'update_rfid_from_startnum', autospec=True,
                        side_effect=fake_update_rfid(500, "szerver hiba"))
    read_entry = mocker.patch.object(EntryModel, 'read_entry_from_startnum')
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    ui = widget.preentry.ui
    ui.startnumHeaderlineEdit.setText("100")
    ui.startnumlineEdit.setText("100")
    ui.rfidHeaderlineEdit.setText("ABCDEF")

    qtbot.mouseClick(ui.insertSaveNextpushButton, QtCore.Qt.MouseButton.LeftButton)

    assert ui.startnumHeaderlineEdit.text() == "100"
    assert ui.statusBar.text() == "szerver hiba"
    read_entry.assert_not_called()


def test_insert_save_next_skips_save_when_no_rfid_read(qtbot, mocker):
    update_rfid = mocker.patch.object(EntryModel, 'update_rfid_from_startnum')
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    ui = widget.preentry.ui
    ui.startnumHeaderlineEdit.setText("100")
    ui.rfidHeaderlineEdit.setText("")

    qtbot.mouseClick(ui.insertSaveNextpushButton, QtCore.Qt.MouseButton.LeftButton)

    update_rfid.assert_not_called()
    assert ui.startnumHeaderlineEdit.text() == "100"


def test_rfid_result_after_close_is_ignored(qtbot, mocker):
    def slow_failing_get_tid(self):
        time.sleep(0.2)
        raise Exception('port error')

    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', slow_failing_get_tid)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.preentry.timer.stop()

    widget.preentry.scanrfid()
    widget.preentry.close()
    qtbot.wait(300)

    assert widget.preentry.ui.statusBar.text() != 'port error'


def test_debug_log_enabled_by_env_writes_file(qtbot, monkeypatch, tmp_path):
    import src.controller.PreentryWindow as preentry_module
    original_class = preentry_module.PreentryWindow
    monkeypatch.setenv('UM3_DEBUG_RFID', '1')
    monkeypatch.chdir(tmp_path)
    try:
        importlib.reload(preentry_module)
        preentry_module._debug_logger.debug("teszt sor")

        assert "teszt sor" in (tmp_path / 'preentry_debug.log').read_text()
    finally:
        debug_logger = logging.getLogger('preentry_debug')
        for handler in list(debug_logger.handlers):
            debug_logger.removeHandler(handler)
            handler.close()
        debug_logger.setLevel(logging.NOTSET)
        debug_logger.propagate = True
        preentry_module.PreentryWindow = original_class


HD_SCREEN_WIDTH = 1366
HD_SCREEN_USABLE_HEIGHT = 728


def test_auto_resize_font_fits_hd_screen(qtbot, mocker):
    mocker.patch('src.models.SettingsModel.SettingsModel.get_auto_resize_window', return_value=True)
    mocker.patch('src.models.SettingsModel.SettingsModel.get_auto_maximize_opening_window', return_value=False)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.preEntryPushButton, QtCore.Qt.MouseButton.LeftButton)

    widget.preentry.resize(HD_SCREEN_WIDTH, HD_SCREEN_USABLE_HEIGHT)
    widget.preentry.resizeText(None)

    minimum = widget.preentry.minimumSizeHint()
    assert minimum.width() <= HD_SCREEN_WIDTH
    assert minimum.height() <= HD_SCREEN_USABLE_HEIGHT

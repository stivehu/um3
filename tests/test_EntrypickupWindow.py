import time

import pytest, pytest_mock
from PyQt6 import QtCore
from PyQt6.QtWidgets import QWidget

from src.controller.ApplicationWindow import ApplicationWindow
from src.controller.EntrypickupWindow import EntrypickupWindow
from src.models.EntrypickupModel import EntrypickupModel
from src.models.MyJson import MyJson
from src.models.SettingsModel import SettingsModel
from tests.fixtures.jsons import *


def test_action_read_rfid_push_button_picked_down(qtbot, mocker):
    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value="ABCDEF")
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.mouseClick(widget.entrypickupWindow.ui.entryPickdownPushButton, QtCore.Qt.MouseButton.LeftButton)
    mocker.patch('src.controller.ChipControllWindow.EntrypickupModel.get_entry_from_rfid',
                 return_value=entries_pickedup)
    qtbot.mouseClick(widget.entrypickupWindow.ui.readRfidPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: widget.entrypickupWindow.ui.startnumLineEdit.text() != '', timeout=2000)
    qtbot.mouseClick(widget.entrypickupWindow.ui.entryPickdownPushButton, QtCore.Qt.MouseButton.LeftButton)


def test_action_read_rfid_push_button_picked_up(qtbot, mocker):
    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value="ABCDEF")
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.mouseClick(widget.entrypickupWindow.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    mocker.patch('src.controller.ChipControllWindow.EntrypickupModel.get_entry_from_rfid',
                 return_value=entries_pickeddown)
    qtbot.mouseClick(widget.entrypickupWindow.ui.readRfidPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: widget.entrypickupWindow.ui.startnumLineEdit.text() != '', timeout=2000)
    qtbot.mouseClick(widget.entrypickupWindow.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)


def test_action_read_rfid_push_button_picked_up_and_down(qtbot, mocker):
    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value="ABCDEF")
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.mouseClick(widget.entrypickupWindow.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    mocker.patch('src.controller.ChipControllWindow.EntrypickupModel.get_entry_from_rfid',
                 return_value=entries_pickeddown)
    qtbot.mouseClick(widget.entrypickupWindow.ui.readRfidPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: widget.entrypickupWindow.ui.startnumLineEdit.text() != '', timeout=2000)
    qtbot.mouseClick(widget.entrypickupWindow.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    mocker.patch('src.controller.ChipControllWindow.EntrypickupModel.get_entry_from_rfid',
                 return_value=entries_pickedup)
    qtbot.mouseClick(widget.entrypickupWindow.ui.readRfidPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: widget.entrypickupWindow.ui.pickedupLineEdit.text() != '', timeout=2000)
    qtbot.mouseClick(widget.entrypickupWindow.ui.entryPickdownPushButton, QtCore.Qt.MouseButton.LeftButton)


def test_action_read_rfid_push_button_empty(qtbot, mocker):
    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value="ABCDEF")
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    mocker.patch('src.controller.ChipControllWindow.EntrypickupModel.get_entry_from_rfid',
                 return_value='{}')
    qtbot.mouseClick(widget.entrypickupWindow.ui.readRfidPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.wait(300)


def test_action_read_rfid_push_badformat_result(qtbot, mocker):
    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value="ABCDEF")
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    mocker.patch('src.controller.ChipControllWindow.EntrypickupModel.get_entry_from_rfid',
                 return_value=entries_badformat)
    qtbot.mouseClick(widget.entrypickupWindow.ui.readRfidPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.wait(300)
    qtbot.mouseClick(widget.entrypickupWindow.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.mouseClick(widget.entrypickupWindow.ui.entryPickdownPushButton, QtCore.Qt.MouseButton.LeftButton)


def test_close_event(qtbot):
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.entrypickupWindow.close()


def test_resize_text(qtbot):
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.entrypickupWindow.resize(640, 480)
    widget.entrypickupWindow.resize(320, 240)
    widget.entrypickupWindow.resize(160, 80)


def test_clean_fields(qtbot):
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.entrypickupWindow.cleanFields()
    assert widget.entrypickupWindow.ui.startnumLineEdit.text() == ''
    assert widget.entrypickupWindow.ui.distanceLineEdit.text() == ''
    assert widget.entrypickupWindow.ui.firstnameLineEdit.text() == ''
    assert widget.entrypickupWindow.ui.lastnameLineEdit.text() == ''
    assert widget.entrypickupWindow.ui.genderLineEdit.text() == ''
    assert widget.entrypickupWindow.ui.agegroupLineEdit.text() == ''
    assert widget.entrypickupWindow.ui.pickedupLineEdit.text() == ''


def test_action_entry_pickup_push_button(qtbot):
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)


def test_action_entry_pickdown_push_button(qtbot):
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)


def test_action_read_rfid_push_button_does_not_block_ui_thread(qtbot, mocker):
    def slow_get_tid(self):
        time.sleep(0.3)
        return "ABCDEF"

    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', slow_get_tid)
    mocker.patch('src.controller.ChipControllWindow.EntrypickupModel.get_entry_from_rfid',
                 return_value=entries_pickedup)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)

    qtbot.mouseClick(widget.entrypickupWindow.ui.readRfidPushButton, QtCore.Qt.MouseButton.LeftButton)

    assert widget.entrypickupWindow.ui.startnumLineEdit.text() == ''
    qtbot.waitUntil(lambda: widget.entrypickupWindow.ui.startnumLineEdit.text() != '', timeout=2000)


def test_action_read_rfid_push_button_ignores_overlapping_calls_while_reading(qtbot, mocker):
    call_count = {'n': 0}

    def slow_get_tid(self):
        call_count['n'] += 1
        time.sleep(0.3)
        return "ABCDEF"

    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', slow_get_tid)
    mocker.patch('src.controller.ChipControllWindow.EntrypickupModel.get_entry_from_rfid',
                 return_value=entries_pickedup)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)

    qtbot.mouseClick(widget.entrypickupWindow.ui.readRfidPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.mouseClick(widget.entrypickupWindow.ui.readRfidPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: widget.entrypickupWindow.ui.startnumLineEdit.text() != '', timeout=2000)

    assert call_count['n'] == 1


def test_close_event_while_read_in_flight_does_not_crash(qtbot, mocker):
    def slow_get_tid(self):
        time.sleep(0.2)
        return "ABCDEF"

    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', slow_get_tid)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)

    qtbot.mouseClick(widget.entrypickupWindow.ui.readRfidPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.entrypickupWindow.close()


RFID = "ABCDEF"
READ_ERROR = "Nincs olvasó"
GREEN_STYLE = 'background-color: rgb(138, 226, 52);'
RED_STYLE = 'background-color: rgb(239, 41, 41);'
DIVISOR = 40


@pytest.fixture
def window(qtbot, mocker):
    mocker.patch.object(SettingsModel, 'get_auto_maximize_opening_window', return_value=False)
    mocker.patch.object(SettingsModel, 'get_auto_resize_window', return_value=False)
    parent = QWidget()
    qtbot.addWidget(parent)
    yield EntrypickupWindow(parent)


def mock_rfid_read(mocker, rfid, error=None):
    mocker.patch.object(EntrypickupWindow, '_readTidAsync',
                        side_effect=lambda comm_port, on_result: on_result(rfid, error))


def test_maximize_window_when_auto_maximize_enabled(qtbot, mocker):
    mocker.patch.object(SettingsModel, 'get_auto_maximize_opening_window', return_value=True)
    show_maximized = mocker.patch.object(EntrypickupWindow, 'showMaximized')
    parent = QWidget()
    qtbot.addWidget(parent)

    EntrypickupWindow(parent)

    show_maximized.assert_called_once()


def test_init_resize_binds_resize_text_when_auto_resize_enabled(qtbot, mocker):
    mocker.patch.object(SettingsModel, 'get_auto_maximize_opening_window', return_value=False)
    mocker.patch.object(SettingsModel, 'get_auto_resize_window', return_value=True)
    parent = QWidget()
    qtbot.addWidget(parent)

    window = EntrypickupWindow(parent)

    assert window.ui.readRfidPushButton.resizeEvent == window.resizeText
    assert window.ui.closePushButton.resizeEvent == window.resizeText


def test_init_resize_keeps_default_resize_event_when_auto_resize_disabled(window):
    assert window.ui.readRfidPushButton.resizeEvent != window.resizeText


def test_resize_text_sets_font_from_window_width(window):
    window.resize(1200, 800)

    window.resizeText(None)

    expected_size = window.rect().width() // DIVISOR
    assert window.ui.readRfidPushButton.font().pointSize() == expected_size
    assert window.ui.statusBar.font().pointSize() == expected_size
    assert window.ui.closePushButton.font().pointSize() == expected_size


def test_read_rfid_picked_up_entry_enables_only_pickdown(window, mocker):
    mocker.patch.object(EntrypickupModel, 'get_entry_from_rfid', return_value=entries_pickedup)
    mock_rfid_read(mocker, RFID)

    window.actionReadRfidPushButton()

    assert window.ui.startnumLineEdit.text() == '100'
    assert window.ui.lastnameLineEdit.text() == 'Elek'
    assert window.ui.pickedupLineEdit.text() == 'Felvette'
    assert not window.ui.entryPickupPushButton.isEnabled()
    assert window.ui.entryPickdownPushButton.isEnabled()
    assert window.ui.pickedupLineEdit.styleSheet() == GREEN_STYLE


def test_read_rfid_not_picked_up_entry_enables_only_pickup(window, mocker):
    mocker.patch.object(EntrypickupModel, 'get_entry_from_rfid', return_value=entries_notpickedup)
    mock_rfid_read(mocker, RFID)

    window.actionReadRfidPushButton()

    assert window.ui.startnumLineEdit.text() == '100'
    assert window.ui.pickedupLineEdit.text() == 'Nem vette fel'
    assert window.ui.entryPickupPushButton.isEnabled()
    assert not window.ui.entryPickdownPushButton.isEnabled()
    assert window.ui.pickedupLineEdit.styleSheet() == RED_STYLE


def test_read_rfid_unknown_picked_up_state_cleans_fields(window, mocker):
    mocker.patch.object(EntrypickupModel, 'get_entry_from_rfid', return_value=entries_unknownpickedup)
    mock_rfid_read(mocker, RFID)

    window.actionReadRfidPushButton()

    assert window.ui.startnumLineEdit.text() == ''
    assert not window.ui.entryPickupPushButton.isEnabled()
    assert not window.ui.entryPickdownPushButton.isEnabled()


def test_read_rfid_error_shows_status_and_skips_lookup(window, mocker):
    get_entry = mocker.patch.object(EntrypickupModel, 'get_entry_from_rfid', return_value=entries_pickedup)
    mock_rfid_read(mocker, None, READ_ERROR)

    window.actionReadRfidPushButton()

    assert window.ui.statusBar.text() == READ_ERROR
    get_entry.assert_not_called()
    assert window.ui.startnumLineEdit.text() == ''


def test_read_rfid_shows_model_error(window, mocker):
    mocker.patch.object(EntrypickupModel, 'get_entry_from_rfid', return_value='{}')
    window._EntrypickupWindow__entrypickupModel.error = READ_ERROR
    mock_rfid_read(mocker, RFID)

    window.actionReadRfidPushButton()

    assert window.ui.statusBar.text() == READ_ERROR
    assert window.ui.startnumLineEdit.text() == ''


def test_read_rfid_result_ignored_after_close(window, mocker):
    callbacks = []
    mocker.patch.object(EntrypickupWindow, '_readTidAsync',
                        side_effect=lambda comm_port, on_result: callbacks.append(on_result))
    get_entry = mocker.patch.object(EntrypickupModel, 'get_entry_from_rfid', return_value=entries_pickedup)

    window.show()
    window.actionReadRfidPushButton()
    window.close()
    callbacks[0](RFID, None)

    get_entry.assert_not_called()
    assert window.ui.startnumLineEdit.text() == ''


def test_close_event_shows_parent(window):
    window.show()
    window.close()

    assert window.parent().isVisible()


def test_entry_pickup_without_rfid_cleans_fields(window, mocker):
    update = mocker.patch.object(EntrypickupModel, 'updateEntryPickedUp')
    window.fillFields(MyJson.loads(entries_notpickedup))

    window.actionEntryPickupPushButton()

    update.assert_not_called()
    assert window.ui.startnumLineEdit.text() == ''


def test_entry_pickup_updates_and_refreshes_entry(window, mocker):
    update = mocker.patch.object(EntrypickupModel, 'updateEntryPickedUp')
    get_entry = mocker.patch.object(EntrypickupModel, 'get_entry_from_rfid', return_value=entries_notpickedup)
    mock_rfid_read(mocker, RFID)
    window.actionReadRfidPushButton()
    get_entry.return_value = entries_pickedup

    window.ui.entryPickupPushButton.click()

    update.assert_called_once_with(RFID)
    assert window.ui.pickedupLineEdit.text() == 'Felvette'
    assert window.ui.entryPickdownPushButton.isEnabled()


def test_entry_pickup_bad_format_response_cleans_fields(window, mocker):
    mocker.patch.object(EntrypickupModel, 'updateEntryPickedUp')
    get_entry = mocker.patch.object(EntrypickupModel, 'get_entry_from_rfid', return_value=entries_notpickedup)
    mock_rfid_read(mocker, RFID)
    window.actionReadRfidPushButton()
    get_entry.return_value = entries_badformat

    window.actionEntryPickupPushButton()

    assert window.ui.startnumLineEdit.text() == ''


def test_entry_pickdown_without_rfid_cleans_fields(window, mocker):
    update = mocker.patch.object(EntrypickupModel, 'updateEntryPickedDown')
    window.fillFields(MyJson.loads(entries_pickedup))

    window.actionEntryPickdownPushButton()

    update.assert_not_called()
    assert window.ui.startnumLineEdit.text() == ''


def test_entry_pickdown_updates_refreshes_entry_and_shows_error(window, mocker):
    update = mocker.patch.object(EntrypickupModel, 'updateEntryPickedDown')
    get_entry = mocker.patch.object(EntrypickupModel, 'get_entry_from_rfid', return_value=entries_pickedup)
    mock_rfid_read(mocker, RFID)
    window.actionReadRfidPushButton()
    get_entry.return_value = entries_notpickedup
    window._EntrypickupWindow__entrypickupModel.error = READ_ERROR

    window.ui.entryPickdownPushButton.click()

    update.assert_called_once_with(RFID)
    assert window.ui.pickedupLineEdit.text() == 'Nem vette fel'
    assert window.ui.entryPickupPushButton.isEnabled()
    assert window.ui.statusBar.text() == READ_ERROR


def test_entry_pickdown_bad_format_response_cleans_fields(window, mocker):
    mocker.patch.object(EntrypickupModel, 'updateEntryPickedDown')
    get_entry = mocker.patch.object(EntrypickupModel, 'get_entry_from_rfid', return_value=entries_pickedup)
    mock_rfid_read(mocker, RFID)
    window.actionReadRfidPushButton()
    get_entry.return_value = entries_badformat

    window.actionEntryPickdownPushButton()

    assert window.ui.startnumLineEdit.text() == ''


def test_print_error_message_ignores_non_string(window):
    window.ui.statusBar.setText(READ_ERROR)

    window.printErrorMessage(None)

    assert window.ui.statusBar.text() == READ_ERROR


def fake_model_call(result, error):
    def call(self, rfid):
        self.error = error
        return result

    return call


def open_window_with_read_rfid(qtbot, mocker):
    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value="ABCDEF")
    mocker.patch.object(EntrypickupModel, 'get_entry_from_rfid', autospec=True,
                        side_effect=fake_model_call(entries_pickedup, ''))
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.mouseClick(widget.entrypickupWindow.ui.readRfidPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: widget.entrypickupWindow.ui.startnumLineEdit.text() != '', timeout=2000)
    return widget


def test_entry_pickup_shows_update_error(qtbot, mocker):
    widget = open_window_with_read_rfid(qtbot, mocker)
    mocker.patch.object(EntrypickupModel, 'updateEntryPickedUp', autospec=True,
                        side_effect=fake_model_call(None, 'kiadási hiba'))

    widget.entrypickupWindow.actionEntryPickupPushButton()

    assert widget.entrypickupWindow.ui.statusBar.text() == 'kiadási hiba'


def test_entry_pickdown_shows_update_error(qtbot, mocker):
    widget = open_window_with_read_rfid(qtbot, mocker)
    mocker.patch.object(EntrypickupModel, 'updateEntryPickedDown', autospec=True,
                        side_effect=fake_model_call(None, 'visszavételi hiba'))

    widget.entrypickupWindow.actionEntryPickdownPushButton()

    assert widget.entrypickupWindow.ui.statusBar.text() == 'visszavételi hiba'


def test_entry_pickup_success_clears_previous_error(qtbot, mocker):
    widget = open_window_with_read_rfid(qtbot, mocker)
    widget.entrypickupWindow.ui.statusBar.setText('régi hiba')
    mocker.patch.object(EntrypickupModel, 'updateEntryPickedUp', autospec=True,
                        side_effect=fake_model_call({}, ''))

    widget.entrypickupWindow.actionEntryPickupPushButton()

    assert widget.entrypickupWindow.ui.statusBar.text() == ''

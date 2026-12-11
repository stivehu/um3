import time

import pytest,pytest_mock
from PyQt6 import QtCore

from src.chafonrfid.Chafonrfid import Chafonrfid
from src.controller.ApplicationWindow import ApplicationWindow
from src.models.SettingsModel import SettingsModel
from tests.fixtures.jsons import distances


def test_action_entry_pickup_push_button(qtbot):
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    assert widget.isHidden() == True


def test_action_show_result_push_button(qtbot):
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.showResultPushButton, QtCore.Qt.MouseButton.LeftButton)
    assert widget.isHidden() == True
    widget.showResultWindow.close()


def test_application_window(qtbot,mocker):
    mocker.patch('src.controller.ApplicationWindow.Chafonrfid.get_tid', return_value="ABCDEFGIJKLMOPQ")
    mocker.patch('src.controller.ApplicationWindow.pyperclip.copy')
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.rfidPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: widget.ui.rfidLineEdit.text() == "ABCDEFGIJKLMOPQ", timeout=2000)


def test_action_rfid_push_button_no_chip(qtbot, mocker):
    mocker.patch('src.controller.ApplicationWindow.Chafonrfid.get_tid', return_value=None)
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.rfidPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: widget._ApplicationWindow__reading_rfid == False, timeout=2000)
    assert widget.ui.rfidLineEdit.text() == ""


def test_scanrfid_does_not_block_ui_thread(qtbot, mocker):
    def slow_get_tid(self):
        time.sleep(0.3)
        return "ABCDEF"

    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', slow_get_tid)
    mocker.patch('src.controller.ApplicationWindow.pyperclip.copy')
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.rfidPushButton, QtCore.Qt.MouseButton.LeftButton)

    assert widget.ui.rfidLineEdit.text() == ""
    qtbot.waitUntil(lambda: widget.ui.rfidLineEdit.text() == "ABCDEF", timeout=2000)


def test_action_rfid_push_button_ignores_overlapping_calls_while_reading(qtbot, mocker):
    call_count = {'n': 0}

    def slow_get_tid(self):
        call_count['n'] += 1
        time.sleep(0.3)
        return "ABCDEF"

    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', slow_get_tid)
    mocker.patch('src.controller.ApplicationWindow.pyperclip.copy')
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.rfidPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.mouseClick(widget.ui.rfidPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: widget.ui.rfidLineEdit.text() == "ABCDEF", timeout=2000)

    assert call_count['n'] == 1


def test_resize_text(qtbot):
    widget = ApplicationWindow()
    
    widget.resize(640, 480)
    widget.resize(320, 240)
    widget.resize(160, 80)


SMALL_LAPTOP_MAX_WINDOW_WIDTH = 1024
SMALL_LAPTOP_MAX_WINDOW_HEIGHT = 480
MAX_BUTTON_FONT_SIZE_ON_SMALL_LAPTOP = 26


def test_minimum_size_fits_small_laptop_screen(qtbot):
    widget = ApplicationWindow()

    minimum = widget.minimumSizeHint()
    assert minimum.width() <= SMALL_LAPTOP_MAX_WINDOW_WIDTH
    assert minimum.height() <= SMALL_LAPTOP_MAX_WINDOW_HEIGHT


def test_resize_text_keeps_font_reasonable_on_wide_window(qtbot):
    widget = ApplicationWindow()

    widget.resize(SMALL_LAPTOP_MAX_WINDOW_WIDTH, SMALL_LAPTOP_MAX_WINDOW_HEIGHT)
    widget.resizeText(None)

    assert widget.ui.localEntrypushButton.font().pointSize() <= MAX_BUTTON_FONT_SIZE_ON_SMALL_LAPTOP


@pytest.mark.parametrize('button, window_attribute, server_response', [
    ('sendresultPushButton', 'sendresultWindow', distances),
    ('showResultPushButton', 'showResultWindow', distances),
    ('inTheBoxesPushButton', 'showInTheBoxes', []),
    ('entryPickupPushButton', 'entrypickupWindow', distances),
    ('settingPushButton', 'settingsWindow', distances),
    ('chipControllPushButton', 'chipControllWindow', distances),
    ('localEntrypushButton', 'localentry', distances),
    ('preEntryPushButton', 'preentry', distances),
])
def test_escape_in_child_window_shows_main_window(qtbot, mocker, button, window_attribute, server_response):
    mocker.patch('src.models.RemoteApiModel.RemoteApiModel.sendAjaxRequest', return_value=server_response)
    mocker.patch('src.controller.SendresultWindow.SettingsModel.get_result_send_mode',
                 return_value=SettingsModel.RESULT_SEND_MODE_ONLINE)
    widget = ApplicationWindow()
    widget.show()
    qtbot.mouseClick(getattr(widget.ui, button), QtCore.Qt.MouseButton.LeftButton)
    window = getattr(widget, window_attribute)

    qtbot.keyClick(window, QtCore.Qt.Key.Key_Escape)

    assert not window.isVisible()
    assert widget.isVisible()

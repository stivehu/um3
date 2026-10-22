import time

import pytest, pytest_mock
from PyQt6 import QtCore

from src.controller.ApplicationWindow import ApplicationWindow


@pytest.fixture(autouse=True)
def isolated_conf(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)


def test_shows_result_list_on_open(qtbot):
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.showResultPushButton, QtCore.Qt.MouseButton.LeftButton)

    assert widget.showResultWindow.ui.webView.url().toString() == 'http://192.168.0.115/entry/result'
    widget.showResultWindow.close()


def test_shows_scoreboard_on_rfid_read(qtbot, mocker):
    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value="ABCDEFGIJKLMOPQ")
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.showResultPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.showResultWindow.scanrfid()

    qtbot.waitUntil(lambda: widget.showResultWindow.ui.webView.url().toString() ==
                             'http://192.168.0.115/entry/scoreboard?rfid=ABCDEFGIJKLMOPQ', timeout=2000)
    widget.showResultWindow.close()


RESULT_URL = 'http://192.168.0.115/entry/result'
SCOREBOARD_URL = 'http://192.168.0.115/entry/scoreboard?rfid=ABCDEFGIJKLMOPQ'
RFID = "ABCDEFGIJKLMOPQ"


@pytest.fixture
def show_result_window(qtbot, mocker):
    clock = mocker.patch('src.controller.ShowResultWindow.monotonic', return_value=0.0)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.showResultPushButton, QtCore.Qt.MouseButton.LeftButton)
    window = widget.showResultWindow
    window.timer.stop()
    yield window, clock
    window.close()


def test_keeps_scoreboard_while_chip_present(show_result_window):
    window, clock = show_result_window

    window.handleRfid(RFID)
    clock.return_value = 10.0
    window.handleRfid(RFID)

    assert window.ui.webView.url().toString() == SCOREBOARD_URL


def test_restores_result_list_after_chip_removed(show_result_window):
    window, clock = show_result_window

    window.handleRfid(RFID)
    clock.return_value = 2.0
    window.handleRfid(None)

    assert window.ui.webView.url().toString() == RESULT_URL


def test_keeps_scoreboard_within_min_display_time_after_chip_removed(show_result_window):
    window, clock = show_result_window

    window.handleRfid(RFID)
    clock.return_value = 1.0
    window.handleRfid(None)

    assert window.ui.webView.url().toString() == SCOREBOARD_URL


def test_restores_result_list_after_max_display_time(show_result_window):
    window, clock = show_result_window

    window.handleRfid(RFID)
    clock.return_value = 30.0
    window.handleRfid(RFID)

    assert window.ui.webView.url().toString() == RESULT_URL


def test_chip_blocked_for_shown_duration_after_max_display_time(show_result_window):
    window, clock = show_result_window

    window.handleRfid(RFID)
    clock.return_value = 30.0
    window.handleRfid(RFID)
    clock.return_value = 59.0
    window.handleRfid(RFID)

    assert window.ui.webView.url().toString() == RESULT_URL


def test_chip_shown_again_after_block_expires(show_result_window):
    window, clock = show_result_window

    window.handleRfid(RFID)
    clock.return_value = 30.0
    window.handleRfid(RFID)
    clock.return_value = 60.0
    window.handleRfid(RFID)

    assert window.ui.webView.url().toString() == SCOREBOARD_URL


def test_other_chip_shown_while_first_is_blocked(show_result_window):
    window, clock = show_result_window

    window.handleRfid(RFID)
    clock.return_value = 30.0
    window.handleRfid(RFID)
    window.handleRfid("OTHERCHIP")

    assert window.ui.webView.url().toString() == 'http://192.168.0.115/entry/scoreboard?rfid=OTHERCHIP'


def test_no_scoreboard_without_chip(qtbot, mocker):
    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value=None)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.showResultPushButton, QtCore.Qt.MouseButton.LeftButton)
    spy = mocker.spy(widget.showResultWindow, '_ShowResultWindow__onRfidRead')

    widget.showResultWindow.scanrfid()
    qtbot.waitUntil(lambda: spy.called, timeout=2000)

    assert widget.showResultWindow.ui.webView.url().toString() == 'http://192.168.0.115/entry/result'
    widget.showResultWindow.close()


def test_scanrfid_ignores_overlapping_calls_while_reading(qtbot, mocker):
    call_count = {'n': 0}

    def slow_get_tid(self):
        call_count['n'] += 1
        time.sleep(0.3)
        return "ABCDEFGIJKLMOPQ"

    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', slow_get_tid)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.showResultPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.showResultWindow.timer.stop()

    widget.showResultWindow.scanrfid()
    widget.showResultWindow.scanrfid()
    qtbot.waitUntil(lambda: widget.showResultWindow.ui.webView.url().toString() ==
                             'http://192.168.0.115/entry/scoreboard?rfid=ABCDEFGIJKLMOPQ', timeout=2000)

    assert call_count['n'] == 1
    widget.showResultWindow.close()


def test_close_event_while_read_in_flight_does_not_crash(qtbot, mocker):
    def slow_get_tid(self):
        time.sleep(0.2)
        return "ABCDEFGIJKLMOPQ"

    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', slow_get_tid)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.showResultPushButton, QtCore.Qt.MouseButton.LeftButton)

    widget.showResultWindow.scanrfid()
    widget.showResultWindow.close()


def test_resize_text(qtbot):
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.showResultPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.showResultWindow.resize(640, 480)
    widget.showResultWindow.resize(320, 240)
    widget.showResultWindow.resize(160, 80)
    widget.showResultWindow.close()


def test_close_event(qtbot):
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.showResultPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.showResultWindow.close()

    assert widget.isHidden() == False


def test_full_screen_button_enters_full_screen(qtbot):
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.showResultPushButton, QtCore.Qt.MouseButton.LeftButton)
    window = widget.showResultWindow

    qtbot.mouseClick(window.ui.fullScreenPushButton, QtCore.Qt.MouseButton.LeftButton)

    assert window.windowState() & QtCore.Qt.WindowState.WindowFullScreen
    window.close()


def test_full_screen_button_exits_full_screen_on_second_click(qtbot):
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.showResultPushButton, QtCore.Qt.MouseButton.LeftButton)
    window = widget.showResultWindow

    qtbot.mouseClick(window.ui.fullScreenPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.mouseClick(window.ui.fullScreenPushButton, QtCore.Qt.MouseButton.LeftButton)

    assert not window.windowState() & QtCore.Qt.WindowState.WindowFullScreen
    window.close()


def test_buttons_have_equal_size(qtbot):
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.showResultPushButton, QtCore.Qt.MouseButton.LeftButton)
    window = widget.showResultWindow

    window.resize(900, 600)
    window.layout().activate()

    assert window.ui.fullScreenPushButton.size() == window.ui.closePushButton.size()
    assert window.ui.fullScreenPushButton.font().pointSize() == window.ui.closePushButton.font().pointSize()
    window.close()


def test_full_screen_hides_buttons(qtbot):
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.showResultPushButton, QtCore.Qt.MouseButton.LeftButton)
    window = widget.showResultWindow

    qtbot.mouseClick(window.ui.fullScreenPushButton, QtCore.Qt.MouseButton.LeftButton)

    assert window.ui.fullScreenPushButton.isHidden()
    assert window.ui.closePushButton.isHidden()
    window.close()


def test_double_click_exits_full_screen_and_shows_buttons(qtbot):
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.showResultPushButton, QtCore.Qt.MouseButton.LeftButton)
    window = widget.showResultWindow
    qtbot.mouseClick(window.ui.fullScreenPushButton, QtCore.Qt.MouseButton.LeftButton)

    qtbot.mouseDClick(window.ui.webView, QtCore.Qt.MouseButton.LeftButton)

    assert not window.windowState() & QtCore.Qt.WindowState.WindowFullScreen
    assert not window.ui.fullScreenPushButton.isHidden()
    assert not window.ui.closePushButton.isHidden()
    window.close()

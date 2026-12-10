import sys
import time

import pytest, pytest_mock
from PyQt6 import QtCore, QtGui

from src.controller.ApplicationWindow import ApplicationWindow
from src.controller import ShowResultWindow as show_result_module

RFID = "ABCDEFGIJKLMOPQ"
FETCH_TIMEOUT_MS = 2000
RESUME_SECONDS = 3.0
ELEK = {'started': True, 'catpos': 1, 'catshort': 'F3', 'startnum': 101, 'lastname': 'Teszt',
        'firstname': 'Elek', 'nickname': None, 'team': False, 'givedup': False, 'circletimesum': '200',
        'event_name': 'Cél'}
ANNA = {'started': True, 'catpos': 1, 'catshort': 'N2', 'startnum': 102, 'lastname': 'Kiss',
        'firstname': 'Anna', 'nickname': None, 'team': False, 'givedup': False, 'circletimesum': '300',
        'event_name': 'Cél'}
BELA = {'started': False, 'catshort': 'F1', 'startnum': 201, 'lastname': 'Nagy', 'firstname': 'Béla',
        'nickname': None, 'team': False}
BOARD = {'eventName': 'Teszt verseny', 'distances': [
    {'id': 4, 'name': '10 km', 'rows': [ELEK, ANNA]},
    {'id': 5, 'name': 'Üres táv', 'rows': []},
    {'id': 3, 'name': '5 km', 'rows': [BELA]},
]}
# a 10 km-es futam fejléce a 0. sor, Elek az 1.
ELEK_ROW = 1
MANY_RUNNERS = 60
# Windowson a nagyobb betűk miatt 300 px magas ablakban a táblának csak ~30 px jutna
TALL_WINDOW_WIDTH = 800
TALL_WINDOW_HEIGHT = 700


def scoreboard_of(rfid):
    return {'eventName': 'Teszt verseny', 'lastname': rfid, 'nickname': None, 'firstname': 'Futó',
            'startnum': 101, 'distanceName': '10 km', 'lengthbase': False, 'hasPlace': True,
            'result': '00:03:20', 'absolutePos': 1, 'genderPos': 2, 'agePos': 3}


def many_runners_board():
    rows = [dict(ELEK, startnum=1000 + index, lastname='Futó%d' % index) for index in range(MANY_RUNNERS)]
    return {'eventName': 'Teszt verseny', 'distances': [{'id': 4, 'name': '10 km', 'rows': rows}]}


@pytest.fixture(autouse=True)
def isolated_conf(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)


@pytest.fixture(autouse=True)
def result_server(mocker):
    board = mocker.patch('src.models.ResultModel.ResultModel.fetch_result_board', return_value=(BOARD, ''))
    scoreboard = mocker.patch('src.models.ResultModel.ResultModel.fetch_scoreboard',
                              side_effect=lambda rfid: (scoreboard_of(rfid), ''))
    return board, scoreboard


def shows_runner(window, rfid):
    return window.ui.detailLabel.text().startswith('%s Futó' % rfid)


def cell_texts(table, row):
    return [table.item(row, column).text() for column in range(table.columnCount())]


@pytest.fixture
def open_window(qtbot):
    # a ShowResultWindow a főablak gyereke: a főablakot a teszt végéig életben kell tartani
    application_windows = []

    def _open_window():
        widget = ApplicationWindow()
        application_windows.append(widget)
        qtbot.mouseClick(widget.ui.showResultPushButton, QtCore.Qt.MouseButton.LeftButton)
        return widget.showResultWindow

    return _open_window


def scroll_until_held(window, max_steps=10000):
    for _ in range(max_steps):
        if window.isHolding():
            return
        window.scrollStep()


def test_shows_all_distances_in_one_list_on_open(qtbot, open_window):
    window = open_window()

    qtbot.waitUntil(lambda: window.ui.resultTable.rowCount() == 5, timeout=FETCH_TIMEOUT_MS)

    table = window.ui.resultTable
    assert window.ui.eventLabel.text() == 'Teszt verseny'
    assert table.item(0, 0).text() == '10 km'
    assert table.columnSpan(0, 0) == table.columnCount()
    assert cell_texts(table, ELEK_ROW) == ['1', '1', 'F3', '101', 'Teszt Elek', '00:03:20', 'Cél']
    assert cell_texts(table, 2)[4] == 'Kiss Anna'
    assert table.item(3, 0).text() == '5 km'
    assert cell_texts(table, 4) == ['', '', 'F1', '201', 'Nagy Béla', '00:00:00', 'Még nem rajtolt el']
    assert not window.isHolding()
    window.close()


def test_scroll_step_moves_list_down(qtbot, result_server, open_window):
    result_server[0].return_value = (many_runners_board(), '')
    window = open_window()
    window.resize(TALL_WINDOW_WIDTH, TALL_WINDOW_HEIGHT)
    qtbot.waitUntil(lambda: window.ui.resultTable.rowCount() == MANY_RUNNERS + 1, timeout=FETCH_TIMEOUT_MS)
    scroll_bar = window.ui.resultTable.verticalScrollBar()
    assert scroll_bar.maximum() > 0
    before = scroll_bar.value()

    window.scrollStep()

    assert scroll_bar.value() == before + show_result_module.SCROLL_STEP_PX
    window.close()


def test_list_is_refreshed_and_restarted_at_the_end(qtbot, mocker, result_server, open_window):
    mocker.patch.object(show_result_module, 'END_PAUSE_MS', 0)
    window = open_window()
    qtbot.waitUntil(lambda: window.ui.resultTable.rowCount() == 5, timeout=FETCH_TIMEOUT_MS)
    scroll_bar = window.ui.resultTable.verticalScrollBar()
    scroll_bar.setValue(scroll_bar.maximum())

    window.scrollStep()

    qtbot.waitUntil(lambda: result_server[0].call_count >= 2, timeout=FETCH_TIMEOUT_MS)
    qtbot.waitUntil(lambda: scroll_bar.value() == 0, timeout=FETCH_TIMEOUT_MS)
    assert not window.isHolding()
    window.close()


def test_result_board_error_shown_without_results(qtbot, result_server, open_window):
    result_server[0].return_value = (None, 'refused')
    window = open_window()

    qtbot.waitUntil(lambda: window.ui.eventLabel.text() == 'refused', timeout=FETCH_TIMEOUT_MS)
    window.close()


def test_result_list_without_results(qtbot, result_server, open_window):
    result_server[0].return_value = ({'eventName': 'Teszt verseny', 'distances': []}, '')
    window = open_window()

    qtbot.waitUntil(lambda: window.ui.resultTable.rowCount() == 1, timeout=FETCH_TIMEOUT_MS)
    assert window.ui.resultTable.item(0, 0).text() == show_result_module.NO_RESULT_TEXT
    window.close()


def test_rfid_read_shows_runner_details_and_highlights_row(qtbot, mocker, open_window):
    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value=RFID)
    window = open_window()
    qtbot.waitUntil(lambda: window.ui.resultTable.rowCount() == 5, timeout=FETCH_TIMEOUT_MS)

    window.scanrfid()

    qtbot.waitUntil(lambda: shows_runner(window, RFID), timeout=FETCH_TIMEOUT_MS)
    assert window.focused_rfid == RFID
    assert window.highlightedRow() == ELEK_ROW
    assert 'Idő: 00:03:20' in window.ui.detailLabel.text()
    window.close()


NARROW_WINDOW_WIDTH = 600


def test_runner_details_fit_into_window_width(qtbot, open_window):
    window = open_window()
    window.resize(NARROW_WINDOW_WIDTH, TALL_WINDOW_HEIGHT)
    qtbot.waitUntil(lambda: window.ui.resultTable.rowCount() == 5, timeout=FETCH_TIMEOUT_MS)

    window.showRunner(RFID)
    qtbot.waitUntil(lambda: shows_runner(window, RFID), timeout=FETCH_TIMEOUT_MS)

    label = window.ui.detailLabel
    metrics = QtGui.QFontMetrics(label.font())
    widest_line = max(metrics.horizontalAdvance(line) for line in label.text().split('\n'))
    assert widest_line <= window.ui.resultTable.width()
    window.close()


def test_list_scrolls_to_read_runner_and_stops(qtbot, result_server, open_window):
    rows = many_runners_board()['distances'][0]['rows']
    target = rows[MANY_RUNNERS - 5]
    result_server[0].return_value = (many_runners_board(), '')
    result_server[1].side_effect = lambda rfid: (dict(scoreboard_of(rfid), startnum=target['startnum']), '')
    window = open_window()
    window.resize(TALL_WINDOW_WIDTH, TALL_WINDOW_HEIGHT)
    qtbot.waitUntil(lambda: window.ui.resultTable.rowCount() == MANY_RUNNERS + 1, timeout=FETCH_TIMEOUT_MS)

    window.showRunner(RFID)
    qtbot.waitUntil(lambda: shows_runner(window, RFID), timeout=FETCH_TIMEOUT_MS)
    scroll_until_held(window)

    table = window.ui.resultTable
    target_row = MANY_RUNNERS - 5 + 1
    assert window.highlightedRow() == target_row
    assert window.isHolding()
    row_top = table.rowViewportPosition(target_row)
    assert 0 <= row_top and row_top + table.rowHeight(target_row) <= table.viewport().height()
    window.close()


def test_far_runner_is_reached_within_about_one_screen_of_steps(qtbot, result_server, open_window):
    rows = many_runners_board()['distances'][0]['rows']
    target = rows[MANY_RUNNERS - 5]
    result_server[0].return_value = (many_runners_board(), '')
    result_server[1].side_effect = lambda rfid: (dict(scoreboard_of(rfid), startnum=target['startnum']), '')
    window = open_window()
    window.resize(TALL_WINDOW_WIDTH, TALL_WINDOW_HEIGHT)
    qtbot.waitUntil(lambda: window.ui.resultTable.rowCount() == MANY_RUNNERS + 1, timeout=FETCH_TIMEOUT_MS)
    window.showRunner(RFID)
    qtbot.waitUntil(lambda: shows_runner(window, RFID), timeout=FETCH_TIMEOUT_MS)
    viewport_height = window.ui.resultTable.viewport().height()
    max_steps = viewport_height // show_result_module.SEEK_STEP_PX + 2

    scroll_until_held(window, max_steps=max_steps)

    assert window.isHolding()
    window.close()


def two_long_distances_board():
    rows = many_runners_board()['distances'][0]['rows']
    return {'eventName': 'Teszt verseny', 'distances': [{'id': 4, 'name': '10 km', 'rows': rows},
                                                        {'id': 3, 'name': '5 km', 'rows': rows}]}


def test_distance_label_shows_distance_of_top_visible_row(qtbot, result_server, open_window):
    result_server[0].return_value = (two_long_distances_board(), '')
    window = open_window()
    window.resize(TALL_WINDOW_WIDTH, TALL_WINDOW_HEIGHT)
    qtbot.waitUntil(lambda: window.ui.resultTable.rowCount() == 2 * (MANY_RUNNERS + 1), timeout=FETCH_TIMEOUT_MS)
    scroll_bar = window.ui.resultTable.verticalScrollBar()
    assert window.ui.distanceLabel.text() == '10 km'

    scroll_bar.setValue(scroll_bar.maximum())

    assert window.ui.distanceLabel.text() == '5 km'
    window.close()


def test_escape_closes_window_and_stops_timers(qtbot):
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.showResultPushButton, QtCore.Qt.MouseButton.LeftButton)
    window = widget.showResultWindow

    qtbot.keyClick(window, QtCore.Qt.Key.Key_Escape)

    assert not window.timer.isActive()
    assert not window.scrollTimer.isActive()
    assert widget.isVisible()


def test_runner_not_in_list_stops_scrolling_without_highlight(qtbot, result_server, open_window):
    result_server[1].side_effect = lambda rfid: (dict(scoreboard_of(rfid), startnum=999), '')
    window = open_window()
    qtbot.waitUntil(lambda: window.ui.resultTable.rowCount() == 5, timeout=FETCH_TIMEOUT_MS)

    window.showRunner(RFID)

    qtbot.waitUntil(lambda: shows_runner(window, RFID), timeout=FETCH_TIMEOUT_MS)
    assert window.highlightedRow() is None
    assert window.isHolding()
    window.close()


def test_unknown_chip_shows_server_message(qtbot, result_server, open_window):
    result_server[1].side_effect = lambda rfid: (None, 'Ismeretlen chip.')
    window = open_window()

    window.showRunner(RFID)

    qtbot.waitUntil(lambda: window.ui.detailLabel.text() == 'Ismeretlen chip.', timeout=FETCH_TIMEOUT_MS)
    assert window.highlightedRow() is None
    window.close()


def test_late_runner_answer_after_resume_is_ignored(qtbot, open_window):
    window = open_window()
    qtbot.waitUntil(lambda: window.ui.resultTable.rowCount() == 5, timeout=FETCH_TIMEOUT_MS)

    window._ShowResultWindow__onScoreboardFetched(RFID, scoreboard_of(RFID), '')

    assert window.ui.detailLabel.text() == ''
    assert window.highlightedRow() is None
    assert not window.isHolding()
    window.close()


@pytest.fixture
def show_result_window(qtbot, mocker):
    clock = mocker.patch('src.controller.ShowResultWindow.monotonic', return_value=0.0)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.showResultPushButton, QtCore.Qt.MouseButton.LeftButton)
    window = widget.showResultWindow
    window.timer.stop()
    qtbot.waitUntil(lambda: window.ui.resultTable.rowCount() == 5, timeout=FETCH_TIMEOUT_MS)
    yield window, clock
    window.close()


def test_keeps_runner_while_chip_present(show_result_window):
    window, clock = show_result_window

    window.handleRfid(RFID)
    clock.return_value = 10.0
    window.handleRfid(RFID)

    assert window.focused_rfid == RFID


def test_keeps_runner_shortly_after_chip_removed(show_result_window):
    window, clock = show_result_window

    window.handleRfid(RFID)
    clock.return_value = 5.0
    window.handleRfid(None)
    clock.return_value = 5.0 + RESUME_SECONDS - 0.5
    window.handleRfid(None)

    assert window.focused_rfid == RFID


def test_resumes_scrolling_some_seconds_after_chip_removed(show_result_window, qtbot):
    window, clock = show_result_window
    window.handleRfid(RFID)
    qtbot.waitUntil(lambda: shows_runner(window, RFID), timeout=FETCH_TIMEOUT_MS)

    clock.return_value = 5.0
    window.handleRfid(None)
    clock.return_value = 5.0 + RESUME_SECONDS
    window.handleRfid(None)

    assert window.focused_rfid is None
    assert window.ui.detailLabel.text() == ''
    assert window.highlightedRow() is None
    assert not window.isHolding()


def test_chip_put_back_during_grace_period_keeps_runner(show_result_window):
    window, clock = show_result_window

    window.handleRfid(RFID)
    clock.return_value = 5.0
    window.handleRfid(None)
    clock.return_value = 6.0
    window.handleRfid(RFID)
    clock.return_value = 5.0 + RESUME_SECONDS
    window.handleRfid(None)

    assert window.focused_rfid == RFID


def test_resumes_after_max_display_time(show_result_window):
    window, clock = show_result_window

    window.handleRfid(RFID)
    clock.return_value = 30.0
    window.handleRfid(RFID)

    assert window.focused_rfid is None
    assert not window.isHolding()


def test_chip_blocked_for_shown_duration_after_max_display_time(show_result_window):
    window, clock = show_result_window

    window.handleRfid(RFID)
    clock.return_value = 30.0
    window.handleRfid(RFID)
    clock.return_value = 59.0
    window.handleRfid(RFID)

    assert window.focused_rfid is None


def test_chip_shown_again_after_block_expires(show_result_window):
    window, clock = show_result_window

    window.handleRfid(RFID)
    clock.return_value = 30.0
    window.handleRfid(RFID)
    clock.return_value = 60.0
    window.handleRfid(RFID)

    assert window.focused_rfid == RFID


def test_other_chip_shown_while_first_is_blocked(show_result_window):
    window, clock = show_result_window

    window.handleRfid(RFID)
    clock.return_value = 30.0
    window.handleRfid(RFID)
    window.handleRfid("OTHERCHIP")

    assert window.focused_rfid == 'OTHERCHIP'


def test_no_scoreboard_without_chip(qtbot, mocker):
    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value=None)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.showResultPushButton, QtCore.Qt.MouseButton.LeftButton)
    spy = mocker.spy(widget.showResultWindow, '_ShowResultWindow__onRfidRead')

    widget.showResultWindow.scanrfid()
    qtbot.waitUntil(lambda: spy.called, timeout=2000)

    assert widget.showResultWindow.focused_rfid is None
    assert not widget.showResultWindow.isHolding()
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
    qtbot.waitUntil(lambda: shows_runner(widget.showResultWindow, RFID), timeout=FETCH_TIMEOUT_MS)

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

    qtbot.mouseDClick(window.ui.resultTable.viewport(), QtCore.Qt.MouseButton.LeftButton)

    assert not window.windowState() & QtCore.Qt.WindowState.WindowFullScreen
    assert not window.ui.fullScreenPushButton.isHidden()
    assert not window.ui.closePushButton.isHidden()
    window.close()


def test_does_not_load_web_engine(qtbot, open_window):
    window = open_window()

    assert not [name for name in sys.modules if name.startswith('PyQt6.QtWebEngine')]
    window.close()

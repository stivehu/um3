from PyQt6.QtCore import Qt

from tests.acceptance.conftest import CHIP_ANNA, CHIP_ELEK, WAIT_AFTER_READ_MS
from tests.acceptance.fake_server import RESULT_PAGE_TITLE, SCOREBOARD_PAGE_TITLE

MAX_DISPLAY_MS = 1500
ELEK_SCOREBOARD = SCOREBOARD_PAGE_TITLE % ('Teszt', 'Elek')
ANNA_SCOREBOARD = SCOREBOARD_PAGE_TITLE % ('Kiss', 'Anna')


def open_show_result(main_window, click):
    click(main_window.ui.showResultPushButton)
    return main_window.showResultWindow


def page_title(window):
    return window.ui.webView.title()


def test_result_list_is_loaded_from_timing_server(main_window, click, wait_until):
    window = open_show_result(main_window, click)

    wait_until(lambda: page_title(window) == RESULT_PAGE_TITLE)

    assert window.ui.webView.url().path() == '/entry/result'


def test_runner_scoreboard_stays_while_chip_on_reader(main_window, rfid_reader, qtbot, click, wait_until):
    window = open_show_result(main_window, click)

    rfid_reader.place(CHIP_ELEK)
    wait_until(lambda: page_title(window) == ELEK_SCOREBOARD)
    qtbot.wait(WAIT_AFTER_READ_MS * 2)

    assert page_title(window) == ELEK_SCOREBOARD
    assert window.ui.webView.url().query() == 'rfid=%s' % CHIP_ELEK


def test_result_list_returns_after_chip_removed(main_window, rfid_reader, click, wait_until):
    window = open_show_result(main_window, click)
    rfid_reader.place(CHIP_ELEK)
    wait_until(lambda: page_title(window) == ELEK_SCOREBOARD)

    rfid_reader.clear()

    wait_until(lambda: page_title(window) == RESULT_PAGE_TITLE)


def test_chip_left_on_reader_gives_way_to_others(main_window, rfid_reader, um_conf, qtbot, click, wait_until):
    um_conf.set(showresultmaxdisplaytime=MAX_DISPLAY_MS)
    window = open_show_result(main_window, click)
    rfid_reader.place(CHIP_ELEK)
    wait_until(lambda: page_title(window) == ELEK_SCOREBOARD)

    wait_until(lambda: page_title(window) == RESULT_PAGE_TITLE, timeout=MAX_DISPLAY_MS * 3)
    qtbot.wait(WAIT_AFTER_READ_MS * 2)
    assert page_title(window) == RESULT_PAGE_TITLE

    rfid_reader.place(CHIP_ANNA)
    wait_until(lambda: page_title(window) == ANNA_SCOREBOARD)


def test_full_screen_hides_buttons_until_double_click(main_window, qtbot, click):
    window = open_show_result(main_window, click)

    click(window.ui.fullScreenPushButton)

    assert window.isFullScreen()
    assert window.ui.fullScreenPushButton.isHidden()
    assert window.ui.closePushButton.isHidden()

    qtbot.mouseDClick(window.ui.webView.focusProxy() or window.ui.webView, Qt.MouseButton.LeftButton)

    assert not window.isFullScreen()
    assert not window.ui.fullScreenPushButton.isHidden()
    assert not window.ui.closePushButton.isHidden()

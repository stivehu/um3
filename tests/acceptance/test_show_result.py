from PyQt6.QtCore import Qt

from src.controller.ShowResultWindow import RESUME_AFTER_REMOVAL_SECONDS
from tests.acceptance.conftest import CHIP_ANNA, CHIP_ELEK, CHIP_UNKNOWN, WAIT_AFTER_READ_MS, WAIT_TIMEOUT_MS
from tests.acceptance.fake_server import EVENT_NAME, RFID_NOT_FOUND_MESSAGE

MAX_DISPLAY_MS = 1500
MS_PER_SECOND = 1000
RESUME_TIMEOUT_MS = int(RESUME_AFTER_REMOVAL_SECONDS * MS_PER_SECOND) + WAIT_TIMEOUT_MS
SCROLLING_LIST = 'scrolling list'
NAME_COLUMN = 4
# az 5 km-es futam fejléce után Anna, a 10 km-esben nincs felvett rajtszám
ANNA_ROW = 1


def open_show_result(main_window, click):
    click(main_window.ui.showResultPushButton)
    return main_window.showResultWindow


# görgő lista, vagy a beolvasott futó első sora (név (rajtszám) · futam), illetve a szerver üzenete
def shown(window):
    detail = window.ui.detailLabel.text()
    if detail:
        return detail.split('\n')[0]
    if window.ui.resultTable.rowCount() and not window.isHolding():
        return SCROLLING_LIST
    return None


def test_result_list_is_loaded_from_timing_server(main_window, click, wait_until):
    window = open_show_result(main_window, click)

    wait_until(lambda: shown(window) == SCROLLING_LIST)

    table = window.ui.resultTable
    assert window.ui.eventLabel.text() == EVENT_NAME
    assert table.item(0, 0).text() == '5 km'
    assert table.item(ANNA_ROW, NAME_COLUMN).text() == 'Kiss Anna'


def test_runner_stays_while_chip_on_reader(main_window, rfid_reader, qtbot, click, wait_until):
    window = open_show_result(main_window, click)
    wait_until(lambda: shown(window) == SCROLLING_LIST)

    rfid_reader.place(CHIP_ANNA)
    wait_until(lambda: window.isHolding())
    qtbot.wait(WAIT_AFTER_READ_MS * 2)

    assert shown(window) == 'Kiss Anna (102) · 5 km'
    assert window.highlightedRow() == ANNA_ROW
    assert 'Még nincs helyezés' in window.ui.detailLabel.text()


def test_runner_without_picked_up_bib_is_shown_without_row(main_window, rfid_reader, click, wait_until):
    window = open_show_result(main_window, click)

    rfid_reader.place(CHIP_ELEK)

    wait_until(lambda: shown(window) == 'Teszt Elek (101) · 10 km')
    assert window.highlightedRow() is None


def test_unknown_chip_shows_server_message(main_window, rfid_reader, click, wait_until):
    window = open_show_result(main_window, click)

    rfid_reader.place(CHIP_UNKNOWN)

    wait_until(lambda: shown(window) == RFID_NOT_FOUND_MESSAGE % CHIP_UNKNOWN)


def test_list_scrolls_on_some_seconds_after_chip_removed(main_window, rfid_reader, click, wait_until):
    window = open_show_result(main_window, click)
    rfid_reader.place(CHIP_ANNA)
    wait_until(lambda: window.isHolding())

    rfid_reader.clear()

    wait_until(lambda: shown(window) == SCROLLING_LIST, timeout=RESUME_TIMEOUT_MS)
    assert window.highlightedRow() is None


def test_chip_left_on_reader_gives_way_to_others(main_window, rfid_reader, um_conf, qtbot, click, wait_until):
    um_conf.set(showresultmaxdisplaytime=MAX_DISPLAY_MS)
    window = open_show_result(main_window, click)
    rfid_reader.place(CHIP_ELEK)
    wait_until(lambda: shown(window) == 'Teszt Elek (101) · 10 km')

    wait_until(lambda: shown(window) == SCROLLING_LIST, timeout=MAX_DISPLAY_MS * 3)
    qtbot.wait(WAIT_AFTER_READ_MS * 2)
    assert shown(window) == SCROLLING_LIST

    rfid_reader.place(CHIP_ANNA)
    wait_until(lambda: shown(window) == 'Kiss Anna (102) · 5 km')


def test_full_screen_hides_buttons_until_double_click(main_window, qtbot, click):
    window = open_show_result(main_window, click)

    click(window.ui.fullScreenPushButton)

    assert window.isFullScreen()
    assert window.ui.fullScreenPushButton.isHidden()
    assert window.ui.closePushButton.isHidden()

    qtbot.mouseDClick(window.ui.resultTable.viewport(), Qt.MouseButton.LeftButton)

    assert not window.isFullScreen()
    assert not window.ui.fullScreenPushButton.isHidden()
    assert not window.ui.closePushButton.isHidden()

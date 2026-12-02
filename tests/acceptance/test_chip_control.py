from tests.acceptance.conftest import CHIP_ANNA, CHIP_ELEK, WAIT_AFTER_READ_MS
from tests.acceptance.fake_server import NOT_PICKED_UP_STATE, PICKED_UP_STATE

NOT_PICKED_UP_STYLE = 'background-color: rgb(239, 41, 41);'


def open_chip_control(main_window, click):
    click(main_window.ui.chipControllPushButton)
    return main_window.chipControllWindow


def test_chip_on_reader_is_shown_automatically(main_window, rfid_reader, click, wait_until):
    window = open_chip_control(main_window, click)

    rfid_reader.place(CHIP_ANNA)
    wait_until(lambda: window.ui.startnumLineEdit.text() == '102')

    assert window.ui.lastnameLineEdit.text() == 'Kiss'
    assert window.ui.firstnameLineEdit.text() == 'Anna'
    assert window.ui.genderLineEdit.text() == 'Nő'
    assert window.ui.agegroupLineEdit.text() == '19-30 év'
    assert window.ui.pickedupLineEdit.text() == PICKED_UP_STATE
    assert window.ui.distanceLineEdit.parent().styleSheet() == ''


def test_chip_not_handed_out_is_marked_red(main_window, rfid_reader, click, wait_until):
    window = open_chip_control(main_window, click)

    rfid_reader.place(CHIP_ELEK)
    wait_until(lambda: window.ui.startnumLineEdit.text() == '101')

    assert window.ui.pickedupLineEdit.text() == NOT_PICKED_UP_STATE
    assert window.ui.distanceLineEdit.parent().styleSheet() == NOT_PICKED_UP_STYLE


def test_fields_are_cleared_after_chip_removed(main_window, rfid_reader, click, wait_until):
    window = open_chip_control(main_window, click)
    rfid_reader.place(CHIP_ELEK)
    wait_until(lambda: window.ui.startnumLineEdit.text() == '101')

    rfid_reader.clear()

    wait_until(lambda: window.ui.startnumLineEdit.text() == '')
    assert window.ui.distanceLineEdit.parent().styleSheet() == ''


def test_closed_window_stops_polling_reader(main_window, rfid_reader, qtbot, click, wait_until):
    # olvasás után a szünet végén újrainduló időzítő a bezárt ablakban is tovább olvasná a soros portot,
    # miközben már egy másik pult ablaka használja
    window = open_chip_control(main_window, click)
    rfid_reader.place(CHIP_ELEK)
    wait_until(lambda: window.ui.startnumLineEdit.text() == '101')

    click(window.ui.closePushButton)
    reads_at_close = rfid_reader.open_count
    qtbot.wait(WAIT_AFTER_READ_MS * 3)

    assert rfid_reader.open_count == reads_at_close


def test_unreachable_server_is_reported(main_window, rfid_reader, race_server, click, wait_until):
    window = open_chip_control(main_window, click)
    race_server.down = True

    rfid_reader.place(CHIP_ELEK)

    wait_until(lambda: window.ui.statusBar.text() != '')
    assert window.ui.startnumLineEdit.text() == ''

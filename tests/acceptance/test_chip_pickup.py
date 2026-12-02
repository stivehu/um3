from tests.acceptance.conftest import CHIP_ANNA, CHIP_ELEK, CHIP_UNKNOWN
from tests.acceptance.fake_server import NOT_PICKED_UP_STATE, PICKED_UP_STATE


def open_pickup_window(main_window, click):
    click(main_window.ui.entryPickupPushButton)
    return main_window.entrypickupWindow


def test_desk_hands_out_chip_after_reading_it(main_window, rfid_reader, race_server, click, wait_until):
    window = open_pickup_window(main_window, click)
    rfid_reader.place(CHIP_ELEK)

    click(window.ui.readRfidPushButton)
    wait_until(lambda: window.ui.startnumLineEdit.text() == '101')

    assert window.ui.lastnameLineEdit.text() == 'Teszt'
    assert window.ui.firstnameLineEdit.text() == 'Elek'
    assert window.ui.distanceLineEdit.text() == '10 km'
    assert window.ui.pickedupLineEdit.text() == NOT_PICKED_UP_STATE
    assert window.ui.entryPickupPushButton.isEnabled()
    assert not window.ui.entryPickdownPushButton.isEnabled()

    click(window.ui.entryPickupPushButton)

    assert race_server.timing_entry(101)['pickedUp'] is True
    assert window.ui.pickedupLineEdit.text() == PICKED_UP_STATE
    assert window.ui.statusBar.text() == ''
    assert not window.ui.entryPickupPushButton.isEnabled()
    assert window.ui.entryPickdownPushButton.isEnabled()


def test_desk_takes_back_chip(main_window, rfid_reader, race_server, click, wait_until):
    window = open_pickup_window(main_window, click)
    rfid_reader.place(CHIP_ANNA)

    click(window.ui.readRfidPushButton)
    wait_until(lambda: window.ui.pickedupLineEdit.text() == PICKED_UP_STATE)
    click(window.ui.entryPickdownPushButton)

    assert race_server.timing_entry(102)['pickedUp'] is False
    assert window.ui.pickedupLineEdit.text() == NOT_PICKED_UP_STATE
    assert window.ui.statusBar.text() == ''


def test_unknown_chip_shows_server_message(main_window, rfid_reader, click, wait_until):
    window = open_pickup_window(main_window, click)
    rfid_reader.place(CHIP_UNKNOWN)

    click(window.ui.readRfidPushButton)
    wait_until(lambda: window.ui.statusBar.text() != '')

    assert window.ui.statusBar.text() == 'No Item found with rfid %s' % CHIP_UNKNOWN
    assert window.ui.startnumLineEdit.text() == ''


def test_two_chips_on_reader_are_rejected(main_window, rfid_reader, race_server, click, wait_until):
    window = open_pickup_window(main_window, click)
    rfid_reader.place(CHIP_ELEK, CHIP_ANNA)

    click(window.ui.readRfidPushButton)
    wait_until(lambda: window.ui.statusBar.text() != '')

    assert window.ui.statusBar.text() == 'Több chip!'
    assert window.ui.startnumLineEdit.text() == ''
    assert race_server.requests_to('/api/entry/view-by-rfid') == []


def test_unplugged_reader_shows_read_error(main_window, rfid_reader, click, wait_until):
    window = open_pickup_window(main_window, click)
    rfid_reader.unplug()

    click(window.ui.readRfidPushButton)
    wait_until(lambda: window.ui.statusBar.text() != '')

    assert window.ui.statusBar.text() == 'olvasási hiba'


def test_closing_returns_to_main_window(main_window, click):
    window = open_pickup_window(main_window, click)
    assert not main_window.isVisible()

    click(window.ui.closePushButton)

    assert main_window.isVisible()


def test_pickup_without_read_chip_changes_nothing(main_window, race_server, click):
    window = open_pickup_window(main_window, click)

    click(window.ui.entryPickupPushButton)

    assert race_server.requests_to('/api/entry/update-by-rfid') == []
    assert window.ui.startnumLineEdit.text() == ''


def test_hand_out_while_server_down_is_reported_and_runner_cleared(main_window, rfid_reader, race_server, click,
                                                                   wait_until):
    window = open_pickup_window(main_window, click)
    rfid_reader.place(CHIP_ELEK)
    click(window.ui.readRfidPushButton)
    wait_until(lambda: window.ui.startnumLineEdit.text() == '101')
    race_server.down = True

    click(window.ui.entryPickupPushButton)

    assert window.ui.statusBar.text() != ''
    assert window.ui.startnumLineEdit.text() == ''
    assert not window.ui.entryPickupPushButton.isEnabled()

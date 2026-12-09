import os
import stat
import sys
from time import monotonic

import pytest
from PyQt6.QtGui import QColor, QPalette

from tests.acceptance.conftest import CHIP_ANNA, CHIP_NEW, PASSWORD, USERNAME, WAIT_AFTER_READ_MS
from tests.acceptance.fake_server import STALLED_SERVER_HOLD_SECONDS

LOGGED_IN_COLOR = QColor(0, 255, 0)
LOGIN_REQUIRED_COLOR = QColor(255, 0, 0)
VIEW_FROM_STARTNUM_PATH = '/api/entry/view-from-startnum'
MAINTENANCE_PAGE = '<html><head><title>Karbantartás</title></head><body>Karbantartás</body></html>'
GROUP_AND_OTHER_PERMISSIONS = 0o077


def open_preentry(main_window, click):
    click(main_window.ui.preEntryPushButton)
    return main_window.preentry


def login_button_color(window):
    return window.ui.loginpushButton.palette().brush(QPalette.ColorGroup.Active, QPalette.ColorRole.Button).color()


def login(window, qtbot, click, password=PASSWORD):
    qtbot.keyClicks(window.ui.usernamelineEdit, USERNAME)
    qtbot.keyClicks(window.ui.passwordlineEdit, password)
    click(window.ui.loginpushButton)


def read_startnum(window, qtbot, click, startnum):
    window.ui.startnumHeaderlineEdit.clear()
    qtbot.keyClicks(window.ui.startnumHeaderlineEdit, startnum)
    click(window.ui.readpushButton)


def history(window):
    return [window.ui.historylistWidget.item(row).text() for row in range(window.ui.historylistWidget.count())]


def test_login_with_wrong_password_is_marked_red(main_window, qtbot, click):
    window = open_preentry(main_window, click)

    login(window, qtbot, click, password='rossz')

    assert login_button_color(window) == LOGIN_REQUIRED_COLOR


def test_login_shows_green_and_entry_can_be_read(main_window, qtbot, click):
    window = open_preentry(main_window, click)

    login(window, qtbot, click)
    read_startnum(window, qtbot, click, '201')

    assert login_button_color(window) == LOGGED_IN_COLOR
    assert window.ui.lastnamelineEdit.text() == 'Nagy'
    assert window.ui.firstnamelineEdit.text() == 'Béla'
    assert window.ui.distancelineEdit.text() == '21 km'
    assert window.ui.startnumlineEdit.text() == '201'
    assert window.ui.statusBar.text() == ''


def test_reading_without_login_asks_for_login(main_window, qtbot, click):
    window = open_preentry(main_window, click)

    read_startnum(window, qtbot, click, '201')

    assert login_button_color(window) == LOGIN_REQUIRED_COLOR
    assert window.ui.lastnamelineEdit.text() == ''


def test_unknown_startnum_keeps_current_entry(main_window, qtbot, click):
    window = open_preentry(main_window, click)
    login(window, qtbot, click)
    read_startnum(window, qtbot, click, '201')

    read_startnum(window, qtbot, click, '999')

    assert window.ui.statusBar.text() == 'Not exists startnum: 999'
    assert window.ui.startnumHeaderlineEdit.text() == '201'
    assert window.ui.lastnamelineEdit.text() == 'Nagy'
    assert window.ui.startnumlineEdit.text() == '201'


def test_next_does_not_step_past_last_startnum(main_window, qtbot, click):
    window = open_preentry(main_window, click)
    login(window, qtbot, click)
    read_startnum(window, qtbot, click, '203')

    click(window.ui.nextpushButton)

    assert window.ui.statusBar.text() == 'Not exists startnum: 204'
    assert window.ui.startnumHeaderlineEdit.text() == '203'
    assert window.ui.lastnamelineEdit.text() == 'Fekete'


def test_unpaid_entry_is_warned(main_window, qtbot, click):
    window = open_preentry(main_window, click)
    login(window, qtbot, click)

    read_startnum(window, qtbot, click, '203')

    assert window.ui.statusBar.text() == 'Not payed'


def test_insert_save_next_pairs_chip_and_steps_to_next_startnum(main_window, rfid_reader, race_server, qtbot,
                                                                click, wait_until):
    window = open_preentry(main_window, click)
    login(window, qtbot, click)
    read_startnum(window, qtbot, click, '201')

    rfid_reader.place(CHIP_NEW)
    wait_until(lambda: window.ui.rfidHeaderlineEdit.text() == CHIP_NEW)
    click(window.ui.insertSaveNextpushButton)

    assert race_server.registrations['201']['rfid'] == CHIP_NEW
    assert window.ui.startnumHeaderlineEdit.text() == '202'
    assert window.ui.lastnamelineEdit.text() == 'Szabó'
    assert any('Saved %s to 201' % CHIP_NEW in line for line in history(window))

    qtbot.wait(WAIT_AFTER_READ_MS * 2)
    assert window.ui.rfidHeaderlineEdit.text() == ''


def test_chip_already_paired_is_not_saved_twice(main_window, rfid_reader, race_server, qtbot, click, wait_until):
    window = open_preentry(main_window, click)
    login(window, qtbot, click)
    read_startnum(window, qtbot, click, '201')

    rfid_reader.place(CHIP_ANNA)
    wait_until(lambda: window.ui.rfidHeaderlineEdit.text() == CHIP_ANNA)
    click(window.ui.insertSaveNextpushButton)

    assert race_server.registrations['201']['rfid'] is None
    assert window.ui.statusBar.text() == 'Double rfid. Check: 203'
    assert window.ui.startnumHeaderlineEdit.text() == '201'


def test_stored_credentials_log_in_automatically(main_window, um_conf, qtbot, click):
    um_conf.set(entrysiteusername=USERNAME, entrysitepassword=PASSWORD)

    window = open_preentry(main_window, click)
    read_startnum(window, qtbot, click, '202')

    assert login_button_color(window) == LOGGED_IN_COLOR
    assert window.ui.lastnamelineEdit.text() == 'Szabó'


def test_store_password_saves_credentials_to_config(main_window, um_conf, qtbot, click):
    window = open_preentry(main_window, click)
    window.ui.storePasswordcheckBox.setChecked(True)

    login(window, qtbot, click)

    assert um_conf.get('entrysiteusername') == USERNAME
    assert um_conf.get('entrysitepassword') == PASSWORD


def test_prev_and_next_step_between_startnums(main_window, qtbot, click):
    window = open_preentry(main_window, click)
    login(window, qtbot, click)
    read_startnum(window, qtbot, click, '202')

    click(window.ui.prevpushButton)

    assert window.ui.startnumHeaderlineEdit.text() == '201'
    assert window.ui.lastnamelineEdit.text() == 'Nagy'

    click(window.ui.nextpushButton)

    assert window.ui.startnumHeaderlineEdit.text() == '202'
    assert window.ui.lastnamelineEdit.text() == 'Szabó'


def test_insert_then_save_pairs_chip_with_shown_entry(main_window, rfid_reader, race_server, qtbot, click,
                                                      wait_until):
    window = open_preentry(main_window, click)
    login(window, qtbot, click)
    read_startnum(window, qtbot, click, '202')
    rfid_reader.place(CHIP_NEW)
    wait_until(lambda: window.ui.rfidHeaderlineEdit.text() == CHIP_NEW)

    click(window.ui.insertpushButton)

    assert window.ui.rfidlineEdit.text() == CHIP_NEW
    assert window.ui.rfidHeaderlineEdit.text() == ''
    assert race_server.registrations['202']['rfid'] is None

    click(window.ui.savepushButton)

    assert race_server.registrations['202']['rfid'] == CHIP_NEW
    assert window.ui.startnumHeaderlineEdit.text() == '202'
    assert any('Saved %s to 202' % CHIP_NEW in line for line in history(window))


def test_not_payed_warning_stays_while_reader_is_empty(main_window, qtbot, click, wait_for_scans):
    window = open_preentry(main_window, click)
    login(window, qtbot, click)
    read_startnum(window, qtbot, click, '203')

    wait_for_scans()

    assert window.ui.statusBar.text() == 'Not payed'


def test_failed_read_does_not_leave_previous_runner_for_new_startnum(main_window, race_server, qtbot, click):
    # a fejlécben már 202 áll: ha alatta 201 adatai maradnak, a chipet a rossz nevezőhöz mentenék
    window = open_preentry(main_window, click)
    login(window, qtbot, click)
    read_startnum(window, qtbot, click, '201')
    race_server.down = True

    click(window.ui.nextpushButton)

    assert window.ui.startnumHeaderlineEdit.text() == '202'
    assert window.ui.startnumlineEdit.text() != '201'
    assert window.ui.statusBar.text() != ''


def test_save_while_server_down_is_not_reported_as_saved(main_window, rfid_reader, race_server, qtbot, click,
                                                         wait_until):
    window = open_preentry(main_window, click)
    login(window, qtbot, click)
    read_startnum(window, qtbot, click, '202')
    rfid_reader.place(CHIP_NEW)
    wait_until(lambda: window.ui.rfidHeaderlineEdit.text() == CHIP_NEW)
    click(window.ui.insertpushButton)
    race_server.down = True

    click(window.ui.savepushButton)

    assert "Can't  save %s to 202" % CHIP_NEW in history(window)[0]
    assert window.ui.statusBar.text() != ''


def test_insert_history_names_inserted_chip(main_window, rfid_reader, qtbot, click, wait_until):
    window = open_preentry(main_window, click)
    login(window, qtbot, click)
    read_startnum(window, qtbot, click, '202')
    rfid_reader.place(CHIP_NEW)
    wait_until(lambda: window.ui.rfidHeaderlineEdit.text() == CHIP_NEW)

    click(window.ui.insertpushButton)

    assert 'Insert %s to startnum 202' % CHIP_NEW in history(window)[0]


PASSWORD_WITH_PERCENT = 'ti%tok'


def test_stored_password_with_percent_sign_logs_in_again(main_window, race_server, um_conf, qtbot, click):
    race_server.users = {USERNAME: PASSWORD_WITH_PERCENT}
    window = open_preentry(main_window, click)
    window.ui.storePasswordcheckBox.setChecked(True)
    login(window, qtbot, click, password=PASSWORD_WITH_PERCENT)
    click(window.ui.closepushButton)

    window = open_preentry(main_window, click)

    assert um_conf.get('entrysitepassword') == PASSWORD_WITH_PERCENT
    assert login_button_color(window) == LOGGED_IN_COLOR


def test_closed_window_stops_polling_reader(main_window, rfid_reader, qtbot, click, wait_until):
    window = open_preentry(main_window, click)
    rfid_reader.place(CHIP_NEW)
    wait_until(lambda: window.ui.rfidHeaderlineEdit.text() == CHIP_NEW)

    click(window.ui.closepushButton)
    reads_at_close = rfid_reader.open_count
    qtbot.wait(WAIT_AFTER_READ_MS * 3)

    assert rfid_reader.open_count == reads_at_close


def test_unreachable_entry_site_with_stored_credentials_is_marked_red(main_window, race_server, um_conf, click):
    # az automatikus bejelentkezés az ablak megnyitásakor fut: a hálózati hiba ne állítsa le a pultot
    um_conf.set(entrysiteusername=USERNAME, entrysitepassword=PASSWORD)
    race_server.down = True

    window = open_preentry(main_window, click)

    assert window.isVisible()
    assert login_button_color(window) == LOGIN_REQUIRED_COLOR


def test_entry_site_without_login_form_is_marked_red(main_window, race_server, qtbot, click):
    # pl. elgépelt cím vagy karbantartási oldal: a válaszban nincs CSRF token
    race_server.login_page = MAINTENANCE_PAGE
    window = open_preentry(main_window, click)

    login(window, qtbot, click)

    assert login_button_color(window) == LOGIN_REQUIRED_COLOR


def test_not_answering_entry_site_does_not_freeze_the_desk(main_window, race_server, qtbot, click):
    window = open_preentry(main_window, click)
    race_server.stalled = True

    started = monotonic()
    login(window, qtbot, click)

    assert monotonic() - started < STALLED_SERVER_HOLD_SECONDS
    assert login_button_color(window) == LOGIN_REQUIRED_COLOR


@pytest.mark.skipif(sys.platform == 'win32', reason='POSIX fájljogosultság')
def test_stored_password_is_not_readable_by_other_users(main_window, um_conf, qtbot, click):
    window = open_preentry(main_window, click)
    window.ui.storePasswordcheckBox.setChecked(True)

    login(window, qtbot, click)

    assert stat.S_IMODE(os.stat(um_conf.path).st_mode) & GROUP_AND_OTHER_PERMISSIONS == 0


def test_typed_startnum_is_sent_as_one_value(main_window, race_server, qtbot, click):
    # a beírt '&' ne nyisson új paramétert: a Yii az utolsó azonos nevűt veszi, így egy másik nevező töltődne be
    window = open_preentry(main_window, click)
    login(window, qtbot, click)

    read_startnum(window, qtbot, click, '201&startnum=203')

    assert race_server.requests_to(VIEW_FROM_STARTNUM_PATH)[-1]['query'] == {'startnum': '201&startnum=203'}
    assert window.ui.lastnamelineEdit.text() == ''

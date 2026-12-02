import csv
import re
from datetime import datetime

from src.models.OfflineResultModel import OfflineResultModel
from tests.acceptance.conftest import CHIP_ANNA, CHIP_ELEK, CHIP_UNKNOWN, UNREACHABLE_SERVER
from tests.acceptance.fake_server import NOT_EXISTS_ENTRY

CREATE_TIMESTAMP_PATH = '/api/entry/create-timestamp-from-rfid'


def daily_rows(um_conf):
    file_name = OfflineResultModel(um_conf.get('offlineresultfile')).daily_file_name(datetime.now())
    with open(file_name, newline='', encoding=OfflineResultModel.FILE_ENCODING) as file:
        return list(csv.DictReader(file))


def open_send_result(main_window, click):
    click(main_window.ui.sendresultPushButton)
    return main_window.sendresultWindow


def read_chip_once(rfid_reader, wait_until, condition, chip=CHIP_ELEK):
    rfid_reader.place(chip)
    wait_until(condition)
    rfid_reader.clear()


def test_online_read_is_sent_and_logged_with_same_uuid(main_window, rfid_reader, race_server, um_conf, click,
                                                       wait_until):
    window = open_send_result(main_window, click)

    read_chip_once(rfid_reader, wait_until, lambda: window.ui.startnumLineEdit.text() == '101')
    window.close()

    assert window.ui.lastnameLineEdit.text() == 'Teszt'
    assert window.ui.firstnameLineEdit.text() == 'Elek'
    assert window.ui.timestampLineEdit.text() != ''
    assert window.ui.rfidLineEdit.isHidden()
    rows = daily_rows(um_conf)
    assert {row['rfid'] for row in rows} == {CHIP_ELEK}
    assert {row['event_uuid'] for row in rows} == set(race_server.laptimers)


def test_offline_mode_chosen_in_settings_writes_file_only(main_window, rfid_reader, race_server, um_conf, click,
                                                          click_indicator, wait_until):
    click(main_window.ui.settingPushButton)
    settings = main_window.settingsWindow
    click_indicator(settings.ui.offlineResultSendModeRadioButton)
    click(settings.ui.savePushButton)
    click(settings.ui.closePushButton)

    window = open_send_result(main_window, click)
    read_chip_once(rfid_reader, wait_until, lambda: window.ui.rfidLineEdit.text() == CHIP_ELEK)
    window.close()

    assert um_conf.get('resultsendmode') == 'offline'
    assert window.windowTitle().startswith('OFFLINE mode')
    assert window.ui.startnumLineEdit.text() == ''
    assert window.ui.statusBar.text().startswith('Offline saved:')
    assert {row['rfid'] for row in daily_rows(um_conf)} == {CHIP_ELEK}
    assert race_server.requests_to(CREATE_TIMESTAMP_PATH) == []


def test_online_read_is_kept_in_file_when_server_unreachable(main_window, rfid_reader, um_conf, click, wait_until):
    um_conf.set(serverip=UNREACHABLE_SERVER)
    window = open_send_result(main_window, click)

    read_chip_once(rfid_reader, wait_until, lambda: window.ui.statusBar.text() != '')
    window.close()

    assert window.ui.statusBar.text().startswith('Server not reachable, saved to file')
    assert {row['rfid'] for row in daily_rows(um_conf)} == {CHIP_ELEK}


def test_unknown_chip_does_not_leave_previous_runner_on_screen(main_window, rfid_reader, race_server, um_conf,
                                                               click, wait_until):
    window = open_send_result(main_window, click)
    read_chip_once(rfid_reader, wait_until, lambda: window.ui.startnumLineEdit.text() == '101')

    read_chip_once(rfid_reader, wait_until, lambda: window.ui.statusBar.text() == NOT_EXISTS_ENTRY,
                   chip=CHIP_UNKNOWN)
    window.close()

    assert window.ui.startnumLineEdit.text() == ''
    assert window.ui.lastnameLineEdit.text() == ''
    assert window.ui.timestampLineEdit.text() == ''
    assert CHIP_UNKNOWN in {laptimer['rfid'] for laptimer in race_server.laptimers.values()}
    assert CHIP_UNKNOWN in {row['rfid'] for row in daily_rows(um_conf)}


def test_offline_status_counts_rows_saved_in_this_window(main_window, rfid_reader, um_conf, click, wait_until):
    um_conf.set(resultsendmode='offline')
    window = open_send_result(main_window, click)

    read_chip_once(rfid_reader, wait_until, lambda: window.ui.rfidLineEdit.text() == CHIP_ELEK)
    read_chip_once(rfid_reader, wait_until, lambda: window.ui.rfidLineEdit.text() == CHIP_ANNA, chip=CHIP_ANNA)
    window.close()

    saved_count = int(re.search(r'\((\d+) rows\)', window.ui.statusBar.text()).group(1))
    assert saved_count == len(daily_rows(um_conf))
    assert {row['rfid'] for row in daily_rows(um_conf)} == {CHIP_ELEK, CHIP_ANNA}


def test_file_write_error_is_shown_but_result_still_sent(main_window, rfid_reader, race_server, um_conf, tmp_path,
                                                         click, wait_until):
    um_conf.set(offlineresultfile=tmp_path / 'nincs-ilyen-mappa' / 'results.csv')
    window = open_send_result(main_window, click)

    read_chip_once(rfid_reader, wait_until, lambda: window.ui.startnumLineEdit.text() == '101')
    window.close()

    assert window.ui.statusBar.text().startswith('Saving to file failed')
    assert 'color: red' in window.ui.statusBar.styleSheet()
    assert CHIP_ELEK in {laptimer['rfid'] for laptimer in race_server.laptimers.values()}


def test_file_write_error_stays_visible_while_reader_is_empty(main_window, rfid_reader, um_conf, tmp_path, click,
                                                              wait_until, wait_for_scans):
    # a célban dolgozó ember nem nézi folyamatosan a képernyőt: a biztonsági mentés hibája ne tűnjön el
    # a következő üres olvasással
    um_conf.set(offlineresultfile=tmp_path / 'nincs-ilyen-mappa' / 'results.csv')
    window = open_send_result(main_window, click)
    read_chip_once(rfid_reader, wait_until, lambda: window.ui.startnumLineEdit.text() == '101')

    wait_for_scans()
    window.close()

    assert window.ui.statusBar.text().startswith('Saving to file failed')


def test_server_unreachable_warning_stays_visible_while_reader_is_empty(main_window, rfid_reader, um_conf, click,
                                                                        wait_until, wait_for_scans):
    um_conf.set(serverip=UNREACHABLE_SERVER)
    window = open_send_result(main_window, click)
    read_chip_once(rfid_reader, wait_until, lambda: window.ui.statusBar.text() != '')

    wait_for_scans()
    window.close()

    assert window.ui.statusBar.text().startswith('Server not reachable, saved to file')

from datetime import date

from PyQt6.QtCore import QDate
from PyQt6.QtWidgets import QMessageBox

from tests.acceptance.conftest import CHIP_NEW, UNREACHABLE_SERVER
from tests.acceptance.fake_server import NOT_PICKED_UP_STATE

AGE = 35
REQUIRED_FIELD_STYLE = 'background-color: rgb(239, 0, 0);'
NEW_STARTNUM = '150'
TAKEN_STARTNUM = '101'


def open_local_entry(main_window, click):
    click(main_window.ui.localEntrypushButton)
    return main_window.localentry


def combo_items(combo):
    return [combo.itemText(index) for index in range(combo.count())]


def birthday_for_age(age):
    return QDate(date.today().year - age, 3, 15)


def fill_form(window, rfid_reader, click, type_text, wait_until, startnum=NEW_STARTNUM):
    rfid_reader.place(CHIP_NEW)
    click(window.ui.readRfidPushButton)
    wait_until(lambda: window.ui.rfidLineEdit.text() == CHIP_NEW)
    rfid_reader.clear()
    type_text(window.ui.startnumLineEdit, startnum)
    type_text(window.ui.lastnameLineEdit, 'Próba')
    type_text(window.ui.firstnameLineEdit, 'Péter')
    type_text(window.ui.settlementLineEdit, 'Békéscsaba')
    window.ui.distanceComboBox.setCurrentText('10 km')
    window.ui.genderComboBox.setCurrentText('Férfi')
    window.ui.birthdayDateEdit.setDate(birthday_for_age(AGE))


def answer_with(button):
    def _answer(message_box):
        message_box.button(button).click()
    return _answer


def test_comboboxes_are_loaded_from_server(main_window, click):
    window = open_local_entry(main_window, click)

    assert combo_items(window.ui.distanceComboBox) == ['5 km', '10 km']
    assert combo_items(window.ui.genderComboBox) == ['Férfi', 'Nő']
    assert combo_items(window.ui.agegroupComboBox) == ['7-18 év', '19-30 év', '31-40 év']
    assert window.ui.distanceComboBox.currentIndex() == -1


def test_new_entry_is_saved_to_timing_server(main_window, rfid_reader, race_server, click, type_text, wait_until):
    window = open_local_entry(main_window, click)

    fill_form(window, rfid_reader, click, type_text, wait_until)

    assert window.ui.agegroupComboBox.currentText() == '31-40 év'

    click(window.ui.savePushButton)

    assert len(race_server.created_entries) == 1
    created = race_server.created_entries[0]
    assert {key: created[key] for key in ['startnum', 'lastname', 'firstname', 'settlement', 'rfid', 'birthsday',
                                          'distance_id', 'category0_id', 'category1_id']} == {
        'startnum': NEW_STARTNUM, 'lastname': 'Próba', 'firstname': 'Péter', 'settlement': 'Békéscsaba',
        'rfid': CHIP_NEW, 'birthsday': birthday_for_age(AGE).toString('yyyy-MM-dd'),
        'distance_id': '4', 'category0_id': '1', 'category1_id': '6'}
    assert window.ui.statusBarLabel.text() == 'New entry added'
    assert window.ui.startnumLineEdit.text() == ''
    assert window.ui.rfidLineEdit.text() == ''


def test_startnum_taken_on_server_is_reported_and_form_kept(main_window, rfid_reader, race_server, click,
                                                            type_text, wait_until):
    window = open_local_entry(main_window, click)
    fill_form(window, rfid_reader, click, type_text, wait_until, startnum=TAKEN_STARTNUM)

    click(window.ui.savePushButton)

    assert race_server.created_entries == []
    assert window.ui.statusBarLabel.text() == 'Startnum "%s" has already been taken.' % TAKEN_STARTNUM
    assert window.ui.startnumLineEdit.text() == TAKEN_STARTNUM
    assert window.ui.rfidLineEdit.text() == CHIP_NEW


def test_late_entry_gets_chip_handed_out_at_pickup_desk(main_window, rfid_reader, race_server, click, type_text,
                                                        wait_until):
    window = open_local_entry(main_window, click)
    fill_form(window, rfid_reader, click, type_text, wait_until)
    click(window.ui.savePushButton)
    click(window.ui.closePushButton)

    click(main_window.ui.entryPickupPushButton)
    pickup = main_window.entrypickupWindow
    rfid_reader.place(CHIP_NEW)
    click(pickup.ui.readRfidPushButton)
    wait_until(lambda: pickup.ui.startnumLineEdit.text() == NEW_STARTNUM)

    assert pickup.ui.lastnameLineEdit.text() == 'Próba'
    assert pickup.ui.pickedupLineEdit.text() == NOT_PICKED_UP_STATE

    click(pickup.ui.entryPickupPushButton)

    assert race_server.timing_entry(int(NEW_STARTNUM))['pickedUp'] is True


def test_missing_required_fields_are_not_sent(main_window, race_server, click):
    window = open_local_entry(main_window, click)

    click(window.ui.savePushButton)

    assert race_server.created_entries == []
    assert window.ui.startnumLineEdit.styleSheet() == REQUIRED_FIELD_STYLE
    assert window.ui.distanceComboBox.styleSheet() == REQUIRED_FIELD_STYLE


def test_new_button_clears_form_after_confirmation(main_window, click, type_text, on_modal):
    window = open_local_entry(main_window, click)
    type_text(window.ui.lastnameLineEdit, 'Próba')
    window.ui.distanceComboBox.setCurrentText('10 km')

    on_modal(QMessageBox, answer_with(QMessageBox.StandardButton.Ok))
    click(window.ui.newPushButton)

    assert window.ui.lastnameLineEdit.text() == ''
    assert window.ui.distanceComboBox.currentIndex() == -1


def test_new_button_keeps_form_when_cancelled(main_window, click, type_text, on_modal):
    window = open_local_entry(main_window, click)
    type_text(window.ui.lastnameLineEdit, 'Próba')

    on_modal(QMessageBox, answer_with(QMessageBox.StandardButton.Cancel))
    click(window.ui.newPushButton)

    assert window.ui.lastnameLineEdit.text() == 'Próba'


def test_unreachable_server_is_reported_and_form_stays_usable(main_window, um_conf, click):
    um_conf.set(serverip=UNREACHABLE_SERVER)
    window = open_local_entry(main_window, click)

    assert window.ui.statusBarLabel.text() == 'Server error'
    assert window.ui.distanceComboBox.count() == 0

    window.ui.birthdayDateEdit.setDate(birthday_for_age(AGE))

    assert window.ui.agegroupComboBox.currentIndex() == -1

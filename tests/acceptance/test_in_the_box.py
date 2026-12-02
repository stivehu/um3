from PyQt6.QtCore import Qt

from tests.acceptance.conftest import CHIP_ANNA, CHIP_ELEK, UNREACHABLE_SERVER

# A "Dobozban maradt" ablak a verseny után a dobozban maradt chipeket jelöli
# meg: csak olyan nevezőt, akinek a chipje a szerver szerint a dobozban van.
SET_IN_THE_BOX_PATH = '/api/entry/setinthebox'
ID_IS_EXIST_PATH = '/api/entry/idisexist'


def open_in_the_box(main_window, click):
    click(main_window.ui.inTheBoxesPushButton)
    return main_window.showInTheBoxes


def table_values(window):
    model = window.ui.startnumTableView.model()
    return [model.index(row, column).data() for row in range(model.rowCount(None))
            for column in range(model.columnCount(None))]


def enter_startnum(window, qtbot, startnum):
    qtbot.keyClicks(window.ui.startnumLineEdit, startnum)
    qtbot.keyClick(window.ui.startnumLineEdit, Qt.Key.Key_Return)


def test_box_content_is_listed_with_counter(main_window, click):
    window = open_in_the_box(main_window, click)

    assert window.ui.counterValuelabel.text() == '1'
    assert table_values(window) == [102]


def test_chip_left_in_the_box_is_marked_by_reader(main_window, rfid_reader, race_server, click, wait_until):
    open_in_the_box(main_window, click)

    rfid_reader.place(CHIP_ANNA)

    wait_until(lambda: race_server.requests_to(SET_IN_THE_BOX_PATH) != [])
    assert race_server.requests_to(SET_IN_THE_BOX_PATH)[0]['query'] == {'mode': 'rfid', 'id': CHIP_ANNA}


def test_chip_not_in_the_box_is_not_marked(main_window, rfid_reader, race_server, click, wait_until):
    window = open_in_the_box(main_window, click)

    rfid_reader.place(CHIP_ELEK)

    wait_until(lambda: race_server.requests_to(ID_IS_EXIST_PATH) != [])
    assert race_server.requests_to(SET_IN_THE_BOX_PATH) == []
    assert race_server.timing_entry(101)['inTheBox'] is False
    assert window.ui.counterValuelabel.text() == '1'


def test_startnum_left_in_the_box_is_marked(main_window, race_server, qtbot, click):
    window = open_in_the_box(main_window, click)

    enter_startnum(window, qtbot, '102')

    assert race_server.requests_to(SET_IN_THE_BOX_PATH)[0]['query'] == {'mode': 'startnum', 'id': '102'}
    assert window.ui.startnumLineEdit.text() == ''
    assert window.ui.counterValuelabel.text() == '1'


def test_startnum_not_in_the_box_is_not_marked(main_window, race_server, qtbot, click):
    window = open_in_the_box(main_window, click)

    enter_startnum(window, qtbot, '101')

    assert race_server.requests_to(SET_IN_THE_BOX_PATH) == []
    assert race_server.timing_entry(101)['inTheBox'] is False
    assert table_values(window) == [102]


def test_list_shows_boxes_marked_at_other_desk(main_window, race_server, qtbot, click):
    window = open_in_the_box(main_window, click)
    race_server.timing_entry(101)['inTheBox'] = True

    enter_startnum(window, qtbot, '101')

    assert window.ui.counterValuelabel.text() == '2'
    assert table_values(window) == [101, 102]


def test_unreachable_server_is_reported(main_window, um_conf, click, wait_for_scans):
    # üres lista és 0-s számláló mellett nem derülne ki, hogy a szerver nem érhető el
    um_conf.set(serverip=UNREACHABLE_SERVER)

    window = open_in_the_box(main_window, click)
    wait_for_scans()

    assert window.ui.statusBar.text() != ''


def test_typed_startnum_is_sent_as_one_value(main_window, race_server, qtbot, click):
    # a beírt '&' ne nyisson új paramétert: a Yii az utolsó azonos nevűt veszi, így más nevező kerülne a dobozba
    window = open_in_the_box(main_window, click)

    enter_startnum(window, qtbot, '102&id=101')

    assert race_server.requests_to(ID_IS_EXIST_PATH)[-1]['query'] == {'mode': 'startnum', 'id': '102&id=101'}
    assert race_server.requests_to(SET_IN_THE_BOX_PATH) == []

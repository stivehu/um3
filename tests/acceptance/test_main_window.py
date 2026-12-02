import pytest

from tests.acceptance.conftest import CHIP_ELEK


def test_read_chip_copies_tid_to_clipboard(main_window, rfid_reader, monkeypatch, click, wait_until):
    clipboard = []
    monkeypatch.setattr('src.controller.ApplicationWindow.pyperclip.copy', clipboard.append)
    rfid_reader.place(CHIP_ELEK)

    click(main_window.ui.rfidPushButton)
    wait_until(lambda: main_window.ui.rfidLineEdit.text() == CHIP_ELEK)

    assert clipboard == [CHIP_ELEK]


@pytest.mark.parametrize('button, window_attribute', [
    ('entryPickupPushButton', 'entrypickupWindow'),
    ('chipControllPushButton', 'chipControllWindow'),
    ('localEntrypushButton', 'localentry'),
    ('preEntryPushButton', 'preentry'),
    ('sendresultPushButton', 'sendresultWindow'),
    ('settingPushButton', 'settingsWindow'),
    ('inTheBoxesPushButton', 'showInTheBoxes'),
    ('showResultPushButton', 'showResultWindow'),
])
def test_child_window_replaces_main_window_until_closed(main_window, click, button, window_attribute):
    click(getattr(main_window.ui, button))
    child = getattr(main_window, window_attribute)

    assert child.isVisible()
    assert not main_window.isVisible()

    child.close()

    assert main_window.isVisible()

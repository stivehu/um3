import pytest
from PyQt6 import sip
from PyQt6.QtCore import QCoreApplication, QEvent

from src.controller.WindowMixin import _wait_for_active_workers


@pytest.fixture(autouse=True)
def close_leftover_windows(qapp):
    # A tesztek többsége ApplicationWindow()-t hoz létre lezárás nélkül; ezek
    # az ablakok a futás végéig élnek és újrarajzolódnak a későbbi tesztek
    # eseményciklusaiban, ami a Qt festőkódjában SIGSEGV-hez vezetett.
    # close() helyett hide()+deleteLater(): az ApplicationWindow.closeEvent
    # exit()-et hív, a gyerekablakoké pedig újra megjeleníti a szülőt.
    yield
    _wait_for_active_workers()
    qapp.processEvents()
    for widget in qapp.topLevelWidgets():
        if sip.isdeleted(widget):
            continue
        widget.hide()
        if widget.parentWidget() is None:
            widget.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    qapp.processEvents()

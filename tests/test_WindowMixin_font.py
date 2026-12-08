from PyQt6.QtGui import QFontInfo
from PyQt6.QtWidgets import QApplication, QWidget

from src.controller.WindowMixin import ResizeFontMixin

ENLARGED_WINDOW_WIDTH = 1600
FONT_DIVISOR = 40


class ResizableWidget(ResizeFontMixin, QWidget):
    pass


def test_resized_font_keeps_the_application_font_family(qtbot):
    # üres családnévvel a Qt bármilyen (akár nagyon széles) betűtípust
    # választhat, ami Windows alatt kilógatta az ablakok tartalmát
    widget = ResizableWidget()
    qtbot.addWidget(widget)
    widget.resize(ENLARGED_WINDOW_WIDTH, ENLARGED_WINDOW_WIDTH)

    font = widget._resizeFont(divisor=FONT_DIVISOR)

    assert QFontInfo(font).family() == QFontInfo(QApplication.font()).family()
    assert font.pointSize() == ENLARGED_WINDOW_WIDTH // FONT_DIVISOR

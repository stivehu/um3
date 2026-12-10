import os
from pathlib import Path

import pytest
import PyQt6

FROZEN_BUILD_DIR_VARIABLE = 'UM3_FROZEN_BUILD_DIR'
QT_DIR = Path(PyQt6.__file__).resolve().parent / 'Qt6'
WEBENGINE_PROCESS_NAMES = ('QtWebEngineProcess.exe', 'QtWebEngineProcess')

pytestmark = pytest.mark.skipif(
    not os.environ.get(FROZEN_BUILD_DIR_VARIABLE),
    reason=f'{FROZEN_BUILD_DIR_VARIABLE} is not set (only after "python setup.py build")',
)


@pytest.fixture
def frozen_file_names():
    build_dir = Path(os.environ[FROZEN_BUILD_DIR_VARIABLE])
    return {path.name for path in build_dir.rglob('*') if path.is_file()}


def _qt_file_names(relative_dir):
    return {path.name for path in (QT_DIR / relative_dir).glob('*') if path.is_file()}


# Az Eredmény kijelző QWebEngineView-ja futás közben indítja a Chromium
# renderelő folyamatát; ha ez vagy az erőforrásai hiányoznak a cx_Freeze
# buildből, az ablak megnyílik, majd az egész program leáll.
def test_contains_webengine_process(frozen_file_names):
    assert frozen_file_names & set(WEBENGINE_PROCESS_NAMES)


def test_contains_webengine_resources(frozen_file_names):
    resources = _qt_file_names('resources')

    assert resources
    assert resources - frozen_file_names == set()


def test_contains_webengine_locales(frozen_file_names):
    locales = _qt_file_names(Path('translations') / 'qtwebengine_locales')

    assert locales
    assert locales - frozen_file_names == set()

import os
import sys
from pathlib import Path

import pytest
import PyQt6

FROZEN_BUILD_DIR_VARIABLE = 'UM3_FROZEN_BUILD_DIR'
QT_DIR = Path(PyQt6.__file__).resolve().parent / 'Qt6'
WEBENGINE_PROCESS_NAMES = ('QtWebEngineProcess.exe', 'QtWebEngineProcess')
FROZEN_EXECUTABLE_NAME = 'main.exe'
MSVC_RUNTIME_DLLS = ('msvcp140.dll', 'vcruntime140.dll', 'vcruntime140_1.dll')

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


# A Qt 6.12 legalább 14.40-es MSVC futtatókörnyezetet igényel; a régi
# rendszer-MSVCP140.dll (pl. 14.36) mellett hozzáférési hibával leáll, ezért a
# buildnek a saját runtime DLL-jeit a main.exe mellé kell tennie.
@pytest.mark.skipif(sys.platform != 'win32', reason='MSVC runtime only on Windows')
def test_contains_msvc_runtime_next_to_executable():
    build_dir = Path(os.environ[FROZEN_BUILD_DIR_VARIABLE])
    executable = next(build_dir.rglob(FROZEN_EXECUTABLE_NAME))
    present = {path.name.lower() for path in executable.parent.iterdir()}

    assert set(MSVC_RUNTIME_DLLS) - present == set()


def test_contains_webengine_locales(frozen_file_names):
    locales = _qt_file_names(Path('translations') / 'qtwebengine_locales')

    assert locales
    assert locales - frozen_file_names == set()

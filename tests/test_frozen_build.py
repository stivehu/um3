import os
import sys
from pathlib import Path

import pytest

FROZEN_BUILD_DIR_VARIABLE = 'UM3_FROZEN_BUILD_DIR'
WEBENGINE_FILE_MARKER = 'webengine'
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


# Az Eredmény kijelző natív Qt nézet: a QtWebEngine (Chromium) Windows alatt
# leállította a programot, ezért semmilyen része nem kerülhet a buildbe.
def test_does_not_contain_webengine(frozen_file_names):
    assert {name for name in frozen_file_names if WEBENGINE_FILE_MARKER in name.lower()} == set()


# A Qt 6.12 legalább 14.40-es MSVC futtatókörnyezetet igényel; a régi
# rendszer-MSVCP140.dll (pl. 14.36) mellett hozzáférési hibával leáll, ezért a
# buildnek a saját runtime DLL-jeit a main.exe mellé kell tennie.
@pytest.mark.skipif(sys.platform != 'win32', reason='MSVC runtime only on Windows')
def test_contains_msvc_runtime_next_to_executable():
    build_dir = Path(os.environ[FROZEN_BUILD_DIR_VARIABLE])
    executable = next(build_dir.rglob(FROZEN_EXECUTABLE_NAME))
    present = {path.name.lower() for path in executable.parent.iterdir()}

    assert set(MSVC_RUNTIME_DLLS) - present == set()


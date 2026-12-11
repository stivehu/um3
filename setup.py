import sys
from cx_Freeze import setup, Executable

try:
    from cx_Freeze.hooks import get_qt_plugins_paths
except ImportError:
    get_qt_plugins_paths = None

import os

BASE_VERSION = "0.6"
BUILD_NUMBER = os.environ.get("UM3_BUILD_NUMBER", "0")

# Dependencies are automatically detected, but it might need fine tuning.
# "packages": ["os"] is used as example only
translate = os.path.join(os.path.dirname(__file__), "src", "messages", "hu_HU.qm")
include_files = [translate]
if get_qt_plugins_paths:
    # Inclusion of extra plugins (since cx_Freeze 6.8b2)
    # cx_Freeze imports automatically the following plugins depending of the
    # use of some modules:
    # imageformats, platforms, platformthemes, styles - QtGui
    # mediaservice - QtMultimedia
    # printsupport - QtPrintSupport
    for plugin_name in (
         "accessible",
         "iconengines",
        # "platforminputcontexts",
        # "xcbglintegrations",
        # "egldeviceintegrations",
        "wayland-decoration-client",
        "wayland-graphics-integration-client",
        # "wayland-graphics-integration-server",
        "wayland-shell-integration",
    ):
        include_files += get_qt_plugins_paths("PyQt6", plugin_name)
icon_png = os.path.join(os.path.dirname(__file__), "src", "resources", "icon.png")
icon_ico = os.path.join(os.path.dirname(__file__), "src", "resources", "icon.ico")
include_files += [
    (icon_png, "icon.png"),
]


# a Qt 6.12 legalább 14.40-es MSVC runtime-ot igényel; a gépen lévő régebbi
# MSVCP140.dll mellett hozzáférési hibával leáll
# az Eredmény kijelző natív Qt nézet: a QtWebEngine (Chromium) nem kerülhet a buildbe
build_exe_options = {"excludes": ["tkinter", "PyQt6.QtWebEngineCore", "PyQt6.QtWebEngineWidgets"],
                     "include_files": include_files, "optimize": 2, "include_msvcr": True}
# soha nem változhat: erről ismeri fel az MSI a korábbi verziót, és telepítés előtt eltávolítja
# (az um.conf a %LOCALAPPDATA%\um3 alatt van, azt nem az MSI telepítette, nem törli)
UPGRADE_CODE = "{D1FB7187-1833-42C7-BB09-D2BDCEEC99A0}"
bdist_msi_options = {
    "all_users": True,
    "upgrade_code": UPGRADE_CODE
}

# base="Win32GUI" should be used only for Windows GUI app
base = None
if sys.platform == "win32":
    base = "Win32GUI"

setup(
    name="um3",
    version=f"{BASE_VERSION}.{BUILD_NUMBER}",
    description="User manager 3",
    options={"build_exe": build_exe_options,
             "bdist_msi": bdist_msi_options},
    executables=[Executable("main.py", base=base, icon=icon_ico, shortcut_name="Nevező kezelő", shortcut_dir="DesktopFolder", )]
)

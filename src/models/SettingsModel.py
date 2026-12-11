import os
import shutil
import sys
from configparser import ConfigParser

CONFIG_FILE = 'um.conf'
# Windowson a telepítési mappa (Program Files) nem a felhasználó beállításainak helye
WINDOWS_CONFIG_DIR_ENV = 'LOCALAPPDATA'
WINDOWS_CONFIG_SUBDIR = 'um3'
# a nevezési oldal jelszava is benne lehet: más felhasználó ne olvashassa
CONFIG_FILE_MODE = 0o600


class SettingsModel(object):
    RESULT_SEND_MODE_ONLINE = 'online'
    RESULT_SEND_MODE_OFFLINE = 'offline'
    DEFAULT_OFFLINE_RESULT_FILE = 'offline-results.csv'
    # a főablak gombjai az um.conf-ban egyenként tilthatók: <objectName>Enabled = False
    MAIN_WINDOW_BUTTONS = ('localEntrypushButton', 'preEntryPushButton', 'entryPickupPushButton',
                           'chipControllPushButton', 'inTheBoxesPushButton', 'showResultPushButton',
                           'sendresultPushButton', 'rfidPushButton', 'settingPushButton', 'timesyncPushButton',
                           'exitPushButton')
    MAIN_WINDOW_BUTTON_FLAG = '%sEnabled'

    def __init__(self):
        # interpoláció nélkül: a jelszóban és az URL-ben előforduló '%' ne okozzon hibát
        self.__config = ConfigParser(interpolation=None)
        self.__config['DEFAULT'] = {
            "ServerIp": "192.168.0.115",
            "ChipcontrollInterval": 1000,
            "ChipcontrollWaitAfterRead": 1500,
            "ShowResultMaxDisplayTime": 30000,
            "AutoMaximizeOpeningWindow": False,
            "AutoResizeWindow": False,
            "CommPort": self.get_default_com_port(),
            "EntrySiteUrl": "https://www.polarsport.hu/",
            "EntrySiteUsername": False,
            "EntrySitePassword": False,
            "ResultSendMode": self.RESULT_SEND_MODE_ONLINE,
            "OfflineResultFile": self.DEFAULT_OFFLINE_RESULT_FILE,
            "TimeSyncPassword": ""
        }
        for button in self.MAIN_WINDOW_BUTTONS:
            self.__config['DEFAULT'][self.MAIN_WINDOW_BUTTON_FLAG % button] = 'True'
        self.__config_file = self.get_config_file_path()
        if self.__config_file != CONFIG_FILE:
            self.migrate_legacy_config(self.__config_file)
        self.__config.read(self.__config_file)

    @staticmethod
    def get_config_file_path():
        if sys.platform == "win32":
            return os.path.join(os.environ[WINDOWS_CONFIG_DIR_ENV], WINDOWS_CONFIG_SUBDIR, CONFIG_FILE)
        return CONFIG_FILE

    @staticmethod
    def migrate_legacy_config(config_file):
        # a korábbi verziók a munkakönyvtárba (telepítve: Program Files) írták az um.conf-ot
        if os.path.exists(config_file) or not os.path.exists(CONFIG_FILE):
            return
        os.makedirs(os.path.dirname(config_file), exist_ok=True)
        try:
            shutil.move(CONFIG_FILE, config_file)
        except PermissionError:
            # rendszergazdai jog nélkül a Program Files-ból nem törölhető: legalább a beállítások jöjjenek át
            shutil.copyfile(CONFIG_FILE, config_file)

    def save_config(self):
        config_dir = os.path.dirname(self.__config_file)
        if config_dir:
            os.makedirs(config_dir, exist_ok=True)
        # a meglévő fájl jogát a csonkolás és a jelszó kiírása előtt szűkítjük, az újat eleve így hozzuk létre
        if os.path.exists(self.__config_file):
            try:
                os.chmod(self.__config_file, CONFIG_FILE_MODE)
            except OSError:
                # pl. FAT fájlrendszer vagy más felhasználó fájlja: a mentés ettől még sikerüljön
                pass
        fd = os.open(self.__config_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, CONFIG_FILE_MODE)
        with os.fdopen(fd, 'w') as configfile:
            self.__config.write(configfile)

    def get_default_com_port(self, base=True):
        result = None
        if sys.platform == "linux":
            result = "/dev/ttyUSB0" if base else "/dev/ttyUSB"
        elif sys.platform == "win32":
            result = "COM3" if base else 'COM'
        return result

    def get_server_ip(self):
        return self.__config['DEFAULT']['ServerIp']

    def set_server_ip(self, value):
        self.__config['DEFAULT']['ServerIp'] = str(value)
        return self

    def get_chipcontroll_interval(self):
        return int(self.__config['DEFAULT']['ChipcontrollInterval'])

    def set_chipcontroll_interval(self, value):
        self.__config['DEFAULT']['ChipcontrollInterval'] = str(value)
        return self

    def get_chipcontroll_wait_after_read(self):
        return int(self.__config['DEFAULT']['ChipcontrollWaitAfterRead'])

    def set_chipcontroll_wait_after_read(self, value):
        self.__config['DEFAULT']['ChipcontrollWaitAfterRead'] = str(value)
        return self

    def get_show_result_max_display_time(self):
        return int(self.__config['DEFAULT']['ShowResultMaxDisplayTime'])

    def set_show_result_max_display_time(self, value):
        self.__config['DEFAULT']['ShowResultMaxDisplayTime'] = str(value)
        return self

    def get_auto_maximize_opening_window(self):
        return self.__config['DEFAULT']['AutoMaximizeOpeningWindow'] == 'True'

    def set_auto_maximize_opening_window(self, value):
        if value == True:
            self.__config['DEFAULT']['AutoMaximizeOpeningWindow'] = 'True'
        else:
            self.__config['DEFAULT']['AutoMaximizeOpeningWindow'] = 'False'
        return self

    def get_auto_resize_window(self):
        return self.__config['DEFAULT']['AutoResizeWindow'] == 'True'

    def set_auto_resize_window(self, value):
        if value == True:
            self.__config['DEFAULT']['AutoResizeWindow'] = 'True'
        else:
            self.__config['DEFAULT']['AutoResizeWindow'] = 'False'
        return self

    def get_comm_port(self):
        return self.__config['DEFAULT']['CommPort']

    def set_comm_port(self, value):
        self.__config['DEFAULT']['CommPort'] = value
        return self

    def get_entry_site_url(self):
        return self.__config['DEFAULT']['EntrySiteUrl']

    def set_entry_site_url(self, value):
        self.__config['DEFAULT']['EntrySiteUrl'] = value
        return self

    def get_entry_site_username(self):
        value = self.__config['DEFAULT']['EntrySiteUsername']
        return False if value == 'False' else value

    def set_entry_site_username(self, value):
        self.__config['DEFAULT']['EntrySiteUsername'] = value
        return self

    def get_entry_site_password(self):
        value = self.__config['DEFAULT']['EntrySitePassword']
        return False if value == 'False' else value

    def set_entry_site_password(self, value):
        self.__config['DEFAULT']['EntrySitePassword'] = value
        return self

    def get_result_send_mode(self):
        return self.__config['DEFAULT']['ResultSendMode']

    def set_result_send_mode(self, value):
        self.__config['DEFAULT']['ResultSendMode'] = value
        return self

    def get_offline_result_file(self):
        return self.__config['DEFAULT']['OfflineResultFile']

    def set_offline_result_file(self, value):
        self.__config['DEFAULT']['OfflineResultFile'] = value
        return self

    def get_time_sync_password(self):
        return self.__config['DEFAULT']['TimeSyncPassword']

    def set_time_sync_password(self, value):
        self.__config['DEFAULT']['TimeSyncPassword'] = value
        return self

    def is_main_window_button_enabled(self, button):
        try:
            return self.__config['DEFAULT'].getboolean(self.MAIN_WINDOW_BUTTON_FLAG % button)
        except ValueError:
            # elgépelt érték: a gomb tiltva marad, a pult ettől még elindul
            return False

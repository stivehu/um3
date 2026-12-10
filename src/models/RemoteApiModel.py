from urllib.parse import urlencode

import requests
from requests.exceptions import ConnectionError

from src.models.SettingsModel import SettingsModel
from bs4 import BeautifulSoup
import json

# a nevezési oldal (akár interneten) lassabb lehet, de nem válaszoló szerver ne fagyassza le a pultot
LOGIN_TIMEOUT_SECONDS = 5
NO_CSRF_TOKEN_ERROR = "No CSRF token on the login page"
# a timelaps Otherdata::MAIN_ID: a verseny adatai (pl. neve) egyetlen sorban
EVENT_DATA_ID = 1


class RemoteApiModel(object):

    def __init__(self):
        self.__settings = SettingsModel()
        self.error = ''
        self.__server = self.__settings.get_server_ip()
        self.status_code = 0
        self.__session = requests.session()

    def get_update_pickeding_url(self, rfid, upordown):
        if upordown == "up" or upordown == "down":
            return "http://{server}/api/entry/update-by-rfid?{query}".format(
                server=self.__server, query=urlencode({'rfid': rfid, 'state': upordown}))
        return None

    def list_in_thebox_link(self):
        return "http://{server}/api/entry/listinthebox".format(server=self.__server)

    def setinthebox_link(self, mode, id):
        return "http://{server}/api/entry/setinthebox?{query}".format(server=self.__server,
                                                                      query=urlencode({'mode': mode, 'id': id}))

    def idisexist_link(self, mode, id):
        return "http://{server}/api/entry/idisexist?{query}".format(server=self.__server,
                                                                    query=urlencode({'mode': mode, 'id': id}))

    def get_entry_from_rfid(self, rfid):
        return "http://{server}/api/entry/view-by-rfid?{query}".format(server=self.__server,
                                                                       query=urlencode({'rfid': rfid}))

    def create_entry_timestamp_from_rfid(self, rfid, event_uuid=None):
        query = {'rfid': rfid}
        if event_uuid is not None:
            query['event_uuid'] = event_uuid
        return "http://{server}/api/entry/create-timestamp-from-rfid?{query}".format(server=self.__server,
                                                                                     query=urlencode(query))

    def get_distance_link(self):
        return "http://{server}/api/distance/index".format(server=self.__server)

    def get_agegroup_link(self):
        return "http://{server}/api/category/agegroup-index".format(server=self.__server)

    def get_gender_link(self):
        return "http://{server}/api/category/gender-index".format(server=self.__server)

    def get_create_entry_link(self):
        return "http://{server}/api/entry/create".format(server=self.__server)

    def get_distance_data_url(self):
        return "http://{server}/entry/get-distance-data".format(server=self.__server)

    def get_event_data_url(self):
        return "http://{server}/api/otherdata/view?{query}".format(server=self.__server,
                                                                   query=urlencode({'id': EVENT_DATA_ID}))

    def get_entry_from_startnum(self, startnum):
        return "{server}/api/entry/view-from-startnum?{query}".format(
            server=self.__settings.get_entry_site_url(),
            query=urlencode({'startnum': startnum}))

    def get_login_url(self):
        return "{server}/myuser/login".format(server=self.__settings.get_entry_site_url())

    def get_update_rfid_from_startnum(self, startnum, rfid):
        return "{server}/api/entry/update-rfid-from-startnum?{query}" \
            .format(server=self.__settings.get_entry_site_url(), query=urlencode({'startnum': startnum, 'rfid': rfid}))

    def get_logged_in_url(self):
        return "{server}/user/admin/index".format(server=self.__settings.get_entry_site_url())

    def login(self, login):
        try:
            return self.__login(login)
        except IOError:
            self.error = "IO error"
            self.status_code = 0
            return False

    def __login(self, login):
        response = self.__session.get(self.get_login_url(), timeout=LOGIN_TIMEOUT_SECONDS)
        if response.status_code == 200:
            signin = BeautifulSoup(response._content, 'html.parser')
            csrf_meta = signin.find('meta', attrs={'name': 'csrf-token'})
            csrf_token = csrf_meta.get('content') if csrf_meta is not None else None
            # pl. elgépelt cím vagy karbantartási oldal
            if not csrf_token:
                self.error = NO_CSRF_TOKEN_ERROR
                self.status_code = response.status_code
                return False
            login['_csrf'] = csrf_token
            login['ajax'] = 'login-form'
            self.__session.post(self.get_login_url(), data=login, timeout=LOGIN_TIMEOUT_SECONDS)
            response = self.__session.get(self.get_logged_in_url(), allow_redirects=False,
                                          timeout=LOGIN_TIMEOUT_SECONDS)
            if response.status_code == 200:
                return True
            else:
                self.error = response.reason
                self.status_code = response.status_code
                return False
        else:
            self.error = response.reason
            self.status_code = response.status_code
            return False

    def sendAjaxRequest(self, link, mode='get', params=None):
        response = None
        self.error = ''
        # hálózati hibánál nincs válasz: ne maradjon meg az előző kérés (pl. 200-as) státusza
        self.status_code = 0
        try:
            if mode == "put":
                response = self.__session.put(link, params=params, timeout=1, allow_redirects=False)
            elif mode == "get":
                response = self.__session.get(link, params=params, timeout=1, allow_redirects=False)
            elif mode == "post":
                response = self.__session.post(link, data=params, timeout=1, allow_redirects=False)
            if response.status_code == 200 or response.status_code == 201:
                self.status_code = response.status_code
                # a Yii void actionjei (pl. update-by-rfid, setinthebox) üres törzzsel válaszolnak
                if not response.content:
                    return None
                return response.json()
            else:
                self.error = self.__error_message(self.__error_body(response.text))
                self.status_code = response.status_code
                return None
        # except ConnectionError:
        #     self.error = "Connection error"
        except IOError:
            self.error = "IO error"
            return None
        except json.JSONDecodeError:
            self.error = "Server error"
            self.status_code = 451
            return None
        return response

    @staticmethod
    def __error_body(text):
        # a Yii átirányítása (pl. bejelentkezés nélkül 302) üres törzsű,
        # a webszerver saját hibaoldala (pl. élesben a 404) HTML: a státuszkód ettől még érvényes
        if not text:
            return None
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return None

    @staticmethod
    def __error_message(error_body):
        if isinstance(error_body, dict):
            return error_body.get('message', '')
        # a Yii validációs hibája (422): [{"field": ..., "message": ...}, ...]
        if isinstance(error_body, list):
            return "\n".join(error['message'] for error in error_body)
        return ''

    # def __sendRequest(self, mode, link, params):
    #     if mode == "put":
    #         return requests.put(link, params=params, timeout=1)
    #     elif mode == "get":
    #         return requests.get(link, params=params, timeout=1)
    #     elif mode == "post":
    #         return requests.post(link, params=params, timeout=1)

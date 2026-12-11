# um3 architektúra- és függvénytérkép

Tömör, kereshető térkép a kódbázishoz. Célja, hogy egy új feladat előtt gyorsan
eldönthető legyen, melyik fájlban van a releváns logika — nem helyettesíti a
forráskód elolvasását. 

## Belépési pont és adatfolyam

- `main.py:main()` létrehozza a `QApplication`-t, betölti a fordítást
  (`src/messages/hu_HU.qm`), és megnyitja az `ApplicationWindow`-t.
- `ApplicationWindow` a fő hub: minden `action*PushButton` metódusa elrejti
  magát és megnyit egy gyerek `QDialog`-ot (`LocalentryWindow`,
  `EntrypickupWindow`, `ChipControllWindow`, `PreentryWindow`,
  `SendresultWindow`, `SettingsWindow`, `ShowInTheBoxesWindow`,
  `ShowResultWindow`). A gyerek
  ablak `closeEvent`-je mindig visszahívja a szülő `.show()`-ját.
- **RFID olvasás adatfolyam:** controller → `Chafonrfid.get_tid()` →
  `chafonrfid.base.CommandRunner` + `ReaderCommand` a soros porton
  (`SerialTransport`) → nyers válasz frame → `uhfreader18.G2InventoryResponseFrame`
  parse → EPC hex string (vagy `None` + `error` string) vissza a controllerhez.
- **Remote adat adatfolyam:** controller → `src/models/*Model` (domain modell)
  → `RemoteApiModel.sendAjaxRequest(link, mode, params)` → HTTP JSON válasz,
  vagy `None` + `self.error`/`self.status_code` beállítás hibán.
- **Két különböző szerver**, ne keverd őket: `SettingsModel.get_server_ip()`
  a timing/timelaps szerver (`/api/entry/...`, `/api/distance/...` stb. JSON
  végpontok, nincs login), `SettingsModel.get_entry_site_url()` a nevezesV2
  regisztrációs oldal (`/api/entry/view-from-startnum` stb., login+CSRF kell).

## Modulok

### `src/controller/` — ablak-vezérlők (`QMainWindow`/`QDialog`)
Egy fájl = egy képernyő. Közös minta: `Ui_*` betöltése `setupUi`-val,
`SettingsModel` az ablak méretezéséhez/maximalizálásához, `closeEvent`
visszaadja a szülő ablakot.

- `WindowMixin` — a controllerek közötti `readRfid`/`resizeText` duplikációt
  kiváltó mixinek, a legtöbb ablak-controller ezt örökli
  - `RfidReaderMixin._readTid(self, comm_port, set_status)` — `Chafonrfid`
    létrehozása, `get_tid()`, hibaüzenet/törlés a megadott `set_status`
    callback-en (pl. `label.setText` vagy `statusbar.showMessage`) keresztül;
    **szinkron, blokkolja a GUI szálat** (lásd Buktatók 10.)
  - `RfidReaderMixin._readTidAsync(self, comm_port, on_result)` — mint fent,
    de `RfidReadWorker` (`QThread`) háttérszálon futtatja, `on_result(rfid,
    error)`-t a GUI szálon hívja meg a befejezéskor; jelenleg csak
    `PreentryWindow` használja (lásd Buktatók 10.)
  - `ResizeFontMixin._resizeFont(self, divisor=40, default_size=14)` — az
    ablak méretezéséhez a betűméretet számoló közös logika
  - `ResizeFontMixin._resizeCloseButtonFont(self)` — a Bezárás gomb
    betűmérete `_resizeFont(80, 10)`-zel (kisebb, fix méret)
  - `CloseOnEscapeMixin.reject(self)` — Esc-re `close()`-t hív: a
    `QDialog.reject()` closeEvent nélkül csak elrejtené az ablakot, így a
    closeEvent-ben visszahozott főablak rejtve maradna. Minden almenü-ablak a
    `QDialog` **előtt** örökli (különben a `QDialog.reject()` fut)
- `ApplicationWindow` — fő hub, megnyitja az almenüket
  - `readRfid(self)` — nem blokkoló: `_readTidAsync`-kal háttérszálon indítja
    az RFID olvasást és azonnal visszatér; az eredményt `__onRfidRead`
    dolgozza fel a GUI szálon (`__reading_rfid` flag, lásd Buktatók 10.) —
    TID vágólapra másolás, hiba a státuszsorba
  - `actionTimesync(self)` — `TimeClient` hívása, szerveridő lekérdezés/szinkron;
    a `SettingsModel`-t minden híváskor újraolvassa (a beállítások ablakban
    közben módosíthatták a szerver címét); a közös jelszót az um.conf
    `timesyncpassword` kulcsából adja át
  - `initMainWindowButtons(self)` — a `SettingsModel.MAIN_WINDOW_BUTTONS`
    gombjait az um.conf `<objectName>Enabled` kulcsai szerint tiltja
- `LocalentryWindow` — helyi új nevező felvitele
  - `get_entry_field(self) -> dict` — form mezők → API payload dict
  - `__check_dependies(self) -> bool` — kötelező mezők validálása, piros jelölés
  - `actionSavePushButton(self)` — validál, majd `EntryModel.create_new_entry()`
  - `birthdayChange(self)` — születési dátumból korcsoport auto-kiválasztás
  - `actionReadRfidPushButton(self)` — nem blokkoló: `_readTidAsync`-kal
    háttérszálon indítja az RFID olvasást és azonnal visszatér; az
    eredményt `__onRfidRead` dolgozza fel a GUI szálon (`__reading_rfid`
    flag, `closeEvent` megvárja a workert, lásd Buktatók 10.)
- `EntrypickupWindow` — chip kiadás/visszavétel rajtszám/RFID alapján
  - `actionEntryPickupPushButton` / `actionEntryPickdownPushButton` — RFID
    alapján ki-/bejelölés `EntrypickupModel`-en; a státuszsorba a
    ki-/bejelölés hibája kerül (`printUpdateErrorMessage`), ha nincs, akkor a
    nevező újraolvasásáé, sikernél üres
  - `actionReadRfidPushButton(self)` — nem blokkoló: `_readTidAsync`-kal
    háttérszálon indítja az RFID olvasást és azonnal visszatér; az
    eredményt `__onRfidRead` dolgozza fel a GUI szálon (`__reading_rfid`
    flag, `closeEvent` megvárja a workert, lásd Buktatók 10.)
  - `fillFields(self, entry: dict)` — nevező adatok kiírása, `pickedUp`
    állapot szerint zöld/piros háttér
  - `resizeText(self, event)` — címkék/gombok/szövegmezők közös betűmérete
    a `_fitGroupFont` szerint (csoportonként a legkisebb illeszkedő méret)
  - `_fitGroupFont(self, widgets, fit_width) -> QFont` /
    `_fitTextPointSize(self, widget, fit_width) -> int` — a csoport
    legnagyobb olyan pontméretet adja, amely a szöveget (vagy magasságot)
    `TEXT_FILL_RATIO` arányban kitölti
- `ChipControllWindow` — időzített (QTimer) chip-kontroll olvasás
  - `scanrfid(self)` — nem blokkoló: `_readTidAsync`-kal háttérszálon indítja
    az RFID olvasást és azonnal visszatér; az eredményt `__onRfidRead`
    dolgozza fel a GUI szálon (entry lookup, majd a timer ideiglenes
    megállítása `restore_timer`-ig, lásd Buktatók 8. és 10.); a szerver
    hibaüzenete (elérhetetlen szerver, ismeretlen chip) a státuszsorba kerül
- `PreentryWindow` — előnevezés / rajtszám↔RFID párosítás a nevezési oldalon
  - `readStartnum(self, startnum) -> bool` — nevező lekérése rajtszám alapján,
    `True` csak sikeres beolvasásnál; 302 státusz = nincs bejelentkezve. 404
    (nincs ilyen rajtszám): nem ugrik oda — a fejléc visszaáll a kint lévő
    nevező rajtszámára, a mezők maradnak, a státuszsorban „Not exists
    startnum: <szám>”. Más hibánál a nevező mezői kiürülnek (a fejlécben már
    az új rajtszám áll, a chip ne az előző nevezőhöz mentődjön)
  - `setEntryStatus(self, text)` — a nevezőre vonatkozó üzenet (pl. „Not
    payed”, mentési hiba); a háttérolvasás csak olvasási hibával írja felül,
    üres olvasás után ez látszik újra
  - `actionLoginForm(self)` / `try_auto_login(self)` — bejelentkezés nevezesV2-be
  - `actionNextButton` / `actionPrevButton` — rajtszám lépegetés (±1) + olvasás;
    nem létező rajtszámnál helyben marad (`readStartnum`), „Jump to” csak
    sikeres ugrásnál kerül a naplóba
  - `actionInsertSaveNextpushButton(self)` — RFID beszúrás + mentés + következő
    rajtszám egy gombnyomásra (insert → save → next láncolás)
  - `scanrfid(self)` — nem blokkoló: `_readTidAsync`-kal háttérszálon indítja
    az RFID olvasást és azonnal visszatér; az eredményt `__onRfidRead`
    dolgozza fel a GUI szálon, `ChipControllWindow`-hoz hasonló
    `restore_timer`-es debounce-szal (lásd Buktatók 8. és 10.)
- `SendresultWindow` — RFID leolvasás időbélyeggel eredményküldéshez
  - `setResultStatus(self, style, text)` — az utolsó leolvasás eredménye
    (fájlírási hiba, elérhetetlen szerver); a következő leolvasásig megmarad,
    az üres olvasások nem törlik
  - `scanrfid(self)` — nem blokkoló: `_readTidAsync`-kal háttérszálon indítja
    az RFID olvasást és azonnal visszatér; az eredményt `__onRfidRead`
    dolgozza fel a GUI szálon (`__reading_rfid` flag, `closeEvent` megvárja a
    workert, lásd Buktatók 10.)
  - minden olvasás mindkét módban *előbb* `saveToFile(rfid)` →
    `OfflineResultModel.append()` (a fájl napló/biztonsági másolat is, nem csak
    offline mód); írási hibánál piros státusz, a timer fut tovább
  - online módban utána `sendOnline(rfid, row)` →
    `EntrypickupModel.create_entry_timestamp_from_rfid(rfid, event_uuid)` a
    fájlba írt sor `event_uuid`-jával (fájlhibánál `None`, a régi működés), így
    a fájl későbbi feltöltése nem duplikál. `None` válasz (timeout, kapcsolat,
    5xx) → sárga státusz és a sikertelen beküldések száma; automatikus
    újraküldés nincs, a pótlás a fájl feltöltése a timelaps-on. Ismeretlen
    chipnél a timelaps rögzíti az olvasást, de 200-zal `{"message": "Not exists
    entry"}`-t ad: a mezők kiürülnek (ne maradjon kint az előző futó), a
    státuszsorba sárgán az üzenet kerül
  - offline módban nincs hálózati hívás: a mezőkben chip +
    időbélyeg (rajtszám/név üres), státuszsoron a napi fájl és az ablakban mentett
    sorok száma. Az ablak- és
    a csoportcím jelzi az offline módot és `TimeClient.last_synced_at`-et
    (vagy hogy az óra nincs szinkronizálva). A `rfidLabel`/`rfidLineEdit`
    online módban rejtett
- `ShowResultWindow` — "Eredmény kijelző": natív Qt nézet (böngészőmotor
  nélkül — a korábbi `QWebEngineView` Windows alatt leállította a programot),
  kioszk-képernyőként
  - a `ResultModel.fetch_result_board()` minden (soros) futamát egyetlen
    `resultTable`-be teszi (futamonként zöld, teljes szélességű fejlécsor),
    `VISIBLE_ROWS` sor fér ki egyszerre, a betű a sormagassághoz igazodik;
    a tábla fölötti `distanceLabel` a legfelső látható sor futamát mutatja
    (`__updateDistanceLabel`, a scrollbar `valueChanged`-re)
  - a `scrollTimer` `SCROLL_TICK_MS`-onként `SCROLL_STEP_PX`-szel görgeti
    (`scrollStep()`); a lista végén `END_PAUSE_MS`-ig áll, majd újra lekéri a
    listát és elölről kezdi
  - chip olvasásakor nincs oldalváltás (`showRunner(rfid)`): a lista tovább
    gördül, amíg a `ResultModel.fetch_scoreboard(rfid)` válasza megérkezik, majd
    `SEEK_STEP_PX`-es lépésekkel a futó sorához (futam neve + rajtszám) gördül
    (`SEEK_JUMP_SCREENS` képernyőnél messzebbről előbb odaugrik),
    középre hozza, kiemeli, és megáll (`isHolding()`); a `detailLabel` mutatja
    a futó adatait és helyezéseit (`scoreboard_detail_text`), a betűt a tábla
    szélességébe kicsinyítve (`__fitDetailFont`, `MIN_DETAIL_POINT_SIZE`-ig). Ha a futó nincs
    a listán (nem vette fel a rajtszámát) vagy a chip ismeretlen (a szerver
    üzenete), a lista helyben áll meg. A késve érkező, már nem mutatott chiphez
    tartozó válasz elveszik
  - a chip levétele után `RESUME_AFTER_REMOVAL_SECONDS` (3 mp) múlva
    (`resumeScrolling()`) gördül tovább; ha közben visszateszik, marad
  - ha a chip `get_show_result_max_display_time()` ms-nál tovább ott marad,
    továbbgördül, és az adott chipet ugyanannyi ideig nem mutatja újra
    (`__blocked_rfid`/`__blocked_until`); más chip közben megjeleníthető
  - a letöltés `ResultFetchWorker` (QThread) háttérszálon fut, a
    `closeEvent` megvárja; Esc-re a `CloseOnEscapeMixin` bezárja (nem csak
    elrejti) az ablakot, így az időzítők leállnak
  - `setFullScreen(self, enabled)` — a checkable "Teljes képernyő" gomb
    (`fullScreenPushButton`) be/ki kapcsolja a `WindowFullScreen` állapotot
    és teljes képernyőn elrejti a (egyforma méretű) gombokat; ilyenkor
    alkalmazásszintű `eventFilter` figyeli a dupla kattintást (a táblázat
    viewportja kapja az egéreseményt), ami kikapcsolja a gombot és visszalép
  - `scanrfid(self)` — nem blokkoló: `_readTidAsync`-kal háttérszálon indítja
    az RFID olvasást; az eredményt `__onRfidRead` dolgozza fel a GUI szálon,
    majd `handleRfid(rfid)` dönt
- `SettingsWindow` — `um.conf` szerkesztő UI
  - `collectSettings(self)` / `initValues(self)` — UI ↔ `SettingsModel` szinkron
  - `actionSavePushButton(self)` — csak akkor ment, ha a három ms-os mező
    egész szám (`validateMillisecondFields`), mert a pult ablakok `int()`-tel
    olvassák; hibás mezőt pirosra színez és a státuszsorba ír
  - `actionOfflineResultFileBrowsePushButton(self)` — „Tallózás”:
    `QFileDialog.getSaveFileName` (`DontConfirmOverwrite`, mert a fájlhoz
    hozzáfűzünk) az offline eredményfájl kiválasztásához
- `ShowInTheBoxesWindow` — "dobozban" lévő rajtszámok listája/számlálója
  - `actionStartnumLineEditReturnPressed(self)` — kézi rajtszám → `EntryModel.setinthebox`
  - `scanrfid(self)` — nem blokkoló: `_readTidAsync`-kal háttérszálon indítja
    az RFID olvasást és azonnal visszatér; az eredményt `__onRfidRead`
    dolgozza fel a GUI szálon (`__reading_rfid` flag, `closeEvent` megvárja a
    workert, lásd Buktatók 10.), RFID alapú dobozba-jelölés,
    `IntheboxModel.list()` frissít; a lista lekérésének hibája
    (`IntheboxModel.error`) a státuszsorban marad az üres olvasások alatt is

### `src/models/` — üzleti logika, Qt UI-mentes (kivéve `IntheboxModel`)
- `SettingsModel` — `um.conf` wrapper `ConfigParser(interpolation=None)`-nel
  (Windowson `%LOCALAPPDATA%\um3\um.conf`, a munkakönyvtárban — telepítve Program
  Files — talált régit első induláskor oda mozgatja, jog híján másolja; máshol a munkakönyvtárban)
  (a jelszóban/URL-ben lehet `%`); `get_*`/`set_*`
  getter/setter párok, a setterek `self`-et adnak vissza (fluent), `save_config()`
  írja lemezre 0600 joggal (a nevezési oldal jelszava is benne lehet; a meglévő
  fájl jogát a csonkolás előtt szűkíti, ha ez nem megy, attól még ment)
  - `get/set_result_send_mode()` — eredménybeküldés módja:
    `RESULT_SEND_MODE_ONLINE` (alap) / `RESULT_SEND_MODE_OFFLINE`
  - `get/set_offline_result_file()` — mindkét módban ide íródnak a
    leolvasások, napi fájlra bontva (alap: `DEFAULT_OFFLINE_RESULT_FILE`, az
    `um.conf` mellett; ld. `OfflineResultModel.daily_file_name()`)
  - `get/set_time_sync_password()` — az időszinkron közös jelszava (alap: üres,
    ekkor a pult nem szinkronizál); csak az um.conf-ban állítható, a
    beállítások ablakban nincs mezője
  - `is_main_window_button_enabled(button)` — `MAIN_WINDOW_BUTTONS` (a főablak
    gombjainak objectName-jei) mind `<objectName>Enabled = True` alapértékkel
    kerül a DEFAULT-ba (így a mentett um.conf-ban is látszik); `getboolean`-nel
    olvassa (False/no/0), elgépelt értéknél tiltott
- `RemoteApiModel` — HTTP kliens mindkét szerverhez
  - `sendAjaxRequest(self, link, mode='get', params=None)` — az egyetlen tényleges
    hívó; minden más `get_*_link()`/`get_*_url()` metódus csak URL-t épít
  - `login(self, login: dict) -> bool` — CSRF token scrape (BeautifulSoup) +
    session cookie a nevezesV2 oldalhoz; kérésenként `LOGIN_TIMEOUT_SECONDS`
    timeout, hálózati hibánál (`IOError`) és CSRF token nélküli oldalnál
    (`NO_CSRF_TOKEN_ERROR`) `False`-t ad kivétel helyett
  - a link-építők a query stringet `urlencode`-dal állítják össze: a beírt
    rajtszámban lévő `&`/`#` ne nyisson új paramétert (a Yii az utolsó azonos
    nevűt veszi)
- `EntryModel` (fájl: `EnrtyModel.py`, elgépelt) — `create_new_entry`,
  `read_entry_from_startnum`, `update_rfid_from_startnum`, `loginSite`,
  `setinthebox`, `get_error_messages()` — mind `RemoteApiModel`-re épül
- `EntrypickupModel` — `get_entry_from_rfid`, `updateEntryPickedUp/Down`,
  `create_entry_timestamp_from_rfid`; `checkFormat(entrydatas) -> bool`
  (statikus) ellenőrzi, hogy a válasz tartalmazza-e a várt kulcsokat
- `ResultModel` — a timelaps meglévő végpontjaiból (a timelaps-ban nincs
  külön um3 végpont): `fetch_result_board()` = futamlista
  (`/api/distance/index`), a verseny neve (`/api/otherdata/view?id=1`,
  hiánya nem hiba) és futamonként `POST /entry/get-distance-data`
  (`distance_id`; a timelaps `EntryController`-ében a CSRF ki van kapcsolva,
  token nem kell) → `{eventName, distances: [{id, name, rows}]}`;
  `fetch_scoreboard(rfid)` = `/api/entry/view-by-rfid` (kétszer JSON-kódolt)
  + a futó futamának sorai → `runner_scoreboard(entry, rows)`: a timelaps
  `entry/scoreboard` számítása (abszolút hely = sorrend, nemek szerinti =
  `category0_id`, korcsoportos = `category0_id` + `category1_id`, idő =
  `circletimesum`, körszámlálós távnál `laplen · circlenum + fragment`
  méter); a futót a rajtszáma azonosítja (a sorokban csak az első chip van),
  rajt előtti, hiányzó vagy feladott futónak nincs helyezése. Mindkettő
  `(adat, hiba)` párt ad (hálózati hiba, nem 200 → a Yii hibaüzenete vagy a
  `reason`); `RESULT_TIMEOUT_SECONDS` = 5, blokkol, ezért csak háttérszálon.
  Modulszintű megjelenítő függvények: `result_row_cells(row, position)` (a
  timelaps `views/entry/result.php` szerint: rajt előtt üres hely,
  „Még nem rajtolt el”, feladónál „ - feladta”, csapatnál csak a
  csapatnév), `format_time`, `scoreboard_name`, `scoreboard_result_text`,
  `scoreboard_detail_text` (a beolvasott futó két sora)
- `IntheboxModel(QAbstractTableModel)` — dobozban lévő rajtszámok
  táblázat-modellje (`startnumTableView`-hoz); `list()` tölti újra a szerverről,
  10 oszloponként tördel
- `AgegroupModel` / `DistanceModel` / `GenderModel` — combo-boxokat feltöltő
  referenciaadat modellek; mindhárom szerver-hívással inicializálódik a
  konstruktorban (lásd Buktatók)
- `OfflineResultModel(file_name)` — Qt-mentes; `append(rfid, timestamp) -> dict`
  `uuid4` `event_uuid`-dal egy CSV sort fűz a leolvasás napjának fájljához
  (`daily_file_name(timestamp)`: `<név>-YYYY-MM-DD<kiterjesztés>`, kiterjesztés
  nélkül `.csv`, hogy egy régi verseny sorai ne kerüljenek új verseny DB-jébe) (`FIELDNAMES`:
  `event_uuid,rfid,timestamp`, `TIMESTAMP_FORMAT` helyi idő mikroszekundummal),
  fejléc csak új/üres fájlnál, soronként `flush` + `os.fsync`; a fájlt a
  timelaps „Offline eredmény feltöltése” dolgozza fel (`ON CONFLICT (event_uuid)
  DO NOTHING`, így újrafeltölthető)
- `MyJson.loads(data)` — biztonságos JSON parse, hibán `None`-t ad vissza
  kivétel helyett

### `src/chafonrfid/` — Chafon UHF RFID olvasó driver
- `Chafonrfid.get_tid(self) -> str | None` — magas szintű facade, egyetlen
  TID-et ad vissza (hex, upper); `None` + `self.error`, ha nincs vagy több chip
- `base.ReaderCommand.serialize(self) -> bytearray` — parancsframe checksummal
- `base.CommandRunner.run(self, command)` — parancs küldés + válasz frame olvasás
- `base.ReaderResponseFrame` — nyers byte-okból parse + checksum ellenőrzés
  (`ValueError`-t dob hibás checksumnál)
- `uhfreader18.G2InventoryResponseFrame` — a ténylegesen használt (lásd
  `Chafonrfid.py` importja) válasz-parser
- `uhfreader288m.G2InventoryResponseFrame` — másik reader-modell parsere,
  jelenleg sehol nincs bekötve
- `transport.MockTransport` — teszteléshez, valós soros port nélkül
- `transport_serial.SerialTransport` — a tényleges soros port I/O

### `src/Timesync/` — NTP-szerű óraszinkron kliens/szerver
Saját beágyazott git repóval rendelkezik, lásd Buktatók.
- `TimeClient.run(self)` — csatlakozik a szerverhez, kiszámítja a hálózati
  késleltetést, majd `set_time()`-mal beállítja a helyi órát; sikernél a
  `TimeClient.last_synced_at` osztályattribútumba írja az idejét (csak a
  folyamat élettartamáig, a `SendresultWindow` offline módban mutatja).
  A GUI szálon fut, ezért `CONNECTION_TIMEOUT_SECONDS` timeouttal; minden
  hálózati hiba (elgépelt cím, nem elérhető hálózat, timeout) és a válasz
  nélküli bontás, valamint a nem véges időválasz (`inf`/`nan`) `self.error`-ba
  kerül, nem dob kivételt (egy slotból kiszálló
  kivétel a PyQt6-ban az egész alkalmazást leállítja)
- Hitelesítés: a kliens `"<időbélyeg> <nonce>"`-t küld (`secrets.token_hex`), a
  szerver `"<szerver idő> <a kérés> <HMAC-SHA256(jelszó, előző mezők)>"`-t ad
  vissza. A kliens csak helyes aláírású és a saját kérését visszaadó válaszból
  állítja az órát (`AUTHENTICATION_ERROR`), jelszó nélkül nem is csatlakozik
  (`NO_PASSWORD_ERROR`). A régi, aláírás nélküli szerverrel ezért nem működik.
  `MAX_ROUND_TRIP_SECONDS`-nál lassabb választ is elutasít (`SLOW_ANSWER_ERROR`):
  a visszatartott hiteles válasz az RTT felével állítaná el az órát.
- `TimeServer(host, port, password)` — jelszó nélkül `ValueError`; a `main.py`
  a `TIMESYNC_PASSWORD` környezeti változóból olvassa
- `TimeServer.run(self)` — a kérés bájtjai elé írja a saját idejét, és aláírja;
  egyszerre egy klienst szolgál ki, ezért kapcsolatonként `CLIENT_TIMEOUT_SECONDS`
  timeout, a kapcsolati hiba (`OSError`) csak az adott kapcsolatot zárja le

## Konvenciók, buktatók

1. **Két különböző szerver** — ne keverd `get_server_ip()` (timing szerver,
   nincs login) és `get_entry_site_url()` (nevezesV2, login+CSRF kell) hívásait.
2. `RemoteApiModel.sendAjaxRequest` a 200/201-en kívül mindent hibaként kezel,
   és `None`-t ad vissza kivétel helyett — hívás után mindig ellenőrizd
   `self.error`-t / `status_code`-ot. A hibatörzs JSON-jét csak akkor olvassa
   `message` kulcsként, ha az valóban dict (pl. bejelentkezés nélküli hívásnál
   a szerver `"null"` törzset is adhat). Üres törzs (a Yii void actionjei 200-zal,
   a bejelentkezésre irányító 302) nem hiba: `None`, `error == ''`, a
   `status_code` megmarad. Nem JSON (HTML) hibatörzsnél (pl. a webszerver
   404-es oldala) szintén `error == ''`, a `status_code` megmarad. Hálózati hibánál (`IOError`) a `status_code` 0
   lesz, nem marad meg az előző kérésé — különben pl. az előnevezés egy
   korábbi 200 alapján „Saved”-et írna ki elérhetetlen szervernél. A Yii validációs hibája (422, pl. foglalt rajtszám)
   `[{"field", "message"}]` lista: az üzenetek soronként összefűzve kerülnek
   `error`-ba.
3. `uhfreader18.py` és `uhfreader288m.py` egyaránt `G2InventoryResponseFrame`-et
   definiál, eltérő byte-elrendezéssel; `Chafonrfid.py` jelenleg csak a
   18-as verziót importálja és használja.
4. A generált `Ui_*` fájlokat (`src/views/*/*.py`) soha ne kézzel szerkeszd —
   mindig `pyuic6`-ból generáld újra. A repó
   PyQt6-ra migrált (korábban PyQt5), a `Qt.*`-szerű enumok mind scope-olt
   formában (`Qt.ItemDataRole.DisplayRole` stb.) használandók.
5. `src/Timesync/` saját beágyazott `.git`/`.idea`-t tartalmaz, nem valódi git
   submodule (nincs `.gitmodules`) — a szülő repóban egy blokként jelenik meg
   "modified content"-ként `git status`-ban.
6. `TimeClient.set_time()` `sys.platform` szerint ágazik: Linuxon `sudo date`-et
   hív (jelszó nélküli sudo szükséges hozzá), Windowson egy UAC-jóváhagyást
   kérő emelt jogú PowerShellt indít (`Start-Process -Verb RunAs`) a
   `Set-Date`-hez — nem kell hozzá, hogy az egész alkalmazás eleve
   rendszergazdaként fusson, mindkét irányú parancs `-EncodedCommand`
   base64-kódolással megy át `os.system()`-en az idézőjel-beágyazás elkerülésére.
7. `AgegroupModel`/`DistanceModel`/`GenderModel` a konstruktorban azonnal
   szinkron hálózati hívást indít — ha a szerver nem elérhető, `self.error`-ba
   kerül az üzenet és az `__init__` egyébként nem dob kivételt.
8. `ChipControllWindow.fillFields` (és ugyanígy `PreentryWindow.scanrfid`)
   a timert leállítja olvasás után és csak
   `get_chipcontroll_wait_after_read()` ms múlva indítja újra
   (`restore_timer`) — ez szándékos "debounce", ne távolítsd el gondolkodás
   nélkül. A `restore_timer` bezárt ablakban (`__closing`) nem indít újra:
   a szünet a bezárás után is lejárhat, és a rejtve megmaradó ablak
   különben a végtelenségig olvasná a soros portot egy másik pult mellett.
9. `PreentryWindow` ezen felül megjegyzi `__last_consumed_rfid`-ként az
   utoljára `actioninsertpushButton`-nal felhasznált RFID-et, és
   `scanrfid`-ben kihagyja — időzítéstől függetlenül elkerülve, hogy egy még
   a leolvasó közelében lévő, már elmentett chip véletlenül újra bekerüljön
   a fejléc mezőbe és duplán mentődjön el egy másik rajtszámra.
10. `SerialTransport` (`transport_serial.py`) `timeout=5` másodperccel nyitja
    a soros portot, és `Chafonrfid.get_tid()` több `read_frame()`-et is
    hívhat egy olvasáson belül (`MORE_FRAMES` válasz) — egy szinkron hívás
    így simán elhúzódhat 5-15+ másodpercig. Ha ez a GUI szálon fut (mint a
    `RfidReaderMixin._readTid`-et használó összes többi ablaknál jelenleg
    is), az egész alkalmazás lefagy erre az időre, és a fagyás alatt
    beérkező kattintások Qt-sorba kerülve a feloldódáskor egyszerre, duplán
    sülnek el (pl. egy gomb kétszer regisztrálja a lépést). `PreentryWindow`
    ezért `RfidReaderMixin._readTidAsync` + `RfidReadWorker` (`QThread`)
    párost használ: `scanrfid()` csak elindítja a háttérszálas olvasást és
    azonnal visszatér, az eredményt `__onRfidRead` dolgozza fel a GUI
    szálon; `__reading_rfid` flag védi az egymást átfedő olvasásokat, a
    `closeEvent` pedig megvárja a még futó worker-t bezáráskor. Minden
    `RfidReaderMixin`-t használó ablak (`ApplicationWindow` is) átállt erre
    a mintára, lásd `docs/TASKS.md`.
    **Fontos csapda**: `ApplicationWindow.closeEvent` a beépített `exit()`-et
    hívja, ami a Qt-t megkerülve azonnal leállítja az interpretert —
    `PreentryWindow.closeEvent` ilyenkor NEM feltétlenül fut le, tehát az ott
    lévő "várd meg a worker-t" logika nem elég. Emiatt a `WindowMixin` egy
    modulszintű `_active_workers` listát és egy `atexit`-tel regisztrált
    cleanup-ot is tartalmaz, ami a leállás módjától függetlenül megvárja a
    még futó worker(eke)t, mielőtt az interpreter ténylegesen leállna —
    enélkül "QThread: Destroyed while thread is still running" végzetes
    hibával (SIGABRT) állhat le az egész alkalmazás.
11. A mappákban lévő `.pyc` fájlok build/cache artifactok, nem forrás — ne
   ezekből dolgozz, és ne bízz bennük naprakészként.
12. Tesztek a hálózati/soros réteget mockolják (`pytest-mock`,
    `transport.MockTransport`) — új modell/controller teszt írásakor kövesd
    ezt a mintát, ne hívj élő szervert vagy hardvert. Kivétel a
    `tests/acceptance/`: ott a felhasználói folyamatok a főablakból indulva
    futnak, valódi `SettingsModel`/`RemoteApiModel`-lel egy helyi
    `FakeRaceServer` HTTP szerver (timelaps + nevezesV2 végpontok, a Yii
    válaszformátumát követve) és a `SerialTransport` helyére tett
    `FakeRfidReader` (valódi G2 inventory frame-ek) ellen; az `um.conf` a
    teszt ideiglenes munkakönyvtárában jön létre. Az óraszinkronhoz
    `FakeTimeServer` fut, a rendszeridőt állító `os.system` hívást a teszt
    elkapja (soha nem fut le). `race_server.down = True` a szerver
    leállását/hálózati szakadást szimulálja (válasz nélkül bont), a
    `FakeRfidReader.open_count` és a `wait_for_scans` fixture az olvasási
    kísérleteket számolja (pl. „az üzenet megmarad N olvasás után is”). Modális ablakra (`QMessageBox`, `QFileDialog`)
    az `on_modal` fixture válaszol, ékezetes szöveget a `type_text` gépel
    (a `QTest.keyClicks` csak ASCII-t tud). Futtatás headless:
    `QT_QPA_PLATFORM=offscreen venv/bin/python -m pytest tests/acceptance`.

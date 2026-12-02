import threading

import serial.serialutil

from src.chafonrfid.checksum import checksum
from src.chafonrfid.command import G2_TAG_INVENTORY
from src.chafonrfid.response import G2_TAG_INVENTORY_STATUS_COMPLETE
from src.chafonrfid.transport import MockTransport

READER_ADDRESS = 0x00
CRC_BYTE_COUNT = 2


def inventory_frame(epcs):
    tag_data = bytearray()
    if epcs:
        tag_data.append(len(epcs))
        for epc in epcs:
            raw_epc = bytes.fromhex(epc)
            tag_data.append(len(raw_epc))
            tag_data += raw_epc
    body = bytearray([READER_ADDRESS, G2_TAG_INVENTORY, G2_TAG_INVENTORY_STATUS_COMPLETE]) + tag_data
    frame = bytearray([len(body) + CRC_BYTE_COUNT]) + body
    crc = checksum(frame)
    return frame + bytearray([crc & 0xFF, crc >> 8])


class FakeRfidReader:
    """A Chafon UHF olvasó a soros port helyén: a `SerialTransport` konstruktort
    cseréli le, és a rátett chipekre valódi G2 inventory válasz-frame-et ad,
    így az RFID driver teljes parse útja lefut."""

    def __init__(self):
        self.__lock = threading.Lock()
        self.__epcs = []
        self.__connected = True
        self.open_count = 0

    def place(self, *epcs):
        with self.__lock:
            self.__epcs = list(epcs)

    def clear(self):
        self.place()

    def unplug(self):
        with self.__lock:
            self.__connected = False

    def open(self, device, *args, **kwargs):
        with self.__lock:
            self.open_count += 1
            if not self.__connected:
                raise serial.serialutil.SerialException("could not open port %s" % device)
            return MockTransport(inventory_frame(self.__epcs))

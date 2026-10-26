import csv
import os
import uuid


class OfflineResultModel(object):
    FIELDNAMES = ['event_uuid', 'rfid', 'timestamp']
    TIMESTAMP_FORMAT = '%Y-%m-%d %H:%M:%S.%f'
    DAILY_FILE_DATE_FORMAT = '%Y-%m-%d'
    DEFAULT_EXTENSION = '.csv'
    FILE_ENCODING = 'utf-8'

    def __init__(self, file_name):
        self.file_name = file_name

    def daily_file_name(self, timestamp) -> str:
        # napi fájl, hogy egy régi verseny sorai ne kerüljenek egy új verseny DB-jébe
        root, extension = os.path.splitext(self.file_name)
        return "{root}-{date}{extension}".format(root=root,
                                                 date=timestamp.strftime(self.DAILY_FILE_DATE_FORMAT),
                                                 extension=extension or self.DEFAULT_EXTENSION)

    def append(self, rfid, timestamp) -> dict:
        row = {
            'event_uuid': str(uuid.uuid4()),
            'rfid': rfid,
            'timestamp': timestamp.strftime(self.TIMESTAMP_FORMAT),
        }
        with open(self.daily_file_name(timestamp), 'a', newline='', encoding=self.FILE_ENCODING) as file:
            writer = csv.DictWriter(file, fieldnames=self.FIELDNAMES)
            if file.tell() == 0:
                writer.writeheader()
            writer.writerow(row)
            # áramszünetnél se vesszen el a már kiírt leolvasás
            file.flush()
            os.fsync(file.fileno())
        return row

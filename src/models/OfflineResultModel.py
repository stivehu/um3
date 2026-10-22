import csv
import os
import uuid


class OfflineResultModel(object):
    FIELDNAMES = ['event_uuid', 'rfid', 'timestamp']
    TIMESTAMP_FORMAT = '%Y-%m-%d %H:%M:%S.%f'
    FILE_ENCODING = 'utf-8'

    def __init__(self, file_name):
        self.file_name = file_name

    def append(self, rfid, timestamp) -> dict:
        row = {
            'event_uuid': str(uuid.uuid4()),
            'rfid': rfid,
            'timestamp': timestamp.strftime(self.TIMESTAMP_FORMAT),
        }
        with open(self.file_name, 'a', newline='', encoding=self.FILE_ENCODING) as file:
            writer = csv.DictWriter(file, fieldnames=self.FIELDNAMES)
            if file.tell() == 0:
                writer.writeheader()
            writer.writerow(row)
            # áramszünetnél se vesszen el a már kiírt leolvasás
            file.flush()
            os.fsync(file.fileno())
        return row

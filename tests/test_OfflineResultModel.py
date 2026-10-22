import csv
import datetime
import uuid

from src.models.OfflineResultModel import OfflineResultModel

READ_TIME = datetime.datetime(2026, 10, 22, 10, 15, 3, 123456)


def read_lines(path):
    with open(path, newline='', encoding='utf-8') as file:
        return list(csv.reader(file))


def test_append_writes_header_once(tmp_path):
    path = tmp_path / 'offline-results.csv'
    model = OfflineResultModel(str(path))

    model.append('E2000017A', READ_TIME)
    model.append('E2000017B', READ_TIME)

    lines = read_lines(path)
    assert lines[0] == ['event_uuid', 'rfid', 'timestamp']
    assert len(lines) == 3
    assert lines.count(['event_uuid', 'rfid', 'timestamp']) == 1


def test_append_writes_header_into_existing_empty_file(tmp_path):
    path = tmp_path / 'offline-results.csv'
    path.write_text('')

    OfflineResultModel(str(path)).append('E2000017A', READ_TIME)

    assert read_lines(path)[0] == ['event_uuid', 'rfid', 'timestamp']


def test_append_keeps_existing_rows(tmp_path):
    path = tmp_path / 'offline-results.csv'
    first = OfflineResultModel(str(path)).append('E2000017A', READ_TIME)

    second = OfflineResultModel(str(path)).append('E2000017B', READ_TIME)

    lines = read_lines(path)
    assert lines[1] == [first['event_uuid'], 'E2000017A', '2026-10-22 10:15:03.123456']
    assert lines[2] == [second['event_uuid'], 'E2000017B', '2026-10-22 10:15:03.123456']


def test_append_generates_unique_uuid_per_row(tmp_path):
    model = OfflineResultModel(str(tmp_path / 'offline-results.csv'))

    rows = [model.append('E2000017A', READ_TIME) for _ in range(3)]

    uuids = [row['event_uuid'] for row in rows]
    assert len(set(uuids)) == 3
    for value in uuids:
        assert str(uuid.UUID(value)) == value


def test_append_returns_written_row_in_expected_format(tmp_path):
    path = tmp_path / 'offline-results.csv'

    row = OfflineResultModel(str(path)).append('E2000017A', READ_TIME)

    assert row['rfid'] == 'E2000017A'
    assert row['timestamp'] == '2026-10-22 10:15:03.123456'
    assert read_lines(path)[1] == [row['event_uuid'], row['rfid'], row['timestamp']]


def test_append_syncs_to_disk(tmp_path, mocker):
    fsync_mock = mocker.patch('src.models.OfflineResultModel.os.fsync')

    OfflineResultModel(str(tmp_path / 'offline-results.csv')).append('E2000017A', READ_TIME)

    fsync_mock.assert_called_once()

"""Read-only verification of local receipt payloads; prints no payload or identity.

Usage: python scripts/verify_observation_archive.py /path/to/solar.db
Optionally --baseline /path/to/backup.sqlite to verify every existing immutable
receipt/row and uncompressed payload remains unchanged after representation changes.
No credentials, collector, mutation or network is used.
"""
import argparse
import json
import sqlite3
from pathlib import Path

from solar_fleet.observation_history import unpack_payload


def connect(path):
    db = sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True)
    db.execute('PRAGMA query_only=ON')
    db.execute('BEGIN')
    return db


def verify(path, baseline=None):
    db = connect(path)
    try:
        if db.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise RuntimeError('archive_database_integrity_failed')
        if db.execute('PRAGMA foreign_key_check').fetchone():
            raise RuntimeError('archive_foreign_key_failed')
        count, compressed, raw_bytes, stored_bytes = 0, 0, 0, 0
        for body, digest in db.execute('SELECT body,hash FROM observation_payloads'):
            original = unpack_payload(body, digest)
            count += 1
            compressed += isinstance(body, bytes)
            raw_bytes += len(original.encode())
            stored_bytes += len(body) if isinstance(body, bytes) else len(body.encode())
        old_counts = {}
        if baseline:
            old = connect(baseline)
            try:
                for table in ('observation_receipts', 'observation_rows'):
                    total = 0
                    for row in old.execute('SELECT * FROM ' + table):
                        match = db.execute('SELECT * FROM ' + table + ' WHERE id=?', (row[0],)).fetchone()
                        if match != row:
                            raise RuntimeError('archive_immutable_record_changed')
                        total += 1
                    old_counts[table] = total
                for site, digest, body in old.execute('SELECT site_id,hash,body FROM observation_payloads'):
                    match = db.execute('SELECT body FROM observation_payloads WHERE site_id=? AND hash=?', (site, digest)).fetchone()
                    if not match or unpack_payload(body, digest) != unpack_payload(match[0], digest):
                        raise RuntimeError('archive_original_payload_changed')
            finally:
                old.close()
        return {'state': 'PASS', 'payloads_verified': count, 'compressed_payloads': compressed,
                'original_bytes': raw_bytes, 'stored_bytes': stored_bytes,
                'baseline_immutable_records_verified': old_counts}
    finally:
        db.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('database')
    parser.add_argument('--baseline')
    args = parser.parse_args()
    print(json.dumps(verify(args.database, args.baseline), sort_keys=True))

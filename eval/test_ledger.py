"""Each check the ledger makes, on its own: change one thing and only that check can catch it."""
import errno
import hashlib
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ledger  # noqa: E402

SCHEMA = {'note': {'n': ledger.COUNT}}


class LedgerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = os.path.join(os.path.realpath(tmp.name), 'lab', 'evidence.jsonl')
        self.log = self.open()
        for n in range(3):
            self.log.append({'event': 'note', 'n': n})

    def open(self, **kw):
        return ledger.ChainLog(self.path, schema=SCHEMA, **kw)

    def rows(self):
        return [ledger.json.loads(line) for line in Path(self.path).read_bytes().splitlines()]

    def write(self, rows, head=None):
        """Write rows with correct hashes, and a head that matches unless one is given."""
        out = b''
        for row in rows:
            row.pop('hash', None)
            row['hash'] = hashlib.sha256(ledger.wire(row)).hexdigest()
            out += ledger.wire(row) + b'\n'
        Path(self.path).write_bytes(out)
        Path(self.log.head_path).write_bytes(ledger.wire(head or {'n': len(rows), 'hash': rows[-1]['hash']}))

    def state(self, **kw):
        return self.open().inspect(**kw)['state']

    def test_untouched_chain_verifies(self):
        self.assertEqual(self.state(), 'verified_local')

    def test_wrong_link_with_everything_else_right(self):
        rows = self.rows()
        rows[2]['prev'] = 'a' * 64
        self.write(rows)
        self.assertEqual(self.state(), 'invalid')

    def test_wrong_number_with_everything_else_right(self):
        rows = self.rows()
        rows[2]['seq'] = 9
        self.write(rows)
        self.assertEqual(self.state(), 'invalid')

    def test_cut_tail_disagrees_with_the_head(self):
        lines = Path(self.path).read_bytes().splitlines(keepends=True)
        Path(self.path).write_bytes(b''.join(lines[:2]))
        self.assertEqual(self.state(), 'invalid')

    def test_cut_tail_with_a_matching_head_needs_an_outside_tip(self):
        # Known limit: someone who can rewrite both files passes the local check.
        tip = bytes.fromhex(self.rows()[2]['hash'])
        self.write(self.rows()[:2])
        self.assertEqual(self.state(), 'verified_local')
        self.assertEqual(self.state(witness=tip), 'invalid')

    def test_damaged_chain_takes_no_more_rows(self):
        lines = Path(self.path).read_bytes().splitlines(keepends=True)
        Path(self.path).write_bytes(b''.join(lines[:2]))
        before = Path(self.path).read_bytes()
        with self.assertRaises(ValueError):
            self.open().append({'event': 'note', 'n': 4})
        self.assertEqual(Path(self.path).read_bytes(), before)

    def test_quota_stops_recording_and_leaves_the_chain_whole(self):
        size = os.path.getsize(self.path)
        self.assertIsNone(self.open(max_bytes=size + 10).append({'event': 'note', 'n': 4}))
        self.assertEqual(os.path.getsize(self.path), size)
        self.assertEqual(self.state(), 'verified_local')

    def test_full_disk_mid_row_is_never_reported_as_verified(self):
        real = ledger.synced_write

        def half(f, data):
            real(f, data[:20])
            raise OSError(errno.ENOSPC, 'No space left on device')

        with mock.patch.object(ledger, 'synced_write', half), self.assertRaises(OSError):
            self.log.append({'event': 'note', 'n': 4})
        self.assertEqual(self.state(), 'incomplete')
        with self.assertRaises(ValueError):
            self.open().append({'event': 'note', 'n': 5})


if __name__ == '__main__':
    unittest.main()

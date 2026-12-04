"""Private POSIX JSONL ledger. Advisory locks coordinate cooperating local readers/writers."""
from contextlib import contextmanager
import fcntl
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import stat
import tempfile
import time

ZERO = '0' * 64
OK = {'verified_local', 'verified_witnessed_prefix', 'verified_tail'}
EXIT = dict.fromkeys(OK, 0) | {'no_anchor': 2, 'incomplete': 3, 'invalid': 4, 'io_failure': 5}


def private_dir(path):
    Path(path).mkdir(mode=0o700, parents=True, exist_ok=True)
    info = os.lstat(path)
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise PermissionError('lab must be an owner-only directory (0700)')


def private_open(path, flags=os.O_RDONLY):
    fd = os.open(path, flags | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or info.st_mode & 0o077 or info.st_nlink != 1):
            raise PermissionError('expected a private owner-only regular file (0600)')
        return os.fdopen(fd, 'rb' if flags == os.O_RDONLY else 'wb')
    except BaseException:
        os.close(fd)
        raise


def create_key(path):
    private_dir(Path(path).parent)
    key = secrets.token_bytes(32)
    exclusive_write(path, key)
    return key


def read_key(path):
    with private_open(path) as f:
        key = f.read(33)
    if len(key) != 32:
        raise ValueError('key must be exactly 32 bytes')
    return key


def synced_write(f, data):
    f.write(data)
    f.flush()
    os.fsync(f.fileno())


def exclusive_write(path, data):
    with private_open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL) as f:
        synced_write(f, data)


def atomic_write(path, data):
    fd, tmp = tempfile.mkstemp(dir=Path(path).parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            synced_write(f, data)
        os.replace(tmp, path)
        # Sync the directory entry; this is still not a transaction across log and head.
        dirfd = os.open(Path(path).parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(dirfd)
        finally:
            os.close(dirfd)
    finally:
        Path(tmp).unlink(missing_ok=True)


def wire(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False).encode()


def is_hash(value):
    return isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value) is not None


def _checkpoint_mac(meta, key):
    return hmac.digest(key, b'wet-paint checkpoint v1\0' + wire(meta), 'sha256').hex()


class ChainLog:
    def __init__(self, path, max_bytes=None):
        self.path = os.fspath(path)
        self.head_path = self.path + '.head'
        self.lock_path = self.path + '.lock'
        self.max_bytes = max_bytes
        self._position = None

    @contextmanager
    def _locked(self, exclusive):
        private_dir(Path(self.path).parent)
        with private_open(self.lock_path, os.O_WRONLY | os.O_CREAT) as lock:
            fcntl.flock(lock, fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH)
            yield

    def _head(self):
        try:
            with private_open(self.head_path) as f:
                head = json.loads(f.read(4096))
        except FileNotFoundError:
            return None
        if (not isinstance(head, dict) or type(head.get('n')) is not int or head['n'] < 0
                or not is_hash(head.get('hash'))):
            raise ValueError('bad head')
        return head

    def _scan(self, witness=None, resume=None, collect=False):
        prev, n, offset, scanned = ZERO, 0, 0, 0
        witnessed = None
        rows = []
        digest = hashlib.sha256()
        def result(state):
            return {'state': state, 'rows': n, 'rows_scanned': scanned, 'tip': prev,
                    'offset': offset, 'witnessed_rows': witnessed,
                    'sha256': digest.hexdigest() if collect else None}, rows
        try:
            if witness is not None and (not isinstance(witness, bytes) or len(witness) != 32):
                return result('invalid')
            head = self._head()
            try:
                stream = private_open(self.path)
            except FileNotFoundError:
                return result('incomplete')
            with stream as f:
                if resume is not None:
                    cp, key = resume
                    meta = {k: cp[k] for k in ('n', 'tip', 'offset')}
                    if (set(cp) != {'n', 'tip', 'offset', 'mac'} or len(key) != 32
                            or not is_hash(cp['mac']) or not is_hash(meta['tip'])
                            or any(type(meta[k]) is not int or meta[k] < 1 for k in ('n', 'offset'))
                            or not hmac.compare_digest(cp['mac'], _checkpoint_mac(meta, key))):
                        return result('invalid')
                    if f.seek(0, os.SEEK_END) < meta['offset']:
                        return result('incomplete')
                    n, prev, offset = meta['n'], meta['tip'], meta['offset']
                    # Check the saved boundary row as well as the tail; earlier prefix bytes are not re-read.
                    f.seek(max(0, offset - 16385))
                    last = f.read(offset - f.tell()).splitlines()[-1]
                    row = json.loads(last)
                    if row.pop('hash') != prev or hashlib.sha256(wire(row)).hexdigest() != prev:
                        return result('invalid')
                while line := f.readline(16385):
                    offset += len(line)
                    if len(line) > 16384:
                        return result('invalid')
                    if not line.endswith(b'\n'):
                        return result('incomplete')
                    n += 1
                    scanned += 1
                    row = json.loads(line)
                    if not isinstance(row, dict):
                        return result('invalid')
                    claimed = row.pop('hash')
                    if row['prev'] != prev or hashlib.sha256(wire(row)).hexdigest() != claimed:
                        return result('invalid')
                    prev = claimed
                    if witness is not None and hmac.compare_digest(bytes.fromhex(prev), witness):
                        witnessed = n
                    if collect:
                        digest.update(line)
                        rows.append({**row, 'hash': claimed})
            if head is None:
                return result('no_anchor')
            if head['n'] != n or head['hash'] != prev:
                return result('invalid')
            if witness is not None and witnessed is None:
                return result('invalid')
            return result('verified_tail' if resume is not None else
                          'verified_witnessed_prefix' if witness is not None else 'verified_local')
        except (ValueError, KeyError, TypeError, AttributeError, IndexError, RecursionError):
            return result('invalid')
        except OSError:
            return result('io_failure')

    def snapshot(self, *, witness=None, resume=None, collect=True):
        if resume is not None and (collect or witness is not None):
            raise ValueError('tail mode cannot collect or recheck a witnessed prefix')
        try:
            if not Path(self.path).parent.exists():
                return {'state': 'incomplete', 'rows': 0}, []
            with self._locked(False):
                return self._scan(witness, resume, collect)
        except OSError:
            return {'state': 'io_failure', 'rows': 0}, []

    def inspect(self, **kwargs):
        return self.snapshot(collect=False, **kwargs)[0]

    def verify(self):
        """Legacy Python harness adapter; CLI and wrappers expose the typed result."""
        s = self.inspect()
        return s['state'] == 'verified_local', s['rows']

    def checkpoint(self, key):
        s = self.inspect()
        if s['state'] != 'verified_local' or not s['rows']:
            raise ValueError('checkpoint requires a verified nonempty local chain')
        meta = {'offset': s['offset'], 'n': s['rows'], 'tip': s['tip']}
        return {**meta, 'mac': _checkpoint_mac(meta, key)}, bytes.fromhex(s['tip'])

    def _ready(self):
        if not os.path.lexists(self.path) and not os.path.lexists(self.head_path):
            self._position = (0, ZERO, 0)
        else:
            s, _ = self._scan()
            if s['state'] != 'verified_local':
                raise ValueError(f"refusing to append: {s['state']}; preserve the lab and start a new one")
            self._position = (s['rows'], s['tip'], s['offset'])

    def startup(self):
        with self._locked(True):
            self._ready()

    def append(self, event):
        with self._locked(True):
            # Another cooperating writer may have advanced it. Revalidate before using its tip.
            if self._position is not None:
                n, tip, size = self._position
                head = self._head()
                if head is None or head['n'] != n or head['hash'] != tip or os.stat(self.path).st_size != size:
                    self._position = None
            if self._position is None:
                self._ready()
            n, tip, size = self._position
            row = {'ts': time.strftime('%Y-%m-%dT%H:%M:%S%z'), **event, 'prev': tip}
            row['hash'] = hashlib.sha256(wire(row)).hexdigest()
            line = wire(row) + b'\n'
            if len(line) > 16384:
                raise ValueError('row exceeds evidence record limit')
            if self.max_bytes is not None and size + len(line) > self.max_bytes:
                return None
            self._position = None
            with private_open(self.path, os.O_WRONLY | os.O_CREAT | os.O_APPEND) as f:
                synced_write(f, line)
            atomic_write(self.head_path, wire({'n': n + 1, 'hash': row['hash']}))
            self._position = (n + 1, row['hash'], size + len(line))
            return row

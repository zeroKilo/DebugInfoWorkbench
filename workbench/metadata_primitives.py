"""Private format-neutral metadata primitives.

Transport budgets, diagnostic translation, schema admission and native ABI
rules belong to the calling backend. No metadata is admitted here.
"""
import hashlib
from io import BytesIO
import json
from pathlib import Path


def canonical_utf8(value):
    """Compact sorted JSON; preserve Unicode, reject non-finite numbers."""
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False, allow_nan=False).encode('utf-8', 'strict')

def unique_object(pairs, reject_duplicate):
    """Build a JSON object without silently accepting repeated keys.

    The caller supplies its original diagnostic as an exception-raising
    callback. The key is passed unchanged, including Unicode and empty keys.
    """
    result = {}
    for key, value in pairs:
        if key in result:
            reject_duplicate(key)
            raise AssertionError('duplicate-key rejection callback returned')
        result[key] = value
    return result

def check_json(value, reject, *, integer_bits=None, depth=0):
    """Check canonical declaration values, with a backend-selected integer bound."""
    if depth > 64:
        reject('JSON_DEPTH')
    kind = type(value)
    if kind is dict:
        for key, item in value.items():
            if type(key) is not str:
                reject('JSON_KEY')
            check_json(item, reject, integer_bits=integer_bits, depth=depth + 1)
    elif kind is list:
        for item in value:
            check_json(item, reject, integer_bits=integer_bits, depth=depth + 1)
    elif kind is int:
        if integer_bits is not None and value.bit_length() > integer_bits:
            reject('JSON_INTEGER_BUDGET')
    elif kind not in (str, bool, type(None)):
        reject('JSON_VALUE')

def encode_metadata(value, reject, *, integer_bits=None):
    check_json(value, reject, integer_bits=integer_bits)
    try:
        return canonical_utf8(value)
    except (ValueError, UnicodeError, RecursionError):
        reject('JSON_VALUE')

def check_input_digest(expected, actual, reject):
    """An archive pin is exact; unpinned absolute paths remain supported."""
    if expected is not None and actual != expected:
        reject('ARCHIVE_INPUT_DRIFT')

def load_metadata(path, limit, reject, *, expected_sha256=None, reject_drift=None):
    """Read bounded UTF-8 JSON, checking the same bytes that will be parsed."""
    with Path(path).open('rb') as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        reject('BYTE_BUDGET')
    if expected_sha256 is not None:
        check_input_digest(expected_sha256, hashlib.sha256(raw).hexdigest(),
                           reject if reject_drift is None else reject_drift)
    try:
        return json.loads(raw.decode('utf-8'),
                          object_pairs_hook=lambda pairs: unique_object(pairs, lambda _: reject('DUPLICATE_JSON_KEY')),
                          parse_constant=lambda _: reject('JSON_VALUE'))
    except (ValueError, UnicodeError, RecursionError):
        reject('INVALID_JSON')

def resolve_input(ctx, name):
    """Resolve a builder input and retain its archive pin, if present."""
    path = Path(name)
    if path.is_absolute():
        return path, None
    key = path.as_posix() if isinstance(name, Path) else name
    return ctx.input(key), ctx._archive.hashes[key]


# Exact added canonical bytes when a manifest is inserted into a nonempty root.
_MANIFEST_OVERHEAD = len(b',"manifest":{"payload_sha256":"' + b'0' * 64 + b'"}')

def _payload_chunks(header, rows):
    """Canonical root and row arrays, without a second decoded catalog."""
    yield b'{'
    for i, key in enumerate(sorted(set(header) | set(rows))):
        if i:
            yield b','
        yield canonical_utf8(key) + b':'
        if key in header:
            yield header[key]
        else:
            yield b'['
            for j, raw in enumerate(rows[key]):
                if j:
                    yield b','
                yield raw
            yield b']'
    yield b'}'

def _measure(header, rows, limit, reject):
    digest = hashlib.sha256()
    count = 0
    for part in _payload_chunks(header, rows):
        count += len(part)
        if count + _MANIFEST_OVERHEAD > limit:
            reject('BYTE_BUDGET')
        digest.update(part)
    return digest.hexdigest(), count


class _RowBatch:
    """Private staged delta. Callers validate format rules before committing."""
    def __init__(self, store):
        self.store = store
        self.rows = {family: {} for family in store.rows}
        self.byte_delta = 0
        self.count_delta = 0
        self.changed = False
        self._generation = store._generation
        self._committed = False

    def add(self, family, ident, raw, reject):
        if ident in self.rows[family]:
            reject('DUPLICATE_ROW')
        old = self.store.rows[family].get(ident)
        if old is not None:
            if old != raw:
                reject('ROW_CONFLICT')
            return
        self.rows[family][ident] = raw
        self.byte_delta += len(raw)
        self.count_delta += 1
        self.changed = True

    def replace(self, family, ident, raw):
        if ident in self.rows[family]:
            raise AssertionError('duplicate staged replacement')
        old = self.store.rows[family][ident]
        self.rows[family][ident] = raw
        self.byte_delta += len(raw) - len(old)
        self.changed = True

    def projected_size(self, base_bytes, check_family=None):
        total = base_bytes + self.store.byte_count + self.byte_delta
        for family, rows in self.store.rows.items():
            count = len(rows) + sum(ident not in rows for ident in self.rows[family])
            if check_family is not None:
                check_family(family, count)
            if count:
                # Leading comma, encoded key, colon, array delimiters, row commas.
                total += len(canonical_utf8(family)) + 4 + count - 1
        return total

    def commit(self):
        if self._committed or self._generation != self.store._generation:
            raise AssertionError('stale or already committed metadata batch')
        self._committed = True
        for family, changes in self.rows.items():
            self.store.rows[family].update(changes)
        self.store.byte_count += self.byte_delta
        self.store.count += self.count_delta
        if self.changed:
            self.store._invalidate()

class _RowStore:
    """Immutable row values and single-threaded, backend-validated transactions."""
    def __init__(self, families):
        self.rows = {family: {} for family in families}
        self.byte_count = 0
        self.count = 0
        self.cache = None
        self._generation = 0

    def _invalidate(self):
        self.cache = None
        self._generation += 1

    def batch(self):
        return _RowBatch(self)

    def fork(self):
        trial = _RowStore(self.rows)
        trial.rows = {family: dict(rows) for family, rows in self.rows.items()}
        trial.byte_count = self.byte_count
        trial.count = self.count
        trial.cache = self.cache
        return trial

    def remove(self, family, ident):
        self.byte_count -= len(self.rows[family].pop(ident))
        self.count -= 1
        self._invalidate()

    def ordered_rows(self):
        return {family: [rows[ident] for ident in sorted(rows)]
                for family, rows in self.rows.items() if rows}

    def snapshot_token(self, header, limit, reject, *, materialize=False):
        """Cache a content digest and optionally sealed bytes, never source checks."""
        if self.cache is not None:
            revision, raw = self.cache
            if not materialize or raw is not None:
                if materialize and len(raw) > limit:
                    reject('BYTE_BUDGET')
                return self.cache
        rows = self.ordered_rows()
        revision, count = _measure(header, rows, limit, reject)
        raw = None
        if materialize:
            sealed = {**header, 'manifest': canonical_utf8({'payload_sha256': revision})}
            output = BytesIO()
            for part in _payload_chunks(sealed, rows):
                output.write(part)
            raw = output.getvalue()
            assert len(raw) == count + _MANIFEST_OVERHEAD
        self.cache = (revision, raw)
        return self.cache

    def _resource_usage(self, header, *, byte_limit, row_limit=None,
                        staging_limits=None, admission_limits=None):
        """Exact canonical sealed size, without materializing or decoding rows.

        Limits describe transport and admission, not guaranteed native capacity.
        A null limit means no separate limit of that category is configured.
        """
        base = sum(map(len, _payload_chunks(header, {}))) + _MANIFEST_OVERHEAD
        staging_limits = staging_limits or {}
        admission_limits = admission_limits or {}
        return {'canonical_bytes': {'used': self.batch().projected_size(base), 'limit': byte_limit},
                'rows': {'used': self.count, 'limit': row_limit},
                'collections': {family: {'used': len(rows),
                                         'staging_limit': staging_limits.get(family),
                                         'admission_limit': admission_limits.get(family)}
                                for family, rows in sorted(self.rows.items())}}

    def row_digest(self, family, ident, reject):
        raw = self.rows.get(family, {}).get(ident)
        if raw is None:
            reject('ROW_UNKNOWN')
        return hashlib.sha256(raw).hexdigest()

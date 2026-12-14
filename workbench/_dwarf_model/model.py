"""Source-bound, deterministic, atomic DWARF metadata staging (E02A).

Stores each row as immutable canonical JSON bytes. No writer, preflight or
serializer calls; no symbol discovery or certification of declarations.
"""
import hashlib
import json
from pathlib import Path

from workbench.elf import inspect, _source_digest, ElfError
from workbench.metadata_primitives import canonical_utf8, unique_object
from .contract import (SCHEMA, KEYS, LIMITS, SOURCE_KEYS, OPTION_IDS, MAX_BYTES,
                       LARGE_BYTES, MAX_RECOVERED_LARGE, DwarfModelError,
                       fail, identity, policy)

HEADER = frozenset(('schema', 'source', 'policy'))

# Depth and integer size are staging/transport safeguards, not ABI rules.
def _check_json(value, depth=0):
    if depth > 64:
        fail('JSON_DEPTH')
    if type(value) is dict:
        for k, v in value.items():
            if type(k) is not str:
                fail('JSON_KEY')
            _check_json(v, depth + 1)
    elif type(value) is list:
        for v in value:
            _check_json(v, depth + 1)
    elif type(value) is int:
        if value.bit_length() > 128:
            fail('JSON_INTEGER_BUDGET')
    elif type(value) not in (str, bool, type(None)):
        fail('JSON_VALUE')

def _encode(value):
    _check_json(value)
    try:
        return canonical_utf8(value)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise DwarfModelError('DWARF_MODEL_JSON_VALUE') from exc

def _digest(raw):
    return hashlib.sha256(raw).hexdigest()

def _payload_chunks(header, rows):
    """Canonical root and row arrays, without a second full decoded catalog."""
    yield b'{'
    for i, key in enumerate(sorted(set(header) | set(rows))):
        if i:
            yield b','
        yield _encode(key) + b':'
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

def _measure(header, rows, limit):
    h = hashlib.sha256()
    count = 0
    for part in _payload_chunks(header, rows):
        count += len(part)
        if count + _MANIFEST_OVERHEAD > limit:
            fail('BYTE_BUDGET')
        h.update(part)
    return h.hexdigest(), count

# Exact added canonical bytes when a manifest is inserted into a nonempty root.
_MANIFEST_OVERHEAD = len(b',"manifest":{"payload_sha256":"' + b'0' * 64 + b'"}')
assert _MANIFEST_OVERHEAD == 97

def load_fragment(path, limit, *, expected_sha256=None):
    with Path(path).open('rb') as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        fail('BYTE_BUDGET')
    if expected_sha256 is not None and _digest(raw) != expected_sha256:
        fail('ARCHIVE_INPUT_DRIFT')
    try:
        return json.loads(raw.decode('utf-8'),
                          object_pairs_hook=lambda pairs: unique_object(pairs, lambda _: fail('DUPLICATE_JSON_KEY')),
                          parse_constant=lambda _: fail('JSON_VALUE'))
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise DwarfModelError('DWARF_MODEL_INVALID_JSON') from exc

class MetadataModel:
    """Canonical staging store, separate from native admission and generation.

    Cross-collection dependencies and evidence are deliberately unresolved.
    Language and resource capacity are fixed at creation.
    The model is single-threaded, as are the existing builder contexts.
    """
    def __init__(self, source_path, *, language, capacity='standard'):
        self._source_path = Path(source_path).resolve(strict=True)
        inv = inspect(self._source_path)
        pin = inv.summary()
        self._source = _encode({k: pin[k] for k in SOURCE_KEYS})
        self._policy = _encode(policy(language, capacity))
        self._limit = LARGE_BYTES if capacity == 'large' else MAX_BYTES
        self._limits = dict(LIMITS)
        if capacity == 'large':
            self._limits['recovered_symbols'] = MAX_RECOVERED_LARGE
        self._rows = {k: {} for k in KEYS}
        self._row_bytes = 0
        self._revision = None
        self._check_source()
        self._header = {'schema': _encode(SCHEMA), 'source': self._source, 'policy': self._policy}
        self._base_bytes = sum(map(len, _payload_chunks(self._header, {}))) + _MANIFEST_OVERHEAD

    @property
    def source(self):
        return json.loads(self._source)

    @property
    def policy(self):
        return json.loads(self._policy)

    def _check_source(self):
        try:
            _source_digest(self._source_path, expected_sha256=self.source['sha256'])
        except (ElfError, OSError) as exc:
            raise DwarfModelError('DWARF_MODEL_SOURCE_DRIFT') from exc

    def _prepare_rows(self, collections):
        result = {}
        size = 0
        for family, rows in collections.items():
            if family not in KEYS:
                fail('FRAGMENT_KEYS')
            if type(rows) is not list or len(rows) > self._limits[family]:
                fail('SINGLE_UNIT_ONLY' if family == 'units' and type(rows) is list else 'ROW_BUDGET')
            key = KEYS[family]
            current = {}
            for row in rows:
                if type(row) is not dict or key not in row:
                    fail('ROW_IDENTITY')
                _, ident = identity(family, row[key])
                if ident in current:
                    fail('DUPLICATE_ROW')
                if family == 'options' and (ident not in OPTION_IDS or set(row) != {'id', 'value'}):
                    fail('OPTION_IDENTITY')
                raw = _encode(row)
                size += len(raw)
                if size > self._limit:
                    fail('BYTE_BUDGET')
                current[ident] = raw
            result[family] = current
        return result

    def fragment(self, **collections):
        """Return a detached sealed fragment; insertion order is retained in it."""
        self._check_source()
        rows = self._prepare_rows(collections)
        digest, _ = _measure(self._header, {k: v.values() for k, v in rows.items()}, self._limit)
        return {'schema': SCHEMA, 'source': self.source, 'policy': self.policy,
                **{k: [json.loads(v) for v in r.values()] for k, r in rows.items()},
                'manifest': {'payload_sha256': digest}}

    def _projected_size(self, pending, added_bytes):
        total = self._base_bytes + self._row_bytes + added_bytes
        for family, rows in self._rows.items():
            count = len(rows) + len(pending.get(family, {}))
            if count > self._limits[family]:
                fail('SINGLE_UNIT_ONLY' if family == 'units' else 'ROW_BUDGET')
            if count:
                # comma, encoded key, colon, brackets, inter-row commas
                total += len(_encode(family)) + 4 + count - 1
        return total

    def add_metadata(self, fragment):
        """All-or-nothing addition; exact row replay is idempotent."""
        self._check_source()
        if isinstance(fragment, (str, Path)):
            fragment = load_fragment(fragment, self._limit)
        if (type(fragment) is not dict or not HEADER | {'manifest'} <= set(fragment)
                or not set(fragment) <= HEADER | {'manifest'} | set(KEYS)):
            fail('FRAGMENT_KEYS')
        if fragment['schema'] != SCHEMA:
            fail('SCHEMA')
        if _encode(fragment['source']) != self._source:
            fail('SOURCE_PIN')
        if _encode(fragment['policy']) != self._policy:
            fail('POLICY_PIN')
        prepared = self._prepare_rows({k: v for k, v in fragment.items() if k in KEYS})
        digest, _ = _measure(self._header, {k: v.values() for k, v in prepared.items()}, self._limit)
        if fragment['manifest'] != {'payload_sha256': digest}:
            fail('MANIFEST_DRIFT')
        pending = {}
        added_bytes = count = 0
        for family, rows in prepared.items():
            additions = {}
            for ident, raw in rows.items():
                old = self._rows[family].get(ident)
                if old is not None:
                    if old != raw:
                        fail('ROW_CONFLICT')
                else:
                    additions[ident] = raw
                    count += 1
                    added_bytes += len(raw)
            pending[family] = additions
        if self._projected_size(pending, added_bytes) > self._limit:
            fail('MODEL_BUDGET')
        self._check_source()
        for family, additions in pending.items():
            self._rows[family].update(additions)
        self._row_bytes += added_bytes
        if count:
            self._revision = None
        return count

    def refine(self, replacements, *, expected_revision):
        """Atomically replace declarations under revision and row digest guards.

        Each item: family, id, expected_sha256, row (a full replacement).
        Only monotonic type/function refinement and evidence enrichment are
        supported. All previous fields except state/evidence are preserved.
        Returns the number of replacements; no semantic admission or emission.
        """
        from .refinement import check_refinement
        self._check_source()
        if type(expected_revision) is not str or expected_revision != self.revision():
            fail('REFINE_STALE_REVISION')
        if type(replacements) is not list or not replacements or len(replacements) > sum(self._limits[k] for k in ('types', 'functions')):
            fail('REFINE_BATCH')
        pending = {}
        delta = encoded_bytes = 0
        for item in replacements:
            if type(item) is not dict or set(item) != {'family', 'id', 'expected_sha256', 'row'}:
                fail('REFINE_ITEM')
            family, ident = identity(item['family'], item['id'])
            if family not in ('types', 'functions'):
                fail('REFINE_FAMILY')
            key = family, ident
            if key in pending:
                fail('REFINE_DUPLICATE')
            old = self._rows[family].get(ident)
            if old is None:
                fail('ROW_UNKNOWN')
            if type(item['expected_sha256']) is not str or item['expected_sha256'] != _digest(old):
                fail('REFINE_STALE_ROW')
            row = item['row']
            if type(row) is not dict or row.get(KEYS[family]) != ident:
                fail('REFINE_IDENTITY')
            raw = _encode(row)
            encoded_bytes += len(raw)
            if encoded_bytes > self._limit:
                fail('BYTE_BUDGET')
            check_refinement(family, json.loads(old), row, encode=_encode)
            pending[key] = raw
            delta += len(raw) - len(old)
        if self._projected_size({}, delta) > self._limit:
            fail('MODEL_BUDGET')
        self._check_source()
        for (family, ident), raw in pending.items():
            self._rows[family][ident] = raw
        self._row_bytes += delta
        self._revision = None
        return len(pending)

    def row_digest(self, family, ident):
        self._check_source()
        key = identity(family, ident)
        raw = self._rows[key[0]].get(key[1])
        if raw is None:
            fail('ROW_UNKNOWN')
        return _digest(raw)

    def _ordered_rows(self):
        return {k: [rows[i] for i in sorted(rows)] for k, rows in self._rows.items() if rows}

    def revision(self):
        """Content digest independent of fragment and row arrival order."""
        self._check_source()
        if self._revision is None:
            self._revision, _ = _measure(self._header, self._ordered_rows(), self._limit)
        return self._revision

    def snapshot(self):
        """Detached sealed canonical snapshot, sorted by identity per family."""
        revision = self.revision()
        return {'schema': SCHEMA, 'source': self.source, 'policy': self.policy,
                **{k: [json.loads(v) for v in rows] for k, rows in self._ordered_rows().items()},
                'manifest': {'payload_sha256': revision}}

    def check_contracts(self, *, require_resolved=False):
        """Explicit E02C reference/shape gate, without native admission or emission."""
        from .projection import check_snapshot
        return check_snapshot(self.snapshot(), require_resolved=require_resolved)

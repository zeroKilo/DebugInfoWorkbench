"""Source-bound, deterministic, atomic DWARF metadata staging (E02A).

Stores each row as immutable canonical JSON bytes. No writer, preflight or
serializer calls; no symbol discovery or certification of declarations.
"""
import hashlib
import json
from pathlib import Path

from workbench.elf import inspect, _source_digest, ElfError
from workbench.metadata_primitives import (encode_metadata, load_metadata, _RowStore,
                                           _payload_chunks, _measure, _MANIFEST_OVERHEAD)
from .contract import (SCHEMA, KEYS, LIMITS, SOURCE_KEYS, OPTION_IDS, MAX_BYTES,
                       LARGE_BYTES, MAX_RECOVERED_LARGE, DwarfModelError,
                       fail, identity, policy)

HEADER = frozenset(('schema', 'source', 'policy'))

# Depth and integer size are staging/transport safeguards, not ABI rules.
def _encode(value):
    return encode_metadata(value, fail, integer_bits=128)

def _digest(raw):
    return hashlib.sha256(raw).hexdigest()

def load_fragment(path, limit, *, expected_sha256=None):
    return load_metadata(path, limit, fail, expected_sha256=expected_sha256)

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
        self._store = _RowStore(KEYS)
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
            if type(rows) is not list:
                fail('ROW_BUDGET')
            self._check_family_count(family, len(rows))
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
        digest, _ = _measure(self._header, {k: v.values() for k, v in rows.items()}, self._limit, fail)
        return {'schema': SCHEMA, 'source': self.source, 'policy': self.policy,
                **{k: [json.loads(v) for v in r.values()] for k, r in rows.items()},
                'manifest': {'payload_sha256': digest}}

    def _check_family_count(self, family, count):
        if count > self._limits[family]:
            code = 'SINGLE_UNIT_ONLY' if family == 'units' else 'ROW_BUDGET'
            fail(f'{code}: {family} used={count} limit={self._limits[family]}')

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
        digest, _ = _measure(self._header, {k: v.values() for k, v in prepared.items()}, self._limit, fail)
        if fragment['manifest'] != {'payload_sha256': digest}:
            fail('MANIFEST_DRIFT')
        batch = self._store.batch()
        for family, rows in prepared.items():
            for ident, raw in rows.items():
                batch.add(family, ident, raw, fail)
        if batch.projected_size(self._base_bytes, self._check_family_count) > self._limit:
            fail('MODEL_BUDGET')
        self._check_source()
        batch.commit()
        return batch.count_delta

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
        batch = self._store.batch()
        encoded_bytes = 0
        for item in replacements:
            if type(item) is not dict or set(item) != {'family', 'id', 'expected_sha256', 'row'}:
                fail('REFINE_ITEM')
            family, ident = identity(item['family'], item['id'])
            if family not in ('types', 'functions'):
                fail('REFINE_FAMILY')
            if ident in batch.rows[family]:
                fail('REFINE_DUPLICATE')
            old = self._store.rows[family].get(ident)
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
            batch.replace(family, ident, raw)
        if batch.projected_size(self._base_bytes, self._check_family_count) > self._limit:
            fail('MODEL_BUDGET')
        self._check_source()
        batch.commit()
        return len(replacements)

    def row_digest(self, family, ident):
        self._check_source()
        family, ident = identity(family, ident)
        return self._store.row_digest(family, ident, fail)

    def revision(self):
        """Content digest independent of fragment and row arrival order."""
        self._check_source()
        return self._store.snapshot_token(self._header, self._limit, fail)[0]

    def snapshot(self):
        """Detached sealed canonical snapshot, sorted by identity per family."""
        revision = self.revision()
        return {'schema': SCHEMA, 'source': self.source, 'policy': self.policy,
                **{k: [json.loads(v) for v in rows] for k, rows in self._store.ordered_rows().items()},
                'manifest': {'payload_sha256': revision}}

    def check_contracts(self, *, require_resolved=False):
        """Explicit E02C reference/shape gate, without native admission or emission."""
        from .projection import check_snapshot
        return check_snapshot(self.snapshot(), require_resolved=require_resolved)

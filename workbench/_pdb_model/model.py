"""Internal metadata staging model; no native admission or serialization.

The fragment grammar remains provisional until public cutover.
"""
import copy
import hashlib
import json
import re
from pathlib import Path

from workbench.errors import PdbError
from .source_geometry import pe_identity
from workbench.metadata_primitives import canonical_utf8, unique_object
from workbench.pe import PE
from workbench.pe_target_profile import for_pe
from workbench.util import file_sha256

SCHEMA = 'workbench.pdb.metadata.v1'
MAX_BYTES = 512 * 1024 * 1024
MAX_ROWS = 650_000
# Physical declarations share a namespace; overlays refer to those identities.
ENTITY_FAMILIES = ('modules', 'types', 'enums', 'functions', 'publics',
                   'callable_types', 'data_symbols', 'static_members')
KEYS = {name: 'id' for name in ENTITY_FAMILIES}
KEYS.update(ipi_items='function_id', ipi_holds='function_id',
            parameter_sources='id', parameter_names='function_id',
            abi_functions='id', abi_types='id', typed_addresses='id',
            data_sections='segment', policies='id')

def fail(code):
    raise PdbError('PDB_MODEL_' + code)

def _check_json(value, depth=0):
    if depth > 64:
        fail('JSON_DEPTH')
    if type(value) is dict:
        for k, v in value.items():
            if type(k) is not str:
                fail('JSON_KEY')
            _check_json(v, depth + 1)
    elif type(value) is list:
        for item in value:
            _check_json(item, depth + 1)
    elif type(value) not in (str, int, bool, type(None)):
        fail('JSON_VALUE')

def _encode(value):
    _check_json(value)
    try:
        return canonical_utf8(value)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise PdbError('PDB_MODEL_JSON_VALUE') from exc

def stamp_fragment(payload):
    """Seal a new fragment, not a legacy envelope or an admission token."""
    if type(payload) is not dict or 'manifest' in payload:
        fail('PAYLOAD_REQUIRED')
    raw = _encode(payload)
    if len(raw) > MAX_BYTES:
        fail('BYTE_BUDGET')
    result = {**json.loads(raw), 'manifest': {'payload_sha256': hashlib.sha256(raw).hexdigest()}}
    if len(_encode(result)) > MAX_BYTES:
        fail('BYTE_BUDGET')
    return result

def load_fragment(path):
    with Path(path).open('rb') as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        fail('BYTE_BUDGET')
    try:
        return json.loads(raw.decode('utf-8'),
                          object_pairs_hook=lambda pairs: unique_object(pairs, lambda _: fail('DUPLICATE_JSON_KEY')),
                          parse_constant=lambda _: fail('JSON_VALUE'))
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise PdbError('PDB_MODEL_INVALID_JSON') from exc

class MetadataModel:
    """Empty source-pinned model; add fragments transactionally, resolve later.

    Staging is intentionally not semantic validation. No indices, PDB identity,
    dependency or evidence certification are inferred here. Rows are immutable
    canonical bytes internally and all externally returned data is detached.
    """
    def __init__(self, pe_path, *, detached_identity=None):
        self._source = Path(pe_path).resolve(strict=True)
        pin = pe_identity(self._source, allow_no_rsds=True, allow_x86=True)
        pe = PE(self._source)
        target = for_pe(pe, allow_x86=True)
        if pin['machine'] != target.machine or file_sha256(self._source) != pin['sha256']:
            fail('SOURCE_DRIFT')
        self._pin = _encode({'sha256': pin['sha256'], 'machine': target.machine,
                             'target': target.name, 'pointer_size': target.pointer_size,
                             'rsds': pin['rsds'], 'section_count': len(pe.raw_section_headers),
                             'section_headers_sha256': hashlib.sha256(b''.join(pe.raw_section_headers)).hexdigest()})
        if pin['rsds'] is not None:
            if detached_identity is not None:
                fail('DETACHED_REQUIRES_NO_RSDS')
            identity = {'mode': 'linked', **pin['rsds']}
        else:
            if target.pointer_size != 8:
                fail('DETACHED_TARGET_UNQUALIFIED')
            if type(detached_identity) is not dict or set(detached_identity) != {'guid_bytes', 'age', 'path'}:
                fail('DETACHED_IDENTITY_REQUIRED')
            guid, age, path = (detached_identity[k] for k in ('guid_bytes', 'age', 'path'))
            if type(guid) is not str or not re.fullmatch('[0-9a-f]{32}', guid) or guid == '0' * 32:
                fail('DETACHED_GUID')
            if type(age) is not int or not 1 <= age <= 0xffffffff:
                fail('DETACHED_AGE')
            if type(path) is not str or not path.strip() or '\0' in path:
                fail('DETACHED_PATH')
            try:
                if len(path.encode('utf-8')) > 2048:
                    fail('DETACHED_PATH')
            except UnicodeError as exc:
                raise PdbError('PDB_MODEL_DETACHED_PATH') from exc
            identity = {'mode': 'detached_no_rsds', **detached_identity}
        self._identity = _encode(identity)
        self._history = []
        self._rows = {family: {} for family in KEYS}
        self._entities = {}
        self._bytes = 0
        self._count = 0
        self._snapshot_cache = None

    @property
    def source(self):
        return json.loads(self._pin)

    @property
    def pdb_identity(self):
        return json.loads(self._identity)

    @property
    def refinement_history(self):
        return json.loads(_encode(self._history))

    def _check_source(self):
        if file_sha256(self._source) != self.source['sha256']:
            fail('SOURCE_DRIFT')

    def revision(self):
        """Content revision; independent of staging order and exact replays."""
        self._snapshot_bytes()
        return self._snapshot_cache[1]

    def row_digest(self, family, ident):
        if type(family) is not str or type(ident) not in (str, int) or family not in KEYS or ident not in self._rows[family]:
            fail('ROW_UNKNOWN')
        return hashlib.sha256(self._rows[family][ident]).hexdigest()

    def add_metadata(self, fragment):
        if isinstance(fragment, (str, Path)):
            fragment = load_fragment(fragment)
        if type(fragment) is not dict or not {'schema', 'source_sha256', 'manifest'} <= set(fragment) or not set(fragment) <= set(KEYS) | {'schema', 'source_sha256', 'manifest', 'pdb_identity'}:
            fail('FRAGMENT_KEYS')
        if fragment['schema'] != SCHEMA:
            fail('SCHEMA')
        if fragment['source_sha256'] != self.source['sha256']:
            fail('SOURCE_PIN')
        if (self.pdb_identity['mode'] == 'detached_no_rsds' or 'pdb_identity' in fragment) and fragment.get('pdb_identity') != self.pdb_identity:
            fail('PDB_IDENTITY_PIN')
        payload = {k: v for k, v in fragment.items() if k != 'manifest'}
        raw = _encode(payload)
        if len(raw) + len(b',"manifest":{"payload_sha256":""}') + 64 > MAX_BYTES:
            fail('BYTE_BUDGET')
        if fragment['manifest'] != {'payload_sha256': hashlib.sha256(raw).hexdigest()}:
            fail('MANIFEST_DRIFT')
        del raw
        pending = {family: {} for family in KEYS}
        entities = {}
        added_bytes = 0
        added_count = 0
        for family, key in KEYS.items():
            rows = payload.get(family, [])
            if type(rows) is not list or len(rows) > MAX_ROWS:
                fail('ROW_BUDGET')
            seen = set()
            for row in rows:
                if type(row) is not dict or key not in row:
                    fail('ROW_IDENTITY')
                ident = row[key]
                if key == 'segment':
                    if type(ident) is not int or not 1 <= ident <= self.source['section_count']:
                        fail('ROW_IDENTITY')
                elif type(ident) is not str or not ident.strip() or '\0' in ident or len(ident) > 2048:
                    fail('ROW_IDENTITY')
                if ident in seen:
                    fail('DUPLICATE_ROW')
                seen.add(ident)
                if family in ENTITY_FAMILIES:
                    owner = entities.get(ident, self._entities.get(ident))
                    if owner is not None and owner != family:
                        fail('ENTITY_NAMESPACE_CONFLICT')
                    entities[ident] = family
                row_bytes = _encode(row)
                old = self._rows[family].get(ident)
                if old is not None:
                    if old != row_bytes:
                        fail('ROW_CONFLICT')
                    continue
                pending[family][ident] = row_bytes
                added_bytes += len(row_bytes)
                added_count += 1
        for left, right in (('ipi_items', 'ipi_holds'), ('ipi_holds', 'ipi_items')):
            if any(k in self._rows[right] or k in pending[right] for k in pending[left]):
                fail('IPI_STATE_CONFLICT')
        if self._count + added_count > MAX_ROWS or self._bytes + added_bytes > MAX_BYTES:
            fail('MODEL_BUDGET')
        # Account for the exact canonical envelope, collection keys and separators.
        # Avoid materializing the full snapshot for each incremental addition.
        envelope = {'schema': SCHEMA, 'source_sha256': self.source['sha256'],
                    'pdb_identity': self.pdb_identity, 'manifest': {'payload_sha256': '0' * 64}}
        projected = len(_encode(envelope)) + self._bytes + added_bytes
        for family in KEYS:
            count = len(self._rows[family]) + len(pending[family])
            if count:
                projected += len(_encode(family)) + 4 + count - 1
        if projected > MAX_BYTES:
            fail('MODEL_BUDGET')
        for family, rows in pending.items():
            self._rows[family].update(rows)
        self._entities.update(entities)
        self._bytes += added_bytes
        self._count += added_count
        if added_count:
            self._snapshot_cache = None
        return added_count

    def refine(self, *, expected_revision, changes):
        """Explicit atomic replacement of forward/held declarations only.

        Each change carries the previous row hash. The model revision binds the
        entire batch. This is staging, not proof of the new layout or IPI item.
        """
        if expected_revision != self.revision():
            fail('STALE_REVISION')
        if type(changes) is not list or not changes or len(changes) > MAX_ROWS:
            fail('REFINEMENT_KEYS')
        trial = copy.copy(self)
        trial._rows = {k: dict(v) for k, v in self._rows.items()}
        trial._entities = dict(self._entities)
        trial._history = list(self._history)
        seen = set()
        audit = []
        for change in changes:
            if type(change) is not dict or set(change) != {'family', 'id', 'previous_sha256', 'replacement'}:
                fail('REFINEMENT_KEYS')
            family, ident, replacement = (change[k] for k in ('family', 'id', 'replacement'))
            if family not in ('types', 'enums', 'ipi_holds') or type(ident) is not str or type(replacement) is not dict:
                fail('REFINEMENT_KIND')
            if (family, ident) in seen:
                fail('DUPLICATE_REFINEMENT')
            seen.add((family, ident))
            if change['previous_sha256'] != trial.row_digest(family, ident):
                fail('STALE_ROW')
            old = json.loads(trial._rows[family][ident])
            target = 'ipi_items' if family == 'ipi_holds' else family
            if replacement.get(KEYS[target]) != ident:
                fail('REFINEMENT_IDENTITY')
            evidence = replacement.get('evidence')
            if type(evidence) is not list or not evidence or any(type(x) is not str or not x.strip() for x in evidence):
                fail('REFINEMENT_EVIDENCE')
            if family != 'ipi_holds':
                prior = old.get('decision')
                following = replacement.get('decision')
                allowed = {'HOLD': ('EMIT_TRUE_EMPTY_FORWARD', 'RETAIN_COMPLETE'),
                           'EMIT_TRUE_EMPTY_FORWARD': ('RETAIN_COMPLETE',)}
                if type(prior) is not str or type(following) is not str or following not in allowed.get(prior, ()):
                    fail('REFINEMENT_TRANSITION')
                mutable = {'decision', 'evidence', 'size', 'fields', 'bases', 'overlap_groups', 'layout_evidence'} if family == 'types' else {'decision', 'evidence', 'values', 'opaque_underlying_evidence'}
                if family == 'enums' and (('opaque_underlying_evidence' in old and following != 'RETAIN_COMPLETE') or 'opaque_underlying_evidence' in replacement):
                    fail('REFINEMENT_OPAQUE_ENUM_UNQUALIFIED')
                if {k: v for k, v in old.items() if k not in mutable} != {k: v for k, v in replacement.items() if k not in mutable}:
                    fail('REFINEMENT_IDENTITY')
                previous_evidence = old.get('evidence', [])
                if type(previous_evidence) is not list or any(type(x) is not str or x not in evidence for x in previous_evidence):
                    fail('REFINEMENT_EVIDENCE_LOSS')
            elif 'public_ids' in old and replacement.get('public_ids') != old['public_ids']:
                fail('REFINEMENT_IDENTITY')
            trial._bytes -= len(trial._rows[family].pop(ident))
            trial._count -= 1
            trial._snapshot_cache = None
            trial.add_metadata(stamp_fragment({'schema': SCHEMA, 'source_sha256': self.source['sha256'], 'pdb_identity': self.pdb_identity, target: [replacement]}))
            audit.append({'family': family, 'id': ident, 'previous': old, 'replacement': json.loads(_encode(replacement))})
        after = trial.revision()
        event = {'before_revision': expected_revision, 'after_revision': after, 'changes': audit}
        trial._history.append(event)
        if len(_encode(trial._history)) > MAX_BYTES:
            fail('HISTORY_BUDGET')
        self._rows, self._entities = trial._rows, trial._entities
        self._bytes, self._count = trial._bytes, trial._count
        self._history = trial._history
        self._snapshot_cache = trial._snapshot_cache
        return after

    def export_refinement_audit(self):
        """Seal detached provenance for persistence, not a replay/admission token.

        Content revisions remain independent of ingestion order and history.
        Additions between refinements are not recorded as events; this is not
        a complete transaction journal and cannot certify a history replay.
        """
        return stamp_fragment({'record_kind': 'refinement_audit',
                               'source': self.source, 'pdb_identity': self.pdb_identity,
                               'content_revision': self.revision(),
                               'events': self.refinement_history})

    def _snapshot_bytes(self):
        """Reuse immutable canonical content, never a cached source check."""
        self._check_source()
        if self._snapshot_cache is not None:
            raw, _ = self._snapshot_cache
            if len(raw) > MAX_BYTES:
                fail('BYTE_BUDGET')
            return raw
        payload = {'schema': SCHEMA, 'source_sha256': self.source['sha256'],
                   'pdb_identity': self.pdb_identity}
        for family, rows in self._rows.items():
            if rows:
                payload[family] = [json.loads(rows[k]) for k in sorted(rows)]
        sealed = stamp_fragment(payload)
        raw = _encode(sealed)
        self._snapshot_cache = (raw, sealed['manifest']['payload_sha256'])
        return raw

    def snapshot(self):
        return json.loads(self._snapshot_bytes())

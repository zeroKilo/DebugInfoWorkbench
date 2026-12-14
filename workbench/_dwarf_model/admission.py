"""E04A: source-bound, non-emitting canonical symbol admission.

This is deliberately not a complete native generation plan. The subsequent
semantic pass must validate types, scopes, ABI, CU ranges and relocations.
No legacy schema adapter or serialization path is invoked here.
"""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from dataclasses import dataclass
import json

from workbench.elf import inspect, ElfError
from workbench.elf_symbol_facts import _originals, _section_mapping, _string, _int, MAX_NAME_BYTES
from workbench.errors import DwarfMetadataError
from workbench.elf_build_id import discover, preserve
from workbench.metadata_primitives import canonical_utf8
from .contract import SOURCE_KEYS, DwarfModelError, fail, reference_key
from .projection import check_snapshot
from .references import SYMBOL, CONCRETE
from .refinement import COMPLETE, HOLD

@dataclass(frozen=True)
class SymbolPlan:
    """Immutable evidence of this pass only; raw and effective sizes differ."""
    source_sha256: str
    revision: str
    symbols: tuple
    function_bindings: tuple
    object_bindings: tuple
    public_bindings: tuple
    entries: tuple
    held_entries: tuple
    build_id_notes: tuple
    build_id_status: str

    def symbol_rows(self):
        """Detached rows. The internal registry keys are domain/ID tuples."""
        return {key: json.loads(raw) for key, raw in self.symbols}

class _Spans:
    """Per-section interval index; original rows may legitimately overlap."""
    def __init__(self, spans):
        groups = defaultdict(list)
        for sec, a, b, key in spans:
            groups[sec].append((a, b, key))
        self.groups = {}
        for sec, rows in groups.items():
            rows.sort()
            high = 0
            ends = []
            for _, b, _ in rows:
                high = max(high, b)
                ends.append(high)
            self.groups[sec] = ([r[0] for r in rows], ends, rows)

    def overlaps(self, sec, a, b):
        starts, ends, rows = self.groups.get(sec, ((), (), ()))
        lo, hi = bisect_right(ends, a), bisect_left(starts, b)
        return (key for x, y, key in rows[lo:hi] if y > a)

    def intersects(self, sec, a, b):
        starts, ends, _ = self.groups.get(sec, ((), (), ()))
        i = bisect_left(starts, b) - 1
        return i >= 0 and ends[i] > a

def _physical(row):
    kind = 'function' if row['kind'] == 2 else 'object'
    return {k: row[k] for k in ('id', 'table', 'table_section_index', 'symbol_index',
        'name', 'raw_value', 'size', 'section_index', 'binding', 'visibility', 'raw_other')} | {
        'kind': kind, 'isa': ('thumb' if row['thumb'] else 'arm') if kind == 'function' else 'data',
        'address': row['code_address']}

def _evidence(value):
    return type(value) is list and 1 <= len(value) <= 32 and all(_string(e, 512) for e in value)

def _name_binding(row):
    if not _string(row.get('name'), MAX_NAME_BYTES) or not _int(row.get('binding'), 0, 2) or not _int(row.get('visibility'), 0, 3):
        fail('ADMISSION_SYMBOL_NAME_BINDING')

def _fields(row, expected):
    if set(row) != set(expected.split()):
        fail('ADMISSION_SYMBOL_FIELDS')

def _span(row, key):
    return row['section_index'], row['address'], row['address'] + (row['size'] or 1), key

def _disjoint(spans, code):
    high = -1
    for a, b in sorted(spans):
        if a < high:
            fail(code)
        high = max(high, b)

def _geometry(row, inv, cache):
    key = row['section_index'], row['kind']
    if key not in cache:
        cache[key] = _section_mapping(inv, *key)
    mapping, error = cache[key]
    if error:
        fail('ADMISSION_' + error)
    sec, seg = mapping
    a = row['address']
    align = 2 if row['isa'] == 'thumb' else 4 if row['isa'] == 'arm' else 1
    if not sec['address'] <= a < a + max(row['size'] or 1, align) <= sec['address'] + sec['size']:
        fail('ADMISSION_RANGE_OUTSIDE_SECTION')
    return dict(row, segment_index=seg['index'], section_name=sec['name'],
                file_offset=None if sec['type'] == 8 else sec['offset'] + a - sec['address'],
                effective_size=row['size'] or None)

def _admit_symbols(snapshot, inv, physical):
    actual = {('original_symbols', r['id']): r for r in physical}
    original_spans = [(r['section_index'], r['code_address'], r['code_address'] + max(1, r['size']), key)
                      for key, r in actual.items() if r['defined'] and r['kind'] in (1, 2)]
    original_index = _Spans(original_spans)
    rows = {}
    cache = {}
    for row in snapshot.get('original_symbols', ()):
        key = 'original_symbols', row['id']
        native = actual.get(key)
        if native is None or not native['defined'] or native['kind'] not in (1, 2):
            fail('ADMISSION_ORIGINAL_IDENTITY')
        if canonical_utf8(row) != canonical_utf8(_physical(native)):
            fail('ADMISSION_ORIGINAL_MISMATCH')
        _name_binding(row)
        rows[key] = _geometry(row, inv, cache)
    recovered_spans = []
    by_section = defaultdict(list)
    for row in snapshot.get('recovered_symbols', ()):
        _fields(row, 'id name kind section_index address raw_value isa size binding visibility evidence')
        _name_binding(row)
        if not _evidence(row['evidence']):
            fail('ADMISSION_EVIDENCE_REQUIRED')
        key = 'recovered_symbols', row['id']
        admitted = _geometry(row, inv, cache)
        sec, a, b, _ = _span(row, key)
        if original_index.intersects(sec, a, b):
            fail('ADMISSION_ORIGINAL_RANGE_OVERLAP')
        recovered_spans.append((sec, a, b, key))
        by_section[sec].append((a, b))
        rows[key] = admitted
    for spans in by_section.values():
        _disjoint(spans, 'ADMISSION_RECOVERED_RANGE_OVERLAP')
    index = _Spans(original_spans + recovered_spans)
    ranges = []
    for row in snapshot.get('extent_supplements', ()):
        _fields(row, 'symbol_id raw_value size evidence')
        key = 'original_symbols', row['symbol_id']
        sym = rows[key]
        if sym['kind'] != 'function' or sym['size'] != 0 or not _int(row['raw_value']) or row['raw_value'] != sym['raw_value'] or not _int(row['size'], 1) or not _evidence(row['evidence']):
            fail('ADMISSION_SUPPLEMENT_IDENTITY')
        n = row['size']
        a, sec = sym['address'], sym['section_index']
        align = 2 if sym['isa'] == 'thumb' else 4
        if n % align or a + n > min(1 << 32, inv.sections[sec]['address'] + inv.sections[sec]['size']):
            fail('ADMISSION_SUPPLEMENT_RANGE')
        if any(other != key for other in index.overlaps(sec, a, a+n)):
            fail('ADMISSION_SUPPLEMENT_OVERLAP')
        ranges.append((a, a+n))
        rows[key] = dict(sym, effective_size=n, extent_evidence=row['evidence'])
    _disjoint(ranges, 'ADMISSION_SUPPLEMENT_OVERLAP')
    _admit_aliases(snapshot, actual, rows, index)
    return rows

def _admit_aliases(snapshot, actual, rows, index):
    names = {(r['section_index'], r['raw_value'], r['name']) for r in actual.values()}
    names.update((r['section_index'], r['raw_value'], r['name']) for r in rows.values())
    aliases = {('aliases', r['id']): r for r in snapshot.get('aliases', ())}
    # Iterative dependency walk: no recursion or arbitrary row-order requirement.
    for key in aliases:
        chain = []
        current = key
        while current not in rows:
            chain.append(current)
            current = reference_key(aliases[current]['target_id'], allowed=SYMBOL)
        for k in reversed(chain):
            row = aliases[k]
            _fields(row, 'id target_id name raw_value size binding visibility evidence')
            _name_binding(row)
            if not _evidence(row['evidence']):
                fail('ADMISSION_EVIDENCE_REQUIRED')
            target = reference_key(row['target_id'], allowed=SYMBOL)
            sym = rows[target]
            if not sym['size'] or row['size'] != sym['size'] or row['raw_value'] != sym['raw_value']:
                fail('ADMISSION_ALIAS_EXTENT')
            sec, a, b, _ = _span(sym, target)
            name = sec, sym['raw_value'], row['name']
            if name in names:
                fail('ADMISSION_ALIAS_NAME_COLLISION')
            for other in index.overlaps(sec, a, b):
                r = actual[other] if other in actual else rows[other]
                kind = 'function' if r['kind'] == 2 else 'object' if r['kind'] == 1 else r['kind']
                if (r['raw_value'], r['size'], kind) != (sym['raw_value'], sym['size'], sym['kind']):
                    fail('ADMISSION_ALIAS_OVERLAP')
            names.add(name)
            # Alias does not acquire the target's physical symbol row identity.
            fields = ('kind', 'isa', 'address', 'section_index', 'segment_index', 'section_name', 'file_offset', 'effective_size')
            rows[k] = dict(row, **{f: sym[f] for f in fields})

def _bindings(snapshot, rows, inv):
    functions, objects, publics = [], [], []
    typed = {r['function_id']: r for r in snapshot.get('typed_entry_only', ())}
    used = set()
    addresses = Counter(r['address'] for r in rows.values() if r['kind'] == 'function')
    for row in snapshot.get('functions', ()):
        if row.get('state') == HOLD:
            continue
        if row.get('state') != COMPLETE:
            fail('ADMISSION_FUNCTION_STATE')
        if row.get('declaration_only') is True:
            if 'symbol' in row:
                fail('ADMISSION_DECLARATION_SYMBOL')
            continue
        key = reference_key(row.get('symbol'), allowed=CONCRETE)
        sym = rows[key]
        if sym['kind'] != 'function':
            fail('ADMISSION_FUNCTION_SYMBOL_KIND')
        contract = typed.pop(row['id'], None)
        if sym['effective_size'] is None:
            if (contract is None or key[0] != 'recovered_symbols' or addresses[sym['address']] != 1 or
                    set(contract) != {'function_id', 'symbol_id', 'evidence'} or
                    reference_key(contract['symbol_id'], allowed=CONCRETE) != key or not _evidence(contract['evidence'])):
                fail('ADMISSION_TYPED_ENTRY_CONTRACT')
        elif contract is not None:
            fail('ADMISSION_TYPED_ENTRY_EXTENT')
        if key in used:
            fail('ADMISSION_DUPLICATE_FUNCTION_SYMBOL')
        used.add(key)
        functions.append((('functions', row['id']), key))
    if typed:
        fail('ADMISSION_TYPED_ENTRY_COVERAGE')
    spans = [(rows[k]['address'], rows[k]['address'] + (rows[k]['effective_size'] or 1)) for _, k in functions]
    _disjoint(spans, 'ADMISSION_TYPED_FUNCTION_OVERLAP')
    for row in snapshot.get('objects', ()):
        key = reference_key(row.get('symbol'), allowed=CONCRETE)
        if rows[key]['kind'] != 'object' or not rows[key]['size'] or key in used:
            fail('ADMISSION_OBJECT_SYMBOL')
        used.add(key)
        objects.append((('objects', row['id']), key))
    _disjoint([(rows[k]['address'], rows[k]['address'] + rows[k]['size']) for _, k in objects], 'ADMISSION_OBJECT_OVERLAP')
    public_keys = set()
    for row in snapshot.get('publics', ()):
        key = reference_key(row.get('symbol'), allowed=SYMBOL)
        if key in public_keys:
            fail('ADMISSION_DUPLICATE_PUBLIC_SYMBOL')
        public_keys.add(key)
        publics.append((('publics', row['id']), key))
    entries, held = [], []
    for row in snapshot.get('entry_identities', ()):
        _fields(row, 'symbol_id symbol_ref name entry_address isa section_index section_vma source_sha256 semantic_policy address_attribute')
        key = reference_key(row['symbol_ref'], allowed=CONCRETE)
        s = rows[key]
        expected = dict(name=s['name'], entry_address=s['address'], isa=s['isa'], section_index=s['section_index'],
                        section_vma=inv.sections[s['section_index']]['address'], source_sha256=inv.sha256)
        if canonical_utf8(expected) != canonical_utf8({k: row[k] for k in expected}) or s['kind'] != 'function' or s['size'] or s['effective_size'] or key in used:
            fail('ADMISSION_ENTRY_IDENTITY')
        if row['semantic_policy'] != 'identity_only_noncertifying' or row['address_attribute'] not in ('entry_pc', 'low_pc'):
            fail('ADMISSION_ENTRY_POLICY')
        if addresses[s['address']] != 1:
            held.append(key)
        else:
            entries.append((key, row['address_attribute']))
    return tuple(functions), tuple(objects), tuple(publics), tuple(entries), tuple(held)

def admit(model):
    """Read-only source/symbol plan from a sealed model, independent of gates.

    Uses verified low-level ELF primitives, not either historical preflight.
    A model with no declarations may be a valid symbol-only catalog (no CU).
    """
    return _admit(model, model.snapshot())

def _admit(model, snapshot):
    revision = snapshot['manifest']['payload_sha256']
    if len(snapshot.get('units', ())) != 1 and any(snapshot.get(k) for k in ('types', 'functions', 'objects', 'namespaces')):
        fail('ADMISSION_SINGLE_UNIT_REQUIRED')
    check_snapshot(snapshot, require_resolved=True)
    try:
        inv = inspect(model._source_path, expected_sha256=snapshot['source']['sha256'])
        summary = inv.summary()
        if canonical_utf8({k: summary[k] for k in SOURCE_KEYS}) != canonical_utf8(snapshot['source']):
            fail('ADMISSION_SOURCE_PIN')
        physical = _originals(inv, model._source_path)
        rows = _admit_symbols(snapshot, inv, physical)
        bindings = _bindings(snapshot, rows, inv)
        explicit = next((option for option in snapshot.get('options', ()) if option['id'] == 'gnu_build_id'), None)
        if explicit is None:
            notes, build_id_status = discover(model._source_path, inv)
        else:
            notes, _ = preserve(model._source_path, inv, explicit['value'])
            build_id_status = 'SOURCE_VERIFIED'
    except (ElfError, DwarfMetadataError, OSError) as exc:
        raise DwarfModelError('DWARF_MODEL_ADMISSION_SOURCE: ' + str(exc)) from exc
    if model.revision() != revision:
        fail('ADMISSION_REVISION_DRIFT')
    return SymbolPlan(inv.sha256, revision, tuple((key, canonical_utf8(row)) for key, row in sorted(rows.items())),
                      *bindings, tuple(sorted(notes.items())), build_id_status)

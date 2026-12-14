"""Canonical ARM32 primary virtual-table admission, without native emission.

Only the qualified two-word zero header and ABS32/zero-addend slot form is
accepted. An absent overlay makes no physical table claim. Section relocation
evidence is not a general dynamic-linker or C++ ABI implementation.
"""
from bisect import bisect_left
from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256
import json
from struct import iter_unpack

from workbench.elf import inspect, ElfError
from workbench.metadata_primitives import canonical_utf8
from .contract import fail, reference_key, DwarfModelError
from .projection import partition_row
from .refinement import COMPLETE, HOLD
from .semantic_admission import _admit_semantics, _Signatures
from .type_admission import _evidence, _name, _target

@dataclass(frozen=True)
class AdmissionPlan:
    semantics: object
    virtual_tables: tuple
    full_tables: tuple

    @property
    def revision(self):
        return self.semantics.revision

    def table_rows(self):
        return tuple(json.loads(raw) for raw in self.virtual_tables)

    def full_table_rows(self):
        return tuple(json.loads(raw) for raw in self.full_tables)

def _need(ok, code, ident):
    if not ok:
        fail('VIRTUAL_ADMISSION_' + code + ':' + ident)

def _read(stream, offset, size, ident):
    stream.seek(offset)
    raw = stream.read(size)
    _need(len(raw) == size, 'TRUNCATED', ident)
    return raw

def _loaded(inv, sec):
    return any(s['type'] == 1 and s['vaddr'] <= sec['address'] and
               sec['address'] + sec['size'] <= s['vaddr'] + s['file_size'] and
               sec['offset'] - s['offset'] == sec['address'] - s['vaddr']
               for s in inv.segments)

def _relocations(inv, stream, spans):
    """Bind REL tables to PT_DYNAMIC; retain only entries touching claimed spans."""
    dynamic = [s for s in inv.segments if s['type'] == 2]
    _need(len(dynamic) == 1, 'DYNAMIC_SEGMENT', 'elf')
    d = dynamic[0]
    _need(8 <= d['file_size'] <= 1024*1024 and d['file_size'] % 8 == 0 and _loaded(inv, dict(address=d['vaddr'], size=d['file_size'], offset=d['offset'])), 'DYNAMIC_GEOMETRY', 'elf')
    tags = {}
    relevant = {2, 6, 7, 8, 9, 11, 17, 18, 19, 20, 23, 35, 36, 37, 0x6000000f, 0x60000010, 0x60000011, 0x60000012, 0x6fffe000, 0x6fffe001, 0x6fffe003}
    for tag, value in iter_unpack('<II', _read(stream, d['offset'], d['file_size'], 'dynamic')):
        if tag == 0:
            break
        if tag in relevant:
            _need(tag not in tags, 'DYNAMIC_DUPLICATE', 'elf')
            tags[tag] = value
    else:
        fail('VIRTUAL_ADMISSION_DYNAMIC_TERMINATOR:elf')
    _need(not set(tags) & (relevant - {2, 6, 11, 17, 18, 19, 20, 23}), 'RELOCATION_ENCODING', 'dynamic')
    _need({6, 11, 17, 18, 19} <= set(tags) and tags[11] == 16 and tags[19] == 8 and tags[18] > 0, 'DYNAMIC_REL', 'elf')
    expected = {(tags[17], tags[18]): 'main'}
    if {2, 20, 23} & set(tags):
        _need({2, 20, 23} <= set(tags) and tags[20] == 17 and tags[2] > 0 and (tags[23], tags[2]) not in expected, 'DYNAMIC_PLT', 'elf')
        expected[tags[23], tags[2]] = 'plt'
    # Only claimed table ranges need an index. Avoid storing unrelated PLT/
    # data relocations; each supported slot is one 32-bit word.
    spans = sorted(spans)
    starts = [a for a, _ in spans]
    ends = []
    high = 0
    for _, end in spans:
        high = max(high, end)
        ends.append(high)
    rows = defaultdict(list)
    total = 0
    for sec in inv.sections:
        if not sec['flags'] & 2:
            continue
        kind = sec['type']
        _need(kind not in (4, 19, 0x60000001, 0x60000002, 0x6fffff00), 'RELOCATION_ENCODING', sec['name'])
        if kind != 9:
            continue
        link = sec['link']
        total += sec['size']
        _need(sec['entry_size'] == 8 and sec['size'] % 8 == 0 and total <= 64 * 1024 * 1024 and 0 < link < len(inv.sections), 'REL_SECTION', sec['name'])
        symtab = inv.sections[link]
        _need(symtab['type'] == 11 and symtab['address'] == tags[6] and _loaded(inv, symtab) and _loaded(inv, sec), 'REL_LINK', sec['name'])
        role = expected.pop((sec['address'], sec['size']), None)
        _need(role is not None, 'REL_DYNAMIC_BINDING', sec['name'])
        raw = _read(stream, sec['offset'], sec['size'], sec['name'])
        for addr, info in iter_unpack('<II', raw):
            i = bisect_left(starts, addr + 4) - 1
            if i >= 0 and ends[i] > addr:
                # No valid table slot can have multiple relocation entries.
                _need(len(rows[addr]) < 2, 'DUPLICATE_RELOCATION', sec['name'])
                rows[addr].append((link, info >> 8, info & 255, sec['index'], role))
    _need(not expected, 'REL_DYNAMIC_COVERAGE', 'elf')
    return rows, sorted(rows)

def _plain_struct(row):
    return row.get('kind') == 'struct' and not row.get('bases') and 'vfptr' not in row

def _public_word(field, offset):
    return field.get('offset') == offset and field.get('access') == 'public' and 'bit_size' not in field and not field.get('anonymous_member')

def _table_rows(snapshot, semantic, inv, stream, types, signatures):
    symbols = semantic.declarations.symbols.symbol_rows()
    funcs = {r['id']: r for r in snapshot.get('functions', ()) if r['state'] == COMPLETE}
    bindings = {r[0]: (r[2], r[3]) for r in semantic.functions}
    owner_methods = defaultdict(set)
    names = defaultdict(set)
    for f in funcs.values():
        if f.get('owner') is not None:
            owner = _target(f['owner'])
            names[owner].add(f['name'])
            if f.get('method', {}).get('virtuality') == 'virtual':
                owner_methods[owner].add(f['id'])
    for key, parent, name, _ in semantic.scopes:
        if parent is not None and parent[0] == 'types' and name is not None:
            names[parent[1]].add(name)
    spans = []
    for row in snapshot.get('vtables', ()):
        sym = symbols[reference_key(row['symbol_id'], allowed={'original_symbols'})]
        # Only well-bounded claimed table objects contribute to the index.
        _need(sym['kind'] == 'object' and 12 <= sym['size'] <= 4104, 'TABLE_SYMBOL', row['owner'])
        spans.append((sym['address'], sym['address'] + sym['size']))
    reloc, addresses = _relocations(inv, stream, spans) if spans else ({}, [])
    result = {}
    used_symbols, used_types = set(), set()
    for row in snapshot.get('vtables', ()):
        owner = row['owner']
        _need(snapshot['policy']['language'] == 'c++' and set(row) == {'owner', 'name', 'table_type', 'pointer_type', 'symbol_id', 'address_point_offset', 'slots', 'evidence'} and _name(row.get('name')) and _evidence(row.get('evidence')), 'TABLE_CONTRACT', owner)
        tid, pid = _target(row['table_type']), _target(row['pointer_type'])
        o, t, p = (types.get(k, {}) for k in (owner, tid, pid))
        _need(o.get('kind') in ('class', 'struct') and not o.get('bases') and o.get('vfptr', {}).get('offset') == 0, 'PRIMARY_OWNER', owner)
        _need(row['name'] not in names[owner] | {f.get('name') for f in o['fields']}, 'VFPTR_NAME', owner)
        _need(owner != tid and _plain_struct(t) and tid not in used_types, 'TABLE_TYPE', owner)
        _need(p.get('kind') == 'pointer' and p.get('size') == 4 and p.get('target') == row['table_type'], 'POINTER_TYPE', owner)
        slots = row['slots']
        offset = row['address_point_offset']
        _need(type(offset) is int and offset == 8, 'ADDRESS_POINT', owner)
        _need(type(slots) is list and 0 < len(slots) <= 1024 and len(slots) == len(t['fields']) and t['size'] == 4 * len(slots), 'TABLE_SIZE', owner)
        sk = reference_key(row['symbol_id'], allowed={'original_symbols'})
        sym = symbols[sk]
        _need(sk not in used_symbols and sym['kind'] == 'object' and sym['table'] == '.dynsym' and sym['name'].startswith('_ZTV') and sym['size'] == offset + t['size'] and sym['file_offset'] is not None and sym['address'] % 4 == 0, 'TABLE_SYMBOL', owner)
        sec = inv.sections[sym['section_index']]
        _need(sec['type'] == 1 and not sec['flags'] & 4, 'TABLE_STORAGE', owner)
        data = _read(stream, sym['file_offset'], sym['size'], owner)
        _need(not any(data), 'HEADER_OR_ADDEND', owner)
        start = sym['address']
        point = start + offset
        end = start + sym['size']
        actual = addresses[bisect_left(addresses, max(0, start - 3)):bisect_left(addresses, end)]
        _need(actual == list(range(point, end, 4)), 'RELOCATION_COVERAGE', owner)
        decoded, seen = [], set()
        for i, (slot, field) in enumerate(zip(slots, sorted(t['fields'], key=lambda f: f['offset']))):
            _need(type(slot) is dict and set(slot) == {'method', 'evidence'} and _evidence(slot.get('evidence')), 'SLOT_CONTRACT', owner)
            mid = reference_key(slot['method'], allowed={'functions'})[1]
            f = funcs.get(mid, {})
            m = f.get('method', {})
            _need(mid in owner_methods[owner] and mid not in seen and m.get('vtable_slot') == i and not f.get('declaration_only', False), 'SLOT_METHOD', owner)
            _need(_public_word(field, i * 4), 'SLOT_LAYOUT', owner)
            fp = types.get(_target(field['type']), {})
            call = types.get(_target(fp['target']), {}) if fp.get('kind') == 'pointer' and fp.get('target') else {}
            proto, target_key = bindings[mid]
            expected = [m['this_type']] + [a['type'] for a in f['parameters']]
            _need(fp.get('kind') == 'pointer' and fp.get('size') == 4 and call.get('kind') == 'subroutine' and proto in ('fixed', 'variadic') and call['variadic'] == (proto == 'variadic') and signatures.key(call['return_type']) == signatures.key(f['return_type']) and [signatures.key(a, True) for a in call['parameters']] == [signatures.key(a, True) for a in expected], 'SLOT_SIGNATURE', owner)
            addr = point + 4*i
            target = symbols[target_key]
            entries = reloc[addr]
            _need(target_key[0] == 'original_symbols' and target['table'] == '.dynsym' and len(entries) == 1 and entries[0][4] == 'main' and entries[0][:3] == (target['table_section_index'], target['symbol_index'], 2), 'SLOT_RELOCATION', owner)
            seen.add(mid)
            decoded.append(dict(index=i, offset=i*4, method=slot['method'], type=field['type'], field=field['name'], address=addr, target_symbol=f['symbol'], target_raw_value=target['raw_value'], relocation_section=entries[0][3], evidence=slot['evidence']))
        _need(seen == owner_methods[owner], 'METHOD_COVERAGE', owner)
        used_symbols.add(sk)
        used_types.add(tid)
        result[owner] = dict(row, address_point=point, address=start, size=sym['size'], table_bytes_sha256=sha256(data).hexdigest(), slots=decoded)
    return result

def _full_rows(snapshot, semantic, types, tables, signatures):
    objects = {r['id']: r for r in snapshot.get('objects', ())}
    reserved = set(tables) | {_target(t[k]) for t in tables.values() for k in ('table_type', 'pointer_type')}
    used, used_objects, result = set(), set(), []
    for row in snapshot.get('full_vtables', ()):
        owner = row['owner']
        _need(set(row) == {'owner', 'object_id', 'full_type', 'evidence'} and _evidence(row.get('evidence')) and owner in tables, 'FULL_CONTRACT', owner)
        t = tables[owner]
        oid = reference_key(row['object_id'], allowed={'objects'})[1]
        tid = _target(row['full_type'])
        obj, full = objects[oid], types.get(tid, {})
        _need(oid not in used_objects and obj['symbol'] == t['symbol_id'] and obj['type'] == row['full_type'] and obj['namespace'] is None, 'FULL_OBJECT', owner)
        _need(tid not in reserved | used and _plain_struct(full) and full['size'] == t['size'], 'FULL_TYPE', owner)
        fields = sorted(full['fields'], key=lambda f: f['offset'])
        _need(len(fields) == len(t['slots']) + 2 and all(_public_word(f, 4*i) for i, f in enumerate(fields)), 'FULL_LAYOUT', owner)
        off, rtti = (types[_target(f['type'])] for f in fields[:2])
        _need(off.get('kind') == 'base' and off.get('encoding') == 'signed' and off.get('size') == 4, 'OFFSET_TYPE', owner)
        _need(rtti.get('kind') == 'pointer' and rtti.get('size') == 4 and rtti.get('target', False) is None, 'RTTI_TYPE', owner)
        for field, slot in zip(fields[2:], t['slots']):
            _need(signatures.key(field['type']) == signatures.key(slot['type']), 'FULL_SLOT', owner)
        used.add(tid)
        used_objects.add(oid)
        result.append(dict(row, symbol_id=t['symbol_id'], address=t['address'], size=t['size'], address_point=t['address_point'], header=[dict(name=f['name'], type=f['type'], offset=f['offset'], value=0) for f in fields[:2]], slots=[dict(s, offset=8+s['offset'], field=f['name'], type=f['type']) for f,s in zip(fields[2:],t['slots'])]))
    return result

def admit_model(model):
    """Complete non-emitting admission for the currently supported contracts."""
    return _admit_model(model, model.snapshot())

def _admit_model(model, snapshot):
    semantic = _admit_semantics(model, snapshot)
    _need(snapshot['manifest']['payload_sha256'] == semantic.revision, 'REVISION_DRIFT', 'model')
    tables, full = {}, []
    if snapshot.get('vtables') or snapshot.get('full_vtables'):
        types = {r['id']: partition_row('types', r)[0] for r in snapshot.get('types', ()) if r['state'] == COMPLETE}
        signatures = _Signatures({r['id']: partition_row('types', r)[0] for r in snapshot.get('types', ()) if r['state'] != HOLD})
        try:
            inv = inspect(model._source_path, expected_sha256=semantic.declarations.symbols.source_sha256)
            with model._source_path.open('rb') as stream:
                tables = _table_rows(snapshot, semantic, inv, stream, types, signatures)
            full = _full_rows(snapshot, semantic, types, tables, signatures)
        except (ElfError, OSError) as exc:
            raise DwarfModelError('DWARF_MODEL_VIRTUAL_ADMISSION_SOURCE: ' + str(exc)) from exc
    _need(model.revision() == semantic.revision, 'REVISION_DRIFT', 'model')
    return AdmissionPlan(semantic, tuple(canonical_utf8(t) for t in tables.values()), tuple(canonical_utf8(t) for t in full))

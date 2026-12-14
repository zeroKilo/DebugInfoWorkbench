"""Bounded source-bound symbol validation; no legacy preflight or native allocation."""
import hashlib

from workbench.errors import PdbError
from workbench.pe import PE
from .validate_types import validate_type_graph, COMPLETE, FORWARD, ACCESS, keys, text, number, rows, evidence

U32 = 0xffffffff
MAX_MODULES = 256
MAX_ADDRESSED_ROWS = 262144

def reject(code, path):
    raise PdbError(f'PDB_SYMBOL_VALIDATION_{code}: {path}')

def name(value, path, *, public=False):
    value = text(value, path)
    if (public and len(value.encode('utf-8')) > 4096) or (not public and len(value) > 2048):
        reject('NAME_BUDGET', path)
    return value

class SourceRanges:
    def __init__(self, pe):
        self.pe = pe

    def locate(self, rva, length, path, *, executable=False):
        number(rva, 1, U32, path)
        number(length, 1, U32, path)
        if rva + length > U32:
            reject('RANGE_OVERFLOW', path)
        # Reject ambiguity even if only one of the overlapping sections is executable.
        matches = [(i, s) for i, s in enumerate(self.pe.sections, 1)
                   if s['rva'] <= rva < s['rva'] + s['raw_size']]
        if len(matches) != 1:
            reject('RVA_NOT_UNIQUE', path)
        seg, sec = matches[0]
        offset = rva - sec['rva']
        start = sec['offset'] + offset
        if offset + length > sec['raw_size'] or start + length > self.pe.file_size:
            reject('RANGE_NOT_FILE_BACKED', path)
        if executable and not sec['characteristics'] & 0x20000000:
            reject('NOT_EXECUTABLE', path)
        if any(i != seg and s['raw_size'] and s['rva'] < rva + length and rva < s['rva'] + s['raw_size']
               for i, s in enumerate(self.pe.sections, 1)):
            reject('RANGE_AMBIGUOUS', path)
        return {'segment': seg, 'offset': offset, 'file_offset': start}

def verify_code(handle, pin, location, length, path):
    if type(pin) is not str or len(pin) != 64 or any(c not in '0123456789abcdef' for c in pin):
        reject('CODE_PIN', path)
    handle.seek(location['file_offset'])
    digest = hashlib.sha256()
    remaining = length
    while remaining:
        data = handle.read(min(remaining, 1 << 20))
        if not data:
            reject('CODE_BYTES', path)
        remaining -= len(data)
        digest.update(data)
    if digest.hexdigest() != pin:
        reject('CODE_BYTES', path)

def type_key(expr):
    """Normalize common equivalent semantic spellings, not all native type aliases."""
    if 'builtin' in expr or 'identity' in expr:
        leaf = ('builtin', expr['builtin']) if 'builtin' in expr else ('identity', expr['identity'])
        if expr.get('indirection') == 'pointer':
            leaf = ('pointer', leaf)
        return leaf
    if 'pointer' in expr:
        result = ('pointer', type_key(expr['pointer']))
        return ('modifier', result, True, False) if expr.get('pointer_const') else result
    if 'reference' in expr:
        return ('reference', type_key(expr['reference']), expr.get('rvalue', False))
    if 'modifier' in expr:
        return ('modifier', type_key(expr['modifier']), expr.get('const', False), expr.get('volatile', False))
    if 'callable' in expr:
        return ('callable', expr['callable'])
    reject('SIGNATURE_EXPRESSION', 'overload')

def check_method(row, owner_rows, ptr, overloads, slots, field_names, vfptrs):
    path = 'functions.' + row['id']
    method = row['method']
    keys(method, ('owner_identity', 'is_static', 'this_const', 'this_adjust', 'calling_convention'),
         ('declaration', 'receiver_only_evidence', 'forward_static_evidence'), path)
    ident = text(method['owner_identity'], path)
    owner = owner_rows.get(ident)
    if owner is None or owner['kind'] == 'union' or owner['decision'] not in (COMPLETE, FORWARD):
        reject('METHOD_OWNER', path)
    static, const = method['is_static'], method['this_const']
    if type(static) is not bool or type(const) is not bool or static and const:
        reject('METHOD_FLAGS', path)
    number(method['this_adjust'], 0, 0, path)
    conv = 'near_c' if ptr == 8 else 'cdecl' if static else 'thiscall'
    if method['calling_convention'] != conv or row.get('calling_convention', conv) != conv:
        reject('CALL_CONVENTION', path)
    forward = owner['decision'] == FORWARD
    evidence_keys = set(method) & {'receiver_only_evidence', 'forward_static_evidence'}
    if ptr == 8 and forward:
        expected = 'forward_static_evidence' if static else 'receiver_only_evidence'
        if evidence_keys != {expected} or 'declaration' in method:
            reject('FORWARD_METHOD_EVIDENCE', path)
        evidence(method[expected], path)
    elif evidence_keys:
        reject('FORWARD_METHOD_EVIDENCE', path)
    if 'declaration' in method:
        if ptr == 4 or forward:
            reject('METHOD_DECLARATION_UNQUALIFIED', path)
        decl = method['declaration']
        keys(decl, ('name', 'access', 'evidence'), ('method_kind', 'vfptr_offset', 'vftable_offset_bytes', 'virtual_slot_evidence'), path)
        display = name(decl['name'], path, public=True)
        evidence(decl['evidence'], path)
        if decl['access'] not in ACCESS or display in field_names[ident]:
            reject('METHOD_DECLARATION', path)
        # Do not overload by return type alone or by static versus instance.
        base = (ident, display, tuple(type_key(p) for p in row['parameters']), bool(row.get('variadic')))
        variants = overloads.setdefault(base, set())
        if (static, const) in variants or static and variants or any(s for s, _ in variants):
            reject('DUPLICATE_OVERLOAD', path)
        variants.add((static, const))
        kind = decl.get('method_kind', 'vanilla')
        virtual_keys = {'vfptr_offset', 'vftable_offset_bytes', 'virtual_slot_evidence'}
        if kind == 'vanilla':
            if virtual_keys & decl.keys():
                reject('NONVIRTUAL_SLOT', path)
        elif kind in ('introducing_virtual', 'pure_introducing_virtual'):
            if static or row.get('variadic') or not virtual_keys <= decl.keys():
                reject('VIRTUAL_SLOT', path)
            offset = number(decl['vfptr_offset'], 0, owner['size'] - ptr, path)
            slot = number(decl['vftable_offset_bytes'], 0, 65528, path)
            evidence(decl['virtual_slot_evidence'], path)
            if slot % ptr or offset not in vfptrs[ident] or (ident, offset, slot) in slots:
                reject('VIRTUAL_SLOT', path)
            slots.add((ident, offset, slot))
        else:
            reject('METHOD_KIND', path)
    return {'owner_identity': ident, 'is_static': static, 'this_const': const,
            'forward_owner': forward, 'calling_convention': conv}

def validate_symbols(model):
    """Run type and addressed-symbol checks against the same pinned revision.

    This is still partial admission. No indices, physical records or files.
    x64 overlaps are reported (historically accepted); x86 overlaps reject.
    """
    doc = model.snapshot()
    report = validate_type_graph(model)
    if report['revision'] != doc['manifest']['payload_sha256']:
        reject('REVISION_DRIFT', 'model')
    ptr = report['pointer_size']
    pe = PE(model._source)
    ranges = SourceRanges(pe)
    if len(doc.get('modules', [])) > MAX_MODULES or any(len(doc.get(k, [])) > MAX_ADDRESSED_ROWS for k in ('functions', 'publics')):
        reject('ROW_BUDGET', 'model')
    modules = {}
    for row in doc.get('modules', []):
        path = 'modules.' + row['id']
        keys(row, ('id', 'name', 'evidence'), (), path)
        modules[row['id']] = name(row['name'], path)
        evidence(row['evidence'], path)
    owners = {r['id']: r for r in doc.get('types', [])}
    field_names = {i: {f['name'] for f in r['fields']} for i, r in owners.items()}
    vfptrs = {i: {f['offset'] for f in r['fields'] if f['type'] == {'pointer': {'builtin': 'void'}} and 'bitfield' not in f} for i, r in owners.items()}
    functions, methods, publics = {}, {}, {}
    overloads, slots, spans = {}, set(), []
    pins = 0
    with pe.path.open('rb') as handle:
        for row in doc.get('functions', []):
            ident = row['id']; path = 'functions.' + ident
            keys(row, ('id', 'name', 'rva', 'length', 'module_id', 'return_type', 'parameters', 'evidence'),
                 ('method', 'variadic', 'variadic_evidence', 'calling_convention', 'signature_evidence', 'code_sha256'), path)
            name(row['name'], path); evidence(row['evidence'], path)
            if text(row['module_id'], path) not in modules:
                reject('UNKNOWN_MODULE', path)
            args = rows(row['parameters'], path)
            if len(args) > 65535:
                reject('ARGUMENT_BUDGET', path)
            if 'variadic' in row or 'variadic_evidence' in row:
                if ptr != 8 or row.get('variadic') is not True or not 1 <= len(args) <= 4096:
                    reject('VARIADIC', path)
                evidence(row.get('variadic_evidence'), path)
            if ptr == 4 and not {'calling_convention', 'signature_evidence', 'code_sha256'} <= row.keys():
                reject('X86_PROVENANCE', path)
            if 'signature_evidence' in row:
                evidence(row['signature_evidence'], path)
            length = number(row['length'], 1, 0x100000 if ptr == 4 else U32, path)
            loc = ranges.locate(row['rva'], length, path, executable=True)
            if 'code_sha256' in row:
                verify_code(handle, row['code_sha256'], loc, length, path)
                pins += 1
            if 'method' in row:
                methods[ident] = check_method(row, owners, ptr, overloads, slots, field_names, vfptrs)
                conv = methods[ident]['calling_convention']
            else:
                conv = row.get('calling_convention', 'near_c')
                if conv not in (('near_c',) if ptr == 8 else ('cdecl', 'stdcall', 'fastcall')):
                    reject('CALL_CONVENTION', path)
            functions[ident] = {**loc, 'rva': row['rva'], 'length': length, 'module_id': row['module_id'], 'calling_convention': conv}
            spans.append((row['rva'], row['rva'] + length, ident))
    overlap = []
    frontier = 0
    for start, end, ident in sorted(spans):
        if start < frontier:
            if ptr == 4:
                reject('FUNCTION_OVERLAP', ident)
            overlap.append(ident)
        frontier = max(frontier, end)
    physical, linked = set(), set()
    for row in doc.get('publics', []):
        ident = row['id']; path = 'publics.' + ident
        keys(row, ('id', 'name', 'rva', 'flags', 'evidence'), ('function_id',), path)
        label = name(row['name'], path, public=True)
        evidence(row['evidence'], path)
        flags = number(row['flags'], 0, 3, path)
        loc = ranges.locate(row['rva'], 1, path, executable=bool(flags & 3))
        link = row.get('function_id')
        if link is not None:
            if type(link) is not str or link not in functions or functions[link]['rva'] != row['rva'] or not flags & 2:
                reject('PUBLIC_FUNCTION_LINK', path)
            linked.add(link)
        key = (label, loc['segment'], loc['offset'], flags)
        if key in physical:
            reject('DUPLICATE_PUBLIC', path)
        physical.add(key)
        publics[ident] = {**loc, 'flags': flags, 'function_id': link}
    # Keep the qualified typed-function projection; independent function
    # publics do not require a fabricated procedure or module.
    if ptr == 4 and (len(modules) > 1 or len(functions) > 256
                     or sum(r['function_id'] is not None for r in publics.values()) != len(functions)
                     or linked != functions.keys()
                     or any(r['flags'] != 2 for r in publics.values()) or len({r['name'] for r in doc.get('publics', [])}) != len(publics)):
        reject('X86_PUBLIC_PROJECTION_UNQUALIFIED', 'publics')
    callable_ids = {r['id'] for r in doc.get('callable_types', [])}
    callable_users = {i: [] for i in sorted(callable_ids)}
    for owner, info in sorted({**report['layouts'], **report['signatures']}.items()):
        for ref in info['references']:
            if ref in callable_ids:
                callable_users[ref].append(owner)
    if model.revision() != report['revision']:
        reject('REVISION_DRIFT', 'model')
    return {**report, 'status': 'TYPE_AND_SYMBOL_GRAPH_CHECKED_ONLY', 'modules': modules,
            'functions': functions, 'methods': methods, 'publics': publics, 'verified_code_pins': pins,
            'overlapping_function_starts': overlap, 'callable_users': callable_users,
            'pending': ['complete native expression role restrictions', 'native callable allocation',
                        'x64 overlapping extent policy', 'IPI and extension admission', 'native allocation and serialization',
                        'final capacity and evidence budgets']}

"""Shared x86/x64 standalone TPI allocation, not a complete PDB producer.

Consumes consolidated admission; no historical graph builders or schema ladders.
Native stream assembly remains a separate stage.
"""
from dataclasses import dataclass
import hashlib
import json
import struct

from workbench import codeview as cv, editing as enc, procedures as proc
from workbench.errors import PdbError
from .admission import Admission
from .model import _encode
from .wire import _unindexed_type_stream
from .validate_types import COMPLETE, FORWARD, HELD

KINDS = {'struct': cv.LF_STRUCTURE, 'class': cv.LF_CLASS, 'union': cv.LF_UNION}
PRIMITIVES = {**enc.BUILTINS, 'bool': (0x30, 1), 'void': (3, 0),
              **{'cv_32p'+k: (0x400 | i, 4) for k, i in
                 [('void', 3), ('int32', 0x74), ('uint32', 0x75), ('float32', 0x40), ('uint8', 0x69)]}}
FIRST = 0x1000
CALLS = {'near_c':0, 'cdecl':0, 'fastcall':4, 'stdcall':7, 'thiscall':11}


def reject(reason, path):
    raise PdbError(f'PDB_TPI_ALLOCATION_{reason}: {path}')

@dataclass(frozen=True)
class TpiAllocation:
    tpi_bytes: bytes
    _report: bytes

    @property
    def report(self):
        return json.loads(self._report)

def checked_crosswalk(types, report, source_sha256, reject):
    """Both downstream allocators require the same complete TPI identity pins."""
    tr = types.report
    data = report['data']
    if (tr['revision'] != report['revision'] or tr['source_sha256'] != source_sha256
            or tr['pointer_size'] != report['pointer_size']
            or hashlib.sha256(types.tpi_bytes).hexdigest() != tr['tpi_sha256']
            or set(tr['signatures']) != set(report['functions'])
            or set(tr['data_type_indices']) != {k for k,r in data['rows'].items() if r['type'] is not None}
            or set(tr['static_declarations']) != set(data['statics'])):
        reject('TPI_PIN', 'types')
    return tr

class _Allocator:
    def __init__(self, pointer_size, rows):
        self.pointer_size = pointer_size
        self.records = []
        self.interned = {}
        self.identities = {}
        self.widths = {}
        self.callables = {}
        self.signatures = {}
        self.methods = {}
        self.properties = {}
        self.statics = {}
        self.data_types = {}
        for row in rows:
            ident = row['id']
            decision = row['decision']
            idx = None if decision == HELD else self.reserve()
            self.identities[ident] = {'type_index': idx, 'name': row['name'], 'decision': decision}
            self.widths[ident] = (row.get('size') if 'kind' in row else PRIMITIVES[row['underlying']][1]) if decision == COMPLETE else None

    def reserve(self):
        idx = FIRST + len(self.records)
        self.records.append(None)
        return idx

    def put(self, idx, raw):
        if self.records[idx-FIRST] is not None:
            reject('RECORD_ALREADY_SET', hex(idx))
        self.records[idx-FIRST] = raw

    def add(self, raw, *, intern=False):
        if intern and raw in self.interned:
            return self.interned[raw]
        idx = self.reserve()
        self.put(idx, raw)
        if intern:
            self.interned[raw] = idx
        return idx

    def pointer(self, idx, *, mode=0, const=False):
        attr = (self.pointer_size << 13) | (0x0a if self.pointer_size == 4 else 0x0c) | (mode << 5) | (0x400 if const else 0)
        return self.add(enc.encode_record(enc.LF_POINTER, struct.pack('<II', idx, attr)), intern=True)

    def array(self, idx, width, count, index_type='uint32'):
        total = width * count
        raw = enc.encode_record(enc.LF_ARRAY, struct.pack('<II', idx, PRIMITIVES[index_type][0]) + enc.numeric(total) + b'\0')
        return self.add(raw, intern=True), total

    def resolve(self, expr):
        if 'callable' in expr:
            return self.callables[expr['callable']]['type_index'], None
        for op in ('pointer', 'reference', 'modifier', 'array'):
            if op not in expr:
                continue
            idx, width = self.resolve(expr[op])
            if op == 'pointer':
                return self.pointer(idx, const=expr.get('pointer_const', False)), self.pointer_size
            if op == 'reference':
                mode = enc.CV_PTR_MODE_RVREF if expr.get('rvalue') else enc.CV_PTR_MODE_REF
                return self.pointer(idx, mode=mode), self.pointer_size
            if op == 'modifier':
                flags = int(expr.get('const', False)) | (int(expr.get('volatile', False)) << 1)
                raw = enc.encode_record(enc.LF_MODIFIER, struct.pack('<IH', idx, flags))
                return self.add(raw, intern=True), width
            return self.array(idx, width, expr['count'], expr.get('index_type', 'uint32'))
        if 'builtin' in expr:
            idx, width = PRIMITIVES[expr['builtin']]
        else:
            ident = expr['identity']
            idx = self.identities[ident]['type_index']
            width = self.widths[ident]
            if idx is None:
                reject('HELD_IDENTITY', ident)
        if expr.get('indirection') == 'pointer':
            idx, width = self.pointer(idx), self.pointer_size
        if 'array_count' in expr:
            return self.array(idx, width, expr['array_count'])
        return idx, width

    def signature(self, row, convention, options=0):
        ret, _ = self.resolve(row['return_type'])
        args = [self.resolve(p)[0] for p in row['parameters']]
        native_args = args + ([0] if row.get('variadic') else [])
        arg = self.add(enc.encode_record(proc.LF_ARGLIST, struct.pack('<I', len(native_args)) + b''.join(struct.pack('<I', i) for i in native_args)), intern=True)
        method = row.get('method')
        owner = receiver = 0
        if method:
            owner = self.identities[method['owner_identity']]['type_index']
            if not method['is_static']:
                target = owner
                if method['this_const']:
                    target = self.add(enc.encode_record(enc.LF_MODIFIER, struct.pack('<IH', owner, 1)), intern=True)
                receiver = self.pointer(target, const=self.pointer_size == 4)
            kind = proc.LF_MFUNCTION
            body = struct.pack('<IIIBBHIi', ret, owner, receiver, CALLS[convention], options, len(native_args), arg, 0)
        else:
            kind = proc.LF_PROCEDURE
            body = struct.pack('<IBBHI', ret, CALLS[convention], options, len(native_args), arg)
        index = self.add(enc.encode_record(kind, body), intern=True)
        return {'type_index':index, 'leaf':kind, 'return_index':ret, 'argument_indices':args,
                'arglist_index':arg, 'owner_index':owner, 'receiver_index':receiver,
                'calling_convention':convention, 'function_options':options, 'variadic':bool(row.get('variadic'))}

    def method_entries(self, ident):
        groups = self.methods.get(ident, {})
        entries = []
        for name, variants in sorted(groups.items()):
            variants = sorted(variants)
            if len({v[0] for v in variants}) != len(variants):
                reject('DUPLICATE_NATIVE_SIGNATURE', ident+'.'+name)
            def slot_bytes(slot):
                return b'' if slot == -1 else struct.pack('<i', slot)
            if len(variants) == 1:
                sig, attr, slot = variants[0]
                entries.append(struct.pack('<HHI', cv.LF_ONEMETHOD, attr, sig) + slot_bytes(slot) + enc._text(name))
            else:
                raw = b''.join(struct.pack('<HHI', attr, 0, sig) + slot_bytes(slot) for sig, attr, slot in variants)
                idx = self.add(enc.encode_record(cv.LF_METHODLIST, raw), intern=True)
                entries.append(struct.pack('<HHI', cv.LF_METHOD, len(variants), idx) + enc._text(name))
        return entries

    def emit_enum(self, row):
        idx = self.identities[row['id']]['type_index']
        if idx is None:
            return
        base, width = PRIMITIVES[row['underlying']]
        unique = row.get('unique_name')
        forward = row['decision'] == FORWARD
        entries = [] if forward else enc._checked_enum_entries(
            [(v['name'], v['value']) for v in sorted(row['values'], key=lambda v: (v['value'], v['name']))], base, width)
        field = 0 if forward else self.add(enc._fieldlist(entries))
        self.put(idx, enc._enum(row['name'], base, field, len(entries), forward, unique_name=unique, options=0x200 if unique else 0))

    def emit_udt(self, row):
        idx = self.identities[row['id']]['type_index']
        if idx is None:
            return
        kind = KINDS[row['kind']]
        if row['decision'] == FORWARD:
            self.put(idx, enc._structure(row['name'], 0, 0, 0, kind, forward=True))
            return
        entries = []
        for base in row.get('bases', []):
            target = self.identities[base['identity']]['type_index']
            entries.append(struct.pack('<HHI', cv.LF_BCLASS, enc.native_access_bits(base['access']), target) + enc.numeric(base['offset']))
        for member in row['fields']:
            target, _ = self.resolve(member['type'])
            if 'bitfield' in member:
                bits = member['bitfield']
                target = self.add(enc.encode_record(enc.LF_BITFIELD, struct.pack('<IBB', target, bits['length'], bits['position'])), intern=True)
            entries.append(struct.pack('<HHI', cv.LF_MEMBER, enc.native_access_bits(member.get('access', 'public')), target) + enc.numeric(member['offset']) + enc._text(member['name']))
        entries.extend(self.method_entries(row['id']))
        for static in self.statics.get(row['id'], []):
            entries.append(struct.pack('<HHI', 0x150e, enc.native_access_bits(static['access']), static['type_index']) + enc._text(static['name']))
        field = self.add(enc._fieldlist(entries))
        self.put(idx, enc._structure(row['name'], row['size'], field, len(entries), kind, options=self.properties.get(row['id'], 0)))

    def serialize(self):
        if any(r is None for r in self.records):
            reject('UNFILLED_RECORD', 'TPI')
        return _unindexed_type_stream(self.records)


def allocate_types(model, admission):
    """Allocate admitted named types and field expressions; no file output.

    Allocate callable and addressed signatures and method declarations as well.
    Allocate static declarations and qualified native object types as well.
    """
    if not isinstance(admission, Admission):
        reject('ADMISSION_REQUIRED', 'model')
    admission.require_current(model)
    doc, report = admission.snapshot, admission.report
    udts = {r['id']: r for r in doc.get('types', [])}
    enums = {r['id']: r for r in doc.get('enums', [])}
    named = [*sorted(udts.values(), key=lambda r:r['id']), *sorted(enums.values(), key=lambda r:r['id'])]
    if any(r['name'] in PRIMITIVES for r in named if r['decision'] != HELD):
        reject('RESERVED_NAME', 'types/enums')
    allocator = _Allocator(report['pointer_size'], named)
    for r in sorted(enums.values(), key=lambda r:r['id']):
        allocator.emit_enum(r)
    for r in sorted(udts.values(), key=lambda r:r['id']):
        if r['decision'] != COMPLETE:
            allocator.emit_udt(r)
    allocator.properties = {r['id']:r['udt_properties'] for r in doc.get('abi_types', [])}
    for r in sorted(doc.get('callable_types', []), key=lambda r:r['id']):
        allocator.callables[r['id']] = allocator.signature(r, r['calling_convention'])
    for r in sorted(doc.get('functions', []), key=lambda r:r['id']):
        sig = allocator.signature(r, report['functions'][r['id']]['calling_convention'], report['abi']['functions'].get(r['id'], {}).get('function_options', 0))
        allocator.signatures[r['id']] = sig
        method = r.get('method', {})
        if 'declaration' in method:
            d = method['declaration']
            prop = 2 if method['is_static'] else {'vanilla':0, 'introducing_virtual':4, 'pure_introducing_virtual':6}[d.get('method_kind', 'vanilla')]
            attr = enc.native_access_bits(d['access']) | (prop << 2)
            allocator.methods.setdefault(method['owner_identity'], {}).setdefault(d['name'], []).append((sig['type_index'], attr, d.get('vftable_offset_bytes', -1)))
    for ident, row in sorted(report['data']['rows'].items()):
        if row['type'] is not None:
            idx, width = allocator.resolve(row['type'])
            if width != row['extent']:
                reject('DATA_WIDTH', ident)
            allocator.data_types[ident] = idx
    for ident, row in sorted(report['data']['statics'].items(), key=lambda item:(item[1]['owner_id'],item[1]['name'])):
        idx, width = allocator.resolve(row['type'])
        if width != row['extent']:
            reject('STATIC_WIDTH', ident)
        allocator.statics.setdefault(row['owner_id'], []).append({**row,'type_index':idx})
    for ident in report['type_dependency_order']:
        if ident in udts:
            allocator.emit_udt(udts[ident])
    stream = allocator.serialize()
    parsed = cv.parse_tpi(stream)
    if len(parsed['records']) != len(allocator.records):
        reject('RECORD_COUNT', 'TPI')
    by_index = {r.index: r for r in parsed['records']}
    for row in named:
        idx = allocator.identities[row['id']]['type_index']
        if idx is None:
            continue
        record = by_index[idx]
        expected_kind = KINDS[row['kind']] if 'kind' in row else cv.LF_ENUM
        expected_size = (row['size'] if row['decision'] == COMPLETE else 0) if 'kind' in row else None
        if (record.name != row['name'] or record.kind != expected_kind or record.size != expected_size
                or record.forward != (row['decision'] == FORWARD)):
            reject('NAMED_READBACK', row['id'])
        if 'kind' in row and row['decision'] == COMPLETE and struct.unpack_from('<H', record.payload, 2)[0] != allocator.properties.get(row['id'], 0):
            reject('UDT_PROPERTIES_READBACK', row['id'])
        if record.field_list:
            field = by_index[record.field_list]
            members, complete = cv.parse_fieldlist(field.payload)
            if field.kind != enc.LF_FIELDLIST or not complete or len(members) != (len(row['fields'])+len(row.get('bases', []))+len(allocator.methods.get(row['id'], {}))+len(allocator.statics.get(row['id'], [])) if 'kind' in row else len(row['values'])):
                reject('FIELDLIST_READBACK', row['id'])
            static_observed = [(m.name,m.type_index,m.offset,m.attributes) for m in members if m.kind == 0x150e]
            static_expected = [(m['name'],m['type_index'],None,enc.native_access_bits(m['access'])) for m in allocator.statics.get(row['id'], [])]
            if static_observed != static_expected:
                reject('STATIC_DECLARATION_READBACK', row['id'])
            observed = {}
            for m in members:
                if m.kind == cv.LF_ONEMETHOD:
                    slot = m.details['vbase_offset']
                    observed[m.name] = [(m.type_index, m.attributes, -1 if slot is None else slot)]
                elif m.kind == cv.LF_METHOD:
                    leaf = by_index[m.type_index]
                    if leaf.kind != cv.LF_METHODLIST:
                        reject('METHODLIST_READBACK', row['id'])
                    variants = cv.parse_methodlist(leaf.payload)
                    if len(variants) != m.details['overload_count']:
                        reject('METHODLIST_READBACK', row['id'])
                    observed[m.name] = [(v['signature_index'], v['attributes'], -1 if v['vftable_offset_bytes'] is None else v['vftable_offset_bytes']) for v in variants]
            if observed != {k:sorted(v) for k,v in allocator.methods.get(row['id'], {}).items()}:
                reject('METHOD_DECLARATION_READBACK', row['id'])
            predicted = report['native_record_geometry']['fieldlist_bytes'][row['id']]
            if len(allocator.records[field.index-FIRST]) != predicted:
                reject('FIELDLIST_GEOMETRY', row['id'])
    for ident, sig in {**allocator.callables, **allocator.signatures}.items():
        rec = by_index[sig['type_index']]
        native_args = sig['argument_indices'] + ([0] if sig['variadic'] else [])
        tail = (CALLS[sig['calling_convention']], sig['function_options'], len(native_args), sig['arglist_index'])
        expected = (sig['return_index'], sig['owner_index'], sig['receiver_index'], *tail, 0) if sig['owner_index'] else (sig['return_index'], *tail)
        fmt = '<IIIBBHIi' if sig['owner_index'] else '<IBBHI'
        args = by_index[sig['arglist_index']]
        if sig['receiver_index']:
            receiver = by_index[sig['receiver_index']]
            target, attributes = struct.unpack('<II', receiver.payload)
            if receiver.kind != enc.LF_POINTER or attributes != (0x840a if report['pointer_size'] == 4 else 0x1000c):
                reject('RECEIVER_READBACK', ident)
            if target != sig['owner_index']:
                modifier = by_index[target]
                if modifier.kind != enc.LF_MODIFIER or struct.unpack('<IH', modifier.payload[:6]) != (sig['owner_index'], 1):
                    reject('RECEIVER_READBACK', ident)
        if (rec.kind != sig['leaf'] or struct.unpack(fmt, rec.payload) != expected or args.kind != proc.LF_ARGLIST
                or struct.unpack('<'+'I'*(1+len(native_args)), args.payload) != (len(native_args), *native_args)
                or len(allocator.records[args.index-FIRST]) != report['native_record_geometry']['arglist_bytes'][ident]):
            reject('SIGNATURE_READBACK', ident)
    admission.require_current(model)
    result = {'status':'TPI_ALLOCATION_RESEARCH_ONLY', 'authorizes_native_output':False,
              'source_sha256':doc['source_sha256'], 'revision':report['revision'], 'pointer_size':report['pointer_size'],
              'identities':allocator.identities, 'signatures':allocator.signatures, 'callables':allocator.callables, 'data_type_indices':allocator.data_types,
              'static_declarations':{r['id']:r for group in allocator.statics.values() for r in group}, 'record_count':len(allocator.records),
              'tpi_sha256':hashlib.sha256(stream).hexdigest(), 'tpi_size':len(stream),
              'deferred_collections':sorted(k for k in doc if k not in ('types','enums','functions','callable_types','abi_functions','abi_types','static_members','schema','manifest','source_sha256','pdb_identity')),
              'pending':['IPI','native data symbols','indexed streams and full PDB verification']}
    return TpiAllocation(stream, _encode(result))

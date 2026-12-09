"""G2: pin G1 metadata and build a new, standalone CodeView TPI stream.

No MSF/PDB output is produced, and neither old PDB streams nor old TypeIndices
are consulted. The crosswalk binds stable metadata identities to new TPI indices.
This is a candidate-only intermediate stage, not a complete PDB producer.
"""
from dataclasses import dataclass
import hashlib
import struct

from . import codeview, editing, fresh, fresh_metadata, procedures, types
from .errors import PdbError

SCHEMA = 'pe_pdb_workbench.fresh_tpi_plan.v1'


def _fail(code):
    raise PdbError('FRESH_TPI_' + code)


@dataclass(frozen=True)
class TypePlan:
    report: dict
    tpi_bytes: bytes


def build(document, pe_path, *, _static_member=False, _forward_static_member=False, _data_plan=None):
    """Allocate deterministic TPI identities from independently pinned PE facts.

    Reject unavailable types/unsupported grammar before generating type bytes.
    The returned TPI is a raw, hashless intermediate stream and MUST NOT be
    labeled, distributed, or tested as a completed Microsoft .pdb file.
    """
    if _forward_static_member and not _static_member:
        _fail('FORWARD_STATIC_REQUIRES_IPI_STATIC_MODE')
    admission = fresh_metadata.preflight(document, pe_path, _forward_static_member=_forward_static_member)
    return _allocate(document, admission, _static_member=_static_member,
                     _forward_static_member=_forward_static_member, _data_plan=_data_plan)


def _build_admitted(document, pe_path, admission, *, _static_member=False,
                    _forward_static_member=False, _data_plan=None, _abi_plan=None):
    """Private same-call continuation, never a public cached-admission API.

    Callers must have just run the full preflight with the same mode. Recheck
    content pins rather than trust a mutable metadata object or changed PE.
    """
    if _forward_static_member and not _static_member:
        _fail('FORWARD_STATIC_REQUIRES_IPI_STATIC_MODE')
    fresh_metadata._keys(document['manifest'], ('payload_sha256',))
    payload = {k:v for k,v in document.items() if k!='manifest'}
    if (document['manifest']['payload_sha256'] != admission['metadata_sha256'] or
            hashlib.sha256(fresh_metadata.canonical_bytes(payload)).hexdigest() != admission['metadata_sha256']):
        fresh_metadata._fail('MANIFEST_HASH_DRIFT')
    if fresh_metadata.file_sha256(pe_path) != admission['pe_sha256']:
        fresh_metadata._fail('PE_PIN_MISMATCH')
    return _allocate(document, admission, _static_member=_static_member,
                     _forward_static_member=_forward_static_member, _data_plan=_data_plan, _abi_plan=_abi_plan)


def _allocate(document, admission, *, _static_member, _forward_static_member, _data_plan, _abi_plan=None):
    abi_types = _abi_plan["types"] if _abi_plan else {}
    abi_functions = _abi_plan["functions"] if _abi_plan else {}
    if _static_member and document['schema'] not in fresh_metadata.schemas_since(fresh_metadata.SCHEMA_CAPACITY):
        _fail('STATIC_MEMBER_V16_REQUIRED')
    emitted = [r for family in ('types', 'enums') for r in document[family]
               if r['decision'] != 'HOLD']
    by_id = {r['id']: r for r in emitted}
    all_types = {r['id']: r for family in ('types', 'enums') for r in document[family]}
    reserved_names = set(editing.BUILTINS) | {'void', 'bool'}
    if any(r['name'] in reserved_names for r in emitted):
        _fail('RESERVED_CODEVIEW_NAME')

    graph = fresh.FreshTypeGraph()
    crosswalk = {}
    pointer_cache = {}
    array_cache = {}
    expression_cache = {}
    callable_cache = {}
    callable_rows = {r['id']:r for r in document.get('callable_types', [])}
    if _data_plan is not None:
        callable_rows.update(_data_plan['callables'])
    expression_mode = document['schema'] in fresh_metadata.schemas_since(fresh_metadata.SCHEMA_EXPRESSIONS)
    array_mode = document['schema'] in fresh_metadata.schemas_since(fresh_metadata.SCHEMA_ARRAYS)
    rich_method_mode = document['schema'] in fresh_metadata.schemas_since(fresh_metadata.SCHEMA_RICH_METHODS)
    reference_edges = []
    base_edges = []

    # Pre-allocate *all* UDT indices before any pointers or complete definitions.
    # Later complete_forward() replaces only this staged slot, keeping references
    # stable through otherwise cyclic pointer graphs.
    for row in sorted(document['types'], key=lambda x: x['id']):
        if row['decision'] == 'HOLD':
            crosswalk[row['id']] = {'decision': 'HOLD', 'type_index': None,
                                    'name': row['name'], 'family': 'udt'}
        else:
            index = graph.reserve(row['name'], kind=row['kind'])
            crosswalk[row['id']] = {'decision': row['decision'], 'type_index': index,
                                    'name': row['name'], 'family': 'udt'}
    # Enums have no by-value layout dependencies. Emit before UDT completion.
    exact_enum = document['schema'] in fresh_metadata.schemas_since(fresh_metadata.SCHEMA_EXACT_CV_ROLES)
    for row in sorted(document['enums'], key=lambda x: x['id']):
        if row['decision'] == 'HOLD':
            crosswalk[row['id']] = {'decision': 'HOLD', 'type_index': None,
                                    'name': row['name'], 'family': 'enum'}
        else:
            entries = [(e['name'], e['value']) for e in sorted(
                row['values'], key=lambda e: (e['value'], e['name']))]
            index = (graph.enum_forward(row['name'], underlying=row['underlying'],
                                        unique_name=row.get('unique_name'),exact_cv=exact_enum)
                     if row['decision'] == 'EMIT_TRUE_EMPTY_FORWARD' else
                     graph.enum(row['name'], entries, underlying=row['underlying'],
                                unique_name=row.get('unique_name'),exact_cv=exact_enum,
                                explicit_empty_fieldlist=document['schema']==fresh_metadata.SCHEMA_SIGNATURES))
            crosswalk[row['id']] = {'decision': row['decision'], 'type_index': index,
                                    'name': row['name'], 'family': 'enum',
                                    **({'opaque_underlying_evidence': row['opaque_underlying_evidence']}
                                       if 'opaque_underlying_evidence' in row else {})}

    def resolve(ref):
        if expression_mode and type(ref) is dict:
            if (set(ref) == {'pointer'} and type(ref['pointer']) is dict and
                    'callable' in ref['pointer']):
                cid = ref['pointer']['callable']
                key=('callable_pointer',cid)
                if key not in expression_cache:
                    spec=callable_rows[cid]
                    ret=resolve(spec['return_type'])
                    args=[resolve(t) for t in spec['parameters']]
                    sign=graph.procedure(ret,args,evidence=spec['evidence'])
                    ptr=graph.callable_pointer(sign)
                    expression_cache[key]=ptr
                    callable_cache[cid]={'signature_index':sign,'pointer_index':ptr,
                            'return_index':3 if ret=='void' else ret,'argument_indices':args,
                            'calling_convention':'near_c','pointer_width':8}
                return expression_cache[key]
            for op in ('pointer', 'reference', 'modifier', 'array'):
                if op in ref:
                    child = resolve(ref[op])
                    if op == 'array':
                        count, index_type = ref['count'], ref.get('index_type','uint32')
                        cache_key = ('array', child, count, index_type)
                        make = lambda: graph.array(child, count, index_type=index_type)
                    elif op == 'pointer':
                        cache_key = ('pointer', child)
                        make = lambda: graph.pointer(child)
                    elif op == 'reference':
                        category = ref.get('rvalue', False)
                        cache_key = ('reference', child, category)
                        make = lambda: graph.reference(child, rvalue=category)
                    else:
                        const, volatile = ref.get('const', False), ref.get('volatile', False)
                        cache_key = ('modifier', child, const, volatile)
                        make = lambda: (graph._editor.add_modifier(child, const=const, volatile=volatile, _fresh_void=True)
                                        if child == 3 and document['schema'] == fresh_metadata.SCHEMA_SIGNATURES
                                        else graph.modifier(child, const=const, volatile=volatile))
                    if cache_key not in expression_cache:
                        expression_cache[cache_key] = make()
                    return expression_cache[cache_key]
        if 'builtin' in ref:
            name = ref['builtin']
            alias = {'bool': 'bool8', 'void': 3}.get(name, name)
            target = (editing.BUILTINS[alias][0] if isinstance(alias, str) else alias)
            key = ('builtin', name)
        else:
            identity = ref['identity']
            if identity not in crosswalk or crosswalk[identity]['type_index'] is None:
                _fail('UNALLOCATED_IDENTITY')
            target = crosswalk[identity]['type_index']
            key = ('identity', identity)
        if ref.get('indirection', 'value') == 'pointer':
            if key not in pointer_cache:
                pointer_cache[key] = graph.pointer(target)
            target = pointer_cache[key]
        count = ref.get('array_count')
        if count is not None:
            array_key = (target, count)
            if array_key not in array_cache:
                array_cache[array_key] = graph.array(target, count)
            target = array_cache[array_key]
        return target

    # The G1 preflight has already checked these by-value dependency edges for
    # cycles and omitted/forward targets. Its sorted topological order is reused.
    udt_ids = {r['id'] for r in document['types']}
    for ident in admission['type_dependency_order']:
        row = by_id.get(ident)
        if row is None or row['decision'] != 'RETAIN_COMPLETE' or ident not in udt_ids:
            continue
        bases = []
        for base in row.get('bases', []):
            if base['identity'] not in crosswalk or crosswalk[base['identity']]['type_index'] is None:
                _fail('UNALLOCATED_BASE')
            bases.append(editing.Base(crosswalk[base['identity']]['type_index'],
                                      base['offset'], access=base['access']))
            base_edges.append({'owner':ident, 'base':base['identity'],
                                   'type_index':crosswalk[base['identity']]['type_index'],
                                   'offset':base['offset'], 'access':base['access']})
        fields = []
        for field in sorted(row['fields'], key=lambda x: (x['offset'], x['name'])):
            actual_index = resolve(field['type'])
            if 'bitfield' in field:
                bits = field['bitfield']
                fields.append(editing.BitField(field['name'], actual_index,
                              field['offset'], bits['length'], bits['position'],
                              access=field.get('access','public')))
            else:
                fields.append(editing.Field(field['name'], actual_index,
                              field['offset'], access=field.get('access','public')))
            reference_edges.append({'owner': ident, 'field': field['name'],
                                    'type_index': actual_index, 'source': field['type'],
                                    'access':field.get('access','public'),
                                    **({'bitfield': field['bitfield']} if 'bitfield' in field else {})})
        # G1 has validated all recorded field spans and evidence. The fields may
        # not cover padding/tail bytes: these are not invented as new members.
        overlay_pairs = (set().union(*(
            {frozenset((a,b)) for a in g['members'] for b in g['members'] if a != b}
            for g in row.get('overlap_groups', [])))
            if document['schema'] in fresh_metadata.schemas_since(fresh_metadata.SCHEMA_OVERLAPS) else None)
        result = graph.define(row['name'], row['size'], fields, bases=bases,
                              kind=row['kind'], allow_gaps=True, overlap_pairs=overlay_pairs,
                              **abi_types.get(ident, {}))
        if result != crosswalk[ident]['type_index']:
            _fail('FORWARD_INDEX_MOVED')

    if document['schema'] in fresh_metadata.schemas_since(fresh_metadata.SCHEMA_CAPACITY):
        graph._editor._unique_forward_owner_verified = True

    signatures = {}
    for row in sorted(document['functions'], key=lambda x: x['id']):
        ret = resolve(row['return_type'])
        args = [resolve(p) for p in row['parameters']]
        method = row.get('method')
        owner_index = (crosswalk[method['owner_identity']]['type_index']
                       if method is not None else None)
        index = graph.procedure(ret, args, owner=owner_index,
                                this_const=method['this_const'] if method else False,
                                is_static=method['is_static'] if method else False,
                                allow_fresh_forward_owner=bool(admission.get('member_functions', {}).get(row['id'], {}).get('forward_owner')),
                                evidence=row['evidence'], _static_member=_static_member,
                                _forward_static_member=_forward_static_member,
                                **abi_functions.get(row['id'], {}),
                                **({'variadic':True,'variadic_evidence':row['variadic_evidence']} if row.get('variadic') else {}))
        signatures[row['id']] = {'type_index': index, 'name': row['name'],
                                  'module_id': row['module_id'], 'rva': row['rva'],
                                  'address': admission['function_addresses'][row['id']],
                                  'return_type_index': 3 if ret == 'void' else ret,
                                  'argument_type_indices': args}
        if row.get('variadic'):
            signatures[row['id']]['variadic'] = True
        if row['id'] in abi_functions:
            signatures[row['id']]['function_options'] = abi_functions[row['id']]['function_options']
        if method is not None:
            signatures[row['id']].update(
                owner_identity=method['owner_identity'], owner_type_index=owner_index,
                is_static=method['is_static'], this_const=method['this_const'],
                this_adjust=0, calling_convention='near_c',
                type_leaf_kind=('LF_PROCEDURE' if method['is_static'] and not _static_member else 'LF_MFUNCTION'),
                # LF_PROCEDURE carries no owner: report it as metadata, not as
                # a false claim that a static-member class relationship is encoded.
                owner_encoded_in_type=_static_member or not method['is_static'],
                owner_forward=bool(admission['member_functions'][row['id']]['forward_owner']))

    declarations = {}
    for ident, method in sorted(admission.get('member_functions', {}).items()):
        if 'declaration' not in method:
            continue
        owner_id = method['owner_identity']
        entry = method['declaration']
        declarations.setdefault(owner_id, []).append({
            'name': entry['name'], 'signature_index': signatures[ident]['type_index'],
            'access': entry['access'], 'is_static': method['is_static'],
            **({'method_kind':entry['method_kind'],
                'vftable_offset_bytes':entry['vftable_offset_bytes']}
                if rich_method_mode else {})})
        signatures[ident]['class_declaration'] = dict(entry)
        signatures[ident]['owner_encoded_in_fieldlist'] = True
    for owner_id in sorted(declarations):
        method_rows=sorted(declarations[owner_id],key=lambda row:(row['name'],row['signature_index']))
        if rich_method_mode:
            graph.declare_rich_methods(crosswalk[owner_id]['type_index'],method_rows,_static_member=_static_member)
        else:
            graph.declare_methods(crosswalk[owner_id]['type_index'],method_rows)

    data_types = {}
    static_declarations = {}
    if _data_plan is not None:
        from .fresh_data_metadata import append_static_declarations
        for ident, row in sorted(_data_plan['rows'].items()):
            if row['type'] is not None:
                idx = resolve(row['type'])
                _, width = graph._editor._resolve(idx)
                if width != row['extent']:
                    _fail('DATA_TYPE_WIDTH_READBACK')
                data_types[ident] = idx
        for ident, row in sorted(_data_plan['statics'].items()):
            idx = resolve(row['type'])
            _, width = graph._editor._resolve(idx)
            if width != row['extent']:
                _fail('STATIC_DATA_TYPE_WIDTH_READBACK')
            static_declarations[ident] = dict(row, type_index=idx)
        append_static_declarations(graph, crosswalk, static_declarations)
    static_by_owner = {}
    for static in static_declarations.values():
        static_by_owner.setdefault(static['owner_id'], []).append(static)
    result = graph.build()
    parsed = codeview.parse_tpi(result.tpi_bytes)
    records = {r.index: r for r in parsed['records']}
    index_reader = types.TypeIndex(parsed['records'])
    if len(records) != result.record_count:
        _fail('RECORD_COUNT_INCONSISTENT')
    if result.record_count != parsed['end_index'] - parsed['first_index']:
        _fail('TYPE_INDEX_GAP')
    for ident, mapping in sorted(crosswalk.items()):
        if mapping['type_index'] is None:
            continue
        row = all_types[ident]
        record = records.get(mapping['type_index'])
        if record is None or record.name != mapping['name']:
            _fail('IDENTITY_READBACK')
        if mapping['family'] == 'udt':
            expected_kind = (codeview.LF_CLASS if row['kind']=='class' else
                             codeview.LF_UNION if row['kind']=='union' else codeview.LF_STRUCTURE)
            if record.kind != expected_kind or record.forward != (
                    row['decision']=='EMIT_TRUE_EMPTY_FORWARD'):
                _fail('UDT_STATE_READBACK')
            if row['decision'] == 'RETAIN_COMPLETE':
                if ident in abi_types and struct.unpack_from('<H', record.payload, 2)[0] != abi_types[ident]['udt_properties']:
                    _fail('UDT_PROPERTIES_READBACK')
                if record.size != row['size']:
                    _fail('UDT_LAYOUT_READBACK')
                members, complete = index_reader.members(record, allow_nested=False)
                static_members = [m for m in members if m.kind == 0x150e]
                expected_static = sorted(static_by_owner.get(ident,()),key=lambda x:x['name'])
                if [(m.name,m.type_index,m.offset,m.attributes) for m in static_members] != [(x['name'],x['type_index'],None,editing.native_access_bits(x['access'])) for x in expected_static]:
                    _fail('STATIC_DATA_READBACK')
                expected_bases = row.get('bases', [])
                base_members = [m for m in members if m.kind == codeview.LF_BCLASS]
                field_members = [m for m in members if m.kind == codeview.LF_MEMBER]
                method_members = [m for m in members if m.kind in (
                    (codeview.LF_ONEMETHOD,codeview.LF_METHOD) if rich_method_mode
                    else (codeview.LF_ONEMETHOD,))]
                expected_methods = sorted(declarations.get(ident, []),
                    key=lambda x:(x['name'],x['signature_index']))
                expected_group_count=(len({r['name'] for r in expected_methods})
                    if rich_method_mode else len(expected_methods))
                # A nonforward, size-verified UDT with zero declared members
                # legitimately has no LF_FIELDLIST. TypeIndex.members() is
                # intentionally conservative for both absent and broken lists;
                # grant this exception only for an *absent* field-list index.
                # Any nonzero dangling/unknown/partial list still fails closed.
                empty_without_fieldlist = (
                    not complete and record.field_list in (0, None) and not members
                    and not expected_bases and not row['fields']
                    and expected_group_count == 0)
                if ((not complete and not empty_without_fieldlist) or
                    len(base_members) != len(expected_bases) or
                    len(field_members) != len(row['fields']) or
                    len(method_members) != expected_group_count or
                    len(members) != len(expected_bases) + len(row['fields'])+expected_group_count+len(expected_static)):
                    _fail('UDT_FIELD_READBACK')
                for m, base in zip(base_members, expected_bases):
                    access = {'private':1,'protected':2,'public':3}[base['access']]
                    if (m.offset != base['offset'] or m.attributes != access or
                        m.type_index != crosswalk[base['identity']]['type_index']):
                        _fail('UDT_BASE_READBACK')
                if row['fields']:
                    expected_fields = sorted(row['fields'], key=lambda x:(x['offset'],x['name']))
                    for m, f in zip(field_members, expected_fields):
                        expected_access = editing.native_access_bits(f.get('access','public'))
                        if (m.kind != codeview.LF_MEMBER or
                            (m.name, m.offset) != (f['name'], f['offset']) or
                            m.attributes != expected_access):
                            _fail('UDT_FIELD_READBACK')
                        actual = resolve_lookup(f['type'], pointer_cache, crosswalk, array_cache, expression_cache)
                        if 'bitfield' in f:
                            leaf = records.get(m.type_index)
                            bits = f['bitfield']
                            if (leaf is None or leaf.kind != editing.LF_BITFIELD or
                                len(leaf.payload) < 6 or
                                struct.unpack_from('<IBB',leaf.payload) !=
                                    (actual, bits['length'], bits['position'])):
                                _fail('BITFIELD_READBACK')
                        elif m.type_index != actual:
                            _fail('UDT_FIELD_READBACK')
                elif record.field_list and not row.get('bases', []) and not expected_methods and not expected_static:
                    _fail('UNEXPECTED_FIELD_LIST')
                if rich_method_mode:
                    groups={}
                    for e in expected_methods:groups.setdefault(e['name'],[]).append(e)
                    for m in method_members:
                        entries=groups.pop(m.name,None)
                        if not entries:_fail('METHOD_CLASS_DECLARATION_READBACK')
                        entries.sort(key=lambda e:e['signature_index'])
                        def expected_entry(e):
                            mk=e['method_kind']
                            prop=2 if e['is_static'] else 4 if mk=='introducing_virtual' else 6 if mk=='pure_introducing_virtual' else 0
                            return {'signature_index':e['signature_index'],
                                    'attributes':editing.native_access_bits(e['access'])|(prop<<2),
                                    'vftable_offset_bytes':e['vftable_offset_bytes']}
                        if len(entries)==1:
                            e=expected_entry(entries[0]);details=m.details or {}
                            if (m.kind!=codeview.LF_ONEMETHOD or m.type_index!=e['signature_index'] or
                                    m.attributes!=e['attributes'] or details.get('vbase_offset')!=e['vftable_offset_bytes']):
                                _fail('METHOD_CLASS_DECLARATION_READBACK')
                        else:
                            leaf=records.get(m.type_index)
                            if (m.kind!=codeview.LF_METHOD or leaf is None or
                                    leaf.kind!=codeview.LF_METHODLIST or
                                    m.details.get('overload_count')!=len(entries)):
                                _fail('METHOD_OVERLOAD_READBACK')
                            if codeview.parse_methodlist(leaf.payload)!=[expected_entry(e) for e in entries]:
                                _fail('METHOD_OVERLOAD_READBACK')
                    if groups:_fail('METHOD_CLASS_DECLARATION_READBACK')
                else:
                    for m, e in zip(method_members, expected_methods):
                        expected_attr = editing.native_access_bits(e['access']) | (
                            (2 << 2) if e['is_static'] else 0)
                        if (m.name != e['name'] or m.type_index != e['signature_index'] or
                                m.attributes != expected_attr):
                            _fail('METHOD_CLASS_DECLARATION_READBACK')
            elif record.size != 0 or record.field_list:
                _fail('FORWARD_LAYOUT_READBACK')
        else:
            if (record.kind != codeview.LF_ENUM or record.forward !=
                    (row['decision']=='EMIT_TRUE_EMPTY_FORWARD')):
                _fail('ENUM_STATE_READBACK')
            if len(record.payload) < 12 or struct.unpack_from('<I',record.payload,4)[0] != editing.BUILTINS[row['underlying']][0]:
                _fail('ENUM_UNDERLYING_READBACK')
            properties = struct.unpack_from('<H',record.payload,2)[0]
            expected_props = (0x80 if row['decision']=='EMIT_TRUE_EMPTY_FORWARD' else 0) | (
                0x200 if row.get('unique_name') else 0)
            if properties != expected_props:
                _fail('ENUM_PROPERTIES_READBACK')
            # The TPI decoder exposes only the public display name; verify
            # the exact NUL-terminated unique-name suffix from the saved record.
            suffix = record.payload[12:]
            expected_suffix = editing._text(row['name']) + (
                editing._text(row['unique_name']) if row.get('unique_name') else b'')
            if not suffix.startswith(expected_suffix) or (
                len(suffix) - len(expected_suffix) > 3) or (
                suffix[len(expected_suffix):] not in
                (b'',b'\xf1',b'\xf2\xf1',b'\xf3\xf2\xf1')):
                _fail('ENUM_UNIQUE_NAME_READBACK')
            if row['decision'] == 'EMIT_TRUE_EMPTY_FORWARD':
                if record.field_list or struct.unpack_from('<H',record.payload)[0]:
                    _fail('ENUM_FORWARD_NOT_EMPTY')
                continue
            members, complete = index_reader.members(record, allow_nested=False)
            if (row['values'] or document['schema']==fresh_metadata.SCHEMA_SIGNATURES) and not complete:
                _fail('ENUM_FIELDLIST_READBACK')
            expected = [(e['name'], e['value']) for e in sorted(
                row['values'], key=lambda e:(e['value'],e['name']))]
            if [(m.name, m.offset) for m in members] != expected:
                _fail('ENUM_VALUES_READBACK')

    # New signature-profile expressions must round-trip qualifier placement,
    # rather than relying solely on equality of allocated TypeIndices.
    if document['schema'] == fresh_metadata.SCHEMA_SIGNATURES:
        for key, idx in expression_cache.items():
            if key[0] == 'modifier':
                if procedures.decode_modifier(idx, records) != tuple(key[1:]):
                    _fail('SIGNATURE_MODIFIER_READBACK')
            elif key[0] == 'pointer':
                rec = records.get(idx)
                if (rec is None or rec.kind != editing.LF_POINTER or
                        len(rec.payload) != 8 or struct.unpack('<II',rec.payload) != (key[1],0x1000c)):
                    _fail('SIGNATURE_POINTER_READBACK')

    # Independently decode each staged callable chain from actual saved records.
    for cid, info in callable_cache.items():
        s=records.get(info['signature_index']);p=records.get(info['pointer_index'])
        if (s is None or s.kind!=procedures.LF_PROCEDURE or p is None or
                p.kind!=editing.LF_POINTER or len(p.payload)!=8 or
                struct.unpack_from('<II',p.payload)!=(info['signature_index'],0x1000c)):
            _fail('CALLABLE_POINTER_READBACK')
        decoded=procedures.decode_type(info['signature_index'],records,
            verified_unique_forward=(document['schema'] in fresh_metadata.schemas_since(fresh_metadata.SCHEMA_CAPACITY)))
        if (decoded.member or decoded.call!=procedures.CV_CALL_NEAR_C or
                decoded.return_type!=info['return_index'] or
                list(decoded.parameters)!=info['argument_indices']):
            _fail('CALLABLE_SIGNATURE_READBACK')
    for ident, signature in signatures.items():
        decoded = procedures.decode_type(signature['type_index'], records,
            verified_unique_forward=(document['schema'] in fresh_metadata.schemas_since(fresh_metadata.SCHEMA_CAPACITY)),
            allow_static_member=_static_member,allow_forward_static_member=_forward_static_member,
            allow_function_options=ident in abi_functions,allow_variadic=signature.get('variadic',False))
        if decoded.variadic != signature.get('variadic',False):
            _fail('VARIADIC_READBACK')
        if decoded.function_options != signature.get('function_options', 0):
            _fail('FUNCTION_OPTIONS_READBACK')
        owner = signature.get('owner_identity')
        if (decoded.return_type != signature['return_type_index'] or
                list(decoded.parameters) != signature['argument_type_indices'] or
                decoded.call != procedures.CV_CALL_NEAR_C):
            _fail('SIGNATURE_READBACK')
        if signature.get('is_static') and _static_member:
            if not decoded.member or decoded.owner_type != signature['owner_type_index'] or decoded.this_type is not None or decoded.owner_forward != signature.get('owner_forward',False) or decoded.this_adjust != 0:
                _fail('STATIC_SIGNATURE_READBACK')
        elif owner is None or signature.get('is_static'):
            if decoded.member or decoded.owner_type is not None or decoded.this_type is not None:
                _fail('SIGNATURE_READBACK')
        elif (not decoded.member or decoded.owner_type != signature['owner_type_index'] or
              decoded.this_adjust != signature['this_adjust'] or
              decoded.receiver_const != signature['this_const'] or
              decoded.owner_forward != signature.get('owner_forward',False)):
            _fail('METHOD_ABI_READBACK')

    # Crosswalk is only from caller-controlled stable IDs; no source-PDB numeric
    # TypeIndices are consumed or inherited. Public records are deferred to G3.
    report = {
        'schema': SCHEMA, 'status': 'G2_STANDALONE_TPI_ONLY',
        'metadata_sha256': admission['metadata_sha256'],
        'pe_sha256': admission['pe_sha256'], 'pe_rsds': admission['rsds'],
        'tpi_sha256': hashlib.sha256(result.tpi_bytes).hexdigest(),
        'tpi_size': len(result.tpi_bytes), 'tpi_records': result.record_count,
        'tpi_first_index': parsed['first_index'], 'tpi_end_index': parsed['end_index'],
        'identity_crosswalk': dict(sorted(crosswalk.items())),
        'signatures': dict(sorted(signatures.items())),
        'callable_types':dict(sorted(callable_cache.items())),
        'class_method_declarations': {k:declarations[k] for k in sorted(declarations)},
        'field_reference_edges': sorted(reference_edges, key=lambda x:(x['owner'],x['field'])),
        'base_reference_edges': sorted(base_edges, key=lambda x:(x['owner'],x['base'])),
        'public_bindings': {r['id']: {
            'name': r['name'], 'kind': r.get('kind', 'explicit_flags'),
            'flags': r.get('flags', 2 if r.get('kind')=='function' else 0),
            'function_id': r.get('function_id'),
            'function_type_index': signatures[r['function_id']]['type_index'] if r.get('function_id') else None,
            'address': admission['public_addresses'][r['id']]}
            for r in sorted(document['publics'], key=lambda x:x['id'])},
        'held_identities': admission['held_identities'],
        'native_layout_identities':sorted(r['id'] for r in document['types'] if r['decision']=='RETAIN_COMPLETE' and (r['kind']=='union' or len(r.get('bases',[]))>1)),
        'forward_enum_identities':sorted(r['id'] for r in document['enums'] if r['decision']=='EMIT_TRUE_EMPTY_FORWARD'),
        'authorizes_pdb_writing': False,
        'missing_streams': ['PDB Info', 'DBI', 'IPI', 'module symbols', 'GSI', 'PSI'],
    }
    if _data_plan is not None:
        report['data_type_indices'] = data_types
        report['static_data_declarations'] = static_declarations
    return TypePlan(report, result.tpi_bytes)


def resolve_lookup(ref, pointer_cache, crosswalk, array_cache=None, expression_cache=None):
    """Pure crosswalk readback; this function never allocates a new type."""
    if expression_cache is not None and type(ref) is dict:
        if (set(ref)=={'pointer'} and type(ref['pointer']) is dict and
                'callable' in ref['pointer']):
            key=('callable_pointer',ref['pointer']['callable'])
            if key not in expression_cache:_fail('CALLABLE_CROSSWALK_MISSING')
            return expression_cache[key]
        for op in ('pointer','reference','modifier','array'):
            if op in ref:
                child = resolve_lookup(ref[op], pointer_cache, crosswalk,
                                       array_cache, expression_cache)
                key = (('array', child, ref['count'], ref.get('index_type','uint32')) if op == 'array' else
                       ('pointer', child) if op == 'pointer' else
                       ('reference', child, ref.get('rvalue', False)) if op == 'reference' else
                       ('modifier', child, ref.get('const', False), ref.get('volatile', False)))
                if key not in expression_cache:
                    _fail('TYPE_EXPRESSION_CROSSWALK_MISSING')
                return expression_cache[key]
    if 'builtin' in ref:
        name = ref['builtin']
        alias = {'bool': 'bool8', 'void': 3}.get(name, name)
        target = editing.BUILTINS[alias][0] if isinstance(alias, str) else alias
        key = ('builtin', name)
    else:
        identity = ref['identity']
        target = crosswalk[identity]['type_index']
        key = ('identity', identity)
    if ref.get('indirection', 'value') == 'pointer':
        target = pointer_cache[key]
    count = ref.get('array_count')
    if count is not None:
        if array_cache is None:
            _fail('ARRAY_CROSSWALK_MISSING')
        return array_cache[(target, count)]
    return target

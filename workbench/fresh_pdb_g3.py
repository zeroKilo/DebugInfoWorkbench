"""G3 experimental: source-independent MSF7/PDB stream assembly from G1/G2.

This is a narrow, disposable x64 profile for development validation. It does
not certify compatibility with Microsoft DIA/IDA or authorize final seed
promotion. No existing PDB is opened or copied. External import is still due.
"""
from dataclasses import dataclass
import hashlib
from pathlib import Path
import struct
import os
import tempfile

from . import codeview, fresh_metadata, fresh_type_plan, gsi, indexed_tpi, msf, compiler_identity
from .errors import PdbError

SCHEMA = 'pe_pdb_workbench.fresh_pdb_g3.v1'


def _fail(code):
    raise PdbError('FRESH_G3_' + code)


def _symbol(kind, payload):
    if not isinstance(payload, bytes) or len(payload) > 0xfff0:
        _fail('SYMBOL_SIZE')
    n = 2 + len(payload)
    payload += b'\0' * (-(n+2) % 4)
    return struct.pack('<HH', 2+len(payload), kind) + payload


def _cname(name, *, public_long_name=False):
    if not isinstance(name,str) or not name or '\0' in name:
        _fail('INVALID_NAME')
    try:
        raw = name.encode('utf8', 'strict')
    except UnicodeEncodeError:
        _fail('NAME_UTF8')
    limit = fresh_metadata.PUBLIC_NAME_MAX_UTF8_BYTES if public_long_name else 512
    if len(raw) > limit:
        _fail('NAME_BUDGET')
    return raw + b'\0'


def _tpi_indexed(raw, stream_index=9, *, allow_abi_properties=False, exact_name_hash=True):
    parsed = codeview.parse_tpi(raw)
    records=[]; at=56
    while at<len(raw):
        size=struct.unpack_from('<H',raw,at)[0]+2
        if size<4 or at+size>len(raw):_fail('TPI_FRAME')
        records.append(raw[at:at+size]);at+=size
    if len(records)!=len(parsed['records']) or not records:
        _fail('TPI_EMPTY_OR_MISMATCH')
    buckets=0x3ffff
    hashes=[indexed_tpi.record_hash(row,buckets,allow_abi_properties=allow_abi_properties,exact_name_hash=exact_name_hash) for row in records]
    sparse=indexed_tpi.record_offsets(records)
    hv=struct.pack('<%dI'%len(hashes),*hashes)
    offs=b''.join(struct.pack('<II',*item) for item in sparse)
    header=bytearray(raw[:56]);struct.pack_into('<HHII',header,20,stream_index,0xffff,4,buckets)
    struct.pack_into('<6i',header,32,0,len(hv),len(hv),len(offs),len(hv),0)
    tpi=bytes(header)+raw[56:];blob=hv+offs
    indexed_tpi.inspect(tpi,blob)
    return tpi,blob


def _empty_ipi():
    header=bytearray(struct.pack('<5I',indexed_tpi.SUPPORTED_VERSION,56,0x1000,0x1000,0)+bytes(36))
    struct.pack_into('<HHII',header,20,0xffff,0xffff,4,0x3ffff)
    return bytes(header)


def _info(rsds, names_stream):
    guid=bytes.fromhex(rsds['guid_bytes'])
    # Standard PDB Info v20000404 header and a newly built named-stream map.
    # Use the conventional /names index with a deterministic open-addressed
    # map (bucket 1 of 4); never inherit source PDB named-stream bytes.
    header=struct.pack('<III16s',20000404,struct.unpack_from('<I',guid)[0],rsds['age'],guid)
    names=b'/names\0'
    namemap=(struct.pack('<I',len(names))+names+
             struct.pack('<IIIII',1,4,1,1 << 1,0)+
             struct.pack('<II',0,names_stream))
    # VC140 is required when emitting an IPI stream (stream 4). External
    # LLDB's native PDB type consumer uses this feature to enable IPI-aware
    # PDB matching. LLVM documents the signature as PdbRaw_FeatureSig::VC140.
    # This is newly serialized metadata, not a copied source-PDB suffix.
    return header+namemap+struct.pack('<I', 20140508)


def _names_stream():
    # Standard /names string-table signature/version, with only the reserved
    # empty string and an empty one-bucket hash table (no source file names).
    return struct.pack('<III',0xeffeeffe,1,1)+b'\0'+struct.pack('<III',1,0,0)


def _section_headers(sections, source_pe):
    """Copy verified IMAGE_SECTION_HEADER[40] bytes from the pinned PE.

    The section name is an opaque eight-byte field, not a text encoding.
    Preserve all original fields, including reserved relocation/line fields.
    Never rewrite the PE or infer its original names from presentation text.
    """
    headers = source_pe.raw_section_headers
    if (not sections or len(sections) != len(headers) or
            source_pe.section_table_offset > source_pe.file_size or
            len(headers) > (source_pe.file_size - source_pe.section_table_offset)//40 or
            source_pe.size_of_headers < source_pe.section_table_offset + 40*len(headers)):
        _fail('PE_SECTION_TABLE_BOUNDS')
    result=[]
    for sec, raw in zip(sections, headers):
        if len(raw)!=40:
            _fail('PE_SECTION_HEADER_TRUNCATED')
        name, vsize, rva, rsize, offset, reloc, lineno, nr, nl, flags = \
            struct.unpack('<8sIIIIIIHHI',raw)
        decoded=name.split(b'\0',1)[0].decode('ascii','replace')
        if (not rva or (not vsize and not rsize) or not flags or
                (rsize and (offset > source_pe.file_size or
                            rsize > source_pe.file_size - offset))):
            _fail('PE_SECTION_HEADER_INVALID')
        if (decoded != sec['name'] or vsize != sec['virtual_size'] or
                rva != sec['rva'] or rsize != sec['raw_size'] or
                offset != sec['offset'] or flags != sec['characteristics']):
            _fail('PE_SECTION_HEADER_MISMATCH')
        result.append(raw)
    return b''.join(result)


def _seccontrib(info, imod):
    # Normal 28-byte SectionContrib v1 entry; module number is ZERO-based.
    # S_PROCREF uses one-based module indices and is deliberately separate.
    return struct.pack('<HHIIIHHII',info['segment'],0,info['offset'],
         info['length'],info['characteristics'],imod,0,0,0)


def _section_map(sections):
    n=len(sections)
    # SectionMapHeader followed by one 20-byte SectionMapEntry per PE section.
    result=struct.pack('<HH',n,n)
    for index, sec in enumerate(sections,1):
        flags = 0x109 if sec['characteristics']&0x20000000 else 0x108
        result+=struct.pack('<HHHHHHII',flags,0,0,index,0xffff,0xffff,0,
                            max(sec['virtual_size'],sec['raw_size']))
    return result


def _module_symbols(module_name, functions, signatures, *, strict_modules=False, compiler=None, parameter_names=None, compiler_cpu=compiler_identity.CV_CPU_AMD64):
    data=bytearray(struct.pack('<I',4))
    data.extend(_symbol(0x1101,struct.pack('<I',0)+_cname(module_name)))
    if compiler is not None:
        data.extend(_symbol(compiler_identity.S_COMPILE3, compiler_identity.compile3_payload(compiler, cpu_type=compiler_cpu)))
    references={}
    for row in functions:
        info=signatures[row['id']]
        address=info['address']
        start=len(data)
        # S_GPROC32: parent, end, next, len, dbgstart, dbgend, type,
        # section offset, section number, flags, null-terminated name.
        body=struct.pack('<IIIIIIIIHB',0,0,0,row['length'],0,0,
            info['type_index'],address['offset'],address['segment'],0)
        record=_symbol(0x1110,body+_cname(row['name']))
        locals_blob=bytearray()
        for item in (parameter_names or {}).get(row['id'], ()):
            index=item['index']
            types=info['argument_type_indices']
            if not 0<=index<len(types):_fail('PARAMETER_TYPE_INDEX_INVALID')
            # S_LOCAL: TypeIndex (4), LocalSymFlags.IsParameter (2), UTF-8 name.
            # No S_DEFRANGE is emitted unless separately verified location
            # evidence is implemented in a later, explicitly versioned mode.
            locals_blob.extend(_symbol(0x113e,
                struct.pack('<IH',types[index],1)+_cname(item['name'])))
        end=start+len(record)+len(locals_blob)
        record=bytearray(record)
        struct.pack_into('<I',record,8,end)  # S_GPROC32 end pointer
        data.extend(record)
        data.extend(locals_blob)
        data.extend(_symbol(0x0006,b''))
        references[row['id']]=start
    if strict_modules:
        # CV module stream: Signature + S_* symbols + GlobalRefsSize (zero).
        # The refs-size trailer is outside DBI SymByteSize.
        data.extend(struct.pack('<I',0))
    return bytes(data),references


def _module_info(name, stream_index, symbols_size, contribution):
    header=bytearray(64)
    if contribution is not None:
        header[4:32]=contribution
    struct.pack_into('<H',header,34,stream_index)
    struct.pack_into('<I',header,36,symbols_size)
    data=bytes(header)+_cname(name)+_cname(name)
    return data+b'\0'*(-len(data)%4)


def _file_info(module_count):
    """DBI FileInfo with every module represented and no asserted source paths.

    LLVM builds its module-descriptor index from this substream, even when
    the count of source files is zero. The module indexes here are zero-based.
    Do not invent source names or source-line evidence.
    """
    if not 0 <= module_count <= 0xffff:
        _fail('FILE_INFO_MODULE_COUNT')
    return (struct.pack('<HH', module_count, 0) +
            (struct.pack('<%dH' % module_count, *range(module_count))
             if module_count else b'') +
            bytes(2 * module_count))


def _dbi(age, modinfo, contribs, sections, module_count, *, strict_modules=False, target_machine=0x8664):
    if type(target_machine) is not int or target_machine not in (0x8664, 0x014c):
        _fail('UNSUPPORTED_DBI_MACHINE')
    section_contrib=struct.pack('<I',0xf12eba2d)+b''.join(contribs) if contribs else b''
    section_map=_section_map(sections)
    file_info=_file_info(module_count)
    # Distinct from PDB Info /names. These names are referenced by the
    # module descriptors' EC PDB/source path indexes; index zero is "".
    ec_names=_names_stream() if strict_modules else b''
    debug_header=struct.pack('<11H',*(10 if i==5 else 0xffff for i in range(11)))
    header=bytearray(64)
    struct.pack_into('<iIIHHHHHH',header,0,-1,19990903,age,6,0,7,0,8,0)
    struct.pack_into('<8I',header,24,len(modinfo),len(section_contrib),
         len(section_map),len(file_info),0,0,len(debug_header),len(ec_names))
    struct.pack_into('<HHI',header,56,0,target_machine,0)
    return bytes(header)+modinfo+section_contrib+section_map+file_info+ec_names+debug_header


def _globals(document, report, module_offsets, module_ordinals):
    result=bytearray(); public_rows=[]; public_crosswalk={}
    long_names = document['schema'] in fresh_metadata.schemas_since(fresh_metadata.SCHEMA_LARGE)
    for row in sorted(document['publics'],key=lambda r:(report['public_bindings'][r['id']]['address']['segment'],
            report['public_bindings'][r['id']]['address']['offset'],r['name'],r['id'])):
        binding=report['public_bindings'][row['id']]; address=binding['address']
        pos=len(result)
        flags=binding['flags']
        result.extend(_symbol(0x110e,struct.pack('<IIH',flags,address['offset'],address['segment'])+
                              _cname(row['name'], public_long_name=long_names)))
        public_rows.append((pos,row['name'],address['segment'],address['offset']))
        public_crosswalk[row['id']] = {
            'global_record_offset': pos, 'name': row['name'], 'flags': flags,
            'segment': address['segment'], 'offset': address['offset'],
            'function_id': binding['function_id'],
            'function_type_index': binding['function_type_index']}
    for row in sorted(document['functions'],key=lambda r:r['id']):
        modid=row['module_id']
        imod=module_ordinals[modid]
        reference=module_offsets[modid][row['id']]
        body=struct.pack('<IIH',0,reference,imod)+_cname(row['name'])
        result.extend(_symbol(0x1125,body))
    return bytes(result),public_rows,dict(sorted(public_crosswalk.items()))


def _public_psi(public_rows):
    # Reuse the existing implementation of the canonical V1 public hash and
    # address table. It operates on freshly constructed records and has no
    # source-PDB dependency.
    from .public_append_transaction import _psi_hash
    return _psi_hash(public_rows)


@dataclass(frozen=True)
class Candidate:
    report: dict
    streams: tuple

    def write(self, output):
        target=Path(output)
        if target.exists() or target.is_symlink():
            _fail('OUTPUT_ALREADY_EXISTS')
        if not target.parent.is_dir():
            _fail('OUTPUT_PARENT_MISSING')
        # No-overwrite publication even if a competing writer creates the name
        # after validation. The same-filesystem hard link is atomic; do not use
        # os.replace(), which would silently overwrite a raced-in target.
        with tempfile.TemporaryDirectory(prefix='.fresh-g3-', dir=target.parent) as td:
            staged=Path(td)/'staged.pdb'
            msf.rebuild(self.streams,staged)
            try:
                os.link(staged,target)
            except FileExistsError:
                _fail('OUTPUT_ALREADY_EXISTS')
            except OSError as exc:
                _fail('ATOMIC_PUBLICATION_UNAVAILABLE:'+type(exc).__name__)
        return target


def build(document, pe_path, *, compiler=None):
    """Construct a fresh, disposable x64 PDB stream set; NOT release-certified."""
    admission=fresh_metadata.preflight(document,pe_path)
    graph=fresh_type_plan._build_admitted(document,pe_path,admission)
    return _assemble(document,pe_path,admission,graph,compiler=compiler)


def _assemble(document,pe_path,admission,graph,*,ipi_plan=None,compiler=None,parameter_plan=None,_data_plan=None,_abi_plan=None):
    # Internal fresh-only assembly. The public builders allocate the graph
    # from the pinned metadata, never from an existing PDB.
    from .pe import PE
    source_pe=PE(pe_path)
    sections=source_pe.sections
    capacity_mode = document['schema'] in fresh_metadata.schemas_since(fresh_metadata.SCHEMA_CAPACITY)
    count_limit = fresh_metadata.MAX_CAPACITY_FUNCTIONS if capacity_mode else 1024
    if parameter_plan is not None and (parameter_plan['base_metadata_sha256'] != admission['metadata_sha256'] or
            parameter_plan['pe_sha256'] != admission['pe_sha256']):
        _fail('PARAMETER_SOURCE_DRIFT')
    if len(sections)>128 or len(document['modules'])>256 or len(document['functions'])>count_limit:
        _fail('PROFILE_BUDGET')
    if _data_plan is not None and not graph.report['tpi_records']:
        # An object-public-only catalog needs no synthetic TPI records.
        tpi,hashblob=_empty_ipi(),b''
    else:
        tpi,hashblob=_tpi_indexed(graph.tpi_bytes,allow_abi_properties=bool(_abi_plan))
    strict_modules=document['schema'] in fresh_metadata.schemas_since(fresh_metadata.SCHEMA_MODULE_STREAMS)
    modules=sorted(document['modules'],key=lambda row:row['id'])
    identities=compiler_identity.prepare_pdb_compiler(compiler,[mod['id'] for mod in modules])
    functions=sorted(document['functions'],key=lambda row:row['id'])
    module_ord={row['id']:idx+1 for idx,row in enumerate(modules)}
    module_streams=[];module_offsets={};module_info=b'';contribs=[]
    # Single-pass deterministic grouping. Avoid O(modules * functions)
    # without changing the established ordering within each module.
    module_functions = {m['id']: [] for m in modules} if capacity_mode else None
    if capacity_mode:
        for func in functions:
            if func['module_id'] not in module_functions:
                _fail('UNKNOWN_MODULE')
            module_functions[func['module_id']].append(func)
    module_data = {m['id']: [] for m in modules}
    if _data_plan is not None:
        for row in _data_plan['rows'].values():
            # Linkage-neutral publics have no qualified original module;
            # they must not create a module or section contribution.
            if row['module_id'] is None:
                if row['linkage']!='unknown' or row['type'] is not None:
                    _fail('DATA_UNKNOWN_MODULE')
                continue
            module_data[row['module_id']].append(row)
    for idx,mod in enumerate(modules):
        funcs=(module_functions[mod['id']] if capacity_mode else
               [f for f in functions if f['module_id']==mod['id']])
        payload, offsets=_module_symbols(mod['name'],funcs,graph.report['signatures'],strict_modules=strict_modules,compiler=identities.get(mod['id']),
            parameter_names=(parameter_plan['qualified_names'] if parameter_plan else None))
        if _data_plan is not None:
            # Compiler witness: file-scope internal data has both an S_LDATA32
            # in the module and a global hash record. Function-local statics
            # require lexical scope and are deliberately not admitted here.
            local_data = b''.join(_symbol(0x110c,struct.pack('<IIH',
                graph.report['data_type_indices'][r['id']],r['address']['offset'],r['address']['segment'])+_cname(r['name']))
                for r in module_data[mod['id']] if r['linkage']=='internal' and r['type'] is not None)
            if local_data:
                if not strict_modules: _fail('DATA_STRICT_MODULES_REQUIRED')
                payload=payload[:-4]+local_data+payload[-4:]
        if len(payload) > 0xffffffff - 4:
            _fail('MODULE_STREAM_U32_BUDGET')
        module_offsets[mod['id']]=offsets
        streamid=11+idx
        module_streams.append(payload)
        info=None
        if funcs:
            first=graph.report['signatures'][funcs[0]['id']]['address']
            sec=sections[first['segment']-1]
            info=_seccontrib({'segment':first['segment'],'offset':first['offset'],
               'length':funcs[0]['length'],'characteristics':sec['characteristics']},idx)
            for f in funcs:
                pos=graph.report['signatures'][f['id']]['address']; section=sections[pos['segment']-1]
                contribs.append(_seccontrib({'segment':pos['segment'], 'offset':pos['offset'],
                     'length':f['length'],'characteristics':section['characteristics']},idx))
        if _data_plan is not None:
            for row in module_data[mod['id']]:
                if row['alias_of'] is not None or row['extent'] is None:
                    continue
                addr=row['address']; section=sections[addr['segment']-1]
                contribution=_seccontrib({'segment':addr['segment'],'offset':addr['offset'],
                    'length':row['extent'],'characteristics':section['characteristics']},idx)
                contribs.append(contribution)
                if info is None: info=contribution
        module_info+=_module_info(mod['name'],streamid,len(payload)-4,info)
    if len(module_info) > 0xffffffff or len(contribs)*28 > 0xffffffff:
        _fail('DBI_U32_BUDGET')
    globals_data, publics, public_crosswalk=_globals(document,graph.report,module_offsets,module_ord)
    if len(globals_data) > 0xffffffff:
        _fail('GLOBALS_U32_BUDGET')
    psi=_public_psi(publics)
    gsi_data=gsi.rebuild(globals_data)
    names_index=11+len(module_streams)
    output_identity = (admission['pdb_identity'] if 'pdb_identity' in admission
                       else admission['rsds'])
    streams=[b'',_info(output_identity,names_index),tpi,
        _dbi(output_identity['age'],module_info,contribs,sections,len(modules),strict_modules=strict_modules),_empty_ipi(),b'',
        gsi_data,psi,globals_data,hashblob,_section_headers(sections,source_pe),
        *module_streams,_names_stream()]
    output_report={
        'schema':SCHEMA,'status':'EXPERIMENTAL_G3_SAVED_PDB_PROFILE',
        'module_stream_format':('cv_modistream_globalrefs_and_ec_names_v11'
                                if strict_modules else 'legacy_v1_v10'),
        'metadata_sha256':admission['metadata_sha256'],
        'pe_sha256':admission['pe_sha256'],'pe_rsds':admission['rsds'],
        'stream_roles':{'info':1,'tpi':2,'dbi':3,'ipi':4,'gsi':6,'psi':7,
                         'globals':8,'tpi_hash':9,'section_headers':10,
                         'modules':{row['id']:11+i for i,row in enumerate(modules)},
                         'names':names_index},
        'stream_sha256':[hashlib.sha256(s).hexdigest() for s in streams],
        'type_count':graph.report['tpi_records'],
        'symbol_count':len(publics),'function_count':len(functions),
        'crosswalk':graph.report['identity_crosswalk'],
        'compiler_identities':identities,
        'actual_generator':'PDB Workbench '+__import__('workbench').__version__,
        'independent_external_import_verified':False,
        'release_candidate_approved':False,
        'unsupported_or_unverified':['EXTERNAL_DIA_IDA_IMPORT_NOT_TESTED',
           'MODULE_C13_SOURCE_LINES_OMITTED','PRODUCER_COMPATIBILITY_PENDING',
           'FULL_IPI_STREAM_PROFILE_PENDING']}
    if capacity_mode:
        output_report['large_function_capacity'] = fresh_metadata.MAX_CAPACITY_FUNCTIONS
    if document['schema'] in fresh_metadata.schemas_since(fresh_metadata.SCHEMA_OVERLAPS) and document.get('callable_types'):
        output_report['callable_types'] = graph.report['callable_types']
    if document['schema'] in fresh_metadata.schemas_since(fresh_metadata.SCHEMA_PUBLICS):
        output_report.update(
            public_inventory_mode=('v11_module_streams_rich_members' if strict_modules
                                   else 'v10_rich_member_declarations' if document['schema'] == fresh_metadata.SCHEMA_RICH_METHODS
                                   else 'v9_native_layouts' if document['schema'] == fresh_metadata.SCHEMA_NATIVE_LAYOUTS
                                   else 'v8_arrays_enum_forwards' if document['schema'] == fresh_metadata.SCHEMA_ARRAYS
                                   else 'v7_recursive_type_expressions' if document['schema'] == fresh_metadata.SCHEMA_EXPRESSIONS
                                   else 'v6_forward_receiver_explicit_flags' if document['schema'] == fresh_metadata.SCHEMA_FORWARD_METHODS
                                   else 'v5_member_explicit_flags' if document['schema'] == fresh_metadata.SCHEMA_METHODS
                                   else 'v4_large_explicit_flags' if document['schema'] == fresh_metadata.SCHEMA_LARGE
                                   else 'v3_explicit_flags'),
            public_record_crosswalk=public_crosswalk,
            typed_public_count=admission['typed_public_count'],
            public_only_count=admission['public_only_count'],
            # Procedure records are generated only from admitted functions.
            function_public_associations={key:value['function_id']
               for key,value in public_crosswalk.items()
               if value['function_id'] is not None})
    if document['schema'] in fresh_metadata.schemas_since(fresh_metadata.SCHEMA_LARGE):
        output_report.update(large_metadata_mode=True,
            metadata_payload_bytes=admission['metadata_payload_bytes'],
            metadata_budget_bytes=admission['metadata_budget_bytes'],
            catalog_rows=admission['total_catalog_rows'],
            catalog_nested_rows=admission['nested_catalog_rows'])
    if document['schema'] in fresh_metadata.schemas_since(fresh_metadata.SCHEMA_METHODS):
        output_report.update(member_function_mode=admission['member_function_mode'],
            instance_method_count=admission['instance_method_count'],
            static_method_count=admission['static_method_count'],
            function_abi_crosswalk={key:value for key,value in sorted(graph.report['signatures'].items())
                if 'owner_identity' in value},
            # A static method has no owner in LF_PROCEDURE, but an explicit
            # LF_ONEMETHOD class-fieldlist entry can encode the association.
            static_ownership_encoded_in_tpi=bool(admission['static_method_count']) and all(
                'declaration' in v for v in admission['member_functions'].values()
                if v['is_static']),
            class_method_declarations=graph.report['class_method_declarations'],
            forward_receiver_method_count=admission['forward_receiver_method_count'])
    if parameter_plan is not None:
        output_report.update(
            parameter_schema='pe_pdb_workbench.fresh_parameter_names.v1',
            parameter_metadata_sha256=parameter_plan['metadata_sha256'],
            parameter_name_count=parameter_plan['parameter_name_count'],
            parameter_function_count=parameter_plan['function_count'],
            parameter_name_crosswalk={fid:[{**item,
                'type_index':graph.report['signatures'][fid]['argument_type_indices'][item['index']]}
                for item in rows] for fid,rows in parameter_plan['qualified_names'].items()},
            parameter_storage_evidence='NONE',
            parameter_location_records_emitted=0,
            external_parameter_name_import_verified=False,
            name_only_parameters_require_external_acceptance=True)
        output_report['unsupported_or_unverified'].append(
            'NAME_ONLY_S_LOCAL_WITHOUT_DEFRANGE_IMPORT_NOT_TESTED')
    if 'pdb_identity' in admission:
        output_report.update(identity_mode='detached_no_rsds',
                             pdb_identity=admission['pdb_identity'],
                             source_has_embedded_rsds=False,
                             manual_symbol_loading_required=True)
        output_report['unsupported_or_unverified'].append(
            'AUTOMATIC_PE_PDB_MATCH_NOT_AVAILABLE_WITHOUT_EMBEDDED_RSDS')
    if ipi_plan is not None:
        if (ipi_plan.graph is not graph or ipi_plan.tpi_bytes != graph.tpi_bytes or
                ipi_plan.report['base_metadata_sha256'] != admission['metadata_sha256'] or
                ipi_plan.report['pe_sha256'] != admission['pe_sha256'] or
                ipi_plan.report['hash_stream_index'] != len(streams) or
                ipi_plan.report['items'].keys() | ipi_plan.report['holds'].keys() != graph.report['signatures'].keys() or
                ipi_plan.report['items'].keys() & ipi_plan.report['holds'].keys()):
            _fail('IPI_PLAN_MISMATCH')
        # Stream 4 is reserved by the assembler. The independent hash stream
        # follows all module and named streams; it cannot alias any role.
        streams[4]=ipi_plan.ipi_bytes
        streams.append(ipi_plan.hash_bytes)
        output_report['stream_roles']['ipi_hash']=len(streams)-1
        item_crosswalk={}
        held_crosswalk={}
        # The global stream has exactly the freshly constructed publics,
        # followed by one S_PROCREF per sorted function. Crosswalk the actual
        # physical record positions (not a speculative name-based lookup).
        pos=0
        for _ in publics:
            length,kind=struct.unpack_from('<HH',globals_data,pos)
            if kind!=0x110e:_fail('IPI_PUBLIC_LINK_KIND')
            pos+=length+2
        for row in functions:
            fid=row['id'];modid=row['module_id'];offset=module_offsets[modid][fid]
            length,kind=struct.unpack_from('<HH',globals_data,pos)
            if kind!=0x1125 or struct.unpack_from('<IIH',globals_data,pos+4)!=(0,offset,module_ord[modid]):
                _fail('IPI_PROCREF_LINK')
            item=ipi_plan.report['items'].get(fid)
            if item is None:
                hold=ipi_plan.report['holds'].get(fid)
                if hold is None:
                    _fail('IPI_UNACCOUNTED_FUNCTION')
                held_crosswalk[fid]={**hold, 'tpi_signature_index':graph.report['signatures'][fid]['type_index'],
                    'module_stream_index':output_report['stream_roles']['modules'][modid],
                    'module_ordinal':module_ord[modid], 'procedure_record_offset':offset,
                    'global_procref_offset':pos, 'procedure_reference_namespace':'TPI',
                    'ipi_item_index':None}
                pos+=length+2
                continue
            if item['tpi_signature_index'] != graph.report['signatures'][fid]['type_index']:
                _fail('IPI_PROCEDURE_TYPE_MISMATCH')
            item_crosswalk[fid]={**item,'module_stream_index':output_report['stream_roles']['modules'][modid],
                'module_ordinal':module_ord[modid],'procedure_record_offset':offset,
                'global_procref_offset':pos,'procedure_kind':'S_GPROC32',
                'procedure_reference_namespace':'TPI'}
            pos+=length+2
        if pos!=len(globals_data):_fail('IPI_GLOBAL_LINK_COVERAGE')
        output_report.update(status='EXPERIMENTAL_V9_LINKED_DIRECT_TPI_IPI',
            ipi_profile=ipi_plan.report['status'],ipi_metadata_sha256=ipi_plan.report['metadata_sha256'],
            ipi_item_count=ipi_plan.report['item_count'],ipi_record_count=ipi_plan.report['record_count'],
            ipi_coverage_policy=ipi_plan.report['coverage_policy'],
            ipi_total_function_count=ipi_plan.report['total_function_count'],
            ipi_qualified_count=ipi_plan.report['qualified_count'],
            ipi_held_count=ipi_plan.report['held_count'],
            ipi_held_crosswalk=held_crosswalk,
            ipi_held_reason_counts=ipi_plan.report['held_reason_counts'],
            ipi_crosswalk=item_crosswalk,ipi_scope_indices=ipi_plan.report['scope_indices'],
            linked_procedure_representation='direct_tpi_compiler_observed',
            stream_sha256=[hashlib.sha256(s).hexdigest() for s in streams])
        output_report['unsupported_or_unverified'].remove('FULL_IPI_STREAM_PROFILE_PENDING')
        output_report['unsupported_or_unverified']+=['ID_REFERENCING_LINKED_PROCEDURES_HELD',
            'IPI_SOURCE_BUILD_RECORDS_OMITTED','IPI_FULL_SAVED_FILE_AND_SCALE_GATE_PENDING']
        if output_report['static_method_count']:
            output_report['static_ownership_encoded_in_tpi']=True
    return Candidate(output_report,tuple(streams))

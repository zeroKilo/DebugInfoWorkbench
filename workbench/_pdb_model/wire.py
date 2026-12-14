"""Shared native PDB wire encoders (no metadata-schema or builder dependency)."""
import struct
from workbench import codeview, indexed_tpi
from workbench.errors import PdbError

PUBLIC_NAME_MAX_UTF8_BYTES = 4096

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
    limit = PUBLIC_NAME_MAX_UTF8_BYTES if public_long_name else 512
    if len(raw) > limit:
        _fail('NAME_BUDGET')
    return raw + b'\0'

def _unindexed_type_stream(records):
    body = b''.join(records)
    header = struct.pack('<5IHH',indexed_tpi.SUPPORTED_VERSION,56,0x1000,0x1000+len(records),len(body),0xffff,0xffff)
    return header+bytes(32)+body

def _tpi_indexed(raw, stream_index=9, *, allow_abi_properties=False):
    parsed = codeview.parse_tpi(raw)
    records=[]; at=56
    while at<len(raw):
        size=struct.unpack_from('<H',raw,at)[0]+2
        if size<4 or at+size>len(raw):_fail('TPI_FRAME')
        records.append(raw[at:at+size]);at+=size
    if len(records)!=len(parsed['records']) or not records:
        _fail('TPI_EMPTY_OR_MISMATCH')
    buckets=0x3ffff
    hashes=[indexed_tpi.record_hash(row,buckets,allow_abi_properties=allow_abi_properties,exact_name_hash=True) for row in records]
    sparse=indexed_tpi.record_offsets(records)
    hv=struct.pack('<%dI'%len(hashes),*hashes)
    offs=b''.join(struct.pack('<II',*item) for item in sparse)
    header=bytearray(raw[:56]);struct.pack_into('<HHII',header,20,stream_index,0xffff,4,buckets)
    struct.pack_into('<6i',header,32,0,len(hv),len(hv),len(offs),len(hv),0)
    tpi=bytes(header)+raw[56:];blob=hv+offs
    if indexed_tpi.inspect(tpi,blob)['records'] != records:
        _fail('TYPE_STREAM_READBACK')
    return tpi,blob

def _empty_type_stream():
    header=bytearray(_unindexed_type_stream(()))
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

def _dbi(age, modinfo, contribs, sections, module_count, *, target_machine):
    if type(target_machine) is not int or target_machine not in (0x8664, 0x014c):
        _fail('UNSUPPORTED_DBI_MACHINE')
    section_contrib=struct.pack('<I',0xf12eba2d)+b''.join(contribs) if contribs else b''
    section_map=_section_map(sections)
    file_info=_file_info(module_count)
    # Distinct from PDB Info /names. These names are referenced by the
    # module descriptors' EC PDB/source path indexes; index zero is "".
    ec_names=_names_stream()
    debug_header=struct.pack('<11H',*(10 if i==5 else 0xffff for i in range(11)))
    header=bytearray(64)
    struct.pack_into('<iIIHHHHHH',header,0,-1,19990903,age,6,0,7,0,8,0)
    struct.pack_into('<8I',header,24,len(modinfo),len(section_contrib),
         len(section_map),len(file_info),0,0,len(debug_header),len(ec_names))
    struct.pack_into('<HHI',header,56,0,target_machine,0)
    return bytes(header)+modinfo+section_contrib+section_map+file_info+ec_names+debug_header

def _public_psi(public_rows):
    # Reuse the existing implementation of the canonical V1 public hash and
    # address table. It operates on freshly constructed records and has no
    # source-PDB dependency.
    from workbench.public_append_transaction import _psi_hash
    return _psi_hash(public_rows)

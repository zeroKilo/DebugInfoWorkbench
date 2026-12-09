"""V12 Pass 07: source-pinned i386 function/public symbol-stream candidate.

No x86 PDB assembly, no inferred boundaries, and no executable mutation.
Input lengths, names and exact code hashes are independently supplied facts.
The builder cross-checks PE32 section bytes, then reuses the architecture-neutral
S_GPROC32 / S_PUB32 / S_PROCREF serializer already qualified for x64.
"""
from dataclasses import dataclass
import hashlib
import struct
from pathlib import Path

from . import fresh_metadata, fresh_pdb_g3, module_symbols, procedures
from .errors import PdbError
from .pe import PE
from .pe_target_profile import for_pe, WINDOWS_X86


def _fail(code):
    raise PdbError('FRESH_X86_SYMBOL_'+code)


@dataclass(frozen=True)
class X86Symbols:
    report: dict
    module_stream: bytes
    global_stream: bytes
    public_positions: tuple


def _decode_records(data, start=0, end=None):
    stop=len(data) if end is None else end
    result=[]; pos=start
    while pos<stop:
        if pos+4>stop:_fail('TRUNCATED_SYMBOL_RECORD')
        size,kind=struct.unpack_from('<HH',data,pos)
        if size<2 or pos+size+2>stop:_fail('INVALID_SYMBOL_RECORD')
        result.append((pos,kind,data[pos+4:pos+2+size]))
        pos+=size+2
    if pos!=stop:_fail('SYMBOL_RECORD_TRAILER')
    return result


def build(pe_path, graph, *, expected_pe_sha256, functions, module_name='x86_unit.obj',
          compiler=None, parameter_document=None):
    """Return validated unindexed module/global symbol streams, NOT a saved PDB.

    functions: tuple of dicts with id, name, public_name, rva, length,
    code_sha256, signature_index and evidence. No implicit naming inference.
    """
    from .fresh_x86_types import X86FreshTypeGraph
    from .compiler_identity import prepare_pdb_compiler
    if type(graph) is not X86FreshTypeGraph:
        _fail('X86_TYPE_GRAPH_REQUIRED')
    if type(expected_pe_sha256) is not str or len(expected_pe_sha256)!=64:
        _fail('PE_PIN_INVALID')
    actual=hashlib.sha256(Path(pe_path).read_bytes()).hexdigest()
    if actual!=expected_pe_sha256:
        _fail('PE_PIN_MISMATCH')
    pe=PE(pe_path)
    if for_pe(pe,allow_x86=True) is not WINDOWS_X86:
        _fail('PE_ARCH_MISMATCH')
    # A PE32 source identity requires a well-formed native RSDS (or a
    # separately certified detached mode, not yet implemented here).
    pe_info=fresh_metadata.pe_identity(pe_path,allow_x86=True)
    if pe_info['rsds'] is None:
        _fail('PE_RSDS_REQUIRED')
    if type(functions) not in (list,tuple) or not 1<=len(functions)<=256:
        _fail('FUNCTION_COUNT')
    if type(module_name) is not str or not module_name or '\0' in module_name:
        _fail('MODULE_NAME')
    pe_bytes=Path(pe_path).read_bytes()
    # Require an internally consistent, all-near32 TPI graph before linking.
    tpi=graph.build().tpi_bytes
    checked=[]; ids=set();public_names=set();spans=[]
    for row in functions:
        if type(row) is not dict or set(row)!={'id','name','public_name','rva',
                'length','code_sha256','signature_index','evidence'}:
            _fail('FUNCTION_KEYS')
        if (type(row['id']) is not str or not row['id'].strip() or
            type(row['name']) is not str or not row['name'].strip() or '\0' in row['name'] or
            type(row['public_name']) is not str or not row['public_name'].strip() or
            '\0' in row['public_name']):
            _fail('NAME_INVALID')
        if row['id'] in ids or row['public_name'] in public_names:
            _fail('DUPLICATE_IDENTITY')
        ids.add(row['id']);public_names.add(row['public_name'])
        if (type(row['rva']) is not int or type(row['length']) is not int or
            not 0<row['rva']<0xffffffff or not 0<row['length']<=0x100000 or
            row['rva']+row['length']>0xffffffff):
            _fail('RANGE_INVALID')
        if type(row['code_sha256']) is not str or len(row['code_sha256'])!=64:
            _fail('CODE_HASH_INVALID')
        if (type(row['evidence']) not in (tuple,list) or not row['evidence'] or
            any(type(x) is not str or not x.strip() for x in row['evidence'])):
            _fail('FUNCTION_EVIDENCE_REQUIRED')
        if type(row['signature_index']) is not int:
            _fail('SIGNATURE_INDEX_INVALID')
        graph.read_signature(row['signature_index'])
        matched=[(seg,sec) for seg,sec in enumerate(pe.sections,1)
                 if (sec['rva']<=row['rva'] and
                     row['rva']+row['length']<=sec['rva']+sec['raw_size'] and
                     sec['characteristics']&0x20000000)]
        if len(matched)!=1:
            _fail('NO_UNIQUE_EXECUTABLE_SECTION')
        seg,section=matched[0]
        offset=row['rva']-section['rva']
        file_offset=section['offset']+offset
        if (file_offset<0 or file_offset+row['length']>len(pe_bytes) or
            hashlib.sha256(pe_bytes[file_offset:file_offset+row['length']]).hexdigest()!=row['code_sha256']):
            _fail('CODE_BYTES_MISMATCH')
        spans.append((row['rva'],row['rva']+row['length'],row['id']))
        checked.append(dict(row,address={'segment':seg,'offset':offset}))
    spans.sort()
    if any(prev[1]>nxt[0] for prev,nxt in zip(spans,spans[1:])):
        _fail('OVERLAPPING_FUNCTION_RANGES')
    checked.sort(key=lambda f:(f['rva'],f['public_name'],f['id']))
    signatures={r['id']:{'address':r['address'],'type_index':r['signature_index'],
                'argument_type_indices':list(graph.read_signature(r['signature_index'])['parameters'])}
                for r in checked}
    parameter_plan=None
    if parameter_document is not None:
        from . import fresh_x86_parameter_names
        parameter_plan=fresh_x86_parameter_names.preflight(parameter_document,checked,graph)
    names={r['id']:r['public_name'] for r in checked}
    # S_GPROC32 uses source-qualified display/local name and native type index.
    rows=[{'id':r['id'],'name':r['name'],'length':r['length']} for r in checked]
    identity=(prepare_pdb_compiler(compiler,[module_name])[module_name] if compiler else None)
    mod, offsets=fresh_pdb_g3._module_symbols(module_name,rows,signatures,
                  strict_modules=True,compiler=identity,compiler_cpu=WINDOWS_X86.cv_compiler_cpu,
                  parameter_names=parameter_plan['qualified_names'] if parameter_plan else None)
    # S_PUB32 references are explicitly named in metadata; do not pretend
    # to have inferred linker-decorated names from a C++ display symbol.
    doc={'schema':fresh_metadata.SCHEMA_MODULE_STREAMS,
         'publics':[{'id':r['id'],'name':names[r['id']]} for r in checked],
         'functions':[{'id':r['id'],'name':r['name'],'module_id':module_name} for r in checked]}
    bindings={r['id']:{'address':r['address'],'flags':2,'function_id':r['id'],
                       'function_type_index':r['signature_index']} for r in checked}
    glob,pubs,crosswalk=fresh_pdb_g3._globals(doc,{'public_bindings':bindings},
                             {module_name:offsets},{module_name:1})
    # Independent framing/record linking before emitting candidate plan.
    if len(mod)<8 or mod[:4]!=b'\x04\0\0\0' or mod[-4:]!=b'\0'*4:
        _fail('MODULE_STREAM_FRAMING')
    module_rec=_decode_records(mod,4,len(mod)-4)
    global_rec=_decode_records(glob)
    for r in checked:
        start=offsets[r['id']]
        spans_at=[x for x in module_rec if x[0]==start]
        if len(spans_at)!=1 or spans_at[0][1]!=procedures.S_GPROC32:
            _fail('MODULE_FUNCTION_MISSING')
        _,_,body=spans_at[0]
        typ,offs,seg=struct.unpack_from('<IIH',body,24)
        if (typ,offs,seg)!=(r['signature_index'],r['address']['offset'],r['address']['segment']):
            _fail('MODULE_FUNCTION_MISMATCH')
    if len([r for r in global_rec if r[1]==0x110e])!=len(checked) or len([r for r in global_rec if r[1]==0x1125])!=len(checked):
        _fail('GLOBAL_RECORDS_MISSING')
    for r in checked:
        matches=[x for x in global_rec if x[1]==0x1125 and
            x[2][10:].rstrip(b'\0')==r['name'].encode('utf8')]
        # Overloaded display names may duplicate; verify by offset below.
        if not any(struct.unpack_from('<IH',x[2],4)==(offsets[r['id']],1) for x in matches):
            _fail('MODULE_REFERENCE_MISMATCH')
    return X86Symbols({'status':'X86_G7_SYMBOL_STREAMS_ONLY','pe_sha256':actual,
         'pe_rsds':pe_info['rsds'],'compiler':compiler,
         'parameter_document':parameter_document,
         'parameter_plan':parameter_plan,
         'source_functions':[{**r,'source_evidence_only':True} for r in checked],
         'tpi_sha256':hashlib.sha256(tpi).hexdigest(),
         'function_count':len(checked),'module_name':module_name,
         'module_offsets':offsets,'public_bindings':crosswalk,
         'module_sha256':hashlib.sha256(mod).hexdigest(),
         'globals_sha256':hashlib.sha256(glob).hexdigest()},
         mod,glob,tuple(pubs))

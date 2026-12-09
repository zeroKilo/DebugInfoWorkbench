"""Pass 5f: exact producer-module type-slot candidate differential.

Validate ONE already existing S_PROCREF-backed public module procedure slot.
Original mixed-family GSI, PSI, DBI and C13 line data are strictly immutable;
this never authorizes rebuilding producer-specific global indexes or lines.
"""
import struct

from .errors import PdbError
from .candidate_operation_extra import _pair_tpi, _base_report
from .candidate_differential import _require
from . import module_symbols, procedures


def compare_producer_module_type_slot(source, candidate, *, name, section, offset,
                                      type_index, max_streams=4096,
                                      max_type_bytes=64*1024*1024,
                                      max_records=200000,
                                      max_total_bytes=512*1024*1024):
    """Exact old/new differential, with independent module and GSI readback."""
    from .pdb import PDB
    _require(type(name)==str and 0<len(name.encode('utf-8'))<=1024 and '\0' not in name and
             type(section)==int and 0<section<=65535 and type(offset)==int and
             0<=offset<=0xffffffff and type(type_index)==int and type_index>=0x1000,
             'INVALID_PRODUCER_MODULE_IDENTITY')
    a,b,changed,ha,hb,old,new,old_rows,new_rows,mode,hs=_pair_tpi(
        source,candidate,max_streams=max_streams,max_type_bytes=max_type_bytes,
        max_records=max_records,max_total_bytes=max_total_bytes)
    _require(len(new_rows)==len(old_rows)+2 and type_index==old['end_index']+1,
             'PRODUCER_MODULE_EXPECTED_TWO_APPENDED_TYPES')
    type_map={r.index:r for r in new['records']}
    _require(type_map[old['end_index']].kind==procedures.LF_ARGLIST and
             type_map[type_index].kind==procedures.LF_PROCEDURE,
             'PRODUCER_MODULE_UNEXPECTED_NEW_TYPE_KINDS')
    decoded=procedures.decode_type(type_index,type_map)
    _require(not decoded.member and decoded.call==procedures.CV_CALL_NEAR_C and
             decoded.owner_type is None and decoded.this_type is None,
             'PRODUCER_MODULE_UNSUPPORTED_PROCEDURE_SIGNATURE')
    identity=(name,section,offset)
    with PDB(source) as pre, PDB(candidate) as post:
        original_profile=pre.inspect_producer_compatibility()
        candidate_profile=post.inspect_producer_compatibility()
        _require(original_profile['status']==candidate_profile['status']==
                 'producer_compatibility_scoped_readback',
                 'PRODUCER_MODULE_COMPATIBILITY_UNVERIFIED')
        _require(original_profile['gsi']==candidate_profile['gsi'] and
                 original_profile['module_count']==candidate_profile['module_count'] and
                 original_profile['modules_with_c13_lines']==candidate_profile['modules_with_c13_lines'] and
                 original_profile['c13_total_bytes']==candidate_profile['c13_total_bytes'],
                 'PRODUCER_MODULE_GLOBAL_OR_MODULE_METADATA_CHANGED')
        refs=module_symbols.references(pre,require_public=False)
        later_refs=module_symbols.references(post,require_public=False)
        publics={(p.name,p.segment,p.offset) for p in pre.publics()}
        _require(identity in publics and identity in {(p.name,p.segment,p.offset)
                                                        for p in post.publics()},
                 'PRODUCER_MODULE_NO_EXACT_PUBLIC')
        matches=[r for r in refs if (r.name,r.section,r.offset)==identity]
        _require(len(matches)==1 and matches[0].type_index==0,
                 'PRODUCER_MODULE_SOURCE_NOT_UNTYPED_UNIQUE')
        target=matches[0]
        _require(target.module_stream not in (1,2,3,4) and
                 target.module_stream<len(a) and
                 a[target.module_stream] is not None and
                 b[target.module_stream] is not None,
                 'PRODUCER_MODULE_INVALID_STREAM')
        _require(len(refs)==len(later_refs) and
                 {(r.name,r.section,r.offset,r.reference_offset,r.module_stream,
                   r.module_offset,r.module_index,r.type_field_offset)
                  for r in refs}==
                 {(r.name,r.section,r.offset,r.reference_offset,r.module_stream,
                   r.module_offset,r.module_index,r.type_field_offset)
                  for r in later_refs},
                 'PRODUCER_MODULE_REFERENCE_IDENTITIES_CHANGED')
        matched_after=[r for r in later_refs if
                       (r.name,r.section,r.offset,r.reference_offset)==
                       (name,section,offset,target.reference_offset)]
        _require(len(matched_after)==1 and matched_after[0].type_index==type_index,
                 'PRODUCER_MODULE_TARGET_TYPE_READBACK')
        _require(all(x.type_index==y.type_index for x,y in zip(refs,later_refs)
                     if x.reference_offset!=target.reference_offset),
                 'PRODUCER_MODULE_OTHER_REFERENCES_CHANGED')
        source_module=a[target.module_stream]
        candidate_module=b[target.module_stream]
        off=target.type_field_offset
        _require(len(source_module)==len(candidate_module) and
                 0<=off<=len(source_module)-4 and
                 struct.unpack_from('<I',source_module,off)[0]==0,
                 'PRODUCER_MODULE_SOURCE_SLOT_INVALID')
        expected=bytearray(source_module)
        struct.pack_into('<I',expected,off,type_index)
        _require(candidate_module==expected,'PRODUCER_MODULE_UNEXPECTED_MODULE_BYTES')
        allowed={2,target.module_stream}|({hs} if hs is not None else set())
        _require(changed==allowed,'PRODUCER_MODULE_UNEXPECTED_CHANGED_STREAMS')
        # Every non-target stream is byte-identical, notably mixed global GSI,
        # PSI, DBI, IPI, C11/C13 lines, original global records and publics.
        _require(all(a[i]==b[i] for i in range(len(a)) if i not in allowed),
                 'PRODUCER_MODULE_UNEXPECTED_UNMODELED_STREAM_CHANGE')
    report=_base_report('ONE_PRODUCER_MODULE_UNTYPED_PROCEDURE_SLOT',
                        ha,hb,changed,mode,old_rows,new_rows)
    report.update(procedure_identity={'name':name,'section':section,'offset':offset},
                  type_index=type_index,module_stream=target.module_stream,
                  module_index=target.module_index,reference_offset=target.reference_offset,
                  module_type_slot_offset=off,other_original_references_preserved=len(refs)-1,
                  producer_global_gsi_preserved=True,producer_psi_preserved=True,
                  producer_dbi_preserved=True,producer_line_data_preserved=True,
                  producer_compatibility_readback_verified=True,
                  independent_module_byte_patch_verified=True,
                  explicit_holds=['SOURCE_PROTOTYPE_NATIVE_ABI_UNCERTIFIED',
                     'SYNTHETIC_UNTYPED_COMPILER_TEST_SLOT_IS_NOT_ORIGINAL_COMPILER_OUTPUT',
                     'NO_GSI_PSI_DBI_OR_C13_REBUILD_AUTHORIZATION',
                     'ONLY_ONE_EXISTING_EXACT_PUBLIC_S_PROCREF_BACKED_TYPE_SLOT',
                     'NO_GENERAL_GRAPH_REINDEX_OR_AUTOMATIC_SEED_PROMOTION'])
    return report

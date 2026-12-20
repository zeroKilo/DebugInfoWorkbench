"""Read-only inventory of original S_PROCREF records, including unbacked historical entries.

Never manufactures a backing S_[GL]PROC32 or derives types/ranges from publics.
The strict procedure_references() writer-facing reader remains unchanged.
"""
from collections import Counter
import struct
from . import module_symbols, procedures
from .errors import PdbError


def inspect(pdb, *, max_references=100000, max_symbol_bytes=64*1024*1024):
    if any(type(v) is not int or v < 1 for v in (max_references,max_symbol_bytes)):
        raise PdbError('LEGACY_PROCREF_INVALID_BUDGET')
    stream_id=pdb.dbi()['symbol_stream']
    if stream_id==0xffff or stream_id>=len(pdb.msf.streams):
        raise PdbError('LEGACY_PROCREF_MISSING_GLOBAL_STREAM')
    raw=pdb.msf.read_stream(stream_id)
    if raw is None or len(raw)>max_symbol_bytes:
        raise PdbError('LEGACY_PROCREF_GLOBAL_SIZE_BUDGET')
    try:
        spans=procedures._raw_spans(raw,1)
    except PdbError:
        spans=procedures._raw_spans(raw,4)
    mods=module_symbols.modules(pdb)
    entries=[];cache={}; counts=Counter()
    scope_cache={}
    for start,end,kind in spans:
        if kind!=module_symbols.S_PROCREF:
            continue
        if len(entries)>=max_references:
            raise PdbError('LEGACY_PROCREF_REFERENCE_BUDGET')
        body=raw[start+4:end]
        if len(body)<11:
            raise PdbError('LEGACY_PROCREF_TRUNCATED_RECORD')
        checksum,modoff,imod=struct.unpack_from('<IIH',body)
        term=body.find(b'\0',10)
        if term<10:
            raise PdbError('LEGACY_PROCREF_UNTERMINATED_NAME')
        tail=body[term+1:]
        if tail not in (b'',b'\xf1',b'\xf2\xf1',b'\xf3\xf2\xf1',b'\0',b'\0\0',b'\0\0\0'):
            raise PdbError('LEGACY_PROCREF_NONCANONICAL_PADDING')
        try:name=body[10:term].decode('utf-8','strict')
        except UnicodeError as exc:raise PdbError('LEGACY_PROCREF_INVALID_NAME') from exc
        entry=dict(name=name,reference_offset=start,reference_kind='S_PROCREF',
                   raw_imod=imod,module_offset=modoff,checksum=checksum,
                   module_index=None,module_stream=None,module_name=None,
                   status='held',reason=None,backing_procedure=None)
        if not 1<=imod<=len(mods):
            entry['reason']='IMOD_OUT_OF_RANGE'
        else:
            mod=mods[imod-1]
            entry.update(module_index=mod.index,module_stream=mod.stream,module_name=mod.name)
            if mod.stream==0xffff:
                entry['reason']='MISSING_MODULE_STREAM'
            else:
                if mod.stream not in cache:
                    cache[mod.stream]=pdb.msf.read_stream(mod.stream)
                try:
                    procname,section,offs,length,typ,typeoff,rec_kind,scope_end=module_symbols._record_at(
                        cache[mod.stream],modoff,mod.symbol_bytes,scope_cache=scope_cache)
                except (PdbError,TypeError,IndexError,struct.error):
                    entry['reason']='BACKING_PROCEDURE_UNRESOLVED'
                else:
                    if procname!=name:
                        entry['reason']='BACKING_PROCEDURE_NAME_MISMATCH'
                    else:
                        entry['status']='supported'
                        entry['backing_procedure']=dict(name=procname,section=section,
                            offset=offs,length=length,type_index=typ,type_field_offset=typeoff,
                            record_kind=rec_kind,record_end=scope_end)
        counts[entry['status']]+=1
        if entry['reason'] is not None: counts[entry['reason']]+=1
        entries.append(entry)
    return {'status':'READ_ONLY_REFERENCE_INVENTORY','global_symbol_stream':stream_id,
            'reference_count':len(entries),'counts':dict(sorted(counts.items())),
            'entries':entries,'strict_backed_writer_gate_unchanged':True,
            'write_authorized':False,'source_semantics_certified':False,
            'explicit_holds':['HISTORICAL_UNBACKED_PROCEDURES_NOT_WRITABLE',
                              'PUB32_DOES_NOT_IMPLY_BACKING_PROCEDURE']}

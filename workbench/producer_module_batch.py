"""Step 4E: two-to-four pre-existing module procedure type slots, one signature.

Producer-preserving: append one primitive near-C LF_ARGLIST/LF_PROCEDURE pair
and edit only exact existing S_PROCREF-backed S_[GL]PROC32 type fields. No new
module/global symbols, DBI changes, GSI/PSI rebuild or native ABI assertions.
"""
from pathlib import Path
import os
import tempfile
from .errors import PdbError
from .candidate_transaction import _sha, _HASH
from . import editing, module_symbols, procedures


def _rows(associations):
    if not isinstance(associations,(list,tuple)) or not 2<=len(associations)<=4:
        raise PdbError('MODULE_BATCH_INVALID_ROW_COUNT')
    required={'name','section','offset','module_index','reference_offset','evidence'}
    clean=[];seen=set()
    for row in associations:
        if type(row) is not dict or set(row)!=required:
            raise PdbError('MODULE_BATCH_INVALID_ROW_FIELDS')
        name,sec,off,imod,ref=(row[k] for k in
            ('name','section','offset','module_index','reference_offset'))
        proof=row['evidence']
        if (type(name) is not str or not 0<len(name.encode('utf8'))<=1024 or '\0' in name or
            type(sec) is not int or not 0<sec<=65535 or
            type(off) is not int or not 0<=off<=0xffffffff or
            type(imod) is not int or not 0<=imod<=65534 or
            type(ref) is not int or not 0<=ref<=0xffffffff or
            type(proof) is not str or not proof.strip() or
            len(proof.encode('utf8'))>2048):
            raise PdbError('MODULE_BATCH_INVALID_ROW_OR_EVIDENCE')
        key=(name,sec,off,imod,ref)
        if key in seen:raise PdbError('MODULE_BATCH_DUPLICATE_ROW')
        seen.add(key);clean.append(dict(row))
    clean.sort(key=lambda r:(r['section'],r['offset'],r['name'],
                            r['module_index'],r['reference_offset']))
    return clean


def publish(source, output, *, expected_source_sha256, associations,
            return_type, parameters=(), signature_evidence=()):
    source=Path(source).resolve(strict=True)
    output=Path(output).absolute()
    if type(expected_source_sha256) is not str or not _HASH.fullmatch(expected_source_sha256):
        raise PdbError('MODULE_BATCH_INVALID_PIN')
    if (source==output or output.exists() or output.is_symlink() or
        not output.parent.is_dir()):
        raise PdbError('MODULE_BATCH_OUTPUT_MUST_BE_NEW_FILE')
    clean=_rows(associations)
    if type(return_type) is not str or return_type not in set(editing.BUILTINS)|{'void'}:
        raise PdbError('MODULE_BATCH_RETURN_MUST_BE_PRIMITIVE')
    if (not isinstance(parameters,(tuple,list)) or len(parameters)>16 or
        any(type(x) is not str or x not in editing.BUILTINS for x in parameters)):
        raise PdbError('MODULE_BATCH_PARAMETERS_MUST_BE_PRIMITIVE')
    if (not isinstance(signature_evidence,(tuple,list)) or
        not 1<=len(signature_evidence)<=8 or
        any(type(x) is not str or not x.strip() or len(x.encode('utf8'))>2048
            for x in signature_evidence)):
        raise PdbError('MODULE_BATCH_SIGNATURE_EVIDENCE_REQUIRED')
    if _sha(source)!=expected_source_sha256:
        raise PdbError('MODULE_BATCH_STALE_SOURCE')
    from .pdb import PDB
    with PDB(source) as before:
        refs=module_symbols.references(before,require_public=False)
        pubcounts={}
        for p in before.publics():
            key=(p.name,p.segment,p.offset)
            pubcounts[key]=pubcounts.get(key,0)+1
        selected=[]
        for row in clean:
            k=(row['name'],row['section'],row['offset'],row['module_index'],
               row['reference_offset'])
            matches=[x for x in refs if (x.name,x.section,x.offset,x.module_index,
                                          x.reference_offset)==k]
            if len(matches)!=1 or matches[0].type_index!=0:
                raise PdbError('MODULE_BATCH_NO_EXACT_UNTYPED_REFERENCE')
            if pubcounts.get(k[:3],0)>1:
                raise PdbError('MODULE_BATCH_AMBIGUOUS_PUBLIC')
            selected.append(matches[0])
        if not any(pubcounts.get((r.name,r.section,r.offset))==1 for r in selected):
            raise PdbError('MODULE_BATCH_REQUIRES_PUBLIC_ANCHOR')
        if len({r.module_stream for r in selected})!=1:
            raise PdbError('MODULE_BATCH_MULTI_MODULE_STREAM_UNSUPPORTED')
        if len({(x.module_stream,x.type_field_offset) for x in selected})!=len(selected):
            raise PdbError('MODULE_BATCH_OVERLAPPING_SLOTS')
        sid=selected[0].module_stream
        dbi=before.dbi()
        if sid in {2,3,4,dbi['global_stream'],dbi['public_stream'],dbi['symbol_stream']} or sid<5:
            raise PdbError('MODULE_BATCH_MODULE_STREAM_CONFLICT')
        snap,_=before.reference_graph_tpi()
        validation=before.validate_reference_graph(snap)
        if validation['source_sha256']!=expected_source_sha256:
            raise PdbError('MODULE_BATCH_GRAPH_PIN_MISMATCH')
        first_append=before.tpi()['end_index']
    fd, name=tempfile.mkstemp(prefix='.wb4e-',suffix='.pdb',dir=output.parent)
    os.close(fd);temp=Path(name);temp.unlink()
    published=False
    try:
        editor=editing.Editor(source)
        typ=editor.add_procedure_type(return_type,tuple(parameters),
                         evidence=tuple(signature_evidence))
        if typ!=first_append+1 or len(editor.appends)!=2 or editor.replacements:
            raise PdbError('MODULE_BATCH_UNEXPECTED_SIGNATURE_SHAPE')
        for row,ref in zip(clean,selected):
            if ref.module_stream not in editor._module_data:
                with PDB(source) as before:
                    editor._module_data[ref.module_stream]=before.msf.read_stream(ref.module_stream)
            editor._module_data[ref.module_stream]=module_symbols.patch_module_type(
                editor._module_data[ref.module_stream],ref,typ)
            editor.module_links.append({
                'identity':(ref.name,ref.section,ref.offset),
                'type_index':typ,'module_stream':ref.module_stream,
                'field_offset':ref.type_field_offset,'module_index':ref.module_index,
                'module_offset':ref.module_offset,'reference_offset':ref.reference_offset,
                'original_type':0})
            editor.operations.append({'action':'associate_verified_procedure',
                'identity':(ref.name,ref.section,ref.offset),
                'index':typ,'module_stream':ref.module_stream,
                'status':'CANDIDATE_ONLY','evidence':[row['evidence']]})
        if (len(editor.module_links)!=len(clean) or editor.direct_links or
            editor.public_links or len(editor.operations)!=len(clean)+1):
            raise PdbError('MODULE_BATCH_UNEXPECTED_EDITOR_MUTATIONS')
        result=editor.save(temp)
        if not result.get('passed'):
            raise PdbError('MODULE_BATCH_EDITOR_VALIDATION_FAILED')
        expected=[{k:r[k] for k in ('name','section','offset','module_index','reference_offset')}
                  for r in clean]
        from .producer_module_batch_differential import compare
        differential=compare(source,temp,associations=expected,type_index=typ)
        if (differential['source_sha256']!=expected_source_sha256 or
            differential['source_type_count']+2!=differential['candidate_type_count'] or
            differential['association_count']!=len(clean)):
            raise PdbError('MODULE_BATCH_INDEPENDENT_DIFF_FAILED')
        with PDB(temp) as candidate:
            graph,_=candidate.reference_graph_tpi()
            checked=candidate.validate_reference_graph(graph)
            signature=procedures.decode_type(typ,{r.index:r for r in candidate.tpi()['records']})
            expected_ret=3 if return_type=='void' else editing.BUILTINS[return_type][0]
            expected_params=tuple(editing.BUILTINS[x][0] for x in parameters)
            if (checked['source_sha256']!=differential['candidate_sha256'] or
                signature.member or signature.return_type!=expected_ret or
                signature.parameters!=expected_params or
                signature.call!=procedures.CV_CALL_NEAR_C):
                raise PdbError('MODULE_BATCH_CANDIDATE_TYPE_OR_GRAPH_FAILED')
        if (_sha(source)!=expected_source_sha256 or
            _sha(temp)!=differential['candidate_sha256']):
            raise PdbError('MODULE_BATCH_CONCURRENT_SOURCE_OR_CANDIDATE_CHANGE')
        os.link(temp,output)
        published=True
        return dict(status='validated_candidate_published',
            scope='BOUNDED_S_PROCREF_BACKED_PRODUCER_MODULE_BATCH',
            source_sha256=expected_source_sha256,
            candidate_sha256=differential['candidate_sha256'],
            association_count=len(clean),new_procedure_type_index=typ,
            module_streams=differential['module_streams'],
            changed_logical_streams=differential['changed_logical_streams'],
            public_anchor_count=differential['public_anchor_count'],
            independently_validated=True,original_producer_indexes_unchanged=True,
            atomic_no_overwrite_publication=True,
            native_abi_certified=False,whole_pdb_dependency_closure_certified=False,
            seed_promotion_authorized=False,explicit_holds=differential['explicit_holds'])
    except BaseException:
        if published:output.unlink(missing_ok=True)
        raise
    finally:
        temp.unlink(missing_ok=True)

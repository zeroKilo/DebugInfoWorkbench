"""V5-03 independent raw-member signature checks atop Pass 4c symbol oracle.

Does NOT call the producer serializer, its normalized row helper, or its
success report. All expectations are supplied by the independent caller.
"""
import struct
from .errors import PdbError
from . import procedures, codeview, editing, pdb
from .candidate_operation_extra import compare_procedure_batch_association


def _check(predicate, reason):
    if not predicate:
        raise PdbError('HETEROGENEOUS_MEMBER_DIFFERENTIAL_'+reason)


def compare(source, candidate, *, associations):
    if type(associations) not in (list,tuple) or not 1<=len(associations)<=4:
        _check(False,'ROW_COUNT')
    keys={'name','section','offset','module_index','length','type_index',
          'owner_index','owner_name','this_const','return_type','parameters'}
    for r in associations:
        _check(type(r) is dict and keys<=set(r),'INVALID_ROW')
        _check(type(r['this_const']) is bool,'INVALID_CONST')
    expectations=[{k:r[k] for k in ('name','section','offset','module_index','length','type_index')}
                  for r in associations]
    symbol_report=compare_procedure_batch_association(source,candidate,
                                                       associations=expectations)
    canonical=sorted(associations,
                     key=lambda x:(x['section'],x['offset'],x['name'],x['module_index']))
    with pdb.PDB(source) as before,pdb.PDB(candidate) as after:
        initial=before.tpi();new=after.tpi()
        old_end=initial['end_index']
        originals={r.index:r for r in initial['records']}
        current={r.index:r for r in new['records']}
        cursor=old_end
        for r in canonical:
            owner_idx=r['owner_index']
            owner=originals.get(owner_idx)
            _check(owner is not None and
                   owner.kind in (codeview.LF_CLASS,codeview.LF_STRUCTURE) and
                   owner.name==r['owner_name'], 'ORIGINAL_OWNER_IDENTITY')
            _check(current[owner_idx]==owner,'ORIGINAL_OWNER_MUTATED')
            _check(type(r['return_type']) is str and (r['return_type']=='void' or r['return_type'] in editing.BUILTINS),
                   'RETURN_NOT_SUPPORTED')
            params=r['parameters']
            _check(type(params) in (list,tuple) and all(type(p) is str and p in editing.BUILTINS for p in params),
                   'PARAMETERS_NOT_SUPPORTED')
            expected_types=tuple(editing.BUILTINS[p][0] for p in params)
            return_idx=3 if r['return_type']=='void' else editing.BUILTINS[r['return_type']][0]
            arg_index=cursor
            arg=current.get(cursor)
            _check(arg is not None and arg.kind==procedures.LF_ARGLIST,
                   'ARGLIST_NOT_CONTIGUOUS')
            _check(len(arg.payload)>=4 and struct.unpack_from('<I',arg.payload)[0]==len(params),
                   'ARGLIST_COUNT')
            _check(arg.payload[4:4+4*len(params)]==b''.join(struct.pack('<I',i) for i in expected_types),
                   'ARGLIST_TARGETS')
            cursor+=1
            receiver=owner_idx
            if r['this_const']:
                mod=current.get(cursor)
                _check(mod is not None and mod.kind==procedures.LF_MODIFIER,
                       'CONST_MODIFIER_MISSING')
                target,c,volatile=procedures.decode_modifier(cursor,current)
                _check(target==owner_idx and c and not volatile,
                       'CONST_MODIFIER_TARGET')
                receiver=cursor;cursor+=1
            pointer=current.get(cursor)
            _check(pointer is not None and pointer.kind==procedures.LF_POINTER,
                   'THIS_POINTER_MISSING')
            _check(len(pointer.payload)==8 and struct.unpack_from('<I',pointer.payload)[0]==receiver,
                   'THIS_POINTER_TARGET')
            ptr_index=cursor;cursor+=1
            idx=r['type_index']
            _check(idx==cursor,'METHOD_INDEX_NOT_CONTIGUOUS')
            member=current.get(idx)
            _check(member is not None and member.kind==procedures.LF_MFUNCTION,
                   'METHOD_RECORD_KIND')
            _check(len(member.payload)==24, 'METHOD_PAYLOAD_LENGTH')
            ret,owner_wire,this_wire,call,attr,nparams,arg_wire,adjust=(
                struct.unpack_from('<IIIBBHIi',member.payload))
            _check((ret,owner_wire,this_wire,call,attr,nparams,arg_wire,adjust)==
                   (return_idx,owner_idx,ptr_index,0,0,len(params),
                    arg_index,0),
                   'METHOD_WIRE_FIELDS')
            # TypeIndex namespace and method-owner semantics are decoded from
            # the *saved candidate*, not the Editor's staged records.
            decoded=procedures.decode_type(idx,current)
            _check(decoded.member and decoded.owner_type==owner_idx and
                   decoded.receiver_const==r['this_const'] and
                   decoded.owner_forward==owner.forward and
                   decoded.return_type==return_idx and decoded.parameters==expected_types and
                   decoded.call==procedures.CV_CALL_NEAR_C and decoded.this_adjust==0,
                   'METHOD_STRICT_DECODE')
            cursor+=1
        _check(cursor==new['end_index'] and
               len(new['records'])-len(initial['records'])==
               sum(4 if r['this_const'] else 3 for r in canonical),
               'EXTRA_APPENDED_TYPES')
    symbol_report.update(scope='BOUNDED_HETEROGENEOUS_NEAR64_MEMBER_ASSOCIATION',
                         method_count=len(canonical),
                         every_method_owner_and_receiver_independently_decoded=True,
                         historical_symbols_and_producer_prefix_preserved=True,
                         full_native_ABI_certified=False)
    return symbol_report

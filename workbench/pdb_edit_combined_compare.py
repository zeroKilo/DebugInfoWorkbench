"""Independent exact record and stream oracle for the combined edit plan."""
import hashlib
import struct
from . import codeview, procedures, editing
from pathlib import Path

from .errors import PdbError
from .msf import MSF
from .pdb_edit_compare import _numeric, compare_expected_tpi, compare_stream_changes
from .public_append_differential import _compare_public_append
from .pdb import PDB
from .pdb_edit_stream_roles import _check_public_stream_roles, _check_type_stream_roles, _check_block_roles
from .pdb_edit_fixed_compare import _expected_field, _expected_field_chain
from .pdb_edit_resize_compare import _field, _expected_owner, _field_fragments
from .types import TypeIndex
from .udt_member_rename_differential import _records
from .util import file_sha256


def _reject(reason):
    raise PdbError('PDB_EDIT_COMBINED_COMPARE_' + reason)

def _padding(length):
    return bytes(0xf0+i for i in range((-length)%4,0,-1))

def _record(kind, body):
    raw = kind.to_bytes(2,'little') + body
    raw += _padding(len(raw)+2)
    if len(raw) > 0xffff:
        _reject('RECORD_LENGTH')
    return len(raw).to_bytes(2,'little') + raw

def _label(name):
    return name.encode('utf-8') + b'\0'

def _expected_addition(r):
    # Independently encode the bounded native records from explicit declarations.
    fi = r['field_list_index']
    leaves = []
    if r['kind'] == 'structure':
        members = r['members']
        for m in members:
            leaves.append(struct.pack('<HHI',0x150d,3,m['type_index']) + _numeric(m['offset']) + _label(m['name']))
        owner = _record(0x1505,struct.pack('<HHIII',len(members),0,fi,0,0)+_numeric(r['size'])+_label(r['name']))
    elif r['kind'] == 'enum':
        for label,value in r['enumerators']:
            leaves.append(struct.pack('<HH',0x1502,3) + _numeric(value) + _label(label))
        owner = _record(0x1507,struct.pack('<HHII',len(r['enumerators']),0,r['underlying'],fi)+_label(r['name']))
    else:
        _reject('ADDITION_KIND')
    # Split into LF_FIELDLIST fragments: at most 65524 padded leaf bytes per
    # fragment; a non-final fragment ends with LF_INDEX (0x1404, reserved 0,
    # target = index of the next fragment).
    sizes=[(len(leaf)+3)&~3 for leaf in leaves]
    total=sum(sizes);chunks=[];start=0
    while total>65532:
        used=0;stop=start
        while stop<len(leaves) and used+sizes[stop]<=65524:
            used+=sizes[stop];stop+=1
        chunks.append(leaves[start:stop]);total-=used;start=stop
    chunks.append(leaves[start:])
    records=[]
    for number,chunk in enumerate(chunks):
        body=b''
        for leaf in chunk:
            body+=leaf+_padding(len(leaf))
        if number+1<len(chunks):
            body+=struct.pack('<HHI',0x1404,0,fi+number+1)
        records.append(_record(0x1203,body))
    return records,owner

def compare_combined(source, candidate, plan, *, budget=None):
    from .pdb_edit_budget import _budget
    budget = _budget(budget)
    source, candidate = Path(source).resolve(strict=True), Path(candidate).resolve(strict=True)
    if source.samefile(candidate):
        _reject('SAME_FILE')
    if source.stat().st_size > budget.source_bytes or candidate.stat().st_size > budget.candidate_bytes:
        _reject('FILE_BUDGET')
    if plan.get('publics') and (source.stat().st_size>budget.public_source_bytes or candidate.stat().st_size>budget.public_candidate_bytes):
        _reject('PUBLIC_FILE_BUDGET')
    sh, ch = file_sha256(source), file_sha256(candidate)
    if sh != plan['source_sha256']:
        _reject('SOURCE_PIN')
    with MSF(source) as a, MSF(candidate) as b:
        if len(a.streams) != len(b.streams) or len(a.streams) > budget.stream_count:
            _reject('STREAM_COUNT')
        if any(sum(s[0] for s in msf.streams if s is not None) > budget.logical_bytes for msf in (a,b)):
            _reject('STREAM_BUDGET')
        if plan.get('publics'):
            for msf,limit in ((a,budget.source_index_bytes),(b,budget.candidate_index_bytes)):
                for i in (plan['publics']['symbol_stream'],plan['publics']['public_stream']):
                    if type(i) is not int or not 5<=i<len(msf.streams) or msf.stream_size(i) is None or msf.stream_size(i)>limit:
                        _reject('PUBLIC_INDEX_BYTE_BUDGET')
        for msf, limit in ((a, budget.tpi_records), (b, budget.candidate_tpi_records)):
            size = msf.stream_size(2)
            if size is None or size < 56:
                _reject('TPI_HEADER')
            header = msf.read_stream_range(2, 0, 56)
            first, end = struct.unpack_from('<II', header, 8)
            if first != 0x1000 or not first <= end <= first + limit:
                _reject('TPI_RECORD_BUDGET')
        x = [a.read_stream(i) for i in range(len(a.streams))]
        y = [b.read_stream(i) for i in range(len(b.streams))]
    original, meta = _records(x[2])
    observed, post = _records(y[2])
    old_types, new_types = TypeIndex(meta['records']), TypeIndex(post['records'])
    expected, named, fields = list(original), {}, set()
    for r in plan['owners']:
        oi, fi = r['index'], r['field_list_index']
        old, new = old_types.get(oi), new_types.get(oi)
        if old is None or new is None or old.forward or new.forward:
            _reject('OWNER_IDENTITY')
        if (old.name, old.size, old.field_list) != (r['name'],r['old_size'],fi) or (new.name,new.size,new.field_list) != (r['name'],r['size'],fi):
            _reject('OWNER_LAYOUT')
        raw, field = original[oi-0x1000], original[fi-0x1000]
        if hashlib.sha256(raw).hexdigest() != r['record_sha256'] or hashlib.sha256(field).hexdigest() != r['field_list_sha256']:
            _reject('RECORD_PIN')
        f, g = r['fixed'], r['growth']
        chain = None if f is None else f.get('field_list_chain')
        gfrag = g is not None and bool(g.get('growth_fragments'))
        desired = None
        if gfrag:
            if f is not None or chain is not None or len(expected) != len(original):
                _reject('GROWTH_FRAGMENT_STATE')
            recs = _field_fragments(field, g, 0x1000 + len(original))
            if len(recs) != g['growth_fragments']:
                _reject('GROWTH_FRAGMENT_COUNT')
            if recs[0] != field:
                expected[fi - 0x1000] = recs[0]
                fields.add(fi)
            for rec in recs[1:]:
                expected.append(rec)
                fields.add(0x1000 + len(expected) - 1)
        elif chain:
            if g is not None:
                _reject('CONTINUED_GROWTH_HELD')
            raws = [original[ix - 0x1000] for ix in chain]
            pins = f.get('field_list_chain_pins') or []
            if len(pins) != len(chain) or any(hashlib.sha256(rw).hexdigest() != pin for rw, pin in zip(raws, pins)):
                _reject('CHAIN_PIN')
            wanted = _expected_field_chain(raws, f, chain)
            for ix, rec in zip(chain, wanted):
                if rec != original[ix - 0x1000]:
                    expected[ix - 0x1000] = rec
                    fields.add(ix)
        else:
            desired = _expected_field(field, f) if f is not None else field
            if g is not None:
                # Independently reconstruct the append after fixed edits, retaining
                # the original root-member offsets and final desired declarations.
                layout = g if f is None else dict(g, original_members=f['desired_members'], members=r['members'])
                desired = _field(desired, layout)
        count = len(r['members'])
        owner = raw[:4] + count.to_bytes(2,'little') + raw[6:]
        if g is not None:
            if count > budget.resize_members:
                _reject('FINAL_RESIZE_MEMBER_BUDGET')
            owner = _expected_owner(raw, r)
        if owner != raw:
            expected[oi-0x1000] = owner
            named[oi] = r['name']
        if chain is None and desired is not None and desired != field:
            expected[fi-0x1000] = desired
            fields.add(fi)
        members, complete = new_types.members(new, allow_nested=False,
                                              follow_continuations=chain is not None or gfrag)
        if not complete or [dict(name=m.name, type_index=m.type_index, offset=m.offset) for m in members] != r['members']:
            _reject('CANDIDATE_MEMBER_INVENTORY')
    additions = plan.get('additions',[])
    for r in additions:
        fi,oi = r['field_list_index'],r['index']
        fields_list,owner = _expected_addition(r)
        if fi != 0x1000+len(expected) or oi != fi+len(fields_list):
            _reject('APPEND_INDEX')
        expected.extend(fields_list)
        expected.append(owner)
        named[oi] = r['name']
        fields.update(range(fi,oi))
        new = new_types.get(oi)
        if new is None or new.forward or new.name != r['name'] or new.field_list != fi:
            _reject('APPEND_IDENTITY')
        if r['kind'] == 'structure':
            members,complete = new_types.members(new,allow_nested=False,follow_continuations=True)
            if new.size != r['size'] or not complete or [dict(name=m.name,type_index=m.type_index,offset=m.offset) for m in members] != r['members']:
                _reject('APPEND_LAYOUT')
        else:
            values,complete = new_types._fieldlist_rows(fi,allow_nested=True,follow_continuations=True)
            if not complete or any(v.kind != 0x1502 for v in values) or [[v.name,v.offset] for v in values] != r['enumerators']:
                _reject('APPEND_ENUM_VALUES')
    completions = plan.get('completions',[])
    for r in completions:
        oi,fi = r['index'],r['field_list_index']
        if not 0x1000 <= oi < 0x1000+len(original) or fi != 0x1000+len(expected):
            _reject('COMPLETION_INDEX')
        old,new = old_types.get(oi),new_types.get(oi)
        raw = original[oi-0x1000]
        if (old is None or new is None or not old.forward or new.forward or old.name!=r['name'] or new.name!=old.name
                or old.kind!=r['native_kind'] or new.kind!=old.kind or old.field_list or new.field_list!=fi
                or hashlib.sha256(raw).hexdigest()!=r['record_sha256']):
            _reject('COMPLETION_IDENTITY')
        suffix = _label(r['name']) + (_label(r['unique_name']) if r['unique_name'] else b'')
        opts = r['options']
        if opts not in (0,0x200) or bool(opts)!=bool(r['unique_name']):
            _reject('COMPLETION_OPTIONS')
        fields_list,_ = _expected_addition(r)
        if len(fields_list)!=1:
            _reject('COMPLETION_FIELD_FRAGMENTS')
        field=fields_list[0]
        if r['kind']=='structure':
            initial = _record(old.kind,struct.pack('<HHIII',0,opts|0x80,0,0,0)+_numeric(0)+suffix)
            owner = _record(old.kind,struct.pack('<HHIII',len(r['members']),opts,fi,0,0)+_numeric(r['size'])+suffix)
            members,complete = new_types.members(new,allow_nested=False)
            if new.size!=r['size'] or not complete or [dict(name=m.name,type_index=m.type_index,offset=m.offset) for m in members]!=r['members']:
                _reject('COMPLETION_LAYOUT')
        else:
            initial = _record(0x1507,struct.pack('<HHII',0,opts|0x80,r['underlying'],0)+suffix)
            owner = _record(0x1507,struct.pack('<HHII',len(r['enumerators']),opts,r['underlying'],fi)+suffix)
            values,complete = codeview.parse_fieldlist(new_types.get(fi).payload)
            if not complete or any(v.kind!=0x1502 for v in values) or [[v.name,v.offset] for v in values]!=r['enumerators']:
                _reject('COMPLETION_ENUM_VALUES')
        if raw!=initial:
            _reject('COMPLETION_ORIGINAL_BYTES')
        expected[oi-0x1000]=owner
        expected.append(field)
        named[oi]=r['name']
        fields.add(fi)
    procedure=plan.get('procedure')
    procs=procedure if type(procedure) is list else [procedure] if procedure else []
    if len(procs)>budget.procedure_rows:
        _reject('PROCEDURE_ROW_BUDGET')
    source_types={r.index:r for r in meta['records']}
    candidate_types={r.index:r for r in post['records']}
    for proc in procs:
        d=proc['declaration']
        ret=3 if d['return_type']=='void' else editing.BUILTINS[d['return_type']][0]
        args=[editing.BUILTINS[v][0] for v in d['parameters']]
        ai=0x1000+len(expected); pi=ai+1
        if (ai,pi,ret,args)!=(proc['argument_index'],proc['index'],proc['return_type_index'],proc['parameter_type_indices']):
            _reject('PROCEDURE_SIGNATURE_PLAN')
        expected.append(_record(0x1201,len(args).to_bytes(4,'little')+b''.join(v.to_bytes(4,'little') for v in args)))
        expected.append(_record(0x1008,ret.to_bytes(4,'little')+b'\0\0'+len(args).to_bytes(2,'little')+ai.to_bytes(4,'little')))
        fields.update((ai,pi))
        decoded=procedures.decode_type(pi,candidate_types)
        if decoded.member or decoded.call or decoded.function_options or decoded.variadic or decoded.return_type!=ret or decoded.parameters!=tuple(args):
            _reject('PROCEDURE_SIGNATURE_READBACK')
    if plan['owners'] or additions or completions or procs:
        with PDB(source) as pdb:
            _check_type_stream_roles(pdb, _reject)
    if expected != observed:
        _reject('UNEXPECTED_TYPE_RECORD_BYTES')
    public_plan=plan.get('publics')
    type_view=list(y)
    symbol_roles=set()
    direct_starts=set()
    if procs:
        with PDB(source) as pdb:
            dbi=pdb.dbi()
            _check_public_stream_roles(pdb,{dbi['symbol_stream']},_reject)
        machine=int.from_bytes(x[3][58:60],'little')
        if machine not in (0x14c,0x8664):
            _reject('PROCEDURE_SOURCE_MACHINE')
        primitives={v[0] for v in editing.BUILTINS.values()}
        if machine==0x14c:
            primitives={i for i in primitives if i<0x100}
        sid=dbi['symbol_stream']
        if not 5<=sid<len(x) or sid in (dbi['public_stream'],dbi['global_stream']):
            _reject('PROCEDURE_STREAM_ROLE')
        raw=x[sid]
        if raw is None:
            _reject('PROCEDURE_STREAM_PIN')
        stream_pin=hashlib.sha256(raw).hexdigest()
        # Independently walk packed symbol frames and exact encoded identities.
        pos=0; matches={}; checked_types=set()
        while pos<len(raw):
            if pos+4>len(raw):
                _reject('PROCEDURE_SYMBOL_FRAMING')
            size=int.from_bytes(raw[pos:pos+2],'little'); end=pos+2+size
            kind=int.from_bytes(raw[pos+2:pos+4],'little')
            if size<2 or end>len(raw):
                _reject('PROCEDURE_SYMBOL_FRAMING')
            if kind in (0x110f,0x1110):
                if end-pos<40 or b'\0' not in raw[pos+39:end]:
                    _reject('PROCEDURE_SYMBOL_BODY')
                name=raw[pos+39:end].split(b'\0',1)[0]
                section=int.from_bytes(raw[pos+36:pos+38],'little')
                offset=int.from_bytes(raw[pos+32:pos+36],'little')
                if public_plan:
                    tail=raw[pos+39+len(name):end]
                    if not section or not name or len(tail)>4 or any(tail):
                        _reject('SHARED_PROCEDURE_BODY')
                    try:
                        name.decode('utf-8','strict')
                    except UnicodeDecodeError:
                        _reject('SHARED_PROCEDURE_NAME')
                    direct_starts.add(pos)
                    prior_index=int.from_bytes(raw[pos+28:pos+32],'little')
                    if prior_index and prior_index not in checked_types:
                        prior=procedures.decode_type(prior_index,source_types)
                        if (prior.member or prior.call or prior.function_options or prior.variadic
                                or prior.return_type not in primitives|{3} or not set(prior.parameters)<=primitives):
                            _reject('SHARED_PROCEDURE_SIGNATURE')
                        checked_types.add(prior_index)
                matches.setdefault((name,section,offset),[]).append((pos,end,kind))
            pos=end
        desired=bytearray(raw); seen=set()
        actual={}
        for r in procedures.direct_records(y[sid]):
            actual.setdefault((r.name,r.segment,r.offset),[]).append(r)
        for proc in procs:
            d=proc['declaration'];old=d.get('expected_type_index',0)
            if proc['symbol_stream']!=sid or proc['symbol_sha256']!=stream_pin:
                _reject('PROCEDURE_STREAM_PIN')
            hit=matches.get((d['name'].encode('utf-8'),d['section'],d['offset']),[])
            if hit!=[(proc['record_start'],proc['record_end'],proc['symbol_kind'])]:
                _reject('PROCEDURE_IDENTITY')
            pos,end,_=hit[0]; slot=pos+28
            if slot in seen or slot!=proc['type_slot'] or int.from_bytes(raw[slot:slot+4],'little')!=old or hashlib.sha256(raw[pos:end]).hexdigest()!=d['record_sha256']:
                _reject('PROCEDURE_RECORD_PIN')
            if proc['return_type_index'] not in primitives|{3} or not set(proc['parameter_type_indices'])<=primitives:
                _reject('PROCEDURE_SIGNATURE_MACHINE')
            if old:
                prior=procedures.decode_type(old,source_types)
                if prior.member or prior.call or prior.function_options or prior.variadic or prior.return_type not in primitives|{3} or not set(prior.parameters)<=primitives:
                    _reject('PROCEDURE_OLD_SIGNATURE_PROFILE')
            desired[slot:slot+4]=proc['index'].to_bytes(4,'little');seen.add(slot)
            readback=actual.get((d['name'],d['section'],d['offset']),[])
            if len(readback)!=1 or readback[0].type_index!=proc['index'] or readback[0].type_field_offset!=slot:
                _reject('PROCEDURE_SYMBOL_READBACK')
        if y[sid] is None or not y[sid].startswith(desired) or (not public_plan and len(y[sid])!=len(raw)):
            _reject('PROCEDURE_SLOT_PATCH')
        type_view[sid]=raw
    if public_plan:
        with PDB(source) as pdb:
            dbi=pdb.dbi()
        sid,pid=dbi['symbol_stream'],dbi['public_stream']
        if (sid,pid)!=(public_plan['symbol_stream'],public_plan['public_stream']) or sid==pid or min(sid,pid)<5:
            _reject('PUBLIC_STREAM_ROLES')
        if (hashlib.sha256(x[sid]).hexdigest()!=public_plan['symbol_sha256'] or
                hashlib.sha256(x[pid]).hexdigest()!=public_plan['public_sha256']):
            _reject('PUBLIC_STREAM_PIN')
        if {sid,pid} & set(struct.unpack_from('<HH',x[2],20)):
            _reject('PUBLIC_TYPE_HASH_ALIAS')
        if procs:
            admission=public_plan.get('admission',{})
            declarations=public_plan.get('declarations',[])
            if (admission.get('source_sha256')!=sh or admission.get('pinned_procedure_slots')!=len(procs)
                    or admission.get('unindexed_direct_records')!=len(direct_starts)
                    or any('producer_profile' in row for row in declarations)
                    or [{k:d[k] for k in ('name','segment','offset','flags')} for d in declarations]!=public_plan['symbols']):
                _reject('SHARED_PLAN')
        symbol_roles={sid,pid}
        for stream in symbol_roles:
            type_view[stream]=x[stream]
    if plan.get('data_symbols'):
        with PDB(source) as pdb:
            _data_dbi=pdb.dbi()
        for stream in (_data_dbi['symbol_stream'],_data_dbi['global_stream']):
            type_view[stream]=x[stream]
    if plan["owners"] or additions or completions or procs:
        # Publics do not change TPI: a single structure addition paired with
        # public additions is still the isolated block-start TPI write.
        isolated = (len(additions)==1 and additions[0]['kind']=='structure' and
                    1<=len(additions[0]['members'])<=32 and not (plan['owners'] or completions or procs))
        if isolated and int.from_bytes(x[2][48:52],'little') > 4*len(original):
            with PDB(source) as pdb:
                _check_block_roles(pdb, _reject)
        changed = compare_expected_tpi(x,type_view,original,expected,named=named,fieldlists=fields,
                appended_count=len(expected)-len(original),isolated_structure=isolated)
    else:
        allowed=set()
        if plan.get('data_symbols'):
            with PDB(source) as pdb:
                _dbi=pdb.dbi()
                allowed={_dbi['symbol_stream'],_dbi['global_stream']}
        changed=compare_stream_changes(x,type_view,allowed)
    if public_plan:
        symbol_proof=_compare_public_append(source,candidate,symbols=public_plan['symbols'],
            expected_source_sha256=sh,verified_type_streams=changed,budget=budget,
            direct_starts=direct_starts,procedure_slots={p['type_slot']:p['index'] for p in procs})
        if procs and symbol_proof['gsi_indexed_entries']!=public_plan['admission'].get('gsi_indexed_entries'):
            _reject('SHARED_GSI_COUNT')
        changed=sorted(set(changed)|symbol_roles)
        if symbol_proof['candidate_sha256']!=ch or symbol_proof['changed_logical_streams']!=changed:
            _reject('PUBLIC_DIFFERENTIAL')
    if procs:
        changed=sorted(set(changed)|{p['symbol_stream'] for p in procs})
    if plan.get('data_symbols'):
        data_plan=plan['data_symbols']
        with PDB(source) as pdb:
            _dbi=pdb.dbi(); dsid,dgid=_dbi['symbol_stream'],_dbi['global_stream']
        olds,news=x[dsid],y[dsid]; newg=y[dgid]
        if not (news.startswith(olds) and len(news)>len(olds)):
            _reject('DATA_SYMBOL_STREAM_PREFIX')
        added=news[len(olds):]; got=[]; pos=0
        while pos<len(added):
            if pos+4>len(added):
                _reject('DATA_SYMBOL_FRAMING')
            size=int.from_bytes(added[pos:pos+2],'little'); kind=int.from_bytes(added[pos+2:pos+4],'little')
            end=pos+2+size
            if kind not in (0x110d,0x110c,0x1113) or end>len(added):
                _reject('DATA_SYMBOL_RECORD')
            body=added[pos+4:end]
            if len(body)<12 or not body.endswith(b'\0'):
                _reject('DATA_SYMBOL_BODY')
            typ=int.from_bytes(body[:4],'little'); off=int.from_bytes(body[4:8],'little'); seg=int.from_bytes(body[8:10],'little')
            try:
                nm=body[10:].split(b'\0',1)[0].decode('ascii')
            except UnicodeDecodeError:
                _reject('DATA_SYMBOL_NAME')
            got.append((kind,nm,typ,seg,off)); pos=end
        name_to_kind={'gdata32':0x110d,'ldata32':0x110c,'gthread32':0x1113}
        expected_data=[(name_to_kind[r.get('kind','gdata32')],r['name'],r['type_index'],r['segment'],r['offset']) for r in data_plan]
        if got!=expected_data:
            _reject('DATA_SYMBOL_IDENTITY')
        from . import gsi
        if newg!=gsi.rebuild_indexed(news,max_symbols=budget.candidate_symbols):
            _reject('DATA_SYMBOL_GSI')
        changed=sorted(set(changed)|{dsid,dgid})
    if file_sha256(source) != sh or file_sha256(candidate) != ch:
        _reject('READBACK_DRIFT')
    result = dict(source_sha256=sh,candidate_sha256=ch,
                changed_type_indices=sorted(i for i in set(named)|fields if i < 0x1000+len(original)),changed_logical_streams=changed)
    if additions or completions or procs:
        result['appended_type_indices'] = list(range(0x1000+len(original),0x1000+len(expected)))
    if procs:
        if type(procedure) is list:
            result['procedure_type_indices']=[p['index'] for p in procs]
        else:
            result['procedure_type_index']=procs[0]['index']
        result['independent_procedure_slot_and_signature_verified']=True
    if public_plan:
        result['new_publics']=symbol_proof['new_publics']
        result['independent_psi_and_global_differential']=True
        if procs:
            result['independent_shared_symbol_prefix_verified']=True
            result['independent_gsi_coverage_verified']=True
            result['verified_procedure_slots']=sorted(seen)
    if plan.get('data_symbols'):
        result['new_data_symbols']=len(plan['data_symbols'])
        result['independent_data_symbol_differential']=True
    return result

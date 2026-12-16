"""Independent exact record and stream oracle for the combined edit plan."""
import hashlib
import struct
from . import codeview, procedures, editing
from pathlib import Path

from .errors import PdbError
from .msf import MSF
from .pdb_edit_compare import compare_expected_tpi, compare_stream_changes
from .public_append_differential import _compare_public_append
from .pdb import PDB
from .pdb_edit_fixed_compare import _expected_field
from .pdb_edit_resize_compare import _field
from .types import TypeIndex
from .udt_member_rename_differential import _records
from .util import file_sha256


def _reject(reason):
    raise PdbError('PDB_EDIT_COMBINED_COMPARE_' + reason)

def _numeric(value):
    if 0 <= value < 0x8000:
        return value.to_bytes(2,'little')
    formats = ((0x8000,1,True),(0x8001,2,True),(0x8003,4,True),(0x8009,8,True)) if value < 0 else ((0x8002,2,False),(0x8004,4,False),(0x800a,8,False))
    for tag,width,signed in formats:
        try:
            return tag.to_bytes(2,'little') + value.to_bytes(width,'little',signed=signed)
        except OverflowError:
            continue
    _reject('NUMERIC_RANGE')

def _padding(length):
    return bytes(0xf0+i for i in range((-length)%4,0,-1))

def _record(kind, body):
    raw = kind.to_bytes(2,'little') + body
    raw += _padding(len(raw)+2)
    return len(raw).to_bytes(2,'little') + raw

def _label(name):
    return name.encode('utf-8') + b'\0'

def _expected_addition(r):
    # Independently encode the bounded native records from explicit declarations.
    fi = r['field_list_index']
    body = bytearray()
    if r['kind'] == 'structure':
        members = r['members']
        for m in members:
            leaf = struct.pack('<HHI',0x150d,3,m['type_index']) + _numeric(m['offset']) + _label(m['name'])
            body.extend(leaf + _padding(len(leaf)))
        owner = _record(0x1505,struct.pack('<HHIII',len(members),0,fi,0,0)+_numeric(r['size'])+_label(r['name']))
    elif r['kind'] == 'enum':
        for label,value in r['enumerators']:
            leaf = struct.pack('<HH',0x1502,3) + _numeric(value) + _label(label)
            body.extend(leaf + _padding(len(leaf)))
        owner = _record(0x1507,struct.pack('<HHII',len(r['enumerators']),0,r['underlying'],fi)+_label(r['name']))
    else:
        _reject('ADDITION_KIND')
    return _record(0x1203,bytes(body)),owner

def compare_combined(source, candidate, plan):
    source, candidate = Path(source).resolve(strict=True), Path(candidate).resolve(strict=True)
    if source.samefile(candidate):
        _reject('SAME_FILE')
    sh, ch = file_sha256(source), file_sha256(candidate)
    if sh != plan['source_sha256']:
        _reject('SOURCE_PIN')
    with MSF(source) as a, MSF(candidate) as b:
        if len(a.streams) != len(b.streams) or len(a.streams) > 4096:
            _reject('STREAM_COUNT')
        if any(sum(s[0] for s in msf.streams if s is not None) > 512*1024*1024 for msf in (a,b)):
            _reject('STREAM_BUDGET')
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
        desired = _expected_field(field, f) if f is not None else field
        if g is not None:
            # Independently reconstruct the append after fixed edits, retaining
            # the original root-member offsets and final desired declarations.
            layout = g if f is None else dict(g, original_members=f['desired_members'], members=r['members'])
            desired = _field(desired, layout)
        count = len(r['members'])
        owner = raw[:4] + count.to_bytes(2,'little') + raw[6:]
        if g is not None:
            owner = owner[:20] + r['size'].to_bytes(2,'little') + owner[22:]
        if owner != raw:
            expected[oi-0x1000] = owner
            named[oi] = r['name']
        if desired != field:
            expected[fi-0x1000] = desired
            fields.add(fi)
        members, complete = new_types.members(new, allow_nested=False)
        if not complete or [dict(name=m.name, type_index=m.type_index, offset=m.offset) for m in members] != r['members']:
            _reject('CANDIDATE_MEMBER_INVENTORY')
    additions = plan.get('additions',[])
    for r in additions:
        fi,oi = r['field_list_index'],r['index']
        if fi != 0x1000+len(expected) or oi != fi+1:
            _reject('APPEND_INDEX')
        field,owner = _expected_addition(r)
        expected.extend((field,owner))
        named[oi] = r['name']
        fields.add(fi)
        new = new_types.get(oi)
        if new is None or new.forward or new.name != r['name'] or new.field_list != fi:
            _reject('APPEND_IDENTITY')
        if r['kind'] == 'structure':
            members,complete = new_types.members(new,allow_nested=False)
            if new.size != r['size'] or not complete or [dict(name=m.name,type_index=m.type_index,offset=m.offset) for m in members] != r['members']:
                _reject('APPEND_LAYOUT')
        else:
            entry = new_types.get(fi)
            values,complete = codeview.parse_fieldlist(entry.payload)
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
        field,_ = _expected_addition(r)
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
    proc=plan.get('procedure')
    if proc:
        d=proc['declaration']
        ret=3 if d['return_type']=='void' else editing.BUILTINS[d['return_type']][0]
        args=[editing.BUILTINS[v][0] for v in d['parameters']]
        ai=0x1000+len(expected); pi=ai+1
        if (ai,pi,ret,args)!=(proc['argument_index'],proc['index'],proc['return_type_index'],proc['parameter_type_indices']):
            _reject('PROCEDURE_SIGNATURE_PLAN')
        expected.append(_record(0x1201,len(args).to_bytes(4,'little')+b''.join(v.to_bytes(4,'little') for v in args)))
        expected.append(_record(0x1008,ret.to_bytes(4,'little')+b'\0\0'+len(args).to_bytes(2,'little')+ai.to_bytes(4,'little')))
        fields.update((ai,pi))
        decoded=procedures.decode_type(pi,{r.index:r for r in post['records']})
        if decoded.member or decoded.call or decoded.function_options or decoded.variadic or decoded.return_type!=ret or decoded.parameters!=tuple(args):
            _reject('PROCEDURE_SIGNATURE_READBACK')
    if expected != observed:
        _reject('UNEXPECTED_TYPE_RECORD_BYTES')
    public_plan=plan.get('publics')
    type_view=list(y)
    symbol_roles=set()
    if proc:
        if public_plan:
            _reject('PUBLIC_PROCEDURE_COMPOSITION_HELD')
        with PDB(source) as pdb:
            dbi=pdb.dbi()
        sid=dbi['symbol_stream']
        if sid!=proc['symbol_stream'] or not 5<=sid<len(x) or sid in (dbi['public_stream'],dbi['global_stream']):
            _reject('PROCEDURE_STREAM_ROLE')
        if any(sid in struct.unpack_from('<HH',x[i],20) for i in (2,4) if x[i] is not None and len(x[i])>=24):
            _reject('PROCEDURE_HASH_ALIAS')
        raw=x[sid]
        if raw is None or hashlib.sha256(raw).hexdigest()!=proc['symbol_sha256']:
            _reject('PROCEDURE_STREAM_PIN')
        # Independently walk packed symbol frames and exact encoded identities.
        pos=0; matches=[]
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
                if (name,section,offset)==(d['name'].encode('utf-8'),d['section'],d['offset']):
                    matches.append((pos,end,kind))
            pos=end
        if matches!=[(proc['record_start'],proc['record_end'],proc['symbol_kind'])]:
            _reject('PROCEDURE_IDENTITY')
        pos,end,_=matches[0]; slot=pos+28
        if slot!=proc['type_slot'] or raw[slot:slot+4]!=b'\0'*4 or hashlib.sha256(raw[pos:end]).hexdigest()!=d['record_sha256']:
            _reject('PROCEDURE_RECORD_PIN')
        if y[sid]!=raw[:slot]+proc['index'].to_bytes(4,'little')+raw[slot+4:]:
            _reject('PROCEDURE_SLOT_PATCH')
        actual=[r for r in procedures.direct_records(y[sid]) if (r.name,r.segment,r.offset)==(d['name'],d['section'],d['offset'])]
        if len(actual)!=1 or actual[0].type_index!=proc['index'] or actual[0].type_field_offset!=slot:
            _reject('PROCEDURE_SYMBOL_READBACK')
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
        symbol_roles={sid,pid}
        for stream in symbol_roles:
            type_view[stream]=x[stream]
    if plan["owners"] or additions or completions or proc:
        changed = compare_expected_tpi(x,type_view,original,expected,named=named,fieldlists=fields,appended_count=2*len(additions)+len(completions)+2*int(bool(proc)))
    else:
        changed=compare_stream_changes(x,type_view,set())
    if public_plan:
        symbol_proof=_compare_public_append(source,candidate,symbols=public_plan['symbols'],
            expected_source_sha256=sh,verified_type_streams=changed)
        changed=sorted(set(changed)|symbol_roles)
        if symbol_proof['candidate_sha256']!=ch or symbol_proof['changed_logical_streams']!=changed:
            _reject('PUBLIC_DIFFERENTIAL')
    if proc:
        changed=sorted(set(changed)|{proc['symbol_stream']})
    if file_sha256(source) != sh or file_sha256(candidate) != ch:
        _reject('READBACK_DRIFT')
    result = dict(source_sha256=sh,candidate_sha256=ch,
                changed_type_indices=sorted(i for i in set(named)|fields if i < 0x1000+len(original)),changed_logical_streams=changed)
    if additions or completions or proc:
        result['appended_type_indices'] = list(range(0x1000+len(original),0x1000+len(expected)))
    if proc:
        result['procedure_type_index']=proc['index']
        result['independent_procedure_slot_and_signature_verified']=True
    if public_plan:
        result['new_publics']=symbol_proof['new_publics']
        result['independent_psi_and_global_differential']=True
    return result

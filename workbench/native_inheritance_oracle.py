"""Independent read-only native UDT geometry audit for compiler-derived controls.

This parser does not use Editor, batch serialization, canonical_specs, or the
existing dependency batch oracle. It compares saved PDB leaves against an
explicit external declaration, including nonvirtual two-level inheritance.
A compiler's method records are counted, never recreated or treated as
layout-bearing records. This does not certify a different application's ABI.
"""
import hashlib
import struct
from pathlib import Path
from .errors import PdbError
from .pdb import PDB
from .codeview import LF_CLASS, LF_STRUCTURE, LF_BCLASS, LF_MEMBER, LF_ONEMETHOD

LF_BITFIELD = 0x1205
_ACCESS = {'private': 1, 'protected': 2, 'public': 3}
_PRIM = {'uint32': (0x75, 4)}


def _fail(code):
    raise PdbError('NATIVE_INHERITANCE_ORACLE_' + code)


def _number(data, i):
    if i+2 > len(data):_fail('TRUNCATED_NUMBER')
    leaf = int.from_bytes(data[i:i+2], 'little');i+=2
    if leaf < 0x8000:return leaf, i
    codes = {0x8000:('b',1),0x8001:('h',2),0x8002:('H',2),0x8003:('i',4),0x8004:('I',4),0x8009:('q',8),0x800a:('Q',8)}
    if leaf not in codes:_fail('UNSUPPORTED_NUMBER')
    fmt,size=codes[leaf]
    if i+size>len(data):_fail('TRUNCATED_NUMBER')
    return struct.unpack_from('<'+fmt,data,i)[0],i+size


def _name(data,i):
    end=data.find(b'\x00',i)
    if end<0:_fail('UNTERMINATED_NAME')
    try: label=data[i:end].decode('utf-8','strict')
    except UnicodeError:_fail('INVALID_NAME_ENCODING')
    if not label:_fail('EMPTY_NAME')
    return label,end+1


def _padding(data,i):
    count=(-i)%4
    if data[i:i+count]!=bytes(range(0xf0+count,0xf0,-1)):
        _fail('INVALID_FIELDLIST_PADDING')
    return i+count


def _snapshot(pdb,name,*,allow_compiler_methods):
    original=pdb.tpi()['records']
    named=[r for r in original if r.name==name and r.kind in (LF_CLASS,LF_STRUCTURE) and not r.forward]
    if len(named)!=1:_fail('MISSING_OR_AMBIGUOUS_COMPLETED_UDT')
    record=named[0]
    by_index={r.index:r for r in original}
    p=record.payload
    if len(p)<17:_fail('TRUNCATED_UDT')
    declared_count,properties,fl_index=struct.unpack_from('<HHI',p)
    if properties & 0x80 or fl_index!=record.field_list:_fail('FORWARD_OR_FIELDLIST_MISMATCH')
    # Derived/vshape references would be a separate admission problem.
    if struct.unpack_from('<II',p,8)!=(0,0):_fail('UNMODELLED_DERIVED_OR_VSHAPE')
    extent,at=_number(p,16)
    label,at=_name(p,at)
    if extent!=record.size or label!=name:_fail('RAW_UDT_NAME_OR_EXTENT')
    f=by_index.get(fl_index)
    if f is None or f.kind!=0x1203:_fail('MISSING_FIELDLIST')
    out=[];i=0;methods=0
    while i<len(f.payload):
        raw=f.payload
        if i+2>len(raw):_fail('TRUNCATED_FIELDLIST')
        leaf=int.from_bytes(raw[i:i+2],'little')
        if leaf in (LF_BCLASS,LF_MEMBER):
            if i+8>len(raw):_fail('TRUNCATED_MEMBER')
            attr,typ=struct.unpack_from('<HI',raw,i+2)
            if attr not in (1,2,3):_fail('UNEXPECTED_ACCESS_FLAGS')
            off,at=_number(raw,i+8)
            if off<0:_fail('NEGATIVE_FIELD_OFFSET')
            if leaf==LF_BCLASS:
                referenced=by_index.get(typ)
                if referenced is None or referenced.kind not in (LF_STRUCTURE,LF_CLASS) or not referenced.name:
                    _fail('BASE_NOT_NAMED_UDT')
                # A producer may reference a forward alias. The unique complete
                # name must exist within this same TPI namespace.
                completes=[x for x in original if x.name==referenced.name and not x.forward and x.kind==referenced.kind]
                if len(completes)!=1:_fail('BASE_FORWARD_ALIAS_UNRESOLVED')
                out.append(('base',referenced.name,off,attr,('by_value',referenced.name)))
            else:
                field_name,at=_name(raw,at)
                if typ in {value[0] for value in _PRIM.values()}:
                    decl=('primitive',next(k for k,v in _PRIM.items() if v[0]==typ))
                else:
                    type_record=by_index.get(typ)
                    if type_record is None or type_record.kind!=LF_BITFIELD or len(type_record.payload)<6:
                        _fail('UNSUPPORTED_MEMBER_TYPE')
                    underlying,bits,pos=struct.unpack_from('<IBB',type_record.payload,0)
                    if underlying!=0x75 or bits<1 or bits>32 or pos>32-bits:
                        _fail('INVALID_BITFIELD')
                    decl=('bitfield',('uint32',bits,pos))
                out.append(('field',field_name,off,attr,decl))
            i=_padding(raw,at)
        elif leaf==LF_ONEMETHOD and allow_compiler_methods:
            if i+8>len(raw):_fail('TRUNCATED_COMPILER_METHOD')
            attr,typ=struct.unpack_from('<HI',raw,i+2)
            mprop=(attr>>2)&7
            if attr & ~0x03ff or mprop==7:_fail('INVALID_COMPILER_METHOD')
            start=i+(12 if mprop in (4,6) else 8)
            method,at=_name(raw,start)
            if typ not in by_index:_fail('METHOD_TYPE_INDEX_MISSING')
            methods+=1
            i=_padding(raw,at)
        else:
            _fail('UNKNOWN_LAYOUT_LEAF_0x%04X'%leaf)
    if len(out)+methods!=declared_count:_fail('UDT_COUNT_MISMATCH')
    if not out:_fail('EMPTY_LAYOUT_NOT_ADMITTED')
    return dict(name=name,kind='class' if record.kind==LF_CLASS else 'struct',size=extent,
                entries=tuple(sorted(out,key=lambda e:(e[2],0 if e[0]=='base' else 1,e[1]))),ignored_compiler_methods=methods,
                record_index=record.index,raw_record_sha256=hashlib.sha256(record.payload).hexdigest(),
                raw_fieldlist_sha256=hashlib.sha256(f.payload).hexdigest())


def _declarations(structures):
    if not isinstance(structures,(list,tuple)) or not 2<=len(structures)<=8:
        _fail('STRUCTURE_COUNT_BUDGET')
    result={}
    for s in structures:
        if type(s) is not dict or set(s)-{'name','kind','size','fields','bases','evidence'}:
            _fail('UNSUPPORTED_DECLARATION')
        for key in ('name','kind','size','fields','evidence'):
            if key not in s:_fail('INCOMPLETE_DECLARATION')
        name=s['name'];kind=s['kind'];size=s['size']
        if type(name) is not str or not name or name in result or kind not in ('class','struct') or type(size) is not int or size<1:
            _fail('INVALID_UDT_IDENTITY')
        if not isinstance(s['evidence'],(list,tuple)) or not s['evidence'] or any(type(x) is not str or not x.strip() for x in s['evidence']):
            _fail('EXTERNAL_EVIDENCE_REQUIRED')
        bases=s.get('bases',[]);fields=s['fields']
        if not isinstance(bases,(list,tuple)) or not isinstance(fields,(list,tuple)):
            _fail('UNSUPPORTED_DECLARATION')
        entries=[]
        for base in bases:
            if type(base) is not dict or not {'type','offset'}<=set(base) or set(base)-{'type','offset','access'}:
                _fail('INVALID_BASE')
            bt=base['type']
            if type(bt) is not dict or set(bt)!={'by_value'} or type(bt['by_value']) is not str:
                _fail('ONLY_BYVALUE_NONVIRTUAL_BASES')
            access=base.get('access','public')
            if type(access) is not str or access not in _ACCESS:_fail('INVALID_ACCESS')
            entries.append(('base',bt['by_value'],base['offset'],_ACCESS[access],('by_value',bt['by_value'])))
        for field in fields:
            if type(field) is not dict or not {'name','offset','type'}<=set(field) or set(field)-{'name','offset','type','access'}:
                _fail('INVALID_MEMBER')
            access=field.get('access','public')
            if type(access) is not str or access not in _ACCESS:_fail('INVALID_ACCESS')
            desc=field['type']
            if type(desc) is str and desc in _PRIM:decl=('primitive',desc)
            elif type(desc) is dict and set(desc)=={'bitfield'} and type(desc['bitfield']) is dict:
                part=desc['bitfield']
                if set(part)!={'underlying','length','position'} or part['underlying']!='uint32' or type(part['length']) is not int or type(part['position']) is not int or not 1<=part['length']<=32 or not 0<=part['position']<=32-part['length']:
                    _fail('INVALID_BITFIELD')
                decl=('bitfield',('uint32',part['length'],part['position']))
            else:_fail('UNSUPPORTED_MEMBER_TYPE')
            entries.append(('field',field['name'],field['offset'],_ACCESS[access],decl))
        if any(type(e[2]) is not int or e[2]<0 for e in entries):_fail('INVALID_OFFSET')
        result[name]=dict(name=name,kind=kind,size=size,entries=tuple(sorted(entries,key=lambda e:(e[2],0 if e[0]=='base' else 1,e[1]))))
    # Independent exact occupied byte verification: do not invent alignment
    # padding even when the compiler's final sizeof is larger than its fields.
    for name,s in result.items():
        spans=[];bit_m={}
        for typ,label,off,attr,dec in s['entries']:
            if typ=='base':
                if label not in result or label==name:_fail('MISSING_OR_SELF_BASE')
                width=result[label]['size']
                spans.append((off,off+width))
            elif dec[0]=='primitive':spans.append((off,off+_PRIM[dec[1]][1]))
            elif dec[0]=='bitfield':
                key=(off,4); mask=((1<<dec[1][1])-1)<<dec[1][2]
                if bit_m.get(key,0)&mask:_fail('OVERLAPPING_BITS')
                if key not in bit_m:spans.append((off,off+4))
                bit_m[key]=bit_m.get(key,0)|mask
        pos=0
        for start,end in sorted(spans):
            if start!=pos or end<=start or end>s['size']:_fail('UNEXPLAINED_GAP_OR_OVERLAP')
            pos=end
        if pos!=s['size']:_fail('UNEXPLAINED_TAIL_PADDING')
    # Explicitly refuse cyclic inheritance without consulting the writer.
    def visit(name, stack, completed):
        if name in stack:_fail('INHERITANCE_CYCLE')
        if name in completed:return
        for kind,target,*rest in result[name]['entries']:
            if kind=='base':visit(target,stack|{name},completed)
        completed.add(name)
    done=set()
    for name in result:visit(name,set(),done)
    return result


def compare_native_inheritance(compiler_pdb,candidate_pdb,*,structures,
                               expected_compiler_sha256=None,expected_candidate_sha256=None):
    """Compare independent raw compiler and saved-candidate geometry.

    Explicitly limited to nonvirtual, gap-free, 32-bit member/bitfield layouts.
    No source-program type is modified, and no original-producer permission is inferred.
    """
    compiler_pdb=Path(compiler_pdb)
    candidate_pdb=Path(candidate_pdb)
    left_sha=hashlib.sha256(compiler_pdb.read_bytes()).hexdigest()
    right_sha=hashlib.sha256(candidate_pdb.read_bytes()).hexdigest()
    for actual,claimed in ((left_sha,expected_compiler_sha256),(right_sha,expected_candidate_sha256)):
        if claimed is not None and (type(claimed) is not str or claimed!=actual):
            _fail('SOURCE_OR_CANDIDATE_PIN_MISMATCH')
    expected=_declarations(structures)
    compiler={};candidate={}
    with PDB(compiler_pdb) as src,PDB(candidate_pdb) as dst:
        for name,s in expected.items():
            a=_snapshot(src,name,allow_compiler_methods=True)
            b=_snapshot(dst,name,allow_compiler_methods=False)
            for snap in (a,b):
                if (snap['kind']!=s['kind'] or snap['size']!=s['size'] or snap['entries']!=s['entries']):
                    _fail('COMPILER_OR_CANDIDATE_GEOMETRY_MISMATCH_'+name)
            compiler[name]=a;candidate[name]=b
    return dict(status='COMPILER_NATIVE_INHERITANCE_GEOMETRY_VERIFIED',
                compiler_sha256=left_sha,candidate_sha256=right_sha,
                complete_udts=len(expected),nonvirtual_base_edges=sum(1 for s in expected.values() for e in s['entries'] if e[0]=='base'),
                method_records_ignored=sum(s['ignored_compiler_methods'] for s in compiler.values()),
                strict_gap_free_layout=True,exact_member_access=True,
                compiler_type_indices={name:compiler[name]['record_index'] for name in sorted(compiler)},
                candidate_type_indices={name:candidate[name]['record_index'] for name in sorted(candidate)},
                native_abi_certified_for_this_compiler_fixture=True,
                native_abi_certified_for_external_original_program=False,
                producer_write_admission=False)

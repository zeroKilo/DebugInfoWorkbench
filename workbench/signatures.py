"""Fail-closed MSVC x64 decorated-name subset, plus bulk candidate triage.

Only exact, unambiguous zero-explicit-argument member forms are decoded here.
Unrecognized manglings remain held; this is NOT a general demangler.
"""
import re
from dataclasses import dataclass,asdict

# MSVC64: ?Name@Owner@@<access/virtual>E<const>A<return>X Z
# e.g. ?IsEmpty@FText@@QEBA_NXZ ; ?Activate@AEmitter@@UEAAXXZ
_METHOD=re.compile(r'^\?([A-Za-z_][A-Za-z_0-9]*)@([A-Za-z_][A-Za-z_0-9]*)@@([QIAUM])E([AB])A(_N|[XDEFGHIJKMN])(X|(?:_N|[DEFGHIJKMN]){1,12}@)Z$')
RETURNS={'X':'void','_N':'bool','D':'char','E':'unsigned char','F':'short','G':'unsigned short',
         'H':'int','I':'unsigned int','J':'long','K':'unsigned long','M':'float','N':'double'}
ACCESS={'Q':'public','I':'protected','A':'private','U':'public virtual','M':'protected virtual'}

@dataclass(frozen=True)
class Signature:
    decorated: str
    name: str
    owner: str
    return_type: str
    parameters: tuple
    receiver_const: bool
    access: str
    method_type: str
    prototype: str
    abi: str = 'windows_x64_member_this_rcx'
    argument_locations: tuple = ()
    return_location: str = ''
    indirect_types: tuple = ()

def decode_member(name):
    """Parse a strict subset, returning None for every unsupported grammar."""
    m=_METHOD.fullmatch(name or '')
    if not m:return None
    method,owner,access,const,ret,arg_encoding=m.groups()
    result=RETURNS[ret]
    if arg_encoding=='X':
        args=()
    else:
        tokens=re.findall(r'_N|[DEFGHIJKMN]',arg_encoding[:-1])
        if ''.join(tokens)!=arg_encoding[:-1]:return None
        args=tuple(RETURNS[token] for token in tokens)
    qualifier=' const' if const=='B' else ''
    proto=f'{result} {owner}::{method}('+', '.join(args)+')'+qualifier
    places=[]
    gpr=('rcx','rdx','r8','r9');xmm=('xmm0','xmm1','xmm2','xmm3')
    for slot,arg in enumerate(args,1):
        places.append((xmm[slot] if arg in ('float','double') else gpr[slot]) if slot<4 else '[rsp+0x%x]'%(0x28+(slot-4)*8))
    retplace='none' if result=='void' else 'xmm0' if result in ('float','double') else 'al' if result in ('bool','char','unsigned char') else 'ax' if result in ('short','unsigned short') else 'eax' if result in ('int','unsigned int','long','unsigned long') else 'rax'
    return Signature(name,method,owner,result,args,const=='B',ACCESS[access],
                     'virtual' if access in ('U','M') else 'member',proto,
                     argument_locations=tuple(places),return_location=retplace)


def _parse_indirect(code, pos):
    """A limited complete MSVC type token: simple pointers and references only."""
    for prefix,decorator in (('PEAV','*'),('PEAU','*'),('PEBV','const *'),('PEBU','const *'),
                             ('AEAV','&'),('AEAU','&'),('AEBV','const &'),('AEBU','const &')):
        if code.startswith(prefix,pos):
            match=re.match(r'([A-Za-z_][A-Za-z_0-9]*)@@',code[pos+len(prefix):])
            if not match:return None
            typename=match.group(1)
            formatted=('const '+typename+decorator[5:] if decorator.startswith('const ') else typename+decorator)
            return formatted,pos+len(prefix)+len(match.group(0)),typename
    for prefix,decorator in (('PEA','*'),('PEB','const *')):
        if code.startswith(prefix,pos):
            start=pos+len(prefix)
            token='_N' if code.startswith('_N',start) else code[start:start+1]
            if token in RETURNS:
                base=RETURNS[token]
                return (('const '+base+'*') if decorator.startswith('const ') else (base+'*'),start+len(token),None)
    return None

def decode_extended(name):
    """Extend decoding to direct primitive and simple named indirect arguments.

    Rejects templates, nested names, user-defined by-value records, backrefs,
    enum encodings, constructors, destructors and unsupported return conventions.
    """
    direct=decode_member(name)
    if direct:return direct
    m=re.match(r'^\?([A-Za-z_][A-Za-z_0-9]*)@([A-Za-z_][A-Za-z_0-9]*)@@([QIAUM])E([AB])A',name or '')
    if not m:return None
    method,owner,access,const=m.groups()
    pos=m.end();indirect=[]
    def read_type(position,allow_void=False):
        token='_N' if name.startswith('_N',position) else name[position:position+1]
        if token in RETURNS and (allow_void or token!='X'):
            return RETURNS[token],position+len(token),None
        return _parse_indirect(name,position)
    ret=read_type(pos,allow_void=True)
    if ret is None:return None
    return_type,pos,ret_indirect=ret
    if ret_indirect:indirect.append(ret_indirect)
    args=[]
    if name[pos:]=='XZ':pass
    else:
        if not name.endswith('@Z'):return None
        target_end=len(name)-2
        while pos<target_end:
            token=read_type(pos)
            if token is None:return None
            arg,pos,ind=token
            args.append(arg)
            if ind:indirect.append(ind)
            if len(args)>12:return None
        if pos!=target_end or not args:return None
    qualifier=' const' if const=='B' else ''
    proto=f'{return_type} {owner}::{method}('+', '.join(args)+')'+qualifier
    places=[];gpr=('rcx','rdx','r8','r9');xmm=('xmm0','xmm1','xmm2','xmm3')
    for slot,arg in enumerate(args,1):
        is_fp=arg in ('float','double')
        places.append((xmm[slot] if is_fp else gpr[slot]) if slot<4 else '[rsp+0x%x]'%(0x28+(slot-4)*8))
    retplace='none' if return_type=='void' else 'xmm0' if return_type in ('float','double') else 'al' if return_type in ('bool','char','unsigned char') else 'ax' if return_type in ('short','unsigned short') else 'eax' if return_type in ('int','unsigned int','long','unsigned long') else 'rax'
    return Signature(name,method,owner,return_type,tuple(args),const=='B',ACCESS[access],
                     'virtual' if access in ('U','M') else 'member',proto,
                     argument_locations=tuple(places),return_location=retplace,
                     indirect_types=tuple(sorted(set(indirect))))

def classify(publics, certified_owners, existing_addresses=(), *, name='name', address='va',
             exact_start='exact_pdata_start', owner='simple_method_owner', max_rows=None, known_indirect_types=None):
    """Triage original public rows into review-ready and held, never auto-CERTIFIED.

    Caller supplies PE/runtime boundary assertions via exact_start, and an
    independently verified complete-owner allowlist. No semantic proof is invented.
    """
    allowed=set(certified_owners);existing=set(existing_addresses)
    known=set(known_indirect_types) if known_indirect_types is not None else None
    if max_rows is not None and (not isinstance(max_rows,int) or max_rows<0):raise ValueError('Invalid row limit')
    results=[];stats={'scanned':0,'already_certified':0,'review_ready':0,'held':0,'recognized':0}
    for row in publics:
        if max_rows is not None and stats['scanned']>=max_rows:break
        stats['scanned']+=1
        symbol=row[name];addr=row[address]
        if addr in existing:
            stats['already_certified']+=1;continue
        parsed=decode_extended(symbol)
        if parsed:stats['recognized']+=1
        reasons=[]
        if not parsed:reasons.append('UNSUPPORTED_MANGLED_SIGNATURE')
        else:
            if parsed.owner not in allowed:reasons.append('OWNER_NOT_CERTIFIED')
            if owner in row and row[owner] and row[owner]!=parsed.owner:reasons.append('OWNER_MISMATCH')
            if parsed.indirect_types and known is None:reasons.append('MISSING_INDIRECT_TYPE_CATALOG')
            elif known is not None:
                for dep in parsed.indirect_types:
                    if dep not in known:reasons.append('UNKNOWN_INDIRECT_TYPE:'+dep)
        if not row[exact_start]:reasons.append('NO_VERIFIED_FUNCTION_START')
        status='REVIEW_READY' if not reasons else 'HELD'
        stats['review_ready' if not reasons else 'held']+=1
        results.append({'name':symbol,'address':addr,'rva':row.get('rva'),'source_record_id':row.get('id'),
                        'status':status,'reasons':sorted(reasons),
                        'signature':asdict(parsed) if parsed else None})
    return results,stats


def review_decompiler(signature, inferred_prototype):
    """Return conservative *review flags*; a decompiler is not ABI authority.

    This does not certify or invalidate signatures. Heuristic comparisons are
    intentionally limited to conspicuous return-width, argument-count and
    named-indirect type differences.
    """
    import re
    if not signature or not inferred_prototype:return []
    proto=str(inferred_prototype)
    flags=[]
    before=proto.split('(',1)[0]
    ret=before.strip().split()[0] if before.strip() else ''
    canonical={'__int64':'i64','unsigned __int64':'i64','int':'i32','unsigned':'i32',
               'bool':'byte','char':'byte','__int32':'i32','float':'f32','double':'f64'}
    expect=canonical.get(signature.return_type)
    actual=canonical.get(ret)
    if expect and actual and expect!=actual:
        flags.append('POSSIBLE_RETURN_WIDTH_CONFLICT')
    if '(' in proto and ')' in proto:
        args=proto.split('(',1)[1].rsplit(')',1)[0].strip()
        parts=[] if args in ('','void') else [p.strip() for p in args.split(',')]
        # For a member method, a decompiler may show an explicit this pointer.
        explicit_this=bool(parts and re.search(r'\b'+re.escape(signature.owner)+r'\b',parts[0]))
        expected=len(signature.parameters)+(1 if explicit_this else 0)
        if (explicit_this and len(parts)!=expected) or (not explicit_this and len(parts) not in (expected,expected+1)):
            flags.append('POSSIBLE_ARGUMENT_COUNT_CONFLICT')
        for name in signature.indirect_types:
            if not re.search(r'\b'+re.escape(name)+r'\b',proto):
                flags.append('INDIRECT_TYPE_NOT_VISIBLE:'+name)
    return sorted(set(flags))

"""WBCR3 opt-in fresh x64 non-TLS object catalog. No source PDB indices.

The catalog is evidence admission, not an inference engine. Source-backed
claims (names, linkage, scope, types, object extents) remain caller assertions.
"""
import copy
import hashlib
import struct
from . import fresh_metadata as fm, fresh_parameter_names as pn, fresh_ipi_metadata as im, codeview, editing
from .errors import PdbError
from .pe import PE

SCHEMA='pe_pdb_workbench.fresh_data_metadata.v1'
PROFILE='x64_non_tls_objects_v1'
SCHEMA_SCOPE_V2='pe_pdb_workbench.fresh_data_metadata.v2'
PROFILE_SCOPE_V2='x64_non_tls_scoped_objects_v2'

def fail(code):
    raise PdbError('FRESH_DATA_'+code)

def stamp(payload):
    fm._keys(payload, ('schema','profile','metadata','sections','data_symbols','static_members','callable_types'))
    out=copy.deepcopy(payload)
    out['manifest']={'payload_sha256':hashlib.sha256(fm.canonical_bytes(payload)).hexdigest()}
    return out

def mapped_object(pe, rva, extent, allowed):
    """Map actual virtual bytes, not raw alignment slack; extent None is a point.

    File/zero-fill crossing is meaningful for e.g. a partly initialized array.
    Return a classification, never infer that storage represents an object.
    """
    fm._number(rva,low=1)
    width=1 if extent is None else fm._number(extent,low=1)
    end=rva+width
    if end>0x100000000 or end>pe.size_of_image: fail('RANGE_OVERFLOW_OR_IMAGE_BOUND')
    touched=[]
    for i,s in enumerate(pe.sections,1):
        start=s['rva']; vs=s['virtual_size']; raw=s['raw_size']; fo=s['offset']
        if start+vs>pe.size_of_image or start+vs>0x100000000 or (raw and (fo<pe.size_of_headers or fo+raw>pe.file_size)):
            fail('MALFORMED_SECTION')
        if vs and start<end and rva<start+vs: touched.append((i,s))
    if len(touched)!=1: fail('UNMAPPED_OR_AMBIGUOUS_RANGE')
    i,s=touched[0]; off=rva-s['rva']; flags=s['characteristics']
    if rva<pe.size_of_headers or off<0 or off+width>s['virtual_size']: fail('CROSS_SECTION_OR_RAW_PADDING')
    if i not in allowed or flags & (0x20000000|0x02000000|0x20) or not flags&0x40000000 or not flags&0xc0:
        fail('SECTION_NOT_ADMITTED_FOR_OBJECTS')
    # Do not admit bytes belonging to PE directory structures. Security uses
    # file coordinates, not RVAs. TLS templates are checked separately below.
    for d in pe.data_directories:
        if d['index']==4: continue
        a,n=d['rva'],d['size']
        if a and n and a<end and rva<a+n: fail('DIRECTORY_OVERLAP')
        if d['index']==9 and (a or n):
            if not a or n<40: fail('TLS_DIRECTORY_UNSUPPORTED')
            backing=[s for s in pe.sections if s['rva']<=a and a+40<=s['rva']+min(s['virtual_size'],s['raw_size'])]
            if len(backing)!=1: fail('TLS_DIRECTORY_UNSUPPORTED')
            try:
                with pe.path.open('rb') as f:
                    f.seek(pe.rva_to_offset(a)); blob=f.read(40)
                start,stop=struct.unpack_from('<QQ',blob)
            except Exception as exc:
                raise PdbError('FRESH_DATA_TLS_DIRECTORY_UNSUPPORTED') from exc
            if start or stop:
                if not pe.image_base<=start<=stop<=pe.image_base+pe.size_of_image: fail('TLS_DIRECTORY_UNSUPPORTED')
                if start-pe.image_base<end and rva<stop-pe.image_base: fail('TLS_STORAGE_HELD')
    raw_bytes=max(0,min(width,s['raw_size']-off))
    if raw_bytes:
        file_start=s['offset']+off; file_end=file_start+raw_bytes
        for j,other in enumerate(pe.sections,1):
            if j!=i and other['raw_size'] and other['offset']<file_end and file_start<other['offset']+other['raw_size']:
                fail('AMBIGUOUS_FILE_BACKING')
    storage='file_backed' if raw_bytes==width else 'zero_fill' if not raw_bytes else 'file_and_zero_fill'
    return {'segment':i,'offset':off,'storage':storage,'extent_known':extent is not None,
            'file_bytes':raw_bytes if extent is not None else None}

def _type_width(ref, identities, callables):
    # The same bounded type expression grammar as v16; no naked TypeIndex.
    # References are held until a separate native reference-object witness.
    def check(x,depth=0):
        if depth>16: fail('TYPE_EXPRESSION_DEPTH')
        if type(x) is not dict: fail('TYPE_EXPRESSION')
        if 'reference' in x: fail('REFERENCE_OBJECT_HELD')
        for k in ('pointer','modifier','array'):
            if k in x: check(x[k],depth+1)
    check(ref)
    width,_=fm._expr_ref(ref,identities,context='field',allow_arrays=True,
                         alias_mode=True,v13_mode=True,callable_ids=set(callables))
    if width<=0: fail('TYPE_NOT_STORABLE')
    return width

def preflight(document, pe_path):
    return _preflight(document, pe_path)[0]


def preflight_scope_v2(document, pe_path):
    """Explicit v2 admission. The v1 writer cannot consume this plan."""
    return _preflight(document, pe_path, _scope_v2=True)[0]


def _namespace_spelling(scope_name):
    # Clang/MSVC CodeView display spelling, as observed in the WBCR4 witness.
    parts=scope_name.split('::')
    return all(p.isidentifier() or p=="`anonymous namespace'" for p in parts)


def _preflight(document, pe_path, *, _scope_v2=False):
    """Return the public data admission and its private IPI continuation."""
    fm._keys(document, ('schema','profile','metadata','sections','data_symbols','static_members','callable_types','manifest'))
    if (document['schema'],document['profile'])!=((SCHEMA_SCOPE_V2,PROFILE_SCOPE_V2) if _scope_v2 else (SCHEMA,PROFILE)): fail('PROFILE')
    payload={k:v for k,v in document.items() if k!='manifest'}
    raw=fm.canonical_bytes(payload)
    if len(raw)>fm.MAX_CAPACITY_BYTES: fail('BYTE_BUDGET')
    digest=hashlib.sha256(raw).hexdigest()
    if document['manifest']!={'payload_sha256':digest}: fail('MANIFEST_DRIFT')
    nested=document['metadata']; param=None; ipi=None; admitted_ipi=None
    if type(nested) is not dict: fail('BASE_REQUIRED')
    if nested.get('schema')==pn.SCHEMA:
        param,pins,admitted_ipi=pn._preflight(nested,pe_path); base=param['base_metadata']; ipi=param['ipi_metadata']
    elif nested.get('schema') in (im.SCHEMA, im.SCHEMA_EXPLICIT_PARTIAL, im.SCHEMA_FORWARD_STATIC):
        ipi=nested; base=ipi['metadata']
    else: base=nested
    if base.get('schema') not in fm.schemas_since(fm.SCHEMA_CAPACITY): fail('V16_REQUIRED')
    if param is None:
        if ipi is not None:
            admitted_ipi,pins=im._preflight(ipi,pe_path)
        else:
            pins=fm.preflight(base,pe_path)
    pe=PE(pe_path)
    identities={x['id']:dict(x,size=(x.get('size') if family=='types' else fm._CV_ALIAS.get(x['underlying'],fm._BUILTIN.get(x['underlying'])))) for family in ('types','enums') for x in base[family]}
    all_ids={r['id'] for family in ('types','enums','modules','functions','publics','callable_types') for r in base.get(family,[])}
    mods={r['id'] for r in base['modules']}; allowed=set()
    for sec in fm._rows(document['sections'],limit=128):
        fm._keys(sec,('segment','evidence')); fm._evidence(sec['evidence']); i=fm._number(sec['segment'],low=1,high=len(pe.sections))
        if i in allowed: fail('DUPLICATE_SECTION')
        allowed.add(i)
    callables={r['id']:r for r in base.get('callable_types',[])}; extra={}
    for c in fm._rows(document['callable_types'],limit=4096):
        fm._keys(c,('id','return_type','parameters','calling_convention','pointer_width','evidence'))
        cid=fm._identity(c,all_ids)
        if c['calling_convention']!='near_c' or type(c['pointer_width']) is not int or c['pointer_width']!=8: fail('CALLABLE_ABI')
        fm._expr_ref(c['return_type'],identities,context='return',alias_mode=True,v13_mode=True,callable_ids=set())
        for arg in fm._rows(c['parameters'],limit=64):
            fm._expr_ref(arg,identities,context='parameter',alias_mode=True,v13_mode=True,callable_ids=set())
        callables[cid]=extra[cid]=c
    rows={}; statics={}; names=set(); used_calls=set()
    def note_call(ref):
        if isinstance(ref,dict) and set(ref)=={'pointer'} and isinstance(ref['pointer'],dict) and 'callable' in ref['pointer']:
            used_calls.add(ref['pointer']['callable'])
    for d in fm._rows(document['static_members'],limit=16384):
        fm._keys(d,('id','owner_id','name','type','extent','access','evidence'))
        ident=fm._identity(d,all_ids); owner=identities.get(fm._string(d['owner_id']))
        if owner is None or owner.get('kind') not in ('class','struct') or owner['decision']!='RETAIN_COMPLETE': fail('STATIC_OWNER_INCOMPLETE')
        name=fm._string(d['name']); editing.native_access_bits(d['access'])
        if '::' in name or (d['owner_id'],name) in names: fail('STATIC_NAME_COLLISION')
        names.add((d['owner_id'],name)); width=_type_width(d['type'],identities,callables)
        if fm._number(d['extent'],low=1)!=width: fail('STATIC_EXTENT_MISMATCH')
        note_call(d['type']); statics[ident]=d
    declaration_names={identities[r['owner_id']]['name']+'::'+r['name'] for r in statics.values()}
    names=set(); spelling_roots={}; storage={}; ranges=[]; static_defs=set()
    for d in fm._rows(document['data_symbols'],limit=16384):
        fm._keys(d,('id','storage_id','name','rva','extent','type','linkage','scope','module_id','evidence','alias_of'),('static_member_id',))
        ident=fm._identity(d,all_ids); sid=fm._string(d['storage_id']); name=fm._string(d['name'])
        try: rawname=name.encode('utf8','strict')
        except UnicodeError: fail('NAME_UTF8')
        if len(rawname)>512: fail('NAME_BUDGET')
        if _scope_v2 and d['linkage']=='unknown':
            if d['type'] is not None: fail('UNKNOWN_LINKAGE_TYPED')
            if d['module_id'] is not None: fail('UNKNOWN_LINKAGE_MODULE_HELD')
            if d.get('static_member_id') is not None: fail('UNKNOWN_LINKAGE_STATIC_HELD')
        elif fm._string(d['module_id']) not in mods or d['linkage'] not in ('external','internal'): fail('LINKAGE_OR_MODULE')
        scope=d['scope']; fm._keys(scope,('kind','name'))
        if scope['kind'] not in ('global','namespace','class','file'): fail('SCOPE_HELD')
        if scope['kind']=='global':
            if scope['name'] is not None or '::' in name: fail('SCOPE_NAME')
        elif scope['kind']=='file':
            if scope['name']!=d['module_id'] or d['linkage']!='internal' or '::' in name: fail('SCOPE_NAME')
        else:
            prefix=fm._string(scope['name'])+'::'
            if not name.startswith(prefix) or not name[len(prefix):] or '::' in name[len(prefix):]: fail('SCOPE_NAME')
        if d['linkage']=='internal' and scope['kind']!='file':
            if not (_scope_v2 and scope['kind']=='namespace'): fail('INTERNAL_SCOPE_HELD')
            if not _namespace_spelling(scope['name']): fail('NAMESPACE_SPELLING_HELD')
        if _scope_v2 and scope['kind']=='namespace':
            if not _namespace_spelling(scope['name']): fail('NAMESPACE_SPELLING_HELD')
            if "`anonymous namespace'" in scope['name'].split('::') and d['linkage']=='external': fail('ANONYMOUS_NAMESPACE_EXTERNAL')
        key=(d['module_id'] if d['linkage']=='internal' else None,name,d['type'] is None)
        if key in names: fail('DUPLICATE_NAME_SCOPE')
        names.add(key)
        root=d['alias_of'] if d['alias_of'] is not None else ident
        if key[:2] in spelling_roots and spelling_roots[key[:2]]!=root: fail('AMBIGUOUS_SAME_NAME_STORAGE')
        spelling_roots[key[:2]]=root
        fm._number(d['rva'],low=1)
        if d['extent'] is not None: fm._number(d['extent'],low=1)
        if d['type'] is not None:
            if fm._number(d['extent'],low=1)!=_type_width(d['type'],identities,callables): fail('EXTENT_MISMATCH')
            note_call(d['type'])
        if d['alias_of'] is not None:
            fm._string(d['alias_of'])
            if d['type'] is not None or d.get('static_member_id') is not None: fail('ALIAS_MUST_BE_NAMED_ONLY')
        else:
            if sid in storage: fail('DUPLICATE_STORAGE_ID')
            storage[sid]=ident; ranges.append((d['rva'],d['extent'] or 1,ident))
        if d.get('static_member_id') is not None:
            decl=statics.get(fm._string(d['static_member_id']))
            if decl is None or d['static_member_id'] in static_defs: fail('STATIC_DEFINITION_ID')
            owner=identities[decl['owner_id']]['name']
            if d['scope']!={'kind':'class','name':owner} or name!=owner+'::'+decl['name'] or d['type']!=decl['type'] or d['extent']!=decl['extent'] or d['linkage']!='external': fail('STATIC_DEFINITION_MISMATCH')
            static_defs.add(d['static_member_id'])
        elif scope['kind']=='class' and name in declaration_names: fail('STATIC_DEFINITION_LINK_REQUIRED')
        addr=mapped_object(pe,d['rva'],d['extent'],allowed)
        rows[ident]=dict(d,address=addr)
    if set(extra)-used_calls: fail('UNUSED_DATA_CALLABLE')
    for r in rows.values():
        if r['alias_of'] is None: continue
        root=rows.get(r['alias_of'])
        if root is None or root['alias_of'] is not None or any(root[k]!=r[k] for k in ('storage_id','rva','extent')): fail('ALIAS_RELATIONSHIP')
        if not _scope_v2 or r['linkage']!='unknown':
            if root['module_id']!=r['module_id']: fail('ALIAS_RELATIONSHIP')
            if _scope_v2 and root['linkage']!=r['linkage']: fail('ALIAS_LINKAGE_MISMATCH')
    if _scope_v2:
        # A public spelling has no original module identity. Hold ambiguity
        # against *all* data roots, even when typed internal names can coexist.
        spelling_storage={}; public_spellings=set()
        for r in rows.values():
            spelling_storage.setdefault(r['name'],set()).add(r['storage_id'])
            if r['type'] is None:
                if r['name'] in public_spellings: fail('AMBIGUOUS_PUBLIC_NAME')
                public_spellings.add(r['name'])
        if any(len(spelling_storage[n])!=1 for n in public_spellings): fail('AMBIGUOUS_PUBLIC_NAME')
    prev_end=0
    ordered=sorted(ranges)
    for start,width,ident in ordered:
        if start<prev_end: fail('OVERLAPPING_OBJECTS')
        prev_end=start+width
    # Require data aliases to be explicit in this catalog, not silently merged
    # with older public-only rows. Check interval, not merely start address.
    from bisect import bisect_right
    starts=[x[0] for x in ordered]
    old_names={r['name'] for r in base['publics']}
    for r in rows.values():
        if r['name'] in old_names: fail('LEGACY_PUBLIC_NAME_COLLISION')
    for p in base['publics']:
        i=bisect_right(starts,p['rva'])-1
        if i>=0 and p['rva']<ordered[i][0]+ordered[i][1]: fail('LEGACY_PUBLIC_STORAGE_COLLISION')
    if fm.pe_identity(pe_path,allow_no_rsds=True)['sha256']!=pins['pe_sha256']: fail('PE_SOURCE_DRIFT')
    return {'rows':dict(sorted(rows.items())),'statics':dict(sorted(statics.items())), 'callables':extra,
            'base':base,'ipi':ipi,'param':param,'pins':pins,'digest':digest}, admitted_ipi

def append_static_declarations(graph,crosswalk,statics):
    """Append fresh LF_STMEMBER leaves; instance size/field offsets unchanged."""
    ed=graph._editor; groups={}
    for d in statics.values(): groups.setdefault(d['owner_id'],[]).append(d)
    for owner_id,items in sorted(groups.items()):
        idx=crosswalk[owner_id]['type_index']; owner=ed.by_index[idx]
        old=ed.by_index.get(owner.field_list); raw=old.payload if old else b''
        members,ok=codeview.parse_fieldlist(raw, allow_nested=False)
        count=struct.unpack_from('<H',owner.payload)[0]
        if not ok or count!=len(members): fail('STATIC_OWNER_FIELDLIST')
        used={m.name for m in members}; new=[]
        for item in sorted(items,key=lambda x:x['name']):
            if item['name'] in used: fail('STATIC_MEMBER_COLLISION')
            used.add(item['name']); new.append(struct.pack('<HHI',0x150e,editing.native_access_bits(item['access']),item['type_index'])+editing._text(item['name']))
        fields=ed._add(editing._fieldlist(([raw] if raw else [])+new))
        updated=editing._structure(owner.name,owner.size,fields,count+len(new),owner.kind)
        ed.appends[idx-ed.header['end_index']]=updated
        decoded=codeview.decode_type(idx,owner.kind,updated[4:]); ed.by_index[idx]=decoded; ed.by_name[owner.name]=[decoded]

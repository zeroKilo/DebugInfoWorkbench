"""Read-only checks, deliberately separated from any future PDB writer."""
from . import pdb
from .util import file_sha256

def check_pdb(path,expected_sha256=None,expected_publics=None):
    checks={};information={};errors=[]
    try:
        with pdb.open(path) as obj:
            information=obj.info()
            t=obj.tpi()
            checks['msf_directory']=True
            checks['tpi_record_count']=len(t['records'])==t['end_index']-t['first_index']
            information['type_records']=len(t['records'])
            from . import types,codeview
            indexed=types.TypeIndex(t['records'])
            complete=0;incomplete=0;members=0
            for record in t['records']:
                if record.kind not in (codeview.LF_CLASS,codeview.LF_STRUCTURE,codeview.LF_UNION,codeview.LF_ENUM,codeview.LF_INTERFACE) or record.forward:
                    continue
                m,ok=indexed.members(record)
                if ok:complete+=1;members+=sum(x.kind != codeview.LF_NESTTYPE for x in m)
                else:incomplete+=1
            information['decoded_layouts']=complete
            information['partial_layouts']=incomplete
            information['decoded_fields']=members
            checks['fieldlist_decode']=incomplete==0
            pub=obj.publics()
            information['public_records']=len(pub)
            information['symbol_records']=obj.symbol_record_count()
            checks['public_records']=expected_publics is None or len(pub)==expected_publics
    except Exception as e:
        errors.append(type(e).__name__+': '+str(e))
    if expected_sha256 is not None:
        checks['file_sha256']=file_sha256(path).lower()==expected_sha256.lower()
    return {'passed':not errors and all(checks.values()),'checks':checks,'errors':errors,'info':information}

def compare_pdb(left,right):
    from .util import sha256
    with pdb.open(left) as a,pdb.open(right) as b:
        n=max(len(a.msf.streams),len(b.msf.streams));streams=[]
        for i in range(n):
            x=a.msf.read_stream(i) if i<len(a.msf.streams) else None
            y=b.msf.read_stream(i) if i<len(b.msf.streams) else None
            if x!=y:streams.append({'stream':i,'left_size':None if x is None else len(x),
                                    'right_size':None if y is None else len(y),
                                    'left_sha256':None if x is None else sha256(x),
                                    'right_sha256':None if y is None else sha256(y)})
        return {'identical_streams':not streams,'changed_streams':streams,'left_count':len(a.msf.streams),'right_count':len(b.msf.streams)}

def validate_type_candidate(source,candidate,allow_changed_indices=(),allowed_symbol_patches=(),allowed_module_patches=(),allowed_repairs=None):
    """Read-back guard for candidate-only TPI changes.

    This is a separate invariant checker, not an IDA import or third-party parser.
    Existing type indices, bytes, publics and every non-TPI logical stream must
    be retained. Existing complete definitions may never be changed.
    """
    from . import codeview,types
    errors=[];info={};allowed=set(allow_changed_indices);repairs=allowed_repairs or {}
    try:
        with pdb.open(source) as old,pdb.open(candidate) as new:
            old_info=old.info();new_info=new.info()
            if any(old_info[k]!=new_info[k] for k in ('version','signature','age','guid_bytes')):
                errors.append('PDB identity changed')
            if len(old.msf.streams)!=len(new.msf.streams):errors.append('Stream count changed')
            n=min(len(old.msf.streams),len(new.msf.streams))
            changed=[]
            for i in range(n):
                if old.msf.read_stream(i)!=new.msf.read_stream(i):changed.append(i)
            allowed_streams={2}
            from . import indexed_tpi
            import struct
            old_tpi=old.msf.read_stream(2)
            source_hash_index=struct.unpack_from('<H',old_tpi,20)[0]
            if source_hash_index!=0xffff:
                original_hash=old.msf.read_stream(source_hash_index)
                original_metadata=indexed_tpi.inspect(old_tpi,original_hash)
                candidate_hash=new.msf.read_stream(source_hash_index)
                candidate_metadata=indexed_tpi.inspect(new.msf.read_stream(2),candidate_hash)
                if candidate_metadata['hash_stream_index']!=source_hash_index or candidate_metadata['bucket_count']!=original_metadata['bucket_count']:
                    errors.append('Indexed TPI hash stream identity or bucket count changed')
                for i,h in enumerate(original_metadata['hashes']):
                    if i+0x1000 not in allowed and candidate_metadata['hashes'][i]!=h:
                        errors.append('Historical indexed TPI hash changed at 0x%x'%(i+0x1000))
                candidate_rows=candidate_metadata['records']
                indexed_expected,_=indexed_tpi.build(old_tpi,original_hash,candidate_rows,allowed)
                if new.msf.read_stream(2)!=indexed_expected:
                    errors.append('Unexpected indexed TPI header or record change')
                from_hash=indexed_tpi.build(old_tpi,original_hash,candidate_rows,allowed)[1]
                if candidate_hash!=from_hash:
                    errors.append('Indexed TPI hash/offset metadata did not round-trip')
                allowed_streams.add(source_hash_index)
            symbol_index=old.dbi()['symbol_stream']
            expected_symbols=None
            if allowed_symbol_patches:
                from . import procedures
                import struct
                if new.dbi()['symbol_stream']!=symbol_index:
                    errors.append('DBI symbol-stream index changed')
                before_symbols=old.msf.read_stream(symbol_index)
                after_symbols=new.msf.read_stream(symbol_index)
                expected=bytearray(before_symbols)
                identities={(r.name,r.segment,r.offset):r for r in procedures.direct_records(before_symbols)}
                for item in allowed_symbol_patches:
                    identity=item['identity'];idx=item['type_index'];off=item['field_offset']
                    record=identities.get(identity)
                    if record is None or record.type_field_offset!=off:
                        errors.append('Direct procedure identity/offset mismatch: '+str(identity));continue
                    if struct.unpack_from('<I',expected,off)[0]!=0:
                        errors.append('Original procedure type was not empty: '+str(identity));continue
                    struct.pack_into('<I',expected,off,idx)
                expected_symbols=bytes(expected)
                after_direct={(r.name,r.segment,r.offset):r for r in procedures.direct_records(after_symbols)}
                for item in allowed_symbol_patches:
                    record=after_direct.get(item['identity'])
                    if record is None or record.type_index!=item['type_index']:
                        errors.append('Direct procedure type did not round-trip: '+str(item['identity']))
            if allowed_module_patches:
                from . import module_symbols
                import struct
                before_refs=module_symbols.references(old)
                after_refs=module_symbols.references(new)
                before_by_key={(r.name,r.section,r.offset,r.reference_offset):r for r in before_refs}
                after_by_key={(r.name,r.section,r.offset,r.reference_offset):r for r in after_refs}
                if len(before_by_key)!=len(before_refs) or len(after_by_key)!=len(after_refs):
                    errors.append('Ambiguous procedure-reference identity inventory')
                if set(before_by_key)!=set(after_by_key):
                    errors.append('Procedure reference identities changed')
                patched_streams={}
                for item in allowed_module_patches:
                    key=(*item['identity'],item['reference_offset'])
                    ref=before_by_key.get(key)
                    later=after_by_key.get(key)
                    if (ref is None or later is None or ref.module_stream!=item['module_stream'] or
                            ref.module_offset!=item['module_offset'] or ref.module_index!=item['module_index'] or
                            ref.type_field_offset!=item['field_offset'] or ref.type_index!=0):
                        errors.append('Module procedure source identity mismatch: '+str(key));continue
                    if later.type_index!=item['type_index']:
                        errors.append('Module procedure type failed reference round-trip: '+str(key))
                    this_local=item.get('this_local')
                    if this_local is not None:
                        if (not isinstance(this_local,dict) or
                                set(this_local)-{'type_index','register','offset','name'} or
                                type(this_local.get('type_index')) is not int or
                                type(this_local.get('register')) is not int or
                                type(this_local.get('offset',0)) is not int or
                                not isinstance(this_local.get('name','this'),str)):
                            errors.append('Invalid module this-local authorization: '+str(key));continue
                    patched_streams.setdefault(ref.module_stream,[]).append((ref,item))
                old_modules=old.modules()
                insertions=[]
                for sid,pairs in patched_streams.items():
                    module_row=next((m for m in old_modules if m.stream==sid),None)
                    if module_row is None:
                        errors.append('Module stream has no DBI descriptor: '+str(sid));continue
                    expected=old.msf.read_stream(sid)
                    symbol_bytes=module_row.symbol_bytes
                    for ref,item in sorted(pairs,key=lambda pair:pair[0].module_offset,reverse=True):
                        off=ref.type_field_offset
                        if struct.unpack_from('<I',expected,off)[0]!=0:
                            errors.append('Duplicate/previously typed module procedure slot');continue
                        patched=bytearray(expected)
                        struct.pack_into('<I',patched,off,item['type_index'])
                        expected=bytes(patched)
                        this_local=item.get('this_local')
                        if this_local is not None:
                            try:
                                expected,delta=module_symbols.insert_this_local(
                                    expected,symbol_bytes,ref.module_offset,
                                    type_index=this_local['type_index'],register=this_local['register'],
                                    offset=this_local.get('offset',0),name=this_local.get('name','this'))
                            except PdbError as exc:
                                errors.append('Module this-local authorization failed: '+str(exc));break
                            symbol_bytes+=delta
                            insertions.append((ref.record_end,delta,ref.module_index))
                    if expected!=new.msf.read_stream(sid):
                        errors.append('Unexpected module procedure stream bytes modified')
                    else:
                        allowed_streams.add(sid)
                base_symbols=(expected_symbols if expected_symbols is not None
                              else old.msf.read_stream(symbol_index))
                expected_symbols=bytearray(base_symbols)
                expected_dbi=old.msf.read_stream(3)
                for point,delta,module_index in sorted(insertions,key=lambda row:row[0],reverse=True):
                    expected_symbols=bytearray(module_symbols.adjust_procref_module_offsets(
                        bytes(expected_symbols),point,delta,module_index=module_index))
                    expected_dbi=module_symbols.adjust_dbi_module_cbuf_syms(expected_dbi,module_index,delta)
                expected_symbols=bytes(expected_symbols)
                if new.msf.read_stream(3)!=expected_dbi:
                    errors.append('Unexpected DBI module symbol counts modified')
                else:
                    allowed_streams.add(3)
                for key,before_ref in before_by_key.items():
                    after_ref=after_by_key.get(key)
                    if (after_ref is not None and (before_ref.type_index != after_ref.type_index) and
                            not any(key == (*item['identity'],item['reference_offset']) for item in allowed_module_patches)):
                        errors.append('Unapproved module procedure type changed')
            if allowed_symbol_patches or allowed_module_patches:
                if expected_symbols is None:
                    errors.append('Symbol stream expectation was not constructed')
                elif new.msf.read_stream(symbol_index)!=expected_symbols:
                    errors.append('Unexpected symbol stream bytes modified')
                else:
                    allowed_streams.add(symbol_index)
            if set(changed)-allowed_streams:errors.append('Unexpected stream changes: '+str(changed))
            before=old.tpi();after=new.tpi()
            if before['first_index']!=after['first_index']:errors.append('TPI index base changed')
            if after['end_index']<before['end_index']:errors.append('TPI record count decreased')
            orig=before['records'];new_rec=after['records']
            for a,b in zip(orig,new_rec):
                if a.index!=b.index:errors.append('Existing type index changed');break
                if a.kind!=b.kind:errors.append('Existing type kind changed at 0x%x'%a.index)
                if a.payload!=b.payload:
                    if a.index not in allowed:errors.append('Unexpected type change at 0x%x'%a.index)
                    elif a.index in repairs:
                        action=repairs[a.index]
                        if a.kind!=b.kind or a.name!=b.name:
                            errors.append('Repair changed type identity at 0x%x'%a.index)
                        elif action in ('replace_complete',) and (a.forward or b.forward or a.size!=b.size):
                            errors.append('Unsafe same-index complete repair at 0x%x'%a.index)
                        elif action=='downgrade_forward' and (a.forward or not b.forward):
                            errors.append('Unsafe complete-to-forward downgrade at 0x%x'%a.index)
                        elif action=='repair_enum_unknown_underlying' and (not a.forward or b.forward or a.kind!=codeview.LF_ENUM):
                            errors.append('Invalid unknown-underlying enum repair at 0x%x'%a.index)
                        elif action not in ('replace_complete','downgrade_forward','repair_enum_unknown_underlying'):
                            errors.append('Unknown repair authorization at 0x%x'%a.index)
                    elif not a.forward or b.forward or a.name!=b.name:
                        errors.append('Unsafe forward completion at 0x%x'%a.index)
            if len(orig)>len(new_rec):errors.append('Original type records lost')
            typemap={r.index:r for r in new_rec}
            new_idx=types.TypeIndex(new_rec)
            for r in new_rec:
                if r.index<before['end_index'] and r.index not in allowed:continue
                if r.kind==0x1001:
                    from . import procedures
                    try:procedures.decode_modifier(r.index,typemap)
                    except Exception as exc:errors.append('Invalid LF_MODIFIER at 0x%x: %s'%(r.index,exc))
                elif r.kind==0x1002:
                    if len(r.payload)!=8:errors.append('Malformed pointer type at 0x%x'%r.index);continue
                    target,attr=__import__('struct').unpack_from('<II',r.payload)
                    if target>=0x1000 and target not in typemap:errors.append('Dangling pointer target at 0x%x'%r.index)
                    if r.index>=before['end_index'] and (((attr>>13)&0x3f)!=8 or (attr&31)!=12):
                        errors.append('New pointer not supported x64 near-pointer at 0x%x'%r.index)
                    from . import procedures
                    try:procedures.decode_reference(r.index,typemap)
                    except Exception as exc:errors.append('Invalid reference at 0x%x: %s'%(r.index,exc))
                elif r.kind in (codeview.LF_STRUCTURE,codeview.LF_CLASS,codeview.LF_ENUM,codeview.LF_UNION):
                    if not r.forward and r.field_list:
                        fields,complete=new_idx.members(r, allow_nested=False)
                        if not complete:errors.append('Undecodable field list at 0x%x'%r.index)
                        actual_count=int.from_bytes(r.payload[:2],'little')
                        if actual_count!=len(fields):errors.append('Field count mismatch at 0x%x'%r.index)
                        for f in fields:
                            if f.type_index is not None and f.type_index>=0x1000 and f.type_index not in typemap:
                                errors.append('Dangling member type at 0x%x'%r.index)
                    elif r.field_list and r.field_list not in typemap:
                        errors.append('Missing field list at 0x%x'%r.index)
                elif r.kind==0x1503:
                    if len(r.payload)<10:
                        errors.append('Truncated array type at 0x%x'%r.index)
                    else:
                        elem,key=__import__('struct').unpack_from('<II',r.payload)
                        width,offset=codeview.numeric_leaf(r.payload,8)
                        if not isinstance(width,int) or width<=0 or offset>=len(r.payload):
                            errors.append('Malformed array width at 0x%x'%r.index)
                        for typ in (elem,key):
                            if typ>=0x1000 and typ not in typemap:errors.append('Dangling array reference at 0x%x'%r.index)
                elif r.kind==0x1205:
                    import struct
                    if len(r.payload)<6:
                        errors.append('Truncated LF_BITFIELD at 0x%x'%r.index)
                    else:
                        underlying,bits,pos=struct.unpack_from('<IBB',r.payload)
                        from .editing import BUILTINS
                        widths={x[0]:x[1] for k,x in BUILTINS.items() if k.startswith(('int','uint','cv_')) or k=='char'}
                        if underlying not in widths or not 0<bits<=widths[underlying]*8 or pos+bits>widths[underlying]*8:
                            errors.append('Invalid LF_BITFIELD storage at 0x%x'%r.index)
                elif r.kind==0x1203:
                    fields,complete=codeview.parse_fieldlist(r.payload, allow_nested=False)
                    if not complete:errors.append('Invalid newly authored LF_FIELDLIST at 0x%x'%r.index)
                elif r.kind in (0x1008,0x1009):
                    from . import procedures
                    try:
                        procedures.decode_type(r.index,typemap)
                    except Exception as e:
                        errors.append('Invalid procedure type at 0x%x: %s'%(r.index,e))
                elif r.kind==0x1201:
                    import struct
                    if len(r.payload)<4:
                        errors.append('Truncated LF_ARGLIST at 0x%x'%r.index)
                    else:
                        n=struct.unpack_from('<I',r.payload)[0]
                        if n>65535 or len(r.payload)!=4+4*n:
                            errors.append('Invalid LF_ARGLIST length at 0x%x'%r.index)
                        else:
                            for pos in range(4,len(r.payload),4):
                                ty=struct.unpack_from('<I',r.payload,pos)[0]
                                if ty>=0x1000 and ty not in typemap:
                                    errors.append('Unresolved LF_ARGLIST ref at 0x%x'%r.index)
            info={'original_types':len(orig),'candidate_types':len(new_rec),
                  'appended_records':len(new_rec)-len(orig),'completed_forwards':len(allowed-set(repairs)), 'explicit_repairs':len(repairs),
                  'changed_streams':changed,'public_records':len(new.publics())}
            if old.publics()!=new.publics():errors.append('Public records changed')
    except Exception as exc:
        errors.append(type(exc).__name__+': '+str(exc))
    return {'passed':not errors,'errors':errors,'info':info}

def require_metrics(actual,expected):
    """Named baseline count guard; no counters or certification states are inferred.

    Caller specifies independent expected values and reports the exact mismatches.
    """
    errors=[]
    for name,wanted in sorted(expected.items()):
        if name not in actual:errors.append('Missing metric: '+name)
        elif actual[name]!=wanted:errors.append('%s: expected %r, got %r'%(name,wanted,actual[name]))
    return {'passed':not errors,'errors':errors,'checked':sorted(expected)}

def certified_type_regression(source,candidate,type_names,*,expected_publics=None):
    """Assert selected original CodeView declarations and fieldlist bytes unchanged.

    This complements, but cannot replace, a separate parser/IDA validation.
    """
    from . import types
    errors=[];checks=0
    with pdb.open(source) as orig,pdb.open(candidate) as newer:
        a=types.TypeIndex.from_pdb(orig);b=types.TypeIndex.from_pdb(newer)
        for name in sorted(set(type_names)):
            old=[r for r in a.find(name,include_forward=False)]
            new=[r for r in b.find(name,include_forward=False)]
            if len(old)!=1 or len(new)!=1:
                errors.append('Not a unique complete definition: '+name);continue
            x,y=old[0],new[0];checks+=1
            if (x.index,x.kind,x.payload)!=(y.index,y.kind,y.payload):
                errors.append('Changed certified type: '+name)
            if x.field_list:
                old_field=a.get(x.field_list);new_field=b.get(x.field_list)
                if old_field is None or new_field is None or old_field.payload!=new_field.payload:
                    errors.append('Changed certified fields: '+name)
        pa,pb=orig.publics(),newer.publics()
        if pa!=pb:errors.append('Original public records changed')
        if expected_publics is not None and (len(pa)!=expected_publics or len(pb)!=expected_publics):
            errors.append('Public record count does not match baseline')
    return {'passed':not errors,'errors':errors,'checked_certified_types':checks,
            'public_records_preserved':not any('public' in x.lower() for x in errors)}

def validate_procedure_candidate(source,candidate,*,allow_changed_indices=(),direct_links=(),module_links=(),allowed_repairs=None):
    """Validate original bytes and all newly authored CodeView procedure records.

    The implementation deliberately does not claim third-party PDB parsing,
    external signature evidence certification or IDA importer acceptance.
    """
    return validate_type_candidate(source,candidate,
        allow_changed_indices=allow_changed_indices,
        allowed_symbol_patches=direct_links,allowed_module_patches=module_links,allowed_repairs=allowed_repairs)

def validate_public_procedure_candidate(source,candidate,link):
    """Candidate-only structural check with independent MSF/CodeView read-back.

    Checks each modified logical stream, existing type/symbol identities,
    appended S_GPROC32/S_END/S_PROCREF links, GSI bucket consistency and
    procedure-type round trip. Does not establish external ABI or IDA import.
    """
    import struct
    from . import module_symbols,procedures,gsi,public_procedures
    errors=[];information={}
    try:
        with pdb.open(source) as old,pdb.open(candidate) as new:
            a,b=old.info(),new.info()
            for key in ('version','signature','age','guid_bytes'):
                if a[key]!=b[key]:errors.append('Changed PDB identity: '+key)
            if len(old.msf.streams)!=len(new.msf.streams):errors.append('Changed MSF stream count')
            expected={2,3,link['module_stream'],link['symbol_stream'],link['gsi_stream']}
            source_hash_index=struct.unpack_from('<H',old.msf.read_stream(2),20)[0]
            if source_hash_index!=0xffff:expected.add(source_hash_index)
            changed=[i for i in range(min(len(old.msf.streams),len(new.msf.streams)))
                     if old.msf.read_stream(i)!=new.msf.read_stream(i)]
            if set(changed)!=expected:errors.append('Unexpected changed logical streams: '+str(changed))
            if old.dbi()!=new.dbi():errors.append('Changed DBI header linkage')
            if old.publics()!=new.publics():errors.append('Changed original public identities')
            if old.symbol_record_count()+1!=new.symbol_record_count():errors.append('Unexpected symbol record count')
            oldtypes=old.tpi()['records'];newtypes=new.tpi()['records']
            if len(newtypes)<=len(oldtypes) or any(x!=y for x,y in zip(oldtypes,newtypes)):
                errors.append('Original CodeView type records changed or no appended types')
            mapping={r.index:r for r in newtypes}
            proto=procedures.decode_type(link['type_index'],mapping)
            if proto.type_index!=link['type_index']:errors.append('New procedure type failed readback')
            for key,data_key in ((3,'dbi_data'),(link['module_stream'],'module_data'),
                                 (link['symbol_stream'],'global_data'),(link['gsi_stream'],'gsi_data')):
                if new.msf.read_stream(key)!=link[data_key]:
                    errors.append('Candidate stream disagrees with staged expected bytes: '+str(key))
            # Legacy prefixes may contain original, historically noncanonical
            # procedure/public names. Preserve their physical bytes and structural
            # identities; exact public matching remains mandatory for NEW links.
            oldref=module_symbols.references(old,require_public=False)
            newref=module_symbols.references(new,require_public=False)
            public_keys=[(p.name,p.segment,p.offset) for p in old.publics()]
            if len(newref)!=len(oldref)+1 or newref[:len(oldref)]!=oldref:
                errors.append('Pre-existing procedure references changed or new reference missing')
            else:
                extra=newref[-1]
                if public_keys.count(link['identity'])!=1:
                    errors.append('Appended procedure has no unique exact public identity')
                if ((extra.name,extra.section,extra.offset)!=link['identity'] or
                        extra.module_index!=link['module_index'] or
                        extra.module_offset!=link['module_offset'] or
                        extra.reference_offset!=link['reference_offset'] or
                        extra.type_index!=link['type_index'] or
                        extra.length!=link['length'] or extra.record_end!=link['scope_end']):
                    errors.append('Appended module procedure/reference failed structural round-trip')
            oldmod=old.msf.read_stream(link['module_stream'])
            newmod=new.msf.read_stream(link['module_stream'])
            before_desc=public_procedures._module_header_offset(old.msf.read_stream(3),link['module_index'])
            after_desc=public_procedures._module_header_offset(new.msf.read_stream(3),link['module_index'])
            oldregion,oldtail,_=public_procedures._split_line_free_module(oldmod,*struct.unpack_from('<III',old.msf.read_stream(3),before_desc+36))
            newregion,newtail,_=public_procedures._split_line_free_module(newmod,*struct.unpack_from('<III',new.msf.read_stream(3),after_desc+36))
            if not newregion.startswith(oldregion) or oldtail!=newtail:errors.append('Modified existing module symbol bytes or trailer')
            if link['module_offset']!=len(oldregion) or link['scope_end']+4!=len(newregion):errors.append('Incorrect appended module symbol boundaries')
            if len(newmod)-len(oldmod)!=link['appended_module_bytes']:
                errors.append('Module symbol region size mismatch')
            oldglob=old.msf.read_stream(link['symbol_stream'])
            newglob=new.msf.read_stream(link['symbol_stream'])
            if not newglob.startswith(oldglob):errors.append('Modified existing global symbol bytes')
            if len(newglob)-len(oldglob)!=link['appended_symbol_bytes']:
                errors.append('Global symbol region size mismatch')
            olddbi=old.msf.read_stream(3);newdbi=new.msf.read_stream(3)
            patched=bytearray(olddbi)
            offset=link['module_metadata_offset']+36 if 'module_metadata_offset' in link else None
            if offset is None:
                from .public_procedures import _module_header_offset
                offset=_module_header_offset(olddbi,link['module_index'])+36
            struct.pack_into('<I',patched,offset,struct.unpack_from('<I',patched,offset)[0]+link['appended_module_bytes'])
            if bytes(patched)!=newdbi:errors.append('Unexpected DBI fields modified')
            before_index=gsi.decode(old.msf.read_stream(link['gsi_stream']),oldglob)
            after_index=gsi.decode(new.msf.read_stream(link['gsi_stream']),newglob)
            if after_index['entries']!=before_index['entries']+1:
                errors.append('GSI index does not include new procedure reference')
            if old.msf.read_stream(link['public_stream'])!=new.msf.read_stream(link['public_stream']):
                errors.append('PSI public index changed')
            information={'changed_streams':changed,'original_publics':len(old.publics()),
                         'original_procedure_references':len(oldref),'candidate_references':len(newref),
                         'original_types':len(oldtypes),'candidate_types':len(newtypes),
                         'index_entries':after_index['entries'],'candidate_only':True}
    except Exception as exc:errors.append(type(exc).__name__+': '+str(exc))
    return {'passed':not errors,'errors':errors,'info':information}

def validate_public_procedure_batch_candidate(source, candidate, links, *, allowed_repairs=None):
    """Independent structural read-back for all newly linked public procedures.

    Re-parses the saved MSF, DBI, symbols, GSI and CodeView type records;
    validates original byte preservation and individually matches every new link.
    This is NOT external source/ABI or IDA importer certification.
    """
    import struct
    from . import module_symbols, procedures, gsi, public_procedures, codeview
    errors=[];info={};allowed_repairs=allowed_repairs or {}
    try:
        if not links:raise PdbError('Empty procedure association batch')
        with pdb.open(source) as old,pdb.open(candidate) as new:
            for field in ('version','signature','age','guid_bytes'):
                if old.info()[field]!=new.info()[field]:errors.append('PDB identity changed: '+field)
            if len(old.msf.streams)!=len(new.msf.streams):errors.append('MSF stream count changed')
            module_streams={r['module_stream'] for r in links}
            global_idx=links[0]['symbol_stream'];gsi_idx=links[0]['gsi_stream'];psi_idx=links[0]['public_stream']
            expected={2,3,global_idx,gsi_idx}|module_streams
            original_tpi=old.msf.read_stream(2)
            source_hash_index=struct.unpack_from('<H',original_tpi,20)[0]
            if source_hash_index!=0xffff:expected.add(source_hash_index)
            changed=[i for i in range(min(len(old.msf.streams),len(new.msf.streams)))
                     if old.msf.read_stream(i)!=new.msf.read_stream(i)]
            if set(changed)!=expected:errors.append('Unexpected changed logical streams: '+str(changed))
            if old.dbi()!=new.dbi():errors.append('DBI linkage changed')
            if old.publics()!=new.publics():errors.append('Original publics changed')
            if old.msf.read_stream(psi_idx)!=new.msf.read_stream(psi_idx):errors.append('PSI changed')
            if new.symbol_record_count()!=old.symbol_record_count()+len(links):
                errors.append('Global symbol record count mismatch')
            oldtypes=old.tpi()['records'];newtypes=new.tpi()['records']
            if len(newtypes)<=len(oldtypes):errors.append('No newly authored type records')
            for a,b in zip(oldtypes,newtypes):
                if a==b:continue
                action=allowed_repairs.get(a.index)
                if not action or a.kind!=b.kind or a.name!=b.name:
                    errors.append('Unauthorized original type record modification: 0x%x'%a.index)
                elif action=='replace_complete' and (a.forward or b.forward or a.size!=b.size):
                    errors.append('Invalid complete type replacement: 0x%x'%a.index)
                elif action=='downgrade_forward' and (a.forward or not b.forward):
                    errors.append('Invalid downgrade: 0x%x'%a.index)
                elif action=='repair_enum_unknown_underlying' and (not a.forward or b.forward or a.kind!=codeview.LF_ENUM):
                    errors.append('Invalid T_VOID enum repair: 0x%x'%a.index)
                elif action not in ('replace_complete','downgrade_forward','repair_enum_unknown_underlying','complete_enum_forward','complete_forward'):
                    errors.append('Unknown original record edit: 0x%x'%a.index)
            if source_hash_index!=0xffff:
                from . import indexed_tpi
                try:
                    updated_tpi,updated_hash=indexed_tpi.build(original_tpi,old.msf.read_stream(source_hash_index),
                        indexed_tpi.inspect(new.msf.read_stream(2),new.msf.read_stream(source_hash_index))['records'],allowed_repairs)
                    if updated_tpi!=new.msf.read_stream(2) or updated_hash!=new.msf.read_stream(source_hash_index):
                        errors.append('Indexed TPI hash/offset reconstruction mismatch')
                except Exception as exc:errors.append('Indexed TPI invalid: '+str(exc))
            type_map={r.index:r for r in newtypes}
            for link in links:
                try:procedures.decode_type(link['type_index'],type_map)
                except Exception as exc:errors.append('Invalid procedure type %s: %s'%(link['type_index'],exc))
            # Old S_PROCREF records must round-trip without synthesizing public
            # equivalence for historical decorated-name differences. Only the
            # appended rows must have uniquely matching source public identities.
            oldrefs=module_symbols.references(old,require_public=False)
            newrefs=module_symbols.references(new,require_public=False)
            from collections import Counter
            public_counts=Counter((p.name,p.segment,p.offset) for p in old.publics())
            if len(newrefs)!=len(oldrefs)+len(links) or newrefs[:len(oldrefs)]!=oldrefs:
                errors.append('Original references changed or wrong number appended')
            else:
                for link,got in zip(links,newrefs[len(oldrefs):]):
                    if public_counts[link['identity']]!=1:
                        errors.append('Appended procedure has no unique exact public identity: '+str(link['identity']))
                    if ((got.name,got.section,got.offset)!=link['identity'] or
                            got.module_index!=link['module_index'] or
                            got.module_stream!=link['module_stream'] or
                            got.module_offset!=link['module_offset'] or
                            got.reference_offset!=link['reference_offset'] or
                            got.type_index!=link['type_index'] or got.length!=link['length'] or
                            got.record_end!=link['scope_end']):
                        errors.append('Procedure association read-back mismatch: '+str(link['identity']))
            oldglobal=old.msf.read_stream(global_idx);newglobal=new.msf.read_stream(global_idx)
            if not newglobal.startswith(oldglobal):errors.append('Original global symbols modified')
            if len(newglobal)-len(oldglobal)!=sum(r['appended_symbol_bytes'] for r in links):
                errors.append('Global symbol append length mismatch')
            olddbi=old.msf.read_stream(3);newdbi=new.msf.read_stream(3)
            predicted_dbi=bytearray(olddbi)
            for mod_stream in module_streams:
                specific=[r for r in links if r['module_stream']==mod_stream]
                oldmod=old.msf.read_stream(mod_stream);newmod=new.msf.read_stream(mod_stream)
                desc=public_procedures._module_header_offset(olddbi,specific[0]['module_index'])
                newdesc=public_procedures._module_header_offset(newdbi,specific[0]['module_index'])
                oldregion,oldtail,_=public_procedures._split_line_free_module(oldmod,*struct.unpack_from('<III',olddbi,desc+36))
                newregion,newtail,_=public_procedures._split_line_free_module(newmod,*struct.unpack_from('<III',newdbi,newdesc+36))
                if not newregion.startswith(oldregion) or oldtail!=newtail:errors.append('Original module symbol bytes or trailer changed')
                delta=sum(r['appended_module_bytes'] for r in specific)
                if len(newmod)-len(oldmod)!=delta:errors.append('Module append byte count mismatch')
                mpos=desc+36
                if any(r['module_metadata_offset']!=desc for r in specific):errors.append('Incorrect module descriptor offset')
                original_size=struct.unpack_from('<I',predicted_dbi,mpos)[0]
                if original_size+delta>0xffffffff:errors.append('DBI byte count overflow')
                else:struct.pack_into('<I',predicted_dbi,mpos,original_size+delta)
                # Verify exact appended framed records using independent symbol parser.
                cursor=len(oldregion)
                for row in specific:
                    if row['module_offset']!=cursor:errors.append('Incorrect module append offset')
                    if cursor+4>len(newregion):errors.append('Truncated appended module procedure');continue
                    reclen,kind=struct.unpack_from('<HH',newmod,cursor)
                    if kind!=procedures.S_GPROC32 or reclen<2 or cursor+reclen+2>len(newregion):
                        errors.append('Invalid appended S_GPROC32 framing');continue
                    end=cursor+reclen+2
                    if end!=row['scope_end']:errors.append('Incorrect scope end offset')
                    if end+4>len(newregion) or struct.unpack_from('<HH',newmod,end)!=(2,public_procedures.S_END):
                        errors.append('Missing S_END scope record')
                    cursor=end+4
                if cursor!=len(newregion):errors.append('Unexpected trailing module symbol data')
            if bytes(predicted_dbi)!=newdbi:errors.append('Unexpected DBI modifications')
            # Check the individual global records at exactly reported offsets.
            for row in links:
                off=row['reference_offset']
                if off+4>len(newglobal):errors.append('Global reference offset out of bounds');continue
                n,k=struct.unpack_from('<HH',newglobal,off)
                if k!=module_symbols.S_PROCREF or n+2!=row['appended_symbol_bytes']:
                    errors.append('Malformed appended global S_PROCREF')
                else:
                    checksum,modoff,imod=struct.unpack_from('<IIH',newglobal,off+4)
                    name=newglobal[off+14:off+n+2].split(b'\0',1)[0]
                    if (checksum!=0 or modoff!=row['module_offset'] or imod!=module_symbols.encode_imod(row['module_index']) or
                            name!=row['identity'][0].encode('utf-8')):
                        errors.append('Appended S_PROCREF contents disagree with association')
            oldgsi=gsi.decode(old.msf.read_stream(gsi_idx),oldglobal)
            newgsi=gsi.decode(new.msf.read_stream(gsi_idx),newglobal)
            if newgsi['entries']!=oldgsi['entries']+len(links):errors.append('GSI reference count mismatch')
            # Rebuilding from independent global symbol byte parse checks the entire
            # bucket bitmap, offsets and deterministic canonical grouping.
            if gsi.rebuild(newglobal)!=new.msf.read_stream(gsi_idx):errors.append('GSI canonical reconstruction mismatch')
            legacy_mismatches=sum(public_counts[(r.name,r.section,r.offset)]==0 for r in oldrefs)
            info={'changed_streams':changed,'original_publics':len(old.publics()),
                  'original_procedure_references':len(oldrefs),'candidate_references':len(newrefs),
                  'legacy_name_mismatch_preserved':legacy_mismatches,
                  'new_exact_public_identities_verified':len(links),
                  'new_reference_count':len(links),'module_streams':sorted(module_streams),
                  'original_types':len(oldtypes),'candidate_types':len(newtypes),
                  'index_entries':newgsi['entries'],'candidate_only':True}
    except Exception as exc:errors.append(type(exc).__name__+': '+str(exc))
    return {'passed':not errors,'errors':errors,'info':info}

"""Physical detached companion readback, not just writer report checks."""
from dataclasses import FrozenInstanceError, replace
from struct import unpack_from

import pytest
from workbench._dwarf_model import native_generation as ng
from workbench._dwarf_model.contract import DwarfModelError
from workbench._dwarf_model.model import MetadataModel
from workbench.elf import inspect
from workbench.elf_companion_packer import pack_elf
from workbench.errors import DwarfMetadataError
from test_dwarf_source_admission import make
from dwarf_canonical_fixtures import catalog as frozen, SOURCE, E
from test_dwarf_type_admission import scalar

def physical(raw):
    assert raw[:7] == b'\x7fELF\x01\x01\x01'
    kind,machine,_,_,phoff,off,flags,ehsize,_,phnum,entsize,count,strings = unpack_from('<HHIIIIIHHHHHH',raw,16)
    assert (kind,machine,phoff,phnum,ehsize,entsize)==(3,40,0,0,52,40)
    headers=[unpack_from('<10I',raw,off+i*entsize) for i in range(count)]
    def payload(h):
        assert h[1]!=8 and h[4]+h[5]<=len(raw)
        return raw[h[4]:h[4]+h[5]]

    def string(buf,i):
        return buf[i:buf.index(b'\0',i)].decode('utf8')
    names=[string(payload(headers[strings]),h[0]) for h in headers]
    assert len(set(names))==len(names)
    table=headers[names.index('.symtab')]
    assert table[1]==2 and table[9]==16 and table[5]%16==0
    assert names[table[6]]=='.strtab'
    syms=payload(table); strtab=payload(headers[table[6]])
    assert syms[:16]==bytes(16)
    rows=[]
    for i in range(1,len(syms)//16):
        n,v,s,info,other,sec=unpack_from('<IIIBBH',syms,i*16)
        assert (i<table[7])==(info>>4==0)
        rows.append((string(strtab,n),v,s,info&15,info>>4,other,sec))
    return flags,names,headers,rows

def check_output(result, source):
    flags,names,headers,rows=physical(result.data)
    inv=inspect(source)
    assert flags==inv.abi_flags
    assert rows==[(s.name,s.raw_value,s.size,s.kind,s.binding,s.raw_other,s.section_index) for s in result.symbols]
    notes=dict(result.build_id_notes)
    for orig,out in result.section_map:
        s=inv.sections[orig]; h=headers[out]
        assert names[out]==s['name'] and h[2:4]==(s['flags'],s['address']) and h[5]==s['size']
        assert h[8]==max(1,s['alignment'])
        assert h[1]==(7 if orig in notes else 8)
        if orig in notes:
            assert result.data[h[4]:h[4]+h[5]]==notes[orig]
    assert len(result.section_map)==sum(bool(s['index'] and s['flags']&2) for s in inv.sections)
    return names, rows

@pytest.mark.parametrize('case',['recovered_c11','recovered_cpp','function_contracts','experimental_typed_entry'])
def test_complete_companion(case):
    snap=frozen(case)
    m=make(snap); before=m.snapshot()
    result=ng.generate_companion(m)
    assert result==ng.generate_companion(m) and m.snapshot()==before
    names,rows=check_output(result,SOURCE)
    assert '.debug_info' in names and len(rows)==5
    assert result.source_sha256==snap['source']['sha256'] and result.revision==m.revision()
    with pytest.raises(FrozenInstanceError):
        result.data=b''
    if case=='experimental_typed_entry':
        assert sum(r[2]==0 for r in rows)==2

def test_symbol_only():
    m=make(frozen('symbols_only'))
    result=ng.generate_companion(m)
    names,rows=check_output(result,SOURCE)
    assert not any(n.startswith('.debug_') for n in names)
    assert len(rows)==5 and result.offsets==()

def test_entry_only_and_alias():
    result=ng.generate_companion(make(frozen('entries_entry_pc')))
    names,rows=check_output(result,SOURCE)
    assert '.debug_info' in names and sum(r[2]==0 for r in rows)==2
    result=ng.generate_companion(make(frozen('alias')))
    _,rows=check_output(result,SOURCE)
    assert rows[0][0]=='doc_alias' and rows[0][4:6]==(0,2)

def test_no_legacy_builder_or_packer_wrapper():
    model=make(frozen("recovered_c11"))
    result=ng.generate_companion(model)
    assert len(check_output(result,SOURCE)[1])==5 and result.offsets
    empty=ng.generate_companion(MetadataModel(SOURCE,language='c++'))
    assert check_output(empty,SOURCE)[1]==[] and empty.offsets==()

@pytest.mark.parametrize('drift',['source','revision'])
def test_drift_after_pack(tmp_path,monkeypatch,drift):
    source=tmp_path/'source.so'; source.write_bytes(SOURCE.read_bytes())
    m=make(frozen("recovered_c11"),source=source)
    def changed(*args,**kwargs):
        result=pack_elf(*args,**kwargs)
        if drift=='source':
            source.write_bytes(source.read_bytes()+b'x')
        else:
            m.add_metadata(m.fragment(types=[scalar('new_type')]))
        return result
    monkeypatch.setattr(ng,'pack_elf',changed)
    with pytest.raises(DwarfModelError,match='SOURCE_DRIFT' if drift=='source' else 'REVISION_DRIFT'):
        ng.generate_companion(m)

@pytest.mark.parametrize('case',['collision','unknown_note','wrong_order','debug_count'])
def test_packer_checks(case):
    inv=inspect(SOURCE); sections=[dict(s) for s in inv.sections]
    kwargs=dict(selected_symbols=[],note_payloads={}); debug=()
    if case=='collision':
        next(s for s in sections if s['flags']&2)['name']='.symtab'
        inv=replace(inv,sections=tuple(sections))
    elif case=='unknown_note':
        kwargs['note_payloads']={0:b'x'}
    elif case=='wrong_order':
        kwargs['selected_symbols']=[{'binding':1},{'binding':0}]
    else:
        debug=(b'x',)
    with pytest.raises(DwarfMetadataError):
        pack_elf(inv,debug,**kwargs)

def test_distinct_physical_rows_not_merged():
    from workbench.elf_symbol_facts import _originals
    from workbench._dwarf_model.admission import _physical
    source=SOURCE.with_name('witness.full.so')
    originals=[_physical(r) for r in _originals(inspect(source),source)
               if r['defined'] and r['kind'] in (1,2) and r['binding'] in (0,1,2) and r['name']]
    m=MetadataModel(source,language='c++')
    m.add_metadata(m.fragment(original_symbols=originals))
    r=ng.generate_companion(m)
    _,rows=check_output(r,source)
    assert len(rows)==6 and len(set(rows))==5
    assert len({s.key for s in r.symbols})==6
    n=MetadataModel(source,language='c++')
    n.add_metadata(n.fragment(original_symbols=list(reversed(originals))))
    assert r==ng.generate_companion(n)

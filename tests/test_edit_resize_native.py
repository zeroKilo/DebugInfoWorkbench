"""Native candidate execution and exact independent comparisons."""
import struct

import pytest
from workbench import msf
from workbench.errors import PdbError
from workbench.pdb import PDB
from dev.pdb_edit_verification.pdb_edit_resize_native import _save_resize
from dev.pdb_edit_verification.pdb_edit_resize_compare import compare_resize
from workbench.util import file_sha256
from test_edit_resize import declarations, make_diamond, validate
from test_edit_source_preflight import OPERATIONS, growth_fixture


@pytest.mark.parametrize('operation', OPERATIONS)
@pytest.mark.parametrize('hashless', [False, True])
def test_legacy_native_parity(tmp_path, operation, hashless):
    source, req, old = growth_fixture(tmp_path, operation, hashless)
    digest = file_sha256(source)
    root = min(old)
    layouts = declarations(source, root, {i:s+4 for i,s in old.items()})
    legacy, candidate, repeat = [tmp_path/n for n in ('legacy.pdb','new.pdb','repeat.pdb')]
    with PDB(source) as pdb:
        getattr(pdb,'integrate_udt_'+operation)(legacy,**req)
    report = _save_resize(source,candidate,expected_source_sha256=digest,root_index=root,layouts=layouts)
    again = _save_resize(source,repeat,expected_source_sha256=digest,root_index=root,layouts=list(reversed(layouts)))
    assert report == again
    assert candidate.read_bytes() == legacy.read_bytes() == repeat.read_bytes()
    assert file_sha256(source) == digest
    assert not report['native_abi_certified'] and not report['independent_verification']

@pytest.mark.parametrize('hashless', [False,True])
def test_complex_native(tmp_path,hashless):
    source,root,layouts,pointer = make_diamond(tmp_path)
    if hashless:
        with PDB(source) as pdb:
            raw=bytearray(pdb.msf.read_stream(2))
        struct.pack_into('<HH',raw,20,0xffff,0xffff)
        struct.pack_into('<6i',raw,32,0,0,0,0,0,0)
        dest=tmp_path/'hashless.pdb'
        msf.clone_with_replacements(source,dest,{2:bytes(raw)})
        source=dest
    digest=file_sha256(source)
    output=tmp_path/'out.pdb'
    report=_save_resize(source,output,expected_source_sha256=digest,root_index=root,layouts=layouts)
    assert report['owner_count']==5 and pointer not in report['changed_type_indices']
    assert len(report['changed_type_indices'])==9
    assert compare_resize(source,output,validate(source,root,layouts))['candidate_sha256']==file_sha256(output)
    assert file_sha256(source)==digest

@pytest.mark.parametrize('failure',['missing_owner','bad_offset','source_pin','output_exists','candidate_drift','source_drift','unrelated_stream','bad_record','link'])
def test_failed_publication(tmp_path,monkeypatch,failure):
    from workbench import candidate_lifecycle
    from dev.pdb_edit_verification import pdb_edit_resize_native as native
    source,root,layouts,_=make_diamond(tmp_path)
    digest=file_sha256(source)
    output=tmp_path/'out.pdb'
    if failure=='missing_owner': layouts.pop()
    elif failure=='bad_offset': layouts[1]['members'][-1]['offset']=4
    elif failure=='source_pin': digest='0'*64
    elif failure=='output_exists': output.write_bytes(b'preserve')
    elif failure in ('candidate_drift','source_drift'):
        original=native.compare_resize
        def changed(a,b,plan):
            result=original(a,b,plan)
            if failure=='candidate_drift':
                monkeypatch.setattr(native,'file_sha256',lambda path:'0'*64 if path==b else file_sha256(path))
            else:
                monkeypatch.setattr(native,'file_sha256',lambda path:'0'*64 if path==a else file_sha256(path))
            return result
        monkeypatch.setattr(native,'compare_resize',changed)
    elif failure in ('unrelated_stream','bad_record'):
        clone=msf.clone_with_replacements
        def corrupt(a,b,replacements):
            replacements=dict(replacements)
            if failure=='unrelated_stream':
                with PDB(a) as pdb: replacements[1]=pdb.msf.read_stream(1)+b'bad'
            else:
                raw=bytearray(replacements[2]); raw[60]^=1; replacements[2]=bytes(raw)
            return clone(a,b,replacements)
        monkeypatch.setattr(msf,'clone_with_replacements',corrupt)
    elif failure=='link':
        def fail(*args): raise OSError('synthetic link failure')
        monkeypatch.setattr(candidate_lifecycle,'_link_candidate',fail)
    with pytest.raises(PdbError):
        _save_resize(source,output,expected_source_sha256=digest,root_index=root,layouts=layouts)
    if failure=='output_exists': assert output.read_bytes()==b'preserve'
    else: assert not output.exists()
    assert not list(tmp_path.glob('.wb-edit-resize-*'))
    if failure!='source_pin': assert file_sha256(source)==digest

@pytest.mark.parametrize('fault,reason',[('hash','HASH_OR_SPARSE_OFFSET_MISMATCH'),('sparse','HASH_OR_SPARSE_OFFSET_MISMATCH'),('header','TPI_HEADER_OR_RECORD_BYTES_CHANGED'),('stream','UNRELATED_STREAM_CHANGED')])
def test_independent_comparator_damage(tmp_path,fault,reason):
    source,root,layouts,_=make_diamond(tmp_path)
    plan=validate(source,root,layouts)
    output=tmp_path/'out.pdb'
    _save_resize(source,output,expected_source_sha256=file_sha256(source),root_index=root,layouts=layouts)
    with PDB(output) as pdb:
        raw=pdb.msf.read_stream(2)
        hs=struct.unpack_from('<H',raw,20)[0]
        if fault in ('hash','sparse'):
            stream=hs
            pos=0 if fault=='hash' else struct.unpack_from('<i',raw,40)[0]
        elif fault=='header': stream,pos=2,0
        else: stream,pos=3,0
        data=bytearray(pdb.msf.read_stream(stream))
        data[pos]^=1
    damaged=tmp_path/'damaged.pdb'
    msf.clone_with_replacements(output,damaged,{stream:bytes(data)})
    with pytest.raises(PdbError,match=reason):
        compare_resize(source,damaged,plan)

def test_hashless_header_extent_held(tmp_path):
    source,root,layouts,_=make_diamond(tmp_path)
    with PDB(source) as pdb:
        raw=bytearray(pdb.msf.read_stream(2))
    struct.pack_into('<HH',raw,20,0xffff,0xffff)
    struct.pack_into('<6i',raw,32,0,4,0,0,0,0)
    damaged=tmp_path/'hashless.pdb'
    msf.clone_with_replacements(source,damaged,{2:bytes(raw)})
    output=tmp_path/'out.pdb'
    with pytest.raises(PdbError,match='HASHLESS_INDEX_GEOMETRY'):
        _save_resize(damaged,output,expected_source_sha256=file_sha256(damaged),root_index=root,layouts=layouts)
    assert not output.exists()

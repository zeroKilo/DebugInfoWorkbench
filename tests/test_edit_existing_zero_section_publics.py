"""Preserve existing section-zero records as opaque metadata, not address proof."""
import struct

import pytest
from workbench import msf, procedures
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pdb_edit_combined import _save_combined
from workbench.pdb_edit_combined_compare import compare_combined
from workbench.util import file_sha256
from test_edit_existing_public_aliases import FIXTURE, address_map
from test_edit_family_budgets import model
from test_edit_producer_admission import automatic
from test_combined_publics import row
from test_combined_additions import ENUM
from test_edit_source_preflight import FIXTURE as SIMPLE


def zero_derivative(source, target, names):
    """Change only selected original section fields and sort the PSI map."""
    with PDB(source) as pdb:
        sid=pdb.dbi()['symbol_stream'];raw=bytearray(pdb.msf.read_stream(sid))
        publics=pdb.publics()
        selected={p.record_offset for p in publics if p.name in names}
        assert len(selected)==len(names)
    for off in selected:
        struct.pack_into('<H',raw,off+12,0)
    pid,index,start,offsets=address_map(source)
    coordinates={p.record_offset:(0 if p.record_offset in selected else p.segment,p.offset) for p in publics}
    offsets.sort(key=coordinates.get)
    msf.clone_with_replacements(source,target,{sid:bytes(raw),pid:index[:start]+struct.pack('<%dI'%len(offsets),*offsets)})
    return target

def external_padding(source,target):
    """Controlled unsupported external-padding variant, no offset relocation."""
    with PDB(source) as pdb:
        sid=pdb.dbi()['symbol_stream'];raw=bytearray(pdb.msf.read_stream(sid))
    a,b,kind=procedures._raw_spans(raw,1)[0]
    assert kind==0x110e
    pad=b-raw.index(0,a+14,b)-1
    assert 0<pad<4
    struct.pack_into('<H',raw,a,b-a-2-pad)
    msf.clone_with_replacements(source,target,{sid:bytes(raw)})
    return target

@pytest.mark.parametrize('fixture',[FIXTURE,FIXTURE.with_name('aliases-x86.pdb')],ids=['x64','x86'])
@pytest.mark.parametrize('zero_ties',[False,True])
@pytest.mark.parametrize('mixed',[False,True])
def test_existing_zero_section_preserved(tmp_path,fixture,zero_ties,mixed):
    with PDB(fixture) as p:
        names={x.name for x in p.publics() if ('folded_' if zero_ties else 'entry') in x.name}
    source=zero_derivative(fixture,tmp_path/'source.pdb',names)
    before=file_sha256(source);m=model(source)
    m.add_metadata(m.fragment(publics=[automatic(name='ExtraLabel',offset=17,flags=0)],additions=[ENUM] if mixed else []))
    plan=m.validate();admission=plan['publics']['admission']
    assert admission['geometry']=='CONTENT_DETECTED_PACKED_PSI_EXISTING_ZERO_SECTION_V1'
    assert admission['existing_zero_section_publics']==len(names)
    assert admission['zero_section_mapping_certified'] is False
    assert admission['existing_segments']==[1]
    assert admission['existing_address_alias_adjacencies']==1
    out=tmp_path/'out.pdb';proof=_save_combined(m,out)
    with PDB(source) as old,PDB(out) as new:
        sid=old.dbi()['symbol_stream'];n=len(old.msf.read_stream(sid))
        assert new.msf.read_stream(sid).startswith(old.msf.read_stream(sid))
        assert new.inspect_producer_public_index()['zero_section_publics']==len(names)
        assert [x for x in new.publics() if x.segment==0]==[x for x in old.publics() if x.segment==0]
        assert [x for x in address_map(out)[3] if x<n]==address_map(source)[3]
    assert compare_combined(source,out,plan)['candidate_sha256']==proof['candidate_sha256']
    assert _save_combined(m,tmp_path/'repeat.pdb')==proof
    assert out.read_bytes()==(tmp_path/'repeat.pdb').read_bytes() and file_sha256(source)==before
    # Move the appended public to section zero and rebuild its address map.
    # Even a readable index cannot authorize this new zero-section coordinate.
    bad=zero_derivative(out,tmp_path/'bad.pdb',{'ExtraLabel'})
    with pytest.raises(PdbError,match='APPENDED_ZERO_SECTION_PUBLIC'):compare_combined(source,bad,plan)

@pytest.mark.parametrize('kind',['legacy','new_zero','name_collision','all_zero','unseen_segment'])
def test_zero_section_does_not_authorize_new_coordinates(tmp_path,kind):
    with PDB(FIXTURE) as p:
        names={x.name for x in p.publics() if kind=='all_zero' or 'entry' in x.name}
    source=zero_derivative(FIXTURE,tmp_path/'source.pdb',names)
    m=model(source)
    declaration,reason={
        'legacy':(row(offset=17),'UNSUPPORTED_SYNTHETIC_INDEX_GEOMETRY'),
        'new_zero':(automatic(segment=0),'PUBLICS_SEGMENT'),
        'name_collision':(automatic(name='entry',offset=17),'IDENTITY_PREFLIGHT'),
        'all_zero':(automatic(offset=17),'SEGMENT_NOT_PRESENT'),
        'unseen_segment':(automatic(segment=2),'SEGMENT_NOT_PRESENT'),
    }[kind]
    before=file_sha256(source)
    with pytest.raises(PdbError,match=reason):
        m.add_metadata(m.fragment(publics=[declaration]));_save_combined(m,tmp_path/'out.pdb')
    assert list(tmp_path.iterdir())==[source] and file_sha256(source)==before

def test_external_record_padding_remains_held(tmp_path):
    source=external_padding(FIXTURE,tmp_path/'aligned.pdb')
    with PDB(source) as p:
        assert p.inspect_producer_public_index()['symbol_framing']=='aligned4'
    m=model(source);m.add_metadata(m.fragment(publics=[automatic(offset=17)]))
    with pytest.raises(PdbError,match='UNSUPPORTED_SYNTHETIC_INDEX_GEOMETRY'):
        _save_combined(m,tmp_path/'out.pdb')
    assert list(tmp_path.iterdir())==[source]

def test_zero_without_aliases(tmp_path):
    with PDB(SIMPLE) as p:
        pubs=p.publics()
        assert len(pubs)>1
        name=pubs[0].name
    source=zero_derivative(SIMPLE,tmp_path/'source.pdb',{name})
    m=model(source);m.add_metadata(m.fragment(publics=[automatic(offset=0x456)]))
    plan=m.validate()['publics']['admission']
    assert plan['existing_zero_section_publics']==1
    assert 'existing_address_alias_adjacencies' not in plan
    _save_combined(m,tmp_path/'out.pdb')

def role_alias(source,target,role,stream_role):
    """Make a DBI role point at a stream slated for replacement."""
    with PDB(source) as pdb:
        data=bytearray(pdb.msf.read_stream(3));sid=pdb.dbi()[stream_role]
    if role=='module':
        struct.pack_into('<HIII',data,64+34,sid,0,0,0)
    else:
        mod,contrib,section_map,files,servers,_,debug,ec=struct.unpack_from('<8I',data,24)
        offset=64+mod+contrib+section_map+files+servers+ec
        assert debug>=12 and offset+debug==len(data)
        struct.pack_into('<H',data,offset+10,sid)
    msf.clone_with_replacements(source,target,{3:bytes(data)})
    return target

@pytest.mark.parametrize('role',['module','debug'])
@pytest.mark.parametrize('stream_role',['symbol_stream','public_stream'])
def test_shared_stream_role_rejection(tmp_path,role,stream_role):
    bad=role_alias(FIXTURE,tmp_path/'bad.pdb',role,stream_role)
    m=model(bad);m.add_metadata(m.fragment(publics=[automatic(offset=17)]))
    with pytest.raises(PdbError,match=role.upper()+'_STREAM_ALIAS'):
        _save_combined(m,tmp_path/'out.pdb')
    assert list(tmp_path.iterdir())==[bad]

@pytest.mark.parametrize('role',['module','debug'])
def test_independent_comparison_rejects_shared_stream_role(tmp_path,role):
    from workbench.public_append_differential import compare
    from test_combined_publics import native_rows
    m=model(FIXTURE);rows=[automatic(offset=17)];m.add_metadata(m.fragment(publics=rows));out=tmp_path/'out.pdb';_save_combined(m,out)
    bad_source=role_alias(FIXTURE,tmp_path/'bad_source.pdb',role,'symbol_stream')
    bad_candidate=role_alias(out,tmp_path/'bad_candidate.pdb',role,'symbol_stream')
    with pytest.raises(PdbError,match=role.upper()+'_STREAM_ALIAS'):
        compare(bad_source,bad_candidate,symbols=native_rows(rows),expected_source_sha256=file_sha256(bad_source))

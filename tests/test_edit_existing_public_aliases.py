"""Preserve existing folded-code public address aliases; never add new aliases."""
from pathlib import Path
import struct

import pytest
from workbench import msf
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pdb_edit_combined import _save_combined
from workbench.pdb_edit_combined_compare import compare_combined
from workbench.util import file_sha256
from test_edit_family_budgets import model
from test_edit_producer_admission import automatic
from test_combined_publics import row
from test_combined_additions import ENUM

FIXTURE=Path(__file__).parent/'fixtures/psi_icf_aliases/aliases.pdb'


def address_map(path):
    with PDB(path) as pdb:
        report=pdb.inspect_producer_public_index()
        raw=pdb.msf.read_stream(report['psi_stream'])
        start=report['address_map_byte_offset']
        return report['psi_stream'],raw,start,[off for (off,) in struct.iter_unpack('<I',raw[start:])]

def reverse_ties(source, target):
    pid,raw,start,offsets=address_map(source)
    with PDB(source) as pdb:
        by_offset={p.record_offset:(p.segment,p.offset) for p in pdb.publics()}
    i=next(i for i in range(len(offsets)-1) if by_offset[offsets[i]]==by_offset[offsets[i+1]])
    offsets[i],offsets[i+1]=offsets[i+1],offsets[i]
    msf.clone_with_replacements(source,target,{pid:raw[:start]+struct.pack('<%dI'%len(offsets),*offsets)})
    return target

@pytest.mark.parametrize('source_fixture',[FIXTURE,FIXTURE.with_name('aliases-x86.pdb')],ids=['x64','x86'])
@pytest.mark.parametrize('reverse',[False,True])
@pytest.mark.parametrize('mixed',[False,True])
def test_existing_aliases_preserved(tmp_path,reverse,mixed,source_fixture):
    source=reverse_ties(source_fixture,tmp_path/'reversed.pdb') if reverse else source_fixture
    before=file_sha256(source)
    m=model(source)
    m.add_metadata(m.fragment(publics=[automatic(name='ExtraLabel',offset=17,flags=0)],additions=[ENUM] if mixed else []))
    plan=m.validate()
    admission=plan['publics']['admission']
    assert admission['geometry']=='CONTENT_DETECTED_PACKED_PSI_EXISTING_ALIASES_V1'
    assert admission['existing_address_alias_adjacencies']==1
    assert admission['preserve_existing_address_map_order'] is True
    out=tmp_path/'out.pdb';proof=_save_combined(m,out)
    with PDB(source) as old,PDB(out) as new:
        sid=old.dbi()['symbol_stream'];n=len(old.msf.read_stream(sid))
        assert new.msf.read_stream(sid).startswith(old.msf.read_stream(sid))
        assert new.inspect_producer_public_index()['same_section_address_adjacent_entries']==1
        assert [x for x in address_map(out)[3] if x<n]==address_map(source)[3]
    assert _save_combined(m,tmp_path/'repeat.pdb')==proof
    assert out.read_bytes()==(tmp_path/'repeat.pdb').read_bytes()
    assert file_sha256(source)==before
    swapped=reverse_ties(out,tmp_path/'swapped.pdb')
    with pytest.raises(PdbError,match='ORIGINAL_PSI_ADDRESS_ORDER_CHANGED'):
        compare_combined(source,swapped,plan)

@pytest.mark.parametrize('declaration,reason',[(row(offset=17),'UNSUPPORTED_SYNTHETIC_INDEX_GEOMETRY'),
    (automatic(offset=0),'IDENTITY_PREFLIGHT'),(automatic(name='folded_a',offset=17),'IDENTITY_PREFLIGHT'),
    (automatic(name='FOLDED_B',offset=17),'IDENTITY_PREFLIGHT'),(automatic(segment=2),'SEGMENT_NOT_PRESENT')])
def test_alias_source_rejections(tmp_path,declaration,reason):
    m=model(FIXTURE);m.add_metadata(m.fragment(publics=[declaration]))
    with pytest.raises(PdbError,match=reason):_save_combined(m,tmp_path/'out.pdb')
    assert not list(tmp_path.iterdir())

def test_alias_source_bad_coverage(tmp_path):
    pid,raw,start,offsets=address_map(FIXTURE)
    offsets[1]=offsets[0]
    bad=tmp_path/'bad.pdb'
    msf.clone_with_replacements(FIXTURE,bad,{pid:raw[:start]+struct.pack('<%dI'%len(offsets),*offsets)})
    m=model(bad);m.add_metadata(m.fragment(publics=[automatic(offset=17)]))
    with pytest.raises(PdbError):_save_combined(m,tmp_path/'out.pdb')
    assert list(tmp_path.iterdir())==[bad]

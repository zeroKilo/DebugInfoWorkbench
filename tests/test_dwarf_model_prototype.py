"""E02A staging regression; this does not assert native DWARF validity."""
import copy
import hashlib
import json
from pathlib import Path
import random

import pytest

from workbench._dwarf_model.contract import KEYS, DwarfModelError, identity
from workbench._dwarf_model.model import MetadataModel
from workbench.metadata_primitives import canonical_utf8
from dwarf_canonical_fixtures import catalog as frozen

SOURCE = Path(__file__).parent / 'fixtures' / 'elf_arm32' / 'fixture.stripped.so'

def make(**kwargs):
    return MetadataModel(SOURCE, language='c++', **kwargs)

def digest(doc):
    return hashlib.sha256(canonical_utf8({k: v for k, v in doc.items() if k != 'manifest'})).hexdigest()

def check_snapshot(model):
    snap = model.snapshot()
    assert snap['manifest']['payload_sha256'] == digest(snap) == model.revision()
    assert len(canonical_utf8(snap)) == model._store.batch().projected_size(model._base_bytes, model._check_family_count)
    return snap

def test_source_policy_pinned():
    m = make()
    legacy = frozen('collision')
    assert m.source == legacy['source']
    assert m.policy == {'language': 'c++', 'capacity': 'standard'}
    source = m.source
    source['sha256'] = 'bad'
    p = m.policy
    p['language']='c11'
    assert m.source == legacy['source'] and m.policy['language'] == 'c++'
    check_snapshot(m)

@pytest.mark.parametrize('kwargs', [{'capacity': 'automatic'}, {'capacity': None}])
def test_invalid_policy(kwargs):
    with pytest.raises(DwarfModelError):
        make(**kwargs)

def test_fresh_fixture_staging():
    m = make()
    doc = frozen('collision')
    rows = {k: doc[k] for k in ('units','types','functions','publics')}
    f = m.fragment(**rows)
    assert f['manifest']['payload_sha256'] == digest(f)
    assert m.add_metadata(f) == sum(map(len, rows.values()))
    assert m.add_metadata(f) == 0
    s = check_snapshot(m)
    for k, v in rows.items():
        assert s[k] == sorted(v, key=lambda x:x['id'])
    n = make()
    assert n.add_metadata(s) == sum(map(len,rows.values()))
    assert n.snapshot() == s

def test_all_domains_and_collision():
    m = make()
    rows = {k:[{v:'function:fn_probe'}] for k,v in KEYS.items() if k != 'options'}
    rows['functions'] = [{'id':'fn_probe'}, {'id':'function:fn_probe'}]
    rows['options'] = [{'id':'gnu_build_id','value':None}]
    assert m.add_metadata(m.fragment(**rows)) == len(KEYS)+1
    assert identity('types','function:fn_probe') != identity('functions','fn_probe')
    assert identity('types','function:fn_probe') != identity('functions','function:fn_probe')
    assert len(set(identity(k,'same') for k in KEYS)) == len(KEYS)
    check_snapshot(m)

@pytest.mark.parametrize('family',list(KEYS))
def test_family_key_and_conflict(family):
    m = make()
    key=KEYS[family]
    ident='cu_metadata' if family=='options' else 'same'
    a={key:ident,'value':1}
    b={key:ident,'value':2}
    assert m.add_metadata(m.fragment(**{family:[a]}))==1
    old=check_snapshot(m)
    with pytest.raises(DwarfModelError,match='ROW_CONFLICT'):
        m.add_metadata(m.fragment(**{family:[b]}))
    assert m.snapshot()==old
    assert m.row_digest(family,ident)==hashlib.sha256(canonical_utf8(a)).hexdigest()

def test_replay_order_independence():
    rows=[{'id':f'row:{i}','evidence':['α',str(i)]} for i in range(1000)]
    m=make();m.add_metadata(m.fragment(types=rows))
    n=make(); shuffled=copy.deepcopy(rows);random.Random(13).shuffle(shuffled)
    for i in range(0,len(shuffled),17):
        n.add_metadata(n.fragment(types=shuffled[i:i+17]))
    assert check_snapshot(m)==check_snapshot(n)

def test_atomic_conflict_and_detachment():
    m=make();m.add_metadata(m.fragment(types=[{'id':'t','name':'first'}]))
    old=check_snapshot(m)
    f=m.fragment(functions=[{'id':'f'}],types=[{'id':'new'},{'id':'t','name':'second'}])
    with pytest.raises(DwarfModelError,match='ROW_CONFLICT'):
        m.add_metadata(f)
    assert m.snapshot()==old
    rows=[{'id':'a','fields':[{'type':'t'}]}]
    f=m.fragment(types=rows);rows[0]['fields'][0]['type']='bad'
    m.add_metadata(f);f['types'][0]['fields'][0]['type']='bad2'
    snapshot=m.snapshot();snapshot['types'][0]['fields'][0]['type']='bad3'
    assert m.snapshot()['types'][0]['fields'][0]['type']=='t'

def test_single_unit_rollback():
    m=make()
    with pytest.raises(DwarfModelError,match='SINGLE_UNIT_ONLY'):
        m.fragment(units=[{'id':'a'},{'id':'b'}])
    m.add_metadata(m.fragment(units=[{'id':'a'}]))
    old=m.snapshot()
    with pytest.raises(DwarfModelError,match='SINGLE_UNIT_ONLY'):
        m.add_metadata(m.fragment(units=[{'id':'b'}],types=[{'id':'t'}]))
    assert m.snapshot()==old

def test_manifest_source_policy_tampering():
    m=make();old=m.snapshot()
    f=m.fragment(types=[{'id':'t'}])
    f['types'][0]['id']='b'
    with pytest.raises(DwarfModelError,match='MANIFEST_DRIFT'):
        m.add_metadata(f)
    for key,value,code in [('source',{},'SOURCE_PIN'),('policy',{},'POLICY_PIN'),('schema','bad','SCHEMA')]:
        f=m.fragment(types=[{'id':'t'}]);f[key]=value
        with pytest.raises(DwarfModelError,match=code):m.add_metadata(f)
    assert m.snapshot()==old

def test_source_drift(tmp_path):
    p=tmp_path/'source.so';p.write_bytes(SOURCE.read_bytes())
    m=MetadataModel(p,language='c11');f=m.fragment(types=[{'id':'a'}]);rev=m.revision()
    p.write_bytes(p.read_bytes()+b'x')
    for call in (m.snapshot,m.revision,lambda:m.add_metadata(f),lambda:m.fragment(types=[{'id':'b'}])):
        with pytest.raises(DwarfModelError,match='SOURCE_DRIFT'):call()
    p.write_bytes(SOURCE.read_bytes())
    assert m.revision()==rev
    assert m.add_metadata(f)==1

def test_file_and_duplicate_json(tmp_path):
    m=make();f=m.fragment(types=[{'id':'t'}]);p=tmp_path/'f.json'
    p.write_bytes(canonical_utf8(f));assert m.add_metadata(p)==1
    p.write_text('{"schema":"a","schema":"b"}')
    with pytest.raises(DwarfModelError,match='DUPLICATE_JSON_KEY'):m.add_metadata(p)
    p.write_text('{"value":NaN}')
    with pytest.raises(DwarfModelError,match='JSON_VALUE'):m.add_metadata(p)
    p.write_bytes(b'\xff')
    with pytest.raises(DwarfModelError,match='INVALID_JSON'):m.add_metadata(p)

@pytest.mark.parametrize('row',[{}, {'id':None},{'id':True},{'id':'bad id'},{'id':'a\0'},
                               {'id':'t','x':1.5},{'id':'t','x':float('nan')},
                               {'id':'t','x':2**129},{'id':'t','x':{1:'b'}},{'id':'t','x':'\ud800'}])
def test_invalid_row(row):
    m=make()
    with pytest.raises(DwarfModelError):m.fragment(types=[row])
    assert m.snapshot()==make().snapshot()

def test_duplicate_and_unknown():
    m=make()
    for fn in (lambda:m.fragment(types=[{'id':'t'},{'id':'t'}]),lambda:m.fragment(unknown=[]),
               lambda:m.fragment(options=[{'id':'bad','value':None}]),lambda:m.row_digest('types','missing')):
        with pytest.raises(DwarfModelError):fn()
    x=[]
    for _ in range(70):x=[x]
    with pytest.raises(DwarfModelError,match='JSON_DEPTH'):m.fragment(types=[{'id':'t','x':x}])

def test_exact_budget_and_atomic_row_limit():
    m=make();f=m.fragment(types=[{'id':'t','value':'x'*100}]);size=len(canonical_utf8(f));m._limit=size
    assert m.add_metadata(f)==1;old=m.snapshot()
    with pytest.raises(DwarfModelError,match='MODEL_BUDGET'):m.add_metadata(m.fragment(types=[{'id':'z'}]))
    assert m.snapshot()==old
    n=make();n._limits['types']=1;n.add_metadata(n.fragment(types=[{'id':'a'}]))
    old=n.snapshot()
    with pytest.raises(DwarfModelError,match='ROW_BUDGET'):n.add_metadata(n.fragment(types=[{'id':'b'}],functions=[{'id':'f'}]))
    assert n.snapshot()==old

def test_large_capacity_opt_in():
    assert make()._limits['recovered_symbols']==32768
    m=make(capacity='large');assert m._limits['recovered_symbols']==262144
    assert m._limit==256*1024*1024

def test_no_native_admission_or_emission(monkeypatch):
    from workbench.dwarf_encoding import _Dwarf
    def forbidden(*args, **kwargs):
        pytest.fail('non-emitting stage invoked native encoder')
    monkeypatch.setattr(_Dwarf, '__init__', forbidden)
    m=make();m.add_metadata(m.fragment(types=[{'id':'t','kind':'pointer','target':'unresolved'}]))
    assert check_snapshot(m)['types'][0]['target']=='unresolved'

def test_empty_fragment_and_explicit_empty_family():
    m=make();old=check_snapshot(m)
    assert m.add_metadata(m.fragment())==0
    assert m.add_metadata(m.fragment(types=[]))==0
    assert m.snapshot()==old

def test_bounded_file_read(tmp_path):
    m=make();p=tmp_path/'oversize.json';p.write_bytes(b' ' * 2000)
    m._limit=1000
    with pytest.raises(DwarfModelError,match='BYTE_BUDGET'):m.add_metadata(p)

def test_retired_policy_rejected_atomically():
    m = make()
    before = m.snapshot()
    fragment = m.fragment(types=[{'id':'new'}])
    fragment['policy']['capabilities'] = []
    fragment['manifest']['payload_sha256'] = digest(fragment)
    with pytest.raises(DwarfModelError,match='POLICY_PIN'):
        m.add_metadata(fragment)
    assert m.snapshot() == before
    with pytest.raises(TypeError):
        make(capabilities=[])

"""Outer reconstructed-DWARF contracts using the bundled synthetic witness.

Feature-specific historical compiler witnesses are separately replayed during
qualification; an empty extension collection is not a feature stress test.
"""
import copy
import hashlib
import json
from pathlib import Path

import pytest
from workbench import elf_reconstructed_dwarf as rd
from workbench.elf import inspect
from workbench.elf_dwarf_reader import read

FIX = Path(__file__).parent / 'fixtures/elf_arm32_recovered'
SOURCE = FIX / 'witness.stripped.so'
SCHEMAS = tuple(rd._RECONSTRUCTED_SCHEMAS)
E = ['Synthetic documentation layout assertion, not an original program ABI claim.']


def document(version):
    d = rd.load_document(FIX/'reconstructed_typed.json')
    schema = SCHEMAS[version-1]
    desc = rd._RECONSTRUCTED_SCHEMAS[schema]
    d.update(schema=schema, profile=desc.profile)
    defaults = dict(aliases=[], extent_supplements=[], gnu_build_id=None,
                    scopes={'namespaces': [], 'types': []}, function_contracts=[],
                    objects=[], vtables=[], full_vtables=[], entry_identities=[],
                    cu_metadata=None, typed_entry_only=[])
    for key in desc.fields - d.keys():
        d[key] = defaults[key]
    if version == 6:
        d['language'] = 'c++'
    if version >= 7:
        d['function_contracts'] = [dict(id=f['id'], namespace=None, prototype='fixed', evidence=f['evidence'])
                                   for f in d['dwarf']['functions']]
    if version >= 16:
        for f in d['dwarf']['functions']:
            if f['symbol']['id'].startswith('recovered:'):
                next(s for s in d['symbols']['recovered'] if s['id']==f['symbol']['id'])['size'] = None
                d['typed_entry_only'].append(dict(function_id=f['id'], symbol_id=f['symbol']['id'], evidence=f['evidence']))
    return d

def saved(d, tmp_path, name='candidate'):
    before = SOURCE.read_bytes()
    snapshot = copy.deepcopy(d)
    r = rd.preflight(d, SOURCE)
    assert r['status'] == 'READY_FOR_RECONSTRUCTED_EMISSION', r['issues']
    blob, report = rd.build(d, SOURCE)
    assert (blob, report) == rd.build(d, SOURCE)
    assert report['companion_sha256'] == hashlib.sha256(blob).hexdigest()
    assert report['schema'] == d['schema']
    assert report['status'] == 'EXPERIMENTAL_RECONSTRUCTED_DWARF_WRITTEN'
    assert not report['auto_attachment_available']
    p = tmp_path/(name+'.debug')
    p.write_bytes(blob)
    (tmp_path/(name+'.json')).write_text(json.dumps(d, indent=2)+'\n')
    assert SOURCE.read_bytes() == before and d == snapshot
    return p, report

def rejected(d, expected):
    r = rd.preflight(d, SOURCE)
    assert r['status'] == 'REJECTED' and not r['symbols'] and not r['typed_functions']
    assert expected in r['issues'][0], r
    with pytest.raises(rd.DwarfMetadataError, match=expected):
        rd.build(d, SOURCE)

@pytest.mark.parametrize('version', [1,2,*range(4,19)])
def test_profile(version, tmp_path):
    d = document(version)
    p, r = saved(d, tmp_path)
    assert r['counts']['typed_definitions'] == 3
    assert r['physical_symbols_written'] == 5
    if version >= 16:
        assert r['counts']['typed_entry_only_definitions'] == 2
        assert sum(any(a['name']=='entry_pc' for a in n['attributes']) for n in read(p)['dies'] if n['tag']=='subprogram') == 2
    bad = copy.deepcopy(d)
    bad['profile'] = 'not_a_profile'
    rejected(bad, 'PROFILE_OR_SCHEMA_UNSUPPORTED')
    bad = copy.deepcopy(d)
    bad['unexpected'] = True
    rejected(bad, 'ENVELOPE_FIELDS_INVALID')

def test_v3_requires_real_note():
    d = document(3)
    d['gnu_build_id'] = '00'*20
    rejected(d, 'BUILD_ID_SECTION_NOT_UNIQUE')

def test_alias_feature(tmp_path):
    d = document(2)
    s = d['symbols']['recovered'][0]
    d['aliases'] = [dict(id='alias:doc_alias', target_id=s['id'], name='doc_alias', raw_value=s['raw_value'], size=s['size'], binding=0, visibility=0, evidence=E)]
    _, r = saved(d, tmp_path)
    assert r['counts']['aliases'] == 1 and r['physical_symbols_written'] == 6
    bad = copy.deepcopy(d)
    bad['aliases'][0]['size'] -= 4
    rejected(bad, 'ALIAS_NOT_EXACTLY_COEXTENSIVE')

def test_entry_identity(tmp_path):
    d = document(15)
    d['dwarf'] = None
    d['function_contracts'] = []
    inv = inspect(SOURCE)
    for s in d['symbols']['recovered']:
        if s['kind'] == 'function':
            s['size'] = None
            d['entry_identities'].append(dict(symbol_id=s['id'], name=s['name'], entry_address=s['address'], isa=s['isa'], section_index=s['section_index'], section_vma=inv.sections[s['section_index']]['address'], source_sha256=inv.sha256, semantic_policy='identity_only_noncertifying', address_attribute='entry_pc'))
    p, r = saved(d, tmp_path)
    assert r['counts']['recovered_entry_DIEs'] == 2 and r['counts']['typed_definitions'] == 0
    assert sum(any(a['name']=='entry_pc' for a in n['attributes']) for n in read(p)['dies'] if n['tag']=='subprogram') == 2
    bad = copy.deepcopy(d)
    bad['entry_identities'][0]['entry_address'] += 4
    rejected(bad, 'ENTRY_SOURCE_IDENTITY_MISMATCH')

def test_typed_entry_required():
    d = document(16)
    d['typed_entry_only'] = []
    rejected(d, 'TYPED_ENTRY_CONTRACTS_INVALID')

def test_anonymous_aggregate(tmp_path):
    d = document(17)
    d['language'] = 'c++'
    d['dwarf']['types'] += [
        dict(id='inner', kind='struct', state='RETAIN_COMPLETE', anonymous=True, anonymous_evidence=E, size=4, layout_evidence='SOURCE_VERIFIED', evidence=E, fields=[dict(name='value', type='int', offset=0, evidence=E, access='public')]),
        dict(id='owner', kind='struct', state='RETAIN_COMPLETE', name='DocOwner', size=4, layout_evidence='SOURCE_VERIFIED', evidence=E, fields=[dict(type='inner', offset=0, evidence=E, access='public', anonymous_member=True)]),
    ]
    d['scopes']['types'] = [dict(id='owner', parent=None, access=None, evidence=E), dict(id='inner', parent={'kind':'type','id':'owner'}, access='public', evidence=E)]
    _, r = saved(d, tmp_path)
    assert r['counts']['anonymous_aggregates'] == 1
    bad = copy.deepcopy(d)
    bad['dwarf']['types'][-2]['anonymous_evidence'] = []
    rejected(bad, 'ANONYMOUS_TYPE_EVIDENCE_REQUIRED')

def test_structured_template(tmp_path):
    d = document(18)
    d['language'] = 'c++'
    d['dwarf']['types'].append(dict(id='box', kind='struct', state='RETAIN_COMPLETE', name='DocBox', size=4, layout_evidence='SOURCE_VERIFIED', evidence=E, fields=[dict(name='value', type='int', offset=0, access='public', evidence=E)], template=dict(arguments=[dict(kind='type', name='T', type='int', evidence=E),dict(kind='value',name='N',type='int',value=1,evidence=E)], evidence=E)))
    d['scopes']['types'] = [dict(id='box', parent=None, access=None, evidence=E)]
    _, r = saved(d, tmp_path)
    assert r['counts']['structured_template_specializations'] == 1
    bad = copy.deepcopy(d)
    bad['dwarf']['types'][-1]['template']['arguments'][1]['value'] = 1<<32
    rejected(bad, 'TEMPLATE_VALUE_OUT_OF_RANGE')

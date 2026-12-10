"""Representative fresh DWARF and recovered symbol schema contracts."""
import copy
import hashlib
import json
from pathlib import Path

import pytest
from workbench import elf_dwarf_metadata as dm, elf_dwarf_writer as dw
from workbench import elf_recovered_symbols as rs, elf_capacity as cap

FIX = Path(__file__).parent / 'fixtures'
FRESH = FIX / 'elf_arm32/fixture.stripped.so'
REC = FIX / 'elf_arm32_recovered/witness.stripped.so'
E = ['Hypothetical documentation declaration; not an original source ABI assertion.']


def fresh(version):
    doc = dm.load_document(FIX/'elf_arm32/elf_dwarf_metadata.json')
    schema, descriptor = list(dm._FRESH_SCHEMAS.items())[version-1]
    doc.update(schema=schema, profile=descriptor.profile)
    if version >= 2:
        for row in doc['types']:
            for field in row.get('fields', []):
                field['access'] = 'public'
    if version >= 6:
        for row in doc['types']:
            if row['kind'] == 'enum' and row['state'] == 'RETAIN_COMPLETE':
                row['enum_class'] = True
    if version >= 7:
        for row in doc['types']:
            if row['state'] == 'EMIT_TRUE_EMPTY_FORWARD':
                row['forward_kind_evidence'] = ['fixture.cpp: Derived is declared with struct keyword; this example explicitly uses the struct DIE kind']
                row['kind'] = 'struct'
    return doc

def node(id_, kind, **kw):
    return dict(id=id_, kind=kind, state='RETAIN_COMPLETE', evidence=E, **kw)

def feature(version):
    doc = fresh(version)
    if version == 2:
        doc['types'] += [node('doc_base', 'struct', name='DocBase', size=4,
                             layout_evidence='SOURCE_VERIFIED', fields=[dict(name='x', type='t_u32', offset=0, access='protected', evidence=E)]),
                         node('doc_derived', 'struct', name='DocDerived', size=8, layout_evidence='SOURCE_VERIFIED',
                              fields=[dict(name='y', type='t_u32', offset=4, access='public', evidence=E)],
                              bases=[dict(type='doc_base', offset=0, access='public', virtual=False, evidence=E)])]
    elif version == 3:
        doc['types'].append(node('doc_bits', 'struct', name='DocBits', size=4, layout_evidence='SOURCE_VERIFIED',
                                 fields=[dict(name='flags', type='t_u32', offset=0, access='public', evidence=E, bit_size=3, data_bit_offset=0)]))
    elif version in (4, 5):
        owner = node('doc_owner', 'class', name='DocOwner', size=4, layout_evidence='SOURCE_VERIFIED', fields=[])
        if version == 5:
            owner['vfptr'] = dict(offset=0, size=4, evidence=E)
        doc['types'] += [owner, node('doc_const', 'const', size=4, target='doc_owner'), node('doc_this', 'pointer', size=4, target='doc_const')]
        method = dict(kind='instance', const=True, access='public', this_type='doc_this', evidence=E)
        if version == 5:
            method.update(virtuality='virtual', vtable_slot=0, slot_evidence=E)
        doc['functions'].append(dict(id='doc_method', state='RETAIN_COMPLETE', name='value', unit='u_compiler_fixture', owner='doc_owner', declaration_only=True, return_type='t_int', parameters=[], method=method, evidence=E))
    elif version == 6:
        doc['types'].append(node('doc_char', 'base', name='signed char', size=1, encoding='signed_char'))
    return doc

@pytest.mark.parametrize('version', range(1,8))
def test_fresh_profile(version, tmp_path):
    doc = fresh(version)
    before = FRESH.read_bytes()
    r = dm.preflight(doc, FRESH)
    assert r['status'] == 'READY_WITH_HELDS', r['issues']
    blob, report = dw.build(doc, FRESH)
    assert (blob, report) == dw.build(doc, FRESH)
    assert report['held_types_not_emitted'] == ['t_held_virtual']
    assert report['forward_types_emitted'] == ['t_derived']
    assert report['companion_sha256'] == hashlib.sha256(blob).hexdigest()
    (tmp_path/'profile.debug').write_bytes(blob)
    (tmp_path/'metadata.json').write_text(json.dumps(doc, indent=2)+'\n')
    assert FRESH.read_bytes() == before
    doc['profile'] = 'invalid-profile'
    assert dm.preflight(doc, FRESH)['status'] == 'REJECTED'

@pytest.mark.parametrize('version', range(2,8))
def test_feature_boundary(version, tmp_path):
    doc = feature(version)
    r = dm.preflight(doc, FRESH)
    assert not r['issues'], r['issues']
    blob, report = dw.build(doc, FRESH)
    (tmp_path/'feature.debug').write_bytes(blob)
    (tmp_path/'metadata.json').write_text(json.dumps(doc, indent=2)+'\n')
    bad = copy.deepcopy(doc)
    if version == 7:
        next(t for t in bad['types'] if t['id']=='t_derived').pop('forward_kind_evidence')
    else:
        schema, descriptor = list(dm._FRESH_SCHEMAS.items())[version-2]
        bad.update(schema=schema, profile=descriptor.profile)
    assert dm.preflight(bad, FRESH)['status'] == 'REJECTED'

@pytest.mark.parametrize('large', [False, True])
def test_recovered_profiles(large, tmp_path):
    d = rs.load_document(FIX/'elf_arm32_recovered/recovered.json')
    if large:
        d.update(schema=cap.RECOVERED_SCHEMA, profile=cap.RECOVERED_PROFILE)
    before = REC.read_bytes()
    r = rs.preflight(d, REC)
    assert r['status'] == 'READY_FOR_R02_SYMBOL_EMISSION', r['issues']
    assert r['counts']['recovered_admitted'] == 4
    assert r == rs.preflight(d, REC)
    assert REC.read_bytes() == before
    (tmp_path/'metadata.json').write_text(json.dumps(d, indent=2)+'\n')
    (tmp_path/'report.json').write_text(json.dumps(r, indent=2)+'\n')
    bad = copy.deepcopy(d)
    thumb = next(x for x in bad['recovered'] if x['isa']=='thumb')
    thumb['raw_value'] -= 1
    rejected = rs.preflight(bad, REC)
    assert rejected['status'] == 'REJECTED' and rejected['recovered'] == []
    assert any(i['code']=='ISA_ADDRESS_OR_EXTENT_MISMATCH' for i in rejected['issues'])
    bad = copy.deepcopy(d)
    bad['profile'] = 'invalid-profile'
    assert rs.preflight(bad, REC)['status'] == 'REJECTED'

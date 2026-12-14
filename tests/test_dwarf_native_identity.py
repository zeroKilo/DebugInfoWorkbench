"""E05A native identity allocation and physical reference regression."""
from dataclasses import FrozenInstanceError
from pathlib import Path
import json

import pytest
from workbench._dwarf_model.contract import DwarfModelError, reference
from workbench._dwarf_model.native_identity import (
    DOMAINS, NativeNode, _ordered_nodes, die_key, prepare_emission, require_key)
from workbench.dwarf_encoding import _Dwarf
from workbench._dwarf_model.native_generation import generate_companion
from workbench.errors import DwarfMetadataError
from workbench.elf_dwarf_reader import decode_sections, read
from dwarf_canonical_fixtures import catalog as frozen, FRESH, SOURCE as RECON_SOURCE
from test_dwarf_semantic_admission import model, namespace, placement, fn, contract
from test_dwarf_type_admission import scalar, struct, ref
from test_dwarf_source_admission import make
from workbench._dwarf_model.refinement import HOLD

FIXTURE = Path(__file__).parent / 'fixtures/elf_arm32_virtuals'

@pytest.mark.parametrize('bad',[None,'type:x',('type',),('type','x','y'),['type','x'],('unknown','x'),('type',''),('type',1)])
def test_invalid_identity(bad):
    with pytest.raises(DwarfModelError,match='NATIVE_DIE_IDENTITY'):
        require_key(bad)

def test_all_domains_distinct():
    assert len({die_key(d,'same:identifier') for d in DOMAINS}) == len(DOMAINS)

def test_shared_encoder_collision_and_physical_forward_ref():
    d = _Dwarf()
    t, f = die_key('type','function:fn_probe'), die_key('function','fn_probe')
    d.die('cu',[('language','data2',4)],children=True)
    fo = d.die('function',[('name','strp','probe'),('type','ref4',t)],ident=f)
    to = d.die('base',[('name','strp','int'),('byte_size','data4',4),('encoding','data1',5)],ident=t)
    d.end()
    a,i,s = d.finish()
    graph = decode_sections(i,a,s)
    by_offset = {r['offset']:r for r in graph['dies']}
    assert fo != to
    assert next(a['value'] for a in by_offset[fo]['attributes'] if a['kind']=='reference') == to
    assert by_offset[to]['tag_code'] == 0x24

def test_original_collision_end_to_end(tmp_path):
    model = make(frozen('collision'), source=FRESH)
    data = generate_companion(model).data
    assert data == generate_companion(model).data
    path = tmp_path/'collision.debug'
    path.write_bytes(data)
    graph = read(path)
    by_offset = {r['offset']:r for r in graph['dies']}
    f = next(r for r in graph['dies'] if r['tag_code']==0x2e and any(a['value']=='wbcr_probe' for a in r['attributes']))
    t = by_offset[next(a['value'] for a in f['attributes'] if a['code']==0x49)]
    assert t['tag_code']==0x24 and any(a['value']=='DocCollisionType' for a in t['attributes'])

@pytest.mark.parametrize('domain,prefix',[('method_decl','method_decl'),('method_def','method_def'),('this','this'),('entry_recovered','identity_only')])
def test_generated_ids_distinct(domain,prefix):
    d = _Dwarf()
    d.die('cu',[],children=True)
    assert d.die('base',[],ident=die_key('type',prefix+':id')) != d.die('function',[],ident=die_key(domain,'id'))

def test_duplicate_and_invalid_ref_do_not_mutate_encoder():
    d = _Dwarf()
    d.die('cu',[],children=True)
    d.die('base',[],ident=die_key('type','x'))
    before = bytes(d.info),bytes(d.abbrev),dict(d.offsets),list(d.refs)
    with pytest.raises(DwarfMetadataError,match='DUPLICATE_DIE_ID'):
        d.die('base',[('name','strp','duplicate')],ident=die_key('type','x'))
    with pytest.raises(DwarfMetadataError,match='REFERENCE_DOMAIN'):
        d.die('function',[('type','ref4',die_key('function','x'))])
    with pytest.raises(DwarfModelError,match='NATIVE_DIE_IDENTITY'):
        d.die('function',[('type','ref4','x')])
    assert before == (bytes(d.info),bytes(d.abbrev),dict(d.offsets),list(d.refs))

def test_unresolved_typed_reference():
    d = _Dwarf()
    d.die('cu',[],children=True)
    d.die('function',[('type','ref4',die_key('type','x'))],ident=die_key('function','x'))
    d.end()
    with pytest.raises(DwarfMetadataError,match='UNRESOLVED_TYPE_REF'):
        d.finish()

def test_plan_order_domains_and_no_legacy_calls(monkeypatch):
    from workbench.dwarf_encoding import _Dwarf
    def forbidden(*args, **kwargs):
        pytest.fail('non-emitting stage invoked native encoder')
    monkeypatch.setattr(_Dwarf, '__init__', forbidden)
    rows = [scalar('function:f'),struct('ns',fields=[]),struct('child',fields=[])]
    families = dict(namespaces=[namespace()],type_placements=[placement('ns',reference('namespaces','ns')),placement('child',ref('ns'),'public')],functions=[fn(return_type=ref('function:f'))],function_contracts=[contract(namespace=reference('namespaces','ns'))])
    a,b = model(*rows,**families),model(*reversed(rows),**{k:list(reversed(v)) for k,v in families.items()})
    before = a.snapshot()
    p = prepare_emission(a)
    assert p == prepare_emission(b) == prepare_emission(a)
    assert a.snapshot()==before
    lookup = {n.key:n for n in p.nodes}
    assert lookup[('type','ns')].parent==('namespace','ns')
    assert lookup[('type','child')].parent==('type','ns')
    assert lookup[('function','f')].parent==('namespace','ns')
    assert ('type','function:f') in lookup
    seen = {None}
    for n in p.nodes:
        assert n.parent in seen and n.key not in seen
        seen.add(n.key)
    with pytest.raises(FrozenInstanceError):
        p.nodes=()

def test_virtual_method_definition_identity_links():
    snapshot = json.loads((FIXTURE/'v10_r06b.json').read_text())
    p = prepare_emission(make(snapshot,source=FIXTURE/'virtuals.stripped.so'))
    nodes = {n.key:n for n in p.nodes}
    definitions = [n for n in p.nodes if n.key[0]=='method_def']
    assert len(definitions)==2
    for n in definitions:
        refs = dict(n.references)
        assert nodes[refs['specification']].parent==('type','t_virtual')
        assert nodes[refs['object_pointer']].parent==n.key
    assert sum(n.key[0]=='object' for n in p.nodes)==1

def test_entry_only_and_empty_cu():
    p = prepare_emission(make(frozen("entries_entry_pc"),source=RECON_SOURCE))
    assert len(p.nodes)==1+len(p.admission.semantics.declarations.symbols.entries)
    assert all(n.key[0]=='entry_recovered' for n in p.nodes[1:])
    assert all(n.parent==p.nodes[0].key for n in p.nodes[1:])

def test_held_type_no_native_key():
    t = dict(id='hold',kind='struct',name='Hold',state=HOLD,hold_reason='incomplete',evidence=['test'])
    p = prepare_emission(model(t))
    assert [n.key for n in p.nodes]==[('cu','root')]

def test_deep_scope_iterative():
    rows=[namespace(str(i),'N'+str(i),reference('namespaces',str(i-1)) if i else None) for i in range(3000)]
    p = prepare_emission(model(namespaces=rows))
    assert len(p.nodes)==3001 and p.nodes[-1].key==('namespace','2999')

@pytest.mark.parametrize('case,code', [
    ([NativeNode(('type','a'),('type','missing'),'base')],'PARENT'),
    ([NativeNode(('type','a'),('type','b'),'struct'),NativeNode(('type','b'),('type','a'),'struct')],'PARENT_CYCLE'),
    ([NativeNode(('type','a'),('cu','root'),'base'),NativeNode(('type','a'),('cu','root'),'base')],'DUPLICATE_DIE_ID'),
    ([NativeNode(('method_def','a'),('cu','root'),'function',(('specification',('method_decl','missing')),))],'REFERENCE'),
])
def test_bad_native_graph(case,code):
    root = ('cu','root')
    with pytest.raises(DwarfModelError,match=code):
        _ordered_nodes([NativeNode(root,None,'cu')]+case,root)

def test_pure_symbol_catalog_needs_no_cu():
    from workbench._dwarf_model.model import MetadataModel
    p = prepare_emission(MetadataModel(FRESH,language='c++'))
    assert p.nodes == ()

def test_revision_drift_after_allocation(monkeypatch):
    from workbench._dwarf_model import native_identity as native
    m = model(scalar())
    original = native._ordered_nodes
    def changed(*args):
        result = original(*args)
        m.add_metadata(m.fragment(types=[scalar('other')]))
        return result
    monkeypatch.setattr(native,'_ordered_nodes',changed)
    with pytest.raises(DwarfModelError,match='NATIVE_REVISION_DRIFT'):
        prepare_emission(m)

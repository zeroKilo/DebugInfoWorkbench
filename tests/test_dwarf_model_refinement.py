"""E02B: private refinement/identity contracts, no native admission claims."""
import copy
import hashlib

import pytest

from workbench._dwarf_model.contract import (DwarfModelError, reference, reference_key,
    original_symbol_reference, REFERENCE_FAMILIES)
from workbench._dwarf_model.refinement import HOLD, FORWARD, COMPLETE
from workbench._dwarf_model.model import MetadataModel
from workbench.metadata_primitives import canonical_utf8
from test_dwarf_model_prototype import SOURCE, make, check_snapshot


def held(ident='t'):
    return {'id': ident, 'kind': 'struct', 'name': 'Node', 'state': HOLD,
            'evidence': ['first observation'], 'hold_reason': 'layout incomplete'}

def forward(old):
    return dict(old, state=FORWARD, evidence=old['evidence'] + ['declaration'],
                forward_kind_evidence=['compiler declaration'])

def complete(old):
    return dict(old, state=COMPLETE, evidence=old['evidence'] + ['layout witness'],
                size=4, layout_evidence='SOURCE_VERIFIED', fields=[
                    {'name': 'value', 'type': 'u32', 'offset': 0, 'evidence': ['member witness']}])

def item(m, row, family='types'):
    return {'family': family, 'id': row['id'], 'expected_sha256': m.row_digest(family, row['id']), 'row': row}

def apply(m, row, family='types'):
    return m.refine([item(m, row, family)], expected_revision=m.revision())

def seeded():
    m = make(); a = held(); m.add_metadata(m.fragment(types=[a])); return m, a

def test_chain_and_snapshot_roundtrip():
    m, a = seeded(); rev0 = m.revision(); hash0 = m.row_digest('types', 't')
    b = forward(a); assert apply(m, b) == 1
    assert m.revision() != rev0 and m.row_digest('types', 't') != hash0
    c = complete(b); assert apply(m, c) == 1
    assert check_snapshot(m)['types'] == [c]
    assert m.row_digest('types', 't') == hashlib.sha256(canonical_utf8(c)).hexdigest()
    c['fields'][0]['evidence'].append('external change')
    assert m.snapshot()['types'][0]['fields'][0]['evidence'] == ['member witness']
    n = make(); n.add_metadata(m.snapshot()); assert n.snapshot() == m.snapshot()
    assert m.snapshot()['types'][0]['hold_reason'] == a['hold_reason']
    assert m.snapshot()['types'][0]['forward_kind_evidence'] == b['forward_kind_evidence']

def test_direct_held_to_complete():
    m, a = seeded(); b = complete(a); assert apply(m, b) == 1
    assert check_snapshot(m)['types'] == [b]

def test_function_promotion_and_domain_collision():
    m, a = seeded(); f = {'id': 't', 'state': HOLD, 'evidence': ['call observed']}
    m.add_metadata(m.fragment(functions=[f]))
    out = dict(f, state=COMPLETE, evidence=['call observed', 'signature'], name='f', return_type='t')
    assert m.refine([item(m, complete(a)), item(m, out, 'functions')], expected_revision=m.revision()) == 2
    assert check_snapshot(m)['functions'] == [out]
    assert m.snapshot()['types'] == [complete(a)]

@pytest.mark.parametrize('state', [HOLD, FORWARD, COMPLETE])
def test_same_state_evidence_only(state):
    m = make(); a = held() if state == HOLD else forward(held()) if state == FORWARD else complete(held())
    m.add_metadata(m.fragment(types=[a])); b = dict(a, evidence=a['evidence'] + ['new witness'])
    assert apply(m, b) == 1; assert check_snapshot(m)['types'] == [b]

@pytest.mark.parametrize('edit,code', [
    (lambda b: b.update(name='Different'), 'REFINE_EXISTING_FIELD'),
    (lambda b: b.update(kind='class'), 'REFINE_EXISTING_FIELD'),
    (lambda b: b.pop('hold_reason'), 'REFINE_EXISTING_FIELD'),
    (lambda b: b.update(evidence=['layout witness']), 'REFINE_EVIDENCE'),
    (lambda b: b.update(evidence=['first observation']), 'REFINE_EVIDENCE'),
    (lambda b: b.update(evidence=['first observation', 'first observation']), 'REFINE_EVIDENCE'),
    (lambda b: b.update(evidence=['first observation', 'x', 'x']), 'REFINE_EVIDENCE'),
    (lambda b: b.update(evidence=['first observation', ' ']), 'REFINE_EVIDENCE'),
    (lambda b: b.update(evidence=['first observation', 3]), 'REFINE_EVIDENCE'),
    (lambda b: b.update(evidence=['first observation', 'x'*513]), 'REFINE_EVIDENCE'),
    (lambda b: b.update(state='UNKNOWN'), 'REFINE_STATE'),
    (lambda b: b.update(state=[]), 'REFINE_STATE'),
    (lambda b: b.update(state=HOLD), 'REFINE_SAME_STATE_FIELDS'),
    (lambda b: b.update(kind=[]), 'REFINE_KIND'),
])
def test_invalid_promotion_rollback(edit, code):
    m, a = seeded(); old = m.snapshot(); b = complete(a); edit(b)
    with pytest.raises(DwarfModelError, match=code): apply(m, b)
    assert check_snapshot(m) == old

@pytest.mark.parametrize('change', [lambda b: b.pop('forward_kind_evidence'),
    lambda b: b.update(forward_kind_evidence=[]), lambda b: b.update(size=4),
    lambda b: b.update(fields=[]), lambda b: b.update(target='a')])
def test_forward_requires_kind_evidence_and_no_layout(change):
    m, a = seeded(); old = m.snapshot(); b = forward(a); change(b)
    with pytest.raises(DwarfModelError, match='REFINE_FORWARD_SHAPE'): apply(m, b)
    assert m.snapshot() == old

def test_no_pointer_forward_or_function_forward():
    m = make(); a = dict(held(), kind='pointer'); f = {'id':'f','state':HOLD,'evidence':['a']}
    m.add_metadata(m.fragment(types=[a], functions=[f])); old = m.snapshot()
    with pytest.raises(DwarfModelError, match='REFINE_FORWARD_SHAPE'): apply(m, forward(a))
    with pytest.raises(DwarfModelError, match='REFINE_STATE'):
        apply(m, dict(f, state=FORWARD, evidence=['a','b']), 'functions')
    assert m.snapshot() == old

@pytest.mark.parametrize('prior,after', [(FORWARD,HOLD),(COMPLETE,HOLD),(COMPLETE,FORWARD)])
def test_no_state_regression(prior, after):
    m = make(); a = forward(held()) if prior == FORWARD else complete(forward(held()))
    m.add_metadata(m.fragment(types=[a])); old = m.snapshot()
    b = dict(a, state=after, evidence=a['evidence']+['new'])
    if after == FORWARD:
        # A complete row cannot become a forward row, even if it is otherwise shaped correctly.
        for k in ('fields','size','layout_evidence'): b.pop(k)
    with pytest.raises(DwarfModelError, match='REFINE_TRANSITION'): apply(m,b)
    assert m.snapshot() == old

@pytest.mark.parametrize('mutate', [lambda b: b.update(size=8),
    lambda b: b['fields'][0]['evidence'].append('replacement'),
    lambda b: b['fields'][0].update(offset=1), lambda b: b.update(size=True)])
def test_no_complete_row_correction(mutate):
    m = make(); a = complete(held()); m.add_metadata(m.fragment(types=[a])); old = m.snapshot()
    b = copy.deepcopy(a); b['evidence'].append('new'); mutate(b)
    with pytest.raises(DwarfModelError, match='REFINE_EXISTING_FIELD'): apply(m,b)
    assert m.snapshot() == old

def test_canonical_equality_not_python_bool_int():
    m = make(); a = dict(held(), marker=1); m.add_metadata(m.fragment(types=[a]))
    with pytest.raises(DwarfModelError, match='REFINE_EXISTING_FIELD'): apply(m, dict(complete(a), marker=True))

def test_stale_revision_even_if_row_unchanged():
    m,a = seeded(); req = item(m, complete(a)); rev = m.revision()
    m.add_metadata(m.fragment(types=[held('other')]))
    old = m.snapshot()
    with pytest.raises(DwarfModelError, match='REFINE_STALE_REVISION'): m.refine([req], expected_revision=rev)
    assert m.snapshot() == old

def test_stale_row_with_current_revision():
    m,a = seeded(); req = item(m, complete(a)); apply(m,forward(a)); old=m.snapshot()
    with pytest.raises(DwarfModelError, match='REFINE_STALE_ROW'): m.refine([req], expected_revision=m.revision())
    assert m.snapshot()==old

def test_atomic_batch_late_failure_and_duplicate():
    m,a=seeded(); b=held('b'); m.add_metadata(m.fragment(types=[b])); old=m.snapshot()
    for items,code in [([item(m,complete(a)),item(m,dict(complete(b),name='wrong'))],'REFINE_EXISTING_FIELD'),
                       ([item(m,complete(a)),item(m,complete(a))],'REFINE_DUPLICATE')]:
        with pytest.raises(DwarfModelError,match=code): m.refine(items,expected_revision=m.revision())
        assert check_snapshot(m)==old

def test_order_independent_atomic_batches():
    a,b=held(),held('b'); m,n=make(),make()
    for model in (m,n): model.add_metadata(model.fragment(types=[a,b]))
    for model,rows in ((m,[complete(a),complete(b)]),(n,[complete(b),complete(a)])):
        model.refine([item(model,r) for r in rows],expected_revision=model.revision())
    assert check_snapshot(m)==check_snapshot(n)

@pytest.mark.parametrize('bad,code', [(None,'REFINE_BATCH'),([], 'REFINE_BATCH'),({},'REFINE_BATCH'),
    ([{}],'REFINE_ITEM'),([{'family':'objects','id':'o','expected_sha256':'x','row':{}}],'REFINE_FAMILY'),
    ([{'family':'types','id':'missing','expected_sha256':'x','row':{}}],'ROW_UNKNOWN')])
def test_invalid_requests(bad,code):
    m,a=seeded(); old=m.snapshot()
    with pytest.raises(DwarfModelError,match=code):m.refine(bad,expected_revision=m.revision())
    assert m.snapshot()==old

def test_identity_mismatch():
    m,a=seeded(); req=item(m,complete(a));req['row']['id']='wrong';old=m.snapshot()
    with pytest.raises(DwarfModelError,match='REFINE_IDENTITY'):m.refine([req],expected_revision=m.revision())
    assert m.snapshot()==old

def test_exact_byte_budget_and_rejected_overflow():
    m,a=seeded(); b=complete(a); n=make();n.add_metadata(n.fragment(types=[b])); budget=len(canonical_utf8(n.snapshot()))
    m._limit=budget-1;old=m.snapshot()
    with pytest.raises(DwarfModelError,match='MODEL_BUDGET'):apply(m,b)
    assert check_snapshot(m)==old
    m._limit=budget;assert apply(m,b)==1;assert len(canonical_utf8(check_snapshot(m)))==budget

def test_source_drift_before_commit(tmp_path,monkeypatch):
    p=tmp_path/'source.so';p.write_bytes(SOURCE.read_bytes());m=MetadataModel(p,language='c++');a=held()
    m.add_metadata(m.fragment(types=[a]));req=item(m,complete(a));old=m.snapshot();original=m._check_source;calls=0
    def drift():
        nonlocal calls
        calls+=1
        if calls==3:p.write_bytes(SOURCE.read_bytes()+b'x')
        original()
    monkeypatch.setattr(m,'_check_source',drift)
    with pytest.raises(DwarfModelError,match='SOURCE_DRIFT'):m.refine([req],expected_revision=old['manifest']['payload_sha256'])
    p.write_bytes(SOURCE.read_bytes());assert m.snapshot()==old

def test_old_add_replay_rejected_after_refine():
    m,a=seeded(); f=m.fragment(types=[a]);b=complete(a);apply(m,b);old=m.snapshot()
    with pytest.raises(DwarfModelError,match='ROW_CONFLICT'):m.add_metadata(f)
    assert m.add_metadata(m.fragment(types=[b]))==0;assert m.snapshot()==old

def test_typed_references():
    keys={reference_key(reference(k,'same')) for k in REFERENCE_FAMILIES}
    assert len(keys)==len(REFERENCE_FAMILIES)
    assert reference_key(reference('types','t'),allowed={'types'})==('types','t')
    with pytest.raises(DwarfModelError,match='REFERENCE_DOMAIN'):reference_key(reference('functions','t'),allowed={'types'})
    with pytest.raises(DwarfModelError,match='REFERENCE_DOMAIN'):reference('options','cu_metadata')
    for bad in ('types:t', {'family':'types','id':'a','extra':0}, ['types','t']):
        with pytest.raises(DwarfModelError,match='REFERENCE_SHAPE'):reference_key(bad)

def test_physical_symbol_reference():
    assert original_symbol_reference(1,2)=={'family':'original_symbols','id':'original:1:2'}
    assert original_symbol_reference(1,2)!=original_symbol_reference(2,2)
    assert reference_key(original_symbol_reference(1,2))!=reference_key(reference('recovered_symbols','original:1:2'))
    for table,index in [(0,2),(True,2),(1,False),(1,-1),(2**32,0),(1,2**32)]:
        with pytest.raises(DwarfModelError,match='PHYSICAL_SYMBOL_IDENTITY'):original_symbol_reference(table,index)

def test_no_emission_or_admission(monkeypatch):
    from workbench.dwarf_encoding import _Dwarf
    def forbidden(*args, **kwargs):
        pytest.fail('non-emitting stage invoked native encoder')
    monkeypatch.setattr(_Dwarf, '__init__', forbidden)
    m,a=seeded();assert apply(m,complete(a))==1

def test_original_reference_against_physical_fixture():
    from workbench.elf import inspect
    symbols = inspect(SOURCE).symbols
    refs = [original_symbol_reference(s['table_section_index'], s['symbol_index']) for s in symbols]
    assert refs
    assert len({reference_key(r) for r in refs}) == len(symbols)
    witness = next(s for s in symbols if s['name'] == 'wbcr_probe')
    assert original_symbol_reference(witness['table_section_index'], witness['symbol_index']) == reference(
        'original_symbols', f"original:{witness['table_section_index']}:{witness['symbol_index']}")

def test_forward_kind_evidence_not_erased_on_completion():
    m,a = seeded(); b=forward(a); apply(m,b); old=m.snapshot(); c=complete(b)
    c.pop('forward_kind_evidence')
    with pytest.raises(DwarfModelError,match='REFINE_EXISTING_FIELD'):apply(m,c)
    assert m.snapshot()==old

def test_existing_symbol_association_not_replaced():
    m=make(); f={'id':'f','state':HOLD,'symbol':reference('original_symbols','original:1:2'),'evidence':['old']}
    m.add_metadata(m.fragment(functions=[f]));old=m.snapshot()
    b=dict(f,state=COMPLETE,symbol=reference('recovered_symbols','original:1:2'),evidence=['old','new'])
    with pytest.raises(DwarfModelError,match='REFINE_EXISTING_FIELD'):apply(m,b,'functions')
    assert m.snapshot()==old

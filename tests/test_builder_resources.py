"""Shared resource accounting and actionable dependency diagnostics."""
import pytest
from workbench.archive import Archive, write_zip
from workbench.context import Context
from workbench.dependencies import _dependency_order, _cycle_witness, _cycle_description
from workbench.metadata_primitives import canonical_utf8
from workbench.errors import PdbError
from workbench._dwarf_model.contract import DwarfModelError
from workbench._dwarf_model.refinement import HOLD
from workbench._pdb_model import model as pdb_model
from test_pdb_model_prototype import FIX, forward_row, complete_row
from test_dwarf_model_prototype import SOURCE, make
from test_dwarf_type_admission import scalar, struct, field, model
from test_pdb_unified_type_graph import udt, field as pdb_field, validate
from workbench._dwarf_model.type_admission import admit_declarations

@pytest.mark.parametrize('kind', ['pdb', 'standard', 'large'])
def test_exact_resource_report(tmp_path, kind):
    with Archive(write_zip(tmp_path/'input.zip', {'source.exe': FIX, 'source.so': SOURCE})) as archive:
        ctx = Context(archive, tmp_path/'stage', tmp_path/'out', tmp_path/'cache')
        if kind == 'pdb':
            b = ctx.pdb.create('source.exe')
            first = forward_row()
            second = complete_row()
        else:
            b = ctx.elf.create('source.so', capacity=kind)
            first = dict(struct('T'), state=HOLD)
            for k in ('fields', 'size', 'layout_evidence'):
                first.pop(k)
            second = struct('T', [field(ident='i')])
            second['evidence'] = second['evidence'] + ['new layout witness']
            b.add_metadata(b.fragment(units=[{'id':'cu','name':'resources'}], types=[scalar()]))
        for r in (None, first, second):
            if r is first:
                frag = b.fragment(types=[first])
                assert b.add_metadata(frag) == 1 and b.add_metadata(frag) == 0
            elif r is second:
                rev = b.snapshot()['manifest']['payload_sha256']
                digest = b.row_digest('types', 'T')
                change = {'family':'types','id':'T'}
                change.update({'previous_sha256':digest,'replacement':r} if kind == 'pdb' else {'expected_sha256':digest,'row':r})
                b.refine(expected_revision=rev, changes=[change])
            snap = b.snapshot()
            admission = b.validate()
            report = admission['resources']
            if kind != 'pdb':
                assert admission['held_rows']['types'] == (['T'] if r is first else [])
            else:
                assert admission['held_rows'] == {'types': [], 'enums': [], 'ipi_holds': []}
            assert report['canonical_bytes']['used'] == len(canonical_utf8(snap))
            assert report['rows']['used'] == sum(len(v) for v in snap.values() if type(v) is list)
            for family, item in report['collections'].items():
                assert item['used'] == len(snap.get(family, []))
            if kind == 'pdb':
                assert report['rows']['limit'] == 650000
                assert report['canonical_bytes']['limit'] == 512*1024*1024
                assert report['collections']['types']['admission_limit'] == 100000
                assert report['collections']['types']['staging_limit'] is None
            else:
                assert report['rows']['limit'] is None
                assert report['canonical_bytes']['limit'] == (32 if kind == 'standard' else 256)*1024*1024
                assert report['collections']['recovered_symbols']['staging_limit'] == (32768 if kind == 'standard' else 262144)
                assert report['collections']['types']['admission_limit'] is None
            assert not ctx.emit.entries and not ctx.emit.root.exists()

def test_dwarf_limit_identifies_collection_and_rolls_back():
    m = make()
    m._limits['types'] = 1
    m.add_metadata(m.fragment(types=[scalar()]))
    before = m.snapshot()
    with pytest.raises(DwarfModelError, match=r'ROW_BUDGET: types used=2 limit=1'):
        m.add_metadata(m.fragment(types=[scalar('other')]))
    assert m.snapshot() == before

def test_pdb_aggregate_budget_identifies_limit(monkeypatch):
    m = pdb_model.MetadataModel(FIX)
    monkeypatch.setattr(pdb_model, 'MAX_ROWS', 1)
    m.add_metadata(pdb_model.stamp_fragment(dict(schema=pdb_model.SCHEMA, source_sha256=m.source['sha256'], types=[forward_row()])))
    before = m.snapshot()
    other = dict(forward_row(), id='Other')
    with pytest.raises(PdbError, match=r'MODEL_BUDGET: rows used=2 limit=1'):
        m.add_metadata(pdb_model.stamp_fragment(dict(schema=pdb_model.SCHEMA, source_sha256=m.source['sha256'], types=[other])))
    assert m.snapshot() == before

@pytest.mark.parametrize('size', [1, 2, 100000])
def test_cycle_witness_actual_edges(size):
    graph = {f'cycle_{i:06}': {f'cycle_{(i+1)%size:06}'} for i in range(size)}
    graph['a_downstream'] = {'cycle_000000'}
    order, blocked = _dependency_order(graph)
    assert not order and len(blocked) == size+1
    cycle = _cycle_witness(graph, blocked)
    assert len(cycle) == size+1 and cycle[0] == cycle[-1] and 'a_downstream' not in cycle
    assert all(b in graph[a] for a,b in zip(cycle, cycle[1:]))
    description = _cycle_description(graph, blocked)
    assert len(description) < 1600 and f'{size} cycle edges' in description
    assert description == _cycle_description(dict(reversed(list(graph.items()))), list(reversed(blocked)))

@pytest.mark.parametrize('kind', ['pdb', 'dwarf'])
def test_native_semantic_cycle_diagnostic(kind):
    if kind == 'pdb':
        rows = [udt(a,[pdb_field('member',{'identity':b})]) for a,b in [('A','B'),('B','C'),('C','B')]]
        with pytest.raises(PdbError, match=r"BY_VALUE_CYCLE.*'B' -> 'C' -> 'B'.*2 cycle edges; 3 blocked nodes"):
            validate(types=rows)
    else:
        m = model(*(struct(a,[field(ident=b)]) for a,b in [('A','B'),('B','C'),('C','B')]))
        with pytest.raises(DwarfModelError, match=r"BY_VALUE_CYCLE.*'B' -> 'C' -> 'B'.*2 cycle edges; 3 blocked nodes"):
            admit_declarations(m)

def test_unresolved_reference_reports_owner_and_target():
    m = model(struct('owner',[field(ident='missing')]))
    with pytest.raises(DwarfModelError, match=r"REFERENCE_UNRESOLVED.*owner='owner'.*target=.*'missing'"):
        admit_declarations(m)
    with pytest.raises(PdbError, match=r"UNKNOWN_IDENTITY.*owner.*target 'missing'"):
        validate(types=[udt('owner',[pdb_field('member',{'identity':'missing'})])])

def test_pdb_held_rows_separate_from_allocation_holds(tmp_path):
    with Archive(write_zip(tmp_path/'input.zip', {'source.exe': FIX})) as archive:
        ctx = Context(archive, tmp_path/'stage', tmp_path/'out', tmp_path/'cache')
        b = ctx.pdb.create('source.exe')
        b.add_metadata(b.fragment(types=[dict(forward_row(), decision='HOLD')],
                                  enums=[dict(id='E', name='E', decision='HOLD', underlying='int32',
                                              values=[], evidence=['synthetic hold'])]))
        result = b.validate()
        assert result['held_rows'] == {'types':['T'], 'enums':['E'], 'ipi_holds':[]}
        assert result['allocation_holds'] == []
        assert not ctx.emit.entries

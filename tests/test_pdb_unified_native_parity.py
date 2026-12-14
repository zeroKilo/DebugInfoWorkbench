"""Saved-file semantic comparison against frozen generators; no index-number equality."""

from workbench._pdb_model.assemble import assemble
from pdb_semantic_projection import project

def test_compiler_native_parity(tmp_path):
    from pdb_base_fixture import frozen_reports, flat_model, base_rows, json_value
    expected = frozen_reports()['compiler']
    model = flat_model(base_rows())
    native = tmp_path/'compiler.pdb'
    assemble(model, compiler=expected['spec']).write(model,native)
    assert json_value(project(native)) == expected['expected']

def test_projection_detects_changed_native_semantics(tmp_path):
    from test_pdb_unified_admission import stage
    from test_pdb_unified_symbols import flat
    from copy import deepcopy
    a=flat();b=deepcopy(a)
    b['functions'][0]['return_type']={'builtin':'uint64'}
    for tag,doc in [('a',a),('b',b)]:
        model=stage(doc);assemble(model).write(model,tmp_path/(tag+'.pdb'))
    before,after=project(tmp_path/'a.pdb'),project(tmp_path/'b.pdb')
    assert before['functions']!=after['functions']
    assert {k:v for k,v in before.items() if k!='functions'}=={k:v for k,v in after.items() if k!='functions'}

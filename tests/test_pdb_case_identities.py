"""Exact C++ semantic identities; do not change filesystem or edit policies."""
import pytest
from workbench._pdb_model.assemble import assemble
from workbench._pdb_model.model import MetadataModel
from workbench._pdb_model.validate_types import validate_type_graph
from workbench.errors import PdbError
from workbench.pdb import PDB
from test_pdb_model_prototype import FIX, fragment

def case_rows():
    types = [dict(id='upper',name='Thing',kind='struct',decision='RETAIN_COMPLETE',size=4,
                  fields=[dict(name='value',offset=0,type={'builtin':'int32'})],evidence=['case witness']),
             dict(id='lower',name='thing',kind='struct',decision='RETAIN_COMPLETE',size=8,
                  fields=[dict(name=n,offset=o,type={'builtin':'int32'}) for n,o in [('low',0),('high',4)]],evidence=['case witness'])]
    enums = [dict(id=n,name=n,decision='RETAIN_COMPLETE',underlying='uint32',unique_name='.?AW4'+n+'@@',
                  values=[dict(name=v,value=i)],evidence=['case witness']) for n,v,i in [('State','Ready',1),('state','ready',2)]]
    return dict(types=types,enums=enums)

def stage(source=FIX, rows=None):
    model = MetadataModel(source)
    model.add_metadata(fragment(model,**(rows if rows is not None else case_rows())))
    return model

def test_native_case_distinct_types(tmp_path):
    model = stage()
    validate_type_graph(model)
    target = tmp_path/'case.pdb'
    assemble(model).write(model,target)
    with PDB(target) as pdb:
        named = {r.name:r for r in pdb.tpi()['records'] if r.name is not None and not r.forward}
        assert set(named)=={'Thing','thing','State','state'}
        assert named['Thing'].size==4 and named['thing'].size==8
        assert len({r.index for r in named.values()})==4

@pytest.mark.parametrize('collision,reason', [('type','DUPLICATE_NAME'),('enum','DUPLICATE_NAME'),('cross','DUPLICATE_NAME'),('unique','DUPLICATE_UNIQUE_NAME'),('cross_unique','UNIQUE_NAME_CONFLICT')])
def test_exact_collision_still_rejected(collision,reason):
    rows = case_rows()
    if collision=='type': rows['types'][1]['name']='Thing'
    if collision=='enum': rows['enums'][1]['name']='State'
    if collision=='cross': rows['enums'][1]['name']='Thing'
    if collision=='unique': rows['enums'][1]['unique_name']=rows['enums'][0]['unique_name']
    if collision=='cross_unique': rows['enums'][1]['unique_name']='Thing'
    with pytest.raises(PdbError,match=reason):
        validate_type_graph(stage(rows=rows))

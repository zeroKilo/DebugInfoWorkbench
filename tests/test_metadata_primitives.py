"""Regression guards for shared metadata primitives, not format admission."""
import json
import pytest
from workbench import elf_dwarf_metadata as dm
from workbench._pdb_model.model import load_fragment, _encode
from workbench.errors import PdbError
from workbench import elf_reconstructed_dwarf as rd, elf_capacity as ec
from workbench.metadata_primitives import canonical_utf8, unique_object

@pytest.mark.parametrize('value',[None, True, 1, -4, 1.25, -0.0, 'ä漢😀', {'z': [1, None], 'a': '\u0000\n'}, {'1': 2, '': 3}, []])
def test_canonical(value):
    expected=json.dumps(value,sort_keys=True,separators=(',', ':'),ensure_ascii=False,allow_nan=False).encode('utf-8')
    assert canonical_utf8(value)==rd._canonical(value)==expected
    if type(value) is not float:
        assert _encode(value)==expected

@pytest.mark.parametrize('value',[float('nan'),float('inf'),-float('inf'),{'x':float('nan')}])
def test_nonfinite(value):
    for fn in (canonical_utf8,rd._canonical):
        with pytest.raises(ValueError):fn(value)

def test_surrogate():
    for fn in (canonical_utf8,rd._canonical):
        with pytest.raises(UnicodeEncodeError):fn('\ud800')
    with pytest.raises(PdbError,match='PDB_MODEL_JSON_VALUE'):_encode('\ud800')

@pytest.mark.parametrize('key',['x','','ä'])
@pytest.mark.parametrize('nested',[False,True])
def test_duplicate(tmp_path,key,nested):
    quoted=json.dumps(key); body='{'+quoted+':1,'+quoted+':2}'
    if nested:body='{"outer":['+body+']}'
    path=tmp_path/'input.json';path.write_text(body,encoding='utf-8')
    for fn,error,message in [(load_fragment,PdbError,'PDB_MODEL_DUPLICATE_JSON_KEY'),(dm.load_document,dm.DwarfMetadataError,'DWARF_R02_DUPLICATE_JSON_KEY: '+key),(ec.load,dm.DwarfMetadataError,'DWARF_R02_DUPLICATE_JSON_KEY: '+key),(rd.load_document,dm.DwarfMetadataError,'DWARF_R02_DUPLICATE_JSON_KEY: '+key)]:
        with pytest.raises(error) as e:fn(path)
        assert str(e.value)==message

def test_order_and_callback():
    assert list(unique_object([('b',1),('a',2)],lambda _:None))==['b','a']
    with pytest.raises(AssertionError):unique_object([('a',1),('a',2)],lambda _:None)

@pytest.mark.parametrize('raw,reason', [(b'{"v":NaN}', 'JSON_VALUE'), (b'{"v":Infinity}', 'JSON_VALUE'), (b'{"v":-Infinity}', 'JSON_VALUE'), (b'\xff', 'INVALID_JSON'), (b'{', 'INVALID_JSON')])
def test_flat_loader_rejects_malformed_transport(tmp_path,raw,reason):
    p=tmp_path/'invalid.json';p.write_bytes(raw)
    with pytest.raises(PdbError,match='PDB_MODEL_'+reason):load_fragment(p)

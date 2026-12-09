"""Regression guards for shared metadata primitives, not format admission."""
import json
import pytest
from workbench import fresh_metadata as fm, fresh_ipi_metadata as ipi
from workbench import fresh_parameter_names as pn, elf_dwarf_metadata as dm
from workbench import elf_reconstructed_dwarf as rd, elf_capacity as ec
from workbench.metadata_primitives import canonical_utf8, unique_object

@pytest.mark.parametrize('value',[None, True, 1, -4, 1.25, -0.0, 'ä漢😀', {'z': [1, None], 'a': '\u0000\n'}, {'1': 2, '': 3}, []])
def test_canonical(value):
    expected=json.dumps(value,sort_keys=True,separators=(',', ':'),ensure_ascii=False,allow_nan=False).encode('utf-8')
    assert canonical_utf8(value)==fm.canonical_bytes(value)==rd._canonical(value)==expected

@pytest.mark.parametrize('value',[float('nan'),float('inf'),-float('inf'),{'x':float('nan')}])
def test_nonfinite(value):
    for fn in (canonical_utf8,fm.canonical_bytes,rd._canonical):
        with pytest.raises(ValueError):fn(value)

def test_surrogate():
    for fn in (canonical_utf8,rd._canonical):
        with pytest.raises(UnicodeEncodeError):fn('\ud800')
    with pytest.raises(fm.PdbError,match='FRESH_METADATA_INVALID_UTF8'):fm.canonical_bytes('\ud800')

@pytest.mark.parametrize('key',['x','','ä'])
@pytest.mark.parametrize('nested',[False,True])
def test_duplicate(tmp_path,key,nested):
    quoted=json.dumps(key); body='{'+quoted+':1,'+quoted+':2}'
    if nested:body='{"outer":['+body+']}'
    path=tmp_path/'input.json';path.write_text(body,encoding='utf-8')
    for fn,error,message in [(fm.load_document,fm.PdbError,'FRESH_METADATA_DUPLICATE_JSON_KEY'),(ipi.load_document,ipi.PdbError,'FRESH_IPI_DUPLICATE_JSON_KEY'),(pn.load_document,pn.PdbError,'FRESH_PARAMETER_DUPLICATE_JSON_KEY'),(dm.load_document,dm.DwarfMetadataError,'DWARF_R02_DUPLICATE_JSON_KEY: '+key),(ec.load,dm.DwarfMetadataError,'DWARF_R02_DUPLICATE_JSON_KEY: '+key),(rd.load_document,dm.DwarfMetadataError,'DWARF_R02_DUPLICATE_JSON_KEY: '+key)]:
        with pytest.raises(error) as e:fn(path)
        assert str(e.value)==message

def test_order_and_callback():
    assert list(unique_object([('b',1),('a',2)],lambda _:None))==['b','a']
    with pytest.raises(AssertionError):unique_object([('a',1),('a',2)],lambda _:None)

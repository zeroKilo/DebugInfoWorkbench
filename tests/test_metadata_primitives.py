"""Regression guards for shared metadata primitives, not format admission."""
import json
import pytest
from workbench._pdb_model.model import load_fragment, _encode
from workbench.errors import PdbError
from workbench._dwarf_model.model import load_fragment as load_dwarf_fragment, _encode as dwarf_encode
from workbench._dwarf_model.contract import DwarfModelError
from workbench.metadata_primitives import canonical_utf8, unique_object

@pytest.mark.parametrize('value',[None, True, 1, -4, 1.25, -0.0, 'ä漢😀', {'z': [1, None], 'a': '\u0000\n'}, {'1': 2, '': 3}, []])
def test_canonical(value):
    expected=json.dumps(value,sort_keys=True,separators=(',', ':'),ensure_ascii=False,allow_nan=False).encode('utf-8')
    assert canonical_utf8(value)==expected
    if type(value) is not float:
        assert _encode(value)==dwarf_encode(value)==expected

@pytest.mark.parametrize('value',[float('nan'),float('inf'),-float('inf'),{'x':float('nan')}])
def test_nonfinite(value):
    for fn in (canonical_utf8,):
        with pytest.raises(ValueError):fn(value)

def test_surrogate():
    for fn in (canonical_utf8,):
        with pytest.raises(UnicodeEncodeError):fn('\ud800')
    with pytest.raises(PdbError,match='PDB_MODEL_JSON_VALUE'):_encode('\ud800')
    with pytest.raises(DwarfModelError,match='JSON_VALUE'):dwarf_encode('\ud800')

@pytest.mark.parametrize('key',['x','','ä'])
@pytest.mark.parametrize('nested',[False,True])
def test_duplicate(tmp_path,key,nested):
    quoted=json.dumps(key); body='{'+quoted+':1,'+quoted+':2}'
    if nested:body='{"outer":['+body+']}'
    path=tmp_path/'input.json';path.write_text(body,encoding='utf-8')
    for fn,error,message in [(load_fragment,PdbError,'PDB_MODEL_DUPLICATE_JSON_KEY'),
                             (lambda p: load_dwarf_fragment(p, 1024),DwarfModelError,'DWARF_MODEL_DUPLICATE_JSON_KEY')]:
        with pytest.raises(error) as e:fn(path)
        assert str(e.value)==message

def test_order_and_callback():
    assert list(unique_object([('b',1),('a',2)],lambda _:None))==['b','a']
    with pytest.raises(AssertionError):unique_object([('a',1),('a',2)],lambda _:None)

@pytest.mark.parametrize('raw,reason', [(b'{"v":NaN}', 'JSON_VALUE'), (b'{"v":Infinity}', 'JSON_VALUE'), (b'{"v":-Infinity}', 'JSON_VALUE'), (b'\xff', 'INVALID_JSON'), (b'{', 'INVALID_JSON')])
def test_flat_loader_rejects_malformed_transport(tmp_path,raw,reason):
    p=tmp_path/'invalid.json';p.write_bytes(raw)
    with pytest.raises(PdbError,match='PDB_MODEL_'+reason):load_fragment(p)
    with pytest.raises(DwarfModelError,match='DWARF_MODEL_'+reason):load_dwarf_fragment(p, 1024)

@pytest.mark.parametrize('kind', ['pdb', 'dwarf'])
def test_exact_transport_pin_and_budget(tmp_path, monkeypatch, kind):
    import hashlib
    from workbench._pdb_model import model as pdb_model
    raw = b'{"z": 1, "a": [true, null]}'
    path = tmp_path / 'input.json'
    path.write_bytes(raw)
    expected = hashlib.sha256(raw).hexdigest()
    if kind == 'pdb':
        monkeypatch.setattr(pdb_model, 'MAX_BYTES', len(raw))
        load = lambda pin: load_fragment(path, expected_sha256=pin)
        error = PdbError
    else:
        load = lambda pin: load_dwarf_fragment(path, len(raw), expected_sha256=pin)
        error = DwarfModelError
    assert load(expected) == {'z': 1, 'a': [True, None]}
    assert load(None) == {'z': 1, 'a': [True, None]}
    path.write_bytes(raw.replace(b' ', b'\t'))
    with pytest.raises(error, match='ARCHIVE_INPUT_DRIFT'):
        load(expected)
    assert load(None) == {'z': 1, 'a': [True, None]}
    path.write_bytes(raw + b' ')
    with pytest.raises(error, match='BYTE_BUDGET'):
        load(expected)

@pytest.mark.parametrize('value,reason', [(1.0, 'JSON_VALUE'), ((1,), 'JSON_VALUE'),
                                         ({1: 'bad'}, 'JSON_KEY'), ({'x': [1.0]}, 'JSON_VALUE')])
def test_shared_declaration_shape(value, reason):
    with pytest.raises(PdbError, match='PDB_MODEL_' + reason):
        _encode(value)
    with pytest.raises(DwarfModelError, match='DWARF_MODEL_' + reason):
        dwarf_encode(value)

@pytest.mark.parametrize('encode,error', [(_encode,PdbError), (dwarf_encode,DwarfModelError)])
def test_depth_boundary(encode, error):
    value = 0
    for _ in range(64):
        value = [value]
    assert encode(value) == b'[' * 64 + b'0' + b']' * 64
    with pytest.raises(error, match='JSON_DEPTH'):
        encode([value])

@pytest.mark.parametrize('value', [2**128, -(2**128)])
def test_backend_integer_policy_preserved(value):
    assert _encode(value) == str(value).encode()
    with pytest.raises(DwarfModelError, match='JSON_INTEGER_BUDGET'):
        dwarf_encode(value)
    boundary = value // 2
    assert dwarf_encode(boundary) == _encode(boundary)

@pytest.mark.parametrize('raw', [b'{"a":1,"\\u0061":2}', b'{"x":{"a":1,"a":2}}'])
def test_duplicate_decoded_keys(tmp_path, raw):
    path = tmp_path / 'input.json'
    path.write_bytes(raw)
    with pytest.raises(PdbError, match='DUPLICATE_JSON_KEY'):
        load_fragment(path)
    with pytest.raises(DwarfModelError, match='DUPLICATE_JSON_KEY'):
        load_dwarf_fragment(path, 1024)

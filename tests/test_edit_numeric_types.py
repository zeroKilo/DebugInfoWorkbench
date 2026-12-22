"""Existing type edits at CodeView numeric and single-record boundaries."""
from hashlib import sha256
from pathlib import Path
import string
import struct

import pytest

from workbench import codeview, editing, msf
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pdb_edit_combined import _save_combined
from workbench.pdb_edit_combined_compare import compare_combined
from workbench.pdb_edit_source import read_edit_tpi
from workbench.reference_graph import _fieldlist_slots
from workbench.util import file_sha256
from test_combined_additions import STRUCT
from test_edit_family_budgets import model, wide_struct
from test_edit_metadata import member, edit
from test_edit_resize import declarations
from test_edit_source_preflight import FIXTURE

COMPILER = Path(__file__).parent / 'fixtures' / 'numeric_types'
PINS = {'x64': '08a7ce62e10826d95fdc07fffa2b0bc6cd7e7286512bf8df748a0acc216a16ee',
        'x86': '477ae88f0d5ae2c968b3a7c69be6af63ef15cb5805225477357d06bf69e9ac09'}

def read_rows(source):
    with PDB(source) as pdb:
        return read_edit_tpi(pdb, pdb.tpi()['records']).rows

def dense(name, count=4097, short=52):
    """Single short names free space for offsets encoded with LF_USHORT."""
    names = [string.ascii_letters[i] if i < short else 'f'+format(i, 'x') for i in range(count)]
    return dict(STRUCT, name=name, size=count*8, alignment=8,
                members=[member(n, i*8, 'uint64') for i,n in enumerate(names)])

def hashless(source, dest):
    with PDB(source) as db:
        raw = bytearray(db.msf.read_stream(2))
    struct.pack_into('<HH', raw, 20, 0xffff, 0xffff)
    struct.pack_into('<6i', raw, 32, *(0,)*6)
    msf.clone_with_replacements(source, dest, {2:bytes(raw)})
    return dest

def chain(folder, depth, indexed=True):
    """Doubling by value crosses large byte offsets using only two fields per owner."""
    ed = editing.Editor(FIXTURE)
    root = ed.add_structure('Step0', 4, [editing.Field('X', 'uint32', 0)])
    sizes, shifted = {root:8}, {}
    child = root
    for i in range(1, depth+1):
        half = 4 << (i-1)
        owner = ed.add_structure('Step'+str(i), half*2, [
            editing.Field('left', child, 0), editing.Field('right', child, half)],
            kind='class' if i % 2 else 'struct')
        sizes[owner] = half*4
        shifted[owner] = [dict(name='left',type_index=child,offset=0),
                          dict(name='right',type_index=child,offset=half*2)]
        child = owner
    source = folder/'base.pdb'
    assert ed.save(source)['passed']
    if not indexed:
        source = hashless(source, folder/'hashless.pdb')
    return source, dict(root_index=root, layouts=declarations(source, root, sizes, shifted))

def dense_case(folder, indexed=True, short=52, count=4097):
    spec = dense('Wide', count, short)
    ed = editing.Editor(FIXTURE)
    root = ed.add_structure('Wide', spec['size'], [editing.Field(m['name'], 'uint64', m['offset'])
                                                  for m in spec['members']])
    source = folder/'base.pdb'
    assert ed.save(source)['passed']
    if not indexed:
        source = hashless(source, folder/'hashless.pdb')
    specs = declarations(source, root, {root:spec['size']+8})
    specs[0]['alignment'] = 8
    specs[0]['members'][-1] = member('Extra', spec['size'], 'uint64')
    offset = spec['size']-8
    split = edit(source, root, spec['members'][-1], [member('Lo',offset),member('Hi',offset+4)])
    return source, dict(root_index=root, layouts=specs), split

def completion(source, index, declaration):
    return dict(index=index, record_sha256=sha256(read_rows(source)[index-0x1000]).hexdigest(),
                declaration=declaration)

@pytest.mark.parametrize('arch',['x86','x64'])
def test_compiler_continuation(arch, tmp_path):
    p = COMPILER / ('dense-'+arch+'.pdb')
    assert file_sha256(p) == PINS[arch]
    with PDB(p) as db:
        graph, summary = db.reference_graph_tpi()
        assert db.validate_reference_graph(graph)['source_sha256'] == PINS[arch]
        refs = [r for r in graph.edges if r.relation == 'field_continuation']
        ids = {n.id:n.location.type_index for n in graph.nodes}
        assert len(refs)==1
        r = refs[0]
        raw = read_rows(p)[9]
        assert (ids[r.source_node],ids[r.target_node],r.field_offset)==(0x1009,0x1008,len(raw)-4)
        assert not summary['counts'].get('fieldlist_unparsed_records')
        assert raw[-8:] == struct.pack('<HHI',0x1404,0,0x1008)
    # The chain is admissible now: the edit rewrites its fragments in place.
    row = edit(p, 0x100a, member('f1000',32768,'cv_uquad'), [member('last',32768,'cv_uquad')])
    draft = model(p)
    draft.add_metadata(draft.fragment(edits=[row]))
    plan = draft.validate()
    assert plan['owners'][0]['fixed']['field_list_chain'] == [0x1009, 0x1008]
    dest = tmp_path / ('cont-'+arch+'.pdb')
    proof = _save_combined(draft, dest)
    assert proof['changed_type_indices'] == [0x1008]
    from workbench.types import TypeIndex
    with PDB(dest) as db:
        types = TypeIndex(db.tpi()['records'])
        members, complete = types.members(types.get(0x100a), allow_nested=False, follow_continuations=True)
        assert complete and any(m.name == 'last' and m.offset == 32768 for m in members)
        rows = read_edit_tpi(db, db.tpi()['records']).rows
        assert rows[0x1009-0x1000][-8:] == struct.pack('<HHI',0x1404,0,0x1008)

@pytest.mark.parametrize('bad', [
    b'\x04\x14\x00\x00\x08\x10',
    struct.pack('<HHI',0x1404,1,0x1008),
    struct.pack('<HHI',0x1404,0,0x75),
    struct.pack('<HHI',0x1404,0,0x1008)+b'\0'*4,
    b'\xf1'+struct.pack('<HHI',0x1404,0,0x1008)])
def test_bad_continuations(bad):
    with pytest.raises(PdbError,match='CONTINUATION'):
        _fieldlist_slots(bad)

@pytest.mark.parametrize('target,reason',[(0x1009,'CYCLE'),(0x100a,'TARGET'),(0x8000,'TARGET')])
def test_bad_continuation_target(tmp_path,target,reason):
    p = COMPILER/'dense-x64.pdb'
    with PDB(p) as db:
        raw = bytearray(db.msf.read_stream(2))
    pos = raw.index(struct.pack('<HHI',0x1404,0,0x1008))
    struct.pack_into('<I',raw,pos+4,target)
    bad = tmp_path/'bad.pdb'
    msf.clone_with_replacements(p,bad,{2:bytes(raw)})
    with PDB(bad) as db, pytest.raises(PdbError,match='CONTINUATION_'+reason):
        db.reference_graph_tpi()

@pytest.mark.parametrize('indexed',[True,False])
@pytest.mark.parametrize('depth',[12,13,14,30,31])
def test_by_value_numeric_transitions(tmp_path,depth,indexed):
    p,resize = chain(tmp_path,depth,indexed)
    m = model(p)
    m.add_metadata(m.fragment(resize=resize))
    plan=m.validate()
    dest=tmp_path/'out.pdb'
    proof=_save_combined(m,dest)
    assert proof['changed_logical_streams'] == ([2,9] if indexed else [2])
    assert len(plan['owners'])==depth+1
    before, after = read_rows(p), read_rows(dest)
    for i,r in enumerate(plan['owners']):
        owner, fi = r['index']-0x1000, r['field_list_index']-0x1000
        assert codeview.numeric_leaf(after[owner],20)[0] == 8 << i
        if i:
            assert after[fi][4:20] == before[fi][4:20]
            assert codeview.numeric_leaf(after[fi],28)[0] == 4 << i
        assert after[owner][6:20] == before[owner][6:20]
    assert compare_combined(p,dest,plan)['candidate_sha256']==proof['candidate_sha256']

@pytest.mark.parametrize('indexed',[True,False])
def test_fixed_split_and_growth_at_wide_offset(tmp_path,indexed):
    p,resize,split = dense_case(tmp_path,indexed)
    m=model(p,dict(resize_members=4099))
    m.add_metadata(m.fragment(edits=[split],resize=resize))
    dest=tmp_path/'out.pdb'
    proof=_save_combined(m,dest)
    assert proof['owner_count']==1
    raw=read_rows(dest)[-2]
    for off,name in [(32768,'Lo'),(32772,'Hi'),(32776,'Extra')]:
        assert struct.pack('<HH',0x8002,off)+name.encode()+b'\0' in raw
    assert codeview.numeric_leaf(read_rows(dest)[-1],20)==(32784,24)

@pytest.mark.parametrize('family',['additions','completions'])
@pytest.mark.parametrize('short,size',[(7,65532),(6,65536),(5,65540)])
def test_exact_fieldlist_limit(tmp_path,short,size,family):
    ed=editing.Editor(FIXTURE)
    ix=ed.add_forward('Expected',kind='class')
    p=tmp_path/'forward.pdb'
    assert ed.save(p)['passed']
    decl=dense('Expected' if family=='completions' else 'Added',short=short)
    row=completion(p,ix,decl) if family=='completions' else decl
    opts={family:[row]}
    m=model(p,dict(type_members=4097))
    before=m.snapshot()
    if size>65536 and family=='completions':
        with pytest.raises(PdbError,match='FIELDLIST_LENGTH_UNSUPPORTED'):
            m.add_metadata(m.fragment(**opts))
        assert m.snapshot()==before
        return
    if size>65536:
        # Additions split into LF_INDEX linked LF_FIELDLIST fragments.
        m.add_metadata(m.fragment(**opts))
        plan=m.validate()
        assert plan['additions'][0]['fragment_count']==2
        dest=tmp_path/'out.pdb'
        _save_combined(m,dest)
        rows=read_rows(dest)
        assert rows[-3][-8:]==struct.pack('<HHI',0x1404,0,0x1000+len(rows)-2)
        return
    m.add_metadata(m.fragment(**opts))
    dest=tmp_path/'out.pdb'
    _save_combined(m,dest)
    rows=read_rows(dest)
    field=rows[-1 if family=='completions' else -2]
    assert len(field)==size and int.from_bytes(field[:2],'little')+2==size
    owner=rows[ix-0x1000 if family=='completions' else -1]
    assert owner[20:24]==bytes.fromhex('02 80 08 80')

@pytest.mark.parametrize('mode',['grow','split','rename','merged'])
def test_size_overflow_is_a_plan_error(tmp_path,mode):
    p,growth,row=dense_case(tmp_path,short=12 if mode=='merged' else 6)
    if mode=='rename':
        row['replacement']=[dict(row['original'],name='a'*32)]
    opts=dict(resize=growth if mode in ('grow','merged') else None,
              edits=[row] if mode!='grow' else None)
    m=model(p,dict(resize_members=4099))
    m.add_metadata(m.fragment(**opts))
    snapshot=m.snapshot()
    out=tmp_path/'out.pdb'
    if mode=='grow':
        plan=m.validate()
        assert plan['owners'][0]['growth']['growth_fragments']>=2
        assert _save_combined(m,out)['status']=='validated_combined_candidate_published'
        return
    with pytest.raises(PdbError,match='FIELDLIST_LENGTH_UNSUPPORTED'):
        m.validate()
    with pytest.raises(PdbError,match='FIELDLIST_LENGTH_UNSUPPORTED'):
        _save_combined(m,out)
    assert not out.exists() and m.snapshot()==snapshot

@pytest.mark.parametrize('count',[4096,4097])
def test_limits_separate_count_from_bytes(count):
    m=model(limits=dict(type_members=count-1))
    with pytest.raises(PdbError,match='MEMBER_BUDGET'):
        m.add_metadata(m.fragment(additions=[dense('Huge',count)]))
    assert m.add_metadata(m.fragment(additions=[wide_struct(469,name_width=128)]))==1
    assert m.validate()['additions'][0]['fragment_count']==2
    with pytest.raises(PdbError,match='BUDGET_INVALID'):
        model(limits=dict(type_members=5462))

@pytest.mark.parametrize('index',[2,9])
@pytest.mark.parametrize('role',['symbol','public','global','ipi','aux','named','module','debug'])
def test_tpi_alias_rejected_before_publication(tmp_path,index,role):
    sid=4 if role in ('ipi','aux') else 1 if role=='named' else 3
    with PDB(FIXTURE) as db:
        raw=bytearray(db.msf.read_stream(sid))
    if role=='named':
        pos=raw.index(struct.pack('<II',10,13),49)+4
        struct.pack_into('<I',raw,pos,index)
    elif role=='module':
        struct.pack_into('<HIII',raw,64+34,index,0,0,0)
    elif role=='debug':
        start=64+sum(struct.unpack_from('<5I',raw,24))+struct.unpack_from('<I',raw,52)[0]
        struct.pack_into('<H',raw,start,index)
    else:
        pos={'symbol':20,'public':16,'global':12,'ipi':20,'aux':22}[role]
        struct.pack_into('<H',raw,pos,index)
    bad=tmp_path/'alias.pdb'
    msf.clone_with_replacements(FIXTURE,bad,{sid:bytes(raw)})
    draft=model(bad)
    draft.add_metadata(draft.fragment(additions=[STRUCT]))
    dest=tmp_path/'candidate.pdb'
    with pytest.raises(PdbError,match='ALIAS'):
        draft.validate()
    with pytest.raises(PdbError,match='ALIAS'):
        _save_combined(draft,dest)
    assert not dest.exists() and file_sha256(bad)==draft._digest

def test_merged_member_budget_includes_split(tmp_path):
    p, resize = chain(tmp_path, 1)
    change = edit(p, resize['root_index'], member('X',0), [member('L',0,'uint16'),member('H',2,'uint16')])
    draft = model(p, dict(resize_members=2))
    draft.add_metadata(draft.fragment(edits=[change], resize=resize))
    with pytest.raises(PdbError, match='FINAL_RESIZE_MEMBER_BUDGET'):
        draft.validate()
    assert not (tmp_path/'candidate.pdb').exists()

@pytest.mark.parametrize('operation',['fixed','growth'])
def test_continuation_target_cannot_be_edited_through_another_owner(tmp_path,operation):
    ed = editing.Editor(FIXTURE)
    ix = ed.add_structure('Shared',4,[editing.Field('A','uint32',0)])
    target = ed.by_index[ix].field_list
    # Deliberately alias the direct owner through a separate physical fragment.
    # The fresh-type builder correctly refuses to emit a continuation.
    base = tmp_path/'base.pdb'
    assert ed.save(base)['passed']
    with PDB(base) as db:
        raw = bytearray(db.msf.read_stream(2))
    link = struct.pack('<HHHHI',10,0x1203,0x1404,0,target)
    struct.pack_into('<II',raw,12,ix+2,len(raw)-56+len(link))
    struct.pack_into('<HH',raw,20,0xffff,0xffff)
    struct.pack_into('<6i',raw,32,*(0,)*6)
    p = tmp_path/'shared.pdb'
    msf.clone_with_replacements(base,p,{2:bytes(raw)+link})
    draft = model(p)
    if operation=='fixed':
        doc = draft.fragment(edits=[edit(p,ix)])
    else:
        doc = draft.fragment(resize=dict(root_index=ix, layouts=declarations(p,ix,{ix:8})))
    draft.add_metadata(doc)
    with pytest.raises(PdbError, match='SHARED_'):
        draft.validate()

@pytest.mark.parametrize('offset,value',[(28,0xffffffff),(49,5),(53,0),(57,2),(61,15),(61,0x80),(65,0xffffffff),(69,0xffffffff),(73,0xffffffff)])
def test_bad_info_map_held(tmp_path,offset,value):
    with PDB(FIXTURE) as db:
        raw = bytearray(db.msf.read_stream(1))
    assert raw[32:49]==b'/LinkInfo\0/names\0'
    struct.pack_into('<I',raw,offset,value)
    p = tmp_path/'invalid.pdb'
    msf.clone_with_replacements(FIXTURE,p,{1:bytes(raw)})
    draft = model(p)
    draft.add_metadata(draft.fragment(additions=[STRUCT]))
    with pytest.raises(PdbError,match='NAMED_STREAM_'):
        draft.validate()

@pytest.mark.parametrize('depth',[12,13,14,30,31])
def test_wide_size_and_offset_corruption(tmp_path,depth):
    from dev.pdb_edit_verification.pdb_edit_resize_native import _save_resize
    source,growth = chain(tmp_path,depth)
    draft = model(source)
    draft.add_metadata(draft.fragment(resize=growth))
    plan = draft.validate()
    out = tmp_path/'audit.pdb'
    _save_combined(draft,out)
    _save_resize(source,tmp_path/'parallel.pdb',expected_source_sha256=file_sha256(source),**growth)
    assert out.read_bytes()==(tmp_path/'parallel.pdb').read_bytes()
    with PDB(out) as db:
        tpi=db.msf.read_stream(2)
    raw=read_rows(out)
    start=len(tpi)-len(raw[-1])
    for pos in (start+20,start+22,start-len(raw[-2])+28,start-len(raw[-2])+30):
        changed=bytearray(tpi)
        changed[pos]^=1
        path=tmp_path/('damaged%d.pdb'%pos)
        msf.clone_with_replacements(out,path,{2:bytes(changed)})
        with pytest.raises(PdbError):
            compare_combined(source,path,plan)

def boundary_case(folder, mode, indexed=True):
    """Choose original name lengths so the final framed field list is 65,536 bytes."""
    short = {'rename':6, 'split':9, 'grow':11, 'merged':14}[mode]
    p, growth, row = dense_case(folder, indexed=indexed, short=short)
    if mode == 'rename':
        row['replacement'] = [dict(row['original'], name='other')]
    changes = {}
    if mode != 'grow':
        changes['edits'] = [row]
    if mode in ('grow', 'merged'):
        changes['resize'] = growth
    return p, changes

@pytest.mark.parametrize('mode',['rename','split','grow','merged'])
@pytest.mark.parametrize('indexed',[True,False])
def test_exact_existing_fieldlist_boundary(tmp_path, mode, indexed):
    source, changes = boundary_case(tmp_path, mode, indexed)
    old_hash = file_sha256(source)
    opts = {'resize_members':4099}
    draft = model(source, opts)
    draft.add_metadata(draft.fragment(**changes))
    plan = draft.validate()
    dest = tmp_path/'candidate.pdb'
    proof = _save_combined(draft, dest)
    field = read_rows(dest)[-2]
    assert len(field) == 65536 and field[:4] == bytes.fromhex('fe ff 03 12')
    assert compare_combined(source,dest,plan,budget=opts)['candidate_sha256'] == proof['candidate_sha256']
    assert file_sha256(source) == old_hash

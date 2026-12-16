"""Independent exact-row and stream oracle for the bounded resize executor.

Does not import the executor, its field writer, or the indexed TPI encoder.
"""
import hashlib
from pathlib import Path

from workbench.msf import MSF
from workbench.pdb_edit_compare import compare_expected_tpi
from workbench.types import TypeIndex
from workbench.udt_member_rename_differential import _members, _records
from workbench.util import file_sha256


from workbench.pdb_edit_resize_compare import _field, _reject

def compare_resize(source, candidate, plan):
    """Compare all logical streams, all TPI rows, and decoded desired geometry."""
    source, candidate = Path(source).resolve(strict=True), Path(candidate).resolve(strict=True)
    if source.samefile(candidate):
        _reject('SAME_FILE')
    sh, ch = file_sha256(source), file_sha256(candidate)
    if sh != plan['source_sha256']:
        _reject('SOURCE_PIN')
    with MSF(source) as a, MSF(candidate) as b:
        if len(a.streams) != len(b.streams) or len(a.streams) > 4096:
            _reject('STREAM_COUNT')
        if any(sum(s[0] for s in msf.streams if s is not None) > 512*1024*1024 for msf in (a,b)):
            _reject('STREAM_BUDGET')
        x = [a.read_stream(i) for i in range(len(a.streams))]
        y = [b.read_stream(i) for i in range(len(b.streams))]
    original, meta = _records(x[2])
    observed, post = _records(y[2])
    old_types, new_types = TypeIndex(meta['records']), TypeIndex(post['records'])
    expected = list(original)
    named, fields = {}, set()
    for layout in plan['layouts']:
        oi, fi = layout['index'], layout['field_list_index']
        old, new = old_types.get(oi), new_types.get(oi)
        if old is None or new is None or old.forward or new.forward:
            _reject('OWNER_IDENTITY')
        if (old.name, old.size, old.field_list) != (layout['name'],layout['old_size'],fi):
            _reject('SOURCE_OWNER')
        if (new.name, new.size, new.field_list) != (layout['name'],layout['size'],fi):
            _reject('CANDIDATE_OWNER')
        raw, field = original[oi-0x1000], original[fi-0x1000]
        if (hashlib.sha256(raw).hexdigest() != layout['record_sha256'] or
                hashlib.sha256(field).hexdigest() != layout['field_list_sha256']):
            _reject('RECORD_PIN')
        count = len(layout['members'])
        expected[oi-0x1000] = raw[:4]+count.to_bytes(2,'little')+raw[6:20]+layout['size'].to_bytes(2,'little')+raw[22:]
        named[oi] = layout['name']
        updated = _field(field, layout)
        if updated != field:
            expected[fi-0x1000] = updated
            fields.add(fi)
        members, complete = new_types.members(new, allow_nested=False)
        actual = [dict(name=m.name,type_index=m.type_index,offset=m.offset) for m in members]
        if not complete or actual != layout['members']:
            _reject('CANDIDATE_MEMBER_INVENTORY')
    if expected != observed:
        _reject('UNEXPECTED_TYPE_RECORD_BYTES')
    changed = compare_expected_tpi(x,y,original,expected,named=named,fieldlists=fields)
    if file_sha256(source) != sh or file_sha256(candidate) != ch:
        _reject('READBACK_DRIFT')
    return dict(source_sha256=sh,candidate_sha256=ch,
                changed_type_indices=sorted(set(named)|fields),changed_logical_streams=changed)

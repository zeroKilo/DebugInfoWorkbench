"""Independent exact record/stream oracle for admitted fixed-size edit plans.

Read source and candidate separately. Reconstruct expected bytes without the
writer or indexed TPI generator. A matching report is not external ABI proof.
"""
import hashlib
from pathlib import Path

from workbench.msf import MSF
from workbench.pdb_edit_compare import compare_expected_tpi
from workbench.types import TypeIndex
from workbench.udt_member_rename_differential import _members, _records
from workbench.typed_source_differential import inspect_source_udt
from workbench.util import file_sha256


from workbench.pdb_edit_fixed_compare import _expected_field, _reject

def compare_fixed_edits(source, candidate, plan):
    """Compare a candidate to a freshly admitted plan (private writer boundary)."""
    source, candidate = Path(source).resolve(strict=True), Path(candidate).resolve(strict=True)
    if source == candidate or source.samefile(candidate):
        _reject('SAME_FILE')
    source_hash, candidate_hash = file_sha256(source), file_sha256(candidate)
    if source_hash != plan['source_sha256']:
        _reject('SOURCE_PIN')
    with MSF(source) as a, MSF(candidate) as b:
        if len(a.streams) != len(b.streams) or len(a.streams) > 4096:
            _reject('STREAM_COUNT')
        if sum(s[0] for s in a.streams if s is not None) > 512 * 1024 * 1024 or sum(s[0] for s in b.streams if s is not None) > 512 * 1024 * 1024:
            _reject('STREAM_BUDGET')
        x = [a.read_stream(i) for i in range(len(a.streams))]
        y = [b.read_stream(i) for i in range(len(b.streams))]
    original, meta = _records(x[2])
    observed, post = _records(y[2])
    expected = list(original)
    named, fields = {}, set()
    types = TypeIndex(post['records'])
    for owner in plan['owners']:
        target = owner['target']
        oi, fi = target['type_index'], target['field_list_index']
        old = inspect_source_udt(meta['records'], oi)
        if (old['name'], old['field_list_index'], old['size']) != (target['name'], fi, owner['size']):
            _reject('SOURCE_OWNER')
        if (hashlib.sha256(original[oi - 0x1000]).hexdigest() != target['record_sha256'] or
                hashlib.sha256(original[fi - 0x1000]).hexdigest() != target['field_list_sha256']):
            _reject('RECORD_PIN')
        expected[fi - 0x1000] = _expected_field(original[fi - 0x1000], owner)
        fields.add(fi)
        count = len(owner['desired_members'])
        if count != old['source_member_count']:
            raw = original[oi - 0x1000]
            expected[oi - 0x1000] = raw[:4] + count.to_bytes(2, 'little') + raw[6:]
            named[oi] = target['name']
        new = inspect_source_udt(post['records'], oi)
        if (new['name'], new['size'], new['field_list_index'], new['source_member_count']) != (
                target['name'], owner['size'], fi, count):
            _reject('CANDIDATE_OWNER')
        members, complete = types.members(types.get(oi), allow_nested=False)
        actual = [{'name': m.name, 'offset': m.offset, 'type_index': m.type_index} for m in members]
        if not complete or actual != owner['desired_members']:
            _reject('CANDIDATE_MEMBER_INVENTORY')
    if observed != expected:
        _reject('UNEXPECTED_TYPE_RECORD_BYTES')
    changed = compare_expected_tpi(x, y, original, expected, named=named, fieldlists=fields)
    if file_sha256(source) != source_hash or file_sha256(candidate) != candidate_hash:
        _reject('READBACK_DRIFT')
    return {'source_sha256': source_hash, 'candidate_sha256': candidate_hash,
            'changed_type_indices': sorted(set(named) | fields), 'changed_logical_streams': changed}

"""Shared existing-TPI writing primitives; no layout or edit admission.

Only admitted existing rows may be replaced or an explicitly declared suffix appended. The independent differential
oracles reconstruct expected bytes without importing these writer helpers.
"""
import struct

from . import codeview, editing, indexed_tpi
from .errors import PdbError
from .editing import LF_FIELDLIST
from .udt_member_rename_differential import _members


def _reject(reason):
    raise PdbError('PDB_EDIT_RECORDS_' + reason)

def _frame(raw):
    if (type(raw) is not bytes or len(raw) < 4 or len(raw) % 4 or
            struct.unpack_from('<H', raw)[0] + 2 != len(raw)):
        _reject('INVALID_RECORD_FRAME')
    return struct.unpack_from('<H', raw, 2)[0]

def append_inline_member(raw, type_index, offset, name):
    """Append a public instance member with an inline numeric offset.

    Callers retain the qualified scalar, layout, collision and evidence rules.
    No continuation or large numeric leaf is synthesized here.
    """
    if type(offset) is not int or not 0 <= offset < 0x8000:
        _reject('INVALID_INLINE_MEMBER')
    return append_member(raw, type_index, offset, name)

def append_member(raw, type_index, offset, name):
    """Append one public member without changing any existing leaf bytes."""
    if _frame(raw) != LF_FIELDLIST:
        _reject('NOT_FIELDLIST')
    if (type(type_index) is not int or not 0 <= type_index <= 0xffffffff or
            type(offset) is not int or not 0 <= offset < 1 << 64 or
            type(name) is not str or not name or '\0' in name):
        _reject('INVALID_INLINE_MEMBER')
    try:
        label = name.encode('utf-8')
    except UnicodeError as exc:
        raise PdbError('PDB_EDIT_RECORDS_INVALID_MEMBER_NAME') from exc
    leaf = struct.pack('<HHI', codeview.LF_MEMBER, 3, type_index) + editing.numeric(offset) + label + b'\0'
    pad = (-len(leaf)) % 4
    body = raw[2:] + leaf + bytes(range(0xf0 + pad, 0xf0, -1))
    # RecordLen excludes the two bytes of the length word.
    if len(body) > 0xffff:
        _reject('FIELDLIST_LENGTH_UNSUPPORTED')
    return struct.pack('<H', len(body)) + body

def check_layout_framing(rows, plan):
    """Measure the final merged geometry before publishing a valid plan.

    An unchanged numeric leaf may have a non-minimal source representation.
    Retain its exact width. Newly split or shifted fields use canonical widths.
    """
    raw = rows[plan['field_list_index'] - 0x1000]
    old = _members(raw)
    fixed, growth = plan['fixed'], plan['growth']
    if fixed:
        split = {r['original']['offset'] for r in fixed['edits'] if len(r['replacement']) == 2}
        widths = {m['offset']: len(m['prefix']) - 8 for m in old if m['offset'] not in split}
    else:
        widths = {m['offset']: len(m['prefix']) - 8 for m, new in zip(old, plan['members'])
                  if m['offset'] == new['offset']}
    total = 4
    for m in plan['members']:
        off = m['offset']
        width = widths[off] if off in widths else len(editing.numeric(off))
        total += (9 + width + len(m['name'].encode('utf-8')) + 3) & ~3
    if total > 65536:
        _reject('FIELDLIST_LENGTH_UNSUPPORTED')
    if growth:
        raw = rows[plan['index'] - 0x1000]
        suffix_bytes = raw.rindex(b'\0') + 1 - 20 - len(editing.numeric(plan['old_size']))
        if 20 + len(editing.numeric(plan['size'])) + suffix_bytes > 65536:
            _reject('OWNER_LENGTH_UNSUPPORTED')

def rebuild_same_index_tpi(source, rows, changed_indices):
    """Rebuild exactly the declared existing records of an admitted EditTpi.

    No new/removed indices, kind changes, undeclared changes or no-op entries.
    Indexed and hashless paths enforce the same replacement contract.
    """
    return rebuild_tpi_edits(source, rows, changed_indices, appended_count=0)

def rebuild_tpi_edits(source, rows, changed_indices, *, appended_count):
    """Rebuild declared same-kind replacements and an explicit appended suffix."""
    changed = tuple(changed_indices)
    if (type(appended_count) is not int or appended_count < 0 or
            (not changed and not appended_count) or any(type(i) is not int or not 0x1000 <= i < 0x1000 + len(source.rows)
                           for i in changed) or len(set(changed)) != len(changed)):
        _reject('INVALID_REPLACEMENT_INDICES')
    if len(rows) != len(source.rows) + appended_count:
        _reject('TYPE_UNIVERSE_CHANGED')
    expected = set(changed)
    observed = set()
    for i, (old, new) in enumerate(zip(source.rows, rows), 0x1000):
        if old != new:
            if i not in expected:
                _reject('UNDECLARED_RECORD_CHANGE')
            if _frame(old) != _frame(new):
                _reject('RECORD_KIND_CHANGED')
            observed.add(i)
    if observed != expected:
        _reject('DECLARED_RECORD_NOT_CHANGED')
    for raw in rows[len(source.rows):]:
        _frame(raw)
    if source.hash_index != 0xffff:
        tpi, hashes = indexed_tpi._build(source.raw, source.hashes, rows, changed,
                                         single_structure=source.block_starts)
        return {2: tpi, source.hash_index: hashes}
    if source.hashes is not None:
        _reject('HASHLESS_SOURCE_HAS_HASH_BYTES')
    header = bytearray(source.raw[:56])
    struct.pack_into('<II', header, 12, 0x1000 + len(rows), sum(map(len, rows)))
    return {2: bytes(header) + b''.join(rows)}

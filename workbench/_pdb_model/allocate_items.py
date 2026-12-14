"""Shared IPI and name-only parameter record allocation; no saved PDB output."""
from dataclasses import dataclass
import hashlib
import json
import struct

from workbench import codeview as cv, editing as enc, procedures as proc
from .wire import _symbol, _tpi_indexed, _empty_type_stream, _unindexed_type_stream
from workbench.errors import PdbError
from .admission import Admission
from .allocate_types import TpiAllocation, checked_crosswalk
from .model import _encode

LF_FUNC_ID, LF_MFUNC_ID, LF_STRING_ID = 0x1601, 0x1602, 0x1605
S_LOCAL = 0x113e


def reject(reason, path):
    raise PdbError(f'PDB_ITEM_ALLOCATION_{reason}: {path}')

@dataclass(frozen=True)
class ItemAllocation:
    ipi_bytes: bytes
    hash_bytes: bytes
    parameter_records: tuple
    _report: bytes

    @property
    def report(self):
        return json.loads(self._report)


def allocate_items(model, admission, types, *, hash_stream_index):
    """Consume the same admitted TPI crosswalk, preserving independent namespaces.

    Parameters are S_LOCAL name-only records, never location or defrange claims.
    Caller must eventually reserve the selected hash stream role without collisions.
    """
    if not isinstance(admission, Admission) or not isinstance(types, TpiAllocation):
        reject('INPUTS_REQUIRED', 'model')
    admission.require_current(model)
    doc, report = admission.snapshot, admission.report
    tr = checked_crosswalk(types, report, doc['source_sha256'], reject)
    if type(hash_stream_index) is not int or not 5 <= hash_stream_index < 0xffff:
        reject('HASH_STREAM_INDEX', 'IPI')
    ipi, params = report['ipi'], report['parameters']
    by_index = {r.index:r for r in cv.parse_tpi(types.tpi_bytes)['records']} if ipi['items'] or params['functions'] else {}
    records, scopes, items = [], {}, {}
    def append(leaf, payload):
        idx = 0x1000 + len(records)
        records.append(enc.encode_record(leaf, payload))
        return idx
    for scope in sorted({r['scope'] for r in ipi['items'].values() if r['scope'] is not None}):
        scopes[scope] = append(LF_STRING_ID, struct.pack('<I',0) + scope.encode('utf8') + b'\0')
    for fid, row in sorted(ipi['items'].items()):
        sig = tr['signatures'][fid]
        idx = sig['type_index']
        member = row['kind'] != 'free'
        leaf = LF_MFUNC_ID if member else LF_FUNC_ID
        rec = by_index.get(idx)
        if rec is None or rec.kind != (proc.LF_MFUNCTION if member else proc.LF_PROCEDURE):
            reject('SIGNATURE_KIND', fid)
        if member:
            parent = tr['identities'][row['owner_identity']]['type_index']
            _, owner, receiver = struct.unpack_from('<III',rec.payload)
            if owner != parent or bool(receiver) != (row['kind'] == 'instance'):
                reject('MEMBER_OWNER', fid)
        else:
            parent = scopes.get(row['scope'],0)
        item = append(leaf,struct.pack('<II',parent,idx)+row['name'].encode('utf8')+b'\0')
        items[fid] = {**row,'item_index':item,'leaf':leaf,'parent_index':parent,'tpi_signature_index':idx}
    if records:
        stream, hashes = _tpi_indexed(_unindexed_type_stream(records),hash_stream_index)
    else:
        stream, hashes = _empty_type_stream(), b''
    local_records, local_report = [], {}
    for fid, names in sorted(params['functions'].items()):
        sig = tr['signatures'][fid]
        rec = by_index[sig['type_index']]
        arg_index = struct.unpack_from('<I',rec.payload,16 if rec.kind == proc.LF_MFUNCTION else 8)[0]
        args = by_index[arg_index]
        observed = [v[0] for v in struct.iter_unpack('<I',args.payload)]
        expected = sig['argument_indices'] + ([0] if sig['variadic'] else [])
        if args.kind != proc.LF_ARGLIST or observed != [len(expected),*expected]:
            reject('ARGUMENT_CROSSWALK',fid)
        blob, group, offset = [], [], 0
        for row in names:
            idx = sig['argument_indices'][row['index']]
            raw = _symbol(S_LOCAL,struct.pack('<IH',idx,1)+row['name'].encode('utf8')+b'\0')
            blob.append(raw)
            group.append({**row,'type_index':idx,'flags':1,'record_offset':offset})
            offset += len(raw)
        local_records.append((fid,b''.join(blob)))
        local_report[fid] = group
    admission.require_current(model)
    result = {'status':'ITEM_ALLOCATION_RESEARCH_ONLY','authorizes_native_output':False,
              'revision':report['revision'],'source_sha256':doc['source_sha256'],'tpi_sha256':tr['tpi_sha256'],
              'ipi_sha256':hashlib.sha256(stream).hexdigest(),'hash_sha256':hashlib.sha256(hashes).hexdigest(),
              'hash_stream_index':hash_stream_index if records else None,'record_count':len(records),
              'scope_indices':scopes,'items':items,'holds':ipi['holds'],'policy':ipi['policy'],
              'parameters':local_report,'parameter_count':params['count'],
              'procedure_reference_namespace':'TPI','parameter_location_policy':'NAME_ONLY_NO_DEFRANGE'}
    return ItemAllocation(stream,hashes,tuple(local_records),_encode(result))
